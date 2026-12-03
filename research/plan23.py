"""PLAN23: limit-order copies of the paper rain bets (forward paper test; research and paper only).
Follows research/PLAN23.md (frozen 2026-12-02; SHA-256 in PLAN_SHA below and in CHANGELOG.md). Where this code and the
text differ, the text wins (by an amendment the user approves, before any number it affects is computed).

Read-only: trial/paper.db as committed (tbcommon.db's read-only connection; never the PC's paper.db, never live.db)
and Kalshi's public market-data GETs (tbcommon's client, User-Agent tradebot-paper-research/1.0). It never imports
live.py, never calls an order or portfolio endpoint, never places, changes or cancels an order, and writes only
research/data/plan23/ and research/results/plan23_*. It stops on a KILL file (core.kill_file, fail closed).
Python 3.8+, standard library only (plus requests through tbcommon's client on the runner).

  python research/plan23.py identity   print the code identity (nothing written)
  python research/plan23.py freeze     store research/results/plan23_identity.json once, before 2026-12-08 00:50 UTC
  python research/plan23.py sample     new bets' order time t0 (market, series fee type, order book), the 30-minute
                                       book samples, the samples at the cancel time and 60 minutes after it, then fills
  python research/plan23.py fills      trades and candles once a bet's cancel time has passed by 70 minutes; results
  python research/plan23.py next       seconds until the next due read (for the workflow's loop; at most 300)
  python research/plan23.py status     counts only (section 5: no P&L, D or fill-quality number before the score)
  python research/plan23.py score      scored once, from 2027-02-12 00:00 La Paz (backstop 2027-02-19 00:00)
  python research/plan23.py auto-score the score once it is due (every counted bet has a result, or the backstop)

Readings of the frozen text that the code had to choose (each a reading, not a change; the plan wins):
- Bets: trades with version 'v3' and a KXRAIN ticker whose market day (the date in the ticker) is 2026-12-08 ..
  2027-02-05. A bet first seen more than 30 minutes after its paper open time, or at or after its market day began
  (close_time - 24 h), is "late" and is not read at all.
- t0 = the time the first order-book answer for the bet came back. The market (close_time, status) and the series'
  fee_type are read just before it; a failed fee-type read is retried on later runs.
- The book sample "at the cancel time" is the one taken from 5 minutes before the cancel time to the cancel time itself
  (the moment the candle fallback measures: the last candle ending at or before it); the one "60 minutes after" from
  then to 5 minutes later (SAMPLE_TOL). One missed is not taken, and the mid then falls back to the candles. The
  30-minute samples are taken at the first run at or after each due time (a skipped one is recorded as missed; those
  falling in the cancel-time window are not taken).
- A failed read at t0 (market or order book) is retried on later runs until 30 minutes after the paper open time, and
  only then is the bet "failed read".
- A side whose opposite side has no bids has no ask: the taker copy is skipped and, as the live copy would not have
  bet, the bet goes to the maker-only bucket like one whose ask is above the paper price. Its maker order improves
  the best bid by 1c (no ask: the spread counts as 2c or more).
- A spread A - B under 1c (locked or crossed) places no maker order (filled 0); 1c up to under 2c joins the bid.
- An order book with no bids on either side at t0 is an "empty read" (a data reason).
- The book mid needs both sides' best bids with bid < ask; the candle mid needs 0 <= yes_bid < yes_ask <= 1 in the
  last candle ending at or before the time and within 30 minutes of it (an invalid last candle gives no mid; earlier
  candles are not searched).
- Decomposition A uses the taker's average price and fee per contract for the contracts both copies bought (A is then
  exact: D = A + B); A is never negative while the maker fee is 0, as the text says.
- The day-clustered t: the mean of D over counted bets, its standard error clustered by market day
  (G/(G-1) x sum over days of (sum of D - mean)^2 / N^2), t = mean / SE with days - 1 degrees of freedom, passing when
  t >= PLAN7's t quantile at one-sided 2.5%.
- The bootstrap resamples 3-day blocks of the day means in date order (PLAN7's pinned boot_means: 10,000 draws,
  seed 23); reported only.
- Eligible bets (the 10% rule's denominator): every bet of the market days, minus the maker-only bucket. Data reasons:
  late, a failed or empty read (market, fee type, book, trades or candles), market not open at t0, fee type with no
  maker estimate, no mid.
- "Filled orders' later price move" in the wording = the mean of the mid 60 minutes after each first fill, in the
  filled side's favour, minus the maker price (plan19.adverse), in cents. plan19.mid_at, which it uses, has no age
  limit on the candle (exploratory only; the primary mid keeps the 30-minute limit).
- The adverse-selection comparison's "unfilled" group is the bets whose maker order was placed and did not fill.
- core.fee rounds up to the cent after a float product, so in a few exact cases (e.g. 4 contracts at 50c: 7.000...1c)
  it charges 1c more than Kalshi; this slightly favours the maker copy. Noted, not changed (the plan names core.fee).
- The live-matched subgroup uses live.py's SKIP_NO_FROM as read from live.py's text at t0 (never imported; 0.50 when
  unreadable) and v3's forecast from the trade's decision row (forecast_alpha.rain.v3) when the trial has the decision
  ledger, else obs; unreadable means removed (live.py's fail-closed rule).
"""
import ast
import hashlib
import math
import os
import re
import sqlite3
import sys
import time
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from tbcommon.httpclient import KALSHI_PUBLIC, USER_AGENT   # noqa: E402
from tbcommon.parse import num, rts, market_day   # noqa: E402
from tbcommon import jsonio, db as tdb   # noqa: E402
import plan19 as P19   # noqa: E402  (pinned functions only: fills, adverse, mid_at, cpx, tprice, mils, ladder)
import plan15 as P15   # noqa: E402  (hashes and PLAN7's pinned statistics)
P7 = P15.P7

PLAN = "research/PLAN23.md"
PLAN_SHA = "9df9957f39fa69ca5816aaa3b4ff1d37f9873cf89380a00b4dc6a039fcf45e58"   # frozen 2026-12-02
LAPAZ = timezone(timedelta(hours=-4))   # America/La_Paz, UTC-4 all year
DATA = os.path.join(HERE, "data", "plan23")
OUT = os.path.join(HERE, "results")
TRIAL_DB = os.path.join(ROOT, "trial", "paper.db")
LIVE_PY = os.path.join(ROOT, "live.py")

