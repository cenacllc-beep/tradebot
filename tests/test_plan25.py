"""research/plan25.py (PLAN25: flip the bot's cheap bets, or buy the strong favorites) on a synthetic paper.db."""
import json, os, sqlite3, sys
from datetime import date, datetime, timedelta, timezone
WORK, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, WORK)
sys.path.insert(0, os.path.join(WORK, "research"))
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite")
import plan25 as P

os.makedirs(OUT, exist_ok=True)
DB = os.path.join(OUT, "p25.db")
if os.path.exists(DB):
    os.remove(DB)
c = sqlite3.connect(DB)
c.executescript("""create table scans(scan_id text, started_ts real, kind text, code_hash text, config text, host text);
create table decisions(decision_id text, scan_id text, ts real, strategy_id text, ticker text, action text, side text, reason text,
  day_start_ts real, bid real, ask real);
create table obs(ticker text, version text, ts real, result text);
create table market_results(ticker text, result text, recorded_ts real);""")
MON = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")


def tk(d, city):
    return "KXRAIN-%02d%s%02d-%s" % (d.year % 100, MON[d.month - 1], d.day, city)


def start(d):
    return datetime(d.year, d.month, d.day, 5, tzinfo=timezone.utc).timestamp()


def add(d, city, reason, side, bid, ask, result, scan=None, kind="scan", strategy="forecast_alpha.rain.v3", obs=True, late=False):
    t = tk(d, city)
    s = scan or "s%s" % d
    if not c.execute("select 1 from scans where scan_id=?", (s,)).fetchone():
        c.execute("insert into scans values(?,?,?,?,?,?)", (s, start(d) - 8 * 3600, kind, "", "", ""))
    ts = start(d) + (60 if late else -8 * 3600)
    c.execute("insert into decisions values(?,?,?,?,?,?,?,?,?,?,?)", (t + s + reason, s, ts, strategy, t, "", side, reason, start(d), bid, ask))
    if obs:
        c.execute("insert into obs values(?,?,?,?)", (t, "v3", ts, result))
    return t


D0 = P.FIRST_DAY
# day 0: a cheap NO bet (NO ask = 1 - 0.95 = 0.05) that loses -> B flips to YES at 0.96 and wins
add(D0, "NYC", "TRADE", "no", 0.95, 0.96, "yes")
# a mid-priced YES bet (ask 0.40) that wins: A and B both keep it (2 contracts)
add(D0, "CHI", "TRADE", "yes", 0.38, 0.40, "yes")
# favorites: NO ask = 1 - 0.08 = 0.92 qualifies (abstain row), result no -> C wins
add(D0, "SEA", "INSUFFICIENT_EDGE", None, 0.08, 0.10, "no")
# outside: wrong strategy, started market, invalid quote, no obs row, earlier days
add(D0, "LAX", "TRADE", "yes", 0.10, 0.12, "no", strategy="maker_spread.rain.v3")
add(D0, "PHX", "TRADE", "yes", 0.10, 0.12, "no", late=True)
add(D0, "DEN", "TRADE", "yes", 0.12, 0.10, "no")
add(D0, "MIA", "INSUFFICIENT_EDGE", None, 0.05, 0.07, None, obs=False)
add(D0 - timedelta(days=1), "NYC", "TRADE", "no", 0.95, 0.96, "yes")
c.commit()
cc = P.P7.connect_ro(DB)
rows, res = P.first_rows(cc), P.results(cc)
assert sorted(r["ticker"] for r in rows) == sorted([tk(D0, "NYC"), tk(D0, "CHI"), tk(D0, "SEA")]), rows
bl = P.bets(rows)
by = {(b["arm"], b["ticker"]): b for b in bl}
assert by[("A", tk(D0, "NYC"))]["side"] == "no" and abs(by[("A", tk(D0, "NYC"))]["price"] - 0.05) < 1e-9 and by[("A", tk(D0, "NYC"))]["k"] == 20
assert by[("B", tk(D0, "NYC"))]["side"] == "yes" and by[("B", tk(D0, "NYC"))]["price"] == 0.96 and by[("B", tk(D0, "NYC"))]["k"] == 1
assert by[("B", tk(D0, "CHI"))]["side"] == "yes" and by[("B", tk(D0, "CHI"))]["k"] == 2
assert by[("C", tk(D0, "SEA"))]["side"] == "no" and by[("C", tk(D0, "SEA"))]["k"] == 1
assert ("C", tk(D0, "NYC")) in by and by[("C", tk(D0, "NYC"))]["side"] == "yes"   # 0.96 YES ask is a favorite too
# profits: B on NYC = 1 - 0.96 - fee(0.96, 1) = 0.04 - 0.01
assert abs(P.profit(by[("B", tk(D0, "NYC"))], "yes") - 0.03) < 1e-9
assert abs(P.profit(by[("A", tk(D0, "NYC"))], "yes") - (-1.0 - P.fee(0.05, 20))) < 1e-9

