#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Delete the configuration an instant-stack copy created, so it can be provisioned again.

instant-stack records the ID of everything it creates in the copy's .env. This
script deletes those items through the Config API (DELETE /configs/v1/<kind>/<id>,
with SA_TOKEN), in dependency order, and removes each key from .env once its item
is gone. Run "Provision everything" (skip existing) afterwards: it recreates only
what was removed. The project, the application and the app agent are kept, so
PROJECT_ID and APP_TOKEN stay the same.

  python3 instant_stack_reset_config.py $WORK/instant-stack-ibac/.env           # dry run: shows the plan
  python3 instant_stack_reset_config.py $WORK/instant-stack-ibac/.env --yes     # delete

Deleted, in this order (dependents first):
  knowledge queries        CIQ_QUERY_ID_*
  CIQ policies             CIQ_POLICY_ID_*
  KBAC policies            KBAC_POLICY_ID, KBAC_POLICY_ID_*
  external data resolvers  EXTERNAL_DATA_RESOLVER_ID_*
  MCP server               MCP_SERVER_ID           (it is bound to a token introspect)
  token introspects        TOKEN_INTROSPECT_ID, TOKEN_INTROSPECT_ID_*
Also cleared, so the data is captured again: CAPTURED_NODES, CAPTURED_RELATIONSHIPS.
--keep-mcp leaves the MCP server and the token introspects alone.

Only IDs and key names are printed, never SA_TOKEN or other secrets.
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

KINDS = [
    ("knowledge-queries", re.compile(r"^CIQ_QUERY_ID_\w+$")),
    ("authorization-policies", re.compile(r"^CIQ_POLICY_ID_\w+$")),
    ("authorization-policies", re.compile(r"^KBAC_POLICY_ID(_\d+)?$")),
    ("external-data-resolvers", re.compile(r"^EXTERNAL_DATA_RESOLVER_ID_\w+$")),
    ("mcp-servers", re.compile(r"^MCP_SERVER_ID$")),
    ("token-introspects", re.compile(r"^TOKEN_INTROSPECT_ID(_\d+)?$")),
]
MARKERS = ["CAPTURED_NODES", "CAPTURED_RELATIONSHIPS"]
LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")


def read_env(path):
    vals = {}
    for line in open(path):
        m = LINE.match(line)
        if m and not line.lstrip().startswith("#"):
            v = m.group(2).strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            vals[m.group(1)] = v
    return vals


def drop_keys(path, keys):
    keys = set(keys)
    lines = open(path).read().splitlines()
    kept = [l for l in lines if not ((m := LINE.match(l)) and m.group(1) in keys)]
    with open(path, "w") as f:
        f.write("\n".join(kept) + "\n")


def delete(base, token, kind, item_id):
    req = urllib.request.Request(f"{base}/configs/v1/{kind}/{item_id}", method="DELETE",
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, ""
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            body = json.loads(body).get("message", body)
        except ValueError:
            pass
        return e.code, str(body)[:200]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("env", help="the instant-stack copy's .env")
    ap.add_argument("--yes", action="store_true", help="delete (without it: dry run)")
    ap.add_argument("--keep-mcp", action="store_true", help="keep the MCP server and the token introspects")
    a = ap.parse_args()

    path = os.path.expanduser(a.env)
    if not os.path.exists(path):
        sys.exit(f"{path} does not exist")
    env = read_env(path)
    base, token = env.get("URL_ENDPOINTS", "").rstrip("/"), env.get("SA_TOKEN", "")
    if not base or not token:
        sys.exit("URL_ENDPOINTS and SA_TOKEN must be set in that .env")

    kinds = [k for k in KINDS if not (a.keep_mcp and k[0] in ("mcp-servers", "token-introspects"))]
    plan = []
    for kind, pattern in kinds:
        for key in sorted(k for k in env if pattern.match(k) and env[k]):
            plan.append((kind, key, env[key]))
    markers = [k for k in MARKERS if k in env]

    print(f"project {env.get('PROJECT_ID', '?')}: {len(plan)} item(s) to delete")
    for kind, key, item_id in plan:
        print(f"  {kind:24} {key:28} {item_id}")
    if markers:
        print(f"  and clear {', '.join(markers)} in .env")
    if not a.yes:
        print("\nDry run. Add --yes to delete.")
        return

    removed, failed = [], []
    for kind, key, item_id in plan:
        status, msg = delete(base, token, kind, item_id)
        if 200 <= status < 300 or status == 404:
            removed.append(key)
            print(f"  deleted  {key}{'  (already gone)' if status == 404 else ''}")
        else:
            failed.append(key)
            print(f"  FAILED   {key}: HTTP {status} {msg}")
    drop_keys(path, removed + markers)
    print(f"\n{len(removed)} deleted, {len(failed)} failed. Keys of the deleted items were removed from .env.")
    if failed:
        print("Fix the failures (often an item still in use), then run this again: it only retries what's left.")
        sys.exit(1)
    print("Next: restart the instant-stack app (it caches .env), then run Provision everything with skip existing.")


if __name__ == "__main__":
    main()