# ---------- the plan's numbers ----------
FIRST_DAY, LAST_DAY = date(2026, 12, 8), date(2027, 2, 5)            # section 2: 60 market days
SAMPLE_FROM = datetime(2026, 12, 8, 0, 0, tzinfo=timezone.utc).timestamp()   # Dec 7 20:00 La Paz
FREEZE_BY = datetime(2026, 12, 8, 0, 50, tzinfo=timezone.utc).timestamp()    # section 8: the first order time
SCORE_FROM = datetime(2027, 2, 12, 0, 0, tzinfo=LAPAZ).timestamp()            # section 5
BACKSTOP = datetime(2027, 2, 19, 0, 0, tzinfo=LAPAZ).timestamp()
LATE = 1800             # a bet first read more than 30 minutes after its paper open time is late
EVERY = 1800            # later book samples every 30 minutes from t0 to the cancel time
AFTER = 3600            # one sample 60 minutes after the cancel time
SAMPLE_TOL = 300        # reading: the cancel-time and +60 samples count when taken within 5 minutes after their time
READ_AFTER = 4200       # trades and candles once the cancel time has passed by 70 minutes
MID_AGE = 1800          # a candle's mid counts only if it ends within 30 minutes of the time
ALPHA = 0.025
FLOOR_BETS, FLOOR_FILLED, FLOOR_DAYS = 60, 30, 15
MISSING_MAX = 0.10
BOOT_BLOCK, BOOT_DRAWS, BOOT_SEED = 3, 10000, 23
ADV_LAGS = (300, 3600)  # the mid 5 and 60 minutes after each first fill
SKIP_NO_DEFAULT = 0.50  # live.SKIP_NO_FROM on 2026-12-02 (used only when live.py's text cannot be read)
STRATEGY_RAIN = "forecast_alpha.rain.v3"
NEXT_CAP = 300

TOO_NOISY = ("Too few or too noisy to tell; this says nothing about whether limit orders help or hurt. "
             "Fill rate %s, filled orders' later price move %s.")
V_EVIDENCE = "limit-order evidence"
V_LESS = "better only by betting less"
V_NT = "NOT TESTABLE"
V_NOISY = "too few or too noisy to tell"

# ---------- code identity (sections 8 and 5b of CLAUDE.md) ----------
# Functions reused from other files, pinned by the SHA-256 of their source text (line endings normalized).
PINNED = {
    "research/plan19.py:fills": "1bb6536febd4e2ebf49132800a6ae658dc7d0476dc728a11cf251a36469904c9",
    "research/plan19.py:adverse": "c9cb9f7baacb48a8349ec739412f72343bad4ad689d2be4e79e295fb24cc6dd9",
    "research/plan19.py:mid_at": "41c1c8da9623f568253f257e035d117ab0373a18c52f448caab3ee519d22c8ef",
    "research/plan19.py:cpx": "9ffdb7c86cd7eaa2bc104be5541c1ac31c004a1a71291dffc676db02d231b4ff",
    "research/plan19.py:tprice": "63564df374f2ccdafe85b55d3dec49d32f7a876abf15b68b57489fb3b38edbf7",
    "research/plan19.py:mils": "5af4ff8f6ff2487cd139f7f9fe9e4836d70e53df42c720d8935fac6ea5c65115",
    "research/plan19.py:ladder": "3a222e7830b58a43c21a06835f187d2c62a1ee1f981e64f4b227dbd520e08b98",
    "research/plan7.py:fill_time": "17feefb3bcac3128c3a7c5297bbaadc1dca411236416956e68f189ed84848728",
    "research/plan7.py:_f": "92d7d97cf0367e3ac38bbb91a28c26d2d05947d42b805bc67bf0699456fe0b78",
    "core.py:fee": "7e4cc0905aac4dfe7ec0919957a63f9ace7c5843d0f01fd30df21295cf7adde6",
    "strategy.py:payout": "86544cac8717b0082cdf33a8eca436ae397437a9bda3aaa535d4bde16ddd21b4",
    "fees.py:maker": "1295d6830ab3679be1937e3b5df89efde96b5af33d5473c699953cf7ee206514",
    "tbcommon/parse.py:num": "1b6be62c8a5486510dc9dd9272ebd27bc83887c7205604f8ab749e6e29e5ccbc",
    "tbcommon/parse.py:rts": "e475d071e34b48d994740bb259be0cccdcdfd4137870bed39b7b7ba30b3662e4",
    "tbcommon/parse.py:market_day": "824d196f293c70f749b508e0392a237727f740913382541b6dc8336e8ef7571c",
    "core.py:kill_file": "187af09a927dd5793be5c743f383839756e0f4bd2a69d830e72ae23ebbd5aec3",
}
FROZEN_FILES = ("research/PLAN23.md", "research/plan23.py")


def identity_path():
    return os.path.join(OUT, "plan23_identity.json")


def pinned_now(root=ROOT):
    return {k: P15.source_hash(os.path.join(root, *k.split(":")[0].split("/")), k.split(":")[1]) for k in PINNED}


def identity_now(root=ROOT):
    out = {"file:%s" % f: P15.file_hash(os.path.join(root, *f.split("/"))) for f in FROZEN_FILES}
    out["bytes:research/PLAN23.md"] = P15.bytes_hash(os.path.join(root, "research", "PLAN23.md"))
    out.update(pinned_now(root))
    return out


def code_problems(root=ROOT):
    """Pinned functions or the plan text that differ from this file's pins: [] when all hold."""
    now = pinned_now(root)
    bad = sorted(k for k, v in PINNED.items() if now.get(k) != v)
    if P15.bytes_hash(os.path.join(root, "research", "PLAN23.md")) != PLAN_SHA:
        bad.append("research/PLAN23.md differs from its frozen SHA-256")
    return bad + P15.plan7_problems(root)


def identity_problems(root=ROOT, path=None):
    rec, ok = P15._read_json(path or identity_path())
    if not ok or not isinstance(rec, dict) or not isinstance(rec.get("identity"), dict):
        return ["no identity record (run freeze before 2026-12-08 00:50 UTC)" if ok and rec is None else "identity record damaged"]
    now = identity_now(root)
    bad = sorted(k for k, v in rec["identity"].items() if now.get(k) != v)
    return bad + code_problems(root)


def freeze(now=None, root=ROOT, path=None):
    """Store the identity record once, before the first order time. Returns (record or None, message)."""
    now = time.time() if now is None else now
    path = path or identity_path()
    if os.path.exists(path):
        return None, "already stored (%s); stored once" % path
    if now >= FREEZE_BY:
        return None, "the freeze closed at the first order time (2026-12-08 00:50 UTC); nothing saved"
    bad = code_problems(root)
    if bad:
        return None, "pinned code or the plan differ (%s); nothing saved" % ", ".join(bad)
    rec = dict(plan=PLAN, plan_sha256=PLAN_SHA, identity=identity_now(root),
               stored=datetime.fromtimestamp(now, LAPAZ).isoformat())
    if any(v is None for v in rec["identity"].values()):
        return None, "a file could not be read; nothing saved"
    jsonio.save(path, rec)
    return rec, "identity stored: %s" % path


# ---------- small helpers ----------
KALSHI_HOST = "api.elections.kalshi.com"
SAFE = re.compile(r"^[A-Z0-9._-]+$")    # a ticker or series as it may appear in a path or a query
WORDS = ("markets", "series", "orderbook", "trades", "candlesticks")
TRIES, TIMEOUT, MIN_GAP = 5, 30, 0.2
_last = [0.0]


