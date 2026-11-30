#!/usr/bin/env bash
# Export one trial's application artifacts from its raw image with The Sleuth Kit
# (brew install sleuthkit) into evidence/<ID>/export/, keeping the Windows paths.
# Allocated AND deleted entries are exported (deleted ones get a ".deleted-<inode>"
# suffix); icat recovers a deleted file only as far as its clusters are intact.
#
#   scripts/export_artifacts.sh <TRIAL_ID>
#
# OL: OpenWebUI/data (uploads, webui.db -wal -shm, vector_db), tmp/
# CG: Chrome Default profile stores (History, Cache, Local Storage, IndexedDB, ...)
# Both: pagefile.sys, swapfile.sys.  Prints a manifest with SHA-256 per file.
# Written for macOS's bash 3.2.
set -euo pipefail
die() { echo "ERROR: $*" >&2; exit 1; }

TRIAL="${1:-}"
[[ "$TRIAL" =~ ^(CG|OL)-C[0-3]-R[1-3]$|^PILOT-(CG|OL)$ ]] || die "usage: $0 <TRIAL_ID>"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
IMG="$REPO/evidence/$TRIAL/disk.raw"
OUT="$REPO/evidence/$TRIAL/export"
[ -f "$IMG" ] || die "$IMG not found (rebuild with scripts/process_trial.sh regen $TRIAL)"
command -v fls >/dev/null || die "brew install sleuthkit"

# NTFS data partition = the largest "Basic data partition" in the GPT
OFF=$(mmls "$IMG" | awk '/Basic data partition/ { if ($5+0 > best) { best = $5+0; off = $3+0 } } END { print off }')
[ -n "$OFF" ] || die "no Basic data partition found"
echo "NTFS partition at sector $OFF"

case "$TRIAL" in
  OL-*|PILOT-OL) RE='^(OpenWebUI/data/|tmp/)' ;;
  CG-*|PILOT-CG) RE='^Users/[^/]+/AppData/Local/Google/Chrome/User Data/Default/(History|History-journal|Cookies|Cookies-journal|Web Data|Visited Links|Top Sites|Preferences|Cache/|Code Cache/|Local Storage/|Session Storage/|Sessions/|IndexedDB/|Service Worker/|File System/|Network/)' ;;
esac
RE="$RE|^pagefile\\.sys\$|^swapfile\\.sys\$"

mkdir -p "$OUT"
MAN="$OUT/MANIFEST.tsv"
printf 'status\tinode\tpath\tbytes\tsha256\n' > "$MAN"
n=0
# fls -r -p: full paths; -F would hide deleted entries, so filter type here
fls -r -p -o "$OFF" "$IMG" | while IFS= read -r line; do
  case "$line" in r/r*|-/r*) ;; *) continue ;; esac
  path=${line#*$'\t'}
  [[ "$path" =~ $RE ]] || continue                     # cheap filter first: ~300k entries
  [[ "$path" == *:* ]] && continue                     # skip alternate data streams
  meta=${line%%$'\t'*}
  del=""; [[ "$meta" == *'*'* ]] && del=1
  inode=${meta##* }; inode=${inode//[*:]/}
  dest="$OUT/$path"; [ -n "$del" ] && dest="$dest.deleted-$inode"
  mkdir -p "$(dirname "$dest")"
  icat -o "$OFF" "$IMG" "$inode" > "$dest" 2>/dev/null || true
  printf '%s\t%s\t%s\t%s\t%s\n' "$([ -n "$del" ] && echo deleted || echo allocated)" "$inode" "$path" \
    "$(wc -c < "$dest" | tr -d ' ')" "$(shasum -a 256 "$dest" | cut -d' ' -f1)" >> "$MAN"
done
echo "exported $(($(wc -l < "$MAN") - 1)) files into $OUT (manifest: export/MANIFEST.tsv)"
awk -F'\t' 'NR > 1 { c[$1]++ } END { for (k in c) print "  " k ": " c[k] }' "$MAN"
