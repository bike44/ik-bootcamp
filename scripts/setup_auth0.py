#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Configure an Auth0 tenant for the IndyKite bootcamp demos.

Creates (and on re-runs, only adds what is missing):

  APIs           ibac-people, ibac-console, ibac-agents, intent_agent
  Web app        Console  (callback http://localhost:3300/auth/callback)
  M2M apps       6 agent apps, each used by one gateway of a2a/ibac-demo and
                 one of a2a/intent-ibac-gateway, plus the Intent Agent's
                 introspection client (8 apps in all: fits a free tenant)
  Users          the 26 demo people, with the user ids the IndyKite datasets
                 expect, all sharing the password you choose

and writes shared-tenant.env with every value the labs need.

Usage:
  python3 setup_auth0.py

It asks for the tenant domain, the client id and secret of your Management API
application, and the demo password. To run without prompts, set
AUTH0_DOMAIN, AUTH0_MGMT_CLIENT_ID, AUTH0_MGMT_CLIENT_SECRET and
DEMO_PASSWORD in the environment.

Options:
  --out FILE           where to write the env file (default shared-tenant.env)
  --reset              start over: delete everything this setup created (demo
                       users, the four APIs, this setup's apps and Auth0's
                       Default App), then create it all fresh. Never touches
                       the app you log in with. Asks you to type the domain
                       first. Needs delete:users, delete:resource_servers
                       and delete:clients.
  --reset-passwords    set every demo user's password again
  --recreate-apps      delete this setup's applications (and Auth0's Default App)
                       first, then create them fresh. Needs delete:clients.

