"""research/plan31.py (PLAN31: Polymarket temperature favorites, paper), offline: fake gamma answers, fake quotes."""
import json, os, shutil, sys, time
from datetime import date, datetime, timedelta, timezone
WORK, OUT = sys.argv[1], sys.argv[2]
sys.path[:0] = [WORK, os.path.join(WORK, "research")]
os.makedirs(OUT, exist_ok=True)
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite")
for d_ in ("offsite", "res", "data"):
    shutil.rmtree(os.path.join(OUT, d_), ignore_errors=True)
import plan31 as Q
RES, DATA = os.path.join(OUT, "res"), os.path.join(OUT, "data")
FROZEN_NOW = Q.FREEZE_BY - 86400

# slugs, day start, window
assert Q.parse_slug("highest-temperature-in-nyc-on-december-25-2026") == ("highest", "nyc", date(2026, 12, 25))
assert Q.parse_slug("lowest-temperature-in-hong-kong-on-january-2-2027") == ("lowest", "hong-kong", date(2027, 1, 2))
assert Q.parse_slug("where-will-it-snow-on-christmas-2026") is None
assert Q.parse_slug("highest-temperature-in-nyc-on-februarx-2-2027") is None
d = date(2026, 12, 25)
utc0 = datetime(2026, 12, 25, tzinfo=timezone.utc).timestamp()
assert Q.day_start("nyc", d) == utc0                    # UTC midnight comes first for the Americas
assert Q.day_start("hong-kong", d) == utc0 - 8 * 3600   # local midnight comes first east of UTC
assert Q.day_start("london", d) == utc0
assert Q.day_start("wellington", d) == utc0 - 13 * 3600     # NZDT, UTC+13
assert Q.day_start("wellington", date(2027, 4, 4)) == datetime(2027, 4, 3, 11, tzinfo=timezone.utc).timestamp()   # DST ends 3 AM Apr 4
assert Q.day_start("wellington", date(2027, 4, 5)) == datetime(2027, 4, 4, 12, tzinfo=timezone.utc).timestamp()
assert Q.day_start("london", date(2027, 3, 29)) == datetime(2027, 3, 28, 23, tzinfo=timezone.utc).timestamp()   # BST from Mar 28
assert set(Q.TZ) >= {"nyc", "wellington", "sao-paulo", "munich"}

def mk(mid, title, bid, ask, rate=0.01, exp=1, closed=False, op=None, fees=True):
    return dict(id=mid, groupItemTitle=title, bestBid=bid, bestAsk=ask, liquidityNum=500, feesEnabled=fees,
                feeSchedule=dict(rate=rate, exponent=exp, takerOnly=True), orderMinSize=5, closed=closed,
                outcomePrices=op, umaResolutionStatus="resolved" if closed else None)

ev_ny = dict(slug="highest-temperature-in-nyc-on-december-25-2026", markets=[
    mk(1, "40F", 0.89, 0.90),       # YES 90c: bet
    mk(2, "42F", 0.05, 0.07),       # NO 95c: bet
    mk(3, "44F", 0.40, 0.42),       # no favorite
    mk(4, "46F", 0.005, 0.01),      # NO 99.5c: above 97c
    mk(5, "48F", 0.10, 0.90),       # both 90c: skipped
    mk(6, "50F", None, 0.02),       # one-sided book: never
    mk(7, "52F", 0.02, 0.04, fees=False)])   # NO 98c: above
ev_hk = dict(slug="highest-temperature-in-hong-kong-on-december-25-2026", markets=[mk(11, "20C", 0.86, 0.88, rate=None)])
ev_xx = dict(slug="highest-temperature-in-atlantis-on-december-25-2026", markets=[mk(21, "1C", 0.9, 0.91)])
ev_other = dict(slug="where-will-it-snow-on-christmas-2026", markets=[mk(31, "x", 0.9, 0.91)])

