"""research/plan26.py (PLAN26: limit orders on 15-minute markets, the model's long shots and the favorites), offline."""
import json, os, sys
from datetime import date, timedelta
WORK, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, WORK)
sys.path.insert(0, os.path.join(WORK, "research"))
import plan26 as Q
P20 = Q.P20
os.makedirs(OUT, exist_ok=True)

# the period: Nov 1 .. Nov 25 La Paz only (Nov 26 on was seen by live20)
assert Q.PERIOD == (date(2026, 11, 1), date(2026, 11, 25))
assert Q.allowed_close(P20.lapaz_start(date(2026, 11, 1)) + 60)
assert not Q.allowed_close(P20.lapaz_start(date(2026, 11, 26)) + 60)
assert not Q.allowed_close(P20.lapaz_start(date(2026, 10, 31)) + 60)
try:
    Q.fetch_candles(dict(ticker="KXSOL15M-X", close=P20.lapaz_start(date(2026, 11, 30)), open=0)); raise AssertionError
except ValueError:
    pass

# order price: bid + 1c with a 2c+ spread, else join
assert Q.order_price(0.05, 0.08) == (0.06, False) and Q.order_price(0.93, 0.94) == (0.93, True)


def rec(yb, ya, ybh=None, ybl=None, yah=None, yal=None, vol=5.0):
    return [yb, ya, ybh if ybh is not None else yb, ybl if ybl is not None else yb,
            yah if yah is not None else ya, yal if yal is not None else ya, None, vol, 100.0]


# fills: improved needs ask low <= q; joined needs q - 1c; volume needed; NO side uses 1 - YES bid high
cs = {"3": rec(0.05, 0.08), "4": rec(0.05, 0.08, yal=0.06), "5": rec(0.05, 0.08)}
assert Q.filled(cs, 3, "yes", 0.06, False) and not Q.filled(cs, 4, "yes", 0.06, False)
cs = {"3": rec(0.05, 0.08), "4": rec(0.05, 0.08, yal=0.06, vol=0.0)}
assert not Q.filled(cs, 3, "yes", 0.06, False) and Q.filled(cs, 3, "yes", 0.06, False, need_volume=False)
cs = {"3": rec(0.93, 0.94), "4": rec(0.93, 0.94, yal=0.93)}
assert not Q.filled(cs, 3, "yes", 0.93, True)        # joined: the ask must trade through
cs["5"] = rec(0.91, 0.92, yal=0.92)
assert Q.filled(cs, 3, "yes", 0.93, True)
cs = {"3": rec(0.04, 0.06), "4": rec(0.04, 0.06, ybh=0.06)}   # NO ask low = 1 - 0.06 = 0.94
assert Q.filled(cs, 3, "no", 0.94, False) and not Q.filled(cs, 3, "no", 0.93, False)
assert not Q.filled({"3": rec(0.05, 0.08)}, 3, "yes", 0.06, False)     # no later candle: never

# a model whose p is about 1 (intercept 10) or about 0 (intercept -10)
n = len(P20.input_names([]))
k = len(P20.CONT)


def model(icpt):
    return dict(series=[], mean=[0.0] * k, sd=[1.0] * k, coef=[0.0] * n, intercept=icpt)


def mk(ticker, result, cs, open_=1797000000):
    return dict(ticker=ticker, close=open_ + 900, open=open_, result=result, c=cs)


# a window: the YES side is a favorite at 95c in candle 2; the NO side a long shot at 5c in candle 2
w = {"1": rec(0.40, 0.42), "2": rec(0.93, 0.95), "3": rec(0.93, 0.95, yal=0.94), "4": rec(0.93, 0.95)}
o = Q.window_orders(date(2026, 11, 5), "KXSOL15M", "crypto", [mk("KXSOL15M-A", "yes", w)], model(10.0))
assert set(o) == {"F", "L"}, o
assert o["F"]["side"] == "yes" and o["F"]["q"] == 0.94 and o["F"]["filled"] and abs(o["F"]["profit"] - (1 - 0.94) / 0.94) < 1e-6
assert o["L"]["side"] == "no" and o["L"]["q"] == 0.06 and o["L"]["filled"] is False   # NO ask low never reaches 6c
assert o["F"]["taker_profit"] < o["F"]["profit"]
o = Q.window_orders(date(2026, 11, 5), "KXSOL15M", "crypto", [mk("KXSOL15M-A", "yes", w)], model(-10.0))
assert set(o) == {"F"}, o           # the model's p is too low for L
# a candle without 0 < bid < ask, or a missing candle, is never a decision
o = Q.window_orders(date(2026, 11, 5), "KXSOL15M", "crypto", [mk("KXSOL15M-A", "yes", {"2": rec(0.0, 0.95)})], model(10.0))
assert not o
# one order per arm per window: the first candle that passes
w2 = {"2": rec(0.93, 0.95), "5": rec(0.90, 0.92), "6": rec(0.89, 0.91, yal=0.90)}
o = Q.window_orders(date(2026, 11, 5), "KXSOL15M", "crypto", [mk("KXSOL15M-A", "yes", w2)], model(-10.0))
assert o["F"]["m"] == 2

