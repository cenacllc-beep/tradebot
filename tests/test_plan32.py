"""research/plan32.py (PLAN32: the same Kalshi daily-high brackets on Polymarket), offline."""
import json, os, shutil, sqlite3, sys, types
from datetime import date, datetime, timedelta, timezone
WORK, OUT = sys.argv[1], sys.argv[2]
sys.path[:0] = [WORK, os.path.join(WORK, "research")]
os.makedirs(OUT, exist_ok=True)
os.environ["TRADEBOT_OFFSITE_BACKUPS"] = os.path.join(OUT, "offsite")
for d_ in ("offsite", "res", "data"):
    shutil.rmtree(os.path.join(OUT, d_), ignore_errors=True)
import plan32 as M
import plan31 as Q
import plan7 as P7
import core
RES, DATA = os.path.join(OUT, "res"), os.path.join(OUT, "data")
T0 = M.FREEZE_BY - 86400

# keys (titles as gamma sends them, checked 2026-12-23: "62\u00b0F to 63\u00b0F"; Kalshi B62.5 = floor 62, cap 63)
assert M.kalshi_key("KXHIGHNY-26DEC25-B62.5") == ("nyc", date(2026, 12, 25), 62)
assert M.kalshi_key("KXHIGHTSEA-27JAN02-B44.5") == ("seattle", date(2027, 1, 2), 44)
assert M.kalshi_key("KXHIGHNY-26DEC25-T69") is None and M.kalshi_key("KXHIGHTBOS-26DEC25-B40.5") is None
assert M.poly_key(dict(title="62\u00b0F to 63\u00b0F", city="nyc", day="2026-12-25")) == ("nyc", date(2026, 12, 25), 62)
assert M.poly_key(dict(title="45\u00b0F or below", city="nyc", day="2026-12-25")) is None
assert M.poly_key(dict(title="62\u00b0F to 64\u00b0F", city="nyc", day="2026-12-25")) is None
assert set(M.CITIES.values()) <= set(Q.TZ) and set(M.SAME_STATION) <= set(M.CITIES.values())

# fees at 5 contracts
assert M.kalshi_fee_each(0.90) == core.fee(0.90, 5) / 5 == 0.008
assert abs(M.kalshi_fee_each(0.90, True) - 0.0063) < 1e-9
assert abs(M.poly_fee_each(0.90) - 0.0225 / 5) < 1e-9
assert abs(M.poly_fee_each(0.90, dict(fees=True, rate=0.01, exp=1)) - 0.0045 / 5) < 1e-9
assert M.poly_fee_each(0.90, dict(fees=False, rate=0)) == 0.0

# made-up paper.db: every quoted B bracket counts (no obs filter)
DB = os.path.join(OUT, "paper.db")
if os.path.exists(DB):
    os.remove(DB)
c = sqlite3.connect(DB)
c.executescript("""create table scans(scan_id text, started_ts real, kind text);
create table decisions(decision_id text, scan_id text, ts real, strategy_id text, ticker text, reason text, side text, day_start_ts real, bid real, ask real);""")
c.execute("insert into scans values('s1',0,'scan')")
def scan_ts(dd):
    return datetime(dd.year, dd.month, dd.day, 0, 55, tzinfo=timezone.utc).timestamp()
def kadd(t, dd, bid, ask):
    ds = datetime(dd.year, dd.month, dd.day, 5, tzinfo=timezone.utc).timestamp()
    c.execute("insert into decisions values(?,?,?,?,?,?,?,?,?,?)", (t, "s1", scan_ts(dd), "forecast_alpha.temp.v3", t, "X", None, ds, bid, ask))