# quote_rows: only events whose window is open
t_ny = utc0 - 3 * 3600       # inside NYC's window (6 h to 1 h before UTC midnight)
rows, unknown = Q.quote_rows([ev_ny, ev_hk, ev_xx, ev_other], t_ny)
assert unknown == 1
assert {r["city"] for r in rows} == {"nyc"}, rows          # Hong Kong's window closed 8 h earlier
assert len(rows) == 7 and rows[0]["rate"] == 0.01 and rows[0]["window_open"] == utc0 - 6 * 3600
assert Q.quote_rows([ev_ny], utc0 - 30 * 60)[0] == []      # inside the last hour: no quote
assert Q.quote_rows([ev_ny], utc0 - 7 * 3600)[0] == []     # before the window
rows_hk, _ = Q.quote_rows([ev_hk], utc0 - 8 * 3600 - 2 * 3600)
assert len(rows_hk) == 1

# snap writes rows, stores the identity record once (before the freeze deadline), copies off the folder
calls = []
def fake_get(path, params=None, tries=4):
    calls.append((path, dict(params or {})))
    if path == "/events" and params.get("tag_slug"):
        return [ev_ny, ev_hk, ev_xx, ev_other] if params.get("offset") == 0 and params["tag_slug"] == "weather" else []
    if path == "/events" and params.get("slug"):
        s = params["slug"]
        if s == ev_ny["slug"]:
            ms = [mk(1, "40F", 0, 1, closed=True, op='["1", "0"]'), mk(2, "42F", 0, 1, closed=True, op='["1", "0"]'),
                  mk(3, "44F", 0, 1, closed=True, op='["0", "1"]'), mk(4, "46F", 0, 1, closed=True, op='["0", "1"]'),
                  mk(5, "48F", 0, 1, closed=True, op='["0", "1"]'), mk(6, "50F", 0, 1, closed=True, op='["0.5", "0.5"]'),
                  mk(7, "52F", 0, 1, closed=True, op='["0", "1"]')]
            return [dict(slug=s, markets=ms)]
        if s == ev_hk["slug"]:
            return [dict(slug=s, markets=[mk(11, "20C", 0, 1, closed=False, op='["0.9", "0.1"]')])]   # not resolved yet
    return []
Q.get = fake_get
n = Q.snap(now=FROZEN_NOW, data=DATA, out_dir=RES, root=WORK)   # a day before Dec 25: no window open, identity stored
assert n == 0
ident = json.load(open(os.path.join(RES, Q.IDENTITY)))
assert ident["stored_ts"] == FROZEN_NOW and set(ident["identity"]) == set(Q.FROZEN)
assert os.path.exists(os.path.join(OUT, "offsite", "plan31", "res", Q.IDENTITY))
assert Q.snap(now=t_ny, data=DATA, out_dir=RES, root=WORK) == 7
assert Q.snap(now=t_ny + 3600, data=DATA, out_dir=RES, root=WORK) == 7          # a later quote: logged, never used
qf = os.path.join(DATA, "quotes_2026-12-24.jsonl")
assert os.path.exists(qf) and sum(1 for _ in open(qf)) == 14
assert os.path.getsize(os.path.join(OUT, "offsite", "plan31", "data", "quotes_2026-12-24.jsonl")) == os.path.getsize(qf)
assert all(c[1].get("tag_slug") != "x" for c in calls) and all(c[0] == "/events" for c in calls)
assert ident == json.load(open(os.path.join(RES, Q.IDENTITY)))                   # never re-created

# Hong Kong quote, written by hand into the file (its window is earlier)
with open(qf, "a") as f:
    f.write(json.dumps(rows_hk[0]) + "\n")
    f.write("{half a line\n")                                                     # a power cut: skipped
quotes = Q.all_quotes(DATA)
fr = Q.first_rows(quotes, FROZEN_NOW)
assert sorted(r["id"] for r in fr) == ["1", "11", "2", "3", "4", "5", "7"], [r["id"] for r in fr]
assert all(r["ts"] == t_ny for r in fr if r["city"] == "nyc")                    # the first quote of the window
assert Q.first_rows(quotes, t_ny) == []                                          # windows opened before the record: never
bl = Q.bets(fr)
by = {b["id"]: b for b in bl}
assert set(by) == {"1", "2", "11"}, by
assert by["1"]["side"] == "yes" and by["1"]["price"] == 0.90 and by["1"]["fee"] == 0.0009
assert by["2"]["side"] == "no" and abs(by["2"]["price"] - 0.95) < 1e-9 and by["2"]["fee"] == 0.0005
assert by["11"]["fee"] == by["11"]["fee_docs"] == Q.fee(0.88, 0.05, 1)            # no fee settings: the docs' 0.05
assert Q.fee(0.9, 0.05, 1) == 0.0045 and Q.fee(0.9, 0.0, 1) == 0.0
assert abs(Q.fee(0.9, 0.05, 0.5) - __import__("math").ceil(0.05 * (0.09 ** 0.5) * 10000 - 1e-9) / 10000) < 1e-12
assert abs(Q.profit(by["1"], "yes") - (0.10 - 0.0009)) < 1e-9 and abs(Q.profit(by["2"], "yes") - (-0.95 - 0.0005)) < 1e-9
assert abs(Q.profit(by["1"], "yes", docs=True) - (0.10 - 0.0045)) < 1e-9

