#!/usr/bin/env bash
# Build the read-only "trial disc" for ONE trial: an ISO holding only that
# trial's two upload files, attached to the VM's empty CD/DVD drive so Chrome
# can upload them without the files ever being written to the VM's own disk.
# (Replaces the read-only SMB share; see docs/run_sheet_utm.md.)
#
#   scripts/make_trial_iso.sh <TRIAL_ID>
#
# Checks both files against ground_truth.csv before AND after packing (it mounts
# the finished ISO read-only and re-hashes the files inside), then prints the
# ISO's own SHA-256 for logs/hashes.csv. Output: $ISO_DIR/<TRIAL_ID>.iso
# (default ~/itis5250-vms/trial-iso, outside the repo and outside the VM disks).
# Written for macOS's bash 3.2.
set -euo pipefail
die() { echo "ERROR: $*" >&2; exit 1; }

TRIAL="${1:-}"
[[ "$TRIAL" =~ ^(CG|OL)-C[0-2]-R[1-3]$ ]] || die "usage: $0 <TRIAL_ID>, e.g. OL-C0-R1"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
TM="$REPO/trial_materials"
ISO_DIR="${ISO_DIR:-$HOME/itis5250-vms/trial-iso}"
ISO="$ISO_DIR/$TRIAL.iso"

row=$(tr -d '\r' < "$TM/ground_truth.csv" | awk -F, -v t="$TRIAL" '$1 == t')
[ -n "$row" ] || die "$TRIAL not in ground_truth.csv"
hdr=$(head -1 "$TM/ground_truth.csv" | tr -d '\r')
col() { echo "$hdr" | tr ',' '\n' | grep -nx "$1" | cut -d: -f1; }
A_NAME=$(echo "$row" | cut -d, -f"$(col fileA_name)"); A_SHA=$(echo "$row" | cut -d, -f"$(col fileA_sha256)")
B_NAME=$(echo "$row" | cut -d, -f"$(col fileB_name)"); B_SHA=$(echo "$row" | cut -d, -f"$(col fileB_sha256)")

sha() { shasum -a 256 "$1" | cut -d' ' -f1; }
check() {  # <file> <expected>
  local h; h=$(sha "$1")
  [ "$h" = "$2" ] || die "$(basename "$1"): sha256 $h != ground truth $2"
  echo "  OK $(basename "$1") $h"
}

echo "[1/3] Checking originals against ground_truth.csv"
check "$TM/$TRIAL/$A_NAME" "$A_SHA"
check "$TM/$TRIAL/$B_NAME" "$B_SHA"

echo "[2/3] Building $ISO"
mkdir -p "$ISO_DIR"
[ ! -e "$ISO" ] || die "$ISO already exists; delete it first if you really want to rebuild"
STAGE=$(mktemp -d); trap 'rm -rf "$STAGE"' EXIT
cp "$TM/$TRIAL/$A_NAME" "$TM/$TRIAL/$B_NAME" "$STAGE/"
hdiutil makehybrid -quiet -iso -joliet -default-volume-name TRIAL -o "$ISO" "$STAGE"

echo "[3/3] Verifying the files inside the ISO"
MNT=$(mktemp -d)
hdiutil attach -quiet -readonly -nobrowse -mountpoint "$MNT" "$ISO"
check "$MNT/$A_NAME" "$A_SHA"
check "$MNT/$B_NAME" "$B_SHA"
echo "  ISO contents: $(ls "$MNT" | tr '\n' ' ')"
hdiutil detach -quiet "$MNT"; rmdir "$MNT"

echo "ISO SHA-256: $(sha "$ISO")"
echo "Attach it: UTM -> select the VM -> first CD/DVD (empty) -> Browse... -> $ISO"
echo "After the trial: CD/DVD -> Clear, so the next trial never sees these files."
