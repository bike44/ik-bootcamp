#!/usr/bin/env python3
"""Suggest a short demo-user password Auth0 accepts on any tenant: two short
random words, capitalised, joined with '-', plus two digits (shape: Word-Word-12).
Run it, pick one you can type, and keep it to yourself."""
import os, re, secrets, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from setup_auth0 import password_problems
WORDS = "/usr/share/dict/words"
try:
    words = [w.strip() for w in open(WORDS) if re.fullmatch(r"[a-z]{4,5}", w.strip())]
except OSError:
    words = []
if len(words) < 1000:
    import string
    pick = lambda: "".join(secrets.choice(string.ascii_lowercase) for _ in range(4))
else:
    pick = lambda: secrets.choice(words)
shown = 0
while shown < 5:
    pw = "-".join(pick().capitalize() for _ in range(2)) + "-" + str(secrets.randbelow(90) + 10)
    if not password_problems(pw):
        print(pw); shown += 1
