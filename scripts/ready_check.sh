#!/usr/bin/env bash
# Ready check for the IndyKite partner bootcamp: run it before the day.
#   bash ready_check.sh            (takes about a minute)
# It checks the four things the course can't start without: Docker, Claude
# Code, a Gemini API key, and the two repositories. It never prints a secret.
# A summary without secrets is saved to $WORK/ready-check.txt: send it to
# your instructor if anything fails.
set -u
TESTED_COMMIT=f9e7dc1          # developer-hub commit the course was tested on
_WAS_SET=${BOOTCAMP:+1}   # did this terminal already have the course variables?
BOOTCAMP=${BOOTCAMP:-$(cd "$(dirname "$0")/.." 2>/dev/null && pwd)}
# Find developer-hub if HUB isn't set: in $WORK, or next to the bootcamp folder.
if [ -z "${HUB:-}" ]; then
  for c in "${WORK:-$HOME/ik-bootcamp}/developer-hub" "$BOOTCAMP/../developer-hub" "$BOOTCAMP/../ik-bootcamp/developer-hub"; do
    if [ -d "$c/a2a/ibac-demo" ]; then HUB=$(cd "$c" && pwd); break; fi
  done
fi
# WORK defaults to the folder that holds developer-hub, else the folder that holds the bootcamp.
if [ -z "${WORK:-}" ]; then
  if [ -n "${HUB:-}" ]; then WORK=$(dirname "$HUB"); else WORK=$(dirname "$BOOTCAMP"); fi
fi
HUB=${HUB:-$WORK/developer-hub}
SECRETS=$WORK/secrets/indykite.env
OUT=$WORK/ready-check.txt
mkdir -p "$WORK"; : > "$OUT"
ok=0; warn=0; fail=0; fixes=""
log()  { printf '%s\n' "$1" >> "$OUT"; }
pass() { printf '  \033[32mOK\033[0m    %s\n' "$1"; log "OK    $1"; ok=$((ok+1)); }
wrn()  { printf '  \033[33mWARN\033[0m  %s\n' "$1"; log "WARN  $1"; warn=$((warn+1)); }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; log "FAIL  $1"; fail=$((fail+1)); fixes="$fixes\n  - $2"; }
section() { printf '\n%s\n' "$1"; log ""; log "$1"; }
limit() { perl -e 'alarm shift; exec @ARGV' "$@"; }   # timeout that works on macOS

log "Ready check $(date -u +%Y-%m-%dT%H:%MZ) on $(uname -s) $(uname -m)"
echo "IndyKite bootcamp ready check"
echo "  WORK=$WORK  HUB=$HUB  (set WORK / HUB to override)"

section "1. Docker"
if ! command -v docker >/dev/null; then
  bad "docker not installed" "Install Docker Desktop: https://www.docker.com/products/docker-desktop/"
elif ! docker info >/dev/null 2>&1; then
  bad "Docker is installed but not running" "Start Docker Desktop and wait until it says 'running', then run this check again"
else
  pass "Docker $(docker version --format '{{.Server.Version}}' 2>/dev/null) running"
  docker compose version >/dev/null 2>&1 && pass "Docker Compose v2 ($(docker compose version --short))" \
    || bad "Docker Compose v2 missing" "Update Docker Desktop (Compose v2 ships with it)"
  gb=$(( $(docker info --format '{{.MemTotal}}' 2>/dev/null || echo 0) / 1024 / 1024 / 1024 ))
  if [ "$gb" -ge 7 ]; then pass "Docker memory: ${gb} GB"
  else bad "Docker memory: ${gb} GB (needs 8 GB)" "Docker Desktop > Settings > Resources > Memory: set 8 GB or more, Apply & restart"; fi
  printf '  ...   test-running a small linux/amd64 container (first time: a few seconds)\n'
  m=$(limit 120 docker run --rm --platform linux/amd64 alpine:3 uname -m 2>/dev/null | tr -d '\r')
  if [ "$m" = "x86_64" ]; then pass "can run linux/amd64 images (the IndyKite images are amd64)"
  else bad "could not run a linux/amd64 container" "Apple Silicon: Docker Desktop > Settings > General > 'Use Rosetta for x86_64/amd64 emulation'; otherwise check Docker Hub access (proxy/VPN)"; fi
