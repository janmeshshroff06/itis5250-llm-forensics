#!/usr/bin/env python3
"""Score one trial's evidence against ground truth.

Searches every file under an evidence folder (raw disk images, exported
folders, webui.db / -wal, Chrome profile copies, pagefile, string dumps) for
the trial's 14 items and writes one row per item:

    complete  prompt: full prompt text found
              reply:  verbatim reply text (from the reply log) found
              file:   the file's exact bytes found (so they hash to ground truth)
    partial   the item's marker, or a 40-byte segment of its text, found
    absent    nothing found

A second score, score_normalized, also counts a prompt or reply as complete
when its *normalized* text is found: Markdown removed (headings, **bold**,
`code`, list bullets/numbers, checkboxes) and all whitespace collapsed to
single spaces. Some apps keep a plain-text copy of a message (e.g. ChatGPT's
IndexedDB search index stores replies that way), so the strict byte match
misses text that is in fact fully present. Files are never normalized: a file
is complete only if its exact bytes are found. Strict `score` is unchanged.

Each text is searched as UTF-8, UTF-16LE and JSON-escaped UTF-8, because
SQLite, Chrome LevelDB/IndexedDB and HTTP cache store it differently.
Compressed data (gzip/brotli cache bodies, Snappy blocks in LevelDB) is NOT
decompressed: decompress or export those with Autopsy / ChromeCacheView
first and put the output in the evidence folder.

Usage:
  python scripts/score_evidence.py --trial OL-C1-R1 --evidence D:\\evidence\\OL-C1-R1
  python scripts/score_evidence.py --trial OL-C1-R1 --evidence ... --replies logs/reply_log.csv
Results are appended/replaced in analysis/item_scores.csv and a hit list is
written to analysis/hits/<trial>.csv (file, offset, encoding) for the paper.
"""
import argparse
import csv
import hashlib
import json
import mmap
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TM = ROOT / "trial_materials"
SEG = 40  # bytes of a text used for partial matches


def variants(text):
    """Byte patterns a text may appear as on disk."""
    out = {"utf8": text.encode("utf-8"), "utf16le": text.encode("utf-16-le")}
    j = json.dumps(text, ensure_ascii=False)[1:-1].encode("utf-8")
    if j != out["utf8"]:
        out["json"] = j
    ja = json.dumps(text)[1:-1].encode("ascii")
    if ja not in out.values():
        out["json_ascii"] = ja
    if "\r\n" not in text and "\n" in text:
        out["utf8_crlf"] = text.replace("\n", "\r\n").encode("utf-8")
    return out


def normalize(text):
    """Plain-text form of a message: Markdown removed, whitespace collapsed."""
    t = re.sub(r"^[ \t]{0,3}#{1,6}[ \t]+", "", text, flags=re.M)
    t = re.sub(r"^[ \t]*(?:[-*+][ \t]+(?:\[[ xX]\][ \t]+)?|\d+[.)][ \t]+)", "", t, flags=re.M)
    t = t.replace("**", "").replace("__", "").replace("`", "")
    return re.sub(r"\s+", " ", t).strip()


