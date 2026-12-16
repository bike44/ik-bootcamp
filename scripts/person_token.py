#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Get a demo person's access token in the terminal: Authorization Code + PKCE.

Opens your browser at the Auth0 login page (with the person's email filled in),
catches the redirect on http://localhost:8400/callback, and exchanges the code
for an access token, the same flow the demo consoles use.

  person_token.py millicent                       print the token (for $(...))
  person_token.py millicent --claims              print the decoded claims instead
  person_token.py vivienne --audience ibac-console
  person_token.py cookie@malhotra.com --out /tmp/cookie.jwt

The person can be a first name from the cast or an email. --audience is
ibac-people (Lab 6, the default) or ibac-console (Labs 3–5). Values come from
shared-tenant.env ($WORK/shared-tenant.env, or --env). Only the token (or the
claims) goes to stdout; everything else goes to stderr.

Python 3.8+, standard library only.
"""

import argparse
import base64
import hashlib
import http.server
import json
import os
import secrets
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "prerequisites", "auth0"))
try:
    from setup_auth0 import CLI_CALLBACK, CONNECTION, USERS  # one source of truth for the cast
except ImportError:
    CLI_CALLBACK, CONNECTION, USERS = "http://localhost:8400/callback", "Username-Password-Authentication", []


def say(msg):
    print(msg, file=sys.stderr, flush=True)


def load_env(path):
    env = {}
    with open(os.path.expanduser(path)) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


def email_for(person):
    if "@" in person:
        return person
    p = person.lower()
    for _, email, name in USERS:
        if name.lower().split()[0] == p or email.split("@")[0].split(".")[0] == p:
            return email
    sys.exit(f"unknown person '{person}': use an email, or a first name from reference/cheatsheet.md")


def b64url(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("person")
    ap.add_argument("--audience", default="ibac-people")
    ap.add_argument("--env", default=os.path.join(os.environ.get("WORK", "~/ik-bootcamp"), "shared-tenant.env"))
    ap.add_argument("--claims", action="store_true", help="print the decoded claims, not the token")
    ap.add_argument("--out", help="write the token to this file (mode 600) instead of stdout")
    ap.add_argument("--no-browser", action="store_true", help="print the login URL instead of opening it")
    ap.add_argument("--show-url", action="store_true", help="also print the login URL (for debugging)")
    a = ap.parse_args()

    env = load_env(a.env)
    domain = env["AUTH0_DOMAIN"]
    root = f"{os.environ.get('AUTH0_SCHEME', 'https')}://{domain}"  # AUTH0_SCHEME: tests only
    client_id, client_secret = env["CONSOLE_IDP_CLIENT_ID"], env["CONSOLE_IDP_CLIENT_SECRET"]
    email = email_for(a.person)
    redirect = urllib.parse.urlparse(CLI_CALLBACK)

    verifier = b64url(secrets.token_bytes(32))
    challenge = b64url(hashlib.sha256(verifier.encode()).digest())
    state = b64url(secrets.token_bytes(16))
    result = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            if u.path != redirect.path:
                self.send_response(404)
                self.end_headers()
                return
            q = urllib.parse.parse_qs(u.query)
            result.update({k: v[0] for k, v in q.items()})
            ok = "code" in result and result.get("state") == state
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            msg = "Logged in. You can close this tab." if ok else f"Login failed: {result.get('error_description') or result}"
            self.wfile.write(f"<html><body style='font-family:sans-serif'><h3>{msg}</h3></body></html>".encode())
            threading.Thread(target=server.shutdown, daemon=True).start()

    try:
        server = http.server.HTTPServer((redirect.hostname, redirect.port), Handler)
    except OSError:
        sys.exit(f"port {redirect.port} is in use; free it and try again")

    url = f"{root}/authorize?" + urllib.parse.urlencode(
        {
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": CLI_CALLBACK,
            "scope": "openid profile email",
            "audience": a.audience,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": state,
            "login_hint": email,
            "prompt": "login",  # always ask, so you can switch people
        }
    )
    # Ask Auth0 first, without following the redirect: a bad client id or callback
    # shows up here as a clear message instead of an error page in the browser.
    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    try:
        urllib.request.build_opener(_NoRedirect).open(url, timeout=20)
        location = ""
    except urllib.error.HTTPError as e:
        location = e.headers.get("Location", "") if e.code in (301, 302, 303) else f"HTTP {e.code}"
    except urllib.error.URLError as e:
        sys.exit(f"cannot reach {domain}: {e.reason}")
    if "login" not in location or "error" in location:
        detail = urllib.parse.unquote_plus(location)
        sys.exit(
            f"Auth0 refused the login request ({detail[:200]}).\n"
            f"Check that {a.env} is the current shared-tenant.env: a client id from an older\n"
            "setup gives 'unknown client', a missing callback gives 'callback URL mismatch'."
        )

    say(f"Log in as {email} (audience {a.audience}) in your browser.")
    if a.show_url:
        say(f"Login URL:\n  {url}")
    if a.no_browser or not webbrowser.open(url):
        say(f"Open this URL:\n  {url}")
    server.serve_forever()

    if result.get("state") != state or "code" not in result:
        sys.exit(f"login failed: {result.get('error_description') or result.get('error') or 'no code returned'}")

    body = urllib.parse.urlencode(
        {
            "grant_type": "authorization_code",
            "client_id": client_id,
            "client_secret": client_secret,  # the Console app is a confidential client; PKCE still applies
            "code": result["code"],
            "code_verifier": verifier,
            "redirect_uri": CLI_CALLBACK,
        }
    ).encode()
    req = urllib.request.Request(f"{root}/oauth/token", data=body, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            token = json.load(r)["access_token"]
    except urllib.error.HTTPError as e:
        sys.exit(f"token exchange failed: HTTP {e.code} {e.read().decode()[:300]}")

    if a.claims:
        seg = token.split(".")[1]
        print(json.dumps(json.loads(base64.urlsafe_b64decode(seg + "=" * (-len(seg) % 4))), indent=2))
    elif a.out:
        with open(a.out, "w") as f:
            f.write(token)
        os.chmod(a.out, 0o600)
        say(f"token written to {a.out}")
    else:
        print(token)


if __name__ == "__main__":
    main()