Python 3.8+, standard library only.
"""

import argparse
import getpass
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

CONNECTION = "Username-Password-Authentication"
CONSOLE_URL = "http://localhost:3300"
# Loopback callback for scripts/person_token.py (a person's token in the terminal, via PKCE)
CLI_CALLBACK = "http://localhost:8400/callback"

APIS = [
    ("ibac-people", "IBAC people"),
    ("ibac-console", "IBAC console"),
    ("ibac-agents", "IBAC agents"),
    ("intent_agent", "Intent Agent"),
]

AGENT_APIS = ["ibac-agents", "intent_agent"]

# Auth0 free tenants allow 10 applications, so the two demos share their agent
# apps. That is safe: each demo is its own IndyKite project, and an agent's
# identity only has to be unique within one demo's delegation chains.
# (application name, [(env prefix, instant-stack AUTH0_SUB_ key), ...], APIs it may call)
#   first role: a2a/ibac-demo, second role: a2a/intent-ibac-gateway
M2M_APPS = [
    ("IBAC Orchestrator", [("ORCHESTRATOR", "AUTH0_SUB_ORCHESTRATOR"), ("TRADING_DESK", "AUTH0_SUB_TRADING_DESK")], AGENT_APIS),
    ("IBAC Retriever", [("RETRIEVER", "AUTH0_SUB_RETRIEVER"), ("SUPPORT_DESK", "AUTH0_SUB_SUPPORT_DESK")], AGENT_APIS),
    ("Weather", [("WEATHER", "AUTH0_SUB_WEATHER")], AGENT_APIS),  # Weather in both demos
    ("IBAC Analyst", [("ANALYST", "AUTH0_SUB_ANALYST"), ("BILLING", "AUTH0_SUB_BILLING")], AGENT_APIS),
    ("IBAC MCP", [("MCP", "AUTH0_SUB_MCP"), ("PEOPLE_DIRECTORY", "AUTH0_SUB_PEOPLE_DIRECTORY")], AGENT_APIS),
    ("IBAC ERP MCP", [("ERP_MCP", "AUTH0_SUB_ERP"), ("WORKFLOW_RUNNER", "AUTH0_SUB_WORKFLOW_RUNNER")], AGENT_APIS),
    ("Intent Agent Introspection", [("INTENT_INTROSPECT", None)], ["ibac-agents"]),
]

# Gateways of the optional Drive and CRM profiles get no app. The ibac dataset
# still names them, so instant-stack gets placeholder subjects for them.
PLACEHOLDER_SUBS = {"AUTH0_SUB_DRIVE": "unused-drive-mcp@clients", "AUTH0_SUB_CRM": "unused-crm@clients"}

# Apps an earlier version of this script created. Delete them to free slots.
OBSOLETE_APPS = ["IBAC Drive MCP", "IBAC CRM", "Trading Desk", "Support Desk", "Billing", "People Directory", "Workflow Runner"]

CONSOLE_APP = "Console"

# (Auth0 user id, email, name). The token sub is auth0|<user id>, which must
# equal the Person external_id in instant-stack data/ibac and data/intent-ibac.
USERS = [
    ("69c40e05815a0ecf477c134b", "apicall@jacksonlee.com", "ApiCall Jackson-Lee"),
    ("69c407f3b501d3a02bd0151e", "bambi@stardust.com", "Bambi Stardust"),
    ("69c44ee97dc076f0d05f0280", "berengar@doomington.com", "Berengar Doomington"),
    ("69c40c7b92e98aebbeafe019", "betatest@mcallister.com", "BetaTest McAllister"),
    ("69c4d4884fccfa890876e0a9", "beulah@doomington.com", "Beulah Doomington"),
    ("69c413eab4187d1438819098", "cashmere.wifi@malhotra.com", "Cashmere WiFi Malhotra"),
    ("69c3ec26b8338328f1511c88", "cookie@malhotra.com", "Cookie Malhotra"),
    ("69c3ee8cb9ed562744ff9326", "cornelius@pickleworth.com", "Cornelius Pickleworth"),
    ("69c41000db4ea22197e9cbf2", "eustorgio@rodriguez.com", "Eustorgio Rodriguez"),
    ("69c49d081321b6f2eb673142", "filogonio@rodriguez.com", "Filogonio Rodriguez"),
    ("6aee62c9f745e80a6c6d0455", "harshvardhan@malhotra.com", "Harshvardhan Malhotra"),
    ("69c470355a23140537489495", "humperdinck@doomington.com", "Humperdinck Doomington"),
    ("69c468a50f049ba11497a5f5", "major@issue.com", "Major Issue"),
    ("69c4129b0ba356c7db9f91ab", "marmaduke@doomington.com", "Marmaduke Doomington"),
    ("69c408f6e7fb3585804a7077", "mild@concern.com", "Mild Concern"),
    ("69c410bfb501d3a02bd01ea2", "millicent@contextsworth.com", "Millicent Contextsworth"),
    ("69c4a309ce3b6c018d65332a", "mortimer@pickleworth.com", "Mortimer Pickleworth"),
    ("69c4e2e5139001432a0a9ffb", "murong.feixue@tianyu.com", "Murong Feixue Tianyu"),
    ("6aee627c0299bcfe815aba43", "percival@contextsworth.com", "Percival Contextsworth"),
    ("69c4bc0581602191ddbf2a90", "petronila@rodriguez.com", "Petronila Rodriguez"),
    ("69c40e7a92e98aebbeafe223", "preston@capitalworth.com", "Preston Capitalworth"),
    ("69c4556700bdb8e2f628d381", "quarterlyreturns@capitalworth.com", "Quarterly-Returns Capitalworth"),
    ("69c46a11e52080654279b72c", "synergy.maximillian@capitalworth.com", "Synergy Maximillian Capitalworth"),
    ("69c4e616c7f64bc45838a6b1", "tokenina@contextsworth.com", "Tokenina Contextsworth"),
    ("69c40d640ba356c7db9f8c8d", "vivienne@boardroom.com", "Vivienne Boardroom"),
    ("69c4e83e0e9ee78af8a1d863", "wilfred@pickleworth.com", "Wilfred Pickleworth"),
]


class ApiError(Exception):
    def __init__(self, status, body, what):
        self.status, self.body, self.what = status, body, what
        super().__init__(f"{what} -> HTTP {status}: {body}")


class Auth0:
    def __init__(self, domain, client_id, client_secret):
        scheme = os.environ.get("AUTH0_SCHEME", "https")  # tests only
        self.root = f"{scheme}://{domain}"
        self.base = f"{self.root}/api/v2"
        self.token = None
        tok = self._send(
            "POST",
            f"{self.root}/oauth/token",
            {
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
                "audience": f"https://{domain}/api/v2/",
            },
        )
        self.token = tok["access_token"]

    def _send(self, method, url, body=None):
        data = json.dumps(body).encode() if body is not None else None
        for attempt in range(6):
            req = urllib.request.Request(url, data=data, method=method)
            req.add_header("Content-Type", "application/json")
            if self.token:
                req.add_header("Authorization", f"Bearer {self.token}")
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    raw = r.read().decode()
                    return json.loads(raw) if raw else None
            except urllib.error.HTTPError as e:
                raw = e.read().decode()
                if e.code == 429 and attempt < 5:  # rate limited: back off and retry
                    reset = e.headers.get("x-ratelimit-reset")
                    wait = max(1.0, float(reset) - time.time()) if reset else 2.0**attempt
                    time.sleep(min(wait, 30))
                    continue
                raise ApiError(e.code, raw, f"{method} {url}") from None
        raise ApiError(429, "rate limited", f"{method} {url}")

    def call(self, method, path, body=None, **params):
        q = f"?{urllib.parse.urlencode(params)}" if params else ""
        return self._send(method, f"{self.base}{path}{q}", body)

    def all(self, path, key, **params):
        out, page = [], 0
        while True:
            data = self.call("GET", path, page=page, per_page=100, include_totals="true", **params)
            out += data[key]
            if not data[key] or len(out) >= data["total"]:
                return out
            page += 1


def ensure_apis(a):
    have = {rs["identifier"] for rs in a.all("/resource-servers", "resource_servers")}
    for ident, name in APIS:
        if ident in have:
            print(f"  = API   {ident}")
            continue
        body = {"identifier": ident, "name": name, "signing_alg": "RS256", "token_lifetime": 86400}
        try:  # newer tenants: let users get tokens for the API from any app
            a.call(
                "POST",
                "/resource-servers",
                dict(
                    body,
                    subject_type_authorization={
                        "user": {"policy": "allow_all"},
                        "client": {"policy": "require_client_grant"},
                    },
                ),
            )
        except ApiError as e:
            if e.status != 400:
                raise
            a.call("POST", "/resource-servers", body)
        print(f"  + API   {ident}")


def delete_apps(a, own_client_id):
    managed = {CONSOLE_APP, "Default App", *OBSOLETE_APPS, *(name for name, _, _ in M2M_APPS)}
    for c in a.all("/clients", "clients", fields="name,client_id"):
        # Only apps this setup owns, never the app the script is logged in with.
        if c["name"] in managed and c["client_id"] != own_client_id:
            a.call("DELETE", f"/clients/{c['client_id']}")
            print(f"  - app   {c['name']}")


def delete_users(a):
    for uid, email, _ in USERS:
        try:
            a.call("DELETE", "/users/" + urllib.parse.quote(f"auth0|{uid}", safe=""))
            print(f"  - user  {email}")
        except ApiError as e:
            if e.status != 404:
                raise


def delete_apis(a):
    ours = {ident for ident, _ in APIS}
    for r in a.all("/resource-servers", "resource_servers"):
        if r.get("identifier") in ours and not r.get("is_system"):
            a.call("DELETE", f"/resource-servers/{r['id']}")
            print(f"  - api   {r['identifier']}")


def ensure_apps(a):
    have = {c["name"]: c for c in a.all("/clients", "clients", fields="name,client_id")}
    old = [n for n in OBSOLETE_APPS if n in have]
    if old:
        print(f"  ! delete these apps from an earlier run to free slots: {', '.join(old)}")

    def ensure(name, body):
        if name in have:
            print(f"  = app   {name}")
        else:
            have[name] = a.call("POST", "/clients", dict(body, name=name))
            print(f"  + app   {name}")
        return have[name]

    console = ensure(
        CONSOLE_APP,
        {
            "app_type": "regular_web",
            "callbacks": [f"{CONSOLE_URL}/auth/callback", CLI_CALLBACK],
            "allowed_logout_urls": [f"{CONSOLE_URL}/"],
            "web_origins": [CONSOLE_URL],
            "grant_types": ["authorization_code", "refresh_token"],
            "oidc_conformant": True,
            "token_endpoint_auth_method": "client_secret_post",
        },
    )
    ensure_callbacks(a, console)
    m2m = {}
    for name, roles, apis in M2M_APPS:
        c = ensure(
            name,
            {
                "app_type": "non_interactive",
                "grant_types": ["client_credentials"],
                "token_endpoint_auth_method": "client_secret_post",
            },
        )
        for aud in apis:
            try:
                a.call("POST", "/client-grants", {"client_id": c["client_id"], "audience": aud, "scope": []})
            except ApiError as e:
                if e.status != 409:  # 409 = already granted
                    raise
        m2m[name] = (c, roles)
    return console, m2m


def ensure_callbacks(a, console):
    """Console apps from an earlier run lack the CLI callback: add it."""
    want = [f"{CONSOLE_URL}/auth/callback", CLI_CALLBACK]
    have = a.call("GET", f"/clients/{console['client_id']}", fields="callbacks").get("callbacks") or []
    missing = [u for u in want if u not in have]
    if not missing:
        return
    try:
        a.call("PATCH", f"/clients/{console['client_id']}", {"callbacks": have + missing})
        print(f"  ~ app   {CONSOLE_APP}: added callback {', '.join(missing)}")
    except ApiError as e:
        if e.status != 403:
            raise
        print(
            f"  ! {CONSOLE_APP} is missing callback {', '.join(missing)}. Give bootcamp-provisioner the\n"
            "    update:clients permission and run again, or run with --recreate-apps."
        )


def enable_login(a, client_id):
    conns = a.call("GET", "/connections", name=CONNECTION)
    if not conns:
        sys.exit(f"error: the database connection '{CONNECTION}' does not exist in this tenant")
    conn = conns[0]
    try:  # current API
        a.call("PATCH", f"/connections/{conn['id']}/clients", [{"client_id": client_id, "status": True}])
    except ApiError:  # older tenants
        enabled = set(conn.get("enabled_clients") or []) | {client_id}
        a.call("PATCH", f"/connections/{conn['id']}", {"enabled_clients": sorted(enabled)})
    print(f"  = login {CONNECTION} enabled for {CONSOLE_APP}")


def tenant_password_policy(a):
    """Describe the tenant's own password settings (read:connections), to explain a rejection."""
    try:
        conn = a.call("GET", "/connections", name=CONNECTION)[0]
    except Exception:
        return "(could not read the tenant's password settings)\n"
    o = conn.get("options") or {}
    keys = [k for k in sorted(o) if "password" in k.lower() or k in ("passwordPolicy",)]
    lines = [f"  {k}: {json.dumps(o[k])}" for k in keys]
    return ("Your tenant's password settings (" + CONNECTION + "):\n" + "\n".join(lines) + "\n") if lines else \
        ("Your tenant uses Auth0's newer password policy; its minimum length is 15 unless you changed it.\n"
         "See or change it, and try a password in its tester: Authentication > Database > " + CONNECTION +
         " > Authentication Methods > Password > Configure.\n"
         "For a long enough suggestion: python3 \"$BOOTCAMP/scripts/make_password.py\" 15\n")


