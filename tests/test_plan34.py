"""PLAN34 scorer on a fake paper.db: Seattle only, Jan 1-7 2027, favorite 85-97c, opposite at its own ask, $5 stakes."""
import os, sqlite3, sys, tempfile
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp()
sys.path[:0] = [ROOT, os.path.join(ROOT, "research")]
import plan34 as P
os.makedirs(OUT, exist_ok=True)
db = os.path.join(OUT, "p34.db")
if os.path.exists(db): os.remove(db)
c = sqlite3.connect(db)
c.executescript("""create table scans(scan_id text, kind text);
create table decisions(ticker text, ts real, scan_id text, reason text, side text, bid real, ask real, strategy_id text, day_start_ts real);
create table obs(ticker text, version text, result text);
create table market_results(ticker text, result text);
insert into scans values('s','scan');""")
def add(t, bid, ask, result, ts=1.0):
    c.execute("insert into decisions values(?,?,?,?,?,?,?,?,?)", (t, ts, "s", "x", None, bid, ask, "forecast_alpha.rain.v3", ts + 100))
    c.execute("insert into obs values(?,?,?)", (t, "v3", result))
add("KXRAIN-27JAN01-SEA", 0.86, 0.87, "no")    # YES favorite 87c loses: opposite NO at 14c wins
add("KXRAIN-27JAN02-SEA", 0.05, 0.06, "no")    # NO favorite 95c wins: opposite YES 6c loses
add("KXRAIN-27JAN03-SEA", 0.40, 0.45, "yes")   # no favorite
add("KXRAIN-27JAN04-SEA", 0.90, 0.92, "scalar")  # left out
add("KXRAIN-27JAN05-SEA", 0.01, 0.02, "no")    # NO 99c: above 97c, no favorite
add("KXRAIN-27JAN06-SEA", 0.10, 0.90, "no")    # both sides 90c: no favorite
add("KXRAIN-27JAN07-SEA", 0.86, 0.87, None)    # not settled yet: pending
add("KXRAIN-27JAN01-NYC", 0.86, 0.87, "no")    # not Seattle
add("KXRAIN-27JAN08-SEA", 0.86, 0.87, "no")    # after the week
add("KXRAIN-26DEC31-SEA", 0.86, 0.87, "no")    # before the week
c.commit()
c2 = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
rep, md = P.report(c2, OUT)
days = [r["day"] for r in rep["markets"]]
assert days == ["2027-01-01", "2027-01-02", "2027-01-03", "2027-01-05", "2027-01-06"], days
assert rep["markets"][3]["favorite"] is None and rep["markets"][4]["favorite"] is None
assert [r["result"] for r in rep["left_out"]] == ["scalar", "pending"] and "not settled yet" in md
m1 = rep["markets"][0]
assert m1["favorite"]["side"] == "yes" and m1["opposite"]["side"] == "no" and abs(m1["opposite"]["price"] - 0.14) < 1e-9
n = P.contracts(0.14); assert n * 0.14 + P.K.fee(0.14, n) <= 5 + 1e-9 and (n + 1) * 0.14 + P.K.fee(0.14, n + 1) > 5
assert m1["opposite"]["won"] and abs(m1["opposite"]["pnl"] - (n - m1["opposite"]["cost"])) < 1e-9
m2 = rep["markets"][1]
assert m2["favorite"]["side"] == "no" and abs(m2["favorite"]["price"] - 0.95) < 1e-9 and m2["opposite"]["side"] == "yes" and abs(m2["opposite"]["price"] - 0.06) < 1e-9
assert m2["favorite"]["won"] and not m2["opposite"]["won"]
assert rep["markets"][2]["favorite"] is None and rep["left_out"][0]["ticker"] == "KXRAIN-27JAN04-SEA"
assert rep["opposite"]["bets"] == 2 and rep["opposite"]["wins"] == 1 and rep["favorite"]["wins"] == 1
assert os.path.isfile(os.path.join(OUT, "plan34_report.md")) and "Descriptive only" in md
src = open(os.path.join(ROOT, "research", "plan34.py")).read()
assert "import live" not in src and "requests" not in src and "urlopen" not in src
print("plan34 tests passed")