d1, d2 = date(2026, 12, 25), date(2026, 12, 26)
kadd("KXHIGHMIA-26DEC25-B62.5", d1, 0.89, 0.90)    # YES 90c on Kalshi
kadd("KXHIGHMIA-26DEC25-B66.5", d1, 0.05, 0.07)    # NO 95c on Kalshi
kadd("KXHIGHMIA-26DEC25-B64.5", d1, 0.40, 0.42)    # no favorite on Kalshi
kadd("KXHIGHNY-26DEC25-B40.5", d1, 0.05, 0.07)     # different-station city
kadd("KXHIGHDEN-26DEC25-B30.5", d1, 0.05, 0.07)    # no Polymarket twin recorded
kadd("KXHIGHMIA-26DEC24-B60.5", date(2026, 12, 24), 0.05, 0.07)   # before FIRST_DAY
kadd("KXHIGHMIA-26DEC26-B70.5", d2, 0.04, 0.06)
c.commit(); c.close()
cr = P7.connect_ro(DB)
kr = M.kalshi_rows(cr)
cr.close()
assert sorted(r["ticker"] for r in kr) == ["KXHIGHDEN-26DEC25-B30.5", "KXHIGHMIA-26DEC25-B62.5", "KXHIGHMIA-26DEC25-B64.5",
                                          "KXHIGHMIA-26DEC25-B66.5", "KXHIGHMIA-26DEC26-B70.5", "KXHIGHNY-26DEC25-B40.5"]

def mk(mid, title, bid, ask, rate=0.01, closed=False, op=None):
    return dict(id=mid, groupItemTitle=title, bestBid=bid, bestAsk=ask, liquidityNum=500, feesEnabled=True,
                feeSchedule=dict(rate=rate, exponent=1), closed=closed, outcomePrices=op, umaResolutionStatus="resolved" if closed else None)
F = "\u00b0F"
ev_mia = dict(slug="highest-temperature-in-miami-on-december-25-2026", markets=[
    mk(1, "62" + F + " to 63" + F, 0.86, 0.87), mk(2, "66" + F + " to 67" + F, 0.06, 0.08), mk(3, "64" + F + " to 65" + F, 0.95, 0.96)])
ev_ny = dict(slug="highest-temperature-in-nyc-on-december-25-2026", markets=[mk(4, "40" + F + " to 41" + F, 0.04, 0.06)])
ev_mia2 = dict(slug="highest-temperature-in-miami-on-december-26-2026", markets=[mk(5, "70" + F + " to 71" + F, 0.03, 0.05)])
state = dict(events=[ev_mia, ev_ny])
def fake_get(path, params=None, tries=4):
    if params.get("tag_slug"):
        return state["events"] if params.get("offset") == 0 and params["tag_slug"] == "weather" else []
    s = params["slug"]
    if not state.get("settled"):
        return [e for e in state["events"] if e["slug"] == s]
    if s == ev_mia["slug"]:
        return [dict(slug=s, markets=[mk(1, "", 0, 1, closed=True, op='["1", "0"]'), mk(2, "", 0, 1, closed=True, op='["1", "0"]'),
                                      mk(3, "", 0, 1, closed=True, op='["1", "0"]')])]
    if s == ev_ny["slug"]:
        return [dict(slug=s, markets=[mk(4, "", 0, 1, closed=True, op='["0", "1"]')])]
    if s == ev_mia2["slug"]:
        return [dict(slug=s, markets=[mk(5, "", 0, 1, closed=True, op='["0", "1"]')])]
    return []
Q.get = fake_get
kcalls = []
fk = types.ModuleType("kalshi")
KR = {"KXHIGHMIA-26DEC25-B62.5": "yes", "KXHIGHMIA-26DEC25-B66.5": "no", "KXHIGHMIA-26DEC25-B64.5": "yes",
      "KXHIGHNY-26DEC25-B40.5": "no", "KXHIGHMIA-26DEC26-B70.5": "no"}
def kget(t):
    kcalls.append(t)
    return dict(result=KR.get(t, ""), status="finalized")
fk.get = kget
sys.modules["kalshi"] = fk

