"""State of a LevelDB write-ahead log (.log), e.g. Chrome IndexedDB.

  python3 scripts/leveldb_log_state.py <000004.log> trial_materials/ground_truth.csv <TRIAL_ID> [show]

Decodes every put/delete with its sequence number. For each ground-truth marker it
reports the keys whose value ever held the marker, and whether each key is now
deleted, still live with the marker, or live but rewritten without it. A LevelDB
log keeps superseded versions until compaction, so text can be in the file while
no live record holds it. "show" prints context around markers in live records.
"""
import csv, struct, sys
from collections import defaultdict
log, gt, tid = sys.argv[1], sys.argv[2], sys.argv[3]
row = next(r for r in csv.DictReader(open(gt)) if r["trial_id"] == tid)
markers = {k.replace("_marker", ""): v for k, v in row.items() if k.endswith("_marker")}
data = open(log, "rb").read()
# 1. reassemble physical records (32 KiB blocks, 7-byte header) into logical records
recs, buf, pos = [], b"", 0
while pos + 7 <= len(data):
    if (pos % 32768) > 32768 - 7: pos = (pos // 32768 + 1) * 32768; continue
    _, ln, ty = struct.unpack_from("<IHB", data, pos)
    if ty == 0 and ln == 0: pos = (pos // 32768 + 1) * 32768; continue
    frag = data[pos + 7: pos + 7 + ln]; pos += 7 + ln
    if ty == 1: recs.append(frag)
    elif ty == 2: buf = frag
    elif ty == 3: buf += frag
    elif ty == 4: recs.append(buf + frag); buf = b""
def varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 0x7F) << s; s += 7
        if c < 0x80: return r, i
# 2. decode write batches
ops = []   # (seq, kind, key, value)
for rec in recs:
    seq, cnt = struct.unpack_from("<QI", rec, 0); i = 12
    for n in range(cnt):
        t = rec[i]; i += 1
        kl, i = varint(rec, i); k = rec[i:i + kl]; i += kl
        if t == 1:
            vl, i = varint(rec, i); v = rec[i:i + vl]; i += vl; ops.append((seq + n, "put", k, v))
        else: ops.append((seq + n, "del", k, b""))
last = {}   # key -> (seq, kind, value) of the newest op = the key's current state
for s, kind, k, v in ops:
    if k not in last or s > last[k][0]: last[k] = (s, kind, v)
print(f"  distinct keys: {len(last)}, keys whose newest op is a delete: {sum(1 for x in last.values() if x[1]=='del')}")
print(f"{tid}: {len(recs)} batches, {sum(o[1]=='put' for o in ops)} puts, {sum(o[1]=='del' for o in ops)} deletes")
for item, m in markers.items():
    enc = [m.encode(), m.encode("utf-16-le")]
    has = lambda b: any(e in b for e in enc)
    hits = [(s, k) for s, kind, k, v in ops if kind == "put" and (has(v) or has(k))]
    keys = {k for s, k in hits}
    live = sum(1 for k in keys if last[k][1] == "put" and (has(last[k][2]) or has(k)))
    deleted = sum(1 for k in keys if last[k][1] == "del")
    print(f"  {item:8s} puts with marker: {len(hits):4d} in {len(keys):3d} keys -> key now deleted: {deleted:3d}, key live with marker: {live:3d}, live but rewritten without it: {len(keys)-live-deleted:3d}")
if len(sys.argv) > 4:   # show the live keys that still hold a marker
    for item, m in markers.items():
        for k, (s, kind, v) in last.items():
            for e in (m.encode(), m.encode("utf-16-le")):
                j = v.find(e)
                if kind == "put" and j >= 0:
                    ctx = v[max(0, j - 700): j + 30].replace(b"\x00", b"")
                    print(f"  LIVE {item} key={k.replace(b'\x00',b'')[:90]!r} len={len(v)}: ...{ctx.decode('utf-8','replace')!r}")
