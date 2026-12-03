"""research/plan23.py (PLAN23: limit-order copies of the paper rain bets) on fake books, trades, candles and bets. No
network. Covers maker pricing, the taker copy's walk and fee per level, the queue-aware fill rule (and the exploratory
rules), the mids with their fallbacks and 30-minute age limit, D for every case, the identity freeze, a sample run
against a fake Kalshi, counts-only status, the 10% missing-data rule, the floor, and once-only scoring with its date
guards. python test_plan23.py WORK OUT"""
import os, sys, json, math, shutil, sqlite3, tempfile, hashlib, io, contextlib
from datetime import datetime, timezone
WORK = sys.argv[1]
os.makedirs(sys.argv[2], exist_ok=True)
BASE = tempfile.mkdtemp(dir=sys.argv[2])
sys.path.insert(0, os.path.join(WORK, "research")); sys.path.insert(0, WORK)
import plan23 as P
import core
def boom(*a, **k): raise AssertionError("no network in tests: %s" % (a[:1],))
REAL_HTTP = P.http
P.http = boom
def near(a, b, tol=1e-9): return a is not None and abs(a - b) < tol
def ts(s): return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
def iso(t): return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
def where(name):
    d = os.path.join(BASE, name); P.DATA = os.path.join(d, "data"); P.OUT = os.path.join(d, "results"); return d
def quiet(f, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): r = f(*a, **k)
    return r, buf.getvalue()

# ---------- research only, frozen text, fixed numbers ----------
src = open(os.path.join(WORK, "research", "plan23.py"), encoding="utf-8").read()
import re
assert "/portfolio" not in src and not re.search(r"^\s*(import live\b|from live\b)", src, re.M), "research only: never an order"
assert "create_order" not in src and "KALSHI_KEY" not in src and "live.db" not in src.replace("never live.db", "")
with open(os.path.join(WORK, "research", "PLAN23.md"), "rb") as fh:
    assert hashlib.sha256(fh.read()).hexdigest() == P.PLAN_SHA == "9df9957f39fa69ca5816aaa3b4ff1d37f9873cf89380a00b4dc6a039fcf45e58"
assert P.code_problems() == [], P.code_problems()
assert (P.LATE, P.EVERY, P.AFTER, P.READ_AFTER, P.MID_AGE, P.ALPHA) == (1800, 1800, 3600, 4200, 1800, 0.025)
assert (P.FLOOR_BETS, P.FLOOR_FILLED, P.FLOOR_DAYS, P.MISSING_MAX) == (60, 30, 15, 0.10)
assert (P.BOOT_BLOCK, P.BOOT_DRAWS) == (3, 10000)
assert P.FREEZE_BY == ts("2026-12-08T00:50:00Z") and P.SCORE_FROM == ts("2027-02-12T04:00:00Z") and P.BACKSTOP == ts("2027-02-19T04:00:00Z")
assert P.in_window("KXRAIN-26DEC08-NYC") and P.in_window("KXRAIN-27FEB05-NYC")
assert not P.in_window("KXRAIN-26DEC07-NYC") and not P.in_window("KXRAIN-27FEB06-NYC")
assert P.skip_no_from() == 0.50

# ---------- section 3: maker pricing ----------
bk = lambda y, n: {"yes": [[str(p), str(s)] for p, s in y], "no": [[str(p), str(s)] for p, s in n]}
m = P.maker_copy(bk([(0.40, 10), (0.38, 50)], [(0.55, 5)]), "yes", 0.47)    # YES ask 45c, spread 5c: improve
assert m["price"] == 0.41 and m["queue"] == 0 and m["kind"] == "improved", m
m = P.maker_copy(bk([(0.40, 10)], [(0.58, 5)]), "yes", 0.47)                # spread 2c: still improve
assert m["price"] == 0.41 and m["kind"] == "improved"
m = P.maker_copy(bk([(0.40, 10)], [(0.59, 5)]), "yes", 0.47)                # spread 1c: join, queue = size at B
assert m["price"] == 0.40 and m["queue"] == 10 and m["kind"] == "joined", m
m = P.maker_copy(bk([(0.40, 10)], [(0.44, 7)]), "no", 0.70)                 # NO: B 44c, A = 1 - 0.40 = 60c
assert m["price"] == 0.45 and m["kind"] == "improved"
assert P.maker_copy(bk([], [(0.55, 5)]), "yes", 0.47)["price"] is None       # no bid
assert P.maker_copy(bk([(0.46, 10)], [(0.50, 5)]), "yes", 0.47)["price"] is None   # B + 1c = 47c = the paper price
assert P.maker_copy(bk([(0.40, 10)], [(0.60, 5)]), "yes", 0.47)["why"] == "locked or crossed book"
m = P.maker_copy(bk([(0.40, 10)], []), "yes", 0.47)                          # no ask: improve
assert m["price"] == 0.41 and m["kind"] == "improved"
assert P.maker_copy(bk([(0.00, 10)], [(0.90, 1)]), "yes", 0.47)["price"] == 0.01

