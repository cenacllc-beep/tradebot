"""PLAN27 (research/PLAN27.md): AI price forecasters (TimesFM 2.5, Chronos-2, Kronos-small) on Kalshi's 15-minute
Bitcoin and Ether windows of Sep-Oct 2026: follow (F), bet against (A) and bet against the long shot (AL).

    python research/plan27.py freeze
    python research/plan27.py forecast --tool timesfm|chronos|kronos [--budget-minutes N]   (that tool's environment)
    python research/plan27.py score | status
Research and paper only: read-only GETs (Coinbase's public one-minute candles, kept in memory only, never written),
never an order endpoint, never paper.db or live.db. Only the forecasts (one probability per window) are stored."""
import argparse, json, math, os, random, sys, time
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan15 as P15   # noqa: E402  (frozen: day files, Coinbase client, fee, phi, spot check)
import plan20 as P20   # noqa: E402  (frozen: clustered SE, Poisson-binomial bound)
from tbcommon import jsonio   # noqa: E402

PLAN = "research/PLAN27.md"
PERIOD = (date(2026, 9, 1), date(2026, 10, 31))
ASSETS = ("BTC", "ETH")
TOOLS = ("timesfm", "chronos", "kronos")
RULES = ("F", "A", "AL")
K, H, CTX = 5, 10, 512
MARGIN, LONG_SHOT = 0.02, 0.25
CHR_LEVELS = [0.01, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99]
TFM_LEVELS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
KRONOS_SAMPLES = 10
FAMILY = 0.025
BOOT_BLOCK, BOOT_DRAWS, SEED = 2, 50000, 27
PLACEBO_DRAWS, PLACEBO_SEED, BAND = 20000, 127, 0.05
BASELINE_FROM = 0.75
MIN_TRADES, MIN_DAYS = 200, 20
AGREE_MIN = 0.97
RESULTS = os.path.join(HERE, "results")
FC = os.path.join(RESULTS, "plan27", "forecasts")
CODE = ("research/plan27.py", "research/plan15.py", "research/plan20.py", "research/plan7.py", "tbcommon/jsonio.py")
MODELS = {"timesfm": ("google/timesfm-2.5-200m-pytorch", "1d952420fba87f3c6dee4f240de0f1a0fbc790e3"),
          "chronos": ("amazon/chronos-2", "29ec3766d36d6f73f0696f85560a422f50e8498c"),
          "kronos": ("NeoQuasar/Kronos-small", "901c26c1332695a2a8f243eb2f37243a37bea320"),
          "kronos_tokenizer": ("NeoQuasar/Kronos-Tokenizer-base", "0e0117387f39004a9016484a186a908917e22426")}


def _r(name):
    return os.path.join(RESULTS, name)


def identity_path():
    return _r("plan27_identity.json")


def result_paths():
    return _r("plan27_result.json"), _r("plan27_result.md")


def fc_path(tool, asset, d):
    return os.path.join(FC, tool, asset, "%s.json" % d.isoformat())


# ---------- identity (section 8) ----------
def identity_now(root=ROOT):
    return {f: P15.file_hash(os.path.join(root, *f.split("/"))) for f in (PLAN,) + CODE}


def identity_problems(root=ROOT, path=None):
    rec, ok = P15._read_json(path or identity_path())
    if not ok or not isinstance(rec, dict) or not isinstance(rec.get("identity"), dict):
        return ["no identity record (run freeze first)" if ok and rec is None else "identity record damaged"]
    now = identity_now(root)
    return sorted(k for k, v in rec["identity"].items() if now.get(k) != v)


def freeze(root=ROOT, path=None):
    path = path or identity_path()
    if os.path.exists(path):
        return None, "already frozen (%s); stored once" % path
    rec = dict(plan=PLAN, identity=identity_now(root), models=MODELS, frozen=datetime.now(timezone.utc).isoformat())
    if any(v is None for v in rec["identity"].values()):
        return None, "a frozen file could not be read"
    jsonio.save(path, rec)
    return rec, "frozen: %s" % path


