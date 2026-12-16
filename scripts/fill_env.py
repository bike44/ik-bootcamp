#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Copy values between .env files without ever printing them.

Used by the bootcamp (and by Claude when it guides you) to fill a demo's .env
from shared-tenant.env, your own secrets file and generated key files. It
prints key NAMES only, never values.

  fill_env.py TARGET --profile NAME --from FILE [--from FILE ...]
  fill_env.py TARGET --keys K1,K2 --from FILE
  fill_env.py TARGET --map SRC=DST --from FILE      copy SRC's value into DST
  fill_env.py TARGET --set KEY=VALUE                for non-secret values only;
                                                    {SRC_KEY} in VALUE is filled from --from
  fill_env.py FILE --show KEY[,KEY]                 print NON-secret values (ids, URLs)
  fill_env.py TARGET --check [--profile NAME]       list empty/placeholder keys
  fill_env.py TARGET --require K1,K2                exit 1 if any is empty

Sources are read in order; a later --from wins. Source files may be .env files
or captured command output: any line KEY=VALUE counts. Existing lines in
TARGET are replaced in place, missing keys are appended, comments are kept.
"""

import argparse
import os
import re
import sys

GATEWAY_PAIRS_INTENT_IBAC = ["TRADING_DESK", "SUPPORT_DESK", "BILLING", "PEOPLE_DIRECTORY", "WORKFLOW_RUNNER", "WEATHER"]
GATEWAY_PAIRS_IBAC_DEMO = ["ORCHESTRATOR", "RETRIEVER", "WEATHER", "ANALYST", "MCP", "ERP_MCP"]


def pairs(prefixes):
    return [f"{p}_IDP_CLIENT_{s}" for p in prefixes for s in ("ID", "SECRET")]


# profile -> (keys copied as-is, {source key: target key})
PROFILES = {
    "intent-ibac-gateway": (
        ["AUTH0_DOMAIN", "CONSOLE_IDP_CLIENT_ID", "CONSOLE_IDP_CLIENT_SECRET",
         "INTENT_INTROSPECT_CLIENT_ID", "INTENT_INTROSPECT_CLIENT_SECRET", "GEMINI_API_KEY"]
        + pairs(GATEWAY_PAIRS_INTENT_IBAC),
        {"URL_ENDPOINTS": "INDYKITE_BASE_URL"},
    ),
    "instant-stack-intent-ibac": (
        ["SA_TOKEN", "URL_ENDPOINTS", "ORGANIZATION_ID", "AUTH0_ISSUER"]
        + [f"AUTH0_SUB_{p}" for p in GATEWAY_PAIRS_INTENT_IBAC],
        {},
    ),
    "ibac-demo": (
        ["AUTH0_DOMAIN", "CHATBOT_IDP_CLIENT_ID", "CHATBOT_IDP_CLIENT_SECRET",
         "INTENT_INTROSPECT_CLIENT_ID", "INTENT_INTROSPECT_CLIENT_SECRET", "GEMINI_API_KEY"]
        + pairs(GATEWAY_PAIRS_IBAC_DEMO),
        {"URL_ENDPOINTS": "INDYKITE_BASE_URL"},
    ),
    "instant-stack-ibac": (
        ["SA_TOKEN", "URL_ENDPOINTS", "ORGANIZATION_ID", "AUTH0_ISSUER"]
        + [f"AUTH0_SUB_{a}" for a in ("ORCHESTRATOR", "RETRIEVER", "WEATHER", "ANALYST", "MCP", "DRIVE", "CRM", "ERP")],
        {},
    ),
}

SECRET_NAME = re.compile(r"(SECRET|TOKEN|PASSWORD|API_KEY|JWK|PRIVATE)", re.I)
# Names of ids and images aren't secrets, even with TOKEN in them (TOKEN_INTROSPECT_ID_2).
NOT_SECRET_NAME = re.compile(r"(_ID(_\d+)?|_IMAGE)$", re.I)
LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")
PLACEHOLDER = re.compile(r"^$|<[^>]*>|^CHANGE_ME$|^valid\.appagent\.token$|^your_.*_here$")


def parse(path):
    vals = {}
    full = os.path.expanduser(path)
    if not os.path.exists(full):
        sys.exit(
            f"fill_env: {full} does not exist.\n"
            "  Check the path. An instant-stack copy gets its .env in the lab's\n"
            "  provisioning step (cp .env.example .env, then fill_env.py)."
        )
    with open(full) as f:
        for line in f:
            m = LINE.match(line)
            if m and not line.lstrip().startswith("#"):
                v = m.group(2).strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1]
                vals[m.group(1)] = v
    return vals


def write(target, updates):
    path = os.path.expanduser(target)
    lines = open(path).read().splitlines() if os.path.exists(path) else []
    done = set()
    for i, line in enumerate(lines):
        m = LINE.match(line)
        if m and not line.lstrip().startswith("#") and m.group(1) in updates:
            k = m.group(1)
            lines[i] = f"{k}={updates[k]}"
            done.add(k)
    for k, v in updates.items():
        if k not in done:
            lines.append(f"{k}={v}")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    os.chmod(path, 0o600)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target")
    ap.add_argument("--from", dest="sources", action="append", default=[])
    ap.add_argument("--profile", choices=sorted(PROFILES))
    ap.add_argument("--keys", default="")
    ap.add_argument("--map", action="append", default=[], metavar="SRC=DST")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--require", default="")
    ap.add_argument("--show", default="")
    a = ap.parse_args()

    keys = [k for k in a.keys.split(",") if k]
    mapping = {}
    if a.profile:
        pk, pm = PROFILES[a.profile]
        keys += pk
        mapping.update(pm)
    for m in a.map:
        s, _, d = m.partition("=")
        mapping[s] = d

    if a.show:
        have = parse(a.target)
        for k in [k for k in a.show.split(",") if k]:
            if SECRET_NAME.search(k) and not NOT_SECRET_NAME.search(k):
                print(f"  {k}: (secret, not shown)")
            else:
                print(f"  {k}={have.get(k, '')}")
        return

    if a.check or a.require:
        if not os.path.exists(os.path.expanduser(a.target)):
            sys.exit(f"{a.target}: not found")
        have = parse(a.target)
        want = [k for k in a.require.split(",") if k] or (keys + list(mapping.values())) or list(have)
        empty = [k for k in want if PLACEHOLDER.search(have.get(k, ""))]
        for k in want:
            print(f"  {'EMPTY' if k in empty else 'set  '}  {k}")
        print(f"{len(want) - len(empty)} set, {len(empty)} empty")
        sys.exit(1 if (a.require and empty) else 0)

    src = {}
    for s in a.sources:
        if not os.path.exists(os.path.expanduser(s)):
            print(f"  skip   {s} (not found)")
            continue
        src.update(parse(s))

    updates, missing = {}, []
    for k in keys:
        if src.get(k) and not PLACEHOLDER.search(src[k]):
            updates[k] = src[k]
        else:
            missing.append(k)
    for s, d in mapping.items():
        if src.get(s) and not PLACEHOLDER.search(src[s]):
            updates[d] = src[s]
        else:
            missing.append(f"{s} (for {d})")
    for kv in a.set:
        k, _, v = kv.partition("=")
        refs = re.findall(r"\{([A-Za-z_][A-Za-z0-9_]*)\}", v)
        if any(not src.get(r) for r in refs):
            missing.append(f"{k} (needs {', '.join(r for r in refs if not src.get(r))})")
            continue
        for r_ in refs:
            v = v.replace("{" + r_ + "}", src[r_])
        updates[k] = v

    if updates:
        write(a.target, updates)
    for k in updates:
        print(f"  set    {k}")
    for k in missing:
        print(f"  MISSING {k}  (not in any --from file)")
    print(f"{len(updates)} set, {len(missing)} missing -> {a.target}")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
