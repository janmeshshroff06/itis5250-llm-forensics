#!/usr/bin/env python3
"""Search trial evidence for planted markers and score recovery against ground truth.

Two commands:

  scan       Search one trial's evidence (a disk image, a single file, or a folder of
             exported files) and score each of the 14 items:
               prompt1-6  complete if the full prompt text is found
               reply1-6   complete if the verbatim reply text from the reply log is found
               fileA/B    complete if the file's exact bytes are found (same SHA-256)
             Writes analysis/results/<trial>__<tag>_items.csv and _hits.csv.

  summarize  Combine every scan (best result per item across all evidence sources for a
             trial) into analysis/summary_by_trial.csv and analysis/summary_by_cell.csv.

How it works: the script scans the evidence once for this trial's markers (PRM-/FILA-/FILB-)
in UTF-8 and UTF-16LE, then looks at the bytes around each hit for the full ground-truth
text. Text is compared after collapsing whitespace and undoing JSON and HTML escaping, so a
message stored inside a JSON record still counts. It reads evidence only; it never writes to it.

Statuses, best to worst:
  complete     full text (or exact file bytes) found next to a marker
  partial      marker found with a recognisable fragment of that item
  marker_only  marker found, but nothing shows whether it belongs to the prompt or the reply
  absent       marker not found at all

Limits: data stored compressed (some Chrome Cache and IndexedDB records) or encrypted is not
visible to a raw search. Decode those stores first and scan the decoded output as a folder.

Usage:
  python score_recovery.py scan --trial CG-C2-R1 --evidence E:\\LLMLab\\working\\CG-C2-R1\\CG-C2-R1.vmdk
  python score_recovery.py scan --trial CG-C2-R1 --evidence E:\\LLMLab\\exports\\CG-C2-R1 --tag exports
  python score_recovery.py summarize
"""
import argparse
import csv
import glob
import hashlib
import html
import os
import re
import sys
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNK = 64 * 1024 * 1024
WINDOW = 64 * 1024          # bytes kept on each side of a marker hit
FRAGMENT = 40               # characters that count as a recognisable fragment
RANK = {"complete": 3, "partial": 2, "marker_only": 1, "absent": 0}
ENCODINGS = ("utf-8", "utf-16-le")
TRIAL_RE = re.compile(r"^(CG|OL)-C[0-3]-R[1-3]$|^PILOT")


# ---------- ground truth ----------

