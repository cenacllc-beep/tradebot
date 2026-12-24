"""research/plan28.py scorer (PLAN28 sections 2-4a), offline: made-up ECMWF runs, Kalshi markets and candles."""
import json, os, shutil, sys
from datetime import date, datetime, timedelta, timezone
WORK, OUT = sys.argv[1], sys.argv[2]
sys.path[:0] = [WORK, os.path.join(WORK, "research")]
os.makedirs(OUT, exist_ok=True)
import plan28 as E
P11, P20, P7 = E._helpers()

# fake root with weather.py and run files
ROOTF = os.path.join(OUT, "root")
shutil.rmtree(ROOTF, ignore_errors=True)
os.makedirs(os.path.join(ROOTF, "research", "results", "plan28"))
shutil.copy(os.path.join(WORK, "weather.py"), ROOTF)
codes = E.rain_codes(ROOTF)
assert codes["KORD"] == "CHI" and len(codes) == 35
E.RESULT = os.path.join(OUT, "plan28_result")
for ext in (".json", ".md"):
    if os.path.exists(E.RESULT + ext):
        os.remove(E.RESULT + ext)

# interpolation and the forecast
assert E.tp_at({"12": 0.0, "24": 6.0}, 18) == 3.0 and E.tp_at({"12": 0.0, "24": 6.0}, 30) is None
d = E.FIRST_DAY
close = (datetime(d.year, d.month, d.day, 6, tzinfo=timezone.utc) + timedelta(days=1)).timestamp()   # day 06:00Z to 06:00Z next day
m = dict(ticker="KXRAIN-26DEC25-CHI", city="CHI", day=d, start=close - 86400, close=close, hist=False, result="yes")
def run(n_rain, n=50, lm="2026-12-24T19:40:00+00:00", aifs_rain=True):
    # base = Dec 24 12z; day = hours 18..42
    ens = {}
    for step in E.ENS_STEPS:
        ens[str(step)] = {str(i): (0.0 if step <= 18 else (2.0 if i <= n_rain else 0.1)) for i in range(1, n + 1)}
    ai = {str(s): (0.0 if s <= 18 else (3.0 if aifs_rain else 0.1)) for s in E.AIFS_STEPS}
    return dict(ens={"CHI": ens}, aifs={"CHI": ai}, last_modified={"ens/12": lm})
p, ai, why = E.forecast(m, run(30))
assert why == "ok" and abs(p - 0.6) < 1e-9 and ai is True
assert E.forecast(m, run(30, n=39))[2].startswith("fewer than")
assert E.forecast(m, run(30, lm="2026-12-25T00:51:00+00:00"))[2] == "run published after the decision time"
assert E.forecast(m, None)[2] == "no run stored"
r_nolm = run(30); r_nolm["last_modified"] = {"ens/12": None}
assert E.forecast(m, r_nolm)[2] == "run publish time unknown"
r_nolm["last_modified"] = {}
assert E.forecast(m, r_nolm)[2] == "run publish time unknown"

# the rules: edge >= fee + 2c
t = E.trades(m, 0.60, (0.40, 0.45))          # YES ask 45c, edge 15c -> follow YES; A buys NO at 60c
assert t["F"]["side"] == "yes" and t["F"]["price"] == 0.45 and t["F"]["win"] == 1
assert t["A"]["side"] == "no" and abs(t["A"]["price"] - 0.60) < 1e-9 and "AL" not in t
assert abs(t["F"]["profit"] - (1 - 0.45 - E.fee(0.45))) < 1e-9 and t["F"]["breakeven"] == 0.45 + E.fee(0.45)
t2 = E.trades(dict(m, result="no"), 0.40, (0.10, 0.12))   # NO ask 90c, YES ask 12c: edge YES 28c -> F YES (long shot) -> AL NO
assert t2["F"]["side"] == "yes" and t2["AL"]["side"] == "no" and t2["AL"]["win"] == 1
assert E.trades(m, 0.46, (0.40, 0.45)) == {}       # edge 1c: no signal
assert E.fee(0.45) == 0.02 and E.fee(0.90) == 0.01

# markets: first by ticker per (city, day), early starts and outside days dropped
def fake_pages(path, params, key):
    if path == "/historical/markets":
        return []
    rules = lambda code: "If the amount of rain at Chicago (%s) ..." % code
    mk = lambda t, code, cl, res="yes": dict(ticker=t, rules_primary=rules(code), close_time=cl, result=res)
    iso = lambda ts: datetime.fromtimestamp(ts, timezone.utc).isoformat().replace("+00:00", "Z")
    if params.get("status") == "open":
        return [mk("KXRAIN-26DEC27-ATL", "CLIATL", iso(close + 2 * 86400), res="")]      # still open: kept, no result
    return [mk("KXRAIN-26DEC25-CHI", "CLIORD", iso(close)), mk("KXRAIN-26DEC25-CHIB", "CLIORD", iso(close)),
            mk("KXRAIN-26DEC28-AUS", "CLIAUS", None), mk("KXRAIN-26DEC28-AUSB", "CLIAUS", iso(close + 3 * 86400)),
            mk("KXRAIN-26DEC25-XXX", "CLIZZZ", iso(close)), mk("KXRAIN-26DEC24-CHI", "CLIORD", iso(close - 86400)),
            mk("KXRAIN-26DEC26-CHI", "CLIORD", iso(datetime(2026, 12, 27, 0, 30, tzinfo=timezone.utc).timestamp()))]
P11.kalshi_pages = fake_pages
ms, counts = E.list_markets(codes)
assert [x["ticker"] for x in ms] == ["KXRAIN-26DEC25-CHI", "KXRAIN-26DEC27-ATL"], ms
assert ms[1]["result"] is None
assert counts["no_close_time"] == 1 and "KXRAIN-26DEC28-AUSB" not in [x["ticker"] for x in ms]   # the first by ticker, then excluded
assert counts["duplicates"] == 2 and counts["not_in_table"] == 1 and counts["outside"] == 1 and counts["early_start"] == 1