def check_path(path, params=None):
    """Only Kalshi's public market-data GETs this plan uses: fixed words, and tickers or series matching SAFE."""
    parts = path.split("/")
    if parts[0] != "" or len(parts) < 2:
        raise RuntimeError("refused path %r" % path)
    for x in parts[1:]:
        if x not in WORDS and not SAFE.match(x or ""):
            raise RuntimeError("refused path %r" % path)
    if parts[1] not in ("markets", "series"):
        raise RuntimeError("refused path %r" % path)
    for k in ("ticker", "tickers", "series_ticker"):
        v = (params or {}).get(k)
        if v is not None and not all(SAFE.match(x) for x in str(v).split(",")):
            raise RuntimeError("refused %s %r" % (k, v))


def _transport():
    import requests
    return requests.get, requests.RequestException


def http(path, params=None, sleep=None):
    """One public GET on Kalshi's API (User-Agent tradebot-paper-research/1.0), no redirects followed. 429 and 5xx and
    network errors are retried with backoff; any other status, a redirect or a non-JSON answer raises RuntimeError, so
    one bad answer never aborts a pass."""
    from urllib.parse import urlparse
    check_path(path, params)
    url = KALSHI_PUBLIC + path
    if urlparse(url).hostname != KALSHI_HOST or urlparse(url).scheme != "https":
        raise RuntimeError("refused host %r" % url)
    sleep = sleep or time.sleep
    get, net_err = _transport()
    for attempt in range(TRIES):
        wait = _last[0] + MIN_GAP - time.time()
        if wait > 0:
            sleep(wait)
        _last[0] = time.time()
        try:
            r = get(url, params=params or {}, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, allow_redirects=False)
        except net_err as ex:
            print("  retry (%s)" % str(ex)[:80]); sleep(min(60.0, 3.0 * 2 ** attempt)); continue
        if r.status_code == 200:
            try:
                return r.json()
            except ValueError:
                raise RuntimeError("non-JSON answer %s" % path)
        if r.status_code == 429 or r.status_code >= 500:
            try:
                ra = float(r.headers.get("Retry-After") or 0)
            except (TypeError, ValueError):
                ra = 0.0
            sleep(ra or min(60.0, 3.0 * 2 ** attempt)); continue
        raise RuntimeError("HTTP %d %s" % (r.status_code, path))
    raise RuntimeError("giving up on %s" % path)


def dpath(*a):
    return os.path.join(DATA, *a)


def lapaz_iso(ts):
    return datetime.fromtimestamp(ts, LAPAZ).isoformat(timespec="seconds")


def killed():
    """core.kill_file(), failing closed: any error counts as the switch on."""
    try:
        import core
        return core.kill_file()
    except Exception as e:   # noqa: BLE001
        return "KILL (the check failed: %s)" % type(e).__name__


def in_window(ticker):
    d = market_day(ticker)
    return d is not None and FIRST_DAY <= d <= LAST_DAY


def skip_no_from(path=None):
    """live.py's SKIP_NO_FROM read from its text (live.py is never imported), or None when unreadable."""
    try:
        with open(path or LIVE_PY, encoding="utf-8") as f:
            m = re.search(r"^SKIP_NO_FROM\s*=\s*([0-9.]+)", f.read(), re.M)
        v = float(m.group(1)) if m else None
        return v if v is not None and 0.0 <= v <= 1.0 else None
    except (OSError, ValueError):
        return None


# ---------- bets (section 2) ----------
def trial_bets(path=None):
    """[dict(id, ts, ticker, side, price, n, fc)] of every v3 KXRAIN paper trade of the market days, read-only.
    fc: v3's forecast the trade was decided on (decision row, else obs), None when unreadable."""
    c = tdb.connect_ro(path or TRIAL_DB)
    try:
        has_dec = bool(c.execute("select 1 from sqlite_master where type='table' and name='decisions'").fetchone())
        out = []
        for i, ts, t, side, price, n in c.execute(
                "select id,ts,ticker,side,price,n from trades where version='v3' and ticker like 'KXRAIN-%' order by id"):
            if not in_window(t) or side not in ("yes", "no"):
                continue
            try:
                if has_dec:
                    r = c.execute("select p_model from decisions where trade_ref=? and strategy_id=? order by ts desc limit 1",
                                  ("trades:%d" % i, STRATEGY_RAIN)).fetchone()
                else:
                    r = c.execute("select fc from obs where ticker=? and version='v3'", (t,)).fetchone()
                fc = float(r[0]) if r and r[0] is not None else None
                fc = fc if fc is not None and 0.0 <= fc <= 1.0 else None
            except (TypeError, ValueError, sqlite3.Error):   # unreadable forecast: removed from the live-matched subgroup
                fc = None
            out.append(dict(id=int(i), ts=float(ts), ticker=t, side=side, price=float(price), n=int(n), fc=fc))
        return out
    finally:
        c.close()


def live_matched(b):
    """Section 2: kept by live.py's no-rain filter (a NO bet with v3 at or above SKIP_NO_FROM, or unreadable, is removed)."""
    if b["side"] != "no":
        return True
    fc, lim = b.get("fc"), b.get("skip_no_from")
    lim = SKIP_NO_DEFAULT if lim is None else lim
    return fc is not None and fc < lim - 1e-12


# ---------- the two copies (section 3) ----------
def book_of(j):
    ob = (j or {}).get("orderbook_fp") or {}
    return {"yes": ob.get("yes_dollars") or [], "no": ob.get("no_dollars") or []}


def other(side):
    return "no" if side == "yes" else "yes"


def taker_copy(book, side, price, n):
    """live.py's copy from the book: (dict(contracts, cost, fee, levels), skip reason or None). Walks the opposite
    side's bids (our asks, 1 - bid) up to the paper price; fee = core.fee per price level."""
    import core
    opp = P19.ladder(book, other(side))
    if not opp:
        return dict(contracts=0, cost=0.0, fee=0.0, levels=[]), "no ask"
    pm = P19.mils(price)
    if 10000 - opp[0][0] > pm:
        return dict(contracts=0, cost=0.0, fee=0.0, levels=[]), "ask above the paper price"
    left = int(n); cost = fee = 0.0; lv = []
    for bm, s in opp:
        am = 10000 - bm
        if am > pm or left <= 0:
            break
        k = min(left, int(math.floor(s + 1e-9)))
        if k <= 0:
            continue
        p = am / 10000.0
        f = core.fee(p, k)
        cost += k * p; fee += f; left -= k; lv.append([p, k, f])
    return dict(contracts=int(n) - left, cost=cost, fee=fee, levels=lv), None