fi
avail_gb=$(( $(df -Pk "$HOME" | awk 'NR==2{print $4}') / 1024 / 1024 ))
[ "$avail_gb" -ge 20 ] && pass "free disk: ${avail_gb} GB" || wrn "free disk: ${avail_gb} GB (the images need about 15 GB)"

section "2. Claude Code"
# The course runs in Claude Code: the desktop app's Code tab, or the claude CLI.
desktop=""
for app in "/Applications/Claude.app" "$HOME/Applications/Claude.app"; do [ -d "$app" ] && desktop=$app; done
if [ -n "$desktop" ]; then
  pass "Claude desktop app installed (use its Code tab for the course)"
fi
if command -v claude >/dev/null; then
  printf '  ...   asking the claude CLI one question (checks login and plan, ~10 s)\n'
  reply=$(limit 90 claude -p "Reply with exactly the word READY and nothing else." 2>&1 | tail -1)
  case "$reply" in
    *READY*) pass "claude CLI is logged in and answers (plan includes Claude Code)" ;;
    *[Ll]ogin*|*[Ll]og\ in*|*"logged in"*|*[Aa]uthenticat*|*"API key"*|*401*)
      if [ -n "$desktop" ]; then wrn "claude CLI installed but not logged in (fine if you use the desktop app's Code tab)"
      else bad "claude CLI is installed but not logged in" "Run 'claude', type /login, sign in with an account whose plan includes Claude Code, then run this check again"; fi ;;
    *) if [ -n "$desktop" ]; then wrn "claude CLI didn't answer (fine if you use the desktop app's Code tab)"
       else bad "claude CLI didn't answer ($(printf '%s' "$reply" | cut -c1-80))" "Run 'claude' once and log in with an account whose plan includes Claude Code"; fi ;;
  esac
elif [ -z "$desktop" ]; then
  bad "no Claude desktop app and no claude CLI" "Install the Claude desktop app (https://claude.com/download), sign in, and open the Code tab once"
fi
if [ -n "$desktop" ]; then
  wrn "manual step: open Claude > Code tab, choose the folder $BOOTCAMP, and ask 'what is this folder?' (proves your plan includes Claude Code)"
fi

section "3. Gemini API key"
key=${GEMINI_API_KEY:-}
if [ -z "$key" ] && [ -f "$SECRETS" ]; then
  key=$(sed -n 's/^GEMINI_API_KEY=//p' "$SECRETS" | tail -1 | tr -d "\"'")
fi
if [ -z "$key" ] && [ -t 0 ]; then
  printf '  Paste your Gemini API key (input is hidden; Enter to skip): '
  read -rs key; echo
  if [ -n "$key" ]; then
    mkdir -p "$WORK/secrets"; chmod 700 "$WORK/secrets"
    touch "$SECRETS"; chmod 600 "$SECRETS"
    grep -v '^GEMINI_API_KEY=' "$SECRETS" > "$SECRETS.tmp" 2>/dev/null; mv "$SECRETS.tmp" "$SECRETS"
    printf 'GEMINI_API_KEY=%s\n' "$key" >> "$SECRETS"; chmod 600 "$SECRETS"
    echo "  saved to $SECRETS (mode 600); the labs read it from there"
  fi
fi
if [ -z "$key" ]; then
  bad "no Gemini API key" "Create one at https://aistudio.google.com/apikey and run this check again"
else
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 -H "x-goog-api-key: $key" \
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite")
  case "$code" in
    200) pass "Gemini key works (model gemini-3.5-flash-lite available)" ;;
    400|401|403) bad "Gemini rejected the key (HTTP $code)" "Check the key at https://aistudio.google.com/apikey (copy it again, or make a new one)" ;;
    404) wrn "Gemini key accepted, but gemini-3.5-flash-lite isn't available to it (HTTP 404)" ;;
    000) bad "can't reach Gemini (network)" "Check VPN/proxy access to generativelanguage.googleapis.com" ;;
    *)   wrn "Gemini answered HTTP $code" ;;
  esac
fi
key=""

section "4. The two repositories and tools"
if [ -f "$BOOTCAMP/scripts/env.sh" ]; then pass "bootcamp folder: $BOOTCAMP"
else bad "bootcamp folder not found ($BOOTCAMP)" "Clone the bootcamp repo to $BOOTCAMP (see SETUP.md), or set BOOTCAMP to where it is"; fi
if [ -d "$HUB/a2a/ibac-demo" ] && [ -d "$HUB/instant-stack" ]; then
  pass "developer-hub: $HUB"
  if git -C "$HUB" merge-base --is-ancestor "$TESTED_COMMIT" HEAD 2>/dev/null; then pass "developer-hub includes the tested commit $TESTED_COMMIT"
  else wrn "developer-hub is older than the tested commit $TESTED_COMMIT: run 'git -C $HUB pull'"; fi