assert M.snap(now=T0, data=DATA, out_dir=RES, root=WORK) == 4        # never stores the identity record
assert not os.path.exists(os.path.join(RES, M.IDENTITY))
assert "freeze" in M.week_price([], [], date(2027, 1, 1), RES, WORK)[1]   # readings wait for the record
M.ensure_identity(RES, WORK, now=T0, create=True)                        # what `plan32.py freeze` does
ident = json.load(open(os.path.join(RES, M.IDENTITY)))
assert ident["stored_ts"] == T0 and set(ident["identity"]) == set(M.FROZEN)
assert os.path.exists(os.path.join(OUT, "offsite", "plan32", "res", M.IDENTITY))
assert M.snap_rows([ev_mia], datetime(2026, 12, 25, 5, 1, tzinfo=timezone.utc).timestamp()) == []   # Miami's day began
M.snap(now=scan_ts(d1) + 600, data=DATA, out_dir=RES, root=WORK)
state["events"] = [ev_mia2]
M.snap(now=scan_ts(d2) + 300, data=DATA, out_dir=RES, root=WORK)
quotes = M.all_quotes(DATA)
pl, un = M.pairs(kr, quotes)
assert sorted(x["ticker"] for x in pl) == ["KXHIGHMIA-26DEC25-B62.5", "KXHIGHMIA-26DEC25-B64.5", "KXHIGHMIA-26DEC25-B66.5",
                                          "KXHIGHMIA-26DEC26-B70.5", "KXHIGHNY-26DEC25-B40.5"]
assert [u["ticker"] for u in un] == ["KXHIGHDEN-26DEC25-B30.5"] and "identical" in un[0]["why"]
assert all(x["lag"] in (600.0, 300.0) for x in pl)      # the T0 quote was before Kalshi's: never used

N, K, P = (M.select(pl, w) for w in "NKP")
byN = {x["ticker"]: x for x in N}
assert set(byN) == {"KXHIGHMIA-26DEC25-B62.5", "KXHIGHMIA-26DEC25-B66.5", "KXHIGHMIA-26DEC26-B70.5", "KXHIGHNY-26DEC25-B40.5"}
assert {x["ticker"] for x in K} == set(byN)
assert {x["ticker"] for x in P} == set(byN) | {"KXHIGHMIA-26DEC25-B64.5"}   # YES at 96c on Polymarket only
x = byN["KXHIGHMIA-26DEC25-B62.5"]
assert x["side"] == "yes" and x["k_price"] == 0.90 and x["p_price"] == 0.87
assert x["k_cost"] == round(0.90 + 0.008, 6) and abs(x["p_cost"] - (0.87 + M.poly_fee_each(0.87))) < 1e-9
assert abs(byN["KXHIGHMIA-26DEC25-B66.5"]["p_price"] - 0.94) < 1e-9

# the price reading needs no results; fewer than 5 days: no clear difference
assert M.week_price(kr, quotes, date(2026, 12, 31), RES, WORK)[1] == "not due"
rec, msg = M.week_price(kr, quotes, date(2027, 1, 1), RES, WORK)
assert msg == "stored" and rec["verdict"] == "No clear price difference for the same bets"
pr = rec["primary"]["rounded_kalshi_fee"]
assert pr["pairs"] == 3 and pr["days"] == 2 and pr["price_part_c"] > 0
assert sum(rec["by_position"][w].get("pairs", 0) for w in ("below", "at", "above")) == 3
assert rec["N_different_station"]["pairs"] == 1 and rec["match_rate"]["all"] == dict(favorites=5, paired=4)
assert "rain" in open(os.path.join(RES, "plan32_week.md"), encoding="utf-8").read()
assert M.week_price(kr, quotes, date(2027, 1, 1), RES, WORK)[1] == "already stored"

# both verdicts, through the rule, on six made-up days
def mkb(i, kc, pc, kcf=None):
    return dict(day=date(2026, 12, 25) + timedelta(days=i), k_cost=kc, k_cost_fine=kcf if kcf is not None else kc - 0.003,
                p_cost=pc, p_cost_own=pc, k_price=kc - 0.008, p_price=pc - 0.002, city="miami", side="no", lag=60)
cheap_pm = [mkb(i, 0.95, 0.93) for i in range(6)]
assert M.verdict(M.price_summary(cheap_pm), M.price_summary(cheap_pm, "k_cost_fine")) == "Polymarket was cheaper for the same bets"
cheap_k = [mkb(i, 0.93, 0.95) for i in range(6)]
assert M.verdict(M.price_summary(cheap_k), M.price_summary(cheap_k, "k_cost_fine")) == "Kalshi was cheaper for the same bets"
five_two = [mkb(i, 0.95, 0.93) for i in range(5)] + [mkb(i, 0.93, 0.95) for i in range(5, 7)]
assert M.verdict(M.price_summary(five_two), M.price_summary(five_two, "k_cost_fine")) == "No clear price difference for the same bets"
assert M.price_summary(cheap_pm)["day_interval95_c"] == [2.0, 2.0]
fee_only = [mkb(i, 0.946, 0.94, 0.9435) for i in range(6)]     # +0.6c rounded, +0.35c unrounded: not both
assert M.verdict(M.price_summary(fee_only), M.price_summary(fee_only, "k_cost_fine")) == "No clear price difference for the same bets"

