#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Pretty-print the header and claims of a JWT (no signature check).

  python3 decode_jwt.py <token>
  echo "$TOKEN" | python3 decode_jwt.py

Handy for the delegation tokens: look at sub, aud, iss, act (nested per hop)
and act.intent.
"""

import base64
import json
import re
import sys


def part(seg):
    seg += "=" * (-len(seg) % 4)
    return json.loads(base64.urlsafe_b64decode(seg))


text = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read()
# Find the JWT inside whatever was copied ("Bearer ...", a label, quotes, JSON).
m = re.search(r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*", text)
if not m:
    sys.exit("no JWT found in the input (expected text containing eyJ....eyJ....)")
h, p, *_ = m.group(0).split(".")
print("header:", json.dumps(part(h), indent=2))
print("claims:", json.dumps(part(p), indent=2))
