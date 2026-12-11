#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Check that the Auth0 tenant is ready for the IndyKite bootcamp.

  python3 verify_auth0.py [shared-tenant.env]          tenant checks (anyone)
  python3 verify_auth0.py [shared-tenant.env] --admin  + users, APIs, login settings

Tenant checks use only shared-tenant.env. --admin also needs the Management
API app from README.md (it asks for the client id and secret, or reads
AUTH0_MGMT_CLIENT_ID / AUTH0_MGMT_CLIENT_SECRET).

Exit code 0 = every check passed.
"""

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from setup_auth0 import (  # noqa: E402  (same folder: one source of truth)
    APIS,
    CLI_CALLBACK,
    CONNECTION,
    CONSOLE_APP,
    CONSOLE_URL,
    M2M_APPS,
    OBSOLETE_APPS,
    PLACEHOLDER_SUBS,
    USERS,
    ApiError,
    Auth0,
    ask,
)

results = []


def check(name, ok, detail=""):
    results.append(ok)
    mark = "\033[32mPASS\033[0m" if ok else "\033[31mFAIL\033[0m"
    print(f"  {mark}  {name}" + (f"  ({detail})" if detail and not ok else ""))
    return ok


def warn(name, detail):
    print(f"  \033[33mWARN\033[0m  {name}  ({detail})")


def load_env(path):
    env = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


def http(method, url, body=None, follow=True):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=20) as r:
            return r.status, r.headers, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def claims(jwt):
    seg = jwt.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(seg + "=" * (-len(seg) % 4)))


def client_keys(prefix):
    if prefix == "INTENT_INTROSPECT":
        return "INTENT_INTROSPECT_CLIENT_ID", "INTENT_INTROSPECT_CLIENT_SECRET"
    return f"{prefix}_IDP_CLIENT_ID", f"{prefix}_IDP_CLIENT_SECRET"


def tenant_checks(env):
    scheme = os.environ.get("AUTH0_SCHEME", "https")  # tests only
    domain = env.get("AUTH0_DOMAIN", "")
    root = f"{scheme}://{domain}"

    print("1. shared-tenant.env")
    required = ["AUTH0_DOMAIN", "AUTH0_ISSUER", "DEMO_PASSWORD", "CONSOLE_IDP_CLIENT_ID", "CONSOLE_IDP_CLIENT_SECRET"]
    for _, roles, _ in M2M_APPS:
        for prefix, sub_key in roles:
            required += list(client_keys(prefix)) + ([sub_key] if sub_key else [])
    required += list(PLACEHOLDER_SUBS)
    missing = [k for k in required if not env.get(k)]
    check(f"all {len(required)} values present", not missing, f"missing: {', '.join(missing)}")
    check("AUTH0_ISSUER is https://<domain>/", env.get("AUTH0_ISSUER") == f"https://{domain}/", env.get("AUTH0_ISSUER"))
    for _, roles, _ in M2M_APPS:
        first = client_keys(roles[0][0])
        for prefix, sub_key in roles:
            ck = client_keys(prefix)
            if prefix != roles[0][0]:
                same = env.get(ck[0]) == env.get(first[0]) and env.get(ck[1]) == env.get(first[1])
                check(f"{prefix} shares the {roles[0][0]} app", same)
            if sub_key:
                want = f"{env.get(ck[0])}@clients"
                check(f"{sub_key} = client id + @clients", env.get(sub_key) == want, env.get(sub_key))

    print("2. Tenant endpoints")
    status, _, body = http("GET", f"{root}/.well-known/openid-configuration")
    issuer = json.loads(body).get("issuer") if status == 200 else None
    check("OIDC discovery reachable, issuer matches", issuer == env.get("AUTH0_ISSUER"), f"HTTP {status}, issuer {issuer}")
    status, _, body = http("GET", f"{root}/.well-known/jwks.json")
    keys = json.loads(body).get("keys", []) if status == 200 else []
    check("JWKS has an RS256 signing key", any(k.get("alg", "RS256") == "RS256" for k in keys), f"HTTP {status}")

    print("3. Agent tokens (client credentials)")
    for name, roles, audiences in M2M_APPS:
        cid_k, sec_k = client_keys(roles[0][0])
        cid, sec = env.get(cid_k, ""), env.get(sec_k, "")
        for aud in audiences:
            status, _, body = http(
                "POST",
                f"{root}/oauth/token",
                {"grant_type": "client_credentials", "client_id": cid, "client_secret": sec, "audience": aud},
            )
            ok, detail = False, f"HTTP {status}: {body[:120]}"
            if status == 200:
                c = claims(json.loads(body)["access_token"])
                aud_ok = aud == c.get("aud") or aud in (c.get("aud") or [])
                ok = c.get("sub") == f"{cid}@clients" and aud_ok and c.get("iss") == env.get("AUTH0_ISSUER")
                detail = f"sub={c.get('sub')} aud={c.get('aud')} iss={c.get('iss')}"
            check(f"{name:28s} -> {aud}", ok, detail)
    # Least privilege: an agent must not get a person-audience token.
    cid, sec = env.get("TRADING_DESK_IDP_CLIENT_ID", ""), env.get("TRADING_DESK_IDP_CLIENT_SECRET", "")
    status, _, _ = http(
        "POST",
        f"{root}/oauth/token",
        {"grant_type": "client_credentials", "client_id": cid, "client_secret": sec, "audience": "ibac-people"},
    )
    if status == 200:
        warn("agents can get ibac-people tokens", "an M2M app is granted the people API; remove that grant")
    else:
        check("agents are refused for ibac-people", True)

    print("4. Console login")
    for aud, cb in (("ibac-people", f"{CONSOLE_URL}/auth/callback"), ("ibac-console", f"{CONSOLE_URL}/auth/callback"),
                    ("ibac-people", CLI_CALLBACK)):
        q = urllib.parse.urlencode(
            {
                "client_id": env.get("CONSOLE_IDP_CLIENT_ID", ""),
                "redirect_uri": cb,
                "response_type": "code",
                "scope": "openid profile email",
                "audience": aud,
                "state": "verify",
            }
        )
        status, headers, body = http("GET", f"{root}/authorize?{q}", follow=False)
        loc = (headers.get("Location") or "") if headers else ""
        ok = status in (302, 303) and "login" in loc and "error" not in loc
        check(f"login page opens for audience {aud}, callback {cb}", ok, f"HTTP {status} -> {loc[:120] or body[:120]}")
    return root


def admin_checks(env):
    print("5. Admin: APIs, Console app, users")
    if not (os.environ.get("AUTH0_MGMT_CLIENT_ID") and os.environ.get("AUTH0_MGMT_CLIENT_SECRET")):
        print(
            "  These checks log in as the bootcamp-provisioner app, which is not in\n"
            "  shared-tenant.env on purpose. Enter its Client ID and Secret, or set\n"
            "  AUTH0_MGMT_CLIENT_ID and AUTH0_MGMT_CLIENT_SECRET to skip this prompt."
        )
    cid = ask("AUTH0_MGMT_CLIENT_ID", "Management app Client ID: ")
    sec = ask("AUTH0_MGMT_CLIENT_SECRET", "Management app Client Secret: ", secret=True)
    try:
        a = Auth0(env["AUTH0_DOMAIN"], cid, sec)
    except (ApiError, urllib.error.URLError) as e:
        check("Management API token", False, str(e)[:160])
        return

    rs = {r["identifier"]: r for r in a.all("/resource-servers", "resource_servers")}
    for ident, _ in APIS:
        r = rs.get(ident)
        check(f"API {ident} exists (RS256)", bool(r) and r.get("signing_alg") == "RS256", "missing" if not r else r.get("signing_alg"))
        pol = ((r or {}).get("subject_type_authorization") or {}).get("user", {}).get("policy")
        if pol and pol != "allow_all" and ident in ("ibac-people", "ibac-console"):
            warn(f"API {ident} user access is '{pol}'", "logins may not get a token for it")

    apps = {c["name"]: c for c in a.all("/clients", "clients", fields="name,client_id,callbacks")}
    old = [n for n in OBSOLETE_APPS if n in apps]
    if old:
        warn("apps from an earlier run still exist", ", ".join(old))
    console = apps.get(CONSOLE_APP, {})
    check("Console app id matches shared-tenant.env", console.get("client_id") == env.get("CONSOLE_IDP_CLIENT_ID"))
    check("Console callback registered", f"{CONSOLE_URL}/auth/callback" in (console.get("callbacks") or []))
    check("CLI callback registered (person_token.py)", CLI_CALLBACK in (console.get("callbacks") or []))

    conn = (a.call("GET", "/connections", name=CONNECTION) or [{}])[0]
    try:
        enabled = [c["client_id"] for c in a.call("GET", f"/connections/{conn['id']}/clients").get("clients", [])]
    except (ApiError, KeyError):
        enabled = conn.get("enabled_clients") or []
    check(f"Console can log in with {CONNECTION}", console.get("client_id") in enabled)

    bad = []
    for uid, email, _ in USERS:
        try:
            u = a.call("GET", "/users/" + urllib.parse.quote(f"auth0|{uid}", safe=""))
            if u.get("email") != email or not u.get("email_verified"):
                bad.append(f"{email} (email/verified)")
        except ApiError as e:
            bad.append(f"{email} ({'missing' if e.status == 404 else e.status})")
    check(f"all {len(USERS)} demo users exist with the dataset's ids", not bad, "; ".join(bad[:5]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env", nargs="?", default="shared-tenant.env")
    ap.add_argument("--admin", action="store_true", help="also check users, APIs and login settings")
    args = ap.parse_args()
    if not os.path.exists(args.env):
        sys.exit(f"error: {args.env} not found")
    env = load_env(args.env)

    root = tenant_checks(env)
    if args.admin:
        admin_checks(env)

    failed = results.count(False)
    print(f"\n{len(results) - failed} passed, {failed} failed")
    here = os.path.dirname(os.path.abspath(__file__))
    tool = os.path.normpath(os.path.join(here, "..", "..", "scripts", "person_token.py"))
    print(
        "\nLast check: log in as a person. This opens your browser; log in with the demo password:\n"
        f"  python3 {tool} millicent --env {args.env} --claims\n"
        'Done when it prints "sub": "auth0|69c410bfb501d3a02bd01ea2".'
    )
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