def ensure_users(a, password, reset):
    for uid, email, name in USERS:
        first, _, last = name.partition(" ")
        body = {
            "connection": CONNECTION,
            "user_id": uid,
            "email": email,
            "email_verified": True,
            "verify_email": False,
            "password": password,
            "name": name,
            "given_name": first,
            "family_name": last or first,
        }
        try:
            a.call("POST", "/users", body)
            print(f"  + user  {email}")
        except ApiError as e:
            if e.status == 409:
                if reset:
                    a.call("PATCH", "/users/" + urllib.parse.quote(f"auth0|{uid}", safe=""), {"password": password})
                    print(f"  ~ user  {email} (password reset)")
                else:
                    print(f"  = user  {email}")
            elif e.status == 400 and "assword" in e.body:
                sys.exit(f"error: Auth0 rejected the password: {e.body}\n{tenant_password_policy(a)}"
                         "Choose a password that meets these settings and run again.")
            else:
                raise


def write_env(path, domain, password, console, m2m, secrets):
    def sec(c):
        return secrets.get(c["client_id"]) or c.get("client_secret", "")

    lines = [
        "# Auth0 tenant for the IndyKite bootcamp. SECRET - do not commit or share in chat.",
        f"AUTH0_DOMAIN={domain}",
        f"AUTH0_ISSUER=https://{domain}/",
        f"DEMO_PASSWORD={password}",
        "",
        "# Console login (both demos)",
        f"CONSOLE_IDP_CLIENT_ID={console['client_id']}",
        f"CONSOLE_IDP_CLIENT_SECRET={sec(console)}",
        f"CHATBOT_IDP_CLIENT_ID={console['client_id']}",
        f"CHATBOT_IDP_CLIENT_SECRET={sec(console)}",
        "",
        "# Agent gateways (each app serves one gateway per demo)",
    ]
    for c, roles in m2m.values():
        for prefix, _ in roles:
            if prefix != "INTENT_INTROSPECT":
                lines += [f"{prefix}_IDP_CLIENT_ID={c['client_id']}", f"{prefix}_IDP_CLIENT_SECRET={sec(c)}"]
    ii = m2m["Intent Agent Introspection"][0]
    lines += [
        "",
        "# Intent Agent introspection client (both demos)",
        f"INTENT_INTROSPECT_CLIENT_ID={ii['client_id']}",
        f"INTENT_INTROSPECT_CLIENT_SECRET={sec(ii)}",
        "",
        "# instant-stack .env: agent subjects",
    ]
    lines += [f"{k}={c['client_id']}@clients" for c, roles in m2m.values() for _, k in roles if k]
    lines += [f"{k}={v}" for k, v in PLACEHOLDER_SUBS.items()]
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    os.chmod(path, 0o600)


