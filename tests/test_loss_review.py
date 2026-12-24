"""research/loss_review.py, offline: made-up paper.db and live.db."""
import json, os, sqlite3, sys
from datetime import datetime, timezone
WORK, OUT = sys.argv[1], sys.argv[2]
sys.path[:0] = [WORK, os.path.join(WORK, "research")]
os.makedirs(OUT, exist_ok=True)
import loss_review as L

DB, LIVE, LOG = os.path.join(OUT, "paper.db"), os.path.join(OUT, "live.db"), os.path.join(OUT, "loss_reviews.jsonl")
for p in (DB, LIVE, LOG):
    if os.path.exists(p):
        os.remove(p)
c = sqlite3.connect(DB)
c.executescript("""create table scans(scan_id text, started_ts real, kind text);
create table decisions(decision_id text, scan_id text, ts real, strategy_id text, ticker text, reason text, side text, day_start_ts real,
 bid real, ask real, p_model real, mid real, inputs text);
create table obs(ticker text, version text, result text);
create table market_results(ticker text, result text);""")
c.execute("insert into scans values('s1',0,'scan')")
def add(t, reason, side, bid, ask, res, p):
    ds = datetime(2026, 12, 25, 5, tzinfo=timezone.utc).timestamp()
    c.execute("insert into decisions values(?,?,?,?,?,?,?,?,?,?,?,?,?)", (t, "s1", ds - 4 * 3600, "forecast_alpha.rain.v3", t, reason, side,
              ds, bid, ask, p, (bid + ask) / 2, json.dumps(dict(day=0.1, night=0.05, prev=0.2))))
    c.execute("insert into obs values(?,?,?)", (t, "v3", None))
    c.execute("insert into market_results values(?,?)", (t, res))
add("KXRAIN-26DEC25-NYC", "TRADE", "yes", 0.09, 0.10, "yes", 0.3)     # flip NO at 91c: lost
add("KXRAIN-26DEC25-SEA", "INSUFFICIENT_EDGE", "yes", 0.05, 0.07, "yes", 0.2)   # C: NO at 95c, lost
add("KXRAIN-26DEC25-MIA", "INSUFFICIENT_EDGE", "yes", 0.05, 0.07, "no", 0.1)    # C: NO at 95c, won
c.commit(); c.close()
l = sqlite3.connect(LIVE)
l.execute("create table orders(id integer, ts real, env text, paper_id integer, ticker text, side text, count integer, limit_cents integer,"
          " status text, fill_count integer, cost real, fees real, result text, pnl real)")
l.execute("insert into orders values(1,0,'prod',-5,'KXRAIN-26DEC25-SEA','no',3,95,'executed',3,2.85,0.03,'yes',-2.88)")
l.execute("insert into orders values(2,0,'prod',-6,'KXRAIN-26DEC25-MIA','no',3,95,'executed',3,2.85,0.03,'no',0.12)")
l.execute("insert into orders values(3,0,'demo',-7,'KXRAIN-26DEC25-SEA','no',3,95,'executed',3,2.85,0.03,'yes',-2.88)")
l.execute("insert into orders values(4,0,'prod',-8,'KXRAIN-26DEC25-NYC','no',2,91,'executed',2,1.82,0.02,'void',-0.02)")   # void: not a loss
l.execute("insert into orders values(5,0,'prod',9,'KXRAIN-26DEC25-NYC','YES',2,10,'executed',2,0.2,0.02,'no',-0.22)")    # a copy: not a favorite
l.execute("insert into orders values(6,0,'prod',-9,'KXRAIN-26DEC25-NYC','no',2,91,'executed',2,1.82,0.02,null,null)")    # unsettled
l.commit(); l.close()

lines = []
new = L.run(db=DB, live_db=LIVE, out=LOG, log=lines.append)
src = sorted((x["source"], x["ticker"]) for x in new)
assert src == [("PLAN25 C", "KXRAIN-26DEC25-NYC"), ("PLAN25 C", "KXRAIN-26DEC25-SEA"), ("PLAN33 flip", "KXRAIN-26DEC25-NYC"), ("real", "KXRAIN-26DEC25-SEA")], src   # NYC NO 91c is a C favorite too
real = [x for x in new if x["source"] == "real"][0]
assert real["contracts"] == 3 and real["profit"] == -2.88 and real["price"] == 0.95 and abs(real["v3_for_side"] - 0.8) < 1e-9 and abs(real["market_for_side"] - 0.94) < 1e-9
assert all(l_.startswith("LOSS REVIEW:") for l_ in lines) and "ECMWF view after PLAN28" in lines[0]
assert L.run(db=DB, live_db=LIVE, out=LOG, log=lines.append) == [] and lines[-1] == "LOSS REVIEW: no new losing favorites or flips"
assert sum(1 for _ in open(LOG)) == 4

# a broken live.db: real money skipped, paper still recorded; a missing paper.db: skipped, no crash
open(LIVE, "wb").write(b"not a database")
os.remove(LOG)
lines = []
new2 = L.run(db=DB, live_db=LIVE, out=LOG, log=lines.append)
assert any("real money skipped" in x for x in lines) and len(new2) == 3 and all(x["source"] != "real" for x in new2)
assert L.run(db=os.path.join(OUT, "missing.db"), live_db=LIVE, out=LOG, log=lines.append) == [] and "no paper.db" in lines[-1]

s = open(os.path.join(WORK, "research", "loss_review.py"), encoding="utf-8").read()
for bad in ("import live", "requests", "insert into", "update ", "delete from", "http", "plan28_"):
    assert bad not in s, bad
print("test_loss_review: all passed")
