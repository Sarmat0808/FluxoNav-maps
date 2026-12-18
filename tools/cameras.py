#!/usr/bin/env python3
"""The speed cameras of the whole world from OpenStreetMap, in one small file for FluxoNav's warnings.

Before (the app's road data, BRouter) only cameras drawn as a point ON the road were known: in Finland 298 of 905
(18.12.2026). This file has them all — on the road and beside it — and the app finds the ones on your
way itself, on the device: nothing of where you are leaves it. Made once a month by the clock (monthly.yml).

  python3 tools/cameras.py query > query.txt                 the Overpass query (CSV with tabs: id, lat, lon, direction,
                                                              camera:direction, the time of the camera's last edit)
  python3 tools/cameras.py build ANSWER.csv OUT.bin YYYYMMDD  the file (gzip), its sizes printed; exit 1 when the server's
                                                              data are old (its newest edit over STALE days before the day)
  python3 tools/cameras.py check OUT.bin [OLD.json]           exit 1: too few cameras (an answer cut short), or a lot
                                                              fewer than last time
  python3 tools/cameras.py json OUT.bin URL                   cameras.json (date, count, size, sha256, url) to stdout
  python3 tools/cameras.py due [cameras.json] [YYYYMMDD]      prints «yes» when the cameras are not of this month yet
                                                              (from the 4th on; none at all — at once)
  python3 tools/cameras.py read OUT.bin [S W N E]             the cameras of a file (a box): «lat lon direction»

The file (all numbers big-endian, read by java.io.DataInputStream after a GZIPInputStream):
  «FNCAM1» · int date (YYYYMMDD) · int count · count × (int lat·10⁶, int lon·10⁶, unsigned short direction)
sorted by the cell of 0.1° (floor(lat·10)+900)·3600 + floor(lon·10)+1800, then by lat, lon — the app finds a place's
cameras by halving. direction: 0–359 degrees as mapped, 65535 = not known (none, forward/backward, two unrelated ones).
OpenStreetMap writes both «the way the traffic goes» and «the way the camera looks», so the app uses only its axis: a camera
across your road (at a crossing) is not yours.
"""
import datetime
import gzip
import hashlib
import io
import json
import math
import os
import struct
import sys

MAGIC = b"FNCAM1"
UNKNOWN = 0xFFFF
FEWEST = 30_000      # the world had 79 782 in 12.2026: fewer — the answer was cut short
SHRINK = 0.9         # and no fewer than 90 % of the last file's
# A server whose newest camera edit is older than this (days) has old data: 18.12.2026 one mirror answered with the state
# of about June (76 318 cameras, 8 949 newer ones missing) while the world's cameras get some 50 edits a day.
STALE = 7

QUERY = """[out:csv(::id,::lat,::lon,direction,"camera:direction",::timestamp;false)][timeout:900];
rel["type"="enforcement"]["enforcement"~"^(maxspeed|average_speed)$"]->.e;
(node["highway"="speed_camera"]; node(r.e:"device"););
out meta qt;
"""

POINTS = {"N": 0, "NNE": 22.5, "NE": 45, "ENE": 67.5, "E": 90, "ESE": 112.5, "SE": 135, "SSE": 157.5,
          "S": 180, "SSW": 202.5, "SW": 225, "WSW": 247.5, "W": 270, "WNW": 292.5, "NW": 315, "NNW": 337.5}


def degrees(v):
    """One value of direction=*: degrees 0–359, or None (forward, backward, both, a range, nonsense)."""
    v = v.strip().upper()
    if v in POINTS:
        return int(round(POINTS[v])) % 360
    try:
        d = float(v)
    except ValueError:
        return None
    return int(round(d)) % 360 if math.isfinite(d) else None


def direction(*tags):
    """The first tag that says it; two values on one axis (90;270) — the first; two others — not known."""
    for t in tags:
        if not t or not t.strip():
            continue
        vals = [degrees(x) for x in t.split(";") if x.strip()]
        if not vals or any(v is None for v in vals):
            return UNKNOWN
        a = vals[0]
        for b in vals[1:]:
            d = abs((a - b) % 180)
            if min(d, 180 - d) > 20:
                return UNKNOWN
        return a
    return UNKNOWN


