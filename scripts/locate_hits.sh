#!/usr/bin/env bash
# Where on disk are a trial's raw-image hits?  (The Sleuth Kit: mmls, blkstat, ifind, ffind)
#   scripts/locate_hits.sh <TRIAL_ID> [LEVEL_REGEX]   -> analysis/crosscheck/<TRIAL_ID>.clusters.tsv
# Default levels: complete + normalized for prompts/replies, marker for files.
# For each disk.raw hit, map offset -> NTFS cluster -> allocated? -> owning file.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"; cd "$REPO"
T=$1; LV=${2:-'^(complete|normalized)$'}; OUT=analysis/crosscheck/$T.clusters.tsv
I=evidence/$T/disk.raw
OFF=$(mmls "$I" | awk '/Basic data partition/ { if ($5+0 > best) { best = $5+0; off = $3+0 } } END { print off }')
awk -F, -v off=$OFF -v lv="$LV" 'NR>1 && $4 ~ /disk.raw$/ && ($2 ~ lv || ($1 ~ /^file/ && $2=="marker")) { o=$5-off*512; if (o>=0) { k=int(o/4096); it[k]=(k in it && index(it[k],$1)==0)? it[k]"+"$1 : (k in it ? it[k] : $1) } } END { for (k in it) print k"\t"it[k] }' analysis/hits/$T.csv | sort -n > "$OUT.tmp"
printf 'cluster\titems\tallocated\tinode\tpath\n' > "$OUT"
while IFS=$'\t' read -r c items; do
  if blkstat -o $OFF "$I" $c | grep -q '^Allocated'; then a=yes
    ino=$(ifind -o $OFF -d $c "$I" 2>/dev/null | head -1 || true)
    p=$([ -n "$ino" ] && [ "$ino" != "Inode not found" ] && ffind -o $OFF "$I" "${ino%%-*}" 2>/dev/null | head -1 || echo "?")
  else a=no; ino=""; p=""
  fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$c" "$items" "$a" "$ino" "$p" >> "$OUT"
done < "$OUT.tmp"
rm "$OUT.tmp"; echo "$T done: $(($(wc -l < "$OUT")-1)) clusters"
