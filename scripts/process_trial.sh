#!/usr/bin/env bash
# One-trial-at-a-time evidence handling on a Mac/UTM host (see docs/run_sheet_utm.md).
#
# The preserved original of each trial is a UTM snapshot named after the trial,
# stored inside the VM's qcow2 disk. Snapshots share unchanged blocks with the
# baseline, so 12 trials per VM cost a few GB each instead of a full image each.
# The raw image is a derived working copy: qemu-img rebuilds it byte-identically
# from the snapshot, so it can be deleted after scoring and re-created later.
#
#   scripts/process_trial.sh acquire <TRIAL_ID> [operator]
#       VM must be stopped (utmctl suspend, then utmctl stop --force).
#       Creates snapshot <TRIAL_ID>, converts it to evidence/<TRIAL_ID>/disk.raw,
#       logs the raw image's SHA-256 in logs/hashes.csv.
#   scripts/process_trial.sh regen <TRIAL_ID>
#       Re-creates disk.raw from the snapshot and checks it against the logged hash.
#   scripts/process_trial.sh release <TRIAL_ID>
#       After scoring AND cross-checking: verifies disk.raw against the logged
#       hash, then deletes it. The snapshot stays.
#
# Environment overrides: CG_VM / OL_VM (default CG-base / OL-base), DISK (path
# to the qcow2 if auto-detection fails), EVIDENCE_DIR, MIN_FREE_GB (default 80).
# Needs: utmctl (installed with UTM), qemu-img (brew install qemu), shasum.
# Written for macOS's bash 3.2.
set -euo pipefail

usage() { sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }
die() { echo "ERROR: $*" >&2; exit 1; }

CMD="${1:-}"; TRIAL="${2:-}"
[ -n "$CMD" ] && [ -n "$TRIAL" ] || usage
[[ "$TRIAL" =~ ^(CG|OL)-C[0-3]-R[1-3]$ || "$TRIAL" =~ ^PILOT-(CG|OL)$ ]] || die "bad trial id: $TRIAL (or PILOT-CG / PILOT-OL for pipeline tests)"
OPERATOR="${3:-$(whoami)}"

REPO="$(cd "$(dirname "$0")/.." && pwd)"
HASHES="$REPO/logs/hashes.csv"
WORK="${EVIDENCE_DIR:-$REPO/evidence}/$TRIAL"
RAW="$WORK/disk.raw"
UTM_DOCS="${UTM_DOCS:-$HOME/itis5250-vms}"  # VMs moved here with UTM's Move button; macOS blocks shell reads of UTM's own container
case "$TRIAL" in
  CG-*|PILOT-CG) VM="${CG_VM:-CG-base}" ;;
  OL-*|PILOT-OL) VM="${OL_VM:-OL-base}" ;;
esac

command -v qemu-img >/dev/null || die "qemu-img missing: brew install qemu"
command -v utmctl >/dev/null || die "utmctl missing: install UTM (brew install --cask utm)"

VMDIR="$UTM_DOCS/$VM.utm"
SNAP_PLIST="${SNAP_PLIST:-$VMDIR/snapshots.plist}"

find_disk() {
  if [ -n "${DISK:-}" ]; then
    [ -f "$DISK" ] || die "DISK not found: $DISK"
    return
  fi
  local n=0 f
  for f in "$VMDIR/Data/"*.qcow2; do
    [ -f "$f" ] || continue
    n=$((n + 1)); DISK="$f"
  done
  [ "$n" -eq 1 ] || die "found $n qcow2 files for $VM in $VMDIR/Data; set DISK=<path>"
}

# UTM names snapshots in its own snapshots.plist ("Title"), but tags the internal
# qcow2 snapshot with a UUID ("BackendIdentifier"). qemu-img needs that tag.
snap_tag() {  # prints the qcow2 tag of the UTM snapshot titled $TRIAL, or nothing
  [ -f "$SNAP_PLIST" ] || return 0
  python3 -I -c '
import plistlib, sys
p = plistlib.load(open(sys.argv[1], "rb"))
m = [s.get("BackendIdentifier", "") for s in p.get("Snapshots", []) if s.get("Title") == sys.argv[2]]
if len(m) > 1: sys.exit("more than one UTM snapshot titled " + sys.argv[2])
print(m[0] if m else "")' "$SNAP_PLIST" "$TRIAL"
}