# ---------- section 3: the taker copy walks levels; fee per level (core.fee) ----------
b0 = bk([(0.40, 10)], [(0.55, 2), (0.54, 3), (0.50, 5)])   # YES asks 45c x2, 46c x3, 50c x5
tk, skip = P.taker_copy(b0, "yes", 0.47, 4)
assert skip is None and tk["contracts"] == 4 and near(tk["cost"], 2 * 0.45 + 2 * 0.46)
assert near(tk["fee"], core.fee(0.45, 2) + core.fee(0.46, 2)) and tk["levels"] == [[0.45, 2, core.fee(0.45, 2)], [0.46, 2, core.fee(0.46, 2)]]
assert near(tk["fee"], 0.04 + 0.04) and core.fee(0.455, 4) == 0.07   # per level, each rounded up to the cent (one 4-contract fee: 7c)
tk, skip = P.taker_copy(b0, "yes", 0.47, 9)    # immediate-or-cancel: only what is at or under the paper price
assert skip is None and tk["contracts"] == 5
tk, skip = P.taker_copy(b0, "yes", 0.44, 4)
assert skip == "ask above the paper price" and tk["contracts"] == 0 and tk["fee"] == 0
assert P.taker_copy(bk([(0.40, 1)], []), "yes", 0.9, 1)[1] == "no ask"
tk, _ = P.taker_copy(b0, "no", 0.65, 3)        # NO asks: 1 - 0.40 = 60c x10
assert tk["contracts"] == 3 and near(tk["cost"], 1.8) and near(tk["fee"], core.fee(0.6, 3))

# ---------- section 4: queue-aware fills ----------
T0, T1 = 1000000.0, 1000000.0 + 4 * 3600
def tr(t, taker, yes, c): return dict(created_time=iso(t), taker_side=taker, yes_price_dollars="%.4f" % yes, no_price_dollars="%.4f" % (1 - yes), count_fp="%.2f" % c)
trades = [tr(T0 - 30, "no", 0.30, 50),          # before t0: ignored
          tr(T0 + 10, "no", 0.40, 8),           # at our price, queue 10 ahead: nothing yet
          tr(T0 + 100, "yes", 0.39, 20),        # wrong taker side: ignored
          tr(T0 + 200, "no", 0.41, 20),         # above our bid: ignored
          tr(T0 + 300, "no", 0.40, 4),          # cumulative 12 > 10: 2 filled
          tr(T0 + 400, "no", 0.39, 2),          # below: 2 in full
          tr(T1 + 10, "no", 0.30, 50)]          # after the cancel time: ignored
assert P.fills_primary(trades, "yes", 0.40, 10, 5, T0, T1) == (4, T0 + 300)
assert P.fills_primary(trades, "yes", 0.40, 10, 3, T0, T1) == (3, T0 + 300)     # capped at n
assert P.fills_primary(trades, "yes", 0.40, 0, 20, T0, T1) == (14, T0 + 10)     # improved: queue 0
assert P.fills_primary(trades, "yes", 0.40, float("inf"), 20, T0, T1) == (2, T0 + 400)   # pessimistic: only through b
assert P.fills_primary(trades, "yes", 0.40, 10, 5, T0 + 60, T1) == (2, T0 + 400)   # the t0+10 print no longer eats the queue
assert P.fills_primary(trades, "yes", 0.40, 0, 20, T0 + 60, T1) == (6, T0 + 300)   # delayed: the t0+10 print is dropped
# NO side: a NO bid at 60c fills from YES takers at NO prices
ntr = [tr(T0 + 5, "yes", 0.40, 3), tr(T0 + 6, "yes", 0.39, 3)]   # NO 60c (at), NO 61c (above our 60c bid)
assert P.fills_primary(ntr, "no", 0.60, 1, 10, T0, T1) == (2, T0 + 5)
# optimistic queue: 2 left ahead after the t0+10 print; a sample at T0+50 shows only 1 resting at 40c, so the t0+300
# print (4) fills 3 after 1 ahead, then 2 below (primary: 2 + 2)
s_cut = [dict(ts=T0 + 50, book=bk([(0.40, 1)], [(0.55, 1)]))]
assert P.fills_optimistic(trades, "yes", 0.40, 10, 20, T0, T1, s_cut) == (5, T0 + 300)
assert P.fills_optimistic(trades, "yes", 0.40, 10, 20, T0, T1, []) == P.fills_primary(trades, "yes", 0.40, 10, 20, T0, T1)