# results: stored once; an unresolved market waits; another payout is 'other'
assert Q.result_of(dict(closed=False, outcomePrices='["1","0"]')) is None
assert Q.result_of(dict(closed=True, outcomePrices='["0.5","0.5"]', umaResolutionStatus="resolved")) == "other"
assert Q.result_of(dict(closed=True, outcomePrices='["0.5","0.5"]', umaResolutionStatus="proposed")) is None
res, added = Q.settle(quotes, date(2026, 12, 26), RES, sleep=0)
assert added == 7 and res["1"]["result"] == "yes" and res["2"]["result"] == "yes" and "11" not in res
assert Q.settle(quotes, date(2026, 12, 24), RES, sleep=0)[1] == 0                # date not passed: nothing asked
res2, added2 = Q.settle(quotes, date(2026, 12, 26), RES, sleep=0)
assert added2 == 0 and res2 == res

# counting: Dec 25 waits for Hong Kong's result, then 7 days pass
use, left = Q.counted(fr, res, date(2026, 12, 27))
assert use == []
use, left = Q.counted(fr, res, date(2027, 1, 1))
assert use == [d] and left["11"] == "no result after 7 days" and "6" not in left   # 6 never had a valid quote
vals, info, bands, cities = Q.day_values(bl, res, use)
assert info["bets"] == 2 and info["won"] == 1 and info["left_out"] == 1
assert abs(info["total"] - (0.10 - 0.0009 - 0.95 - 0.0005)) < 1e-6
assert len(vals) == 1 and abs(vals[0] - info["total"] / 2) < 1e-6
assert info["losses"][0]["side"] == "no" and info["share_spread_4c"] == 1.0
assert bands["90-93c"]["bets"] == 1 and bands["94-97c"]["bets"] == 1 and cities["nyc"]["bets"] == 2

# the week look: comparison with fake Kalshi numbers; stored once
class FakeC:
    def close(self): pass
def fake_kalshi(win, ready=True):
    t = Q.tally([(dict(price=0.9), 0.09 if win else -0.91, win)] * 10)
    return lambda c, today: (ready, dict(T=t, C=Q.tally([]), both=t, per_day={}))
Q.kalshi_week = fake_kalshi(True, ready=False)
assert Q.week_look(quotes, res, FROZEN_NOW, FakeC(), date(2027, 1, 1), RES, WORK)[1] == "not due"   # Kalshi not ready
assert Q.week_look(quotes, res, FROZEN_NOW, FakeC(), date(2026, 12, 31), RES, WORK)[1] == "not due"
Q.kalshi_week = fake_kalshi(True)
assert Q.week_look(quotes, res, FROZEN_NOW, FakeC(), date(2027, 1, 2), RES, WORK)[1] == "not due"   # HK unresolved
rec, msg = Q.week_look(quotes, res, FROZEN_NOW, FakeC(), Q.WEEK_BY, RES, WORK)
assert msg == "stored" and rec["verdict"].startswith("Polymarket's favorites did not make money"), rec["checks"]
assert "stats" not in rec
assert rec["checks"] == dict(total_above_zero_both_fees=False, enough_bets=False)
assert rec["descriptive"]["per_bet_vs_kalshi_temperature"].endswith("+9.00c") and rec["descriptive"]["left_out_flag"]
assert os.path.exists(os.path.join(RES, "plan31_week.md")) and os.path.exists(os.path.join(OUT, "offsite", "plan31", "res", "plan31_week.json"))
assert "did not make money" in open(os.path.join(RES, "plan31_week.md")).read()
assert Q.week_look(quotes, res, FROZEN_NOW, FakeC(), Q.WEEK_BY, RES, WORK)[1] == "already stored"

