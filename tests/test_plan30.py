"""research/plan30.py (PLAN30: temperature favorites 85-97c, paper), offline on a made-up paper.db."""
import os, sqlite3, sys, time
from datetime import date, datetime, timedelta, timezone
WORK, OUT = sys.argv[1], sys.argv[2]
sys.path[:0] = [WORK, os.path.join(WORK, "research")]
os.makedirs(OUT, exist_ok=True)
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite")
import shutil
shutil.rmtree(os.path.join(OUT, "offsite"), ignore_errors=True); shutil.rmtree(os.path.join(OUT, "res"), ignore_errors=True)
import plan30 as Q
DB = os.path.join(OUT, "paper.db")
if os.path.exists(DB): os.remove(DB)
c = sqlite3.connect(DB)
c.executescript("""create table scans(scan_id text, started_ts real, kind text);
create table decisions(decision_id text, scan_id text, ts real, strategy_id text, ticker text, reason text, side text, day_start_ts real, bid real, ask real);
create table obs(ticker text, version text, result text);
create table market_results(ticker text, result text);""")
c.execute("insert into scans values('s1',0,'scan')"); c.execute("insert into scans values('sm',0,'shadow_maker')")
def mday(d): return datetime(d.year, d.month, d.day, 5, tzinfo=timezone.utc).timestamp()
def add(t, d, bid, ask, res, obs=True, scan="s1", strat=Q.STRATEGY, ts_off=-3*3600):
    c.execute("insert into decisions values(?,?,?,?,?,?,?,?,?,?)", (t+scan, scan, mday(d)+ts_off, strat, t, "INSUFFICIENT_EDGE", None, mday(d), bid, ask))
    if obs: c.execute("insert into obs values(?,?,?)", (t, "v3", None))
    if res: c.execute("insert into market_results values(?,?)", (t, res))
d0 = Q.FIRST_DAY
def tk(city, d, b): return "KXHIGH%s-%s-%s" % (city, d.strftime("%y%b%d").upper(), b)
add(tk("NY", d0, "B40"), d0, 0.89, 0.90, "yes")              # YES 90c: bet, won
add(tk("NY", d0, "B42"), d0, 0.05, 0.07, "yes")              # NO 95c: bet, lost
add(tk("NY", d0, "B44"), d0, 0.40, 0.42, "no")               # no favorite
add(tk("NY", d0, "B46"), d0, 0.01, 0.02, "no")               # NO 99c: above 97c
add(tk("NY", d0, "B48"), d0, 0.10, 0.90, "yes")              # both 90c: skipped
add(tk("CHI", d0, "B30"), d0, 0.89, 0.90, "yes", obs=False)  # no obs row: never
add(tk("CHI", d0, "B32"), d0, 0.89, 0.90, "yes", scan="sm")  # not an evening scan
add(tk("CHI", d0, "B34"), d0, 0.89, 0.90, "yes", ts_off=+60) # after its day began
add("KXRAIN-%s-NYC" % d0.strftime("%y%b%d").upper(), d0, 0.89, 0.90, "yes", strat="forecast_alpha.rain.v3")  # rain: never
dprev = d0 - timedelta(days=1); add(tk("NY", dprev, "B40"), dprev, 0.89, 0.90, "yes")   # before FIRST_DAY: never
add(tk("NY", d0, "B40"), d0, 0.50, 0.55, "yes", scan="s1", ts_off=-2*3600)   # a later quote of the same ticker: ignored
c.commit()
rows = Q.first_rows(c)
assert sorted(r["ticker"] for r in rows) == sorted([tk("NY", d0, b) for b in ("B40", "B42", "B44", "B46", "B48")]), rows
bl = Q.bets(rows)
assert sorted((b["ticker"][-3:], b["side"], b["price"]) for b in bl) == [("B40", "yes", 0.90), ("B42", "no", 0.95)], bl
res = Q.results(c)
use, left = Q.counted(rows, res, d0 + timedelta(days=1))
assert use == [d0] and not left
vals, info, bands, cities = Q.day_values(bl, res, use)
p1 = 1 - 0.90 - Q.fee(0.90, 1); p2 = -0.95 - Q.fee(0.95, 1)
assert abs(vals[0] - (p1 + p2) / 2) < 1e-9 and info["bets"] == 2 and info["won"] == 1, (vals, info)
assert bands["90-93c"]["bets"] == 1 and bands["94-97c"]["bets"] == 1 and bands["85-89c"]["bets"] == 0, bands
# a day waits for all its results, up to 7 days
d1 = d0 + timedelta(days=1); add(tk("NY", d1, "B40"), d1, 0.89, 0.90, None); c.commit()
rows, res = Q.first_rows(c), Q.results(c)
assert Q.counted(rows, res, d1 + timedelta(days=2))[0] == [d0]
u, l = Q.counted(rows, res, d1 + timedelta(days=7)); assert u == [d0, d1] and tk("NY", d1, "B40") in l
# summary and looks on made-up day values
s = Q.summary([0.01] * 30 + [0.02] * 30)
assert s["p"] is not None and s["p"] < 0.025 and s["boot95"][0] > 0 and s["mean_without_best_day"] > 0
# identity, status and a look that is not due; then a futility look on 40 losing days
R = os.path.join(OUT, "res"); os.makedirs(R, exist_ok=True)
assert Q.ensure_identity(R, WORK, now=Q.FREEZE_BY + 1)[1] and "first counted scan" in Q.ensure_identity(R, WORK, now=Q.FREEZE_BY + 1)[1]   # too late
rec, prob = Q.ensure_identity(R, WORK, now=Q.FREEZE_BY - 60); assert rec and not prob and Q.identity_problems(R, WORK) == []
assert os.path.exists(Q.offsite_path(os.path.join(R, Q.IDENTITY)))
os.remove(os.path.join(R, Q.IDENTITY)); assert Q.identity_problems(R, WORK) == [] and os.path.exists(os.path.join(R, Q.IDENTITY))   # restored from the off-folder copy
msg = Q.status(c, d1 + timedelta(days=7), R, WORK); assert "2 market days counted" in msg, msg
assert Q.look(c, 40, d1 + timedelta(days=7), R, WORK) == (None, "not due")
for i in range(2, 45):
    d = d0 + timedelta(days=i); add(tk("NY", d, "B40"), d, 0.89, 0.90, "no")   # every favorite loses