# the price: the candle ending at 00:51, else the latest ending 00:46-00:51
t51 = E.decision_ts(d) + 60
def fake_http(path, q):
    assert "/series/KXRAIN/markets/KXRAIN-26DEC25-CHI/candlesticks" == path
    return dict(candlesticks=[dict(end_period_ts=t51 - 120, yes_bid=dict(close_dollars="0.30"), yes_ask=dict(close_dollars="0.33")),
                              dict(end_period_ts=t51 + 60, yes_bid=dict(close_dollars="0.50"), yes_ask=dict(close_dollars="0.52"))])
P11.http_kalshi = fake_http
P11.ohlc_field = lambda o, k: float(o["close_dollars"]) if o else None
assert E.quote_at(ms[0]) == (0.30, 0.33)                     # the later candle (after 00:51) is never used
def broken_http(path, q):
    raise OSError("404 after retries")
P11.http_kalshi = broken_http
assert E.quote_at(ms[0]) == "candles unavailable"
P11.http_kalshi = fake_http

# favorites split
fs = E.favorites_split([dict(price=0.9, won=False, profit=-0.91, p_side=0.3, aifs_side=False),
                        dict(price=0.9, won=True, profit=0.09, p_side=0.8, aifs_side=True)])
assert fs["ensemble_disagrees"]["lost"] == 1 and fs["ensemble_agrees"]["lost"] == 0 and fs["all"]["bets"] == 2

# the score end to end on 30 made-up days x 6 cities (not due, waits, then stores once)
cities = ["CHI", "ATL", "AUS", "BOS", "DAL", "DEN"]
inv = {v: k for k, v in codes.items()}
markets = []
import random
rng = random.Random(1)
for i in range(30):
    dd = E.FIRST_DAY + timedelta(days=i)
    base_close = datetime(dd.year, dd.month, dd.day, 6, tzinfo=timezone.utc).timestamp() + 86400
    rd = dd - timedelta(days=1)
    rf = dict(ens={}, aifs={}, last_modified={"ens/12": (datetime(rd.year, rd.month, rd.day, 19, 40, tzinfo=timezone.utc)).isoformat()})
    for c in cities:
        n_rain = rng.randint(0, 50)
        rf["ens"][c] = {str(s): {str(j): (0.0 if s <= 18 else (2.0 if j <= n_rain else 0.0)) for j in range(1, 51)} for s in E.ENS_STEPS}
        rf["aifs"][c] = {str(s): (0.0 if s <= 18 else (1.0 if n_rain > 25 else 0.0)) for s in E.AIFS_STEPS}
        res = "yes" if rng.random() < n_rain / 50.0 else "no"
        markets.append(dict(ticker="KXRAIN-%s-%s" % (dd.strftime("%y%b%d").upper(), c), city=c, day=dd, start=base_close - 86400,
                            close=base_close, hist=False, result=res, _q=(round(rng.uniform(0.02, 0.9), 2),)))
    with open(os.path.join(ROOTF, "research", "results", "plan28", "ecmwf_%s12.json" % rd.strftime("%Y%m%d")), "w") as f:
        json.dump(rf, f)
E.list_markets = lambda codes: (markets, dict(listed=len(markets)))
def fake_quote(mm):
    b = mm["_q"][0]
    return (b, round(b + 0.03, 2)) if b + 0.03 < 1 else None
E.quote_at = fake_quote
log = []
assert E.score(ROOTF, today=E.LAST_DAY + timedelta(days=7), log=log.append) is None and "not due" in log[-1]
markets[0]["result"] = None
assert E.score(ROOTF, today=E.LAST_DAY + timedelta(days=8), log=log.append) is None and "waiting" in log[-1]
rec = E.score(ROOTF, today=E.LAST_DAY + timedelta(days=15), log=log.append)
assert rec is not None and set(rec["verdicts"]) == {"F", "A", "AL"}
assert all(v.startswith("not testable") or v in ("edge shown", "no edge shown") for v in rec["verdicts"].values())
assert rec["left_out"].get("no result by the score") == 1 and len(rec["left_out_tickers"]["no result by the score"]) == 1
assert set(rec["code_sha256"]) == {"research/plan28.py", "research/PLAN28.md"}
assert rec["accuracy"]["markets"] > 100 and "calibration" in rec["accuracy"] and rec["favorites"]["all"]["bets"] >= 0
assert os.path.exists(E.RESULT + ".md")
assert E.score(ROOTF, today=E.LAST_DAY + timedelta(days=20), log=log.append) is None and "already stored" in log[-1]

# Holm path with enough trades: made-up rows
rows = [dict(day=str(E.FIRST_DAY + timedelta(days=i % 30)), ticker="T%d" % i, side="yes", price=0.5, fee=0.02, win=i % 2,
             profit=(i % 2) - 0.52, breakeven=0.52) for i in range(200)]
ts = {"F": dict(E.test_one(rows), _rows=rows), "A": dict(E.test_one(rows[:10]), _rows=rows[:10]), "AL": dict(E.test_one(rows), _rows=rows)}
pool = {(r["day"], 10): [0.48, -0.52] for r in rows}
v = E.verdicts(ts, sorted({r["day"] for r in rows}), pool)
assert v["F"] == "no edge shown" and v["A"].startswith("not testable")

src = open(os.path.join(WORK, "research", "plan28.py"), encoding="utf-8").read()
for bad in ("import live", "/portfolio", "insert into", "sqlite3"):
    assert bad not in src, bad
print("test_plan28: all passed")
