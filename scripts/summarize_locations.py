#!/usr/bin/env python3
"""Where was each item's best evidence found?  -> analysis/location_table.md, analysis/location_summary.csv

For every scored item, take the hits at the level that set its (normalized) score:
complete or normalized hits for a complete item, marker or segment hits for a
partial one. Each hit file is mapped to a location category (webui.db-wal,
uploads, Chrome IndexedDB, ...). An item counts once per location it was found in.
"raw image only" = found in disk.raw but in no exported file (unallocated space,
slack, or a file outside the export list).

  python3 scripts/summarize_locations.py
"""
import csv
import re
from collections import defaultdict
from pathlib import Path

A = Path(__file__).resolve().parent.parent / "analysis"
ENV = {"CG": "ChatGPT (Chrome)", "OL": "Ollama + Open WebUI"}
CONDS = ["C0", "C1", "C2"]
RULES = [  # (regex on the export path, category), first match wins
    (r"webui\.db-wal$", "Open WebUI webui.db-wal"),
    (r"webui\.db$", "Open WebUI webui.db"),
    (r"uploads/", "Open WebUI uploads/"),
    (r"vector_db/chroma\.sqlite3", "Open WebUI vector_db/chroma.sqlite3"),
    (r"vector_db/.+/(data_level0|length)\.bin", "Open WebUI vector_db HNSW files"),
    (r"IndexedDB/", "Chrome IndexedDB (chatgpt.com)"),
    (r"/Sessions/", "Chrome Sessions"),
    (r"/History$", "Chrome History"),
    (r"/(Cache|Code Cache)/", "Chrome cache"),
    (r"Local Storage/", "Chrome Local Storage"),
    (r"^pagefile\.sys", "pagefile.sys"),
    (r"^swapfile\.sys", "swapfile.sys"),
]


def category(path):
    p = re.sub(r"^evidence/[^/]+/", "", path)
    if p == "disk.raw":
        return "disk.raw"
    p = re.sub(r"^export/", "", p)
    for rx, name in RULES:
        if re.search(rx, p):
            return name + (" (deleted file)" if ".deleted-" in p else "")
    return "other export: " + p


scores = list(csv.DictReader(open(A / "item_scores.csv", encoding="utf-8")))
found = defaultdict(set)  # (env, cond) -> {(trial, item, location)}
items = defaultdict(set)  # (env, cond) -> {(trial, item)} scored
for r in scores:
    s = r.get("score_normalized") or r["score"]
    if s == "n/a":
        continue
    items[(r["environment"], r["condition"])].add((r["trial_id"], r["item"]))
by_trial = defaultdict(list)
for r in scores:
    by_trial[r["trial_id"]].append(r)
for trial, rows in by_trial.items():
    hits = defaultdict(list)
    f = A / "hits" / f"{trial}.csv"
    if not f.exists():
        continue
    for h in csv.DictReader(open(f, encoding="utf-8")):
        hits[h["item"]].append(h)
    for r in rows:
        s = r.get("score_normalized") or r["score"]
        if s in ("n/a", "absent"):
            continue
        levels = {"complete", "normalized"} if s == "complete" else {"marker", "segment"}
        locs = {category(h["file"]) for h in hits[r["item"]] if h["level"] in levels}
        if locs - {"disk.raw"}:
            locs.discard("disk.raw")
        elif locs:
            locs = {"raw image only"}
        key = (r["environment"], r["condition"])
        for loc in locs:
            found[key].add((trial, r["item"], loc))

rows_out = []
for e in ENV:
    for c in CONDS:
        key = (e, c)
        if not items[key]:
            continue
        per = defaultdict(lambda: {"prompt": 0, "reply": 0, "file": 0})
        for t, it, loc in found[key]:
            per[loc][re.sub(r"\d", "", it).replace("fileA", "file").replace("fileB", "file")
                     if not it.startswith("file") else "file"] += 1
        for loc, k in per.items():
            rows_out.append({"environment": ENV[e], "condition": c, "location": loc,
                             "items_scored": len(items[key]), "prompts": k["prompt"],
                             "replies": k["reply"], "files": k["file"],
                             "items_found": k["prompt"] + k["reply"] + k["file"]})
rows_out.sort(key=lambda r: (r["environment"], r["condition"], -r["items_found"], r["location"]))
with open(A / "location_summary.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
    w.writeheader(); w.writerows(rows_out)

md = ["| Environment | Condition | Location | Items found (of scored) | Prompts | Replies | Files |",
      "|---|---|---|---|---|---|---|"]
md += [f"| {r['environment']} | {r['condition']} | {r['location']} | {r['items_found']} of {r['items_scored']} | "
       f"{r['prompts']} | {r['replies']} | {r['files']} |" for r in rows_out]
(A / "location_table.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