# ---------- section 5: mids, fallbacks and the 30-minute age limit ----------
C = 2000000.0
def cd(end, b, a): return dict(end_period_ts=end, yes_bid=dict(close_dollars="%.4f" % b), yes_ask=dict(close_dollars="%.4f" % a), price={})
assert near(P.book_mid(bk([(0.40, 1)], [(0.50, 1)])), 0.45) and P.book_mid(bk([(0.40, 1)], [])) is None
assert P.book_mid(bk([(0.50, 1)], [(0.50, 1)])) is None   # bid = ask: no mid
cs = [cd(C - 1900, 0.10, 0.20), cd(C - 1700, 0.30, 0.40), cd(C + 60, 0.90, 0.95)]
assert near(P.candle_mid(cs, C), 0.35)                    # the last candle ending at or before, within 30 minutes
assert P.candle_mid([cd(C - 1801, 0.3, 0.4)], C) is None and near(P.candle_mid([cd(C - 1800, 0.3, 0.4)], C), 0.35)
assert P.candle_mid([cd(C - 10, 0.5, 0.5)], C) is None     # an invalid last candle gives no mid
bet = dict(side="no", cancel=C, samples={})
bet["samples"]["cancel"] = dict(ts=C, book=bk([(0.40, 1)], [(0.50, 1)]))
m, s = P.side_mid(bet, cs); assert near(m, 0.55) and s == "book@cancel"     # NO: 1 - YES mid
bet["samples"]["cancel"] = dict(ts=C, book=bk([], []))
m, s = P.side_mid(bet, cs); assert near(m, 0.65) and s == "candle@cancel"
old = [cd(C - 4000, 0.3, 0.4)]
bet["samples"]["after"] = dict(ts=C + 3600, book=bk([(0.20, 1)], [(0.70, 1)]))
m, s = P.side_mid(bet, old); assert near(m, 0.75) and s == "book@after"
bet["samples"].pop("after")
m, s = P.side_mid(bet, old + [cd(C + 3600 - 1000, 0.6, 0.7)]); assert near(m, 0.35) and s == "candle@after"
assert P.side_mid(bet, old + [cd(C + 3600 - 2000, 0.6, 0.7)]) == (None, None)   # older than 30 minutes: no mid
assert P.side_mid(dict(side="yes", cancel=C, samples={}), []) == (None, None)

# ---------- section 5: D for every case ----------
# both filled: maker 4 @ 41c (fee 0), taker 4 @ 45/46c + fees 0.04, mid 50c, n = 4
D, A, B, M, T = P.d_value(4, 4, 0.41, 0.0, 4, 1.82, 0.04, 0.50)
assert near(M, 4 * 0.09) and near(T, 2.0 - 1.82 - 0.04) and near(D, (M - T) / 4) and near(A, (1.82 + 0.04 - 1.64) / 4) and near(B, 0) and A > 0
# maker only (taker skipped): D = M / n, all in B
D, A, B, M, T = P.d_value(4, 2, 0.41, 0.0, 0, 0.0, 0.0, 0.50)
assert near(D, 2 * 0.09 / 4) and A == 0 and near(B, D) and T == 0
# taker only (maker unfilled): D = minus the taker's result per contract
D, A, B, M, T = P.d_value(4, 0, 0.41, 0.0, 4, 1.82, 0.04, 0.30)
assert M == 0 and near(D, -(1.2 - 1.86) / 4) and A == 0 and near(B, D)
# neither: D = 0 and the bet still counts
assert P.d_value(4, 0, 0.41, 0.0, 0, 0.0, 0.0, 0.50)[:3] == (0.0, 0.0, 0.0)
# partial: maker 2 of 4, taker 4: A on the 2 both bought, B the rest; exact D = A + B
D, A, B, M, T = P.d_value(4, 2, 0.41, 0.0, 4, 1.82, 0.04, 1.0)
assert near(A, 2 * (1.86 / 4 - 0.41) / 4) and near(D, A + B) and near(B, -(2 * 1.0 - 1.86 / 2) / 4)
# void: the cost comes back, each copy keeps minus its fee
D, A, B, M, T = P.d_value(4, 4, 0.41, 0.0, 4, 1.82, 0.04, None)
assert near(M, 0) and near(T, -0.04) and near(D, 0.01) and near(A, 0.01) and near(B, 0)
# maker fee on a non-quadratic series: fees.py's estimate, flagged unverified
assert P.maker_fee(0.41, 4, "quadratic") == (0.0, True)
f, ok = P.maker_fee(0.41, 4, "quadratic_with_maker_fees"); assert f > 0 and ok is False
assert P.maker_fee(0.41, 4, "something else")[0] is None
# live-matched subgroup (no-rain filter, fail closed)
assert P.live_matched(dict(side="yes", fc=None)) and P.live_matched(dict(side="no", fc=0.49, skip_no_from=0.5))
assert not P.live_matched(dict(side="no", fc=0.50, skip_no_from=0.5)) and not P.live_matched(dict(side="no", fc=None))