def maker_copy(book, side, price):
    """The resting buy (section 3): dict(price, queue, kind) or dict(price=None, kind=None, why)."""
    own, opp = P19.ladder(book, side), P19.ladder(book, other(side))
    if not own:
        return dict(price=None, queue=0.0, kind=None, why="side has no bid")
    bm = own[0][0]
    am = 10000 - opp[0][0] if opp else None
    if am is None or am - bm >= 200:
        pm, q, kind = bm + 100, 0.0, "improved"
    elif am - bm >= 100:
        pm, q, kind = bm, own[0][1], "joined"
    else:
        return dict(price=None, queue=0.0, kind=None, why="locked or crossed book")
    if pm <= 0 or pm >= P19.mils(price):
        return dict(price=None, queue=0.0, kind=None, why="price 0c or at least the paper price")
    return dict(price=pm / 10000.0, queue=float(q), kind=kind, why=None)


def visible_at(book, side, price):
    pm = P19.mils(price)
    return sum(s for p, s in P19.ladder(book, side) if p == pm)


# ---------- fills (section 4) ----------
def window_trades(trades, t0, t1):
    return [r for r in trades if (rts(r.get("created_time")) or -1) >= t0 and (rts(r.get("created_time")) or 1e18) <= t1]


def fills_primary(trades, side, price, queue, n, t0, t1):
    """research/plan19.py's rule on the trades from t0 to the cancel time: (contracts, time of the first fill)."""
    return P19.fills(window_trades(trades, t0, t1), side, price, queue, n)


TAKER = {"yes": ("no", "yes"), "no": ("yes", "no")}   # plan19.TAKER: our side -> (taker side that sells to us, price field)


def fills_optimistic(trades, side, price, queue, n, t0, t1, samples):
    """Exploratory: after each book sample, the queue ahead is cut to the size then visible at our price."""
    cuts = sorted((s["ts"], visible_at(s["book"], side, price)) for s in samples if t0 < s["ts"] <= t1 and s.get("book"))
    taker, key = TAKER[side]; b = P19.mils(price); ahead = float(queue); got = 0.0; first = None; ci = 0
    for r in sorted(window_trades(trades, t0, t1), key=lambda r: rts(r.get("created_time")) or 0):
        ts = rts(r.get("created_time")) or 0
        while ci < len(cuts) and cuts[ci][0] <= ts:
            ahead = min(ahead, cuts[ci][1]); ci += 1
        if got >= n:
            break
        if (r.get("taker_side") or "").lower() != taker:
            continue
        p = P19.tprice(r, key)
        if p is None:
            continue
        pm = P19.mils(p); c = num(r.get("count_fp")) or num(r.get("count")) or 0
        if c <= 0:
            continue
        if pm < b:
            add = c
        elif pm == b:
            used = min(ahead, c); ahead -= used; add = c - used
        else:
            continue
        if add > 0:
            got += add
            if first is None:
                first = ts
    return int(min(n, math.floor(got + 1e-9))), first


def fills_rule(rule, fx, bet, mk):
    """(contracts, first fill time) of the maker order under a fill rule; rule in primary, optimistic, pessimistic,
    delayed, touch."""
    if mk.get("price") is None:
        return 0, None
    tr, side, p, q, n, t0, t1 = fx["trades"], bet["side"], mk["price"], mk["queue"], bet["n"], bet["t0"], bet["cancel"]
    if rule == "primary":
        return fills_primary(tr, side, p, q, n, t0, t1)
    if rule == "optimistic":
        return fills_optimistic(tr, side, p, q, n, t0, t1, list((bet.get("samples") or {}).values()))
    if rule == "pessimistic":
        return fills_primary(tr, side, p, float("inf"), n, t0, t1)
    if rule == "delayed":
        return fills_primary(tr, side, p, q, n, t0 + 60, t1)
    if rule == "touch":   # the shadow ledger's rule on the same bet: full size at the first touching candle
        t = P7.fill_time(side, p, mk["kind"] == "improved", t0, t1, fx["candles"])
        return (n, t) if t is not None else (0, None)
    raise ValueError(rule)


# ---------- mids (section 5) ----------
def book_mid(book):
    """The YES mid of a book, or None (needs both sides' best bids and bid < ask)."""
    y, n = P19.ladder(book, "yes"), P19.ladder(book, "no")
    if not y or not n:
        return None
    b, a = y[0][0] / 10000.0, 1.0 - n[0][0] / 10000.0
    return (a + b) / 2 if 0 <= b < a <= 1 else None


def candle_mid(cs, t):
    """(close yes_bid + close yes_ask) / 2 of the last candle ending at or before t, if it ends within 30 minutes."""
    last = None
    for c in cs:
        e = c.get("end_period_ts") or 0
        if e <= t and (last is None or e >= last.get("end_period_ts")):
            last = c
    if last is None or last["end_period_ts"] < t - MID_AGE:
        return None
    b, a = P19.cpx(last, "yes_bid"), P19.cpx(last, "yes_ask")
    return (a + b) / 2 if (a is not None and b is not None and 0 <= b < a <= 1) else None


def side_mid(bet, candles):
    """(the side's mid at the cancel time, source) or (None, None): book sample at the cancel time, its candle, then the
    same 60 minutes later."""
    ss = bet.get("samples") or {}
    for key, t in (("cancel", bet["cancel"]), ("after", bet["cancel"] + AFTER)):
        s = ss.get(key)
        for m, src in ((book_mid(s["book"]) if s and s.get("book") else None, "book@" + key),
                       (candle_mid(candles, t), "candle@" + key)):
            if m is not None:
                return (m if bet["side"] == "yes" else 1.0 - m), src
    return None, None


# ---------- D (section 5) ----------
def maker_fee(price, c, fee_type):
    """(fee, verified) for c maker contracts: 0 on 'quadratic' series, else fees.py's estimate (unverified)."""
    import fees
    if not c:
        return 0.0, True
    return fees.maker(price, c, fee_type=fee_type)


def d_value(n, cm, pm, mfee, ct, tcost, tfee, v):
    """(D, A, B, M, T) per contract of the paper count n. v: the side's value per contract (mid or payout), or None for
    a void (the cost comes back; each copy keeps minus its fee)."""
    mfee = mfee if cm else 0.0
    tfee = tfee if ct else 0.0
    if v is None:
        M, T = -mfee, -tfee
    else:
        M = cm * (v - pm) - mfee if cm else 0.0
        T = ct * v - tcost - tfee if ct else 0.0
    k = min(cm, ct); A = 0.0
    if k:
        A = (k * (tcost / ct - pm) if v is not None else 0.0) + tfee * k / ct - mfee * k / cm
    D = M - T
    return D / n, A / n, (D - A) / n, M, T


# ---------- the samples ----------
def load_bets():
    return jsonio.load(dpath("bets.json"), {})


def save_bets(b):
    jsonio.save(dpath("bets.json"), b)


