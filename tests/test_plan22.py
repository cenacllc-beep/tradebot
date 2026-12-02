"""research/plan22.py (PLAN22: Deribit's DVOL for the 15-minute BTC/ETH markets) on synthetic data. No network.
Covers: the frozen plan and the reused code's pins; no look-ahead (a DVOL candle stamped T is used only from T + 3600,
and not after it is 2 hours stale); the Nov-Dec 2026 and pre-2027 guards for Deribit, Coinbase and Kalshi; the fit's
grid bounds and golden-section; Holm at 10% over four tests (not-testable tests stay in the family); the derangement
placebo; the side-flip placebo; the 97% agreement check; once-only freeze, fit and score; stage 2's date gate, its
drop-out of windows needing 2026 data, incompleteness and terms rules.
python test_plan22.py WORK OUT"""
import os, sys, json, math, random, tempfile, urllib.parse
from datetime import date, datetime, timedelta, timezone
WORK = sys.argv[1]
os.makedirs(sys.argv[2], exist_ok=True)
OUT = tempfile.mkdtemp(dir=sys.argv[2])
sys.path.insert(0, os.path.join(WORK, "research")); sys.path.insert(0, WORK)
import plan22 as X
P, Q, PR = X.P, X.Q, X.PR

X.RESULTS = os.path.join(OUT, "results")
X.DATA = os.path.join(OUT, "data", "plan22")
X.IDENTITY = os.path.join(X.RESULTS, "plan22_identity.json")
X.MODEL = os.path.join(X.RESULTS, "plan22_model.json")
X.RESULT = os.path.join(X.RESULTS, "plan22_result.json")
X.RESULT2 = os.path.join(X.RESULTS, "plan22_stage2_result.json")
X.AMENDMENTS = os.path.join(X.RESULTS, "plan22_amendments.json")


def ts(y, mo, d, h=0, mi=0):
    return int(datetime(y, mo, d, h, mi, tzinfo=timezone.utc).timestamp())


def expect_stop(f, *a, **k):
    try:
        f(*a, **k)
    except X.Stop as e:
        return str(e)
    raise AssertionError("expected Stop from %s" % getattr(f, "__name__", f))


# ---------- 0. research only, the frozen plan, the plan's numbers, the pins ----------
src = open(os.path.join(WORK, "research", "plan22.py"), encoding="utf-8").read()
assert "/portfolio" not in src and "import live" not in src and "paper.db\"" not in src and "create_order" not in src
assert "import numpy" not in src, "the plan does not allow numpy for PLAN22"
assert P.bytes_hash(os.path.join(WORK, "research", "PLAN22.md")) == X.PLAN_SHA256 == \
    "59eab0f34b99a30ca38919a7a782ea6bb194a8719f31fa77d46b70c068f5d1bf"
assert (X.KS, X.CLIP, X.EDGE, X.FAMILY1, X.FAMILY2, X.T_FLOOR2, X.NW_LAG, X.BOOT_BLOCK_DAYS, X.BOOT_DRAWS,
        X.PLACEBO_DRAWS, X.SEED, X.MIN_SIGNALS, X.MIN_SIGNAL_DAYS, X.MIN_QA_DAYS, X.MIN_QA_ROWS, X.MIN_DVOL_COVERAGE,
        X.MAX_MISSING, X.MIN_AGREE, X.YEAR_MIN, X.GRID, X.GOLDEN_TOL, X.STALE_S) == \
       ((2, 5, 10, 13), (0.005, 0.995), 0.04, 0.10, 0.025, 2.0, 6, 7, 20000, 2000, 22, 200, 20, 20, 2000, 0.95, 0.10,
        0.97, 525600.0, (0.20, 3.00, 0.01), 1e-6, 7200), "the plan's numbers"
assert abs(X.tau_min(13) - (2 - 2.0 / 3)) < 1e-12 and P.MIN_AGREE == X.MIN_AGREE and P.EDGE == X.EDGE
assert X.FIT == (date(2026, 6, 1), date(2026, 8, 31)) and X.SCORE1 == (date(2026, 9, 1), date(2026, 10, 31))
assert X.STAGE2 == (date(2027, 1, 1), date(2027, 2, 28)) and X.STAGE2_FROM == date(2027, 3, 2)
assert X.STAGE2_LATEST == date(2027, 4, 30)
assert X.pin_problems(WORK) == [], X.pin_problems(WORK)
g = X.grid_values()
assert len(g) == 281 and g[0] == 0.20 and g[-1] == 3.00 and g[1] == 0.21
for part, (a, b) in X.DVOL_PARTS.items():   # stage 1 parts end before Nov 1 2026; stage 2 starts at 2027
    assert (b <= X.CUT1) if part != "stage2" else (a >= X.CUT2)
