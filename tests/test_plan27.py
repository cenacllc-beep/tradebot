"""research/plan27.py (PLAN27: AI forecasters on 15-minute BTC/ETH, follow and fade), offline, no tool installed."""
import json, os, sys, gzip
from datetime import date, timedelta
WORK, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, WORK)
sys.path.insert(0, os.path.join(WORK, "research"))
import plan27 as Q
P15 = Q.P15
os.makedirs(OUT, exist_ok=True)

# quantiles: inside gives an interpolated p; outside gives the end tail and inside False (no signal)
p, ins = Q.prob_from_quantiles(Q.TFM_LEVELS, [1, 2, 3, 4, 5, 6, 7, 8, 9], 5.5)
assert ins and abs(p - 0.45) < 1e-9
p, ins = Q.prob_from_quantiles(Q.TFM_LEVELS, [1, 2, 3, 4, 5, 6, 7, 8, 9], 9.5)
assert not ins and abs(p - 0.1) < 1e-9
assert Q.kronos_prob(100.0, 100.0, 0.001) == 0.5 and Q.kronos_prob(None, 100, 0.001) is None

# signals: edge >= fee + 2c on the follow side
assert Q.signal(0.7, (0.50, 0.52), 1.0)[0] == "yes"
assert Q.signal(0.55, (0.50, 0.52), 1.0) is None
assert Q.signal(0.10, (0.50, 0.52), 1.0)[0] == "no"
assert Q.signal(0.7, (0.0, 0.52), 1.0) is None


def win(c5, c6, result="yes"):
    return dict(ticker="KXBTC15M-X", open=0, strike=100.0, result=result, c={"5": c5, "6": c6})


# F buys the follow side, A the other side, AL only when the follow side asks under 25c; fills at minute 6's ask
w = win([0.50, 0.52, 1.0], [0.49, 0.51, 1.0], "no")
tr = Q.trades_for(w, 0.80, 1.0)
assert tr["F"]["side"] == "yes" and tr["F"]["price"] == 0.51 and tr["A"]["side"] == "no" and abs(tr["A"]["price"] - 0.51) < 1e-9
assert "AL" not in tr and tr["F"]["win"] == 0 and tr["A"]["win"] == 1
w = win([0.10, 0.12, 1.0], [0.10, 0.12, 1.0], "no")      # the tool says 60% up while YES asks 12c: a long shot
tr = Q.trades_for(w, 0.60, 1.0)
assert tr["F"]["side"] == "yes" and tr["AL"]["side"] == "no" and abs(tr["AL"]["price"] - 0.90) < 1e-9
assert abs(tr["AL"]["profit"] - (1 - 0.90 - P15.fee(0.90, 1.0))) < 1e-9
assert Q.trades_for(win([0.10, 0.12, 1.0], None), 0.60, 1.0) == {}   # no fill candle: no trade

# the matched-price placebo: picks no better than random at the same prices do not pass
pool = ({}, {Q.band_of(0.9): [0.08] * 9 + [-0.92]})
rows = [dict(day="2026-09-01", price=0.9, profit=0.08) for _ in range(50)]
assert Q.placebo_p(rows, pool, draws=2000) < 0.01         # every real trade won: random ones lose sometimes
rows2 = [dict(day="2026-09-01", price=0.9, profit=p_) for p_ in ([0.08] * 45 + [-0.92] * 5)]
assert Q.placebo_p(rows2, pool, draws=2000) > 0.3
assert Q.placebo_p([dict(day="x", price=0.5, profit=0.1)], pool, draws=10) is None   # no pool cell: no pass

# verdicts: Holm over all, floors, untestable stops the procedure when it ranks first
days = [str(d) for d in P15.days_of(*Q.PERIOD)]
good = [dict(day=days[i % len(days)], price=0.9, profit=0.08 + (0.001 if i % 2 else -0.001), win=1, breakeven=0.5)
        for i in range(600)]
st = Q.test_stats(good)
assert st["ci95"][0] > 0 and st["t"] > 3
big_pool = ({}, {Q.band_of(0.9): [0.08] * 5 + [-0.92] * 5})
tests = {"a": dict(st, _rows=good, _pool=big_pool), "b": dict(Q.test_stats(good[:100]), _rows=good[:100], _pool=big_pool)}
v = Q.verdicts(tests, days)
assert v["a"] == "edge shown" and v["b"].startswith("not testable"), v

# identity: frozen once, changes caught
ip = os.path.join(OUT, "id.json")
assert Q.freeze(WORK, ip)[0] and Q.identity_problems(WORK, ip) == [] and Q.freeze(WORK, ip)[0] is None
j = json.load(open(ip)); j["identity"]["research/plan27.py"] = "0" * 64; json.dump(j, open(ip, "w"))
assert Q.identity_problems(WORK, ip) == ["research/plan27.py"]

# contexts: a window missing one context minute is left out and counted
spot = {60 * i: [1.0, 1.0, 1.0, 1.0 + i * 1e-4] for i in range(0, 2000)}
ws = [dict(ticker="T1", open=60 * 1000, strike=1.0, spot=dict(sigma=0.001)),
      dict(ticker="T2", open=60 * 1500, strike=1.0, spot=dict(sigma=0.001))]
del spot[60 * (1500 + 5 - 100)]
items, short = Q.contexts("BTC", ws, spot)
assert set(items) == {"T1"} and short == 1 and len(items["T1"][0]) == Q.CTX and items["T1"][0][-1] == spot[60 * 1005][3]

# research only: no orders, no paper.db/live.db, no raw candles written
src = open(os.path.join(WORK, "research", "plan27.py"), encoding="utf-8").read()
for bad in ("import live", "sqlite3", "/portfolio", "POST"):
    assert bad not in src, bad
print("PLAN27 tests passed")
