"""PLAN28 (research/PLAN28.md): ECMWF's open IFS ensemble and AIFS forecasts on Kalshi's rain markets, follow and fade.
Research and paper only: never part of the gate, never connected to live.py, never writes paper.db or live.db, never
calls an order endpoint. Not financial advice.

  python research/plan28.py collect [YYYYMMDD ...]   fetch the 12z runs of the given dates (default: the days the site
                                                     keeps, newest first, at most MAX_RUNS per call), skipping runs
                                                     already stored; one JSON file per run in research/results/plan28/
                                                     (GitHub's runner only)
  python research/plan28.py points                   show the grid points fixed for each station

Data: data.ecmwf.int (ECMWF open data, CC BY 4.0), read-only, no account, no key; User-Agent
tradebot-paper-research/1.0. Only total precipitation at one fixed grid point per station is kept."""
import ast, hashlib, json, os, sys, time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "results", "plan28")
POINTS = os.path.join(HERE, "results", "plan28_points.json")
UA = {"User-Agent": "tradebot-paper-research/1.0"}
BASE = "https://data.ecmwf.int/forecasts"
RUN_HOUR = 12                                       # the 12z run only (PLAN28 section 3); 18z never
ENS_STEPS = (12, 15, 18, 21, 24, 36, 39, 42, 45, 48)  # bracket every CONUS market day [D0, D1] (D0 = 17-20 h after 12z)
AIFS_STEPS = (12, 18, 24, 36, 42, 48)               # AIFS single is 6-hourly
MEMBERS = 50                                        # the 50 perturbed members (numbers 1-50): the open-data
                                                    # ensemble files carry no control tp (seen 2026-12-09)
TO_MM = {"m": 1000.0, "kg m**-2": 1.0}             # IFS tp is in metres, AIFS tp in kg/m2 (= mm; seen 2026-12-09)
MIN_LAND = 0.5                                      # land-sea mask cut-off (PLAN28 section 1)
MAX_GAP = 4096                                      # merge byte ranges closer than this into one request
KEEP_DAYS = 4                                       # the site keeps about 4 days (PROBE27)
MAX_RUNS = 2                                        # runs per call (each is about 500 range requests)
GRID_KEYS = ("Ni", "Nj", "latitudeOfFirstGridPointInDegrees", "longitudeOfFirstGridPointInDegrees",
             "latitudeOfLastGridPointInDegrees", "longitudeOfLastGridPointInDegrees", "iDirectionIncrementInDegrees",
             "jDirectionIncrementInDegrees", "iScansNegatively", "jScansPositively", "jPointsAreConsecutive")


class NotYet(Exception):
    """A file of the run is not (yet) on the site: the run is not stored and is tried again later."""


