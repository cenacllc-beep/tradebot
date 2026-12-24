"""research/plan33.py (PLAN33: pure flips of the bot's rain bets under 25c), offline."""
import json, os, shutil, sqlite3, sys
from datetime import date, datetime, timedelta, timezone
WORK, OUT = sys.argv[1], sys.argv[2]
sys.path[:0] = [WORK, os.path.join(WORK, "research")]
os.makedirs(OUT, exist_ok=True)
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite")
for d_ in ("offsite", "res"):
    shutil.rmtree(os.path.join(OUT, d_), ignore_errors=True)
import plan33 as F
import plan7 as P7
import core
RES = os.path.join(OUT, "res")
T0 = F.FREEZE_BY - 3600

DB = os.path.join(OUT, "paper.db")
if os.path.exists(DB):
    os.remove(DB)
c = sqlite3.connect(DB)
c.executescript("""create table scans(scan_id text, started_ts real, kind text);
create table decisions(decision_id text, scan_id text, ts real, strategy_id text, ticker text, reason text, side text, day_start_ts real, bid real, ask real);
create table obs(ticker text, version text, result text);
create table market_results(ticker text, result text);""")
c.execute("insert into scans values('s1',0,'scan')")
def add(t, dd, reason, side, bid, ask, res, obs=True):
    ds = datetime(dd.year, dd.month, dd.day, 5, tzinfo=timezone.utc).timestamp()
    c.execute("insert into decisions values(?,?,?,?,?,?,?,?,?,?)", (t, "s1", ds - 4 * 3600, "forecast_alpha.rain.v3", t, reason, side, ds, bid, ask))
    if obs:
        c.execute("insert into obs values(?,?,?)", (t, "v3", None))
    if res:
        c.execute("insert into market_results values(?,?)", (t, res))
d1, d2 = date(2026, 12, 25), date(2026, 12, 26)
add("KXRAIN-26DEC25-NYC", d1, "TRADE", "yes", 0.09, 0.10, "no")     # bot YES 10c -> flip NO at 91c, wins
add("KXRAIN-26DEC25-SEA", d1, "TRADE", "no", 0.80, 0.82, "no")      # bot NO at 20c -> flip YES at 82c, loses
add("KXRAIN-26DEC25-MIA", d1, "TRADE", "no", 0.55, 0.58, "yes")     # bot NO at 45c: never bet
add("KXRAIN-26DEC25-DEN", d1, "INSUFFICIENT_EDGE", "yes", 0.05, 0.07, "no")   # not a trade: never bet
add("KXRAIN-26DEC25-PHX", d1, "TRADE", "yes", 0.01, 0.02, "no", obs=False)    # no v3 obs row: not in section 2
add("KXRAIN-26DEC24-CHI", date(2026, 12, 24), "TRADE", "yes", 0.09, 0.10, "no")   # before FIRST_DAY
add("KXRAIN-26DEC26-AUS", d2, "TRADE", "yes", 0.03, 0.04, None)    # flip NO at 97c, no result yet
c.commit(); c.close()
cr = P7.connect_ro(DB)

rows = F.rows_of(cr)
assert sorted(r["ticker"] for r in rows) == ["KXRAIN-26DEC25-DEN", "KXRAIN-26DEC25-MIA", "KXRAIN-26DEC25-NYC",
                                            "KXRAIN-26DEC25-SEA", "KXRAIN-26DEC26-AUS"]
fl = {b["ticker"]: b for b in F.flips(rows)}
assert set(fl) == {"KXRAIN-26DEC25-NYC", "KXRAIN-26DEC25-SEA", "KXRAIN-26DEC26-AUS"}
assert fl["KXRAIN-26DEC25-NYC"]["side"] == "no" and abs(fl["KXRAIN-26DEC25-NYC"]["price"] - 0.91) < 1e-9 and fl["KXRAIN-26DEC25-NYC"]["k"] == 1
assert fl["KXRAIN-26DEC25-SEA"]["side"] == "yes" and fl["KXRAIN-26DEC25-SEA"]["price"] == 0.82
assert fl["KXRAIN-26DEC25-NYC"]["fee"] == core.fee(0.91, 1)

