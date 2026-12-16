#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Call the IndyKite APIs from the terminal without putting a credential on
your screen or in your shell.

  ik.py PATH [BODY]                 POST BODY (JSON, or @file.json) to PATH
  ik.py PATH --method GET           GET, no body
  ik.py PATH BODY --token-file F    also send a person's token (Authorization: Bearer)
  ik.py PATH BODY --sa              configuration API: send the service-account
                                    token instead of the app agent credential
  ik.py PATH BODY --sa --save-credential FILE
                                    create app agent credentials and write them to
                                    FILE (mode 600) as URL_ENDPOINTS + APP_TOKEN

Credential headers:
  data plane (AuthZEN, ContX IQ, Capture):  X-IK-ClientKey: <app agent credential>
  configuration API (/configs/v1/...):      Authorization: Bearer <SA_TOKEN>   (--sa)

Values come from a .env file: by default $WORK/instant-stack-ibac/.env (Lab 3),
or $IK_ENV / --env. It needs URL_ENDPOINTS and APP_TOKEN (or a demo's
INDYKITE_BASE_URL and APP_AGENT_CREDENTIALS_TOKEN); --sa needs SA_TOKEN.

In BODY and PATH, {UPPER_CASE} placeholders are filled from that .env file, then from
your environment: {PROJECT_ID}, {APPLICATION_ID}, {AUTH0_ISSUER}, … For the
configuration API, "policy" and "query" objects are sent as JSON strings, as
the API expects. Secrets in answers (tokens, secrets, private keys) are shown
as <redacted>.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")
PLACEHOLDER = re.compile(r"\{([A-Z][A-Z0-9_]*)\}")
SECRET_KEY = re.compile(r"(token|secret|private|password|agent_config)", re.I)
# Names of ids and images aren't secrets, even with TOKEN in them (TOKEN_INTROSPECT_ID_2).
NOT_SECRET_NAME = re.compile(r"(_ID(_\d+)?|_IMAGE)$", re.I)


def parse(path):
    out = {}
    with open(path) as f:
        for raw in f:
            m = LINE.match(raw)
            if m:
                v = m.group(2).strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
                    v = v[1:-1]
                out[m.group(1)] = v
    return out