snap_exists() {  # true if UTM has a snapshot titled $TRIAL AND its tag is inside the qcow2
  TAG=$(snap_tag)
  [ -n "$TAG" ] || return 1
  qemu-img snapshot -U -l "$DISK" | awk 'NR > 2 { print $2 }' | grep -qx "$TAG"
}

logged_hash() {
  [ -f "$HASHES" ] || return 0
  awk -F, -v t="$TRIAL" '$1 == t && $2 ~ /^disk\.raw/ { h = $3 } END { print h }' "$HASHES"
}

sha() { shasum -a 256 "$1" | cut -d' ' -f1; }
now() { date '+%Y-%m-%d %H:%M:%S'; }

convert_snapshot() {
  local free
  free=$(df -g "$WORK" | awk 'NR == 2 { print $4 }')
  [ "$free" -ge "${MIN_FREE_GB:-80}" ] || die "only ${free} GB free in $WORK (need ${MIN_FREE_GB:-80})"
  [ ! -e "$RAW" ] || die "$RAW already exists; remove it or use release first"
  echo "Converting snapshot $TRIAL (qcow2 tag $TAG) of $VM to $RAW"
  qemu-img convert -p -O raw -l "snapshot.name=$TAG" "$DISK" "$RAW"
}

case "$CMD" in
  acquire)
    utmctl status "$VM" | grep -qi stopped \
      || die "$VM is not stopped. Run: utmctl suspend $VM && utmctl stop $VM --force"
    find_disk
    [ -z "$(snap_tag)" ] || die "UTM already has a snapshot titled $TRIAL for $VM"
    [ -z "$(logged_hash)" ] || die "logs/hashes.csv already has a disk.raw hash for $TRIAL"
    mkdir -p "$WORK"

    echo "[1/3] Creating UTM snapshot $TRIAL (preserved original)"
    utmctl snapshot create "$VM" --name "$TRIAL"
    snap_exists || die "UTM did not create an internal qcow2 snapshot for $TRIAL in $DISK.
Check $SNAP_PLIST and 'qemu-img snapshot -U -l $DISK'; this workflow needs internal snapshots."

    echo "[2/3] Converting to raw"
    convert_snapshot

    echo "[3/3] Hashing"
    H=$(sha "$RAW")
    echo "$TRIAL,disk.raw (UTM snapshot $TRIAL = qcow2 tag $TAG of $VM),$H,$(now),$OPERATOR," >> "$HASHES"
    echo "SHA-256 $H logged in logs/hashes.csv"
    echo "Next: restore baseline (utmctl snapshot restore $VM --snapshot baseline), then export"
    echo "artifacts and score as in docs/run_sheet_utm.md step 4."
    ;;

  regen)
    find_disk
    snap_exists || die "no snapshot $TRIAL in $DISK"
    H0=$(logged_hash); [ -n "$H0" ] || die "no logged disk.raw hash for $TRIAL"
    mkdir -p "$WORK"
    convert_snapshot
    H=$(sha "$RAW")
    if [ "$H" = "$H0" ]; then
      echo "OK: rebuilt disk.raw matches the logged hash $H0"
    else
      die "MISMATCH: rebuilt $H, logged $H0. Do not analyze; log it in logs/deviations.md"
    fi
    ;;

  release)
    [ -f "$RAW" ] || die "$RAW not found"
    [ -f "$REPO/analysis/hits/$TRIAL.csv" ] || [ "${FORCE:-0}" = 1 ] \
      || die "analysis/hits/$TRIAL.csv missing: score and cross-check first (FORCE=1 to override)"
    find_disk
    snap_exists || die "no snapshot $TRIAL in $DISK: refusing to delete the only copy"
    H0=$(logged_hash); [ -n "$H0" ] || die "no logged disk.raw hash for $TRIAL"
    H=$(sha "$RAW")
    [ "$H" = "$H0" ] || die "disk.raw hash $H differs from logged $H0: keeping it; log in logs/deviations.md"
    rm -f "$RAW"
    echo "Deleted $RAW (hash verified; rebuild with: $0 regen $TRIAL)"
    ;;

  *) usage ;;
esac
