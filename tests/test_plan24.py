"""research/plan24.py (PLAN24: MRMS radar vs Kalshi's intraday rain price) on synthetic data: fake GRIB-like grids
through an injected decoder, fake bucket listings, METAR, candles and markets. No network.
python test_plan24.py WORK OUT"""
import os, sys, json, gzip, calendar, random, tempfile
from datetime import date, datetime, timezone
WORK = sys.argv[1]
os.makedirs(sys.argv[2], exist_ok=True)
OUT = tempfile.mkdtemp(dir=sys.argv[2])
sys.path.insert(0, os.path.join(WORK, "research")); sys.path.insert(0, WORK)
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite")
os.environ["PLAN24_STORE"] = os.path.join(OUT, "store")
import plan24 as M
E, P = M.E, M.P
M.RESULTS = os.path.join(OUT, "results")
M.COUNTS_DIR = os.path.join(OUT, "data", "plan24")
os.makedirs(M.RESULTS, exist_ok=True)
M.SLEEP = lambda s: None


def ts(y, mo, d, h=0, mi=0, s=0):
    return calendar.timegm((y, mo, d, h, mi, s))


# ---------- 0. frozen text, pins, never an order ----------
src = open(os.path.join(WORK, "research", "plan24.py"), encoding="utf-8").read()
assert "/portfolio" not in src.replace('"portfolio" in', "") and "import live" not in src
assert "connect(" not in src and "paper.db\"" not in src and "live.db\"" not in src
assert P.bytes_hash(os.path.join(WORK, "research", "PLAN24.md")) == M.PLAN_SHA256, "PLAN24.md is the frozen text"
assert M.PLAN_SHA256 in open(os.path.join(WORK, "CHANGELOG.md"), encoding="utf-8").read()
assert M.pin_problems(WORK) == [], M.pin_problems(WORK)
assert (M.STEP, M.FIRST_AFTER, M.LAST_BEFORE, M.NEWEST_LAG, M.OLDEST_LAG, M.LASTMOD_LAG) == (600, 1800, 3600, 240, 720, 60)
assert M.CAPS == {"Q": 0.90, "S": 0.90, "C": 0.85} and M.RULES == ("Q", "S", "C") and M.Q_MM == 0.254
assert (M.BOOT_BLOCK, M.BOOT_DRAWS, M.BOOT_SEED, M.LEVEL, M.T_FLOOR) == (7, 20000, 24, 0.025, 2.0)
assert (M.MIN_SIGNALS, M.MIN_SIGNAL_DAYS, M.MAX_MISSING_Q, M.MAX_LOST, M.FORWARD_T) == (30, 15, 0.25, 0.10, 1.0)
assert (M.FIRST_DAY, M.LAST_DAY, M.SCORE_FROM, M.SCORE_BY) == (date(2026, 11, 11), date(2027, 2, 28),
                                                             date(2027, 3, 8), date(2027, 3, 15))
assert M.LIQUID == (1, 6, 10, 91, 96) and M.S3_GAP >= 0.5 and P.USER_AGENT == "tradebot-paper-research/1.0"
assert len(M.days_between(M.FIRST_DAY, M.LAST_DAY)) == 110
print("constants ok")

# ---------- 1. host checks: S3 list/get only, Kalshi market and candle GETs only ----------
for bad in ("https://evil.example/?list-type=2&prefix=CONUS/PrecipRate_00.00/20261111/",
            "http://noaa-mrms-pds.s3.amazonaws.com/?list-type=2&prefix=CONUS/PrecipRate_00.00/",
            "https://noaa-mrms-pds.s3.amazonaws.com/?list-type=1&prefix=CONUS/PrecipRate_00.00/",
            "https://noaa-mrms-pds.s3.amazonaws.com/?list-type=2&prefix=CONUS/Other_00.00/",
            "https://noaa-mrms-pds.s3.amazonaws.com/CONUS/X_00.00/20261111/MRMS_X_00.00_20261111-000000.grib2.gz"):
    try:
        M.check_s3_url(bad); raise AssertionError(bad)
    except M.Stop:
        pass
assert M.check_s3_url("https://noaa-mrms-pds.s3.amazonaws.com/CONUS/PrecipRate_00.00/20261111/"
                      "MRMS_PrecipRate_00.00_20261111-000200.grib2.gz") == "get"
M._KALSHI_RAW[0] = lambda p, q=None: {"ok": p}
for p in ("/portfolio/orders", "/portfolio/events/orders", "/markets/X/orderbook", "/exchange/status"):
    try:
        M.kalshi_guarded(p); raise AssertionError(p)
    except M.Stop:
        pass
assert M.kalshi_guarded("/series/KXRAIN/markets/KXRAINNYC-26DEC10/candlesticks") == {"ok": "/series/KXRAIN/markets/KXRAINNYC-26DEC10/candlesticks"}


def redirect_transport(url, headers, timeout, limit):
    raise M.Stop("redirect refused (HTTP 301)")
M.TRANSPORT = redirect_transport
try:
    M.s3_get("/?list-type=2&prefix=CONUS/PrecipRate_00.00/20261111/", 1000); raise AssertionError("redirect")