assert X.CUT1 == ts(2026, 11, 1) and X.CUT2 == ts(2027, 1, 1)

# ---------- 1. freeze once ----------
rec, msg = X.freeze(root=WORK, path=X.IDENTITY)
assert rec and X.identity_problems(WORK) == [], (msg, X.identity_problems(WORK))
assert X.freeze(root=WORK, path=X.IDENTITY)[0] is None, "stored once"
fake_root = os.path.join(OUT, "root")
os.makedirs(os.path.join(fake_root, "research"))
for f in ("PLAN22.md", "plan15.py", "plan18.py", "probe22.py", "plan7.py"):
    with open(os.path.join(WORK, "research", f), encoding="utf-8") as a, \
            open(os.path.join(fake_root, "research", f), "w", encoding="utf-8") as b:
        b.write(a.read())
with open(os.path.join(fake_root, "research", "plan22.py"), "w", encoding="utf-8") as b:
    b.write(src + "\n# changed\n")
assert "file:research/plan22.py" in X.identity_problems(fake_root), "a changed plan22.py is refused"
with open(os.path.join(fake_root, "research", "plan15.py"), "a", encoding="utf-8") as b:
    b.write("\n")
p15 = open(os.path.join(fake_root, "research", "plan15.py"), encoding="utf-8").read()
with open(os.path.join(fake_root, "research", "plan15.py"), "w", encoding="utf-8") as b:
    b.write(p15.replace("return v[3] if v else None", "return v[3] if v else 0.0"))
assert "research/plan15.py:spot_close" in X.pin_problems(fake_root), "a changed reused function is refused"

# ---------- 2. no look-ahead: DVOL stamped T (start of the hour) is final at T + 3600 ----------
T0 = ts(2026, 6, 10, 5)
dv = {T0: 50.0, T0 + 3600: 60.0}
assert X.dvol_at(dv, T0 + 3600 - 1) is None, "candle T is not used before T + 3600"
assert X.dvol_at(dv, T0 + 3600) == 50.0, "candle T is used from T + 3600"
assert X.dvol_at(dv, T0 + 7199) == 50.0 and X.dvol_at(dv, T0 + 7200) == 60.0
assert X.dvol_at(dv, T0 + 7200 + 7200) == 60.0, "exactly 2 hours old still counts"
assert X.dvol_at(dv, T0 + 7200 + 7201) is None, "more than 2 hours old is missing"
assert X.dvol_at(dv, T0 + 3600, shift=86400) is None and X.dvol_at(dv, T0 + 3600 - 86400, shift=86400) == 50.0

# ---------- 3. Deribit client: bounds, paging, guards, no values in errors ----------
HOURMS = 3600 * 1000


class FakeDeribit(object):
    def __init__(self, first_ms, last_ms, page=500, rogue=None, offhour=False, busy=0, redirect=False):
        self.first, self.last, self.page, self.rogue, self.offhour, self.busy, self.redirect = \
            first_ms, last_ms, page, rogue, offhour, busy, redirect
        self.calls = []

    def __call__(self, url, headers, timeout):
        self.calls.append(url)
        assert headers["User-Agent"] == "tradebot-paper-research/1.0"
        if self.redirect:
            raise PR.ProbeStop("redirect refused")
        if self.busy:
            self.busy -= 1
            return 400, {}, json.dumps({"error": {"code": 10028, "message": "too_many_requests"}}).encode()
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        a, b = int(q["start_timestamp"]), int(q["end_timestamp"])
        ts_ = [t for t in range(self.first, self.last, HOURMS) if a <= t <= b]
        if self.rogue is not None:
            ts_ = ts_ + [self.rogue]
        page = ts_[-self.page:]
        data = [[t + (60000 if self.offhour else 0), 40.0 + (t // HOURMS) % 7, 50.0, 30.0, 45.0 + (t // HOURMS) % 11]
                for t in page]
        cont = page[0] - HOURMS if len(ts_) > self.page else None
        return 200, {}, json.dumps({"result": {"data": data, "continuation": cont}}).encode()


X.SLEEP = lambda s: None
fit_a, fit_b = X.DVOL_PARTS["fit"]
fd = FakeDeribit(fit_a * 1000 - 5 * HOURMS, fit_b * 1000 + 5 * HOURMS, page=400)
X.TRANSPORT = fd
got = X.dvol_range("BTC", "fit")
assert len(got) == (fit_b - fit_a) // 3600 and min(got) == fit_a * 1000 and max(got) == fit_b * 1000 - HOURMS
assert len(fd.calls) >= 5, "paged back with continuation"
for u in fd.calls:
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query))
    assert int(q["end_timestamp"]) < X.CUT1 * 1000 and int(q["start_timestamp"]) >= fit_a * 1000
    assert urllib.parse.urlsplit(u).hostname == "www.deribit.com" and q["resolution"] == "3600"