# ---------- identity: stored once, only before the first order time ----------
where("ident")
assert P.identity_problems()[0].startswith("no identity record")
rec, msg = P.freeze(now=P.FREEZE_BY)
assert rec is None and "closed" in msg and not os.path.exists(P.identity_path())
rec, msg = P.freeze(now=P.FREEZE_BY - 60); assert rec and P.identity_problems() == [], msg
assert P.freeze(now=P.FREEZE_BY - 30)[0] is None   # stored once
r = json.load(open(P.identity_path())); r["identity"]["file:research/plan23.py"] = "0" * 64; json.dump(r, open(P.identity_path(), "w"))
assert "file:research/plan23.py" in P.identity_problems()
assert quiet(P.sample, now=P.SAMPLE_FROM + 10)[0] == 3   # a code difference stops sampling

# ---------- a sample run against a fake Kalshi ----------
d = where("run")
assert P.freeze(now=P.FREEZE_BY - 60)[0]
TDB = os.path.join(d, "trial.db")
c = sqlite3.connect(TDB)
c.execute("create table trades(id integer primary key,ts real,ticker text,side text,price real,fair real,n integer,cost real,fee real,status text,result text,pnl real,version text,settled_ts real)")
c.execute("create table obs(ticker text,version text,ts real,fc real,mid real,result text,slices text,primary key(ticker,version))")
c.execute("create table decisions(ts real,strategy_id text,trade_ref text,p_model real)")
OPEN = ts("2026-12-10T01:00:00Z"); CLOSE = ts("2026-12-11T05:00:00Z"); CANCEL = CLOSE - 86400
rows = [(1, OPEN, "KXRAIN-26DEC10-NYC", "yes", 0.47, 4, "v3"),
        (2, OPEN, "KXRAIN-26DEC10-SEA", "no", 0.60, 3, "v3"),
        (3, OPEN - 3600, "KXRAIN-26DEC10-CHI", "yes", 0.30, 2, "v3"),       # first seen > 30 minutes later: late
        (4, OPEN, "KXRAIN-26DEC07-NYC", "yes", 0.30, 2, "v3"),              # market day before the test: not read
        (5, OPEN, "KXHIGHNY-26DEC10-B50", "yes", 0.30, 2, "v3"),            # temperature: not a rain bet
        (6, OPEN, "KXRAIN-26DEC10-MIA", "yes", 0.30, 2, "v2"),              # not v3
        (7, OPEN, "KXRAIN-26DEC10-DEN", "yes", 0.50, 2, "v3"),              # no ask: maker-only bucket
        (8, OPEN, "KXRAIN-26DEC10-BOS", "yes", 0.50, 2, "v3"),              # book read fails once, then works
        (9, OPEN, "KXRAIN-26DEC10-PHX", "yes", 0.50, 2, "v3")]              # book read always fails
c.executemany("insert into trades(id,ts,ticker,side,price,n,version) values (?,?,?,?,?,?,?)", rows)
c.execute("insert into decisions values (?,?,?,?)", (OPEN, "forecast_alpha.rain.v3", "trades:2", 0.55))
c.commit(); c.close()
calls = []
BOOKS = {"KXRAIN-26DEC10-NYC": b0, "KXRAIN-26DEC10-SEA": bk([(0.30, 4)], [(0.55, 6)]), "KXRAIN-26DEC10-DEN": bk([(0.30, 4)], []),
         "KXRAIN-26DEC10-BOS": bk([(0.30, 4)], [(0.55, 6)])}
FAILS = {"KXRAIN-26DEC10-BOS": 1, "KXRAIN-26DEC10-PHX": 10 ** 6}
NYC_TRADES = [tr(OPEN + 400, "no", 0.41, 3), tr(OPEN + 500, "no", 0.40, 5)]
def fake(path, params=None):
    calls.append(path)
    if path.endswith("/orderbook"):
        t = path.split("/")[2]
        if FAILS.get(t, 0) > 0:
            FAILS[t] -= 1; raise RuntimeError("HTTP 503 %s" % path)
        return {"orderbook_fp": {"yes_dollars": BOOKS[t]["yes"], "no_dollars": BOOKS[t]["no"]}}
    if path.startswith("/series/") and path.endswith("/candlesticks"):
        return {"candlesticks": [dict(cd(CANCEL - 60, 0.48, 0.52), extra="dropped")]}
    if path.startswith("/series/"):
        return {"series": {"fee_type": "quadratic"}}
    if path == "/markets/trades":
        assert params["min_ts"] in (int(OPEN + 120), int(OPEN + 130)) and params["max_ts"] == int(CANCEL) + 1
        return {"trades": NYC_TRADES if params["ticker"].endswith("NYC") else [], "cursor": ""}
    if path == "/markets":
        return {"markets": [dict(ticker=t, result="yes", status="finalized") for t in params["tickers"].split(",")]}
    if path.startswith("/markets/"):
        return {"market": dict(ticker=path.split("/")[2], close_time=iso(CLOSE), status="active", series_ticker="KXRAIN")}
    raise AssertionError(path)