def segments(text):
    b = text.encode("utf-8")
    if len(b) <= SEG * 2:
        return []
    step = max(SEG, len(b) // 6)
    segs = []
    for i in range(0, len(b) - SEG, step):
        s = b[i:i + SEG].decode("utf-8", "ignore").strip()
        if len(s) >= SEG // 2:
            segs.append(s)
    return segs


def load_items(trial, replies_path):
    gt = {r["trial_id"]: r for r in csv.DictReader(open(TM / "ground_truth.csv", encoding="utf-8"))}
    if trial not in gt:
        sys.exit(f"unknown trial {trial}")
    g = gt[trial]
    prompts = [l.split(": ", 1)[1] for l in (TM / trial / "prompts.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    replies = {}
    if replies_path and Path(replies_path).exists():
        for r in csv.DictReader(open(replies_path, encoding="utf-8-sig")):
            if r["trial_id"] == trial and r["verbatim_text"].strip():
                replies[r["item"]] = r["verbatim_text"].replace("\r\n", "\n").strip()
    items = []
    for i in range(1, 7):
        m = g[f"prompt{i}_marker"]
        items.append({"item": f"prompt{i}", "kind": "prompt", "full": prompts[i - 1], "marker": m})
        items.append({"item": f"reply{i}", "kind": "reply", "full": replies.get(f"reply{i}"), "marker": m})
    for k in ("A", "B"):
        name = g[f"file{k}_name"]
        data = (TM / trial / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != g[f"file{k}_sha256"]:
            sys.exit(f"{name}: checked-out bytes do not match ground_truth SHA-256 (line endings?)")
        items.append({"item": f"file{k}", "kind": "file", "bytes": data, "marker": g[f"file{k}_marker"], "name": name})
    return items


def build_patterns(items):
    """pattern bytes -> list of (item, level, encoding)."""
    pats = {}
    def add(p, tag):
        if len(p) >= 8:
            pats.setdefault(p, []).append(tag)
    for it in items:
        if it["kind"] == "file":
            add(it["bytes"], (it["item"], "complete", "raw"))
            add(it["bytes"].replace(b"\n", b"\r\n"), (it["item"], "content_crlf", "raw"))
            for seg in segments(it["bytes"].decode("utf-8", "ignore")):
                for enc, p in variants(seg).items():
                    add(p, (it["item"], "segment", enc))
        else:
            if it.get("full"):
                for enc, p in variants(it["full"]).items():
                    add(p, (it["item"], "complete", enc))
                n = normalize(it["full"])
                if n != it["full"]:
                    for enc, p in variants(n).items():
                        add(p, (it["item"], "normalized", enc))
                for seg in segments(it["full"]):
                    for enc, p in variants(seg).items():
                        add(p, (it["item"], "segment", enc))
        for enc, p in variants(it["marker"]).items():
            add(p, (it["item"], "marker", enc))
    return pats


def scan_file(path, pats, hits, chunk=64 << 20):
    """One pass per file. Uses pyahocorasick when installed (fast on whole
    disk images); otherwise falls back to bytes.find per pattern."""
    size = path.stat().st_size
    if size == 0:
        return
    longest = max(len(p) for p in pats)
    try:
        import ahocorasick
    except ImportError:
        ahocorasick = None
        if size > 1 << 30 and not getattr(scan_file, "_warned", False):
            scan_file._warned = True
            print("WARNING: pyahocorasick not installed in this Python; falling back to one full pass per "
                  "pattern, which takes several times longer on a disk image. Use .venv/bin/python "
                  "(or pip install pyahocorasick). Results are the same either way.", file=sys.stderr)
    with open(path, "rb") as f:
        if ahocorasick:
            A = getattr(scan_file, "_automaton", None)
            if A is None:
                A = ahocorasick.Automaton()
                for p in pats:
                    A.add_word(p.decode("latin-1"), p)
                A.make_automaton()
                scan_file._automaton = A
            base, tail = 0, b""
            seen = set()
            while True:
                block = f.read(chunk)
                if not block:
                    break
                buf = tail + block
                start = base - len(tail)
                for end, p in A.iter(buf.decode("latin-1")):
                    off = start + end - len(p) + 1
                    if (p, off) in seen:
                        continue
                    seen.add((p, off))
                    for item, level, enc in pats[p]:
                        hits.append({"file": str(path), "offset": off, "len": len(p), "item": item, "level": level, "encoding": enc})
                tail = buf[-(longest - 1):] if longest > 1 else b""
                base += len(block)
                seen = {k for k in seen if k[1] >= base - longest}
            return
        try:
            mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        except (ValueError, OSError):
            return
        with mm:
            for p, tags in pats.items():
                pos = 0
                while True:
                    pos = mm.find(p, pos)
                    if pos < 0:
                        break
                    for item, level, enc in tags:
                        hits.append({"file": str(path), "offset": pos, "len": len(p), "item": item, "level": level, "encoding": enc})
                    pos += 1


def drop_contained(hits):
    """A prompt and its reply share a marker. A marker/segment hit that lies
    inside another item's complete match is evidence for that item only."""
    spans = {}
    for h in hits:
        if h["level"] in ("complete", "normalized"):
            spans.setdefault(h["file"], []).append((h["offset"], h["offset"] + h["len"], h["item"]))
    keep = []
    for h in hits:
        if h["level"] in ("marker", "segment"):
            inside = [it for a, b, it in spans.get(h["file"], []) if a <= h["offset"] and h["offset"] + h["len"] <= b]
            if inside and h["item"] not in inside:
                continue
        keep.append(h)
    return keep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trial", required=True)
    ap.add_argument("--evidence", required=True, help="folder (or single file) of evidence")
    ap.add_argument("--replies", default=str(ROOT / "logs" / "reply_log.csv"))
    ap.add_argument("--out", default=str(ROOT / "analysis"))
    a = ap.parse_args()

    items = load_items(a.trial, a.replies)
    pats = build_patterns(items)
    ev = Path(a.evidence)
    files = [ev] if ev.is_file() else [p for p in ev.rglob("*") if p.is_file()]
    hits = []
    for i, p in enumerate(files, 1):
        print(f"[{i}/{len(files)}] {p}", file=sys.stderr)
        scan_file(p, pats, hits)
    hits = drop_contained(hits)

    rank = {"complete": 3, "content_crlf": 2, "normalized": 2, "segment": 1, "marker": 1}
    rows = []
    for it in items:
        mine = [h for h in hits if h["item"] == it["item"]]
        best = max((rank[h["level"]] for h in mine), default=0)
        score = {3: "complete", 2: "partial", 1: "partial", 0: "absent"}[best]
        norm_hits = [h for h in mine if h["level"] == "normalized"]
        score_norm = "complete" if (score == "complete" or norm_hits) else score
        note = ""
        if it["kind"] == "reply" and not it.get("full"):
            note = "no verbatim reply in reply log; only marker searched"
        if any(h["level"] == "content_crlf" for h in mine) and best < 3:
            note = "content found with CRLF line endings (hash differs)"
        srcs = sorted({os.path.relpath(h["file"], ev if ev.is_dir() else ev.parent) for h in mine if rank[h["level"]] == best})
        rows.append({"trial_id": a.trial, "environment": a.trial[:2], "condition": a.trial[3:5],
                     "rep": a.trial[-1], "item": it["item"], "kind": it["kind"], "score": score,
                     "hit_count": len(mine), "best_sources": "; ".join(srcs[:5]), "note": note,
                     "score_normalized": score_norm,
                     "normalized_sources": "; ".join(sorted({os.path.relpath(h["file"], ev if ev.is_dir() else ev.parent) for h in norm_hits})[:5])})

    out = Path(a.out)
    (out / "hits").mkdir(parents=True, exist_ok=True)
    with open(out / "hits" / f"{a.trial}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["item", "level", "encoding", "file", "offset", "len"])
        w.writeheader()
        for h in hits:
            w.writerow({k: h[k] for k in w.fieldnames})

    scores = out / "item_scores.csv"
    keep = []
    if scores.exists():
        keep = [r for r in csv.DictReader(open(scores, encoding="utf-8")) if r["trial_id"] != a.trial]
    with open(scores, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(sorted(keep + rows, key=lambda r: r["trial_id"]))

    done = sum(r["score"] == "complete" for r in rows)
    part = sum(r["score"] == "partial" for r in rows)
    dn = sum(r["score_normalized"] == "complete" for r in rows)
    print(f"{a.trial}: {done}/14 complete ({done / 14:.0%}), {part} partial, {14 - done - part} absent"
          f" | normalized: {dn}/14 complete ({dn / 14:.0%})")
    for r in rows:
        extra = f" [normalized complete: {r['normalized_sources']}]" if r["score"] != "complete" and r["score_normalized"] == "complete" else ""
        print(f"  {r['item']:8} {r['score']:9} {r['best_sources']} {r['note']}{extra}")


if __name__ == "__main__":
    main()