else
  bad "developer-hub not found at $HUB" "git clone https://github.com/indykite/developer-hub.git $HUB   (or set HUB to where it is)"
fi
for t in git make curl jq openssl; do
  command -v $t >/dev/null && pass "$t" || bad "$t missing" "macOS: brew install $t   (git/make: xcode-select --install)"
done
if command -v python3 >/dev/null; then
  pass "python3 $(python3 -c 'import sys;print("%d.%d"%sys.version_info[:2])')"
else bad "python3 missing" "macOS: brew install python"; fi
command -v uv >/dev/null && pass "uv $(uv --version 2>/dev/null | awk '{print $2}')" \
  || bad "uv missing (runs instant-stack and the helpers)" "curl -LsSf https://astral.sh/uv/install.sh | sh   (or: brew install uv)"

section "5. Network"
for url in https://us.api.indykite.com https://eu.api.indykite.com https://hub.docker.com https://github.com; do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 8 "$url")
  [ "$code" != "000" ] && pass "$url" || bad "$url unreachable" "Check VPN/proxy/firewall for $url"
done
for p in 3300 5000; do
  if lsof -nP -iTCP:$p -sTCP:LISTEN >/dev/null 2>&1; then wrn "port $p is in use (the course needs it; macOS AirPlay Receiver uses 5000)"
  else pass "port $p free"; fi
done

section "6. Course environment (scripts/env.sh)"
if [ -f "$BOOTCAMP/scripts/env.sh" ]; then
  for sh in bash zsh; do
    command -v $sh >/dev/null || continue
    out=$(env -u WORK -u HUB -u BOOTCAMP $sh -c ". '$BOOTCAMP/scripts/env.sh' >/dev/null 2>&1; echo \"\$BOOTCAMP|\$WORK|\$HUB\"" 2>/dev/null)
    if [ "${out%%|*}" = "$BOOTCAMP" ] && [ -n "$out" ]; then pass "sourcing env.sh sets WORK, HUB and BOOTCAMP in $sh"
    else bad "sourcing env.sh did not set the variables in $sh" "Tell your instructor; run: $sh -c '. $BOOTCAMP/scripts/env.sh; echo \$BOOTCAMP'"; fi
  done
  [ "${_WAS_SET:-}" = "1" ] || wrn "this terminal hasn't loaded it yet: run   source \"$BOOTCAMP/scripts/env.sh\"   at the start of each terminal you use for the course"
else bad "scripts/env.sh missing from the bootcamp folder" "Re-clone the bootcamp repo (see SETUP.md)"; fi

section "7. Your IndyKite Sandbox"
SEC=$WORK/secrets/indykite.env
sget() { sed -n "s/^$1=//p" "$SEC" 2>/dev/null | tail -1 | tr -d "\"'"; }
ik_url=$(sget URL_ENDPOINTS); ik_org=$(sget ORGANIZATION_ID); ik_sa=$(sget SA_TOKEN)
missing=""; for k in URL_ENDPOINTS ORGANIZATION_ID SA_TOKEN; do [ -n "$(sget $k)" ] || missing="$missing $k"; done
if [ -n "$missing" ]; then
  bad "not in $SEC yet:$missing" "Create your Sandbox and save its values: follow SANDBOX.md"
