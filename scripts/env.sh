# IndyKite bootcamp shell environment. Safe to source from zsh or bash, any number of times.
# Needs BOOTCAMP (and optionally WORK, HUB) set; install_profile.sh writes them for you.
: "${WORK:=$HOME/ik-bootcamp}"
: "${HUB:=$WORK/developer-hub}"
: "${BOOTCAMP:=$WORK/bootcamp}"
export WORK HUB BOOTCAMP
# State saved by the labs (ids of things you created), so new terminals and Claude's commands see them
[ -f "$WORK/bootcamp-state.env" ] && set -a && . "$WORK/bootcamp-state.env" && set +a
# The ik helper appears once the labs are installed
unalias ik 2>/dev/null
if [ -f "$BOOTCAMP/scripts/ik.py" ]; then
function ik { python3 "$BOOTCAMP/scripts/ik.py" "$@"; }
fi
true