P.http = fake
assert quiet(P.sample, now=P.SAMPLE_FROM - 1, trial_path=TDB)[0] == 0 and not calls   # before Dec 8 00:00 UTC
r, out = quiet(P.sample, now=OPEN + 120, trial_path=TDB)
assert r == 0, out
bets = P.load_bets()
assert sorted(bets, key=int) == ["1", "2", "3", "7", "8", "9"], sorted(bets)
assert bets["8"]["status"] == "pending" and bets["9"]["status"] == "pending" and bets["8"]["tries"] == 1   # retried later
dn = bets["7"]
assert dn["status"] == "ordered" and dn["taker_skip"] == "no ask" and dn["bucket"] == "maker-only" and dn["maker"]["price"] == 0.31
assert bets["3"]["status"] == "late" and "orderbook" not in " ".join(x for x in calls if "CHI" in x)
n1, n2 = bets["1"], bets["2"]
assert n1["status"] == "ordered" and n1["t0"] == OPEN + 120 and n1["cancel"] == CANCEL and n1["fee_type"] == "quadratic"
assert n1["maker"]["price"] == 0.41 and n1["taker"]["contracts"] == 4 and n1["bucket"] == "primary"
assert n2["fc"] == 0.55 and not P.live_matched(n2) and n2["skip_no_from"] == 0.5
assert n2["taker_skip"] == "ask above the paper price" and n2["bucket"] == "maker-only"   # NO ask 70c > 60c
calls[:] = []
assert quiet(P.sample, now=OPEN + 130, trial_path=TDB)[0] == 0 and not [x for x in calls if "NYC" in x]   # read once
bets = P.load_bets()
assert bets["8"]["status"] == "ordered" and bets["8"]["t0"] == OPEN + 130 and bets["9"]["status"] == "pending"
assert P.next_due(now=OPEN + 140) == (0, 0)   # a pending first read is due at once
quiet(P.sample, now=OPEN + 120 + 1800 + 5, trial_path=TDB)
bets = P.load_bets()
assert set(bets["1"]["samples"]) == {"s1"} and bets["9"]["status"] == "failed read" and "order book failed" in bets["9"]["why"]
assert P.next_due(now=OPEN + 1926) == (4, 4)   # BOS's first 30-minute sample at t0 + 30 minutes
quiet(P.sample, now=OPEN + 120 + 3 * 1800 + 5, trial_path=TDB)   # s2 skipped, s3 taken
b = P.load_bets()["1"]; assert set(b["samples"]) == {"s1", "s3"} and b["missed"] == ["s2"], b
quiet(P.sample, now=CANCEL - 301, trial_path=TDB)   # the cancel-time window opens 5 minutes before the cancel time
b = P.load_bets()["1"]; assert "cancel" not in b["samples"] and "s7" in b["samples"], b
quiet(P.sample, now=CANCEL - 30, trial_path=TDB)
b = P.load_bets()["1"]; assert b["samples"]["cancel"]["ts"] == CANCEL - 30 and set(b["missed"]) >= {"s2", "s4", "s5", "s6"}, b
assert "cancel" in P.load_bets()["2"]["samples"]
quiet(P.sample, now=CANCEL + 3600 + 400, trial_path=TDB)   # +60 sample missed by 6+ minutes
b = P.load_bets()["1"]; assert "after" in b["missed"] and "after" not in b["samples"]
assert not os.path.exists(P.dpath("fills", "1.json"))   # trades and candles wait 70 minutes after the cancel time
quiet(P.sample, now=CANCEL + 4200, trial_path=TDB)
fx = json.load(open(P.dpath("fills", "1.json")))
assert len(fx["trades"]) == 2 and "extra" not in fx["candles"][0]
assert P.fills_rule("primary", fx, P.load_bets()["1"], P.load_bets()["1"]["maker"]) == (4, OPEN + 400)
quiet(P.sample, now=CLOSE + 10, trial_path=TDB)
assert json.load(open(P.dpath("results.json")))["KXRAIN-26DEC10-NYC"]["result"] == "yes"
_, st = quiet(P.status)
assert "6 bets" in st and "maker orders with a fill" in st and "$" not in st and "mean" not in st and "D " not in st, st
assert quiet(P.score, now=P.SCORE_FROM - 1)[1].startswith("PLAN23 is scored from")
P.http = boom