# the readings wait for the identity record; only `freeze` creates it
assert "freeze" in F.identity_problems(RES, WORK)[0]
assert F.ensure_identity(RES, WORK, now=F.FREEZE_BY + 1, create=True)[0] is None
rec, prob = F.ensure_identity(RES, WORK, now=T0, create=True)
assert prob is None and set(rec["identity"]) == set(F.FROZEN)
assert os.path.exists(os.path.join(OUT, "offsite", "plan33", "res", F.IDENTITY))
assert F.identity_problems(RES, WORK) == []

# counting and day values: Dec 26 waits for its result
rows, res, use, left, ck = F.scored(cr, date(2026, 12, 27))
assert use == [d1]
vals, info = F.day_values(F.flips(rows), res, use, ck)
win = 1 - 0.91 - core.fee(0.91, 1)
lose = -0.82 - core.fee(0.82, 1)
assert info["bets"] == 2 and info["won"] == 1 and abs(vals[0] - (win + lose)) < 1e-6
assert info["bands"]["85-97c"]["bets"] == 1 and info["bands"]["75-84c"]["bets"] == 1
assert info["also_arm_c"] == 1          # NYC's NO at 91c is also an arm C favorite
assert info["losses"][0]["ticker"] == "KXRAIN-26DEC25-SEA"
qa, qb = 0.91 + core.fee(0.91, 1), 0.82 + core.fee(0.82, 1)
assert abs(info["win_p"] - round(1 - (1 - qa) * (1 - qb), 6)) < 1e-6          # P(at least 1 win of 2)
sweep = [(dict(price=0.93, fee=0.01, k=1), 0.06, True)] * 60
assert F.win_p(sweep) <= 0.025 < F.win_p(sweep[:40])                           # 60 clean wins pass, 40 do not
assert set(F.identity_now(WORK)) == set(F.FROZEN) and all(F.identity_now(WORK).values())
rows, res, use, left, ck = F.scored(cr, date(2027, 1, 3))
assert use == [d1] and left == {"KXRAIN-26DEC26-AUS": "no result after 7 days"}   # a day with no counted result does not count (PLAN25)

# looks: not due with 2 days; status prints
assert F.look(cr, 40, date(2027, 1, 3), RES, WORK)[1] == "not due"
assert F.look(cr, 100, date(2027, 1, 3), RES, WORK)[1] == "not due"
msg = F.status(cr, date(2027, 1, 3), RES, WORK)
assert "2 flips, 1 won" in msg and "1 also arm C" in msg, msg

# a forced short futility look (40 -> 1) stores once and stops on a negative mean
F.LOOKS = (1, 3)
r, m = F.look(cr, 1, date(2027, 1, 3), RES, WORK)
assert m == "stored" and "stopped" in r["verdict"], (m, r)
assert F.look(cr, 1, date(2027, 1, 3), RES, WORK)[1] == "already stored"
assert F.look(cr, 3, date(2027, 1, 3), RES, WORK)[1] == "stopped at the futility look"
F.LOOKS = (40, 100)
cr.close()

# a code change stops the looks
other = os.path.join(OUT, "work2"); shutil.rmtree(other, ignore_errors=True)
shutil.copytree(WORK, other, ignore=shutil.ignore_patterns(".git", "graphify-out", "paper.db", "backups", "logs", "data"))
with open(os.path.join(other, "research", "plan33.py"), "a") as f:
    f.write("\n# changed\n")
assert F.identity_problems(RES, other) == ["research/plan33.py"]

src = open(os.path.join(WORK, "research", "plan33.py"), encoding="utf-8").read()
for bad in ("import live", "requests", "/order", "insert into", "update ", "delete from", "http"):
    assert bad not in src, bad
print("test_plan33: all passed")
