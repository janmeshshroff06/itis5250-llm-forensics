#!/usr/bin/env python3
"""Generate per-trial prompts, synthetic upload files and a ground-truth file.

Usage: python3 make_trial_materials.py OUTPUT_DIR
Keep OUTPUT_DIR OUTSIDE the test VMs (ground truth + upload originals).
Line endings are fixed (LF for .txt, CRLF for .csv via the csv module) so the
SHA-256 values in ground_truth.csv are the same on Windows, macOS and Linux.
"""
import csv
import hashlib
import os
import random
import sys

SEED = 5250  # fixed so the same markers can be regenerated
ENVS = {"CG": "ChatGPT (Chrome)", "OL": "Ollama + Open WebUI"}
# The markers come from one seeded random stream, drawn in this order. C3 was
# dropped (18-trial design, logs/deviations.md) but its draws stay in the stream,
# so every C0-C2 marker and file hash is unchanged from the original 24-trial set.
DRAW_CONDS = ["C0", "C1", "C2", "C3"]
CONDS = ["C0", "C1", "C2"]  # conditions actually run and written out
REPS = [1, 2, 3]

PROMPTS = [
    "Explain in three sentences how a hash function works. End your reply with the code word {m}.",
    "List four common causes of slow Wi-Fi. End your reply with the code word {m}.",
    "Write a two-sentence summary of how photosynthesis works. End your reply with the code word {m}.",
    "Give me a short packing list for a weekend hiking trip. End your reply with the code word {m}.",
    "Describe the difference between a stack and a queue in two sentences. End your reply with the code word {m}.",
    "Suggest three names for a small bakery. End your reply with the code word {m}.",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def main(out):
    rng = random.Random(SEED)
    os.makedirs(out, exist_ok=True)
    used = set()

    def marker(prefix):
        while True:
            m = f"{prefix}-{rng.getrandbits(40):010x}".upper()
            if m not in used:
                used.add(m)
                return m

    rows = []
    for env in ENVS:
        for cond in DRAW_CONDS:
            for rep in REPS:
                tid = f"{env}-{cond}-R{rep}"
                pm = [marker("PRM") for _ in range(6)]
                fa_m, fb_m = marker("FILA"), marker("FILB")
                if cond not in CONDS:
                    continue  # dropped condition: markers drawn, nothing written
                d = os.path.join(out, tid)
                os.makedirs(d, exist_ok=True)

                with open(os.path.join(d, "prompts.txt"), "w", encoding="utf-8", newline="\n") as f:
                    for i, (p, m) in enumerate(zip(PROMPTS, pm), 1):
                        f.write(f"Prompt {i}: {p.format(m=m)}\n")

                fa = os.path.join(d, f"memo_{tid}.txt")
                with open(fa, "w", encoding="utf-8", newline="\n") as f:
                    f.write(
                        f"Internal test memo for trial {tid}.\n"
                        "This file contains no real data.\n"
                        f"Unique marker: {fa_m}\n"
                        "The quick brown fox jumps over the lazy dog.\n"
                    )
                fb = os.path.join(d, f"table_{tid}.csv")
                with open(fb, "w", encoding="utf-8", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["id", "item", "marker"])
                    w.writerow([1, "alpha", fb_m])
                    w.writerow([2, "beta", "TEST-ROW-2"])
                    w.writerow([3, "gamma", "TEST-ROW-3"])

                rows.append(
                    [tid, ENVS[env], cond, rep]
                    + pm
                    + [fa_m, os.path.basename(fa), sha256(fa),
                       fb_m, os.path.basename(fb), sha256(fb)]
                )

    header = (["trial_id", "environment", "condition", "rep"]
              + [f"prompt{i}_marker" for i in range(1, 7)]
              + ["fileA_marker", "fileA_name", "fileA_sha256",
                 "fileB_marker", "fileB_name", "fileB_sha256"])
    with open(os.path.join(out, "ground_truth.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

    # Fill in during each trial: copy each reply verbatim, plus timestamps.
    with open(os.path.join(out, "reply_log_template.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trial_id", "item", "verbatim_text", "timestamp_local",
                    "reply_contains_marker"])
        for r in rows:
            for i in range(1, 7):
                w.writerow([r[0], f"reply{i}", "", "", ""])
    print(f"Wrote {len(rows)} trials to {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "trial_materials")