c.commit()
r40, m40 = Q.look(c, 40, d0 + timedelta(days=60), R, WORK)
assert m40 == "stored" and "stopped" in r40["verdict"] and r40["days"] == 40, (m40, r40 and r40["verdict"])
assert Q.look(c, 40, d0 + timedelta(days=60), R, WORK)[1] == "already stored"
assert Q.look(c, 100, d0 + timedelta(days=200), R, WORK) == (None, "stopped at the futility look")
assert os.path.exists(Q.offsite_path(Q._path(R, 40)))
# a changed frozen file stops the looks; an approved amendment lets them go on
R2 = os.path.join(OUT, "res2"); shutil.rmtree(R2, ignore_errors=True); os.makedirs(R2)
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite2"); shutil.rmtree(os.path.join(OUT, "offsite2"), ignore_errors=True)
rec, _ = Q.ensure_identity(R2, WORK, now=Q.FREEZE_BY - 60)
import json
rec["identity"]["core.py"] = "0" * 64
with open(os.path.join(R2, Q.IDENTITY), "w") as f: json.dump(rec, f)
assert Q.identity_problems(R2, WORK) == ["core.py"]
r_, m_ = Q.look(c, 40, d0 + timedelta(days=60), R2, WORK); assert r_ is None and "looks stopped" in m_, m_
with open(os.path.join(R2, Q.AMEND), "w") as f: json.dump({"amendments": [{"name": "core.py", "sha256": Q.file_hash("core.py", WORK)}]}, f)
assert Q.identity_problems(R2, WORK) == []
with open(os.path.join(R2, Q.IDENTITY), "w") as f: f.write("{broken")
assert "damaged" in Q.identity_problems(R2, WORK)[0]
# a final look that passes (every favorite wins) and the backstop path
R3 = os.path.join(OUT, "res3"); shutil.rmtree(R3, ignore_errors=True); os.makedirs(R3)
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite3"); shutil.rmtree(os.path.join(OUT, "offsite3"), ignore_errors=True)
c.close(); os.remove(DB)
c = sqlite3.connect(DB)
c.executescript("""create table scans(scan_id text, started_ts real, kind text);
create table decisions(decision_id text, scan_id text, ts real, strategy_id text, ticker text, reason text, side text, day_start_ts real, bid real, ask real);
create table obs(ticker text, version text, result text);
create table market_results(ticker text, result text);""")
c.execute("insert into scans values('s1',0,'scan')")
for i in range(110):
    d = d0 + timedelta(days=i)
    for b, px, r in (("B40", (0.89, 0.90), "yes"), ("B42", (0.05, 0.07), "no"), ("B44", (0.85, 0.86), "yes" if i % 9 else "no")):
        add(tk("NY", d, b), d, px[0], px[1], r)
c.commit()
Q.ensure_identity(R3, WORK, now=Q.FREEZE_BY - 60)
r40, _ = Q.look(c, 40, d0 + timedelta(days=200), R3, WORK); assert "continues" in r40["verdict"], r40["verdict"]
r100, m100 = Q.look(c, 100, d0 + timedelta(days=200), R3, WORK)
assert m100 == "stored" and r100["days"] == 100 and r100["verdict"] in ("edge shown on new markets", "no edge shown"), (m100, r100["verdict"])
assert r100["info"]["bets"] == 300 and "By city" in open(Q._path(R3, 100, "md")).read()
R4 = os.path.join(OUT, "res4"); shutil.rmtree(R4, ignore_errors=True); os.makedirs(R4)
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite4"); shutil.rmtree(os.path.join(OUT, "offsite4"), ignore_errors=True)
Q.ensure_identity(R4, WORK, now=Q.FREEZE_BY - 60)
rb, mb = Q.look(c, 100, d0 + timedelta(days=200), R4, WORK, backstop=True); assert mb == "stored" and rb["backstop"] and rb["days"] == 110
# no bets at all: summary and status do not fail
v0, i0, b0, c0 = Q.day_values([], {}, []); assert v0 == [] and i0["bets"] == 0 and i0["avg_price"] is None and "price_sum" not in i0
assert Q.summary([])["mean"] is None
# main never fails the settle job
os.environ["PAPER_DB"] = os.path.join(OUT, "missing.db"); assert Q.main(["status"]) == 0
c.close()
print("test_plan30: all passed")