def targets(b):
    """[(key, from, to)] of a bet's book samples: every 30 minutes from t0 while before the cancel time (to None: taken
    at the first run at or after it), the cancel time (taken from 5 minutes before it to the cancel time itself, the
    moment the candle fallback measures) and 60 minutes after it (taken up to 5 minutes after)."""
    out = []; k = 1
    while b["t0"] + k * EVERY < b["cancel"]:
        out.append(("s%d" % k, b["t0"] + k * EVERY, None)); k += 1
    return out + [("cancel", b["cancel"] - SAMPLE_TOL, b["cancel"]), ("after", b["cancel"] + AFTER, b["cancel"] + AFTER + SAMPLE_TOL)]


def read_t0(b, now, why):
    """Market, fee type and order book of a new bet; sets t0 and both copies. Returns True when the bet was handled."""
    now_ = time.time() if now is None else now
    def fail(why_):   # retried on later runs until LATE after the paper open time, only then "failed read"
        b["tries"] = b.get("tries", 0) + 1; b["why"] = why_
        b["status"] = "pending" if now_ - b["ts"] <= LATE and now_ < (b.get("cancel") or 1e18) else "failed read"
        return True
    try:
        m = http("/markets/" + b["ticker"]).get("market") or {}
    except RuntimeError as e:
        return fail("market read failed: %s" % str(e)[:80])
    close = rts(m.get("close_time"))
    if not close:
        return fail("market without close_time")
    b["close"] = close; b["cancel"] = close - 86400
    if (m.get("status") or "").lower() not in ("active", "open"):
        b["status"] = "not open"; b["why"] = "market %s at t0" % (m.get("status") or "?"); return True
    b["series"] = m.get("series_ticker") or b["ticker"].split("-")[0]
    try:
        b["fee_type"] = (http("/series/" + b["series"]).get("series") or {}).get("fee_type")
    except RuntimeError:
        b["fee_type"] = None   # retried on later runs
    t_req = time.time() if now is None else now
    if t_req >= b["cancel"]:
        b["status"] = "late"; b["why"] = "market day began before the first read"; return True
    try:
        book = book_of(http("/markets/%s/orderbook" % b["ticker"]))
    except RuntimeError as e:
        return fail("order book failed: %s" % str(e)[:80])
    t0 = time.time() if now is None else now
    if t0 - b["ts"] > LATE or t0 >= b["cancel"]:
        b["status"] = "late"; b["why"] = "first read more than 30 minutes after the paper open time"; return True
    b["t0"] = t0; b["book0"] = book
    if not P19.ladder(book, "yes") and not P19.ladder(book, "no"):
        b["status"] = "empty read"; b["why"] = "order book empty at t0"; return True
    tk, skip = taker_copy(book, b["side"], b["price"], b["n"])
    b["taker"] = tk; b["taker_skip"] = skip
    b["maker"] = maker_copy(book, b["side"], b["price"])
    b["bucket"] = "maker-only" if skip in ("ask above the paper price", "no ask") else "primary"
    b["status"] = "ordered"; b["samples"] = {}; b["missed"] = []
    bump(why, "orders")
    return True


def bump(d, k, n=1):
    d[k] = d.get(k, 0) + n


def sample(now=None, trial_path=None):
    """New bets' t0, due book samples, then fills and results. Safe to rerun."""
    k = killed()
    if k:
        print("plan23 sample: the kill switch is on (%s): nothing read" % k); return 2
    bad = identity_problems()
    if bad:
        print("plan23 sample: stopped, the code identity differs or is missing: %s" % "; ".join(bad)); return 3
    now_ = time.time() if now is None else now
    if now_ < SAMPLE_FROM:
        print("plan23 sample: sampling starts 2026-12-08 00:00 UTC"); return 0
    bets = load_bets(); why = {}
    lim = skip_no_from()
    try:
        tb = trial_bets(trial_path)
    except Exception as e:   # noqa: BLE001  a missing or unreadable trial database: retried next run
        print("plan23 sample: trial/paper.db could not be read (%s)" % type(e).__name__); tb = []
    for t in tb:
        key = str(t["id"])
        if key not in bets:
            bets[key] = dict(t, skip_no_from=lim, seen=now_, status=None); bump(why, "new bets")
    for key in sorted(bets, key=int):
        b = bets[key]
        if b.get("status") not in (None, "pending"):
            continue
        if now_ - b["ts"] > LATE:
            if b.get("status") is None:
                b["status"] = "late"; b["why"] = "first seen more than 30 minutes after the paper open time"
            else:
                b["status"] = "failed read"   # its reads failed until LATE; b["why"] keeps the last failure
        else:
            read_t0(b, now, why)
        save_bets(bets)
    for key in sorted(bets, key=int):
        b = bets[key]
        if b.get("status") != "ordered":
            continue
        if b.get("fee_type") is None:
            try:
                b["fee_type"] = (http("/series/" + b["series"]).get("series") or {}).get("fee_type")
            except RuntimeError:
                pass
        due = [(k_, t, e) for k_, t, e in targets(b) if k_ not in b["samples"] and k_ not in b["missed"] and t <= now_]
        if not due:
            continue
        take = None
        for k_, t, e in due:
            if e is not None:
                if now_ <= e:
                    take = take or k_
                else:
                    b["missed"].append(k_)
        regular = [k_ for k_, t, e in due if e is None]
        if regular:
            if take is not None:   # the cancel-time window has opened: the 30-minute samples it overlaps are not taken
                b["missed"].extend(regular)
            elif now_ < b["cancel"]:
                for k_ in regular[:-1]:
                    b["missed"].append(k_)
                take = take or regular[-1]
            else:
                b["missed"].extend(regular)
        if take:
            try:
                book = book_of(http("/markets/%s/orderbook" % b["ticker"]))
                b["samples"][take] = dict(ts=time.time() if now is None else now, book=book); bump(why, "samples")
            except RuntimeError:
                bump(why, "sample failed")   # retried while inside its window
        save_bets(bets)
    save_bets(bets)
    fills_step(now)
    print("plan23 sample: %s" % (why or "nothing due"))
    return 0


