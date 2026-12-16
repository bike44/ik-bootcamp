#!/usr/bin/env bash
# Pre-flight check for the IndyKite bootcamp (Lab 0).
# Usage: bash preflight.sh [path/to/shared-tenant.env]
set -u
ok=0; warn=0; fail=0
pass() { printf '  \033[32mOK\033[0m    %s\n' "$1"; ok=$((ok+1)); }
wrn()  { printf '  \033[33mWARN\033[0m  %s\n' "$1"; warn=$((warn+1)); }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; fail=$((fail+1)); }

echo "Tools"
command -v git >/dev/null && pass "git $(git --version | awk '{print $3}')" || bad "git not found"
if command -v docker >/dev/null; then
  pass "docker $(docker version --format '{{.Client.Version}}' 2>/dev/null)"
  docker info >/dev/null 2>&1 && pass "docker daemon running" || bad "docker daemon not reachable (start Docker Desktop)"
  docker compose version >/dev/null 2>&1 && pass "docker compose v2 $(docker compose version --short)" || bad "docker compose v2 missing"
else
  bad "docker not found"
fi
command -v make >/dev/null && pass "make" || bad "make not found"
if command -v python3 >/dev/null; then
  v=$(python3 -c 'import sys;print("%d.%d"%sys.version_info[:2])')
  python3 -c 'import sys;sys.exit(0 if sys.version_info>=(3,14) else 1)' && pass "python3 $v" || wrn "python3 $v (instant-stack's Pipfile requires 3.14)"
  if python3 -c 'import cryptography' 2>/dev/null; then pass "python: cryptography"
  elif command -v uv >/dev/null; then pass "python: cryptography (via uv run, Lab 3)"
  elif [ -x "${WORK:-$HOME/ik-bootcamp}/.venv/bin/python" ] && "${WORK:-$HOME/ik-bootcamp}/.venv/bin/python" -c 'import cryptography' 2>/dev/null; then pass "python: cryptography (in $WORK/.venv)"
  else wrn "python: cryptography missing - needed in Lab 3 (use uv run, or install it in a venv: see Lab 0)"; fi
else
  bad "python3 not found"
fi
if command -v pipenv >/dev/null; then pass "pipenv (runs instant-stack)"
elif command -v uv >/dev/null; then pass "uv (runs instant-stack with scripts/flask-apps-requirements.txt)"
else wrn "neither pipenv nor uv found - one is needed to run instant-stack (macOS: brew install pipenv)"; fi
command -v jq >/dev/null && pass "jq" || bad "jq missing (the labs use it to read and build JSON)"
command -v openssl >/dev/null && pass "openssl" || bad "openssl missing (Lab 4 uses it for a random secret)"

echo "Platform"
arch=$(uname -m)
if [ "$arch" = "arm64" ] || [ "$arch" = "aarch64" ]; then
  wrn "arm64 host: IndyKite images are linux/amd64 - they run under emulation (see troubleshooting: Apple Silicon)"
else
  pass "arch $arch"
fi
if command -v docker >/dev/null && docker info >/dev/null 2>&1; then
  mem=$(docker info --format '{{.MemTotal}}' 2>/dev/null || echo 0)
  gb=$((mem/1024/1024/1024))
  [ "$gb" -ge 8 ] && pass "Docker memory ${gb} GB" || wrn "Docker memory ${gb} GB (8 GB+ recommended; ibac-demo runs ~20 containers)"
fi

echo "Network"
for url in https://eu.api.indykite.com https://us.api.indykite.com https://hub.docker.com https://generativelanguage.googleapis.com https://github.com; do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 8 "$url")
  [ "$code" != "000" ] && pass "$url ($code)" || bad "$url unreachable (proxy/firewall?)"
done
if command -v docker >/dev/null && docker info >/dev/null 2>&1; then
  docker manifest inspect indykite/agent-gateway:latest >/dev/null 2>&1 \
    && pass "Docker Hub: indykite/agent-gateway visible" \
    || wrn "could not inspect indykite/agent-gateway (registry blocked, or not logged in)"
fi

echo "Ports (must be free)"
for p in 3300 8400 8302 9102 9881 9882 9884 9885 9886 9889 9901 9902 9903 9904 9905 9906 5000; do
  if (command -v lsof >/dev/null && lsof -iTCP:"$p" -sTCP:LISTEN >/dev/null 2>&1); then
    bad "port $p in use"
  fi
done
pass "port scan done (only conflicts are listed)"