else
  case "$ik_url" in https://us.api.indykite.com|https://eu.api.indykite.com) pass "URL_ENDPOINTS $ik_url" ;;
    *) wrn "URL_ENDPOINTS is '$ik_url'; expected https://us.api.indykite.com or https://eu.api.indykite.com" ;; esac
  case "$ik_org" in gid:*) pass "ORGANIZATION_ID is set" ;; *) wrn "ORGANIZATION_ID doesn't start with gid: (copy it from Organization > Settings > ID)" ;; esac
  exp_state=$(IK_SA="$ik_sa" python3 -c '
import os, base64, json, time
t = os.environ["IK_SA"].split(".")
try:
    p = json.loads(base64.urlsafe_b64decode(t[1] + "=" * (-len(t[1]) % 4)))
    e = p.get("exp")
    print("none" if not e else ("expired" if e < time.time() else "ok %d" % ((e - time.time()) // 86400)))
except Exception:
    print("unknown")' 2>/dev/null)
  case "$exp_state" in
    expired) bad "SA_TOKEN has expired" "Create a new service account credential and save its token (SANDBOX.md steps 2 and 3)" ;;
    ok\ *) d=${exp_state#ok }; [ "$d" -lt 7 ] && wrn "SA_TOKEN expires in $d day(s): create a new credential before the course" || pass "SA_TOKEN valid for $d more days" ;;
  esac
  resp=$(printf 'Authorization: Bearer %s\n' "$ik_sa" | curl -s --max-time 15 -H @- -w '\n%{http_code}' \
    "$ik_url/configs/v1/projects?organization_id=$ik_org" 2>/dev/null)
  code=${resp##*$'\n'}; body=${resp%$'\n'*}
  case "$code" in
    200)
      pass "service account token works (listed your projects)"
      names=$(printf '%s' "$body" | python3 -c '
import json, sys
d = json.load(sys.stdin)
def find(x, depth=0):
    # The list may be wrapped ({"data": {...}}); an empty one is often left out entirely
    if isinstance(x, list): return x
    if isinstance(x, dict) and depth < 3:
        for v in x.values():
            r = find(v, depth + 1)
            if r is not None: return r
    return None
l = find(d) if isinstance(d, list) else (find(d) or []) if isinstance(d, dict) else None
if l is None: print("?")
else: print("|".join(str(p.get("display_name") or p.get("displayName") or p.get("name") or p.get("id") or "unnamed") if isinstance(p, dict) else str(p) for p in l))' 2>/dev/null)
      case "$names" in
        "") pass "no projects yet: both slots are free for the course" ;;
        \?) wrn "couldn't read your project list: make sure the Hub's Projects page is empty before the course" ;;
        *) cnt=$(printf '%s' "$names" | tr '|' '\n' | grep -c .)
           wrn "$cnt project(s) in your organization: $(printf '%s' "$names" | sed 's/|/, /g'). Fine to keep for now, but delete them before the course: Labs 3 and 6 need both slots (Hub > project > Project settings > Delete)" ;;
      esac ;;
    401|403) bad "IndyKite rejected SA_TOKEN (HTTP $code)" "Check SA_TOKEN, ORGANIZATION_ID and the region in $SEC (SANDBOX.md step 3)" ;;
    000) bad "couldn't reach $ik_url" "Check VPN/proxy/firewall for $ik_url" ;;
    *) wrn "couldn't confirm the token (HTTP $code from the projects list): tell your instructor" ;;
  esac
fi
unset ik_sa resp body

section "8. Your Auth0 tenant"
TF=$WORK/shared-tenant.env
VER=$BOOTCAMP/scripts/verify_auth0.py; [ -f "$VER" ] || VER=$BOOTCAMP/prerequisites/auth0/verify_auth0.py
if [ ! -f "$TF" ]; then
  bad "no $TF yet" "Create your Auth0 tenant: follow AUTH0.md in the bootcamp folder"
else
  perms=$(stat -f %Lp "$TF" 2>/dev/null || stat -c %a "$TF" 2>/dev/null)
  [ "$perms" = "600" ] && pass "shared-tenant.env is private (mode 600)" || wrn "run: chmod 600 \"$TF\"  (it holds your tenant's secrets)"
  if [ ! -f "$VER" ]; then wrn "verify_auth0.py not found, skipping the tenant test"
  elif out=$(python3 "$VER" "$TF" 2>&1); then pass "Auth0 tenant checks passed"
  else
    bad "Auth0 tenant checks failed" "Run: python3 \"$VER\" \"$TF\"   and read the lines marked FAIL (see AUTH0.md)"
    printf '%s\n' "$out" | grep -i 'fail' | head -5 | sed 's/^/        /'
  fi
fi

echo
log ""; log "Result: $ok ok, $warn warnings, $fail failures"
if [ "$fail" -eq 0 ]; then
  printf '\033[32mREADY\033[0m  %s ok, %s warnings. See you on the day.\n' "$ok" "$warn"
  log "READY"
else
  printf '\033[31mNOT READY\033[0m  %s failure(s). To fix:%b\n' "$fail" "$fixes"
  log "NOT READY"
fi
echo "Summary saved to $OUT (no secrets): send it to your instructor if you need help."
