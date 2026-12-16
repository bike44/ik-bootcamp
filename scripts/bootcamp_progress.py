#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Keep track of where you are in the bootcamp (used by the Claude bootcamp).

The progress file is bootcamp_progress.json in your course folder
($WORK, default ~/ik-bootcamp; override with --file or IK_BOOTCAMP_PROGRESS).

  bootcamp_progress.py show
  bootcamp_progress.py init --bootcamp-dir DIR --hub DIR
  bootcamp_progress.py step LAB STEP            e.g. step lab-5 D
  bootcamp_progress.py done LAB
  bootcamp_progress.py record LAB KEY TEXT      a prediction, result or note
"""

import argparse
import datetime
import json
import os
import sys

DEFAULT = os.environ.get(
    "IK_BOOTCAMP_PROGRESS", os.path.join(os.environ.get("WORK", "~/ik-bootcamp"), "bootcamp_progress.json")
)


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def load(path):
    try:
        with open(path) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data["updated"] = now()
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=DEFAULT)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("show")
    p = sub.add_parser("init")
    p.add_argument("--bootcamp-dir", required=True)
    p.add_argument("--hub", required=True)
    p = sub.add_parser("step")
    p.add_argument("lab")
    p.add_argument("step")
    p = sub.add_parser("done")
    p.add_argument("lab")
    p = sub.add_parser("record")
    p.add_argument("lab")
    p.add_argument("key")
    p.add_argument("text")
    a = ap.parse_args()

    path = os.path.expanduser(a.file)
    d = load(path)
    d.setdefault("labs", {})

    if a.cmd == "show":
        print(json.dumps(d, indent=2) if d else "no progress yet")
        return
    if a.cmd == "init":
        d.update(
            bootcamp_dir=os.path.abspath(os.path.expanduser(a.bootcamp_dir)),
            hub=os.path.abspath(os.path.expanduser(a.hub)),
            started=d.get("started", now()),
        )
    elif a.cmd == "step":
        lab = d["labs"].setdefault(a.lab, {"started": now()})
        lab["current_step"] = a.step
        d["current_lab"] = a.lab
    elif a.cmd == "done":
        lab = d["labs"].setdefault(a.lab, {})
        lab["completed"] = now()
        lab.pop("current_step", None)
        if d.get("current_lab") == a.lab:
            d["current_lab"] = None
    elif a.cmd == "record":
        d["labs"].setdefault(a.lab, {}).setdefault("notes", {})[a.key] = a.text
    save(path, d)
    print(f"saved {path}")


if __name__ == "__main__":
    sys.exit(main())