sc_a, sc_b = X.DVOL_PARTS["score"]
X.TRANSPORT = FakeDeribit(sc_a * 1000, sc_b * 1000, rogue=X.CUT1 * 1000)
e = expect_stop(X.dvol_range, "ETH", "score")
assert "45." not in e and "2026-11-01" in e, "a November candle stops the run; the error carries no value"
X.TRANSPORT = FakeDeribit(sc_a * 1000, sc_b * 1000, offhour=True)
expect_stop(X.dvol_range, "ETH", "score")
X.TRANSPORT = FakeDeribit(sc_a * 1000, sc_b * 1000, redirect=True)
expect_stop(X.dvol_range, "ETH", "score")
X.TRANSPORT = FakeDeribit(sc_a * 1000, sc_b * 1000, busy=2)
assert len(X.dvol_range("BTC", "score")) == (sc_b - sc_a) // 3600, "error 10028 is retried"
s2a, s2b = X.DVOL_PARTS["stage2"]
X.TRANSPORT = FakeDeribit(s2a * 1000, s2b * 1000, rogue=X.CUT2 * 1000 - HOURMS)
expect_stop(X.dvol_range, "BTC", "stage2")   # a 2026 candle in stage 2 stops the run
X.TRANSPORT = FakeDeribit(s2a * 1000, s2b * 1000)
assert min(X.dvol_range("BTC", "stage2")) >= X.CUT2 * 1000
for bad in ((X.CUT1 * 1000 - 10, X.CUT1 * 1000 + 10), (ts(2026, 12, 1) * 1000, ts(2026, 12, 2) * 1000),
            (ts(2026, 12, 31) * 1000, ts(2027, 1, 2) * 1000)):
    u = "https://www.deribit.com/api/v2/public/get_volatility_index_data?" + urllib.parse.urlencode(
        [("currency", "BTC"), ("start_timestamp", bad[0]), ("end_timestamp", bad[1]), ("resolution", "3600")])
    expect_stop(X.check_url, u, 0, 10 ** 15)   # never touches 2026-11-01..12-31, whatever the stage's bounds
expect_stop(X.check_url, "https://evil.example/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp=1"
            "&end_timestamp=2&resolution=3600", 0, 10 ** 15)
X.TRANSPORT = None

# ---------- 4. guards on Coinbase and Kalshi ----------
calls = []


