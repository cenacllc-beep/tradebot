"""PLAN35 on a fake paper.db and fake candles: favorites, M1/M2 prices, first-in-line, fills, profits, score, look."""
import json, os, sqlite3, sys, tempfile, shutil
from datetime import date
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp()
sys.path[:0] = [ROOT, os.path.join(ROOT, "research")]
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT + "_off")
import plan35 as P
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
db = os.path.join(OUT, "p.db"); c = sqlite3.connect(db)
c.executescript("""create table scans(scan_id text, kind text);
create table decisions(ticker text, ts real, scan_id text, reason text, side text, bid real, ask real, strategy_id text, day_start_ts real);
create table obs(ticker text, version text, result text);
create table market_results(ticker text, result text);
insert into scans values('s','scan');""")
T0 = 1798700000.0
def add(t, bid, ask, result):
    c.execute("insert into decisions values(?,?,?,?,?,?,?,?,?)", (t, T0, "s", "x", None, bid, ask, "forecast_alpha.rain.v3", T0 + 8 * 3600))
    c.execute("insert into obs values(?,?,?)", (t, "v3", result))
add("KXRAIN-27JAN01-AAA", 0.88, 0.90, "yes")   # YES fav 90c, bid 88: M1 89 first in line, M2 88 joins
add("KXRAIN-27JAN01-BBB", 0.06, 0.07, "no")    # NO fav 94c (1-0.06), NO bid 93: M1 93 joins, M2 92 behind
add("KXRAIN-27JAN01-CCC", 0.40, 0.45, "no")    # no favorite
add("KXRAIN-26DEC31-DDD", 0.88, 0.90, "yes")   # before the test
c.commit()
cr = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
F = P.favorites(cr)
assert [f["ticker"] for f in F] == ["KXRAIN-27JAN01-AAA", "KXRAIN-27JAN01-BBB"], F
a, b = F
assert a["side"] == "yes" and abs(a["ask"] - 0.90) < 1e-9 and abs(a["side_bid"] - 0.88) < 1e-9
assert b["side"] == "no" and abs(b["ask"] - 0.94) < 1e-9 and abs(b["side_bid"] - 0.93) < 1e-9
assert P.legs(a) == [("M1", 0.89, True), ("M2", 0.88, False)] and P.legs(b) == [("M1", 0.93, False), ("M2", 0.92, False)]
def candle(e, low=None, yes_ask_low=None, high=None, yes_bid_high=None):
    return {"end_period_ts": e, "price": {"low_dollars": low, "high_dollars": high}, "yes_ask": {"low_dollars": yes_ask_low},
            "yes_bid": {"high_dollars": yes_bid_high}}