# a winning week reads "looked better" only with all three checks
shutil.rmtree(os.path.join(OUT, "offsite", "plan31", "res")); os.remove(os.path.join(RES, "plan31_week.json"))
win_res = {k: dict(result=("no" if k == "2" else v["result"])) for k, v in res.items()}
win_res["11"] = dict(result="yes")
os.makedirs(os.path.join(OUT, "offsite", "plan31", "res"), exist_ok=True)
shutil.copy2(os.path.join(RES, Q.IDENTITY), os.path.join(OUT, "offsite", "plan31", "res", Q.IDENTITY))
Q.MIN_PER_DAY = 3.0 / 7 - 1e-9
Q.kalshi_week = lambda c, today: (True, dict(T=Q.tally([(dict(price=0.97), 0.02, True)] * 5), C=Q.tally([]), both=Q.tally([(dict(price=0.97), 0.02, True)] * 5), per_day={}))
assert Q.week_look(quotes, win_res, FROZEN_NOW, FakeC(), date(2027, 1, 1), RES, WORK)[1] == "not due"   # 6 week days without quotes
rec, msg = Q.week_look(quotes, win_res, FROZEN_NOW, FakeC(), Q.WEEK_BY, RES, WORK)
assert msg == "stored" and rec["verdict"].startswith("Polymarket's favorites made money"), rec["checks"]
Q.MIN_PER_DAY = 5

# a code change stops the looks
other = os.path.join(OUT, "work2"); shutil.rmtree(other, ignore_errors=True)
shutil.copytree(WORK, other, ignore=shutil.ignore_patterns(".git", "graphify-out", "paper.db", "backups", "logs", "data"))
with open(os.path.join(other, "research", "plan31.py"), "a") as f:
    f.write("\n# changed\n")
assert Q.identity_problems(RES, other) == ["research/plan31.py"]
os.remove(os.path.join(RES, "plan31_week.json"))
shutil.rmtree(os.path.join(OUT, "offsite", "plan31", "res")); os.makedirs(os.path.join(OUT, "offsite", "plan31", "res"))
shutil.copy2(os.path.join(RES, Q.IDENTITY), os.path.join(OUT, "offsite", "plan31", "res", Q.IDENTITY))
r_, m_ = Q.week_look(quotes, res, FROZEN_NOW, FakeC(), Q.WEEK_BY, RES, other)
assert r_ is None and "stopped" in m_, m_

# no identity record after the deadline: none is created
r2 = os.path.join(OUT, "res2"); shutil.rmtree(r2, ignore_errors=True)
shutil.rmtree(os.path.join(OUT, "offsite", "plan31", "res2"), ignore_errors=True)
rec_, prob = Q.ensure_identity(r2, WORK, now=Q.FREEZE_BY + 1)
assert rec_ is None and "deadline" in prob and not os.path.exists(os.path.join(r2, Q.IDENTITY))

# forward look: not due with one day; status runs
assert Q.look(quotes, res, FROZEN_NOW, 40, date(2027, 1, 7), RES, WORK)[1] == "not due"
msg = Q.status(quotes, res, FROZEN_NOW, date(2027, 1, 7), RES, WORK)
assert "2 bets, 1 won" in msg, msg