# results: Kalshi via kalshi.get, Polymarket via gamma; the results reading waits, then stores
assert M.week_results(kr, quotes, {}, {}, date(2027, 1, 1), RES, WORK)[1] == "not due"
bets = [b for w in "NKP" for b in M.select(pl, w)]
state["settled"] = True
bad_once = {"KXHIGHMIA-26DEC25-B62.5"}
def kget2(t):
    if t in bad_once:
        bad_once.discard(t); raise KeyError("market")
    return kget(t)
fk.get = kget2
kres, pres, added = M.settle(bets, date(2026, 12, 27), RES, sleep=0)
assert added[0] == 4 and "KXHIGHMIA-26DEC25-B62.5" not in kres          # one failure skipped, the rest recorded
fk.get = kget
kres, pres, added2 = M.settle(bets, date(2026, 12, 27), RES, sleep=0)
added = [added[0] + added2[0], added[1] + added2[1]]
assert added == [5, 5] and kres["KXHIGHMIA-26DEC25-B62.5"] == "yes" and pres["2"] == "yes" and len(set(kcalls)) == 5
assert M.settle(bets, date(2026, 12, 27), RES, sleep=0)[2] == [0, 0]
rr, msg = M.week_results(kr, quotes, kres, pres, date(2027, 1, 1), RES, WORK)
assert msg == "stored"
n_same = rr["N"]["same_station"]
assert n_same["pairs"] == 3 and n_same["ended_differently"] == 1 and n_same["k_won"] == 3 and n_same["p_won"] == 2
assert rr["N"]["different_station"]["pairs"] == 1 and rr["P"]["same_station"]["pairs"] == 4

# damaged results never overwritten; lost quotes restored; network trouble never crashes
kf = os.path.join(RES, M.KRES_FILE); good = open(kf).read(); open(kf, "w").write("{bad")
assert M.settle(bets, date(2026, 12, 27), RES, sleep=0)[2] == [0, 0] and open(kf).read() == "{bad"
open(kf, "w").write(good)
qf = sorted(os.listdir(DATA))[0]; os.remove(os.path.join(DATA, qf))
assert len(M.all_quotes(DATA)) == len(quotes)
def down(path, params=None, tries=4):
    raise OSError("down")
Q.get = down
assert M.snap(now=scan_ts(d1), data=DATA, out_dir=RES, root=WORK) == 0
assert M.look(kr, quotes, kres, pres, date(2027, 1, 7), RES, WORK)[1] == "not due"
assert "5 pairs of 6 Kalshi brackets" in M.status(kr, quotes, kres, pres, date(2027, 1, 7), RES, WORK)

# auto runs end to end on the made-up db
Q.get = fake_get
M.auto(db=DB, today=date(2027, 1, 2), out_dir=RES, root=WORK, data=DATA)

# identity: code changes stop the readings; none created after the deadline
other = os.path.join(OUT, "work2"); shutil.rmtree(other, ignore_errors=True)
shutil.copytree(WORK, other, ignore=shutil.ignore_patterns(".git", "graphify-out", "paper.db", "backups", "logs", "data"))
with open(os.path.join(other, "research", "plan32.py"), "a") as f:
    f.write("\n# changed\n")
assert M.identity_problems(RES, other) == ["research/plan32.py"]
r2 = os.path.join(OUT, "res2"); shutil.rmtree(r2, ignore_errors=True)
assert M.ensure_identity(r2, WORK, now=M.FREEZE_BY + 1, create=True)[0] is None
assert M.ensure_identity(r2, WORK, now=T0)[0] is None and not os.path.exists(os.path.join(r2, M.IDENTITY))

src = open(os.path.join(WORK, "research", "plan32.py"), encoding="utf-8").read()
for bad in ("import live", "clob.polymarket", "/order", "post(", "insert into", "update ", "delete from", "requests"):
    assert bad not in src, bad
print("test_plan32: all passed")