# C's cap: 7 favorites in one scan -> 5 taken, by (market day, ticker)
D1 = D0 + timedelta(days=1)
for city in ("AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG"):
    add(D1, city, "INSUFFICIENT_EDGE", None, 0.02, 0.04, "no")   # NO ask 0.98: not a favorite (above 0.97)
for city in ("ZZ1", "ZZ2", "AB1", "AB2", "AB3", "AB4", "AB5"):
    add(D1, city, "INSUFFICIENT_EDGE", None, 0.89, 0.90, "yes")  # YES ask 0.90: favorite
c.commit()
rows = P.first_rows(cc)
cs = sorted(b["ticker"] for b in P.bets(rows) if b["arm"] == "C" and b["day"] == D1)
assert cs == sorted(tk(D1, x) for x in ("AB1", "AB2", "AB3", "AB4", "AB5")), cs

# a bot bet priced exactly 25c is not flipped; a market with both sides in range (bid 0.10 / ask 0.90) is skipped by C
Dx = D0 + timedelta(days=150)
add(Dx, "QQQ", "TRADE", "yes", 0.23, 0.25, "no")
add(Dx, "WWW", "INSUFFICIENT_EDGE", None, 0.10, 0.90, "no")
c.commit()
bx = [b for b in P.bets(P.first_rows(cc)) if b["day"] == Dx]
assert [(b["arm"], b["side"]) for b in bx if b["ticker"] == tk(Dx, "QQQ")] == [("A", "yes"), ("B", "yes")]
assert not [b for b in bx if b["ticker"] == tk(Dx, "WWW")]
c.execute("delete from decisions where ticker in (?,?)", (tk(Dx, "QQQ"), tk(Dx, "WWW")))
c.execute("delete from obs where ticker in (?,?)", (tk(Dx, "QQQ"), tk(Dx, "WWW")))
c.commit()
# the cap counts per evening: a retried scan the same evening adds none
Dy = D0 + timedelta(days=151)
for city in ("R1", "R2", "R3", "R4", "R5"):
    add(Dy, city, "INSUFFICIENT_EDGE", None, 0.89, 0.90, "yes", scan="first%s" % Dy)
add(Dy, "R6", "INSUFFICIENT_EDGE", None, 0.89, 0.90, "yes", scan="retry%s" % Dy)
c.commit()
assert len([b for b in P.bets(P.first_rows(cc)) if b["arm"] == "C" and b["day"] == Dy]) == 5
for city in ("R1", "R2", "R3", "R4", "R5", "R6"):
    c.execute("delete from decisions where ticker=?", (tk(Dy, city),))
    c.execute("delete from obs where ticker=?", (tk(Dy, city),))
c.commit()
# a summary with fewer days than the bootstrap block never raises
assert "boot95" not in P.summary([0.1, -0.2], dict(bets=0, won=0, staked=0.0, bet_days=0, left_out=0, total_fine_fee=0.0))
assert "boot95" in P.summary([0.1, -0.2, 0.3], dict(bets=0, won=0, staked=0.0, bet_days=0, left_out=0, total_fine_fee=0.0))

# counting: days ready only when settled or past 7 days; a scalar market is left out
D2 = D0 + timedelta(days=2)
add(D2, "NYC", "TRADE", "yes", 0.30, 0.32, None)
c.commit()
rows, res = P.first_rows(cc), P.results(cc)
use, left = P.counted(rows, res, D2 + timedelta(days=1))
assert use == [D0, D1], use
use, left = P.counted(rows, res, D2 + timedelta(days=8))
assert use == [D0, D1] and left == {tk(D2, "NYC"): "no result after 7 days"}, (use, left)
c.execute("insert into market_results values(?,?,?)", (tk(D2, "NYC"), "scalar", 0))
c.commit()
res = P.results(cc)
use, left = P.counted(rows, res, D2 + timedelta(days=1))
assert use == [D0, D1] and left[tk(D2, "NYC")] == "scalar"
# market_results wins over obs
c.execute("insert into market_results values(?,?,?)", (tk(D0, "SEA"), "yes", 0))
c.commit()
assert P.results(cc)[tk(D0, "SEA")] == "yes"
c.execute("delete from market_results where ticker=?", (tk(D0, "SEA"),))
c.commit()

# Holm: smaller p at 1.25%, the other at 2.5%; a stopped arm takes p = 1
assert P.holm({"B": 0.01, "C": 0.02}) == {"B": True, "C": True}
assert P.holm({"B": 0.013, "C": 0.02}) == {"B": False, "C": False}
assert P.holm({"B": 1.0, "C": 0.012}) == {"B": False, "C": True}
assert P.holm({"B": None, "C": 0.03}) == {"B": False, "C": False}
assert abs(P.p_one_sided(0.0, 10) - 0.5) < 1e-9 and P.p_one_sided(-2.0, 10) > 0.9