# AAA: a trade at 89c (fills M1, first in line; M2 at 88 joined needs strictly below 88: no)
# BBB (NO side): YES bids reach 0.075 (NO offered at 92.5c): strictly through 93 -> M1 fills; M2 at 92 needs YES > 0.08: no
cs = {"KXRAIN-27JAN01-AAA": [candle(T0 + 600, low=0.89)], "KXRAIN-27JAN01-BBB": [candle(T0 + 600, high=0.075)]}
assert P.strict_fill("yes", 0.89, T0, T0 + 9e3, cs["KXRAIN-27JAN01-AAA"]) is None            # a trade AT 89c is not strictly through
assert P.strict_fill("yes", 0.90, T0, T0 + 9e3, cs["KXRAIN-27JAN01-AAA"]) == T0 + 600
assert P.strict_fill("no", 0.93, T0, T0 + 9e3, cs["KXRAIN-27JAN01-BBB"]) == T0 + 600         # YES traded 7.5c: NO 92.5c < 93
assert P.record(cr, now=T0 + 9 * 3600, candles=lambda ts, s, e: {"KXRAIN-27JAN01-AAA": []}, out_dir=OUT) == (0, 2)   # empty candles: pending
n, failed = P.record(cr, now=T0 + 9 * 3600, candles=lambda ts, s, e: cs, out_dir=OUT)
assert (n, failed) == (2, 0)
R = P.read_fills(OUT)
assert R["KXRAIN-27JAN01-AAA"]["M1"]["fill_ts"] == T0 + 600 and R["KXRAIN-27JAN01-AAA"]["M2"]["fill_ts"] is None
assert R["KXRAIN-27JAN01-BBB"]["M1"]["fill_ts"] == T0 + 600 and R["KXRAIN-27JAN01-BBB"]["M2"]["fill_ts"] is None
assert P.record(cr, now=T0 + 9 * 3600, candles=lambda ts, s, e: cs, out_dir=OUT) == (0, 0)   # once per market
def boom(*a): raise RuntimeError("down")
os.remove(os.path.join(OUT, P.FILLS)); assert P.record(cr, now=T0 + 9 * 3600, candles=boom, out_dir=OUT) == (0, 2)
P.record(cr, now=T0 + 9 * 3600, candles=lambda ts, s, e: cs, out_dir=OUT)
dd = P.days(cr, OUT, date(2027, 1, 3)); m = dd["2027-01-01"]
# a partly settled day is not counted until every favorite is final or the day is over 7 days old
c.execute("update obs set result = NULL where ticker = 'KXRAIN-27JAN01-BBB'"); c.commit()
assert P.days(cr, OUT, date(2027, 1, 3)) == {}
assert [x[0]["ticker"] for x in P.days(cr, OUT, date(2027, 1, 9))["2027-01-01"]] == ["KXRAIN-27JAN01-AAA"]
c.execute("update obs set result = 'no' where ticker = 'KXRAIN-27JAN01-BBB'"); c.commit()
# a damaged trailing line is skipped, not fatal
with open(os.path.join(OUT, P.FILLS), "a") as f_: f_.write('{"ticker": "KXRAIN-27JAN01-CC')
assert len(P.read_fills(OUT)) == 2
pa = [x for x in m if x[0]["ticker"].endswith("AAA")][0][2]
fee90 = P.K.fee(0.90, 1)
assert abs(pa["T"] - (0.10 - fee90)) < 1e-9 and abs(pa["M1"] - 0.11) < 1e-9 and pa["M2"] == 0.0
pb = [x for x in m if x[0]["ticker"].endswith("BBB")][0][2]
assert abs(pb["M1"] - 0.07) < 1e-9 and abs(pb["T"] - (0.06 - P.K.fee(0.94, 1))) < 1e-9
info = P.summary(dd); assert info["days"] == 1 and info["M1"]["fill_rate"] == 1.0 and info["M2"]["fill_rate"] == 0.0
assert info["M1"]["boot"] == [None, None]   # fewer than 5 days: no bootstrap, no crash
assert info["M1"]["filled_won"] == [2, 2] and info["M1"]["first_in_line"]["n"] == 1 and info["M1"]["joined"]["filled"] == 1
assert abs(pa["T_raw"] - (0.10 - 0.07 * 0.9 * 0.1)) < 1e-9
# the look: refused without an identity, not due before 60 days, taken once
assert "no identity" in P.take_look(cr, date(2027, 1, 10), OUT)
assert P.freeze(OUT)[0] and not P.freeze(OUT)[0]
assert os.path.isfile(os.path.join(OUT + "_off", "plan35", P.IDENTITY)) and os.path.isfile(os.path.join(OUT + "_off", "plan35", P.FILLS))
# a changed frozen file stops the look unless its new hash is approved; a missing one stops it too
import json as _j
idp = os.path.join(OUT, P.IDENTITY); rec_ = _j.load(open(idp)); rec_["files"]["shadow.py"] = "0" * 64; _j.dump(rec_, open(idp, "w"))
assert P.identity_problems(OUT) == ["shadow.py changed"]
_j.dump([{"files": {"shadow.py": P.identity()["shadow.py"]}, "note": "test"}], open(os.path.join(OUT, P.AMEND), "w"))
assert P.identity_problems(OUT) == []
_j.dump([{"files": {"shadow.py": "1" * 64}}], open(os.path.join(OUT, P.AMEND), "w")); assert P.identity_problems(OUT) == ["shadow.py changed"]
os.remove(os.path.join(OUT, P.AMEND)); rec_["files"]["shadow.py"] = P.identity()["shadow.py"]; _j.dump(rec_, open(idp, "w"))
tmp_root = os.path.join(OUT, "root"); os.makedirs(os.path.join(tmp_root, "research"))
assert "research/PLAN35.md missing" in P.identity_problems(OUT, tmp_root)
# backstop with 1 counted day: the look is stored, no crash
OUT2 = OUT + "_b"; shutil.rmtree(OUT2, ignore_errors=True); shutil.copytree(OUT, OUT2)
assert P.take_look(cr, date(2027, 6, 9), OUT2).startswith("look taken")
assert "not due" in P.take_look(cr, date(2027, 1, 10), OUT)
# 60 market days of synthetic fills: M1 gains 1c on a winning favorite each day
lines = []
from datetime import timedelta
for i in range(60):
    d = date(2027, 1, 2) + timedelta(days=i); t = "KXRAIN-%s-ZZZ" % d.strftime("%y%b%d").upper()
    c.execute("insert into decisions values(?,?,?,?,?,?,?,?,?)", (t, T0, "s", "x", None, 0.88, 0.90, "forecast_alpha.rain.v3", T0 + 8 * 3600))
    c.execute("insert into obs values(?,?,?)", (t, "v3", "yes"))
    lines.append(dict(ticker=t, day=str(d), side="yes", ask=0.90, side_bid=0.88, ts=T0, day_start=T0,
                      M1=dict(price=0.89, first=True, fill_ts=T0, fill_strict_ts=None), M2=dict(price=0.88, first=False, fill_ts=None, fill_strict_ts=None)))
c.commit(); P._append(lines, OUT)
msg = P.take_look(cr, date(2027, 3, 15), OUT); assert msg.startswith("look taken"), msg
res = json.load(open(os.path.join(OUT, "plan35_result.json")))
assert res["info"]["days"] == 60 and res["passes"]["M1"] is True and res["passes"]["M2"] is False, res["passes"]
assert "already taken" in P.take_look(cr, date(2027, 3, 6), OUT)
src = open(os.path.join(ROOT, "research", "plan35.py")).read()
assert "import live" not in src and "paper.db" not in src.replace("never writes paper.db", "")
print("plan35 tests passed")
