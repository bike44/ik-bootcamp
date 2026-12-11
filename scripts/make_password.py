#!/usr/bin/env python3
"""Suggest demo-user passwords Auth0 accepts: short random words, capitalised,
joined with '-', plus two digits (shape: Word-Word-12).

  python3 make_password.py          at least 12 characters
  python3 make_password.py 15       at least 15 (a new Auth0 tenant's default minimum)

Pick one you can type, and keep it to yourself."""
import os, re, secrets, string, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from setup_auth0 import password_problems

try:
    length = int(sys.argv[1]) if len(sys.argv) > 1 else 12
except ValueError:
    sys.exit("usage: make_password.py [LENGTH]   (a number, e.g. 15)")
if not 12 <= length <= 64:
    sys.exit("LENGTH must be between 12 and 64")
try:
    words = [w.strip() for w in open("/usr/share/dict/words") if re.fullmatch(r"[a-z]{4,5}", w.strip())]
except OSError:
    words = []
if len(words) >= 1000:
    pick = lambda: secrets.choice(words)
else:
    pick = lambda: "".join(secrets.choice(string.ascii_lowercase) for _ in range(4))

def one():
    parts = [pick().capitalize(), pick().capitalize()]
    while len("-".join(parts)) + 3 < length:
        parts.append(pick().capitalize())
    return "-".join(parts) + "-" + str(secrets.randbelow(90) + 10)

shown = 0
while shown < 5:
    pw = one()
    if len(pw) >= length and not password_problems(pw):
        print(pw); shown += 1
