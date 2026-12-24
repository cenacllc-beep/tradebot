"""PLAN28 (research/PLAN28.md): ECMWF's open IFS ensemble and AIFS forecasts on Kalshi's rain markets, follow and fade.
Research and paper only: never part of the gate, never connected to live.py, never writes paper.db or live.db, never
calls an order endpoint. Not financial advice.

  python research/plan28.py collect [YYYYMMDD ...]   fetch the 12z runs of the given dates (default: the days the site
                                                     keeps, newest first, at most MAX_RUNS per call), skipping runs
                                                     already stored; one JSON file per run in research/results/plan28/
                                                     (GitHub's runner only)
  python research/plan28.py score                    score once when due (from 8 days after the last counted
                                                     market day; GitHub's runner; reads Kalshi's public API)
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


# ======================================================================================================================
# Scorer (PLAN28 sections 2-4 and 4a). Written 2026-12-24 before any Kalshi price or result for a counted day was read.
# Runs on GitHub's runner once due (`python research/plan28.py score`); standard library only. Reuses frozen helpers:
# PLAN11 (Kalshi client, market station, aliases), PLAN20 (day-clustered SE, Poisson-binomial bound), PLAN7 (t tail).
# ======================================================================================================================
import math, random                                  # noqa: E402
from datetime import date                            # noqa: E402

FIRST_DAY = date(2026, 12, 25)          # section 4: the first market day decided (00:50 UTC) after the freeze commit
N_DAYS = 60
LAST_DAY = FIRST_DAY + timedelta(days=N_DAYS - 1)
SCORE_AFTER, SCORE_BY = 8, 15           # days after LAST_DAY: complete from 8, with what there is at 15
DECISION_MIN = 50                       # 00:50 UTC on the market day's date
RAIN_MM = 0.254
MIN_MEMBERS = 40
MARGIN, LONG_SHOT = 0.02, 0.25
RULES = ("F", "A", "AL")
FAMILY = 0.025
MIN_TRADES, MIN_DAYS = 150, 25
BOOT_BLOCK, BOOT_DRAWS, BOOT_SEED = 2, 50000, 28
PLACEBO_DRAWS, PLACEBO_SEED, BAND = 20000, 128, 0.05
FAV_LO, FAV_HI = 0.85, 0.97
RESULT = os.path.join(HERE, "results", "plan28_result")


def _helpers():
    for _p in (ROOT, HERE):
        if _p not in sys.path:
            sys.path.insert(0, _p)
    import plan11 as P11
    import plan20 as P20
    import plan7 as P7
    return P11, P20, P7


def fee(p):
    return math.ceil(0.07 * p * (1 - p) * 100 - 1e-9) / 100.0


def rain_codes(root=ROOT):
    """{"K"+CLI code[3:]: city} from weather.RAIN (the station a Kalshi market names -> PLAN28's city key)."""
    with open(os.path.join(root, "weather.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "RAIN" for t in node.targets):
            return {"K" + v[0][3:]: k for k, v in ast.literal_eval(node.value).items()}
    raise RuntimeError("weather.RAIN not found")


def decision_ts(d):
    return datetime(d.year, d.month, d.day, 0, DECISION_MIN, tzinfo=timezone.utc).timestamp()


def iso_ts(v):
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def list_markets(codes):
    """(markets, counts): per (city, market day in the period), the first settled KXRAIN market by ticker (section 1)."""
    P11, _, _ = _helpers()
    seen = {}
    for path, extra in (("/historical/markets", {}), ("/markets", {"status": "settled"}), ("/markets", {"status": "closed"}),
                        ("/markets", {"status": "open"})):
        for m in P11.kalshi_pages(path, dict(series_ticker="KXRAIN", limit=1000, **extra), "markets"):
            t = m.get("ticker")
            if t and t not in seen:
                seen[t] = (m, path.startswith("/historical"))
    out, counts = {}, dict(listed=len(seen), outside=0, no_station=0, not_in_table=0, early_start=0, duplicates=0,
                           no_close_time=0, day_mismatch=0)
    first = set()
    for t in sorted(seen):
        m, hist = seen[t]
        d = P11.ticker_day(t)
        if d is None or not FIRST_DAY <= d <= LAST_DAY:
            counts["outside"] += 1
            continue
        st = P11.station_of(m)
        if st:
            st = next((cur for cur, olds in P11.ALIASES.items() if st in olds), st)
        city = codes.get(st) if st else None
        if not city:
            counts["no_station" if not st else "not_in_table"] += 1
            continue
        if (city, d) in first:                              # the first by ticker is the market, then any exclusion applies
            counts["duplicates"] += 1
            continue
        first.add((city, d))
        close = iso_ts(m.get("close_time"))
        if close is None:
            counts["no_close_time"] += 1
            continue
        if datetime.fromtimestamp(close - 86400, timezone.utc).date() != d and \
                datetime.fromtimestamp(close - 1, timezone.utc).date() != d:
            counts["day_mismatch"] += 1
        if close - 86400 < decision_ts(d) + 600:          # section 3: a day starting before 01:00 UTC is not used
            counts["early_start"] += 1
            continue
        out[(city, d)] = dict(ticker=t, city=city, day=d, start=close - 86400, close=close, hist=hist,
                              result=m.get("result") if m.get("result") in ("yes", "no") else None)
    return sorted(out.values(), key=lambda r: (r["day"], r["city"])), counts


def quote_at(m):
    """(yes bid, yes ask) at the close of the candle ending at 00:51 UTC, else the latest ending 00:46-00:51 (section 3)."""
    P11, _, _ = _helpers()
    t = decision_ts(m["day"]) + 60
    q = dict(start_ts=int(t - 900), end_ts=int(t + 60), period_interval=1)
    path = ("/historical/markets/%s/candlesticks" % m["ticker"]) if m["hist"] else \
        ("/series/KXRAIN/markets/%s/candlesticks" % m["ticker"])
    try:
        cs = (P11.http_kalshi(path, q) or {}).get("candlesticks") or []
    except Exception:   # noqa: BLE001  (after the client's own retries: this market is left out and listed)
        return "candles unavailable"
    best = None
    for c in cs:
        try:
            e = int(c["end_period_ts"])
        except (KeyError, TypeError, ValueError):
            continue
        if t - 300 <= e <= t and (best is None or e > best[0]):
            best = (e, P11.ohlc_field(c.get("yes_bid") or {}, "close"), P11.ohlc_field(c.get("yes_ask") or {}, "close"))
    if best is None or best[1] is None or best[2] is None or not (0 < best[1] < best[2] < 1):
        return None
    return best[1], best[2]


def run_for(d, root=ROOT):
    path = os.path.join(root, "research", "results", "plan28", "ecmwf_%s12.json" % (d - timedelta(days=1)).strftime("%Y%m%d"))
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def tp_at(series, h):
    """Accumulated tp (mm) at hour h after the run, linear between the stored steps on either side; None outside."""
    pts = sorted((int(k), v) for k, v in series.items() if v is not None)
    for (h0, v0), (h1, v1) in zip(pts, pts[1:]):
        if h0 <= h <= h1:
            return v0 + (v1 - v0) * (h - h0) / float(h1 - h0) if h1 > h0 else v0
    return None


def forecast(m, run):
    """(p_ens or None, aifs rain or None, reason) for market m from the 12z run of the day before (section 2)."""
    if run is None:
        return None, None, "no run stored"
    lms = list((run.get("last_modified") or {}).values())
    if not lms or any(iso_ts(v) is None for v in lms):
        return None, None, "run publish time unknown"
    if any(iso_ts(v) > decision_ts(m["day"]) for v in lms):
        return None, None, "run published after the decision time"
    base = datetime(m["day"].year, m["day"].month, m["day"].day, tzinfo=timezone.utc).timestamp() - 12 * 3600
    h0, h1 = (m["start"] - base) / 3600.0, (m["close"] - base) / 3600.0
    ens = (run.get("ens") or {}).get(m["city"]) or {}
    members = {}
    for step, vals in ens.items():
        for mem, v in (vals or {}).items():
            members.setdefault(mem, {})[step] = v
    rain = n = 0
    for mem, series in members.items():
        a, b = tp_at(series, h0), tp_at(series, h1)
        if a is None or b is None:
            continue
        n += 1
        rain += max(0.0, b - a) >= RAIN_MM
    p = (rain / float(n)) if n >= MIN_MEMBERS else None
    ai = (run.get("aifs") or {}).get(m["city"]) or {}
    a, b = tp_at(ai, h0), tp_at(ai, h1)
    aifs = None if a is None or b is None else (max(0.0, b - a) >= RAIN_MM)
    return p, aifs, ("ok" if p is not None else "fewer than %d members" % MIN_MEMBERS)


def trades(m, p, q):
    """{rule: row} for one market (section 3)."""
    if p is None or q is None or m["result"] not in ("yes", "no"):
        return {}
    bid, ask = q
    a_yes, a_no = ask, round(1.0 - bid, 6)
    e_yes, e_no = p - a_yes, (1 - p) - a_no
    side, sa, edge = ("yes", a_yes, e_yes) if e_yes >= e_no else ("no", a_no, e_no)
    if edge < fee(sa) + MARGIN - 1e-12:
        return {}
    other = "no" if side == "yes" else "yes"
    out = {}
    for rule, sd in (("F", side), ("A", other), ("AL", other if sa < LONG_SHOT else None)):
        if sd is None:
            continue
        pr = a_yes if sd == "yes" else a_no
        win = 1 if m["result"] == sd else 0
        out[rule] = dict(day=str(m["day"]), ticker=m["ticker"], side=sd, price=pr, fee=fee(pr), win=win,
                         profit=round(win - pr - fee(pr), 6), breakeven=pr + fee(pr))
    return out


def pool_of(rows_all):
    """Every market-side buyable at the decision: {(day, band): [profit]} for the placebo (section 4)."""
    by_day = {}
    for m, q in rows_all:
        if q is None or m["result"] not in ("yes", "no"):
            continue
        for sd, pr in (("yes", q[1]), ("no", round(1.0 - q[0], 6))):
            prof = (1 if m["result"] == sd else 0) - pr - fee(pr)
            by_day.setdefault((str(m["day"]), int(math.floor(pr / BAND + 1e-9))), []).append(prof)
    return by_day


def placebo_p(rows, by_day):
    """(k + 1) / (N + 1): random sides of the same 5c band, same day, else a day either side, else any day."""
    if not rows:
        return None, {}
    any_band = {}
    for (d, b), v in by_day.items():
        any_band.setdefault(b, []).extend(v)
    cells, used = [], dict(same_day=0, next_day=0, any_day=0)
    for r in rows:
        b = int(math.floor(r["price"] / BAND + 1e-9))
        d = date.fromisoformat(r["day"])
        c = by_day.get((r["day"], b))
        if c:
            used["same_day"] += 1
        else:
            c = (by_day.get((str(d - timedelta(days=1)), b)) or []) + (by_day.get((str(d + timedelta(days=1)), b)) or [])
            if c:
                used["next_day"] += 1
            else:
                c = any_band.get(b) or []
                used["any_day"] += 1
        if not c:
            return None, used
        cells.append(c)
    sizes = sorted(len(c) for c in cells)
    used.update(cell_min=sizes[0], cell_median=sizes[len(sizes) // 2])
    real = sum(r["profit"] for r in rows) / len(rows)
    rng = random.Random(PLACEBO_SEED)
    k = sum(1 for _ in range(PLACEBO_DRAWS) if sum(rng.choice(c) for c in cells) / len(cells) >= real - 1e-12)
    return (k + 1.0) / (PLACEBO_DRAWS + 1.0), used


def boot_lower(rows, level, days):
    if not rows or len(days) < BOOT_BLOCK:
        return None
    by = {d: [r["profit"] for r in rows if r["day"] == d] for d in days}
    blocks = [days[i:i + BOOT_BLOCK] for i in range(len(days) - BOOT_BLOCK + 1)]
    rng = random.Random(BOOT_SEED)
    need = int(math.ceil(len(days) / float(BOOT_BLOCK)))
    ms = []
    for _ in range(BOOT_DRAWS):
        s = n = 0
        for _ in range(need):
            for d in rng.choice(blocks):
                s += sum(by[d])
                n += len(by[d])
        ms.append(s / n if n else 0.0)
    ms.sort()
    return ms[max(0, min(len(ms) - 1, int(math.ceil(level * len(ms))) - 1))]


def without_best_day(rows):
    by = {}
    for r in rows:
        by.setdefault(r["day"], []).append(r["profit"])
    if len(by) < 2:
        return None
    best = max(by, key=lambda d: sum(by[d]))
    rest = [v for d, vs in by.items() if d != best for v in vs]
    return sum(rest) / len(rest) if rest else None


def test_one(rows):
    _, P20, P7 = _helpers()
    mean, se, D = P20.clustered(rows, "profit")
    t = (mean / se) if (mean is not None and se) else None
    p = None if t is None else (P7.t_upper(t, D - 1) if t >= 0 else 1.0 - P7.t_upper(-t, D - 1))
    return dict(trades=len(rows), days=D, mean=mean, se=se, t=t, p=p, won=sum(r["win"] for r in rows))


def verdicts(tests, days, by_day):
    """Holm over F, A, AL at 2.5% (section 4), with the floors and the four extra conditions."""
    _, P20, _ = _helpers()
    rank = lambda k: 1.0 if (tests[k]["trades"] < MIN_TRADES or tests[k]["days"] < MIN_DAYS or tests[k]["p"] is None) else tests[k]["p"]
    order = sorted(tests, key=lambda k: (rank(k), k))
    out, still = {}, True
    for i, k in enumerate(order):
        level = FAMILY / (len(order) - i)
        s, rows = tests[k], tests[k]["_rows"]
        if s["trades"] < MIN_TRADES or s["days"] < MIN_DAYS:
            out[k], still = "not testable (fewer than %d trades on %d market days)" % (MIN_TRADES, MIN_DAYS), False
            continue
        lo = boot_lower(rows, level, days)
        pb = P20.pb_tail(rows, key="breakeven")
        nb = without_best_day(rows)
        pl, used = placebo_p(rows, by_day)
        s.update(boot_low=lo, poisson_binomial_p=pb, mean_without_best_day=nb, placebo_p=pl, placebo_pools=used, holm_level=level)
        ok = (still and s["p"] is not None and s["p"] <= level and lo is not None and lo > 0 and pb <= level
              and nb is not None and nb > 0 and pl is not None and pl <= level)
        out[k] = "edge shown" if ok else "no edge shown"
        still = still and ok
    return out


def accuracy(points):
    """points [(day, p_ens, mid, y)]: Brier(ensemble) - Brier(mid), mean of day means, with a day-clustered 95% interval;
    calibration of p_ens by tenth."""
    _, _, P7 = _helpers()
    by = {}
    for d, p, mid, y in points:
        by.setdefault(d, []).append((p - y) ** 2 - (mid - y) ** 2)
    dm = [sum(v) / len(v) for v in by.values()]
    out = dict(markets=len(points), days=len(dm))
    if len(dm) >= 2:
        m = sum(dm) / len(dm)
        se = (sum((x - m) ** 2 for x in dm) / (len(dm) - 1)) ** 0.5 / len(dm) ** 0.5
        tq = P7.t_quantile(0.025, len(dm) - 1)
        out.update(brier_minus_market=round(m, 5), ci95=[round(m - tq * se, 5), round(m + tq * se, 5)])
    cal = {}
    for _, p, _, y in points:
        b = min(9, int(p * 10))
        c = cal.setdefault(b, [0, 0])
        c[0] += 1
        c[1] += y
    out["calibration"] = {"%d-%d%%" % (10 * b, 10 * b + 10): dict(n=v[0], rained=round(v[1] / v[0], 3)) for b, v in sorted(cal.items())}
    return out


def aifs_skill(pairs):
    """pairs [(aifs rain, market mid >= 0.5, y)]: hit rate and Peirce skill score of AIFS and of the market's mid."""
    def score(ix):
        a = sum(1 for x in pairs if x[ix] and x[2])
        b = sum(1 for x in pairs if x[ix] and not x[2])
        c = sum(1 for x in pairs if not x[ix] and x[2])
        d = sum(1 for x in pairs if not x[ix] and not x[2])
        n = a + b + c + d
        pss = (a / float(a + c) - b / float(b + d)) if (a + c) and (b + d) else None
        return dict(n=n, hit_rate=round((a + d) / float(n), 4) if n else None, peirce=None if pss is None else round(pss, 4))
    return dict(aifs=score(0), market=score(1))


def favorites_split(items):
    """Section 4a (descriptive, a lead only): Kalshi favorites (exactly one side asking 85-97c at the decision), split by
    whether the ensemble's chance for the favorite's side is below 50% ("ECMWF disagrees") or not, and likewise AIFS."""
    def tally(rows):
        n = len(rows)
        return dict(bets=n, lost=sum(1 for r in rows if not r["won"]),
                    avg_price=round(sum(r["price"] for r in rows) / n, 4) if n else None,
                    profit_per_contract=round(sum(r["profit"] for r in rows) / n, 4) if n else None)
    return dict(ensemble_disagrees=tally([r for r in items if r["p_side"] is not None and r["p_side"] < 0.5]),
                ensemble_agrees=tally([r for r in items if r["p_side"] is not None and r["p_side"] >= 0.5]),
                aifs_disagrees=tally([r for r in items if r["aifs_side"] is False]),
                aifs_agrees=tally([r for r in items if r["aifs_side"] is True]),
                all=tally(items))


def score(root=ROOT, today=None, log=print):
    today = today or datetime.now(timezone.utc).date()
    if os.path.exists(RESULT + ".json"):
        log("PLAN28: the score is already stored; scored once")
        return None
    if today < LAST_DAY + timedelta(days=SCORE_AFTER):
        log("PLAN28: not due (scored from %s)" % (LAST_DAY + timedelta(days=SCORE_AFTER)))
        return None
    ms, counts = list_markets(rain_codes(root))
    if today < LAST_DAY + timedelta(days=SCORE_BY) and any(m["result"] is None for m in ms):
        log("PLAN28: waiting for results (%d markets without one)" % sum(1 for m in ms if m["result"] is None))
        return None
    reasons, rows_all, tests, points, aifs_pairs, favs = {}, [], {r: [] for r in RULES}, [], [], []
    listed = {}
    for m in ms:
        if m["result"] is None:
            reasons["no result by the score"] = reasons.get("no result by the score", 0) + 1
            listed.setdefault("no result by the score", []).append(m["ticker"])
            continue
        q = quote_at(m)
        if q == "candles unavailable":
            reasons[q] = reasons.get(q, 0) + 1
            listed.setdefault(q, []).append(m["ticker"])
            continue
        p, aifs, why = forecast(m, run_for(m["day"], root))
        rows_all.append((m, q))
        if q is None:
            reasons["no valid price"] = reasons.get("no valid price", 0) + 1
            continue
        y = 1 if m["result"] == "yes" else 0
        mid = (q[0] + q[1]) / 2.0
        if why != "ok":
            reasons[why] = reasons.get(why, 0) + 1
            listed.setdefault(why, []).append(m["ticker"])
        else:
            points.append((str(m["day"]), p, mid, y))
            for rule, row in trades(m, p, q).items():
                tests[rule].append(row)
        if aifs is not None:
            aifs_pairs.append((aifs, mid >= 0.5, bool(y)))
        fav = [(sd, pr) for sd, pr in (("yes", q[1]), ("no", round(1.0 - q[0], 6))) if FAV_LO - 1e-9 <= pr <= FAV_HI + 1e-9]
        if len(fav) == 1:
            sd, pr = fav[0]
            won = m["result"] == sd
            favs.append(dict(price=pr, won=won, profit=(1 if won else 0) - pr - fee(pr),
                             p_side=None if p is None else (p if sd == "yes" else 1 - p),
                             aifs_side=None if aifs is None else (aifs if sd == "yes" else not aifs)))
    days = sorted({str(m["day"]) for m in ms})
    by_day = pool_of(rows_all)
    ts = {r: dict(test_one(tests[r]), _rows=tests[r]) for r in RULES}
    v = verdicts(ts, days, by_day)
    hashes = {}
    for rel in ("research/plan28.py", "research/PLAN28.md"):
        try:
            with open(os.path.join(root, *rel.split("/")), encoding="utf-8") as f:
                hashes[rel] = hashlib.sha256(f.read().replace("\r\n", "\n").encode("utf-8")).hexdigest()
        except OSError:
            hashes[rel] = None
    rec = dict(plan="PLAN28", scored=datetime.now(timezone.utc).isoformat(), period=[str(FIRST_DAY), str(LAST_DAY)],
               code_sha256=hashes, markets=counts, left_out=reasons, left_out_tickers=listed, tests={r: {k: x for k, x in ts[r].items() if k != "_rows"} for r in RULES},
               verdicts=v, accuracy=accuracy(points), aifs=aifs_skill(aifs_pairs), favorites=favorites_split(favs))
    md = ["# PLAN28: ECMWF on Kalshi's rain markets (%s to %s), scored once" % (FIRST_DAY, LAST_DAY), ""]
    for r in RULES:
        t = rec["tests"][r]
        md.append("- %s: %s (%d trades on %d days, mean %s per contract)" % (
            r, v[r], t["trades"], t["days"], "-" if t["mean"] is None else "%+.4f" % t["mean"]))
    md += ["", "Accuracy (ensemble Brier minus market, lower is better): %s" % json.dumps(rec["accuracy"]),
           "AIFS vs market: %s" % json.dumps(rec["aifs"]),
           "Favorites 85-97c by ECMWF agreement (descriptive, a lead only): %s" % json.dumps(rec["favorites"]),
           "Left out: %s; markets: %s" % (json.dumps(reasons), json.dumps(counts))]
    with open(RESULT + ".json", "w", encoding="utf-8", newline="\n") as f:   # the .json first (the .md alone is never kept)
        json.dump(rec, f, indent=1, sort_keys=True, default=str)
    with open(RESULT + ".md", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(md) + "\n")
    log("PLAN28 scored: %s" % json.dumps(v))
    return rec


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "collect":
        sys.exit(1 if collect(sys.argv[2:] or available_days()) else 0)
    elif cmd == "score":
        try:
            score()
        except Exception as ex:   # noqa: BLE001  (research only: the collector job must still save its files)
            print("PLAN28 score failed:", type(ex).__name__, str(ex)[:300])
    elif cmd == "points":
        with open(POINTS, encoding="utf-8") as f:
            print(json.dumps(json.load(f), indent=1))
    else:
        print(__doc__)