def redact(obj):
    if isinstance(obj, dict):
        # A secret-looking key hides its whole value: a string, or an object
        # such as privateKeyJWK (whose "d" is the private key).
        return {k: ("<redacted>" if SECRET_KEY.search(k) and v not in (None, "", {}, []) else redact(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact(x) for x in obj]
    return obj


def find_token(obj):
    """The app agent credential in a credentials answer.

    application_agent_config is either an object with a "token", or a string
    that is the token, or a JSON string holding an object with a "token".
    """
    cfg = obj.get("application_agent_config") if isinstance(obj, dict) else None
    if isinstance(cfg, str) and cfg.strip().startswith("{"):
        try:
            cfg = json.loads(cfg)
        except ValueError:
            return cfg
    if isinstance(cfg, dict):
        return cfg.get("token")
    if isinstance(cfg, str) and cfg:
        return cfg
    return None


def shape(obj, depth=0):
    """Field names and value types, never values."""
    if isinstance(obj, dict):
        return {k: shape(v, depth + 1) for k, v in obj.items()} if depth < 3 else "object"
    if isinstance(obj, list):
        return [shape(obj[0], depth + 1)] if obj else []
    if isinstance(obj, str):
        return f"string ({len(obj)} chars{', JSON' if obj.strip().startswith('{') else ''})"
    return type(obj).__name__


def main():
    work = os.path.expanduser(os.environ.get("WORK", "~/ik-bootcamp"))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", help="e.g. /access/v1/evaluation")
    ap.add_argument("body", nargs="?", help="JSON request body, or @file.json")
    ap.add_argument("--method", default=None, help="POST (default with a body), GET, PUT, DELETE")
    ap.add_argument("--env", default=os.environ.get("IK_ENV", os.path.join(work, "instant-stack-ibac", ".env")))
    ap.add_argument("--token-file", help="file holding a person's token, sent as Authorization: Bearer")
    ap.add_argument("--sa", action="store_true", help="use the service-account token (configuration API)")
    ap.add_argument("--save-credential", metavar="FILE", help="write a new app agent credential to FILE")
    ap.add_argument("--quiet", action="store_true", help="print only the answer")
    a = ap.parse_args()

    env_path = os.path.expanduser(a.env)
    if not os.path.exists(env_path):
        sys.exit(f"{env_path}: not found (set IK_ENV or --env)")
    env = parse(env_path)
    base = (env.get("URL_ENDPOINTS") or env.get("INDYKITE_BASE_URL") or "").rstrip("/")
    if not base:
        sys.exit(f"{env_path}: needs URL_ENDPOINTS (or INDYKITE_BASE_URL)")

    headers = {"Accept": "application/json"}
    if a.sa:
        sa = env.get("SA_TOKEN", "")
        if not sa:
            sys.exit(f"{env_path}: --sa needs SA_TOKEN")
        headers["Authorization"] = "Bearer " + sa
    else:
        key = env.get("APP_TOKEN") or env.get("APP_AGENT_CREDENTIALS_TOKEN") or ""
        if not key:
            sys.exit(f"{env_path}: needs APP_TOKEN (or APP_AGENT_CREDENTIALS_TOKEN)")
        headers["X-IK-ClientKey"] = key
        if a.token_file:
            with open(os.path.expanduser(a.token_file)) as f:
                headers["Authorization"] = "Bearer " + f.read().strip()

    def fill(m):
        name = m.group(1)
        val = env.get(name) or os.environ.get(name)
        if not val:
            sys.exit(f"placeholder {{{name}}}: not in {env_path} or your environment")
        if SECRET_KEY.search(name) and not NOT_SECRET_NAME.search(name):
            sys.exit(f"placeholder {{{name}}}: refusing to put a secret into a request")
        return val

    # {PLACEHOLDERS} work in the path too, e.g. /configs/v1/authorization-policies/{KBAC_POLICY_ID_4}
    path = PLACEHOLDER.sub(fill, a.path)

    body = None
    if a.body:
        text = a.body
        if text.startswith("@"):
            with open(os.path.expanduser(text[1:])) as f:
                text = f.read()

        text = PLACEHOLDER.sub(fill, text)
        try:
            body = json.loads(text)
        except ValueError as exc:
            sys.exit(f"the body is not valid JSON: {exc}")
        if path.startswith("/configs/") and isinstance(body, dict):
            for k in ("policy", "query"):
                if isinstance(body.get(k), (dict, list)):
                    body[k] = json.dumps(body[k])
        headers["Content-Type"] = "application/json"
    method = (a.method or ("POST" if body is not None else "GET")).upper()

    if not a.quiet:
        cred = "Authorization: Bearer <SA_TOKEN>" if a.sa else "X-IK-ClientKey: <app agent credential>"
        if a.token_file and not a.sa:
            cred += " + Authorization: Bearer <person token>"
        print(f"{method} {path}   ({cred})", file=sys.stderr)
        if body is not None:
            print(json.dumps(redact(body), indent=2), file=sys.stderr)
        print("->", file=sys.stderr)

    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            status, text = resp.status, resp.read().decode()
    except urllib.error.HTTPError as exc:
        status, text = exc.code, exc.read().decode()
        # A refused token's reason (e.g. invalid_delegation_chain) is in this header.
        www = exc.headers.get("WWW-Authenticate")
        if www:
            print(f"WWW-Authenticate: {www}")
    except urllib.error.URLError as exc:
        sys.exit(f"cannot reach {base}: {exc.reason}")

    try:
        answer = json.loads(text) if text.strip() else {}
    except ValueError:
        answer = None

    if a.save_credential and status < 300 and answer is not None:
        dest = os.path.expanduser(a.save_credential)
        # Keep the whole answer first: the platform shows a credential only once.
        raw = dest + ".answer.json"
        with open(raw, "w") as f:
            json.dump(answer, f, indent=2)
        os.chmod(raw, 0o600)
        tok = find_token(answer)
        if not tok:
            print(f"HTTP {status}", file=sys.stderr)
            print(json.dumps(shape(answer), indent=2), file=sys.stderr)
            sys.exit(f"could not find the credential in the answer (its shape is above, no values). "
                     f"The full answer is kept in {raw} (mode 600); don't print it.")
        with open(dest, "w") as f:
            f.write(f"URL_ENDPOINTS={base}\nAPP_TOKEN={tok}\n")
        os.chmod(dest, 0o600)
        print(f"saved the new credential to {dest} (mode 600); the full answer is in {raw}", file=sys.stderr)

    if not a.quiet or status >= 300:
        print(f"HTTP {status}", file=sys.stderr)
    print(json.dumps(redact(answer), indent=2) if answer is not None else text)
    sys.exit(0 if status < 300 else 1)


if __name__ == "__main__":
    main()