except M.Stop:
    pass
seen_ua = []
def ua_transport(url, headers, timeout, limit):
    seen_ua.append(headers.get("User-Agent")); return 404, {}, b""
M.TRANSPORT = ua_transport
assert M.s3_get("/CONUS/PrecipRate_00.00/20261111/MRMS_PrecipRate_00.00_20261111-000200.grib2.gz", 10) is None
assert seen_ua == ["tradebot-paper-research/1.0"]
try:
    M.parse_listing(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><x/>'); raise AssertionError("dtd")
except M.Stop:
    pass
print("network guards ok")

# ---------- 2. file selection and its no-look-ahead property ----------
T0 = ts(2026, 12, 10, 12, 0)
lst = {str(T0 - 120 * k): [T0 - 120 * k + 90, 1000, "k"] for k in range(0, 12)}   # files every 2 min, 90 s delay
assert M.select(lst, T0) == T0 - 240, "stamp <= t - 4 min and LastModified <= t - 1 min"
lst2 = dict(lst); lst2[str(T0 - 240)] = [T0 - 30, 1000, "k"]   # uploaded too late for t
assert M.select(lst2, T0) == T0 - 360, "a late upload is never substituted by a later file, only the next older known"
old = {str(T0 - 780): [T0 - 700, 1, "k"]}
assert M.select(old, T0) is None, "older than t - 12 min"
backfill = {k: [T0 + 86400, 1, "k"] for k in lst}
assert M.select(backfill, T0) is None, "bulk backfill fails the LastModified test"
rnd = random.Random(24)
for _ in range(3000):
    t = T0 + 600 * rnd.randrange(0, 50)
    L = {}
    for _ in range(rnd.randrange(0, 10)):
        s = t - rnd.randrange(-900, 1500)
        L[str(s)] = [s + rnd.randrange(0, 900), 1, "k"]
    s = M.select(L, t)
    if s is not None:
        assert s <= t - 240 and s >= t - 720 and L[str(s)][0] <= t - 60, "no look-ahead"
        assert all(not M.known(L, int(k), t) or int(k) <= s for k in L), "newest known"
    later = {k: v for k, v in L.items() if v[0] > t - 60 or int(k) > t - 240}
    early = {k: v for k, v in L.items() if k not in later}
    assert M.select(early, t) == s, "files not yet known at t cannot change the choice"
# S's pair
lr = {str(T0 - 240): [T0 - 150, 1, "r"], str(T0 - 360): [T0 - 270, 1, "r"]}
lf = dict(lr)
assert M.select_s(lr, lf, T0) == (T0 - 240, T0 - 360)
lf2 = {str(T0 - 360): [T0 - 270, 1, "f"], str(T0 - 480): [T0 - 390, 1, "f"]}
assert M.select_s(lr, lf2, T0) is None, "rate and flag must share the newest stamp"
lr3 = {str(T0 - 240): [T0 - 150, 1, "r"]}
assert M.select_s(lr3, {str(T0 - 240): [T0 - 150, 1, "f"]}, T0) is None, "the pair 2 minutes earlier is needed"
# decision times
S = ts(2026, 12, 10, 5)
dt = M.decision_times(S, S + 86400)
assert dt[0] == S + 1800 and dt[-1] == S + 86400 - 3600 and all(t % 600 == 0 for t in dt) and len(dt) == 136
assert M.decision_times(S + 300, S + 300 + 86400)[0] == S + 2400
print("file selection ok")

# ---------- 3. grid, the 9 cells, Q, S, C ----------
HDR = dict(Ni=7000, Nj=3500, latitudeOfFirstGridPointInDegrees=54.995, longitudeOfFirstGridPointInDegrees=230.005,
           latitudeOfLastGridPointInDegrees=20.005, longitudeOfLastGridPointInDegrees=299.995,
           iDirectionIncrementInDegrees=0.01, jDirectionIncrementInDegrees=0.01, scanningMode=0, bitsPerValue=16,
           binaryScaleFactor=0, decimalScaleFactor=1, referenceValue=-3.0, packingType="grid_png", tablesVersion=2,
           localTablesVersion=1, discipline=209, parameterCategory=6, parameterNumber=1, bitmapPresent=0,
           missingValue=9999)


def fake_grid(fn, hdr=None):
    g = M.Grid(dict(hdr or HDR), lambda r0, r1, c0, c1: [[fn(r, c) for c in range(c0, c1)] for r in range(r0, r1)])
    g.unique = lambda: []
    return g


assert M.grid_problems(HDR) == []
assert M.grid_problems(dict(HDR, Ni=7001)) and M.grid_problems(dict(HDR, iDirectionIncrementInDegrees=0.005))
g = fake_grid(lambda r, c: r * 10000 + c)
r, c = g.cell(40.7790, -73.9690)
assert abs(g.lat(r) - 40.779) <= 0.005 + 1e-9 and abs(g.lon(c) + 73.969) <= 0.005 + 1e-9, "the cell holding the station"
nn = M.nine(g, 40.7790, -73.9690)
assert nn[4] == r * 10000 + c and nn[0] == (r - 1) * 10000 + c - 1 and nn[8] == (r + 1) * 10000 + c + 1
assert M.nine(g, 54.999, -100.0) is None, "a station on the edge has no 9 cells"
# 9-cell mean and the 0.254 mm comparison (no rounding)
assert M.q_fires([0.254] * 9) and not M.q_fires([0.2539999] * 9)
assert M.q_fires([0, 0, 0, 0, 2.286, 0, 0, 0, 0]) and not M.q_fires([0, 0, 0, 0, 2.2859, 0, 0, 0, 0])
assert M.q_mean([1.0] * 8 + [-3.0]) is None and M.q_mean([1.0] * 8 + [None]) is None and M.q_mean([1.0] * 8 + [-1.0]) is None
assert M.q_centre_fires([0, 0, 0, 0, 0.3, 0, 0, 0, 0]) and not M.q_fires([0, 0, 0, 0, 0.3, 0, 0, 0, 0])
# S: flag and rate
assert M.s_pair_ok([1.0] * 3 + [0] * 6, [1] * 3 + [0] * 6) is True
assert M.s_pair_ok([0.99] * 9, [1] * 9) is False
for code in (3, 7, 2, 4, 5, 8, 9, 99, 0):
    assert M.s_pair_ok([5.0] * 9, [code] * 9) is False, "snow, hail and unknown codes never fire S (%d)" % code
for code in M.LIQUID:
    assert M.s_pair_ok([5.0] * 9, [code] * 9) is True
assert M.s_pair_ok([5.0] * 9, None) is None
assert M.unknown_codes([2, 99, 1, -1, -3, 3]) == {2: 1, 99: 1}
# C: cells within 10 km at 20 dBZ or more
lat0, lon0 = 39.8466, -104.6562
gc = fake_grid(lambda r, c: 25.0 if (r, c) in {(rr, cc) for rr in range(1514, 1516) for cc in range(2534, 2536)} else -999.0)
rc = g.cell(lat0, lon0)
cells = {(rc[0] + dr, rc[1] + dc) for dr, dc in ((0, 0), (0, 1), (1, 0), (2, 2))}
gc = fake_grid(lambda r, c: 25.0 if (r, c) in cells else -999.0)
rd = M.c_reading(gc, lat0, lon0)
assert rd[0] == 4 and M.c_fires(rd) and rd[2] == rd[1] - 4
far = {(rc[0] + 12, rc[1])}   # 12 cells = about 13 km north
gc2 = fake_grid(lambda r, c: 25.0 if (r, c) in cells - {(rc[0] + 2, rc[1] + 2)} | far else -999.0)
assert M.c_reading(gc2, lat0, lon0)[0] == 3 and not M.c_fires(M.c_reading(gc2, lat0, lon0))
assert M.c_reading(fake_grid(lambda r, c: 19.99), lat0, lon0)[0] == 0
print("grid, Q, S, C ok")

# S with missing cells (finding 5): missing unless all 9 rates are valid and all 9 flags present
assert M.s_pair_ok([5.0] * 8 + [None], [1] * 9) is None and M.s_pair_ok([5.0] * 8 + [-3.0], [1] * 9) is None
assert M.s_pair_ok([5.0] * 9, [1] * 8 + [None]) is None and M.s_pair_ok([5.0] * 9, [1] * 8 + [-1]) is None
assert M.s_pair_ok([5.0] * 9, [1] * 8 + [-3]) is None and M.s_pair_ok([5.0] * 9, [1] * 8) is None
# any decoder error becomes ValueError (finding 1)
_dec = M.DECODER[0]
for exc in (RuntimeError("x"), KeyError("y"), MemoryError(), AttributeError("z")):
    def bad(raw, exc=exc):
        raise exc
    M.DECODER[0] = bad
    try:
        M.file_extract("Q", gzip.compress(b"x"), {}); raise AssertionError("no ValueError")
    except ValueError:
        pass
try:
    M.file_extract("Q", b"not gzip", {}); raise AssertionError("no ValueError")
except ValueError:
    pass
M.DECODER[0] = _dec
print("S missing cells, decoder errors ok")

# ---------- 4. frozen-precipitation days (named now) ----------
for txt in ("KDEN 101753Z 36010KT 1SM -SN BR OVC010 M02/M03 A3001 RMK AO2 P0001",
            "KORD 101753Z 1/2SM +SHSN", "KXXX 101753Z 2SM FZRA", "KXXX 101753Z 2SM -FZDZ", "KXXX 101753Z RAPL",
            "KXXX 101753Z -GS", "KXXX 101753Z SG", "KXXX 101753Z UP", "KXXX 101753Z BLSN"):
    assert M.frozen_metar(txt), txt
for txt in ("KNYC 101751Z 3SM -RA BR OVC008 RMK AO2 SNB12E40 P0003", "KXXX 101753Z 10SM SCT050",
            "KXXX 101753Z -RA RMK RESN", "KXXX 101753Z TSRA"):
    assert not M.frozen_metar(txt), txt
print("frozen days ok")

# ---------- 5. price: the candle rule, as PLAN11's when quote-only candles are confirmed ----------
cm = {str(k): [0.40, 0.50] for k in range(0, 1441)}
t = S + 3600 * 6
target = (t + 60 - S) // 60
assert M.price_at(cm, S, t, 5) == (0.40, 0.50)
gap = {k: v for k, v in cm.items() if int(k) not in (target, target - 1)}
assert M.price_at(gap, S, t, 5) == (0.40, 0.50) and M.price_at(gap, S, t, 1) is None, "unconfirmed: only t"
only_t = {str(target - 1): [0.3, 0.6]}
assert M.price_at(only_t, S, t, 1) == (0.3, 0.6)
assert M.price_at({str(target - 5): [0.3, 0.6]}, S, t, 5) == (0.3, 0.6) and M.price_at({str(target - 6): [0.3, 0.6]}, S, t, 5) is None
assert M.price_at({str(target): [0.5, 0.5]}, S, t, 5) is None, "0 < bid < ask < 1"
for k in range(0, 400, 7):
    sub = {kk: v for kk, v in cm.items() if int(kk) % 3}
    assert M.price_at(sub, S, S + 600 * k, 5) == E.price_at(sub, S, S + 600 * k)
assert E.fee(0.50) == 0.02 and E.fee(0.90) == 0.01
print("prices ok")

# ---------- 6. market signals: Q window, gauge gate, the 25% rule from day start + 70 min ----------
ST = "KNYC"


def listing_every(prod_stamps):
    return {str(s): [s + 90, 1, "k"] for s in prod_stamps}


stamps = list(range(S - 3600, S + 86400 + 120, 120))
listings = {}
for pk in M.PRODUCTS:
    for d in (date(2026, 12, 9), date(2026, 12, 10), date(2026, 12, 11)):
        listings[(pk, d)] = listing_every([s for s in stamps if M.utc_date(s) == d])
RAIN_AT = S + 3600 * 5


def ext_for(qval_fn, rate=0.0, flag=0, comp=(0, 300, 300), stations=(ST,)):
    ext = {}
    for s in stamps:
        q = qval_fn(s)
        for st in stations:
            ext.setdefault(("Q", s), {"s": {}})["s"][st] = [q] * 9
            ext.setdefault(("R", s), {"s": {}})["s"][st] = [rate] * 9
            ext.setdefault(("F", s), {"s": {}})["s"][st] = [flag] * 9
            ext.setdefault(("C", s), {"s": {}})["s"][st] = list(comp)
    return ext


m = dict(ticker="KXRAINNYC-26DEC10", day="2026-12-10", station=ST, start=S, close=S + 86400)
ext = ext_for(lambda s: 0.5 if s >= RAIN_AT else 0.0)
r = M.market_signals(m, cm, [], listings, ext, 5)
assert r["signals"]["Q"]["t"] == RAIN_AT + 600 and r["q_missing"] == 0
assert r["q_total"] == len([t for t in M.decision_times(S, S + 86400) if t >= S + 4200])
# rain before the day: QPE high from the start, but only files stamped >= start + 60 min count
ext_pre = ext_for(lambda s: 0.5)
r = M.market_signals(m, cm, [], listings, ext_pre, 5)
assert r["signals"]["Q"]["t"] == S + 4200, "the first Q time is day start + 70 min (file stamped start + 66)"
# the gauge already reported 0.01 inch: no rule fires
r = M.market_signals(m, cm, [(S + 1000, 1)], listings, ext_pre, 5)
assert r["signals"] == {}
r = M.market_signals(m, cm, [(S + 1000, 0)], listings, ext_pre, 5)   # a trace never counts
assert "Q" in r["signals"]
r = M.market_signals(m, cm, None, listings, ext_pre, 5)   # lost gauge: unknown, never fires
assert r["signals"] == {}
# hourly groups are never summed: two P0000-like small groups do not meet G... P0001 meets it
# missing Q decision times and the 25% rule
qt = [t for t in M.decision_times(S, S + 86400) if t >= S + 4200]
holes = set(M.select(M.merged_listing(listings, "Q", t), t) for t in qt[:int(0.25 * len(qt)) + 1])
ext_h = {k: (v if not (k[0] == "Q" and k[1] in holes) else {"missing": "x"}) for k, v in ext.items()}
r = M.market_signals(m, cm, [], listings, ext_h, 5)
assert r["q_missing"] == int(0.25 * len(qt)) + 1 and M.q_lost(r["q_missing"], r["q_total"])
assert not M.q_lost(int(0.25 * len(qt)), len(qt)) and M.q_lost(0, 0)
early = [t for t in M.decision_times(S, S + 86400) if t < S + 4200]
assert early == [S + 1800, S + 2400, S + 3000, S + 3600], "these never count toward the 25% rule"
# S and C, caps
ext_s = ext_for(lambda s: 0.0, rate=2.0, flag=6)
r = M.market_signals(m, cm, [], listings, ext_s, 5)
assert r["signals"]["S"]["t"] == S + 1800 and "Q" not in r["signals"] and "C" not in r["signals"]
ext_snow = ext_for(lambda s: 0.0, rate=2.0, flag=3)
r = M.market_signals(m, cm, [], listings, ext_snow, 5)
assert "S" not in r["signals"] and r["frozen_flag"] is True
ext_u = ext_for(lambda s: 0.0, rate=2.0, flag=2)
r = M.market_signals(m, cm, [], listings, ext_u, 5)
assert "S" not in r["signals"] and r["unknown_codes"] == {"2": 9 * len(M.decision_times(S, S + 86400))}
ext_c = ext_for(lambda s: 0.0, comp=(4, 300, 0))
cm88 = {k: [0.80, 0.88] for k in cm}
r = M.market_signals(m, cm88, [], listings, ext_c, 5)
assert "C" not in r["signals"] and r["no_price"]["C"] == 0, "C's cap is 85c"
r = M.market_signals(m, cm, [], listings, ext_c, 5)
assert r["signals"]["C"]["t"] == S + 1800
cm95 = {k: [0.90, 0.95] for k in cm}
assert M.market_signals(m, cm95, [], listings, ext, 5)["signals"] == {}
print("market signals ok")

# ---------- 7. score timing and deadline ----------
assert M.score_ready(date(2027, 3, 7), {"a": "yes"})[0] is False
assert M.score_ready(date(2027, 3, 8), {"a": "yes", "b": "no"}) == (True, [], None)
go, lo, why = M.score_ready(date(2027, 3, 10), {"a": "yes", "b": "scalar", "c": None})
assert not go and lo == ["b", "c"] and "waits" in why
assert M.score_ready(date(2027, 3, 15), {"a": "yes", "b": "void"})[:2] == (True, ["b"])
print("score timing ok")

# ---------- 8. fixed rule order, archive/forward split, forward conditions ----------
calls = []
def j(rule, ok):
    def f():
        calls.append(rule); return dict(passed=ok, verdict=M.VERDICT_LEAD if ok else M.VERDICT_NONE)
    return f
v = M.sequence({"Q": j("Q", False), "S": j("S", True), "C": j("C", True)})
assert calls == ["Q"] and v["S"]["verdict"] == M.NOT_JUDGED and v["C"]["verdict"] == M.NOT_JUDGED
calls[:] = []
v = M.sequence({"Q": j("Q", True), "S": j("S", False), "C": j("C", True)})
assert calls == ["Q", "S"] and v["C"]["verdict"] == M.NOT_JUDGED
calls[:] = []
v = M.sequence({"Q": j("Q", True), "S": j("S", True), "C": j("C", False)})
assert calls == ["Q", "S", "C"]


def build(n_days, boundary_day, win_fn, ask=0.60):
    ms, sig, per, res = [], [], {}, {}
    for i in range(n_days):
        d = date(2026, 11, 11).toordinal() + i
        dd = date.fromordinal(d)
        st0 = ts(dd.year, dd.month, dd.day, 5)
        for k, stn in enumerate(("KNYC", "KBOS")):
            tk = "KXRAIN%s-%s" % (stn[1:], dd.strftime("%y%b%d").upper())
            ms.append(dict(ticker=tk, day=dd.isoformat(), station=stn, start=st0, close=st0 + 86400))
            per[tk] = dict(archive=i < boundary_day)
            res[tk] = "yes" if win_fn(i, k) else "no"
            if k == 0 and i % 2 == 0:
                sig.append(dict(rule="Q", ticker=tk, day=dd.isoformat(), station=stn, t=st0 + 7200, local_hour=7,
                                bid=ask - 0.05, ask=ask, fee=E.fee(ask), ask_30min_later=None, gauge_minutes_after=None))
    return ms, dict(signals=sig, lost={}, per_market=per, no_price={}), res


ms, srec, res = build(100, 60, lambda i, k: True)
out = M.score_from(ms, srec, res, set())
assert out["days"] == {"pooled": 100, "archive": 60, "forward": 40}
assert out["columns"]["Q"]["archive"]["signal_days"] == 30 and out["columns"]["Q"]["forward"]["signal_days"] == 20
assert out["verdicts"]["Q"]["verdict"] == M.VERDICT_LEAD and out["verdicts"]["S"]["verdict"].startswith(M.NOT_TESTABLE)
assert out["verdicts"]["C"]["verdict"] == M.NOT_JUDGED
# every signal wins in the archive, every one loses forward: the forward conditions fail the rule
ms, srec, res = build(100, 60, lambda i, k: i < 60 or i % 4 == 2)
out = M.score_from(ms, srec, res, set())
ch = out["verdicts"]["Q"]["checks"]
assert out["verdicts"]["Q"]["verdict"] == M.VERDICT_NONE and not ch["forward_win_rate_ok"]
# too few signals: not testable; more than 10% lost: the whole plan not testable
ms, srec, res = build(40, 20, lambda i, k: True)
assert M.score_from(ms, srec, res, set())["verdicts"]["Q"]["verdict"].startswith(M.NOT_TESTABLE)
ms, srec, res = build(100, 60, lambda i, k: True)
srec["lost"] = {m["ticker"]: ["radar"] for m in ms[:21]}
out = M.score_from(ms, srec, res, set())
assert out["plan_not_testable"] and all(out["verdicts"][r]["verdict"].startswith(M.NOT_TESTABLE) for r in M.RULES)
# left-out markets (no yes/no by the deadline) do not count
ms, srec, res = build(100, 60, lambda i, k: True)
out = M.score_from(ms, srec, res, {ms[0]["ticker"]})
assert out["included"] == len(ms) - 1 and out["columns"]["Q"]["pooled"]["signals"] == 49
# a day is archive if any of its markets started before the boundary
ms, srec, res = build(10, 0, lambda i, k: True)
srec["per_market"][ms[1]["ticker"]]["archive"] = True
assert M.score_from(ms, srec, res, set())["days"]["archive"] == 1
print("score rules ok")

# ---------- 9. boundary: CHANGELOG's stated freeze commit time must equal git's ----------
broot = os.path.join(OUT, "broot"); os.makedirs(broot)
with open(os.path.join(broot, "CHANGELOG.md"), "w") as f:
    f.write("frozen %s\n" % M.PLAN_SHA256)
_g = M.git_first_commit_time
M.git_first_commit_time = lambda root=None: "2026-12-03T01:02:03Z"
assert M.boundary_problems(broot)[0] is None
with open(os.path.join(broot, "CHANGELOG.md"), "a") as f:
    f.write("PLAN24 freeze commit time: 2026-12-03T01:02:03Z\n")
assert M.boundary_problems(broot) == ("2026-12-03T01:02:03Z", None)
M.git_first_commit_time = lambda root=None: "2026-12-03T01:02:04Z"
assert M.boundary_problems(broot)[0] is None
M.git_first_commit_time = lambda root=None: None
assert "git" in M.boundary_problems(broot)[1]
M.git_first_commit_time = _g
print("boundary ok")

# ---------- 10. end to end on fake data: freeze, probe, markets, download, signals, score; once-only ----------
BOUNDARY = "2026-12-03T01:00:00Z"
M.boundary_problems = lambda root=None: (BOUNDARY, None)
M.git_log = lambda rel: ""
TABLE = dict(sorted(E.rain_table().items())[:3])
E.rain_table = lambda root=None: dict(TABLE)
STNS = sorted(TABLE)[:2]
NC = sorted(TABLE)[2]   # no radar coverage in the probe: left out before any scored data
NC_CELL = fake_grid(lambda r, c: 0).cell(TABLE[NC][1], TABLE[NC][2])
M.FIRST_DAY, M.LAST_DAY = date(2026, 12, 10), date(2026, 12, 11)
NOW = ts(2027, 1, 6)
DAY_STARTS = {d: ts(d.year, d.month, d.day, 5) for d in (M.FIRST_DAY, M.LAST_DAY)}
WET = (ts(2026, 12, 10, 10), ts(2026, 12, 10, 13))


def value(pk, s):
    wet = WET[0] <= s <= WET[1]
    return {"Q": 0.5 if wet else 0.0, "R": 3.0 if wet else 0.0, "F": 1 if wet else 0,
            "C": 30.0 if wet else -999.0}[pk]


DELAY = [90]
CORRUPT = ("C", ts(2026, 12, 10, 11, 6))
HUGE = ("R", ts(2026, 12, 10, 11, 16))
FLAKY = {("Q", ts(2026, 12, 10, 12, 6)): 6}   # every try of one run fails (network), then works
M.MAX_GZ_BYTES = 100000


def fake_s3(url, headers, timeout, limit):
    assert headers == {"User-Agent": "tradebot-paper-research/1.0"}
    import urllib.parse as up
    u = up.urlsplit(url)
    if u.path == "/":
        q = dict(up.parse_qsl(u.query))
        prod, day = q["prefix"].split("/")[1], q["prefix"].split("/")[2]
        d0 = calendar.timegm(datetime.strptime(day, "%Y%m%d").timetuple())
        items = []
        for s in range(d0, d0 + 86400, 120):
            key = "CONUS/%s/%s/MRMS_%s_%s.grib2.gz" % (prod, day, prod, datetime.fromtimestamp(s, timezone.utc).strftime("%Y%m%d-%H%M%S"))
            lm = datetime.fromtimestamp(s + DELAY[0], timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
            items.append("<Contents><Key>%s</Key><LastModified>%s</LastModified><Size>600000</Size></Contents>" % (key, lm))
        body = ('<?xml version="1.0" encoding="UTF-8"?><ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">'
                "<IsTruncated>false</IsTruncated>%s</ListBucketResult>" % "".join(items)).encode()
        return 200, {}, body
    ks = M.key_stamp(u.path.lstrip("/"))
    pk = [k for k, v in M.PRODUCTS.items() if v == ks[0]][0]
    if FLAKY.get((pk, ks[1])):
        FLAKY[(pk, ks[1])] -= 1
        raise OSError("connection reset")
    if (pk, ks[1]) == HUGE:
        return 200, {}, os.urandom(200000)
    return 200, {}, gzip.compress(json.dumps(dict(pk=pk, s=ks[1])).encode())


def fake_decoder(raw):
    spec = json.loads(raw.decode())
    if (spec["pk"], spec["s"]) == CORRUPT:
        raise RuntimeError("ecCodes: wrong message length")
    v = value(spec["pk"], spec["s"])
    june = spec["s"] < ts(2026, 7, 1)
    g = fake_grid(lambda r, c: -3.0 if june and spec["pk"] == "Q" and abs(r - NC_CELL[0]) <= 1
                  and abs(c - NC_CELL[1]) <= 1 else v)
    g.unique = lambda: [float(v), -3.0] if spec["pk"] != "F" else [0.0, 1.0, 2.0]
    return g


M.TRANSPORT = fake_s3
M.DECODER[0] = fake_decoder


def candles(start, close):
    out = []
    for e in range(start + 60, close + 1, 60):
        out.append(dict(end_period_ts=e, yes_bid=dict(close_dollars="0.4000"), yes_ask=dict(close_dollars="0.5000"),
                        volume=0))
    return out


def fake_kalshi(path, params=None):
    q = params or {}
    if path.endswith("/candlesticks"):
        return dict(candlesticks=candles(int(q["start_ts"]), int(q["end_ts"])))
    if path == "/historical/markets":
        return dict(markets=[])
    if "tickers" in q:
        return dict(markets=[dict(ticker=t, result="yes" if "10" in t.split("-")[1][-2:] else "no")
                             for t in q["tickers"].split(",")])
    rows = []
    for d, s0 in DAY_STARTS.items():
        for st in sorted(TABLE):
            code = TABLE[st][0]
            for extra, vol in (("", 100), ("-B", 5)):
                rows.append(dict(ticker="KXRAIN%s-%s%s" % (st[1:], d.strftime("%y%b%d").upper(), extra),
                                 rules_primary="If the total precipitation at %s in X is strictly greater" % code,
                                 close_time=datetime.fromtimestamp(s0 + 86400, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                 volume=vol, result="yes"))
    return dict(markets=rows)


E.http_kalshi = fake_kalshi


def fake_iem(path, params=None):
    assert path == "/cgi-bin/request/asos.py"
    y, mo = params["year1"], params["month1"]
    lines = ["station,valid,metar"]
    if params["report_type"] == 3:
        for d in range(1, 29):
            for h in range(24):
                txt = "K%s %02d%02d53Z 10SM OVC020 RMK AO2" % (params["station"], d, h)
                if (d, h) == (10, 15):
                    txt += " P0005"
                lines.append("%s,%04d-%02d-%02d %02d:53,%s" % (params["station"], y, mo, d, h, txt))
    return ("\n".join(lines) + "\n").encode()


E.http_iem = fake_iem

assert M.require("probe", need_probe=False).startswith("probe refused: identity")
rec, msg = M.freeze(WORK)
assert rec is not None and rec["boundary"] == BOUNDARY, msg
assert M.freeze(WORK)[0] is None, "frozen once"
assert M.identity_problems(WORK) == []
assert M.make_markets(now=NOW)[0] is None and "probe" in M.make_markets(now=NOW)[1]
# a probe whose median delay is over 8 minutes stops the plan
DELAY[0] = 9 * 60 + 1
pr, msg = M.probe(now=NOW, log=lambda *a: None)
assert pr["passed"] is False and "delay" in msg
os.remove(M.probe_path())
DELAY[0] = 90
pr, msg = M.probe(now=NOW, log=lambda *a: None)
assert pr["passed"] and pr["delay_median_s"] == 90 and pr["fill_back"] == 1 and not pr["quote_only_candles"], msg
assert pr["products"]["F"]["unknown_flag_codes"] == ["2"], "unknown codes recorded, never a failure"
assert set(pr["scored_day_counts"]) == {"2026-12-10", "2026-12-11", "2026-12-12"} and pr["scored_day_counts"]["2026-12-10"]["Q"] == 720
assert pr["no_coverage"] == [NC] and pr["products"]["Q"]["decode_seconds_median"] is not None
assert M.probe(now=NOW)[0] is None, "the probe runs once"
M.git_log = lambda rel: "abc123 PLAN24 probe" if rel.endswith("plan24_probe.json") else ""
os.rename(M.probe_path(), M.probe_path() + ".x")
assert "committed once" in M.probe(now=NOW)[1]
os.rename(M.probe_path() + ".x", M.probe_path())
M.git_log = lambda rel: ""
done, msg = M.make_markets(now=NOW)
assert done == {"2026-12-10": 2, "2026-12-11": 2}, msg
assert M.make_markets(now=NOW)[0] == {}, "each day listed once"
mk = M._gz(M.markets_day_path(date(2026, 12, 10)))
assert mk["counts"]["duplicates_dropped"] == 2 and mk["counts"]["duplicates_by_station"] == {STNS[0]: 1, STNS[1]: 1}
assert all("result" not in m for m in mk["markets"]) and all(not m["ticker"].endswith("-B") for m in mk["markets"])
assert "result" not in json.dumps(mk), "no outcome is kept by the markets stage"
assert mk["counts"]["no_coverage"] == 2 and all(m["station"] != NC for m in mk["markets"]), "no-coverage left out"
assert all(m["station"] != NC for m in M.load_markets())
assert M.make_signals(now=NOW)[0] is None, "signals before the download"
ok, msg = M.download(now=NOW, log=lambda *a: None)
assert ok, msg
c = json.load(open(M.counts_path()))
assert c["left"]["files"] == 1 and c["failed_this_run"] == {"file_tries": 1}, "a network failure is not stored"
ext = M.load_extracts([date(2026, 12, 10)])
assert ext[CORRUPT] == {"missing": "unreadable (decoder failed (RuntimeError))"}, "a corrupt file is missing at once"
assert ext[HUGE]["missing"].startswith("over"), "an oversized file is missing at once"
assert M.make_signals(now=NOW)[0] is None, "signals need the final pass"
ok, msg = M.download(now=NOW, log=lambda *a: None)
c = json.load(open(M.counts_path()))
assert ok and not any(c["left"].values()) and c["files_needed"] == c["files_stored"] > 0 and c["files_missing"] == 2, msg
assert M.make_signals(now=NOW)[0] is None, "still no final pass"
assert set(c) >= {"files_needed", "files_stored", "markets", "left"}
assert "0.5" not in json.dumps(c), "counts only"
# no raw file kept; extracts hold station readings only
for root_, dirs, files in os.walk(os.environ["PLAN24_STORE"]):
    assert not any(f.endswith(".grib2") or f.endswith(".grib2.gz") for f in files)
before = M.S3_COUNT[0]
ok, msg = M.download(now=NOW, log=lambda *a: None, final=True)
assert ok and M.S3_COUNT[0] == before, "resumable: nothing fetched twice"
rec, msg = M.make_signals(now=NOW)
assert rec is not None, msg
assert M.make_signals(now=NOW)[0] is None, "signals once"
q = [s for s in rec["signals"] if s["rule"] == "Q"]
assert {s["station"] for s in q} == set(STNS) and all(s["day"] == "2026-12-10" for s in q)
assert all(WET[0] + 240 <= s["t"] <= WET[1] + 720 for s in q), "Q fires only once a wet file is known (no look-ahead)"
assert rec["lost"] == {} and rec["fill_back"] == 1, rec["lost"]
assert all("gauge_rain" not in v for v in rec["per_market"].values()), "the gauge's yes/no is worked out at the score"
assert rec["delays"]["Q"]["median"] == 90 and rec["mrms_version"]["2026-12-10"]["Q"] == [[2, 1]]
assert all(m["station"] != NC for m in M.load_markets()) and rec["markets"] == 4
assert not any(rec["per_market"][t]["archive"] for t in rec["per_market"]), "after the boundary: forward"
assert "result" not in json.dumps(rec["signals"])
sh = json.load(open(M.signals_sha_path()))
assert sh["sha256"] == rec["sha256"] and set(sh) == {"plan", "made", "sha256", "markets"}
# signals recovery (a lost store): kept only when the recomputed SHA-256 equals the committed one
M.git_log = lambda rel: "abc PLAN24 signals" if rel.endswith("signals_sha256.json") else ""
assert M.download(now=NOW, log=lambda *a: None)[1].startswith("download"), "downloads may rebuild a lost store"
os.remove(M.signals_path())
rec2, msg = M.make_signals(now=NOW)
assert rec2 is not None and "recovered" in msg and rec2["sha256"] == rec["sha256"], msg
os.remove(M.signals_path())
shrec = json.load(open(M.signals_sha_path())); good = shrec["sha256"]
shrec["sha256"] = "0" * 64; json.dump(shrec, open(M.signals_sha_path(), "w"))
assert M.make_signals(now=NOW)[0] is None and not os.path.exists(M.signals_path()), "a different SHA keeps nothing"
shrec["sha256"] = good; json.dump(shrec, open(M.signals_sha_path(), "w"))
assert M.make_signals(now=NOW)[0] is not None
M.git_log = lambda rel: "abc PLAN24 result" if "plan24_result" in rel else ""
assert "committed once" in M.download(now=NOW)[1], "no download after the result was committed"
M.git_log = lambda rel: ""
assert M.score(now=NOW, today=date(2027, 3, 7))[0] is None
res, msg = M.score(now=NOW, today=date(2027, 3, 8))
assert res is not None, msg
assert res["verdicts"]["Q"]["verdict"].startswith(M.NOT_TESTABLE) and res["verdicts"]["S"]["verdict"] == M.NOT_JUDGED
assert res["columns"]["Q"]["forward"]["signals"] == 2 and res["columns"]["Q"]["forward"]["wins"] == 2
assert res["descriptive"]["gauge_agrees_with_result"]["n"] == 4 and res["lost"] == 0 and res["markets"] == 4
assert res["descriptive"]["lastmodified_delay_seconds"]["C"]["median"] == 90 and res["descriptive"]["mrms_version_by_day"]
assert os.path.exists(M.result_paths()[1]) and "archive (outcomes partly seen)" in open(M.result_paths()[1]).read()
assert M.score(now=NOW, today=date(2027, 3, 9))[0] is None, "scored once"
# a changed signals file is refused
os.remove(M.result_paths()[0]); os.remove(M.result_paths()[1])
srec = M._gz(M.signals_path()); srec["signals"] = srec["signals"][:1]
P.save_gz(M.signals_path(), srec)
assert M.load_signals() is None and M.score(now=NOW, today=date(2027, 3, 9))[0] is None
print(M.status())
print("end to end ok")
print("ALL PLAN24 TESTS PASSED")
