# IndyKite bootcamp environment. Source it (do not run it):   . path/to/bootcamp/scripts/env.sh
# Works from zsh or bash, from any folder, any number of times. It changes nothing on disk.
_ik_src=
if [ -n "${BASH_VERSION:-}" ]; then _ik_src=${BASH_SOURCE[0]}
elif [ -n "${ZSH_VERSION:-}" ]; then eval '_ik_src=${0:A}'; fi
if [ -z "$_ik_src" ] || [ ! -f "$_ik_src" ]; then
  echo "env.sh: run it with:  source <path to bootcamp>/scripts/env.sh" >&2
else
  BOOTCAMP=$(cd "$(dirname "$_ik_src")/.." && pwd)     # the course folder: where this file lives
  : "${WORK:=$(dirname "$BOOTCAMP")}"                   # working folder: secrets, copies, generated keys
  : "${HUB:=$WORK/developer-hub}"                       # your clone of indykite/developer-hub
  export WORK HUB BOOTCAMP
  # Ids saved by the labs, so new terminals and Claude's commands see them
  [ -f "$WORK/bootcamp-state.env" ] && { set -a; . "$WORK/bootcamp-state.env"; set +a; }
  # The ik helper appears once the labs are installed
  unalias ik 2>/dev/null
  if [ -f "$BOOTCAMP/scripts/ik.py" ]; then
function ik { python3 "$BOOTCAMP/scripts/ik.py" "$@"; }
  fi
fi
unset _ik_src
true