def fills_step(now=None):
    """Trades (all pages) and one-minute candles once a bet's cancel time has passed by 70 minutes; then the results of
    closed markets. A failed read is retried on later runs and never treated as "no trades"."""
    now_ = time.time() if now is None else now
    bets = load_bets(); got = 0
    for key in sorted(bets, key=int):
        b = bets[key]
        if b.get("status") != "ordered" or now_ < b["cancel"] + READ_AFTER or os.path.exists(dpath("fills", key + ".json")):
            continue
        try:
            tr = []; cur = None
            for _ in range(200):
                prm = dict(ticker=b["ticker"], min_ts=int(b["t0"]), max_ts=int(b["cancel"]) + 1, limit=1000)
                if cur:
                    prm["cursor"] = cur
                j = http("/markets/trades", prm); tr += j.get("trades") or []; cur = j.get("cursor")
                if not cur:
                    break
            else:
                raise RuntimeError("too many trade pages")
            j = http("/series/%s/markets/%s/candlesticks" % (b["series"], b["ticker"]),
                     dict(start_ts=int(b["t0"]) - 60, end_ts=int(b["cancel"]) + AFTER, period_interval=1))
            cs = sorted(j.get("candlesticks") or [], key=lambda c: c.get("end_period_ts") or 0)
        except RuntimeError as e:
            print("  plan23: trades or candles failed for %s (retried next run): %s" % (b["ticker"], str(e)[:100])); continue
        keep = ("created_time", "taker_side", "yes_price_dollars", "no_price_dollars", "yes_price", "no_price", "count", "count_fp")
        trs = [{k: r.get(k) for k in keep if r.get(k) is not None} for r in tr]
        def slim(c):
            o = dict(end_period_ts=c.get("end_period_ts"))
            for f in ("yes_bid", "yes_ask", "price"):
                d = c.get(f) or {}
                o[f] = {k: d.get(k) for k in ("close", "close_dollars", "low", "low_dollars", "high", "high_dollars") if d.get(k) is not None}
            return o
        jsonio.save(dpath("fills", key + ".json"), dict(id=int(key), ticker=b["ticker"], read=now_, trades=trs,
                                                         candles=[slim(c) for c in cs]))
        got += 1
    if got:
        print("plan23 fills: %d bets' trades and candles read" % got)
    results(now_, bets)


def results(now_, bets):
    import strategy
    res = jsonio.load(dpath("results.json"), {})
    todo = sorted({b["ticker"] for b in bets.values() if b.get("status") == "ordered" and b.get("close")
                   and b["close"] <= now_ and b["ticker"] not in res})
    if not todo:
        return
    found = {}
    try:
        for i in range(0, len(todo), 100):
            for m in (http("/markets", dict(tickers=",".join(todo[i:i + 100]), limit=1000)).get("markets") or []):
                found[m.get("ticker")] = m
    except RuntimeError:
        pass
    for t in todo:
        m = found.get(t)
        if m is None:
            try:
                m = http("/markets/" + t).get("market") or {}
            except RuntimeError:
                continue
        if strategy.payout(m, "yes") is not None:
            res[t] = {k: m.get(k) for k in ("result", "status", "settlement_value_dollars", "settlement_value")}
    jsonio.save(dpath("results.json"), res)


def next_due(now=None):
    """(seconds to sleep, at most NEXT_CAP; seconds until the next due book read, or -1 when none is scheduled)."""
    now_ = time.time() if now is None else now
    due = None
    for b in load_bets().values():
        if b.get("status") == "pending":
            due = 0 if due is None else min(due, 0)
        if b.get("status") != "ordered":
            continue
        for k_, t, e in targets(b):
            if k_ in b["samples"] or k_ in b["missed"]:
                continue
            w = max(0, int(math.ceil(t - now_)))
            due = w if due is None else min(due, w)
    return (NEXT_CAP if due is None else min(NEXT_CAP, due)), (-1 if due is None else due)


def status():
    """Counts only (section 5): bets, orders, fills, missed reads. No P&L, D or fill-quality number."""
    bets = load_bets(); st = {}
    for b in bets.values():
        bump(st, b.get("status", "?"))
    ordered = [b for b in bets.values() if b.get("status") == "ordered"]
    fx = sum(1 for b in ordered if os.path.exists(dpath("fills", "%d.json" % b["id"])))
    filled = 0
    for b in ordered:
        f = jsonio.load(dpath("fills", "%d.json" % b["id"]))
        if f and b["maker"].get("price") is not None and fills_rule("primary", f, b, b["maker"])[0] > 0:
            filled += 1
    print("plan23: %d bets (%s); %d maker orders placed, %d taker copies skipped; %d book samples, %d missed; "
          "%d trade/candle reads; %d maker orders with a fill; %d results" % (
              len(bets), ", ".join("%s %d" % kv for kv in sorted(st.items())) or "none",
              sum(1 for b in ordered if b["maker"].get("price") is not None), sum(1 for b in ordered if b.get("taker_skip")),
              sum(len(b["samples"]) for b in ordered), sum(len(b["missed"]) for b in ordered), fx, filled,
              len(jsonio.load(dpath("results.json"), {}))))


# ---------- the score (section 5) ----------
def clustered(vals):
    """vals: [(day, y)]. (mean, SE clustered by day, t, days); SE and t None with fewer than 2 days."""
    if not vals:
        return None, None, None, 0
    N = len(vals); m = sum(y for _, y in vals) / N
    g = {}
    for d, y in vals:
        g[d] = g.get(d, 0.0) + (y - m)
    G = len(g)
    if G < 2:
        return m, None, None, G
    se = (G / (G - 1.0) * sum(s * s for s in g.values()) / N ** 2) ** 0.5
    return m, se, (m / se if se > 0 else None), G


def clustered_diff(a, b):
    """Day-clustered difference of means mean(a) - mean(b); a, b: [(day, y)]. (diff, SE)."""
    if not a or not b:
        return None, None
    ma = sum(y for _, y in a) / len(a); mb = sum(y for _, y in b) / len(b)
    g = {}
    for d, y in a:
        g[d] = g.get(d, 0.0) + (y - ma) / len(a)
    for d, y in b:
        g[d] = g.get(d, 0.0) - (y - mb) / len(b)
    G = len(g)
    se = (G / (G - 1.0) * sum(s * s for s in g.values())) ** 0.5 if G > 1 else None
    return ma - mb, se


def passes(t, days):
    return t is not None and days >= 2 and t >= P7.t_quantile(ALPHA, days - 1)


def boot(vals):
    """Secondary: 3-day block bootstrap of the day means in date order (PLAN7's pinned boot_means)."""
    dm = {}
    for d, y in vals:
        dm.setdefault(d, []).append(y)
    x = [sum(v) / len(v) for _, v in sorted(dm.items())]
    if len(x) < BOOT_BLOCK:
        return None
    ms = P7.boot_means(x, block=BOOT_BLOCK, n=BOOT_DRAWS, seed=BOOT_SEED)
    lo, hi = P7.boot_interval(ms)
    return dict(days=len(x), low=lo, high=hi, share_above_zero=sum(1 for v in ms if v > 0) / len(ms))


def stats(rows, key):
    vals = [(r["day"], r[key]) for r in rows if r.get(key) is not None]
    m, se, t, G = clustered(vals)
    return dict(n=len(vals), days=G, mean=m, se=se, t=t, t_needed=(P7.t_quantile(ALPHA, G - 1) if G >= 2 else None),
                passes=passes(t, G), bootstrap=boot(vals))


