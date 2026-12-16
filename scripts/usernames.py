#!/usr/bin/env python3
"""Give every Person in a dataset a `username`: their first name, in lower case.

The Hub's Data Explorer matches exact, case-sensitive values, and a person's
external_id is their Auth0 id. With a username you can search the attribute
`username` for `marmaduke` instead. (Logins still use the email.) No policy
reads `username`, and external_id stays the Auth0 id. Two people with the same
first name get the same username (the search then shows both).

Before provisioning (the labs' way): add it to your instant-stack copy's
dataset, so "Provision everything" loads it with everything else. Safe to run
again.

  python3 usernames.py --in-place $WORK/instant-stack-ibac/data/ibac/nodes.json

A project that is already provisioned: print a Capture body that sets only
`username` on each Person (Capture upserts, so the other properties stay).

  python3 usernames.py $WORK/instant-stack-ibac/data/ibac/nodes.json > $WORK/usernames-ibac.json
  python3 ik.py /capture/v1/nodes @$WORK/usernames-ibac.json
"""
import json
import re
import sys


def first_name(node):
    props = {p.get("type"): p.get("value") for p in node.get("properties", [])}
    words = str(props.get("firstname") or props.get("name") or "").split()
    return words[0] if words else ""


def usernames(people):
    seen = {}
    for n in people:
        name = re.sub(r"[^a-z0-9]", "", first_name(n).lower())
        if not name:
            sys.exit(f"error: no first name or name for {n.get('external_id')}")
        if name in seen:
            print(f"note: '{name}' is shared by {seen[name]} and {n.get('external_id')}", file=sys.stderr)
        seen.setdefault(name, n.get("external_id"))
        yield n, name


def main():
    args = sys.argv[1:]
    in_place = "--in-place" in args
    args = [a for a in args if a != "--in-place"]
    if len(args) != 1 or args[0] in ("-h", "--help"):
        sys.exit(__doc__)
    path = args[0]
    with open(path) as f:
        data = json.load(f)
    nodes = data.get("nodes", []) if isinstance(data, dict) else data
    people = [n for n in nodes if n.get("type") == "Person"]
    if not people:
        sys.exit("error: no Person nodes in " + path)
    pairs = list(usernames(people))

    if in_place:
        for n, name in pairs:
            props = [p for p in n.get("properties", []) if p.get("type") != "username"]
            props.append({"type": "username", "value": name})
            n["properties"] = props
        with open(path, "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print(f"{path}: {len(pairs)} people now have a username: "
              + ", ".join(sorted({u for _, u in pairs})), file=sys.stderr)
        return

    if len(pairs) > 250:
        sys.exit("error: more than 250 people; Capture takes at most 250 nodes per request")
    body = {"nodes": [{
        "external_id": n.get("external_id"),
        "type": "Person",
        "is_identity": n.get("is_identity", True),
        "properties": [{"type": "username", "value": name}],
    } for n, name in pairs]}
    json.dump(body, sys.stdout, indent=2)
    print()
    print(f"{len(pairs)} people: " + ", ".join(sorted({u for _, u in pairs})), file=sys.stderr)


if __name__ == "__main__":
    main()