# ---------- quantiles to a probability (section 2) ----------
def prob_from_quantiles(levels, values, x):
    """(P(value >= x), inside): linear interpolation of the quantile function. Beyond the end levels the tool cannot say
    how far into the tail x is: inside is False and p is the end level's tail (used for accuracy only, never a signal)."""
    pts = sorted(zip(values, levels))
    if x < pts[0][0]:
        return 1.0 - pts[0][1], False
    if x > pts[-1][0]:
        return 1.0 - pts[-1][1], False
    for (v0, l0), (v1, l1) in zip(pts, pts[1:]):
        if v0 <= x <= v1:
            lv = l0 if v1 == v0 else l0 + (l1 - l0) * (x - v0) / (v1 - v0)
            return 1.0 - lv, True
    return None, False


def kronos_prob(m, s0, sigma):
    """p = Phi(ln(m / S0) / (sigma x sqrt(h - 0.5))) (section 2)."""
    if not (m and s0 and sigma) or m <= 0 or s0 <= 0 or sigma <= 0:
        return None
    return P15.phi(math.log(m / s0) / (sigma * math.sqrt(H - 0.5)))


# ---------- context (section 1-2; candles in memory only) ----------
def fetch_spot_v(asset, start_end, stop_end):
    """As PLAN15's fetch_spot, keeping the volume: {end of minute: [open, high, low, close, volume]}, in memory only."""
    out = {}
    s = int(start_end) - 60
    last_start = int(stop_end) - 60
    while s <= last_start:
        e = min(s + (P15.COINBASE_MAX - 3) * 60, last_start)
        rows = P15.http_coinbase("/products/%s/candles" % P15.SPOT[asset], dict(
            granularity=60, start=datetime.fromtimestamp(s - 60, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            end=datetime.fromtimestamp(e + 60, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")))
        if not isinstance(rows, list):
            raise RuntimeError("Coinbase answered without a candle list")
        for row in rows:
            if isinstance(row, list) and len(row) >= 6 and s <= int(row[0]) <= e:
                t, v = P15.coinbase_ohlc(row)
                out[t] = v + [float(row[5])]
        s = e + 60
    return out


def contexts(asset, windows, spot):
    """{ticker: (closes, ohlc rows, s0, sigma)} for windows with all 512 one-minute candles ending at minute k."""
    out, short = {}, 0
    for w in windows:
        end = int(w["open"]) + 60 * K
        rows = [spot.get(end - 60 * i) for i in range(CTX - 1, -1, -1)]
        if any(r is None for r in rows):
            short += 1
            continue
        out[w["ticker"]] = ([r[3] for r in rows], rows, P15.reference(w, True), (w.get("spot") or {}).get("sigma"))
    return out, short


class Forecaster(object):
    """One tool, loaded once at its pinned revision (section 2)."""

    def __init__(self, tool):
        self.tool = tool
        repo, rev = MODELS[tool]
        if tool == "timesfm":
            import timesfm
            self.m = timesfm.TimesFM_2p5_200M_torch.from_pretrained(repo, revision=rev)
            self.m.compile(timesfm.ForecastConfig(max_context=CTX, max_horizon=128, normalize_inputs=True,
                                                  use_continuous_quantile_head=True, fix_quantile_crossing=True))
        elif tool == "chronos":
            import torch
            from chronos import BaseChronosPipeline
            self.torch = torch
            self.m = BaseChronosPipeline.from_pretrained(repo, revision=rev, device_map="cpu", torch_dtype=torch.float32)
        else:
            sys.path.insert(0, os.environ.get("KRONOS_DIR", "kronos_src"))
            import pandas as pd
            from model import Kronos, KronosTokenizer, KronosPredictor
            trepo, trev = MODELS["kronos_tokenizer"]
            tok = KronosTokenizer.from_pretrained(trepo, revision=trev)
            km = Kronos.from_pretrained(repo, revision=rev)
            self.pd = pd
            self.m = KronosPredictor(km, tok, device="cpu", max_context=CTX)

    def probs(self, items, end_ts):
        """{ticker: p} for items {ticker: (closes, rows, s0, sigma)}; end_ts {ticker: end of minute k}."""
        keys = sorted(items)
        out = {}
        if not keys:
            return out
        if self.tool == "timesfm":
            import numpy as np
            _, q = self.m.forecast(horizon=H, inputs=[np.array(items[t][0]) for t in keys])
            for i, t in enumerate(keys):
                out[t] = prob_from_quantiles(TFM_LEVELS, [float(v) for v in q[i, H - 1, 1:10]], items[t][2])
        elif self.tool == "chronos":
            qs, _ = self.m.predict_quantiles([self.torch.tensor(items[t][0], dtype=self.torch.float32) for t in keys],
                                             prediction_length=H, quantile_levels=CHR_LEVELS)
            for i, t in enumerate(keys):
                out[t] = prob_from_quantiles(CHR_LEVELS, qs[i][0, H - 1, :].tolist(), items[t][2])
        else:
            pd = self.pd
            for t in keys:
                closes, rows, s0, sigma = items[t]
                e = end_ts[t]
                x_ts = pd.Series(pd.to_datetime([e - 60 * (CTX - 1 - i) for i in range(CTX)], unit="s", utc=True))
                y_ts = pd.Series(pd.to_datetime([e + 60 * (i + 1) for i in range(H)], unit="s", utc=True))
                df = pd.DataFrame(rows, columns=["open", "high", "low", "close", "volume"])
                seed_window(t)   # the same p on a rerun (section 2)
                pr = self.m.predict(df=df, x_timestamp=x_ts, y_timestamp=y_ts, pred_len=H, T=1.0, top_p=0.9,
                                    sample_count=KRONOS_SAMPLES, verbose=False)
                out[t] = (kronos_prob(float(pr["close"].iloc[-1]), s0, sigma), True)
        return out


def seed_window(ticker):
    import hashlib
    import numpy as np
    import torch
    s = int(hashlib.sha256(ticker.encode("utf-8")).hexdigest()[:8], 16)
    random.seed(s)
    np.random.seed(s)
    torch.manual_seed(s)


def forecast(tool, budget_minutes=None, root=ROOT, log=print):
    bad = identity_problems(root)
    if bad:
        return False, "not frozen or changed (%s); no forecast" % ", ".join(bad)
    start = time.time()
    fc = None
    done = waiting = 0
    for asset in ASSETS:
        for d in P15.days_of(*PERIOD):
            path = fc_path(tool, asset, d)
            if os.path.exists(path):
                continue
            if budget_minutes is not None and time.time() - start > 60 * budget_minutes:
                waiting += 1
                continue
            obj, ok = P15._read_json(P15.day_path(asset, d))
            if not ok or not obj or not obj.get("complete"):
                log("PLAN27 %s %s: PLAN15 day file missing" % (asset, d))
                waiting += 1
                continue
            ws = [w for w in obj["windows"] if w.get("strike") is not None]
            if not ws:
                jsonio.save(path, dict(asset=asset, day=str(d), p={}, short=0))
                continue
            lo = min(int(w["open"]) for w in ws) + 60 * K - 60 * (CTX - 1)
            hi = max(int(w["open"]) for w in ws) + 60 * K
            spot = fetch_spot_v(asset, lo, hi)   # in memory only (PLAN15 section 2)
            items, short = contexts(asset, ws, spot)
            fc = fc or Forecaster(tool)
            ps = fc.probs(items, {w["ticker"]: int(w["open"]) + 60 * K for w in ws})
            jsonio.save(path, dict(asset=asset, day=str(d), tool=tool,
                                   p={t: (None if v[0] is None else round(v[0], 6)) for t, v in ps.items()},
                                   inside={t: bool(v[1]) for t, v in ps.items()}, short=short))
            done += 1
            log("PLAN27 %s %s %s: %d forecasts, %d without full context" % (tool, asset, d, len(ps), short))
    return True, "forecast %s: %d days this run, %d waiting" % (tool, done, waiting)


# ---------- rules and the statistic (sections 3-4) ----------
def quote_k(w):
    """(yes bid, yes ask) of the candle ending at minute k exactly (no carry-forward), or None."""
    c = (w.get("c") or {}).get(str(K))
    return (c[0], c[1]) if c else None


def signal(p, q, mult):
    """(follow side, follow ask, edge) at minute k when the follow side's edge >= fee + 2c; else None."""
    if p is None or q is None or q[0] is None or q[1] is None or not (0 < q[0] < q[1] < 1):
        return None
    a_yes, a_no = q[1], 1.0 - q[0]
    e_yes, e_no = p - a_yes, (1.0 - p) - a_no
    side, ask, edge = ("yes", a_yes, e_yes) if e_yes >= e_no else ("no", a_no, e_no)
    if edge < P15.fee(ask, mult) + MARGIN - 1e-12:
        return None
    return side, ask, edge


def fill_price(w, side):
    """The side's ask at the close of minute k + 1 (no carry-forward); None when missing, $1, or not 0 < bid < ask."""
    c = (w.get("c") or {}).get(str(K + 1))
    if not c or c[0] is None or c[1] is None or not (0 < c[0] < c[1] < 1):
        return None
    return c[1] if side == "yes" else 1.0 - c[0]


def trades_for(w, p, mult):
    """{rule: trade row} for one window (section 3)."""
    if w.get("result") not in ("yes", "no"):
        return {}
    s = signal(p, quote_k(w), mult)
    if s is None:
        return {}
    side, ask, _ = s
    other = "no" if side == "yes" else "yes"
    y = 1 if w.get("result") == "yes" else 0
    out = {}
    for rule, sd in (("F", side), ("A", other), ("AL", other if ask < LONG_SHOT else None)):
        if sd is None:
            continue
        price = fill_price(w, sd)
        if price is None:
            continue
        f = P15.fee(price, mult)
        win = y if sd == "yes" else 1 - y
        out[rule] = dict(side=sd, price=price, fee=f, win=win, profit=round(win - price - f, 6), breakeven=price + f)
    return out


def boot_lower(rows, level, days, draws=BOOT_DRAWS, seed=SEED):
    """Quantile (ceil(level x draws)-th smallest) of the mean over 2-day blocks of consecutive period days."""
    if not rows or len(days) < BOOT_BLOCK:
        return None
    by = {d: [r["profit"] for r in rows if r["day"] == d] for d in days}
    blocks = [days[i:i + BOOT_BLOCK] for i in range(len(days) - BOOT_BLOCK + 1)]
    rng = random.Random(seed)
    need = int(math.ceil(len(days) / float(BOOT_BLOCK)))
    ms = []
    for _ in range(draws):
        s = n = 0
        for _ in range(need):
            for d in rng.choice(blocks):
                s += sum(by[d])
                n += len(by[d])
        ms.append(s / n if n else 0.0)
    ms.sort()
    return ms[max(0, min(len(ms) - 1, int(math.ceil(level * len(ms))) - 1))]


def band_of(price):
    return int(math.floor(price / BAND + 1e-9))


def pool_of(ws):
    """Every window-side that could be bought at minute k + 1 (section 4's placebo pool): {(day, band): [profit]} and
    {band: [profit]}."""
    by_day, by_band = {}, {}
    for d, w, mult in ws:
        if w.get("result") not in ("yes", "no"):
            continue
        y = 1 if w["result"] == "yes" else 0
        for sd in ("yes", "no"):
            price = fill_price(w, sd)
            if price is None:
                continue
            f = P15.fee(price, mult)
            pr = (y if sd == "yes" else 1 - y) - price - f
            by_day.setdefault((str(d), band_of(price)), []).append(pr)
            by_band.setdefault(band_of(price), []).append(pr)
    return by_day, by_band


def placebo_p(rows, pool, draws=PLACEBO_DRAWS, seed=PLACEBO_SEED):
    """(k + 1) / (N + 1): share of draws where random window-sides of the same price band (same day when possible) do
    at least as well as the test's trades."""
    if not rows:
        return None
    by_day, by_band = pool
    cells = [by_day.get((r["day"], band_of(r["price"]))) or by_band.get(band_of(r["price"])) or [] for r in rows]
    if any(not c for c in cells):
        return None
    real = sum(r["profit"] for r in rows) / len(rows)
    rng = random.Random(seed)
    k = 0
    for _ in range(draws):
        if sum(rng.choice(c) for c in cells) / len(cells) >= real - 1e-12:
            k += 1
    return (k + 1.0) / (draws + 1.0)


def without_best_day(rows):
    by = {}
    for r in rows:
        by.setdefault(r["day"], []).append(r["profit"])
    if len(by) < 2:
        return None
    best = max(by, key=lambda d: sum(by[d]))
    rest = [v for d, vs in by.items() if d != best for v in vs]
    return sum(rest) / len(rest) if rest else None


def test_stats(rows):
    mean, se, D = P20.clustered(rows, "profit")
    t = (mean / se) if (mean is not None and se) else None
    p = None if t is None else (P15.P7.t_upper(t, D - 1) if t >= 0 else 1.0 - P15.P7.t_upper(-t, D - 1))
    ci = None
    if mean is not None and se and D >= 2:
        q = P15.P7.t_quantile(0.025, D - 1)
        ci = [mean - q * se, mean + q * se]
    return dict(trades=len(rows), days=D, mean=mean, se=se, t=t, p=p, won=sum(r["win"] for r in rows), ci95=ci)


def verdicts(tests, days):
    """Holm over every test at FAMILY (section 4), ranked by p; floors and the three extra conditions."""
    def rank_p(k):   # an untestable test takes p = 1 and ranks last (section 4)
        s = tests[k]
        if s["trades"] < MIN_TRADES or s["days"] < MIN_DAYS or s["p"] is None:
            return 1.0
        return s["p"]
    order = sorted(tests, key=lambda k: (rank_p(k), k))
    out, still = {}, True
    for i, k in enumerate(order):
        level = FAMILY / (len(order) - i)
        s, rows = tests[k], tests[k]["_rows"]
        if s["trades"] < MIN_TRADES or s["days"] < MIN_DAYS:
            out[k] = "not testable (%s)" % (s.get("not_testable") or "fewer than %d trades or %d days" % (MIN_TRADES, MIN_DAYS))
            still = False
            continue
        lo = boot_lower(rows, level, days)
        pb = P20.pb_tail(rows, key="breakeven")
        nb = without_best_day(rows)
        pl = placebo_p(rows, tests[k]["_pool"])
        s.update(boot_low=lo, poisson_binomial_p=pb, mean_without_best_day=nb, placebo_p=pl, holm_level=level)
        ok = (still and s["p"] is not None and s["p"] <= level and lo is not None and lo > 0
              and pb <= level and nb is not None and nb > 0 and pl is not None and pl <= level)
        out[k] = "edge shown" if ok else "no edge shown"
        still = still and ok
    return out


def accuracy(points):
    """points [(day, p, mid, y)]: Brier and log-loss differences (tool minus mid), each as a mean of day means with a
    clustered 95% interval, and calibration by tenth of p (section 4; descriptive)."""
    if not points:
        return dict(windows=0)
    cl = lambda v: min(1 - 1e-3, max(1e-3, v))   # noqa: E731
    out = dict(windows=len(points))
    for name, f in (("brier", lambda p, y: (p - y) ** 2), ("log_loss", lambda p, y: -math.log(cl(p) if y else 1 - cl(p)))):
        by = {}
        for d, p, mid, y in points:
            by.setdefault(d, []).append(f(p, y) - f(mid, y))
        dm = [sum(v) / len(v) for v in by.values()]
        m = sum(dm) / len(dm)
        se = (sum((x - m) ** 2 for x in dm) / (len(dm) - 1)) ** 0.5 / len(dm) ** 0.5 if len(dm) > 1 else None
        q = P15.P7.t_quantile(0.025, len(dm) - 1) if len(dm) > 1 else None
        out[name + "_tool_minus_mid"] = round(m, 6)
        out[name + "_ci95"] = [round(m - q * se, 6), round(m + q * se, 6)] if se else None
    cal = {}
    for d, p, mid, y in points:
        cal.setdefault(min(9, int(p * 10)), []).append((p, y))
    out["calibration"] = {str(b / 10.0): dict(n=len(v), mean_p=round(sum(a for a, _ in v) / len(v), 4),
                                              observed=round(sum(b_ for _, b_ in v) / len(v), 4)) for b, v in sorted(cal.items())}
    return out


def score(root=ROOT):
    jp, mp = result_paths()
    if os.path.exists(jp):
        return None, "already scored (%s); scored once" % jp
    bad = identity_problems(root)
    if bad:
        return None, "not frozen or changed (%s); not scored" % ", ".join(bad)
    days = [str(d) for d in P15.days_of(*PERIOD)]
    tests, acc, notes = {}, {}, {}
    for asset in ASSETS:
        objs = {}
        for d in P15.days_of(*PERIOD):
            obj, ok = P15._read_json(P15.day_path(asset, d))
            if not ok or not obj:
                return None, "PLAN15 day file %s %s missing" % (asset, d)
            objs[d] = obj
        ws = [(d, w, obj.get("fee_multiplier") or 1.0) for d, obj in objs.items() for w in obj["windows"]]
        agree = [P15.spot_up(w, True) == (w.get("result") == "yes") for _, w, _ in ws if P15.spot_up(w, True) is not None]
        rate = sum(agree) / float(len(agree)) if agree else 0.0
        notes[asset] = dict(windows=len(ws), spot_agreement=round(rate, 4))
        pool = pool_of(ws)
        base = []
        for d, w, mult in ws:
            if w.get("result") not in ("yes", "no"):
                continue
            for sd in ("yes", "no"):
                price = fill_price(w, sd)
                if price is not None and price > BASELINE_FROM:
                    y = 1 if w["result"] == "yes" else 0
                    base.append(dict(day=str(d), profit=(y if sd == "yes" else 1 - y) - price - P15.fee(price, mult),
                                     win=(y if sd == "yes" else 1 - y)))
        notes[asset]["baseline_over_75c"] = test_stats(base)
        rw = []   # PLAN15's random walk, the reference row (section 4)
        for d, w, mult in ws:
            mid, s5, sig = P15.mid_of(quote_k(w)), P15.spot_close(w, K), (w.get("spot") or {}).get("sigma")
            s0 = P15.reference(w, True)
            if mid is not None and s5 and s0 and sig and w.get("result") in ("yes", "no"):
                rw.append((str(d), P15.rw_prob(s5, s0, sig, K), mid, 1.0 if w["result"] == "yes" else 0.0))
        notes[asset]["random_walk_accuracy"] = accuracy(rw)
        for tool in TOOLS:
            ps, inside, missing, short, outside = {}, {}, 0, 0, 0
            for d in P15.days_of(*PERIOD):
                f, ok = P15._read_json(fc_path(tool, asset, d))
                if not ok or f is None:
                    missing += 1
                    continue
                ps.update(f.get("p") or {})
                inside.update(f.get("inside") or {})
                short += int(f.get("short") or 0)
            rows = {r: [] for r in RULES}
            points, signals = [], 0
            for d, w, mult in ws:
                p = ps.get(w["ticker"])
                if p is None or missing:
                    continue
                q = quote_k(w)
                mid = P15.mid_of(q)
                if mid is not None and w.get("result") in ("yes", "no"):
                    points.append((str(d), p, mid, 1.0 if w["result"] == "yes" else 0.0))
                if not inside.get(w["ticker"], True):
                    outside += 1
                    continue   # S0 beyond the outermost quantiles: no signal (section 2)
                if w.get("result") in ("yes", "no") and signal(p, quote_k(w), mult):
                    signals += 1
                for rule, tr in trades_for(w, p, mult).items():
                    rows[rule].append(dict(tr, day=str(d)))
            acc["%s %s" % (tool, asset)] = dict(accuracy(points), days_missing=missing, short_context=short,
                                                s0_outside_quantiles=outside, signals=signals,
                                                trades={r: len(rows[r]) for r in RULES})
            for rule in RULES:
                st = test_stats(rows[rule])
                if rate < AGREE_MIN:
                    st["not_testable"] = "spot agreement %.3f under %.2f" % (rate, AGREE_MIN)
                    st["trades"] = 0
                if missing:
                    st["not_testable"] = "%d forecast days missing (section 2: never scored on part of the data)" % missing
                    st["trades"] = 0
                tests["%s %s %s" % (tool, rule, asset)] = dict(st, _rows=rows[rule], _pool=pool)
    v = verdicts(tests, days)
    res = dict(plan=PLAN, scored=datetime.now(timezone.utc).isoformat(), verdicts=v, accuracy=acc, assets=notes,
               tests={k: {a: b for a, b in s.items() if not a.startswith("_")} for k, s in tests.items()})
    jsonio.save(jp, res)
    with open(mp, "w", encoding="utf-8") as f:
        f.write(markdown(res))
    return res, "scored: %d tests, %d edge shown" % (len(v), sum(1 for x in v.values() if x == "edge shown"))


def markdown(res):
    out = ["# PLAN27 result (scored once)", "", "Research and paper only (research/PLAN27.md). BTC and ETH 15-minute windows,"
           " Sep 1 - Oct 31, 2026; decision at minute 5, one contract per signal, after Kalshi's fee.", "",
           "| Test | Verdict | Trades | Won | Profit per contract | SE | t | p | Days |", "|---|---|---|---|---|---|---|---|---|"]
    for k in sorted(res["tests"]):
        s = res["tests"][k]
        f = lambda v, fmt="%+.4f": "-" if v is None else fmt % v   # noqa: E731
        out.append("| %s | %s | %d | %d | %s | %s | %s | %s | %d |" % (k, res["verdicts"][k], s["trades"], s["won"], f(s["mean"]),
                                                                    f(s["se"], "%.4f"), f(s["t"], "%.2f"), f(s["p"], "%.4f"), s["days"]))
    out += ["", "Accuracy against Kalshi's mid at minute 5 (Brier, tool minus mid; below zero = the tool predicted better):", ""]
    out += ["- %s: Brier %s (95%% %s), log loss %s (95%% %s), %d windows, %s signals" % (
        k, v.get("brier_tool_minus_mid"), v.get("brier_ci95"), v.get("log_loss_tool_minus_mid"), v.get("log_loss_ci95"),
        v.get("windows", 0), v.get("signals")) for k, v in sorted(res["accuracy"].items())]
    out += ["- random walk %s: Brier %s (95%% %s)" % (a, (n.get("random_walk_accuracy") or {}).get("brier_tool_minus_mid"),
                                                     (n.get("random_walk_accuracy") or {}).get("brier_ci95"))
            for a, n in sorted(res["assets"].items())]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["freeze", "forecast", "score", "status"])
    ap.add_argument("--tool", choices=TOOLS)
    ap.add_argument("--budget-minutes", type=float)
    a = ap.parse_args(argv)
    if a.stage == "freeze":
        r, msg = freeze()
    elif a.stage == "forecast":
        if not a.tool:
            print("PLAN27: --tool is required")
            return 2
        r, msg = forecast(a.tool, a.budget_minutes)
    elif a.stage == "score":
        r, msg = score()
    else:
        have = {t: sum(1 for x in ASSETS for d in P15.days_of(*PERIOD) if os.path.exists(fc_path(t, x, d))) for t in TOOLS}
        r, msg = True, "identity problems: %s; forecast days saved %s of %d each" % (
            identity_problems() or "none", have, 2 * len(list(P15.days_of(*PERIOD))))
    print("PLAN27: " + msg)
    return 0 if r else 1


if __name__ == "__main__":
    sys.exit(main())
