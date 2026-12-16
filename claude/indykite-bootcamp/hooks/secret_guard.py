#!/usr/bin/env python3
"""PreToolUse guard: keep bootcamp secrets out of Claude's context.

Blocks (exit 2, reason on stderr):
  * Read / Grep of secret files: shared-tenant.env, any .env, secrets/,
    token-service.yaml, *keys.out
  * Bash commands that would print one of those files (cat, grep, sed, ...)
  * Bash commands that print generated secrets to the terminal
    (`make keys`, gen_token_service_key.py) unless the output is redirected
  * echo/printf/printenv of secret-looking variables

Everything else passes. This is a guard rail, not a sandbox: the ground rules
tell Claude the same thing, and fill_env.py is the sanctioned way to move values.
"""

import json
import re
import sys

SECRET_PATH = re.compile(
    r"(shared-tenant\.env|my-tenant\.env|(^|[/\s'\"=])\.env(?![.\w])|/secrets/|token-service\.yaml|keys\.out)"
)
NOT_SECRET = re.compile(r"(\.env\.example|\.example\.env|token-service\.(example|template)\.yaml)")
READERS = re.compile(
    r"(^|[\s;|&(`])(cat|less|more|head|tail|grep|egrep|rg|awk|sed|cut|sort|uniq|xxd|od|strings|diff|base64|bat|"
    r"vi|vim|nano|open|jq|yq|tr|nl|tac|python3?\s+-c|perl|ruby|node\s+-e)\b"
)
PRINTS_SECRETS = re.compile(r"(make\s+keys|gen_token_service_key\.py)")
ECHO_SECRET = re.compile(
    r"(^|[\s;|&])(echo|printf)\b[^;|&]*\$\{?\w*(SECRET|TOKEN|PASSWORD|API_KEY|CLIENT_KEY)\w*|(^|[\s;|&])(printenv|env)\s*($|[;|&])"
)


def block(reason):
    print(f"Blocked by the bootcamp secret guard: {reason}\n"
          "Use fill_env.py to move values (it prints key names only) and "
          "`fill_env.py FILE --check` to see which keys are set.", file=sys.stderr)
    sys.exit(2)


def is_secret(text):
    return bool(SECRET_PATH.search(text or "")) and not NOT_SECRET.search(text or "")


def main():
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        return
    tool = data.get("tool_name", "")
    inp = data.get("tool_input", {}) or {}

    if tool == "Read" and is_secret(inp.get("file_path", "")):
        block(f"{inp.get('file_path')} holds secrets and is not read into the conversation.")

    if tool == "Grep":
        target = " ".join(str(inp.get(k, "")) for k in ("path", "glob"))
        if is_secret(target):
            block("searching secret files is not allowed.")

    if tool == "Bash":
        cmd = inp.get("command", "")
        # The sanctioned tools may name secret files: drop those segments first.
        cmd = re.sub(r"[^;|&\n]*(fill_env|verify_auth0|setup_auth0)\.py[^;|&\n]*|[^;|&\n]*preflight\.sh[^;|&\n]*", " ", cmd)
        # A reader and a secret path in the same simple command (between ; | & newlines).
        for part in re.split(r"[;|&\n]+", cmd):
            if is_secret(part) and READERS.search(part):
                block("that command would print a secret file.")
        if PRINTS_SECRETS.search(cmd) and ">" not in cmd:
            block("that command prints generated secrets; redirect its output to a file "
                  "in the course folder (e.g. `make keys > $WORK/intent-ibac-keys.out 2>&1`).")
        if ECHO_SECRET.search(cmd):
            block("that command would print a secret variable.")


if __name__ == "__main__":
    main()