def evaluate(b, fx, mid, pay, rule="primary"):
    """The bet's D under mark-to-market (mid) and settled (pay: (result, dollars) or None) for a fill rule."""
    mk, tk = b["maker"], b["taker"]
    cm, tf = fills_rule(rule, fx, b, mk)
    pm = mk.get("price") or 0.0
    mfee, verified = maker_fee(pm, cm, b.get("fee_type"))
    out = dict(cm=cm, t_fill=tf, maker_fee_verified=verified, mfee=mfee)
    if mfee is None:
        return out
    if mid is not None:
        D, A, B, M, T = d_value(b["n"], cm, pm, mfee, tk["contracts"], tk["cost"], tk["fee"], mid)
        out.update(D=D, A=A, B=B, M=M, T=T)
    if pay is not None:
        D, A, B, M, T = d_value(b["n"], cm, pm, mfee, tk["contracts"], tk["cost"], tk["fee"], pay[1])
        out.update(Ds=D, As=A, Bs=B, Ms=M, Ts=T)
    return out


def pct(x):
    return "n/a" if x is None else "%.0f%%" % (100 * x)


def cents(x):
    return "n/a" if x is None else "%+.1fc" % (100 * x)


def score(now=None, root=ROOT):
    """Scored once (section 5): research/results/plan23_result.json and .md."""
    import strategy
    now = time.time() if now is None else now
    out = os.path.join(OUT, "plan23_result.json")
    if os.path.exists(out):
        print("plan23_result.json exists: PLAN23 is scored once."); return 1
    if now < SCORE_FROM:
        print("PLAN23 is scored from 2027-02-12 00:00 La Paz."); return 1
    bad = identity_problems(root)
    if bad:
        print("plan23 score: the code identity differs or is missing (%s); the score waits for an approved amendment." % "; ".join(bad)); return 1
    bets = load_bets(); res = jsonio.load(dpath("results.json"), {})
    counted, bucket, left = [], [], {}
    elig = 0
    for b in sorted(bets.values(), key=lambda x: x["id"]):
        b = dict(b, day=market_day(b["ticker"]).isoformat())
        st = b.get("status")
        if st == "ordered" and b.get("bucket") == "maker-only":
            bucket.append(b); continue
        elig += 1
        if st != "ordered":
            bump(left, {"late": "late", "failed read": "failed read", "empty read": "empty read",
                        "not open": "market not open at t0", "pending": "failed read", None: "late"}.get(st, st or "?")); continue
        if b.get("fee_type") is None:
            bump(left, "failed read (fee type)"); continue
        fx = jsonio.load(dpath("fills", "%d.json" % b["id"]))
        if not fx:
            bump(left, "failed read (trades or candles)"); continue
        mid, src = side_mid(b, fx["candles"])
        if mid is None:
            bump(left, "no mid"); continue
        r = res.get(b["ticker"]); pay = strategy.payout(r, b["side"]) if r else None
        e = evaluate(b, fx, mid, pay)
        if e.get("mfee") is None:
            bump(left, "maker fee unknown (fee type %s)" % b.get("fee_type")); continue
        b.update(e, mid=mid, mid_src=src, fx=fx, settled=pay is not None, pay=pay)
        counted.append(b)
    # the score waits for every counted bet's result until the backstop
    unresolved = sum(1 for b in counted if not b["settled"])
    if unresolved and now < BACKSTOP:
        print("plan23 score: waiting for %d counted bets' results (backstop 2027-02-19 00:00 La Paz)" % unresolved); return 1
    n_left = sum(left.values())
    missing_share = n_left / float(elig) if elig else 1.0
    days = sorted({b["day"] for b in counted})
    maker_filled = sum(1 for b in counted if b["cm"] > 0)
    floor_ok = len(counted) >= FLOOR_BETS and maker_filled >= FLOOR_FILLED and len(days) >= FLOOR_DAYS
    prim = stats(counted, "D")
    A_m = sum(b["A"] for b in counted) / len(counted) if counted else None
    B_m = sum(b["B"] for b in counted) / len(counted) if counted else None
    settled = [b for b in counted if b["settled"]]
    sec = stats(settled, "Ds")
    As_m = sum(b["As"] for b in settled) / len(settled) if settled else None
    Bs_m = sum(b["Bs"] for b in settled) / len(settled) if settled else None
    placed = [b for b in counted if b["maker"].get("price") is not None]
    fill_rate = (sum(1 for b in placed if b["cm"] > 0) / float(len(placed))) if placed else None
    def rate(kind):
        p = [b for b in placed if b["maker"]["kind"] == kind]
        return dict(orders=len(p), filled=sum(1 for b in p if b["cm"] > 0),
                    rate=(sum(1 for b in p if b["cm"] > 0) / float(len(p))) if p else None)
    share_contracts = (sum(b["cm"] for b in placed) / float(sum(b["n"] for b in placed))) if placed else None
    adv = {str(l): [] for l in ADV_LAGS}
    for b in counted:
        if b["cm"] > 0 and b["t_fill"]:
            a = P19.adverse(b["fx"]["candles"], b["side"], b["t_fill"], b["maker"]["price"], lags=ADV_LAGS)
            for l in adv:
                if a.get(l) is not None:
                    adv[l].append(a[l])
    adv_mean = {l: (sum(v) / len(v) if v else None) for l, v in adv.items()}
    later = adv_mean[str(ADV_LAGS[-1])]
    tres_f = [(b["day"], b["T"] / b["n"]) for b in counted if b["cm"] > 0]
    tres_u = [(b["day"], b["T"] / b["n"]) for b in counted if b["cm"] == 0 and b["maker"].get("price") is not None]
    dif, dif_se = clustered_diff(tres_f, tres_u)
    # verdict (section 5)
    noisy = TOO_NOISY % (pct(fill_rate), cents(later))
    if missing_share > MISSING_MAX or not floor_ok:
        verdict = V_NT
        why = ("more than 10%% of eligible bets left out for data reasons (%d of %d)" % (n_left, elig)
               if missing_share > MISSING_MAX else "below the floor (%d counted bets, %d with a maker fill, %d market days)" % (
                   len(counted), maker_filled, len(days)))
        wording = "NOT TESTABLE: %s. %s" % (why, noisy)
    elif prim["passes"] and B_m is not None and A_m is not None and B_m > A_m:
        verdict = V_LESS
        wording = ("Better only by betting less: the mark-to-market difference passes, but most of it (B %s) comes from "
                   "bets the limit order did not make, not from a better price (A %s). This is evidence about the bets, not "
                   "about limit orders; any change to which bets are copied needs its own plan." % (cents(B_m), cents(A_m)))
    elif prim["passes"]:
        verdict = V_EVIDENCE
        wording = ("Limit-order evidence: the limit-order copy beat the taker copy by %s a contract at the cancel time's mid "
                   "(t %.2f over %d market days), mostly from a better price (A %s, B %s). At most a proposal for a new, "
                   "reviewed live.py path (section 7); nothing changes by itself." % (cents(prim["mean"]), prim["t"], prim["days"],
                                                                                        cents(A_m), cents(B_m)))
    else:
        verdict = V_NOISY
        wording = noisy
    explo = {}
    for rule in ("optimistic", "pessimistic", "delayed", "touch"):
        rows = []
        for b in counted:
            e = evaluate(b, b["fx"], b["mid"], b["pay"], rule)
            if e.get("D") is not None:
                rows.append(dict(day=b["day"], D=e["D"], cm=e["cm"]))
        s = stats(rows, "D"); s.pop("passes", None)
        s["orders_filled"] = sum(1 for r in rows if r["cm"] > 0)
        explo[rule] = s
    def mean(rows, k):
        v = [b[k] for b in rows if b.get(k) is not None]
        return sum(v) / len(v) if v else None
    def sub(rows):   # reported only: it cannot pass on its own (section 2), so no pass flag is given
        s = stats(rows, "D"); s.pop("passes", None); s.update(A_mean=mean(rows, "A"), B_mean=mean(rows, "B"))
        st = [b for b in rows if b["settled"]]
        s["settled"] = stats(st, "Ds"); s["settled"].pop("passes", None)
        s["settled"].update(A_mean=mean(st, "As"), B_mean=mean(st, "Bs"))
        return s
    lm = [b for b in counted if live_matched(b)]
    bk = []
    for b in bucket:
        fx = jsonio.load(dpath("fills", "%d.json" % b["id"]))
        if not fx or b.get("fee_type") is None:
            continue
        mid, _ = side_mid(b, fx["candles"])
        r = res.get(b["ticker"]); pay = strategy.payout(r, b["side"]) if r else None
        e = evaluate(b, fx, mid, pay)
        if e.get("mfee") is None:
            continue
        bk.append(dict(day=b["day"], cm=e["cm"], placed=b["maker"].get("price") is not None,
                       M=(e["M"] / b["n"]) if "M" in e else None, Ms=(e["Ms"] / b["n"]) if "Ms" in e else None))
    bk_placed = [x for x in bk if x["placed"]]
    bucket_rep = dict(bets=len(bucket), read=len(bk), orders=len(bk_placed),
                      fill_rate=(sum(1 for x in bk_placed if x["cm"] > 0) / float(len(bk_placed))) if bk_placed else None,
                      mark_to_market=stats(bk, "M"), settled=stats(bk, "Ms"))
    for k in ("mark_to_market", "settled"):
        bucket_rep[k].pop("passes", None)
    ns = sorted(b["n"] for b in counted)
    typical = ns[len(ns) // 2] if ns else None
    per_night = len(counted) / float(len(days)) if days else None
    illus = per_night * prim["mean"] * typical if (per_night and prim["mean"] is not None and typical) else None
    R = dict(plan=PLAN, plan_sha256=PLAN_SHA, scored=lapaz_iso(now), verdict=verdict, wording=wording,
             primary_mark_to_market=dict(prim, A_mean=A_m, B_mean=B_m, b_not_larger_than_a=(B_m is not None and A_m is not None and B_m <= A_m)),
             secondary_settled=dict(sec, passes=False, A_mean=As_m, B_mean=Bs_m, left_out_unresolved=unresolved),
             floor=dict(ok=floor_ok, counted_bets=len(counted), with_maker_fill=maker_filled, market_days=len(days)),
             missing=dict(eligible=elig, left_out=n_left, share=missing_share, by_reason=left),
             exploratory=dict(fill_rate=dict(all=fill_rate, improved=rate("improved"), joined=rate("joined"),
                                             share_of_contracts=share_contracts),
                              adverse_selection=dict(taker_result_filled_minus_unfilled=dif, se=dif_se,
                                                     filled=len(tres_f), unfilled=len(tres_u),
                                                     mid_after_first_fill={l: dict(n=len(v), mean=adv_mean[l]) for l, v in adv.items()}),
                              live_matched=sub(lm), maker_only_bucket=bucket_rep, fill_rules=explo,
                              mid_sources={s: sum(1 for b in counted if b["mid_src"] == s) for s in sorted({b["mid_src"] for b in counted})},
                              illustration_25=dict(bets_a_night=per_night, typical_count=typical, dollars_a_night=illus)))
    os.makedirs(OUT, exist_ok=True)
    jsonio.save(out, R)
    tt = lambda x: "n/a" if x is None else "%.2f" % x
    L = ["# PLAN23: limit-order copies of the paper rain bets (scored once, %s)" % R["scored"], "",
         "**Verdict: %s.** %s" % (verdict, wording), "",
         "Primary (mark-to-market D at the cancel time's mid): mean %s a contract, t %s (needed %s), %d counted bets on "
         "%d market days, %d with a maker fill. Decomposition: A (price saved) %s, B (contracts only one copy bought) %s." % (
             cents(prim["mean"]), tt(prim["t"]), tt(prim["t_needed"]), len(counted), len(days), maker_filled, cents(A_m), cents(B_m)),
         "Secondary (settled D, cannot pass): mean %s, t %s over %d bets (A %s, B %s); %d left out unresolved." % (
             cents(sec["mean"]), tt(sec["t"]), sec["n"], cents(As_m), cents(Bs_m), unresolved),
         "Left out for data reasons: %d of %d eligible bets (%s)." % (n_left, elig, pct(missing_share) if elig else "n/a"),
         "Fill rate %s; filled orders' later price move %s (60 minutes after the first fill)." % (pct(fill_rate), cents(later)),
         "Illustration at $25: %s bets a night x mean D x a typical count of %s = %s a night." % (
             "n/a" if per_night is None else "%.1f" % per_night, typical, "n/a" if illus is None else "$%+.2f" % illus),
         "Paper estimate only: fills are modelled from the public trades (section 4's assumptions). The breakdowns in the "
         ".json are exploratory and cannot pass anything. Not financial advice."]
    with open(os.path.join(OUT, "plan23_result.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def auto_score(now=None):
    now = time.time() if now is None else now
    if now < SCORE_FROM or os.path.exists(os.path.join(OUT, "plan23_result.json")):
        return 0
    score(now)   # prints why it waits; waiting is not a failure of the job
    return 0 if os.path.exists(os.path.join(OUT, "plan23_result.json")) or now < BACKSTOP else 1


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "identity":
        for k, v in sorted(identity_now().items()):
            print("%s  %s" % (v, k))
        bad = code_problems()
        print("problems: %s" % (", ".join(bad) if bad else "none")); return 1 if bad else 0
    if cmd == "freeze":
        rec, msg = freeze(); print(msg); return 0 if rec else 1
    if cmd == "sample":
        return sample()
    if cmd == "fills":
        k = killed()
        if k:
            print("plan23 fills: the kill switch is on (%s)" % k); return 2
        bad = identity_problems()
        if bad:
            print("plan23 fills: stopped, the code identity differs or is missing: %s" % "; ".join(bad)); return 3
        fills_step(); return 0
    if cmd == "next":
        print("%d %d" % next_due()); return 0
    if cmd == "status":
        status(); return 0
    if cmd == "score":
        return score()
    if cmd == "auto-score":
        return auto_score()
    print(__doc__); return 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    sys.exit(main(sys.argv))