# review fixes: list-form outcomePrices, missing feesEnabled, missing id, damaged results, lost quotes, network break
assert Q.result_of(dict(closed=True, outcomePrices=["1", "0"])) == "yes" and Q.result_of(dict(closed=True, outcomePrices='[0, 1.0]')) == "no"
m_nofee = mk(41, "x", 0.89, 0.90); del m_nofee["feesEnabled"]; m_nofee["feeSchedule"] = None
m_noid = mk(None, "y", 0.89, 0.90)
rr, _ = Q.quote_rows([dict(slug="highest-temperature-in-nyc-on-december-26-2026", markets=[m_nofee, m_noid])], utc0 + 86400 - 3 * 3600)
assert len(rr) == 1 and rr[0]["fees"] is None
bb = Q.bets([dict(rr[0], day=date(2026, 12, 26), yes_ask=0.90, no_ask=0.11)])
assert bb[0]["fee"] == Q.fee(0.90, 0.05, 1) == 0.0045
off_mk = dict(rr[0], fees=False, rate=0.0)
assert Q.bets([dict(off_mk, day=date(2026, 12, 26), yes_ask=0.90, no_ask=0.11)])[0]["fee"] == 0.0
resf = os.path.join(RES, Q.RES_FILE)
good = open(resf).read()
open(resf, "w").write("{broken")
r_, prob = Q.load_results(RES)
assert r_ == {} and "damaged" in prob
assert Q.settle(quotes, date(2026, 12, 26), RES, sleep=0)[1] == 0 and open(resf).read() == "{broken"   # never overwritten
open(resf, "w").write(good)
os.remove(qf)
q2 = Q.all_quotes(DATA)
assert os.path.exists(qf) and len(q2) == 14                       # restored from the off-folder copy (the HK line was local only)
def down(path, params=None, tries=4):
    raise OSError("network down")
Q.get = down
assert Q.snap(now=t_ny, data=DATA, out_dir=RES, root=WORK) == 0
asked = []
def down2(path, params=None, tries=4):
    asked.append(params.get("slug")); raise OSError("down")
Q.get = down2
r3 = os.path.join(OUT, "res3"); shutil.rmtree(r3, ignore_errors=True)
assert Q.settle(quotes, date(2026, 12, 26), r3, sleep=0)[1] == 0 and len(asked) == 1   # stops at the first failure

# the code never names an order endpoint, live.py, paper.db writes, or another host
src = open(os.path.join(WORK, "research", "plan31.py")).read()
for bad in ("import live", "clob.polymarket", "/order", "post(", "insert into", "update ", "delete from", "executescript"):
    assert bad not in src, bad
assert "requests.get(GAMMA" in src and src.count("https://") == 1

# the Kalshi side with the real frozen plan code on a made-up paper.db
import importlib, sqlite3
importlib.reload(Q)
import plan30 as K30
DB = os.path.join(OUT, "paper.db")
if os.path.exists(DB): os.remove(DB)
c = sqlite3.connect(DB)
c.executescript("""create table scans(scan_id text, started_ts real, kind text);
create table decisions(decision_id text, scan_id text, ts real, strategy_id text, ticker text, reason text, side text, day_start_ts real, bid real, ask real);
create table obs(ticker text, version text, result text);
create table market_results(ticker text, result text);""")
c.execute("insert into scans values('s1',0,'scan')")
def kadd(t, dd, bid, ask, res, strat):
    ds = datetime(dd.year, dd.month, dd.day, 5, tzinfo=timezone.utc).timestamp()
    c.execute("insert into decisions values(?,?,?,?,?,?,?,?,?,?)", (t, "s1", ds - 3 * 3600, strat, t, "INSUFFICIENT_EDGE", None, ds, bid, ask))
    c.execute("insert into obs values(?,?,?)", (t, "v3", None))
    if res: c.execute("insert into market_results values(?,?)", (t, res))
dk = date(2026, 12, 26); ds_ = dk.strftime("%y%b%d").upper()
kadd("KXHIGHNY-%s-B40" % ds_, dk, 0.89, 0.90, "yes", K30.STRATEGY)
kadd("KXHIGHNY-%s-B42" % ds_, dk, 0.05, 0.07, "no", K30.STRATEGY)
kadd("KXRAIN-%s-NYC" % ds_, dk, 0.89, 0.92, "yes", "forecast_alpha.rain.v3")
kadd("KXHIGHNY-27JAN02-B40", date(2027, 1, 2), 0.89, 0.90, "no", K30.STRATEGY)   # outside the week
c.commit(); c.close()
import plan7 as P7
cr = P7.connect_ro(DB)
ready, k = Q.kalshi_week(cr, date(2027, 1, 1))
assert ready and k["T"]["bets"] == 2 and k["T"]["won"] == 2 and k["C"]["bets"] == 1 and k["C"]["won"] == 1, k
assert k["both"]["bets"] == 3 and abs(k["T"]["total"] - (0.10 - 0.01 + 0.05 - 0.01)) < 1e-6, k["T"]
cr.close()
print("test_plan31: all passed")