# identity: stored once before the freeze; never after; a code change stops the looks; amendments accept it
RD = os.path.join(OUT, "results")
early = P.FREEZE_BY - 3600
rec, prob = P.ensure_identity(RD, WORK, now=early)
assert prob is None and rec["file:research/plan25.py"] == P.file_hash(os.path.join(WORK, "research", "plan25.py"))
assert os.path.exists(P.offsite_path(os.path.join(RD, P.IDENTITY)))
assert P.identity_problems(RD, WORK, now=early) == []
none_dir = os.path.join(OUT, "results_late")
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite_late")
assert P.ensure_identity(none_dir, WORK, now=P.FREEZE_BY + 1)[1]
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite")
idp = os.path.join(RD, P.IDENTITY)
saved = json.load(open(idp))
bad = dict(saved, **{"core.py:fee": "0" * 64})
json.dump(bad, open(idp, "w"))
assert P.identity_problems(RD, WORK) == ["core.py:fee"]
json.dump({"amendments": [{"name": "core.py:fee", "sha256": saved["core.py:fee"]}]}, open(os.path.join(RD, P.AMEND), "w"))
assert P.identity_problems(RD, WORK) == []
os.remove(os.path.join(RD, P.AMEND))
json.dump(saved, open(idp, "w"))
open(idp, "w").write("{broken")
assert P.identity_problems(RD, WORK)[0].startswith("plan25_identity.json is damaged")
json.dump(saved, open(idp, "w"))

# looks: build 100 settled days where C wins small every day and B loses; futility at 40 stops B, final judges C
for i in range(3, 103):
    d = D0 + timedelta(days=i)
    add(d, "NYC", "TRADE", "no", 0.97, 0.98, "no")            # A's cheap NO wins; B flips to YES 0.98 and loses (not a C favorite)
    for j, city in enumerate(("F1", "F2", "F3")):
        add(d, city, "INSUFFICIENT_EDGE", None, 0.89, 0.90, "yes" if (i + j) % 30 else "no")
c.commit()
today = D0 + timedelta(days=200)
r40, msg = P.look(cc, 40, today, RD, WORK)
assert msg == "stored" and r40["days"] == 40, msg
assert r40["verdicts"]["B"].startswith("no edge shown (stopped") and r40["verdicts"]["C"] == "continues to the final look", r40["verdicts"]
assert P.look(cc, 40, today, RD, WORK)[1] == "already stored"
r100, msg = P.look(cc, 100, today, RD, WORK)
assert msg == "stored" and r100["days"] == 100
assert r100["verdicts"]["B"] == r40["verdicts"]["B"]
assert r100["verdicts"]["C"] == "edge shown on new markets", (r100["verdicts"], r100["arms"]["C"])
assert "boot_se" in r100["arms"]["C"] and "total_fine_fee" in r100["arms"]["C"]
md = open(os.path.join(RD, "plan25_look100.md")).read()
assert "edge shown on new markets" in md and "finer fee rounding" in md
assert os.path.exists(P.offsite_path(os.path.join(RD, "plan25_look100.json")))
# the backstop: without the futility look, the final look runs with what there is (a short run, never raising)
RB = os.path.join(OUT, "results_backstop")
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite_backstop")
P.ensure_identity(RB, WORK, now=early)
rb, msg = P.look(cc, 100, P.BACKSTOP_LOOK, RB, WORK, backstop=True)
assert msg == "stored" and rb["backstop"] and set(rb["verdicts"]) == {"B", "C"}
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite")
# auto and status never raise and write the status file
P.auto(DB, today, RD, WORK)
st = json.load(open(os.path.join(RD, P.STATUS)))
assert st["next_look"] is None and st["arms"]["C"]["bets"] > 0
assert P.main(["nonsense"]) == 2
# the dashboard panel: shown from the status file, marked when stale, one line when damaged
os.environ["TRADEBOT_RESULTS"] = RD
import dashboard
h = dashboard.plan25_section()
assert "Your strategy test (PLAN25)" in h and "Not updated for over 2 days" not in h and "The final look is stored" in h
st["updated"] = "2026-01-01T00:00:00+00:00"
json.dump(st, open(os.path.join(RD, P.STATUS), "w"))
assert "Not updated for over 2 days" in dashboard.plan25_section()
open(os.path.join(RD, P.STATUS), "w").write("{bad")
assert "could not be read" in dashboard.plan25_section()

# never an order or a write to paper.db/live.db: source checks
src = open(os.path.join(WORK, "research", "plan25.py"), encoding="utf-8").read()
for bad in ("import live", "live.db", "urlopen", "requests", "/portfolio", "insert into", "update ", "delete from"):
    assert bad not in src.lower(), bad
cc.close()
print("PLAN25 tests passed")
