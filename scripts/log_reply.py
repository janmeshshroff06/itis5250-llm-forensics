#!/usr/bin/env python3
"""Log one model reply verbatim into logs/reply_log.csv from the Mac clipboard.

Use right after clicking the reply's copy button inside the VM (UTM clipboard
sharing puts the text on the Mac clipboard):

    python3 scripts/log_reply.py OL-C0-R1 reply3

Writes verbatim_text (exactly as copied), timestamp_local (now) and
reply_contains_marker (yes/no, the trial's prompt marker for that item) into the
existing row. Refuses to overwrite a filled row unless --force is given, and
refuses text that does not look like a reply (empty, or contains another
item's marker).
"""
import argparse
import csv
import datetime as dt
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "logs" / "reply_log.csv"
GT = ROOT / "trial_materials" / "ground_truth.csv"

ap = argparse.ArgumentParser()
ap.add_argument("trial")
ap.add_argument("item", choices=[f"reply{i}" for i in range(1, 7)])
ap.add_argument("--force", action="store_true", help="overwrite a row that is already filled")
a = ap.parse_args()

import os
env = dict(os.environ, LANG="en_US.UTF-8", LC_ALL="en_US.UTF-8")  # pbpaste emits UTF-8 only under a UTF-8 locale
text = subprocess.run(["pbpaste"], capture_output=True, check=True, env=env).stdout.decode("utf-8")
if not text.strip():
    sys.exit("clipboard is empty: click the reply's copy button in the VM first")

gt = {r["trial_id"]: r for r in csv.DictReader(open(GT, encoding="utf-8", newline=""))}
if a.trial not in gt:
    sys.exit(f"unknown trial {a.trial}")
n = int(a.item[-1])
marker = gt[a.trial][f"prompt{n}_marker"]
others = [gt[a.trial][f"prompt{i}_marker"] for i in range(1, 7) if i != n]
if any(m in text for m in others):
    sys.exit("clipboard holds another item's marker: wrong reply copied?")

rows = list(csv.DictReader(open(LOG, encoding="utf-8-sig", newline="")))
fields = ["trial_id", "item", "verbatim_text", "timestamp_local", "reply_contains_marker"]
hit = [r for r in rows if r["trial_id"] == a.trial and r["item"] == a.item]
if len(hit) != 1:
    sys.exit(f"expected one row for {a.trial},{a.item}, found {len(hit)}")
r = hit[0]
if r["verbatim_text"].strip() and not a.force:
    sys.exit(f"{a.trial},{a.item} is already filled; use --force to overwrite")

r["verbatim_text"] = text
r["timestamp_local"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
r["reply_contains_marker"] = "yes" if marker in text else "no"

with open(LOG, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)  # default \r\n matches the file
    w.writeheader()
    w.writerows(rows)
print(f"{a.trial} {a.item}: {len(text)} chars, marker {marker} present: {r['reply_contains_marker']}, logged {r['timestamp_local']}")