def cell(lat6, lon6):
    return (lat6 // 100_000 + 900) * 3600 + (lon6 // 100_000 + 1800)


def parse(path):
    """The answer of Overpass → ({id: (lat6, lon6, direction)}, the newest edit «YYYY-MM-DDThh:mm:ssZ» or ""); an error — exit."""
    out = {}
    newest = ""
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line.strip():
                continue
            if "runtime error" in line or "remark" in line.lower() or line.startswith("<"):
                sys.exit(f"not an answer of cameras, line {n}: {line[:120]}")
            p = line.split("\t")
            if len(p) < 3:
                sys.exit(f"line {n} is not «id lat lon …»: {line[:120]}")
            try:
                oid, lat, lon = int(p[0]), float(p[1]), float(p[2])
            except ValueError:
                sys.exit(f"line {n} is not «id lat lon …»: {line[:120]}")
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                continue
            d = direction(p[3] if len(p) > 3 else "", p[4] if len(p) > 4 else "")
            out[oid] = (int(round(lat * 1e6)), int(round(lon * 1e6)), d)
            if len(p) > 5 and p[5].strip() > newest:
                newest = p[5].strip()
    return out, newest


def encode(cams, date):
    rows = sorted(cams.values(), key=lambda c: (cell(c[0], c[1]), c[0], c[1]))
    raw = io.BytesIO()
    raw.write(MAGIC)
    raw.write(struct.pack(">ii", int(date), len(rows)))
    for lat6, lon6, d in rows:
        raw.write(struct.pack(">iiH", lat6, lon6, d))
    return gzip.compress(raw.getvalue(), compresslevel=9, mtime=0), len(rows)


def decode(path):
    with gzip.open(path, "rb") as f:
        b = f.read()
    if b[:6] != MAGIC:
        sys.exit(f"{path}: not a file of cameras")
    date, count = struct.unpack(">ii", b[6:14])
    rows = [struct.unpack_from(">iiH", b, 14 + 10 * i) for i in range(count)]
    if len(b) != 14 + 10 * count:
        sys.exit(f"{path}: {len(b)} bytes for {count} cameras")
    return date, rows


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "query":
        sys.stdout.write(QUERY)
    elif a[0] == "build":
        cams, newest = parse(a[1])
        try:
            day = datetime.date(int(a[3][:4]), int(a[3][4:6]), int(a[3][6:8]))
            last = datetime.date(int(newest[:4]), int(newest[5:7]), int(newest[8:10]))
        except ValueError:
            sys.exit(f"no time of the last edit in the answer ({newest[:20] or 'none'}): how old the data are is not known")
        if (day - last).days > STALE:
            sys.exit(f"{len(cams)} cameras, but the server's data are old: its newest edit is of {last}")
        data, n = encode(cams, a[3])
        with open(a[2], "wb") as f:
            f.write(data)
        known = sum(1 for c in cams.values() if c[2] != UNKNOWN)
        print(f"{n} cameras ({known} with a direction), {len(data)} bytes, the newest edit of {last}")
    elif a[0] == "check":
        date, rows = decode(a[1])
        old = 0
        if len(a) > 2 and os.path.exists(a[2]):
            try:
                old = int(json.load(open(a[2], encoding="utf-8")).get("count", 0))
            except (ValueError, OSError):
                old = 0
        if len(rows) < FEWEST:
            sys.exit(f"only {len(rows)} cameras: the answer was cut short")
        if old and len(rows) < old * SHRINK:
            sys.exit(f"{len(rows)} cameras, last time {old}: not published")
        print(f"{len(rows)} cameras of {date}, last time {old or '—'}: good")
    elif a[0] == "json":
        date, rows = decode(a[1])
        data = open(a[1], "rb").read()
        print(json.dumps({"date": str(date), "count": len(rows), "size": len(data),
                          "sha256": hashlib.sha256(data).hexdigest(), "url": a[2]}, indent=1))
    elif a[0] == "due":
        today = a[2] if len(a) > 2 else datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d")
        have = ""
        if len(a) > 1 and os.path.exists(a[1]):
            try:
                have = str(json.load(open(a[1], encoding="utf-8")).get("date", ""))
            except (ValueError, OSError):
                have = ""
        if not have or (have[:6] < today[:6] and int(today[6:8]) >= 4):
            print("yes")
    elif a[0] == "read":
        date, rows = decode(a[1])
        s, w, n, e = (float(x) for x in a[2:6]) if len(a) >= 6 else (-90, -180, 90, 180)
        for lat6, lon6, d in rows:
            if s <= lat6 / 1e6 <= n and w <= lon6 / 1e6 <= e:
                print(f"{lat6 / 1e6:.6f} {lon6 / 1e6:.6f} {'-' if d == UNKNOWN else d}")
        print(f"of {date}: {len(rows)} cameras", file=sys.stderr)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
