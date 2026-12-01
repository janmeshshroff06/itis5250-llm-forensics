#!/usr/bin/env python3
"""Turn analysis/item_scores.csv into the paper's tables and chart.

Writes:
  analysis/trial_summary.csv   one row per trial (complete / partial / absent, % complete)
  analysis/cell_summary.csv    environment x condition: mean, min, max of % complete
  analysis/results_tables.md   Markdown tables to paste into the Analysis section
  analysis/recovery_chart.png  % complete by condition, strict and normalized panels, one line per environment (if matplotlib)
"""
import csv
from collections import defaultdict
from pathlib import Path

A = Path(__file__).resolve().parent.parent / "analysis"
ENV = {"CG": "ChatGPT (Chrome)", "OL": "Ollama + Open WebUI"}
CONDS = ["C0", "C1", "C2"]  # C3 dropped (18-trial design, logs/deviations.md)

rows = list(csv.DictReader(open(A / "item_scores.csv", encoding="utf-8")))
by_trial = defaultdict(list)
for r in rows:
    by_trial[r["trial_id"]].append(r)

trials = []
for t, items in sorted(by_trial.items()):
    # items scored "n/a" (e.g. an upload the app refused) are left out of the denominator
    items = [i for i in items if i["score"] != "n/a"]
    c = sum(i["score"] == "complete" for i in items)
    cn = sum(i.get("score_normalized", i["score"]) == "complete" for i in items)
    p = sum(i["score"] == "partial" for i in items)
    kinds = {k: sum(i["score"] == "complete" for i in items if i["kind"] == k) for k in ("prompt", "reply", "file")}
    trials.append({"trial_id": t, "environment": t[:2], "condition": t[3:5], "rep": t[-1], "items": len(items),
                   "complete": c, "partial": p, "absent": len(items) - c - p,
                   "prompts_complete": kinds["prompt"], "replies_complete": kinds["reply"], "files_complete": kinds["file"],
                   "pct_complete": round(100 * c / len(items), 1),
                   "pct_any": round(100 * (c + p) / len(items), 1),
                   "complete_normalized": cn, "pct_complete_normalized": round(100 * cn / len(items), 1)})
with open(A / "trial_summary.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(trials[0].keys()))
    w.writeheader(); w.writerows(trials)

cells = []
for e in ENV:
    for cond in CONDS:
        v = [t["pct_complete"] for t in trials if t["environment"] == e and t["condition"] == cond]
        va = [t["pct_any"] for t in trials if t["environment"] == e and t["condition"] == cond]
        vn = [t["pct_complete_normalized"] for t in trials if t["environment"] == e and t["condition"] == cond]
        if v:
            cells.append({"environment": ENV[e], "condition": cond, "n": len(v),
                          "mean_pct_complete": round(sum(v) / len(v), 1), "min": min(v), "max": max(v),
                          "mean_pct_any": round(sum(va) / len(va), 1),
                          "mean_pct_complete_normalized": round(sum(vn) / len(vn), 1)})
with open(A / "cell_summary.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(cells[0].keys()))
    w.writeheader(); w.writerows(cells)

md = ["| Environment | Condition | n | Mean % complete (strict) | Range | Mean % complete (normalized) | Mean % complete or partial |", "|---|---|---|---|---|---|---|"]
md += [f"| {c['environment']} | {c['condition']} | {c['n']} | {c['mean_pct_complete']} | {c['min']}-{c['max']} | {c['mean_pct_complete_normalized']} | {c['mean_pct_any']} |" for c in cells]
md += ["", "| Trial | Items | Prompts (/6) | Replies (/6) | Files | Complete strict | Complete normalized | Partial | % complete strict |", "|---|---|---|---|---|---|---|---|---|"]
md += [f"| {t['trial_id']} | {t['items']} | {t['prompts_complete']} | {t['replies_complete']} | {t['files_complete']} | {t['complete']} | {t['complete_normalized']} | {t['partial']} | {t['pct_complete']} |" for t in trials]
(A / "results_tables.md").write_text("\n".join(md) + "\n", encoding="utf-8")

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), dpi=200, sharey=True)
    for ax, key, title in ((axes[0], "pct_complete", "Strict (exact text)"),
                           (axes[1], "pct_complete_normalized", "Normalized (formatting removed)")):
        for e, color in (("CG", "#2a6fdb"), ("OL", "#d9822b")):
            xs, ys, lo, hi = [], [], [], []
            for i, cond in enumerate(CONDS):
                v = [t[key] for t in trials if t["environment"] == e and t["condition"] == cond]
                if v:
                    m = sum(v) / len(v)
                    xs.append(i); ys.append(m); lo.append(m - min(v)); hi.append(max(v) - m)
                    ax.scatter([i] * len(v), v, color=color, alpha=0.35, s=14)
            ax.errorbar(xs, ys, yerr=[lo, hi], color=color, marker="o", capsize=4, label=ENV[e])
        ax.set_title(title, fontsize=10)
        ax.set_xticks(range(len(CONDS)), ["C0 intact", "C1 app delete", "C2 + clear\nChrome"])
        ax.set_ylim(-5, 105); ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=0.3)
    axes[0].set_ylabel("Items recovered complete (%)")
    axes[0].legend(frameon=False, loc="lower left"); fig.tight_layout()
    fig.savefig(A / "recovery_chart.png")
except ImportError:
    print("matplotlib not installed; chart skipped")
print((A / "results_tables.md").read_text())
