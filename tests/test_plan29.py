"""research/plan29.py (PLAN29: every pandas-ta indicator, both directions, 15-minute BTC/ETH), offline, pandas-ta not
installed (signals are tested on their pure rules)."""
import os, sys
WORK, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, WORK)
sys.path.insert(0, os.path.join(WORK, "research"))
import plan29 as Q
P15 = Q.P15
os.makedirs(OUT, exist_ok=True)

# the column list: classes from PROBE27, look-ahead and too-sparse columns left out
cols = Q.columns(WORK)
assert "DPO_20" not in cols and all(k in ("continuous", "level", "state") for k in cols.values()) and len(cols) == 259

# z rule: 240 history values (at least 200 finite), "+" above 1 SD, "-" below, "." otherwise or when SD is 0
hist = [float(i % 10) for i in range(240)]
m = sum(hist) / 240.0
sd = (sum((h - m) ** 2 for h in hist) / 239.0) ** 0.5
assert Q.z_signal(hist + [m + 1.01 * sd]) == "+" and Q.z_signal(hist + [m - 1.01 * sd]) == "-"
assert Q.z_signal(hist + [m + 0.99 * sd]) == "."
assert Q.z_signal([5.0] * 240 + [9.0]) == "."                       # SD 0
assert Q.z_signal([float("nan")] * 41 + hist[41:] + [99.0]) == "."  # only 199 finite values
assert Q.z_signal([float("nan")] * 40 + hist[40:] + [99.0]) == "+"  # 200 finite values
assert Q.z_signal(hist + [float("nan")]) == "."

# state rule: a fresh switch only, both values present
assert Q.state_signal(0.0, 1.0) == "+" and Q.state_signal(1.0, 1.0) == "." and Q.state_signal(1.0, -1.0) == "-"
assert Q.state_signal(1.0, 0.0) == "." and Q.state_signal(float("nan"), 1.0) == "."

# directions: follow buys YES on "+", against buys NO on "+"
assert Q.side_of("+", "follow") == "yes" and Q.side_of("+", "against") == "no"
assert Q.side_of("-", "follow") == "no" and Q.side_of("-", "against") == "yes" and Q.side_of(".", "follow") is None


def win(t, c6, result):
    return dict(ticker=t, open=0, strike=1.0, result=result, c={"5": c6, "6": c6})


# trades fill at minute 6's ask after the fee; follow and against mirror each other
data = [("2026-09-01", win("A", [0.40, 0.42, 1.0], "yes"), 1.0, {"X": "+", "Y": "+"}),
        ("2026-09-01", win("B", [0.40, 0.42, 1.0], "no"), 1.0, {"X": "-", "Y": "+"}),
        ("2026-09-02", win("C", [0.40, 0.42, 1.0], "yes"), 1.0, {"X": ".", "Y": "-"}),
        ("2026-09-02", win("D", None, "yes"), 1.0, {"X": "+", "Y": "+"})]    # no fill candle: no trade
f = Q.candidate_rows(data, "X", "follow")
a = Q.candidate_rows(data, "X", "against")
assert [r["ticker"] for r in f] == ["A", "B"] and [r["side"] for r in f] == ["yes", "no"] and all(r["win"] for r in f)
assert abs(f[0]["profit"] - (1 - 0.42 - P15.fee(0.42, 1.0))) < 1e-9
assert abs(f[1]["price"] - 0.60) < 1e-9 and not any(r["win"] for r in a)
pool = Q.P27.pool_of([(d, w, m) for d, w, m, _ in data])
tb = Q.baseline(data, {"X": "continuous", "Y": "state"}, pool)
assert tb["X"]["follow"]["trades"] == 2 and tb["X"]["follow"]["win_rate"] == 1.0 and tb["X"]["against"]["win_rate"] == 0.0
pm = tb["X"]["follow"]["placebo_mean"]
assert pm is not None and pm < tb["X"]["follow"]["profit"]
print("test_plan29: all passed")

# baseline files and the Holm family padded to 10 with "not testable" entries
Q._r = lambda name: os.path.join(OUT, name)
Q.save_baseline("september", {"BTC": tb}, [])
assert "about 46" in open(os.path.join(OUT, "plan29_baseline_september.md")).read()
pad = {"BTC (no candidate %d)" % j: dict(trades=0, days=0, mean=None, se=None, t=None, p=None, won=0, ci95=None,
                                        september=None, _rows=[], _pool=pool) for j in range(10)}
v = Q.verdicts(pad, ["2026-10-01"])
assert len(v) == 10 and all(x.startswith("not testable") for x in v.values())
assert Q.markdown(dict(tests={k: {a: b for a, b in s.items() if not a.startswith("_")} for k, s in pad.items()}, verdicts=v))
print("test_plan29: baseline and padding passed")