# statistics: Holm with bootstrap, Poisson-binomial and best-day conditions; floors
PDAYS = [str(d) for d in Q.P.days_of(*Q.PERIOD)]
rows = [dict(day=PDAYS[i % 25], profit=0.02 + (0.001 if i % 3 else -0.001), win=1, breakeven=0.5) for i in range(400)]
st = Q.stats(rows)
assert st["days"] == 25 and st["t"] > 2
lows = {"L": {0.0125: Q.boot_lower(rows, 0.0125, draws=500), 0.025: Q.boot_lower(rows, 0.025, draws=500)}}
lows["F"] = lows["L"]
assert lows["L"][0.0125] > 0
pb = P20.pb_tail(rows, key="breakeven")
nb = Q.without_best_day(rows)
v = Q.verdicts({"L": st, "F": st}, lows, {"L": pb, "F": pb}, {"L": nb, "F": nb})
assert v == {"L": "edge shown", "F": "edge shown"}, v
v = Q.verdicts({"L": st, "F": st}, lows, {"L": 0.5, "F": pb}, {"L": nb, "F": nb})
assert v["L"] == "no edge shown"
small = dict(st, fills=100)
v = Q.verdicts({"L": small, "F": st}, lows, {"L": pb, "F": pb}, {"L": nb, "F": nb})
assert v["L"].startswith("not testable")
assert Q.without_best_day([dict(day="a", profit=5.0), dict(day="b", profit=-0.1)]) == -0.1

# Holm ranks by p: the arm with the smaller p is judged first (at 1.25%)
stL, stF = dict(st, p=0.02), dict(st, p=0.001)
v = Q.verdicts({"L": stL, "F": stF}, lows, {"L": pb, "F": pb}, {"L": nb, "F": nb})
assert v == {"F": "edge shown", "L": "edge shown"}, v          # F at 1.25%, then L at 2.5%
v = Q.verdicts({"L": dict(st, p=0.03), "F": stF}, lows, {"L": pb, "F": pb}, {"L": nb, "F": nb})
assert v == {"F": "edge shown", "L": "no edge shown"}, v
# an untestable arm ranked first stops Holm (conservative, section 3)
v = Q.verdicts({"L": dict(st, p=0.001, fills=10), "F": dict(st, p=0.002)}, lows, {"L": pb, "F": pb}, {"L": nb, "F": nb})
assert v["L"].startswith("not testable") and v["F"] == "no edge shown", v

# order of decisions across markets: ticker order, YES before NO; the taker comparison uses candle m + 1
wa = {"2": rec(0.93, 0.95), "3": rec(0.92, 0.96, yal=0.92)}
wb = {"2": rec(0.93, 0.95), "3": rec(0.93, 0.95)}
o = Q.window_orders(date(2026, 11, 5), "KXSOL15M", "crypto", [mk("KXSOL15M-B", "yes", wb), mk("KXSOL15M-A", "no", wa)][::-1], model(-10.0))
assert o["F"]["ticker"] == "KXSOL15M-A" and o["F"]["side"] == "yes"
fee96 = __import__("math").ceil(0.07 * 1 * 0.96 * 0.04 * 100 - 1e-9) / 100
assert abs(o["F"]["taker_profit"] - ((0 - 0.96) - fee96) / 0.96) < 1e-6   # bought at m+1's 96c ask, lost
assert Q.band(dict(ask=0.95)) == "94-97c" and Q.band(dict(ask=0.02)) == "1-2c"

# the format check: a market outside its day or without a yes/no result blocks the score
d0 = date(2026, 11, 3)
good = {("KXSOL15M", d0): dict(markets=[dict(ticker="KXSOL15M-A", close=P20.lapaz_start(d0) + 900, result="yes", c={"2": rec(0.5, 0.4)})])}
fc = Q.format_check(good)
assert not fc["problems"] and fc["crossed_candles"] == 1 and fc["markets"] == 1
bad = {("KXSOL15M", d0): dict(markets=[dict(ticker="KXSOL15M-A", close=P20.lapaz_start(d0 + timedelta(days=1)) + 900, result="yes")])}
assert Q.format_check(bad)["problems"]

# freeze once; identity changes are caught
ip = os.path.join(OUT, "id.json")
r, msg = Q.freeze(WORK, ip)
assert r and Q.identity_problems(WORK, ip) == []
assert Q.freeze(WORK, ip)[0] is None
j = json.load(open(ip)); j["identity"]["research/plan26.py"] = "0" * 64; json.dump(j, open(ip, "w"))
assert Q.identity_problems(WORK, ip) == ["research/plan26.py"]

# the series: only the four tested groups, fee type quadratic; BTC/ETH and "other" never
sg = Q.series_groups()
assert sg and set(sg.values()) <= set(Q.TESTED) and "KXBTC15M" not in sg and "KXETH15M" not in sg

# never an order or a write to paper.db/live.db
src = open(os.path.join(WORK, "research", "plan26.py"), encoding="utf-8").read()
for bad in ("import live", "sqlite3", "/portfolio", "POST", "urlopen("):
    assert bad not in src, bad
print("PLAN26 tests passed")
