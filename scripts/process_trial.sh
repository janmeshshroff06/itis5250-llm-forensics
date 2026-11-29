#!/usr/bin/env bash
# Process ONE trial end to end on the Mac host, keeping only small results,
# so only one disk image exists at a time.
#
#   scripts/process_trial.sh <TRIAL_ID> <path/to/vm-disk.qcow2> [operator]
#
# Run it AFTER the condition is applied, the 10-minute wait is over and the VM
# is paused (UTM: Pause button, or `utmctl suspend <vm>`).
#
# Steps: hash the VM disk -> convert to a sparse raw image -> hash it -> score
# it -> keep hits/scores -> delete the raw image. Hashes go to logs/hashes.csv.
# Requires: qemu-img (brew install qemu), python3. Optional: pip3 install pyahocorasick
set -euo pipefail

TRIAL="${1:?trial id, e.g. OL-C1-R1}"
DISK="${2:?path to the VM's .qcow2 disk}"
OPERATOR="${3:-$(whoami)}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${EVIDENCE_DIR:-$REPO/evidence}/$TRIAL"
RAW="$WORK/disk.raw"

[[ "$TRIAL" =~ ^(CG|OL)-C[0-3]-R[1-3]$ ]] || { echo "bad trial id: $TRIAL"; exit 1; }
[[ -f "$DISK" ]] || { echo "disk not found: $DISK"; exit 1; }
command -v qemu-img >/dev/null || { echo "install qemu first: brew install qemu"; exit 1; }
mkdir -p "$WORK"

need=$(( $(qemu-img info --output=json "$DISK" | python3 -c 'import json,sys;print(json.load(sys.stdin)["actual-size"])') / 1024 / 1024 / 1024 + 5 ))
free=$(df -g "$WORK" | awk 'NR==2{print $4}')
(( free > need )) || { echo "only ${free} GB free, need ~${need} GB"; exit 1; }

now() { date '+%Y-%m-%d %H:%M:%S'; }
log_hash() { echo "$TRIAL,$1,$2,$(now),$OPERATOR," >> "$REPO/logs/hashes.csv"; }

echo "[1/5] hashing acquired VM disk (original evidence)"
H_SRC=$(shasum -a 256 "$DISK" | cut -d' ' -f1)
log_hash "$(basename "$DISK")" "$H_SRC"

echo "[2/5] converting to sparse raw image"
qemu-img convert -O raw "$DISK" "$RAW"
H_SRC2=$(shasum -a 256 "$DISK" | cut -d' ' -f1)
[[ "$H_SRC" == "$H_SRC2" ]] || { echo "VM disk changed during conversion - was the VM paused?"; exit 1; }

echo "[3/5] hashing raw image"
H_RAW=$(shasum -a 256 "$RAW" | cut -d' ' -f1)
log_hash "disk.raw" "$H_RAW"

echo "[4/5] scoring"
python3 "$REPO/scripts/score_evidence.py" --trial "$TRIAL" --evidence "$WORK" \
  | tee "$WORK/score_summary.txt"

echo "[5/5] removing raw image (hash is in logs/hashes.csv)"
if [[ "${KEEP_RAW:-0}" == "1" ]]; then
  echo "KEEP_RAW=1: keeping $RAW"
else
  rm -f "$RAW"
fi
echo "Done: $TRIAL. Commit analysis/item_scores.csv, analysis/hits/$TRIAL.csv and logs/. Then restore the VM to 'baseline'."