if [ "${1:-}" != "" ]; then
  echo "Shared tenant"
  if [ ! -f "$1" ]; then
    bad "$1 not found - copy shared-tenant.env there (from whoever set up the Auth0 tenant)"
    echo; echo "Summary: $ok ok, $warn warnings, $fail failures"; exit 1
  fi
  # Plain (unexported) shell variables: enough for the curl checks below, and the
  # "Shell variables that would override a demo's .env" check must not see them.
  # shellcheck disable=SC1090
  . "$1"
  code=$(curl -s -o /tmp/ik_cc.json -w '%{http_code}' "https://${AUTH0_DOMAIN}/oauth/token" \
    -H 'content-type: application/json' \
    -d "{\"grant_type\":\"client_credentials\",\"client_id\":\"${TRADING_DESK_IDP_CLIENT_ID}\",\"client_secret\":\"${TRADING_DESK_IDP_CLIENT_SECRET}\",\"audience\":\"ibac-agents\"}")
  [ "$code" = "200" ] && pass "Auth0 client credentials for Trading Desk" || bad "Auth0 client credentials failed ($code): $(cat /tmp/ik_cc.json)"
  rm -f /tmp/ik_cc.json
  loc=$(curl -s -o /dev/null -w '%{redirect_url}' "https://${AUTH0_DOMAIN}/authorize?response_type=code&client_id=${CONSOLE_IDP_CLIENT_ID}&redirect_uri=http%3A%2F%2Flocalhost%3A3300%2Fauth%2Fcallback&scope=openid&audience=ibac-people&state=preflight")
  case "$loc" in
    *login*) case "$loc" in *error*) bad "Console login refused by Auth0 - is this shared-tenant.env current?";; *) pass "Console login app known to Auth0";; esac;;
    *) bad "Console login refused by Auth0 (unknown client?) - copy the current shared-tenant.env";;
  esac
fi

echo "Running demo stacks"
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  HUB_DIR="${HUB:-${WORK:-$HOME/ik-bootcamp}/developer-hub}"
  stacks=$(docker compose ls --format json 2>/dev/null | python3 -c '
import json, sys
try:
    for p in json.load(sys.stdin):
        for f in p.get("ConfigFiles", "").split(","):
            if "intent-ibac-gateway" in f or "ibac-demo" in f:
                print(p["Name"] + "\t" + f.rsplit("/", 1)[0])
                break
except Exception:
    pass')
  if [ -z "$stacks" ]; then
    pass "no demo stack running"
  else
    real_hub=$(cd "$HUB_DIR" 2>/dev/null && pwd -P)
    while IFS="$(printf '\t')" read -r name dir; do
      case "$(cd "$dir" 2>/dev/null && pwd -P)/" in
        "$real_hub"/*) pass "$name runs from \$HUB ($dir)" ;;
        *) bad "$name runs from $dir, not from \$HUB ($HUB_DIR). Edits under \$HUB won't reach it: run 'make down' (or 'docker compose down') in $dir" ;;
      esac
    done <<EOF2
$stacks
EOF2
  fi
else
  wrn "docker not running, skipped"
fi

echo "Shell variables that would override a demo's .env"
HUB_DIR="${HUB:-${WORK:-$HOME/ik-bootcamp}/developer-hub}"
shadow=""
for envfile in "$HUB_DIR"/a2a/intent-ibac-gateway/.env "$HUB_DIR"/a2a/ibac-demo/.env "${WORK:-$HOME/ik-bootcamp}/shared-tenant.env"; do
  [ -f "$envfile" ] || continue
  for k in $(sed -n 's/^\([A-Za-z_][A-Za-z0-9_]*\)=.*/\1/p' "$envfile" | sort -u); do
    if printenv "$k" >/dev/null 2>&1; then
      case " $shadow " in *" $k "*) ;; *) shadow="$shadow $k" ;; esac
    fi
  done
done
if [ -z "$shadow" ]; then
  pass "none (docker compose will use the .env files)"
else
  bad "set in this shell:$shadow. docker compose uses these instead of .env. Open a new terminal (or unset them), then restart the stack"
fi

SECRETS="${WORK:-$HOME/ik-bootcamp}/secrets/indykite.env"
echo "Your secrets ($SECRETS)"
if [ -f "$SECRETS" ]; then
  for k in URL_ENDPOINTS ORGANIZATION_ID SA_TOKEN; do
    grep -q "^$k=..*" "$SECRETS" && pass "$k is set" || wrn "$k not set yet (Lab 1)"
  done
  GKEY=$(sed -n 's/^GEMINI_API_KEY=//p' "$SECRETS" | tail -1)
  if [ -z "$GKEY" ]; then
    bad "GEMINI_API_KEY not set (see prerequisites: Gemini API key)"
  else
    code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 -H "x-goog-api-key: $GKEY" \
      "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1")
    [ "$code" = "200" ] && pass "Gemini API key works" || bad "Gemini API key rejected (HTTP $code)"
  fi
  unset GKEY
else
  wrn "$SECRETS not found yet (Lab 1 and the Gemini key create it)"
fi

echo
echo "Summary: $ok ok, $warn warnings, $fail failures"
[ "$fail" -eq 0 ]