def stations(root=ROOT):
    """{city: (lat, lon)} from v3's rain table weather.RAIN, read from weather.py's source (importing weather.py needs
    requests, which this runner's environment does not have)."""
    with open(os.path.join(root, "weather.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "RAIN" for t in node.targets):
            raw = ast.literal_eval(node.value)
            return {k: (float(v[1]), float(v[2])) for k, v in sorted(raw.items())}
    raise RuntimeError("weather.RAIN not found")


def _get(url, rng=None, timeout=120, tries=4):
    """GET with an optional byte range: (body, Last-Modified or None). 404 raises NotYet; other failures are retried,
    then raised."""
    import urllib.error
    import urllib.request
    h = dict(UA)
    if rng:
        h["Range"] = "bytes=%d-%d" % rng
    err = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                body = r.read()
                if rng and (r.status != 206 or len(body) != rng[1] - rng[0] + 1):
                    raise IOError("range not honoured (HTTP %s, %d bytes)" % (r.status, len(body)))
                return body, r.headers.get("Last-Modified")
        except urllib.error.HTTPError as ex:
            if ex.code == 404:
                raise NotYet("404 %s" % url)
            if ex.code == 403:
                raise
            err = ex
        except Exception as ex:   # noqa: BLE001
            err = ex
        time.sleep(5 * (i + 1))
    raise err


def stem(day, model, stream, typ, step):
    """URL stem of one step file, e.g. .../20261210/12z/ifs/0p25/enfo/20261210120000-24h-enfo-ef."""
    return "%s/%s/%02dz/%s/0p25/%s/%s%02d0000-%dh-%s-%s" % (BASE, day, RUN_HOUR, model, stream, day, RUN_HOUR, step,
                                                          stream, typ)


def index(st):
    body, lm = _get(st + ".index", timeout=60)
    recs = [json.loads(x) for x in body.decode("utf-8", "replace").splitlines() if x.strip()]
    return recs, lm


def ranges(recs):
    """Merge the byte ranges of the given index records into as few requests as possible: [(start, end, [recs])]."""
    out = []
    for r in sorted(recs, key=lambda r: r["_offset"]):
        a, b = r["_offset"], r["_offset"] + r["_length"] - 1
        if out and a - out[-1][1] <= MAX_GAP:
            out[-1][1] = max(out[-1][1], b)
            out[-1][2].append(r)
        else:
            out.append([a, b, [r]])
    return out


def fields(st, recs, lms):
    """Yield (record, eccodes handle) for each index record; handles are released here. Appends each grib2 response's
    Last-Modified to lms."""
    import eccodes
    for a, b, group in ranges(recs):
        body, lm = _get(st + ".grib2", rng=(a, b))
        lms.append(lm)
        for r in group:
            o = r["_offset"] - a
            gid = eccodes.codes_new_from_message(body[o:o + r["_length"]])
            try:
                yield r, gid
            finally:
                eccodes.codes_release(gid)


def grid_sig(gid):
    import eccodes
    return [eccodes.codes_get(gid, k) for k in GRID_KEYS]


def _latest(lms):
    from email.utils import parsedate_to_datetime
    ts = [parsedate_to_datetime(x) for x in lms if x]
    return max(ts).isoformat() if ts and len(ts) == len(lms) else None


def fix_points(day):
    """The four grid points around each station and their land fraction, from the run's lsm field when it has one.
    Written once (research/results/plan28_points.json) and never changed afterwards."""
    import eccodes
    if os.path.exists(POINTS):
        with open(POINTS, encoding="utf-8") as f:
            return json.load(f)
    lsm = None
    for model, stream, typ in (("ifs", "oper", "fc"), ("ifs", "enfo", "ef")):
        recs, _ = index(stem(day, model, stream, typ, 0))   # NotYet when not published: points are fixed later
        got = [r for r in recs if r.get("param") == "lsm"]
        if got:
            lsm = (stem(day, model, stream, typ, 0), got[:1], "%s/%s step 0" % (model, stream))
            break
    if lsm:
        st, use, src = lsm
    else:
        recs, _ = index(stem(day, "ifs", "enfo", "ef", ENS_STEPS[0]))
        st, use, src = stem(day, "ifs", "enfo", "ef", ENS_STEPS[0]), [r for r in recs if r.get("param") == "tp"][:1], None
    pts, grid = {}, None
    for _, gid in fields(st, use, []):
        grid = grid_sig(gid)
        for name, (lat, lon) in stations().items():
            near = eccodes.codes_grib_find_nearest(gid, lat, lon, npoints=4)
            cand = [dict(index=int(n["index"]), lat=round(n["lat"], 3), lon=round(n["lon"], 3),
                         km=round(n["distance"], 1), land=(float(n["value"]) if src else None)) for n in near]
            cand.sort(key=lambda c: (c["km"], c["index"]))
            land = [c for c in cand if c["land"] is not None and c["land"] >= MIN_LAND]
            pick = land[0] if land else cand[0]
            pts[name] = dict(station=[lat, lon], use=pick, candidates=cand,
                             rule=("nearest land point (lsm >= %.1f)" % MIN_LAND) if land else
                                  ("nearest point (no land point among the four)" if src else "nearest point (no lsm field)"))
    if grid is None or len(pts) != len(stations()):
        raise RuntimeError("could not fix the grid points")
    obj = dict(plan="PLAN28", written=datetime.now(timezone.utc).isoformat(), from_run="%s %02dz" % (day, RUN_HOUR),
               lsm_source=src, min_land=MIN_LAND, grid="0p25", grid_keys=list(GRID_KEYS), grid_sig=grid, points=pts)
    os.makedirs(os.path.dirname(POINTS), exist_ok=True)
    with open(POINTS, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
    return obj


def check_field(gid, r, day, step, key, pts):
    """Refuse a field whose decoded header does not match what the index promised (section 1)."""
    import eccodes
    g = lambda k: eccodes.codes_get(gid, k)   # noqa: E731
    got = dict(shortName=g("shortName"), units=g("units"), dataDate=str(g("dataDate")), dataTime=int(g("dataTime")),
               startStep=int(g("startStep")), endStep=int(g("endStep")))
    want = dict(shortName="tp", units=got["units"] if got["units"] in TO_MM else "m or kg m**-2", dataDate=day, dataTime=RUN_HOUR * 100, startStep=0, endStep=step)
    if got != want:
        raise ValueError("%s %dh: field %s, expected %s" % (key, step, got, want))
    if grid_sig(gid) != pts["grid_sig"]:
        raise ValueError("%s %dh: grid differs from the fixed points' grid" % (key, step))
    if key == "ens":
        n = int(g("number"))
        if n != int(r.get("number", 0) or 0):
            raise ValueError("ens %dh: member %s decoded, index says %s" % (step, n, r.get("number")))
        return n, TO_MM[got["units"]]
    return 0, TO_MM[got["units"]]


def collect_run(day, pts, pts_sha):
    """Fetch one 12z run: IFS ensemble tp (50 perturbed members) and AIFS single tp at each station's fixed point, in
    millimetres (4 decimals), accumulated from the run's start. Raises NotYet when any step is not complete."""
    import eccodes
    idx = {k: v["use"]["index"] for k, v in pts["points"].items()}
    out = dict(plan="PLAN28", run="%s %02dz" % (day, RUN_HOUR), fetched=datetime.now(timezone.utc).isoformat(),
               points_sha256=pts_sha, point_index=idx, last_modified={}, ens={k: {} for k in idx},
               aifs={k: {} for k in idx})
    for model, stream, steps, key in (("ifs", "enfo", ENS_STEPS, "ens"), ("aifs-single", "oper", AIFS_STEPS, "aifs")):
        typ, types = ("ef", ("pf",)) if key == "ens" else ("fc", ("fc",))
        for step in steps:
            st = stem(day, model, stream, typ, step)
            recs, lm = index(st)
            tp = [r for r in recs if r.get("param") == "tp" and r.get("type", types[0]) in types]
            if len(tp) != (MEMBERS if key == "ens" else 1):
                seen_ = sorted(set((r.get("type"), r.get("stream"), str(r.get("number"))) for r in recs
                                   if r.get("param") == "tp"))
                raise NotYet("%s %dh: %d tp records %s; tp-like params %s" % (
                    key, step, len(tp), seen_[:3] + ["..."] + seen_[-2:] if len(seen_) > 5 else seen_,
                    sorted(set(r.get("param") for r in recs if "tp" in str(r.get("param"))))))
            lms = [lm]
            seen = set()
            for r, gid in fields(st, tp, lms):
                member, to_mm = check_field(gid, r, day, step, key, pts)
                if member in seen:
                    raise ValueError("%s %dh: member %d twice" % (key, step, member))
                seen.add(member)
                vals = eccodes.codes_get_values(gid)
                for name, i in idx.items():
                    mm = round(float(vals[i]) * to_mm, 4)
                    if key == "ens":
                        out["ens"][name].setdefault(str(step), {})[str(member)] = mm
                    else:
                        out["aifs"][name][str(step)] = mm
            if key == "ens" and seen != set(range(1, MEMBERS + 1)):
                raise NotYet("ens %dh: members %d of %d" % (step, len(seen), MEMBERS))
            out["last_modified"]["%s/%d" % (key, step)] = _latest(lms)
    out["ens_values"] = sum(len(m) for s in out["ens"].values() for m in s.values())
    return out


def available_days(back=KEEP_DAYS - 1):
    today = datetime.now(timezone.utc).date()
    return [(today - timedelta(days=b)).strftime("%Y%m%d") for b in range(0, back + 1)]   # newest first


def collect(days, max_runs=MAX_RUNS):
    """Returns the number of days that failed (not counting runs not yet published)."""
    os.makedirs(OUT, exist_ok=True)
    pts = pts_sha = None
    done = failed = 0
    for day in days:
        if done >= max_runs:
            print(day, "left for the next call")
            continue
        path = os.path.join(OUT, "ecmwf_%s%02d.json" % (day, RUN_HOUR))
        if os.path.exists(path):
            print(day, "already stored")
            continue
        try:
            if pts is None:
                pts = fix_points(day)
                with open(POINTS, "rb") as f:
                    pts_sha = hashlib.sha256(f.read()).hexdigest()
            run = collect_run(day, pts, pts_sha)
        except NotYet as ex:
            print(day, "not complete on the site yet:", ex)
            continue
        except Exception as ex:   # noqa: BLE001
            print(day, "FAILED:", type(ex).__name__, str(ex)[:300])
            failed += 1
            continue
        with open(path, "w", encoding="utf-8") as f:
            json.dump(run, f, separators=(",", ":"), sort_keys=True)
        done += 1
        print(day, "stored", run["ens_values"], "ensemble values")
    return failed


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "collect":
        sys.exit(1 if collect(sys.argv[2:] or available_days()) else 0)
    elif cmd == "points":
        with open(POINTS, encoding="utf-8") as f:
            print(json.dumps(json.load(f), indent=1))
    else:
        print(__doc__)