def load_trial(trial, materials, reply_log):
    """Return the 14 scoreable items for one trial."""
    gt_path = os.path.join(materials, "ground_truth.csv")
    gt = None
    with open(gt_path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["trial_id"] == trial:
                gt = row
    if gt is None:
        sys.exit(f"Trial {trial} is not in {gt_path}")

    prompts = {}
    with open(os.path.join(materials, trial, "prompts.txt"), encoding="utf-8") as f:
        for line in f:
            m = re.match(r"Prompt (\d+): (.*)$", line.rstrip("\r\n"))
            if m:
                prompts[int(m.group(1))] = m.group(2)

    replies = {}
    if reply_log and os.path.exists(reply_log):
        with open(reply_log, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if row["trial_id"] == trial and row.get("verbatim_text", "").strip():
                    replies[int(row["item"].replace("reply", ""))] = row["verbatim_text"]

    items = []
    for i in range(1, 7):
        marker = gt[f"prompt{i}_marker"]
        items.append({"item": f"prompt{i}", "kind": "prompt", "marker": marker,
                      "text": prompts.get(i, ""), "lead": prompts.get(i, "")[:FRAGMENT],
                      "tag": f"code word {marker}"})
        rtext = replies.get(i, "")
        items.append({"item": f"reply{i}", "kind": "reply", "marker": marker,
                      "text": rtext, "lead": rtext[:FRAGMENT], "tag": None})
    for k in ("fileA", "fileB"):
        path = os.path.join(materials, trial, gt[f"{k}_name"])
        with open(path, "rb") as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest() != gt[f"{k}_sha256"]:
            sys.exit(f"{path} does not match its ground-truth SHA-256; re-clone trial_materials first.")
        items.append({"item": k, "kind": "file", "marker": gt[f"{k}_marker"],
                      "bytes": data, "text": data.decode("utf-8"), "lead": "", "tag": None})
    return items


# ---------- text normalisation ----------

_JSON_ESC = re.compile(r'\\(u[0-9a-fA-F]{4}|["\\/bfnrt])')
_SIMPLE = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}


def json_unescape(s):
    return _JSON_ESC.sub(lambda m: chr(int(m.group(1)[1:], 16)) if m.group(1)[0] == "u"
                         else _SIMPLE[m.group(1)], s)


def squash(s):
    return re.sub(r"\s+", " ", s).strip()


def views(raw_text):
    """The window as stored, JSON-unescaped (twice, for nested JSON) and HTML-unescaped."""
    once = json_unescape(raw_text)
    out = {squash(raw_text), squash(once), squash(json_unescape(once)), squash(html.unescape(raw_text))}
    return out


def contains(haystacks, needle):
    n = squash(needle)
    return bool(n) and any(n in h for h in haystacks)


# ---------- evidence scanning ----------

def evidence_files(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, _, names in os.walk(p):
                for n in sorted(names):
                    yield os.path.join(root, n)
        elif os.path.isfile(p):
            yield p
        else:
            sys.exit(f"Evidence not found: {p}")


def build_pattern(markers):
    alts = []
    for m in sorted(set(markers)):
        for enc in ENCODINGS:
            alts.append(re.escape(m.encode(enc)))
    return re.compile(b"|".join(alts)), max(len(m.encode("utf-16-le")) for m in markers)


def find_hits(path, pattern, maxlen, marker_by_bytes):
    """Yield (offset, encoding, marker) for every marker occurrence in one file."""
    overlap = maxlen - 1
    seen = set()
    with open(path, "rb") as f:
        base = 0
        tail = b""
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            buf = tail + chunk
            start = base - len(tail)
            for m in pattern.finditer(buf):
                off = start + m.start()
                if off not in seen:
                    seen.add(off)
                    enc, marker = marker_by_bytes[m.group(0)]
                    yield off, enc, marker
            tail = buf[-overlap:] if overlap > 0 else b""
            base += len(chunk)
            if len(seen) > 100000:  # keep memory bounded on huge images
                seen = {o for o in seen if o >= base - overlap}


def read_window(path, off, enc):
    lo = max(0, off - WINDOW)
    if enc == "utf-16-le" and (off - lo) % 2:
        lo += 1
    with open(path, "rb") as f:
        f.seek(lo)
        raw = f.read(2 * WINDOW)
    return raw, raw.decode(enc, errors="ignore")


def scan(args):
    if not TRIAL_RE.match(args.trial):
        sys.exit("Trial ID must look like CG-C2-R1 or OL-C0-R3 (or start with PILOT).")
    trial_for_gt = args.as_trial or args.trial
    items = load_trial(trial_for_gt, args.materials, args.reply_log)
    missing = [it["item"] for it in items if it["kind"] == "reply" and not it["text"]]
    if missing:
        print(f"WARNING: no verbatim text in the reply log for {', '.join(missing)}; "
              "those replies can only score partial/marker_only.")

    markers = [it["marker"] for it in items]
    pattern, maxlen = build_pattern(markers)
    marker_by_bytes = {m.encode(enc): (enc, m) for m in markers for enc in ENCODINGS}

    best = {it["item"]: {"status": "absent", "source": "", "offset": "", "hits": 0} for it in items}
    hit_rows = []
    total_bytes = 0

    for path in evidence_files(args.evidence):
        size = os.path.getsize(path)
        total_bytes += size
        rel = path
        if size > 1024 ** 3:
            print(f"Scanning {path} ({size / 1024 ** 3:.1f} GB)...")
        for off, enc, marker in find_hits(path, pattern, maxlen, marker_by_bytes):
            raw, text = read_window(path, off, enc)
            hay = views(text)
            matched = []
            for it in items:
                if it["marker"] != marker:
                    continue
                if it["kind"] == "file":
                    if it["bytes"] in raw:
                        status = "complete"
                    else:
                        status = "partial"  # marker or extracted text only, not the original bytes
                elif it["text"] and contains(hay, it["text"]):
                    status = "complete"
                elif (it["lead"] and contains(hay, it["lead"])) or (it["tag"] and contains(hay, it["tag"])) \
                        or (it["kind"] == "reply" and it["text"] and contains(hay, it["text"][-FRAGMENT:])):
                    status = "partial"
                else:
                    status = "marker_only"
                b = best[it["item"]]
                b["hits"] += 1
                if RANK[status] > RANK[b["status"]]:
                    b.update(status=status, source=rel, offset=off)
                matched.append(f"{it['item']}:{status}")
            hit_rows.append([rel, off, enc, marker, ";".join(matched)])

    os.makedirs(args.out, exist_ok=True)
    tag = args.tag or re.sub(r"[^A-Za-z0-9_.-]+", "_", os.path.basename(os.path.normpath(args.evidence[0])))
    stem = os.path.join(args.out, f"{args.trial}__{tag}")
    with open(stem + "_items.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trial_id", "evidence_tag", "item", "status", "best_source", "best_offset", "marker_hits"])
        for it in items:
            b = best[it["item"]]
            w.writerow([args.trial, tag, it["item"], b["status"], b["source"], b["offset"], b["hits"]])
    with open(stem + "_hits.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "offset", "encoding", "marker", "item_status"])
        w.writerows(hit_rows)

    counts = defaultdict(int)
    for b in best.values():
        counts[b["status"]] += 1
    print(f"{args.trial}: scanned {total_bytes / 1024 ** 2:.1f} MB, {len(hit_rows)} marker hits")
    for it in items:
        b = best[it["item"]]
        print(f"  {it['item']:<8} {b['status']:<12} {b['source']}{' @ ' + str(b['offset']) if b['source'] else ''}")
    print(f"Wrote {stem}_items.csv and {stem}_hits.csv")


# ---------- summary ----------

def summarize(args):
    files = sorted(glob.glob(os.path.join(args.results, "*_items.csv")))
    if not files:
        sys.exit(f"No *_items.csv files in {args.results}; run scan first.")
    best = {}
    tags = defaultdict(set)
    for p in files:
        with open(p, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r["trial_id"].startswith("PILOT"):
                    continue
                key = (r["trial_id"], r["item"])
                tags[r["trial_id"]].add(r["evidence_tag"])
                if key not in best or RANK[r["status"]] > RANK[best[key]]:
                    best[key] = r["status"]

    trials = sorted({t for t, _ in best})
    rows = []
    for t in trials:
        st = {i: best.get((t, i), "absent") for i in
              [f"prompt{n}" for n in range(1, 7)] + [f"reply{n}" for n in range(1, 7)] + ["fileA", "fileB"]}
        text = [s for i, s in st.items() if not i.startswith("file")]
        files_ = [st["fileA"], st["fileB"]]
        env, cond, rep = t.split("-")
        rows.append({
            "trial_id": t, "environment": env, "condition": cond, "rep": rep,
            "messages_complete": text.count("complete"),
            "messages_partial": text.count("partial") + text.count("marker_only"),
            "message_rate_pct": round(100 * text.count("complete") / 12, 1),
            "files_complete": files_.count("complete"),
            "file_rate_pct": round(100 * files_.count("complete") / 2, 1),
            "items_complete_of_14": text.count("complete") + files_.count("complete"),
            "combined_rate_pct": round(100 * (text.count("complete") + files_.count("complete")) / 14, 1),
            "evidence_scanned": ";".join(sorted(tags[t])),
            **{f"{i}_status": s for i, s in st.items()},
        })

    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "summary_by_trial.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    cells = defaultdict(list)
    for r in rows:
        cells[(r["environment"], r["condition"])].append(r)
    cell_rows = []
    for env in ("CG", "OL"):
        for cond in ("C0", "C1", "C2", "C3"):
            rs = cells.get((env, cond), [])
            out = {"environment": env, "condition": cond, "trials_done": len(rs)}
            for col in ("message_rate_pct", "file_rate_pct", "combined_rate_pct"):
                vals = [r[col] for r in rs]
                out[f"{col}_mean"] = round(sum(vals) / len(vals), 1) if vals else ""
                out[f"{col}_min"] = min(vals) if vals else ""
                out[f"{col}_max"] = max(vals) if vals else ""
            cell_rows.append(out)
    with open(os.path.join(args.out, "summary_by_cell.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cell_rows[0]))
        w.writeheader()
        w.writerows(cell_rows)

    print(f"{'Env':<4}{'Cond':<6}{'n':<3}{'Messages % (min-max)':<24}{'Files % (min-max)':<22}")
    for c in cell_rows:
        if c["trials_done"]:
            print(f"{c['environment']:<4}{c['condition']:<6}{c['trials_done']:<3}"
                  f"{c['message_rate_pct_mean']:>6} ({c['message_rate_pct_min']}-{c['message_rate_pct_max']})".ljust(33)
                  + f"{c['file_rate_pct_mean']:>6} ({c['file_rate_pct_min']}-{c['file_rate_pct_max']})")
        else:
            print(f"{c['environment']:<4}{c['condition']:<6}0  not run yet")
    print(f"Wrote {args.out}/summary_by_trial.csv and summary_by_cell.csv")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="search one trial's evidence")
    s.add_argument("--trial", required=True, help="trial ID, e.g. CG-C2-R1")
    s.add_argument("--evidence", required=True, nargs="+", help="image file(s) and/or exported folder(s)")
    s.add_argument("--tag", help="short name for this evidence source (default: file/folder name)")
    s.add_argument("--as-trial", help="score a PILOT run against this trial's ground truth")
    s.add_argument("--materials", default=os.path.join(REPO, "trial_materials"))
    s.add_argument("--reply-log", default=os.path.join(REPO, "logs", "reply_log.csv"))
    s.add_argument("--out", default=os.path.join(REPO, "analysis", "results"))
    s.set_defaults(func=scan)
    m = sub.add_parser("summarize", help="combine all scans into summary tables")
    m.add_argument("--results", default=os.path.join(REPO, "analysis", "results"))
    m.add_argument("--out", default=os.path.join(REPO, "analysis"))
    m.set_defaults(func=summarize)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
