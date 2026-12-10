#!/usr/bin/env bash
# OPTIONAL: adds the bootcamp variables to your shell profile. The course does not need it: sourcing scripts/env.sh each terminal is enough.
set -eu
BOOTCAMP=$(cd "$(dirname "$0")/.." && pwd)
WORK=${WORK:-$(dirname "$BOOTCAMP")}
HUB=${HUB:-$WORK/developer-hub}
case "${SHELL:-}" in */bash) RC=$HOME/.bashrc ;; *) RC=$HOME/.zshrc ;; esac
if grep -q '^# IndyKite bootcamp' "$RC" 2>/dev/null; then
  echo "Already set up in $RC. Edit that block if your folders moved."; exit 0
fi
{
  echo '# IndyKite bootcamp'
  [ "$RC" = "$HOME/.zshrc" ] && echo 'setopt interactivecomments'
  echo "export WORK=\"$WORK\""
  echo "export HUB=\"$HUB\""
  echo "export BOOTCAMP=\"$BOOTCAMP\""
  echo '. "$BOOTCAMP/scripts/env.sh"'
} >> "$RC"
echo "Added to $RC:  WORK=$WORK  HUB=$HUB  BOOTCAMP=$BOOTCAMP"
echo "Open a new terminal (or run: source $RC), then re-run scripts/ready_check.sh"
