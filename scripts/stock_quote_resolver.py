#!/usr/bin/env python3
"""Point the `stock-quote` external data resolver at the course's quote service.

The datasets fetch `stock_quote`'s `price` from Yahoo Finance's public chart
endpoint, which often refuses with 429 (and the query then fails with 424).
The course's service answers GET /quote/<ticker> with
{"symbol", "price", "currency", "market_cap", "day_high", "day_low"}; the
resolver keeps only `.price`, so `price` stays a plain number, as it was with
Yahoo (the ibac-demo agents divide a purchase limit by it). An unknown ticker
still fails with 424.

Before provisioning (the labs' way): change your instant-stack copy's dataset,
so "Provision everything" creates the resolver this way. Safe to run again.

  python3 stock_quote_resolver.py --in-place $WORK/instant-stack-ibac/data/ibac

A project that is already provisioned: print the body for the configuration
API, and replace the resolver (instant-stack saved its id in its .env):

  python3 stock_quote_resolver.py > $WORK/stock-quote-resolver.json
  python3 ik.py '/configs/v1/external-data-resolvers/{EXTERNAL_DATA_RESOLVER_ID_3}' @$WORK/stock-quote-resolver.json --method PUT --sa
"""
import json
import pathlib
import sys

NAME = "stock-quote"
RESOLVER = {
    "display_name": "Stock Quote",
    "description": (
        "Returns the current market price for the ticker symbol passed via the "
        "knowledge query's `ticker` input parameter. Bound to the price property of "
        "the stock_quote Quote node and consumed by the ibac-demo agents' "
        "max-purchase-amount tool. Backed by the course's stock-quote service; "
        "no API key required."
    ),
    "url": "https://stock-quote-570336197803.us-east1.run.app/quote/{$ticker}",
    "method": "GET",
    "headers": {"Accept": ["application/json"]},
    "request_payload": "",
    "request_content_type": "JSON",
    "response_content_type": "JSON",
    "response_selector": ".price",
}
OLD_NODE_TEXT = "fetched by the Yahoo Finance resolver"
NEW_NODE_TEXT = "fetched by the stock-quote resolver"


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def patch_dataset(folder):
    manifest_path = folder / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    resolvers = [r for r in manifest.get("resolvers", []) if r.get("name") == NAME]
    if not resolvers:
        sys.exit(f"error: {manifest_path} has no resolver named {NAME!r}")
    for r in resolvers:
        r.update(RESOLVER)
    write_json(manifest_path, manifest)
    print(f"{manifest_path}: resolver {NAME!r} now uses {RESOLVER['url']} ({RESOLVER['response_selector']})", file=sys.stderr)

    nodes_path = folder / "nodes.json"
    if nodes_path.exists() and OLD_NODE_TEXT in nodes_path.read_text():
        data = json.loads(nodes_path.read_text())
        for node in data.get("nodes", data) if isinstance(data, dict) else data:
            for p in node.get("properties", []):
                if isinstance(p.get("value"), str) and OLD_NODE_TEXT in p["value"]:
                    p["value"] = p["value"].replace(OLD_NODE_TEXT, NEW_NODE_TEXT)
        write_json(nodes_path, data)
        print(f"{nodes_path}: stock_quote's description no longer names Yahoo", file=sys.stderr)


def main(argv):
    if not argv:
        print(json.dumps(RESOLVER, indent=2))
        return
    if argv[0] == "--in-place" and len(argv) == 2:
        folder = pathlib.Path(argv[1])
        if not (folder / "manifest.json").is_file():
            sys.exit(f"error: {folder} is not a dataset folder (no manifest.json)")
        patch_dataset(folder)
        return
    sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