# ---------- the score: synthetic bets written directly ----------
def synth(name, days=20, per=4, late=0, unresolved=0, gain=0.03, mode=None, void=0):
    where(name); assert P.freeze(now=P.FREEZE_BY - 60)[0]
    bets = {}; res = {}; i = 0
    import random
    rnd = random.Random(7)
    for k in range(days):
        day = datetime(2026, 12, 8 + k % 24, tzinfo=timezone.utc) if k < 24 else datetime(2027, 1, k - 23, tzinfo=timezone.utc)
        tag = day.strftime("%y%b%d").upper()
        for j in range(per):
            i += 1; t = "KXRAIN-%s-C%d" % (tag, j); t0 = day.timestamp() + 3600; cancel = t0 + 4 * 3600
            b = dict(id=i, ts=t0 - 60, ticker=t, side="yes", price=0.50, n=4, fc=0.6, skip_no_from=0.5, status="ordered",
                     bucket="primary", fee_type="quadratic", t0=t0, cancel=cancel, close=cancel + 86400, series="KXRAIN",
                     maker=dict(price=rnd.choice([0.43, 0.44, 0.45]) if mode == "evidence" else 0.45, queue=0.0, kind="improved", why=None),
                     taker=dict(contracts=4, cost=4 * 0.48, fee=core.fee(0.48, 4), levels=[]), taker_skip=None, missed=[],
                     samples={"cancel": dict(ts=cancel, book=bk([(0.48 + gain * (j % 2), 9)], [(0.48 - gain * (j % 2), 9)]))})
            if mode == "less":   # the taker copies lose overnight: the unfilled maker orders "win" by not betting
                mid = rnd.uniform(0.25, 0.35)
                b["samples"]["cancel"]["book"] = bk([(round(mid - 0.01, 4), 9)], [(round(1 - mid - 0.01, 4), 9)])
            filled = mode == "evidence" or (j % 2 == 0)
            trs = [tr(t0 + 60, "no", 0.42, 4)] if filled else []
            if i <= late: b = dict(id=i, ts=t0, ticker=t, side="yes", price=0.5, n=4, status="late")
            bets[str(i)] = b
            P.jsonio.save(P.dpath("fills", "%d.json" % i), dict(trades=trs, candles=[]))
            if i > unresolved: res[t] = dict(result="yes" if rnd.random() < 0.5 else "no", status="finalized")
            if unresolved < i <= unresolved + void: res[t] = dict(result="void", status="finalized")
    i += 1   # one maker-only bucket bet, reported on its own
    bets[str(i)] = dict(bets["%d" % (late + 1)], id=i, bucket="maker-only", taker=dict(contracts=0, cost=0.0, fee=0.0, levels=[]),
                        taker_skip="ask above the paper price")
    P.jsonio.save(P.dpath("fills", "%d.json" % i), dict(trades=[], candles=[]))
    P.save_bets(bets); P.jsonio.save(P.dpath("results.json"), res)
