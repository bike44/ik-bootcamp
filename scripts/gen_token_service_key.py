#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["cryptography"]
# ///
"""Create token-service/token-service.yaml for a2a/ibac-demo (Lab 3, reused in Lab 4).

intent-ibac-gateway has `make keys` for this; ibac-demo does not, so this
script does the same job:

  * generates a fresh RSA-2048 signing key as a JWK (private part included)
  * generates the client secret the gateways present to the Token Service
  * copies token-service.example.yaml -> token-service.yaml, filling in the key,
    the secret and your Auth0 tenant domain (replacing 1st.eu.auth0.com)
  * prints TOKEN_SERVICE_CLIENT_SECRET (for ibac-demo/.env) and
    TOKEN_SERVICE_PUBLIC_JWK (for instant-stack/.env, before provisioning)

Usage (from a2a/ibac-demo):
  python3 $BOOTCAMP/scripts/gen_token_service_key.py --auth0-domain <tenant>.eu.auth0.com [--force]
  python3 $BOOTCAMP/scripts/gen_token_service_key.py --reprint
      prints the two values again from an existing token-service.yaml (no new
      key, no cryptography needed), e.g. if ibac-demo-keys.out was overwritten

Requires: cryptography. With uv, `uv run gen_token_service_key.py ...` installs it
for you. Without uv, run it with a Python that has cryptography installed
(Lab 0 sets up $WORK/.venv for this).
"""

import argparse
import base64
import json
import re
import secrets
import sys
import uuid
from pathlib import Path

PRIVATE_FIELDS = ("d", "p", "q", "dp", "dq", "qi")


def b64u(n: int) -> str:
    raw = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def print_values(out, client_secret, public):
    print(f"Wrote {out}\n" if out else "")
    print("# ---> a2a/ibac-demo/.env")
    print(f"TOKEN_SERVICE_CLIENT_SECRET={client_secret}\n")
    print("# ---> instant-stack/.env (before Provision everything)")
    print(f"TOKEN_SERVICE_PUBLIC_JWK={json.dumps(public, separators=(',', ':'))}")


def reprint(out):
    if not out.exists():
        sys.exit(
            f"{out.resolve()} not found (you're in {Path.cwd()}).\n"
            "  Run this from a2a/ibac-demo, or pass --dir <path>/a2a/ibac-demo/token-service.\n"
            "  If the file doesn't exist anywhere, Step 1 never ran: generate a new key with --auth0-domain."
        )
    secret, first_key = None, None
    for line in out.read_text().splitlines():
        t = line.strip()
        m = re.match(r"""client_secret:\s*["']([^"']+)["']""", t)
        if secret is None and m:
            secret = m.group(1)
        if first_key is None and t.startswith("- '{") and '"kty":"RSA"' in t.replace(" ", ""):
            first_key = json.loads(t[3:-1])
    if not secret or not first_key or "n" not in first_key:
        sys.exit(f"{out} has no client secret or signing key - generate it again with --force")
    public = {k: v for k, v in first_key.items() if k not in PRIVATE_FIELDS}
    print_values(None, secret, public)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--auth0-domain", help="e.g. my-tenant.eu.auth0.com")
    ap.add_argument("--reprint", action="store_true", help="print the values again from an existing token-service.yaml")
    ap.add_argument("--dir", default="token-service", type=Path, help="ibac-demo's token-service folder")
    ap.add_argument("--force", action="store_true", help="overwrite an existing token-service.yaml")
    a = ap.parse_args()

    example = a.dir / "token-service.example.yaml"
    out = a.dir / "token-service.yaml"
    if a.reprint:
        return reprint(out)
    if not a.auth0_domain:
        ap.error("--auth0-domain is required (or use --reprint)")
    if not example.exists():
        sys.exit(f"{example.resolve()} not found (you're in {Path.cwd()}). Run this from a2a/ibac-demo, or pass --dir")
    if out.exists() and not a.force:
        sys.exit(
            f"{out} exists. To print its values again: --reprint. "
            "To replace the key: --force (then the public JWK in your project must be updated too)"
        )

    from cryptography.hazmat.primitives.asymmetric import rsa

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pn, pr = key.public_key().public_numbers(), key.private_numbers()
    kid = f"ibac-demo-{uuid.uuid4().hex[:8]}"
    public = {"kty": "RSA", "n": b64u(pn.n), "e": b64u(pn.e), "alg": "RS256", "kid": kid, "use": "sig"}
    private = dict(
        public,
        d=b64u(pr.d),
        p=b64u(pr.p),
        q=b64u(pr.q),
        dp=b64u(pr.dmp1),
        dq=b64u(pr.dmq1),
        qi=b64u(pr.iqmp),
    )
    client_secret = secrets.token_urlsafe(32)

    text = example.read_text()
    old_key_line = next(line for line in text.splitlines() if line.strip().startswith("- '{\"alg\":\"RS256\""))
    indent = old_key_line[: len(old_key_line) - len(old_key_line.lstrip())]
    text = text.replace(old_key_line, f"{indent}- '{json.dumps(private, separators=(',', ':'))}'")
    text = text.replace('client_secret: ""', f'client_secret: "{client_secret}"', 1)
    text = text.replace("1st.eu.auth0.com", a.auth0_domain.strip().rstrip("/"))
    out.write_text(text)
    out.chmod(0o600)

    print_values(out, client_secret, public)


if __name__ == "__main__":
    main()