def fake_cb(path, params=None):
    calls.append(("cb", dict(params)))
    a, b = P.ts_of(params["start"]), P.ts_of(params["end"])
    return [[t, 99.0, 101.0, 100.0, 100.0 + (t // 60) % 5 * 0.1, 1.0] for t in range(int(a), int(b) + 1, 60)]


def fake_k(path, params=None):
    calls.append(("k", path, dict(params or {})))
    return {}


P.http_coinbase, P.http_kalshi = fake_cb, fake_k
with X.Guard(1):
    expect_stop(P.http_kalshi, "/markets", {"min_close_ts": X.CUT2 + 900})   # stage 1 reads Kalshi from files only
    cbm = X.score_spot("BTC", {date(2026, 10, 31): {}, date(2026, 9, 1): {}})
    assert max(cbm) <= X.CUT1 - 15 * 60 and min(cbm) < ts(2026, 9, 1)
    expect_stop(P.fetch_spot, "BTC", ts(2026, 10, 31, 23), ts(2026, 11, 1, 0, 5))   # would reach November
for c in calls:
    if c[0] == "cb":
        assert P.ts_of(c[1]["end"]) + 60 <= X.CUT1
expect_stop(X.assert_stage1_day, date(2026, 11, 1))
expect_stop(X.assert_stage1_day, date(2027, 1, 5))
expect_stop(X.assert_stage2_day, date(2026, 12, 31))

# ---------- 5. the fit: grid bounds and golden-section ----------
rnd = random.Random(5)


def synth(mtrue, n=6000):
    zs = [rnd.gauss(0, 1.8) for _ in range(n)]
    return zs, [1.0 if rnd.random() < P.phi(z / mtrue) else 0.0 for z in zs]


zs, ys = synth(1.4)
f = X.fit_m(zs, ys)
assert not f["misspecified"] and abs(f["m"] - f["grid_min"]) <= 0.01 + 1e-9 and 1.1 < f["m"] < 1.8
assert X.logloss(zs, ys, f["m"]) <= f["grid_loss"] + 1e-9, "golden-section refines the grid minimum"
assert X.logloss(zs, ys, f["m"]) <= min(X.logloss(zs, ys, f["m"] + d) for d in (-0.004, 0.004))
zs, ys = synth(8.0)
f = X.fit_m(zs, ys)
assert f["misspecified"] and f["grid_min"] == 3.00 and f["m"] is None
zs, ys = synth(0.05)
f = X.fit_m(zs, ys)
assert f["misspecified"] and f["grid_min"] == 0.20
assert X.prob(0.0, 1.3) == 0.5 and X.prob(50, 1.0) == 0.995 and X.prob(-50, 1.0) == 0.005

# ---------- 6. Holm over four, not-testable stays in the family ----------
def fake_test(name, p, t=5.0, days=40, nt=False):
    rr = random.Random(hash(name) % 1000)
    gain = {date(2026, 9, 1) + timedelta(days=i): 0.01 + 0.001 * rr.random() for i in range(days)}
    st = dict(not_testable="x") if nt else {}
    return dict(name=name, kind="Q-A", stats=st, gain=gain, placebo=lambda p=p: p)


per = P.days_of(date(2026, 9, 1), date(2026, 10, 31))
T = [fake_test("a", 0.020), fake_test("b", 0.030), fake_test("c", 0.049), fake_test("d", 0.2, nt=True)]
X.run_tests(T, per, X.FAMILY1, None)
lv = {x["name"]: x["holm_level"] for x in T}
assert abs(lv["a"] - 0.025) < 1e-12 and abs(lv["b"] - 0.10 / 3) < 1e-12 and abs(lv["c"] - 0.05) < 1e-12
assert abs(lv["d"] - 0.10) < 1e-12 and [x["passed"] for x in sorted(T, key=lambda x: x["name"])] == [True, True, True, False]
T = [fake_test("a", 0.020), fake_test("b", 0.040), fake_test("c", 0.049), fake_test("d", 0.08)]
X.run_tests(T, per, X.FAMILY1, None)
assert [x["passed"] for x in sorted(T, key=lambda x: x["name"])] == [True, False, False, False], "Holm stops at b"
T = [fake_test("a", 0.030)]
X.run_tests(T, per, X.FAMILY2, X.T_FLOOR2)
assert T[0]["passed"] is False and T[0]["holm_level"] == 0.025, "stage 2: p above 2.5% fails"
T = [fake_test("a", 0.001)]
X.run_tests(T, per, X.FAMILY2, X.T_FLOOR2)
assert T[0]["passed"] and T[0]["stats"]["t_cut"] >= 2.0

# Newey-West and the bootstrap on obvious series
t_, p_ = X.newey_west([0.01 + 0.001 * (i % 3) for i in range(40)])
assert p_ < 0.001
assert X.newey_west([0.0] * 10)[1] == 1.0
assert X.boot_p({d: 1.0 for d in per}, per) == 0.0 and X.boot_p({d: -1.0 for d in per}, per) == 1.0

# ---------- 7. derangement ----------
r_ = random.Random(22)
for n in (2, 3, 7, 61):
    for _ in range(50):
        pm = X.derangement(n, r_)
        assert sorted(pm) == list(range(n)) and all(pm[i] != i for i in range(n))


# ---------- 8. synthetic pipeline: fit, score once (planted edge on BTC, none on ETH) ----------
class World(object):
    """Hourly DVOL with a level per UTC day; the Coinbase path moves with that DVOL x M_TRUE; Kalshi's mid uses a
    constant volatility (planted: DVOL carries day-specific information) or the true one (null)."""
    M_TRUE = 1.3

    def __init__(self, first, last, seed, planted, flip_share=0.0, lead_hours=6, keep=None):
        self.r = random.Random(seed)
        self.keep = keep or P.KEEP_MINUTES
        self.planted = planted
        a = int(P.day_start(first)) - lead_hours * 3600
        b = int(P.day_start(last)) + 86400
        self.dv, lvl = {}, {}
        for T in range(a, b, 3600):
            d = P.utc_day(T)
            if d not in lvl:
                lvl[d] = 25.0 + 95.0 * self.r.random()
            self.dv[T] = lvl[d]
        self.cb, s = {}, 100.0
        self.ohlc = {}
        for e in range(a + 60, b + 1, 60):
            D = self.dv.get((e - 60) // 3600 * 3600, 60.0)
            sd = self.M_TRUE * X.dvol_sd(D)
            o = s
            path = []
            for _ in range(3):
                s = s * math.exp(sd * self.r.gauss(0, 1) * math.sqrt(1 / 3.0))
                path.append(s)
            self.cb[e] = s
            self.ohlc[e] = [o, max([o] + path), min([o] + path), s]
        self.days = {}
        for d in P.days_of(first, last):
            ws = []
            for j in range(96):
                close = int(P.day_start(d)) + 900 * j
                o = close - 900
                if o - 3660 < a:
                    continue
                ws.append(self.window(o, close, flip_share))
            self.days[d] = dict(windows=ws, complete=True)

    def mkt(self, o, m):
        s0, sm = self.cb[o], self.cb[o + 60 * m]
        tau = max((15 - m) - 2.0 / 3, 1.0 / 3)
        D = 60.0 if self.planted else X.dvol_at(self.dv, o + 60 * m) or 60.0
        mid = P.phi(math.log(sm / s0) / (self.M_TRUE * X.dvol_sd(D) * math.sqrt(tau)))
        return [round(max(0.01, mid - 0.01), 4), round(min(0.99, mid + 0.01), 4), 5.0]

    def window(self, o, close, flip):
        keep = {str(i): self.ohlc[o + 60 * i] for i in self.keep}   # like PLAN15's files: no minute 13
        sig = P.sigma_from([self.cb[o - 60 * i] for i in range(60, -1, -1)])
        v = self.ohlc[close]
        up = (sum(v) / 4.0) >= self.cb[o]
        if self.r.random() < flip:
            up = not up
        return dict(ticker="T-%d" % close, open=float(o), close=float(close), strike=None, strike_type="greater_or_equal",
                    result="yes" if up else "no", c={str(m): self.mkt(o, m) for m in range(0, 16)},
                    t={str(m): 3.0 for m in range(1, 16)}, spot=dict(complete=True, sigma=sig, m=keep))

    def comps(self, first, last):
        out = {}
        for d in P.days_of(first, last):
            t0 = int(P.day_start(d))
            out[d] = dict(CB=[self.cb.get(t0 + 60 * (j + 1)) for j in range(1440)], complete=True)
        return out

    def dvol(self, lo, hi):
        return {t: v for t, v in self.dv.items() if lo <= t < hi}


X.FIT = (date(2026, 6, 1), date(2026, 6, 24))
X.SCORE1 = (date(2026, 9, 1), date(2026, 9, 24))
INSP = dict(inspected_ts=ts(2026, 11, 13), series={a: dict(checks=dict(fee_multiplier=1.0), fee_changes_parsed=[],
                                                           record=dict(fee_type="quadratic", fee_multiplier=1.0))
                                                   for a in X.ASSETS})
worlds = {}
fit_data = {}
for a, planted, seed in (("BTC", True, 1), ("ETH", False, 2)):
    wf = World(X.FIT[0], X.FIT[1], seed, planted)
    ws = World(X.SCORE1[0], X.SCORE1[1], seed + 10, planted)
    worlds[a] = (wf, ws)
    fit_data[a] = (wf.comps(X.FIT[0] - timedelta(days=1), X.FIT[1]), wf.days,
                   wf.dvol(0, int(P.day_start(X.FIT[1])) + 23 * 3600))

# rows use DVOL only after its candle has ended, from the fit days only
wf = worlds["BTC"][0]
enc = {T: 1000.0 + T / 3600.0 for T in wf.dv}
rows = X.make_rows(wf.days, X.coinbase_closes(fit_data["BTC"][0]), enc)
def stamp(D):
    return int(round((D - 1000.0) * 3600))


assert rows and all(r["D"] is None or (r["t"] >= stamp(r["D"]) + 3600 and r["t"] - (stamp(r["D"]) + 3600) <= 7200)
                    for r in rows)
assert sum(1 for r in rows if r["D"] is not None) > 0.9 * len(rows)
assert {r["k"] for r in rows} == set(X.KS), "minute 13 comes from the Coinbase closes (PLAN15's files lack it)"

# a DVOL candle from after August refuses the fit (look-ahead)
bad = dict(fit_data)
late = dict(bad["BTC"][2])
late[ts(2026, 9, 1)] = 50.0
bad["BTC"] = (bad["BTC"][0], bad["BTC"][1], late)
expect_stop(X.fit, os.path.join(OUT, "m_bad.json"), bad)

model, msg = X.fit(None, fit_data)
assert model and os.path.exists(X.MODEL), msg
assert X.fit(None, fit_data)[0] is None, "fitted once"
mm, why = X.load_model()
assert why is None and mm["content_sha256"] == model["content_sha256"]
for a in X.ASSETS:
    e = model["assets"][a]
    assert not e.get("not_testable"), e.get("not_testable")
    assert 1.0 < e["fit"]["m"] < 1.7 and e["agreement"]["agree"] == 1.0 and e["dvol_coverage"] >= 0.95
    assert e["fit_constant"]["rows"] == e["fit"]["rows"] and e["fit_realized"]["rows"] > 0

# a tampered model is refused
mj = json.load(open(X.MODEL))
mj["assets"]["BTC"]["fit"]["m"] = 2.0
json.dump(mj, open(X.MODEL + ".bad", "w"))
assert X.load_model(X.MODEL + ".bad")[0] is None

# the 97% agreement check: 5% flipped results make the asset not testable
wa = World(X.FIT[0], X.FIT[1], 7, False, flip_share=0.05)
mx, _ = X.fit(os.path.join(OUT, "m_agree.json"),
              {a: (wa.comps(X.FIT[0] - timedelta(days=1), X.FIT[1]), wa.days, wa.dvol(0, int(P.day_start(X.FIT[1])) + 23 * 3600))
               for a in X.ASSETS})
assert "97%" in mx["assets"]["BTC"]["not_testable"] and mx["assets"]["BTC"]["agreement"]["agree"] < 0.97

score_data = {}
for a in X.ASSETS:
    ws = worlds[a][1]
    score_data[a] = (ws.days, ws.dvol(0, X.CUT1), ws.cb)
P.http_coinbase = P.http_kalshi = None   # stage 1's score reads no network when the Coinbase closes are given
res, verdict = X.score(None, score_data, INSP, model)
assert res, verdict
tests = {x["name"]: x for x in res["tests"]}
assert set(tests) == {"BTC Q-A", "BTC Q-M", "ETH Q-A", "ETH Q-M"} and res["family"] == 0.10
assert sorted(x["holm_level"] for x in res["tests"]) == sorted([0.025, 0.10 / 3, 0.05, 0.10])
qa = tests["BTC Q-A"]["stats"]
assert qa["mean"] < 0 and tests["BTC Q-A"]["passed"], ("planted DVOL information passes the screen", qa)
assert qa["p_placebo"] < 0.01 and qa["p_boot"] < 0.05 and qa["p_newey_west"] < 0.05
assert not tests["ETH Q-A"]["passed"], "no information beyond the price: no pass"
assert tests["ETH Q-A"]["stats"]["p_t"] > 0.10 and tests["ETH Q-A"]["p"] > 0.10   # (its placebo can be small:
# the price uses the same day-specific DVOL, so shuffling it hurts the model; the t reading carries the null)
assert "BTC Q-A" in res["passed"] and "ETH Q-A" not in res["passed"]
for x in res["tests"]:
    st = x["stats"]
    if x["kind"] == "Q-M" and "not_testable" not in st:
        assert 0 < st["p_placebo"] <= 1 and st["filled"] > 0 and "k+3" in st["delayed_fills"]
assert X.score(None, score_data, INSP, model)[0] is None, "scored once"
assert os.path.exists(X.RESULT[:-5] + ".md")
info = res["assets"]["BTC"]
assert info["s_k_check"]["compared"] > 0 and info["s_k_check"]["equal"] == info["s_k_check"]["compared"]
assert set(info["controls"]) >= {"dvol_fitted_m", "dvol_m_1", "constant_dvol", "realized_sd", "plan15_rw_as_is"}

# Q-A placebo: a DVOL that never changes carries no day-specific information, so every derangement ties: p = 1
flat = {t: 60.0 for t in worlds["ETH"][1].dv}
rows_f = X.qa_rows(X.make_rows(worlds["ETH"][1].days, worlds["ETH"][1].cb, flat))
per_s = P.days_of(X.SCORE1[0], X.SCORE1[1])
bd = {}
for r in rows_f:
    bd.setdefault(r["day"], []).append(X.qa_value(r, 1.3))
real = sum(sum(v) / len(v) for v in bd.values()) / len(bd)
assert X.qa_placebo_p(rows_f, 1.3, flat, per_s, real, draws=200) == 1.0

# side-flip placebo (plan18's): a rule that always picks the winner beats every flip
fs = [dict(day=per_s[i % 20], ticker="w%d" % i, profit=0.4, flip=-0.6) for i in range(200)]
assert Q.placebo_p(fs, 0.4, 500, 22) == 1.0 / 501

# ---------- 9. stage 2 ----------
before = ts(2027, 3, 1, 23)
assert X.score2(now=before)[0] is None and "2027-03-02" in X.score2(now=before)[1]
assert X.download2(now=before)[0] is False
assert X.stage1_passes() == res["passed"]
# windows needing 2026 data drop out
assert X.drop2(dict(open=X.CUT2 + 3600)) and not X.drop2(dict(open=X.CUT2 + 4500))

# the stage 2 download never asks for or keeps anything before 2027
calls[:] = []
recs = [dict(ticker=X.ticker_of("BTC", c), close_time=datetime.fromtimestamp(c, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             open_time=datetime.fromtimestamp(c - 900, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             result="yes", strike_type="greater_or_equal", floor_strike=1.0)
        for c in range(X.CUT2 + 900, X.CUT2 + 86400 + 1, 900)]


def fake_k2(path, params=None):
    calls.append(("k", path, dict(params or {})))
    if path in ("/markets", "/historical/markets"):
        return {"markets": recs if path == "/markets" else []}
    if path.endswith("/candlesticks"):
        o = int(params["start_ts"]) + 60
        return {"candlesticks": [dict(end_period_ts=o + 60 * m, yes_bid=dict(close_dollars="0.45"),
                                      yes_ask=dict(close_dollars="0.47"), volume_fp="2") for m in range(0, 16)]}
    if path.endswith("trades"):
        return {"trades": []}
    if path.startswith("/series/"):
        return {"series": dict(fee_type="quadratic", fee_multiplier=1.0)}
    raise AssertionError(path)


P.http_coinbase, P.http_kalshi = fake_cb, fake_k2
with X.Guard(2):
    ml = X.market_list2("BTC")
    day1 = X.build_day2("BTC", date(2027, 1, 1), [m for m in ml.values() if P.window_day(m["close"]) == date(2027, 1, 1)])
assert day1["dropped_before_2027"] == 5 and len(day1["windows"]) == 90, (day1["dropped_before_2027"], len(day1["windows"]))
assert all(w["open"] >= X.CUT2 + 3660 for w in day1["windows"])
assert all(P.spot_close(w, 13) is not None and P.spot_close(w, 0) is not None for w in day1["windows"])
for c in calls:
    if c[0] == "cb":
        assert P.ts_of(c[1]["start"]) >= X.CUT2
    else:
        q = c[2]
        if c[1] == "/historical/markets":   # the archive: explicit 2027 tickers only, never a time filter
            assert set(q) <= {"tickers", "limit", "cursor"} and all(t in X.ALLOWED2 for t in q["tickers"].split(","))
            continue
        lo = q.get("min_close_ts") or q.get("start_ts") or q.get("min_ts")
        assert lo is not None and int(lo) >= X.CUT2, c
with X.Guard(2):
    expect_stop(P.http_kalshi, "/historical/markets", {"series_ticker": "KXBTC15M"})   # no lower bound
    expect_stop(P.http_coinbase, "/products/BTC-USD/candles", {"start": "2026-12-31T23:58:00Z", "end": "2027-01-01T00:10:00Z"})
    expect_stop(P.http_kalshi, "/portfolio/orders", {})
P.http_kalshi = lambda path, params=None: {"markets": [dict(close_time="2026-12-31T23:45:00Z", open_time="2026-12-31T23:30:00Z")]}
with X.Guard(2):
    expect_stop(X.market_list2, "BTC")   # a 2026 record in the answer stops the run
P.http_kalshi = lambda path, params=None: {"candlesticks": [dict(end_period_ts=X.CUT2)]}
with X.Guard(2):
    expect_stop(P.fetch_candles, dict(open=X.CUT2 + 3660 + 240, close=X.CUT2 + 4800 + 240, hist=True, ticker="X"))

# the archive ignores time filters (probe18): it is asked only by explicit 2027 tickers, never unbounded
n_t, bad_t = X.ticker_format_problems()
assert n_t > 4000 and bad_t == 0, "ticker_of matches every saved Sep-Oct ticker"
assert X.ticker_of("BTC", X.CUT2 + 900) == "KXBTC15M-26DEC311915-15"   # 2027-01-01 00:15 UTC, US Eastern standard time
X.STAGE2 = (date(2027, 1, 1), date(2027, 1, 2))
half = [r for i, r in enumerate(recs) if i % 2 == 0]
arch_calls = []


def k_archive(honest):
    def f(path, params=None):
        q = dict(params or {})
        if path == "/markets":
            return {"markets": half}
        if path == "/historical/markets":
            arch_calls.append(q)
            if not honest:   # ignores every filter: a page of 2026 records
                return {"markets": [dict(ticker="KXBTC15M-26OCT142000-00", close_time="2026-10-15T00:00:00Z",
                                         open_time="2026-10-14T23:45:00Z", result="yes")]}
            want = set(q["tickers"].split(","))
            return {"markets": [r for r in recs if r["ticker"] in want]}
        raise AssertionError(path)
    return f


P.http_kalshi = k_archive(False)
with X.Guard(2):
    expect_stop(X.market_list2, "BTC")
    expect_stop(P.http_kalshi, "/historical/markets", {"series_ticker": "KXBTC15M", "min_close_ts": X.CUT2 + 900})
    expect_stop(P.http_kalshi, "/historical/markets", {"tickers": "KXBTC15M-26OCT142000-00"})
P.http_kalshi = k_archive(True)
arch_calls[:] = []
with X.Guard(2):
    ml2 = X.market_list2("BTC")
assert arch_calls and all(set(q) <= {"tickers", "limit", "cursor"} and q.get("tickers") for q in arch_calls)
assert all(t in X.ALLOWED2 for q in arch_calls for t in q["tickers"].split(","))
assert len(ml2) == len([r for r in recs if P.ts_of(r["close_time"]) < X.CUT2 + 2 * 86400])
assert any(m["hist"] for m in ml2.values()) and any(not m["hist"] for m in ml2.values())
bad_live = [dict(r, ticker="KXBTC15M-X%d" % i) for i, r in enumerate(half)]
P.http_kalshi = lambda path, params=None: {"markets": bad_live} if path == "/markets" else {"markets": []}
with X.Guard(2):
    expect_stop(X.market_list2, "BTC")   # a ticker format that differs from ticker_of: no archive request
P.http_kalshi = fake_k2

# transport hardening: client hosts, Coinbase path, no-redirect opener restored
import urllib.request
before_opener = getattr(urllib.request, "_opener", None)
with X.Guard(2):
    assert urllib.request._opener is not before_opener
    expect_stop(P.http_coinbase, "/products/SOL-USD/candles", {"start": "2027-01-02T00:00:00Z", "end": "2027-01-02T01:00:00Z"})
assert getattr(urllib.request, "_opener", None) is before_opener
saved_client = P._CLIENTS.get("kalshi")
P._CLIENTS["kalshi"] = P.UrllibClient("https://evil.example/trade-api/v2")
expect_stop(X.Guard(2).__enter__)
if saved_client is None:
    del P._CLIENTS["kalshi"]
else:
    P._CLIENTS["kalshi"] = saved_client

# stage 2 score on synthetic Jan windows (BTC Q-A only, the stage 1 pass)
X.STAGE2 = (date(2027, 1, 1), date(2027, 1, 24))
w2 = World(X.STAGE2[0], X.STAGE2[1], 31, True, lead_hours=0, keep=X.KEEP2)
days2 = {}
for d, o in w2.days.items():
    keep = [w for w in o["windows"] if not X.drop2(w)]
    days2[d] = dict(o, windows=keep, dropped_before_2027=len(o["windows"]) - len(keep))
dv2 = w2.dvol(X.CUT2, 10 ** 12)
after = ts(2027, 3, 3)
r2, v2 = X.score2(os.path.join(OUT, "s2.json"), {"BTC": (days2, dv2), "ETH": ({}, {})}, INSP, model,
                  passes=["BTC Q-A"], now=after, terms=[])
assert r2 and [x["name"] for x in r2["tests"]] == ["BTC Q-A"] and r2["family"] == 0.025, v2
assert r2["tests"][0]["stats"]["t_cut"] >= 2.0 and r2["tests"][0]["holm_level"] == 0.025
assert X.score2(os.path.join(OUT, "s2.json"), {"BTC": (days2, dv2)}, INSP, model, passes=["BTC Q-A"], now=after,
                terms=[])[0] is None, "stage 2 scored once"
bad2 = dict(dv2)
bad2[X.CUT2 - 3600] = 50.0
expect_stop(X.score2, os.path.join(OUT, "s2b.json"), {"BTC": (days2, bad2)}, INSP, model, passes=["BTC Q-A"],
            now=after, terms=[])
rt, vt = X.score2(os.path.join(OUT, "s2t.json"), {"BTC": (days2, dv2)}, INSP, model, passes=["BTC Q-A"], now=after,
                  terms=["BTC"])
assert rt and "not confirmed" in vt and "terms" in vt
assert X.score2(os.path.join(OUT, "s2n.json"), {}, INSP, model, passes=[], now=after)[0] is None
# from files: incomplete -> wait until Apr 30, then "not confirmed"
assert X.score2(now=ts(2027, 4, 1))[0] is None and "waiting" in X.score2(now=ts(2027, 4, 1))[1]
rn, vn = X.score2(now=ts(2027, 5, 1))
assert rn and vn.startswith("not confirmed") and os.path.exists(X.RESULT2)
assert X.score2(now=ts(2027, 5, 2))[0] is None, "once"

assert "PLAN22" in X.status()
print("test_plan22: all checks passed")