synth("score")
assert quiet(P.score, now=P.SCORE_FROM - 1)[0] == 1 and not os.path.exists(os.path.join(P.OUT, "plan23_result.json"))
r, out = quiet(P.score, now=P.SCORE_FROM + 10)
assert r == 0, out
R = json.load(open(os.path.join(P.OUT, "plan23_result.json")))
pm = R["primary_mark_to_market"]
assert R["floor"] == dict(ok=True, counted_bets=80, with_maker_fill=40, market_days=20), R["floor"]
assert R["missing"]["left_out"] == 0 and R["exploratory"]["maker_only_bucket"]["bets"] == 1
assert pm["days"] == 20 and pm["n"] == 80 and near(pm["mean"], pm["A_mean"] + pm["B_mean"], 1e-12)
assert R["verdict"] in (P.V_EVIDENCE, P.V_LESS, P.V_NOISY) and "no edge exists" not in R["wording"].lower()
assert R["secondary_settled"]["passes"] is False and "passes" not in R["exploratory"]["live_matched"]
lmr = R["exploratory"]["live_matched"]
assert "passes" not in lmr["settled"] and near(lmr["mean"], lmr["A_mean"] + lmr["B_mean"], 1e-12) and "A_mean" in lmr["settled"]
assert R["primary_mark_to_market"]["bootstrap"]["days"] == 20 and set(R["exploratory"]["fill_rules"]) == {"optimistic", "pessimistic", "delayed", "touch"}
assert near(R["exploratory"]["fill_rate"]["all"], 0.5)
# the verdict follows the day-clustered t only: recompute it here
assert pm["passes"] == (pm["t"] is not None and pm["t"] >= P.P7.t_quantile(0.025, 19))
want = P.V_EVIDENCE if pm["passes"] and pm["B_mean"] <= pm["A_mean"] else (P.V_LESS if pm["passes"] else P.V_NOISY)
assert R["verdict"] == want, (R["verdict"], pm)
assert quiet(P.score, now=P.SCORE_FROM + 20)[1].startswith("plan23_result.json exists")   # scored once
# the missing-data rule: 9 late of 80 eligible = 11% > 10% -> NOT TESTABLE
synth("missing", late=9)
quiet(P.score, now=P.SCORE_FROM + 10)
R = json.load(open(os.path.join(P.OUT, "plan23_result.json")))
assert R["verdict"] == P.V_NT and R["missing"]["left_out"] == 9 and R["missing"]["eligible"] == 80 and R["missing"]["by_reason"] == {"late": 9}
assert "Too few or too noisy to tell" in R["wording"] and "Fill rate" in R["wording"]
synth("missing8", late=8)   # 8 of 80 = 10%: not more than 10%, so the rule does not apply
quiet(P.score, now=P.SCORE_FROM + 10)
R = json.load(open(os.path.join(P.OUT, "plan23_result.json")))
assert R["missing"]["share"] == 0.1 and (R["verdict"] != P.V_NT or not R["floor"]["ok"])
# the floor: 14 market days -> NOT TESTABLE
synth("floor", days=14, per=6)
quiet(P.score, now=P.SCORE_FROM + 10)
R = json.load(open(os.path.join(P.OUT, "plan23_result.json")))
assert R["verdict"] == P.V_NT and not R["floor"]["ok"] and "below the floor" in R["wording"]
# no mid: a counted bet without the cancel-time book or a candle is left out as "no mid"
synth("nomid")
bets = P.load_bets(); bets["5"]["samples"] = {}; P.save_bets(bets)
quiet(P.score, now=P.SCORE_FROM + 10)
assert json.load(open(os.path.join(P.OUT, "plan23_result.json")))["missing"]["by_reason"] == {"no mid": 1}
# results: before the backstop the score waits; from it, unresolved bets leave the settled secondary only
synth("backstop", unresolved=3)
r, out = quiet(P.score, now=P.SCORE_FROM + 10)
assert r == 1 and "waiting for 3" in out and not os.path.exists(os.path.join(P.OUT, "plan23_result.json"))
assert quiet(P.auto_score, now=P.SCORE_FROM + 10)[0] == 0 and not os.path.exists(os.path.join(P.OUT, "plan23_result.json"))
assert quiet(P.auto_score, now=P.SCORE_FROM - 10)[0] == 0 and not os.path.exists(os.path.join(P.OUT, "plan23_result.json"))
r, out = quiet(P.score, now=P.BACKSTOP)
R = json.load(open(os.path.join(P.OUT, "plan23_result.json")))
assert r == 0 and R["floor"]["counted_bets"] == 80 and R["secondary_settled"]["n"] == 77 and R["secondary_settled"]["left_out_unresolved"] == 3
assert R["primary_mark_to_market"]["n"] == 80
# the verdicts that can be forced: limit-order evidence (a better price on contracts both copies bought)...
synth("evidence", mode="evidence")
quiet(P.score, now=P.SCORE_FROM + 10)
R = json.load(open(os.path.join(P.OUT, "plan23_result.json"))); pm = R["primary_mark_to_market"]
assert R["verdict"] == P.V_EVIDENCE and pm["passes"] and pm["B_mean"] <= pm["A_mean"] and near(pm["B_mean"], 0, 1e-12), (R["verdict"], pm)
assert R["wording"].startswith("Limit-order evidence")
# ...and "better only by betting less" (the pass comes from the taker bets the maker orders did not make)
synth("less", mode="less")
quiet(P.score, now=P.SCORE_FROM + 10)
R = json.load(open(os.path.join(P.OUT, "plan23_result.json"))); pm = R["primary_mark_to_market"]
assert R["verdict"] == P.V_LESS and pm["passes"] and pm["B_mean"] > pm["A_mean"] and R["wording"].startswith("Better only by betting less"), (R["verdict"], pm)
ad = R["exploratory"]["adverse_selection"]; assert ad["filled"] == 40 and ad["unfilled"] == 40 and ad["taker_result_filled_minus_unfilled"] is not None
# a void result goes through the score: settled, each copy keeps minus its fee
synth("void", void=2)
quiet(P.score, now=P.SCORE_FROM + 10)
R = json.load(open(os.path.join(P.OUT, "plan23_result.json")))
assert R["secondary_settled"]["n"] == 80 and R["secondary_settled"]["left_out_unresolved"] == 0
vb = P.load_bets()["1"]; vb = dict(vb, day="x")
e = P.evaluate(vb, json.load(open(P.dpath("fills", "1.json"))), 0.5, ("void", None))
assert e["cm"] == 4 and near(e["Ms"], 0) and near(e["Ts"], -core.fee(0.48, 4)) and near(e["Ds"], core.fee(0.48, 4) / 4)
# the adverse-selection "unfilled" group holds only placed maker orders
synth("noplace")
bets = P.load_bets()
for k in ("2", "4"): bets[k]["maker"] = dict(price=None, queue=0.0, kind=None, why="side has no bid")
P.save_bets(bets); quiet(P.score, now=P.SCORE_FROM + 10)
assert json.load(open(os.path.join(P.OUT, "plan23_result.json")))["exploratory"]["adverse_selection"]["unfilled"] == 38
where("none"); assert P.next_due(now=0) == (300, -1)   # nothing scheduled