def password_problems(pw):
    """Check against Auth0's strictest preset policy (Excellent), a 12-character floor
    (tenants may require more), and 'no personal data'. Returns a list of problems (empty = fine)."""
    probs = []
    if len(pw) < 12:
        probs.append("at least 12 characters (your tenant may require more: 15 on a new tenant)")
    kinds = sum([any(c.islower() for c in pw), any(c.isupper() for c in pw),
                 any(c.isdigit() for c in pw), any(not c.isalnum() for c in pw)])
    if kinds < 3:
        probs.append("at least 3 of: lower case, upper case, number, symbol")
    if re.search(r"(.)\1\1", pw):
        probs.append("no character 3 times in a row (like 111 or aaa)")
    low = pw.lower()
    parts = set()
    for _, email, name in USERS:
        parts.update(w for w in re.split(r"[^a-z]+", name.lower() + " " + email.split("@")[0].lower()) if len(w) >= 4)
    hit = sorted(w for w in parts if w in low)
    if hit:
        probs.append("none of the demo people's names (found: " + ", ".join(hit) + ")")
    return probs


def ask(env, prompt, secret=False):
    v = os.environ.get(env, "").strip()
    while not v:
        v = (getpass.getpass if secret else input)(prompt).strip()
    return v


def main():
    ap = argparse.ArgumentParser(description="Configure an Auth0 tenant for the IndyKite bootcamp demos.")
    ap.add_argument("--out", default="shared-tenant.env")
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--reset-passwords", action="store_true")
    ap.add_argument("--recreate-apps", action="store_true")
    args = ap.parse_args()

    domain = ask("AUTH0_DOMAIN", "Auth0 domain (e.g. my-tenant.eu.auth0.com): ")
    domain = re.sub(r"^https?://", "", domain).rstrip("/")
    if args.reset:
        print(f"--reset deletes the 26 demo users, the APIs {', '.join(i for i, _ in APIS)} and this setup's apps")
        print(f"in {domain}, then creates them again. Client ids and secrets change.")
        if input(f"Type the domain to confirm ({domain}): ").strip() != domain:
            sys.exit("Not confirmed; nothing changed.")
    client_id = ask("AUTH0_MGMT_CLIENT_ID", "Management app Client ID: ")
    client_secret = ask("AUTH0_MGMT_CLIENT_SECRET", "Management app Client Secret: ", secret=True)
    password = os.environ.get("DEMO_PASSWORD", "")
    if password and password_problems(password):
        sys.exit("error: DEMO_PASSWORD would be rejected by Auth0. It needs: " + "; ".join(password_problems(password)))
    while not password:
        p1 = getpass.getpass("Password for all demo users: ")
        probs = password_problems(p1)
        if probs:
            print("Auth0 would reject that password. It needs:\n  - " + "\n  - ".join(probs))
            print("Tip: python3 \"$BOOTCAMP/scripts/make_password.py\" suggests one.")
            continue
        if p1 == getpass.getpass("Repeat password: "):
            password = p1
        else:
            print("Passwords differ - try again.")

    try:
        a = Auth0(domain, client_id, client_secret)
    except (ApiError, urllib.error.URLError) as e:
        sys.exit(f"error: could not get a Management API token. Check the domain, client id and secret.\n{e}")

    try:
        if args.reset:
            print("Deleting")
            delete_apps(a, client_id)
            delete_users(a)
            delete_apis(a)
        print("APIs")
        ensure_apis(a)
        print("Applications")
        if args.recreate_apps and not args.reset:
            delete_apps(a, client_id)
        console, m2m = ensure_apps(a)
        enable_login(a, console["client_id"])
        print("Users")
        ensure_users(a, password, args.reset_passwords)
        # Read the apps again so the secrets of apps from an earlier run are included.
        secrets = {
            c["client_id"]: c.get("client_secret", "")
            for c in a.all("/clients", "clients", fields="client_id,client_secret")
        }
    except ApiError as e:
        if "too_many_entities" in e.body:
            sys.exit(
                "error: the tenant's application limit is reached.\n"
                "Delete apps this setup doesn't use (Applications → Applications), e.g. the 'Default App'\n"
                "and any listed above with '!', then run again."
            )
        if e.status == 403 and e.what.startswith("DELETE"):
            sys.exit("error: --reset needs delete:clients, delete:users and delete:resource_servers on bootcamp-provisioner;\n"
                     "--recreate-apps needs delete:clients. Add them (Applications > APIs > Auth0 Management API >\n"
                     f"Machine to Machine Applications) and run again.\n{e}")
        if e.status == 403:
            sys.exit(f"error: missing Management API permission.\n{e}\nAdd the permissions listed in README.md.")
        sys.exit(f"error: {e}")

    write_env(args.out, domain, password, console, m2m, secrets)
    print(f"\nDone. Wrote {args.out}")


if __name__ == "__main__":
    main()
