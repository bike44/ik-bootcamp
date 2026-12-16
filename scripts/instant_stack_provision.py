#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Run instant-stack's "Provision everything" from the command line.

Same as clicking the button at http://127.0.0.1:5000/api_provision/run, but
prints one line per step and hides anything that looks like a credential.
instant-stack must already be running (pipenv run flask run).

  instant_stack_provision.py [--url http://127.0.0.1:5000] [--no-skip-existing]
"""

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request

LONG_TOKEN = re.compile(r"[A-Za-z0-9_\-\.=+/]{40,}")


def redact(text):
    return LONG_TOKEN.sub("[redacted]", str(text))[:300]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:5000")
    ap.add_argument("--no-skip-existing", action="store_true")
    a = ap.parse_args()

    body = urllib.parse.urlencode({"skip_existing": "false" if a.no_skip_existing else "true"}).encode()
    req = urllib.request.Request(f"{a.url}/api_provision/run", data=body, method="POST")
    summary = None
    try:
        with urllib.request.urlopen(req, timeout=3600) as r:
            for raw in r:
                line = raw.decode().strip()
                if not line:
                    continue
                ev = json.loads(line)
                t = ev.get("type")
                if t == "start":
                    print(f"provisioning {ev['total']} steps")
                elif t == "blocked":
                    print(f"BLOCKED: {redact(ev.get('detail'))}")
                elif t == "step":
                    status = ev.get("status", "?")
                    extra = f"  {redact(ev.get('detail'))}" if status == "failed" else ""
                    print(f"  [{ev['index']:>3}/{ev['total']}] {status:7s} {ev['label']}{extra}", flush=True)
                elif t == "done":
                    summary = ev
    except urllib.error.URLError as e:
        sys.exit(f"cannot reach instant-stack at {a.url}: {e}. Is `pipenv run flask run` running?")

    if not summary:
        sys.exit("provisioning ended without a summary")
    print(f"done: {summary['ok']} ok, {summary['skipped']} skipped, {summary['failed']} failed"
          + (" (ABORTED)" if summary.get("aborted") else ""))
    sys.exit(1 if summary.get("aborted") or summary["failed"] else 0)


if __name__ == "__main__":
    main()