# ---------- plan23's own http(): Kalshi's public host only, safe tickers, no redirects, non-JSON is an error ----------
P.http = REAL_HTTP
seen = []
class Resp:
    def __init__(self, code, body=None, bad=False): self.status_code, self.body, self.bad, self.headers = code, body, bad, {}
    def json(self):
        if self.bad: raise ValueError("not JSON")
        return self.body
answers = []
def fget(url, params=None, headers=None, timeout=None, allow_redirects=True):
    seen.append(dict(url=url, params=params, headers=headers, allow_redirects=allow_redirects)); return answers.pop(0)
P._transport = lambda: (fget, OSError)
sl = []
answers[:] = [Resp(200, {"ok": 1})]
assert P.http("/markets/KXRAIN-26DEC10-NYC/orderbook", sleep=sl.append) == {"ok": 1}
assert seen[-1]["allow_redirects"] is False and seen[-1]["url"] == "https://api.elections.kalshi.com/trade-api/v2/markets/KXRAIN-26DEC10-NYC/orderbook"
assert seen[-1]["headers"] == {"User-Agent": "tradebot-paper-research/1.0"}
answers[:] = [Resp(200, bad=True)]
try: P.http("/series/KXRAIN", sleep=sl.append); raise AssertionError("non-JSON accepted")
except RuntimeError as ex: assert "non-JSON" in str(ex)
answers[:] = [Resp(302)]
try: P.http("/markets/KXRAIN-26DEC10-NYC", sleep=sl.append); raise AssertionError("redirect followed")
except RuntimeError as ex: assert "302" in str(ex)
answers[:] = [Resp(503), Resp(200, {"x": 2})]
assert P.http("/markets/trades", dict(ticker="KXRAIN-26DEC10-NYC", min_ts=1), sleep=sl.append) == {"x": 2}
n_before = len(seen)
for bad_path, prm in (("/markets/kxrain-26dec10-nyc", None), ("/markets/KXRAIN-26DEC10-NYC/../../portfolio/orders", None),
                      ("/markets/A?x=1", None), ("/portfolio/orders", None), ("https://evil.example/markets", None),
                      ("/markets", dict(tickers="KXRAIN-26DEC10-NYC,bad ticker")), ("/markets/trades", dict(ticker="X&y=1"))):
    try: P.http(bad_path, prm, sleep=sl.append); raise AssertionError("accepted %s" % bad_path)
    except RuntimeError: pass
assert len(seen) == n_before   # refused before any request
# a bad answer during a pass never aborts it: a non-JSON t0 book read leaves the bet pending
where("badjson"); assert P.freeze(now=P.FREEZE_BY - 60)[0]
answers[:] = [Resp(200, {"market": dict(close_time=iso(CLOSE), status="active", series_ticker="KXRAIN")}),
              Resp(200, {"series": {"fee_type": "quadratic"}}), Resp(200, bad=True)]
c = sqlite3.connect(os.path.join(BASE, "badjson", "t.db"))
c.execute("create table trades(id integer primary key,ts real,ticker text,side text,price real,n integer,version text)")
c.execute("insert into trades values (1,?,?,?,?,?,?)", (OPEN, "KXRAIN-26DEC10-NYC", "yes", 0.47, 4, "v3")); c.commit(); c.close()
P.MIN_GAP = 0.0
r, out = quiet(P.sample, now=OPEN + 60, trial_path=os.path.join(BASE, "badjson", "t.db"))
assert r == 0 and P.load_bets()["1"]["status"] == "pending" and "non-JSON" in P.load_bets()["1"]["why"], out
P.http = boom
shutil.rmtree(BASE, ignore_errors=True)
print("PLAN23 tests passed")
