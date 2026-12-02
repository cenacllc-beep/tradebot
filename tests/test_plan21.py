"""research/plan21.py (PLAN21: the walk-forward learning engine), on fake data. No network; git only in temporary
repositories the test creates itself (those sections are skipped, not failed, when git is missing or shallow).
Checks: no look-ahead in the fits, alpha bookkeeping (screen, confirmation, Holm, floors, drops), e-process validity and
caps, registry rules, start-condition waits, once-only freezes and scores, never an order.
python test_plan21.py WORK OUT"""
import os, sys, json, gzip, math, random, sqlite3, tempfile, io, contextlib
from datetime import date, datetime, timedelta, timezone
WORK = sys.argv[1]
os.makedirs(sys.argv[2], exist_ok=True)
OUT = tempfile.mkdtemp(dir=sys.argv[2])
LIVE = os.path.join(OUT, "live20")
os.environ["PLAN21_LIVE20"] = LIVE
sys.path.insert(0, os.path.join(WORK, "research")); sys.path.insert(0, WORK)
import plan21 as S
Q, P, P7 = S.Q, S.P, S.P7
ORIG_TRIAL_DB_AT = S.trial_db_at

RES = os.path.join(OUT, "results")
os.makedirs(RES, exist_ok=True)
S.RESULTS = RES
S.OUT = os.path.join(RES, "plan21")
S.DATA = os.path.join(OUT, "data", "plan21")
S.REGISTRY = os.path.join(OUT, "plan21_candidates.json")
S.CHANGELOG = os.path.join(OUT, "CHANGELOG.md")
Q.RESULTS = RES
QUIET = lambda *_: None   # noqa: E731
LP = S.LAPAZ


def lp(y, m, d, h=0, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=LP).timestamp()


# ---------- 0. boundaries ----------
src = open(os.path.join(WORK, "research", "plan21.py"), encoding="utf-8").read()
code = src.split('"""', 2)[2]
assert "/portfolio" not in src and "import live\n" not in src and "from live " not in src, "never an order, never live.py"
for bad in ("import numpy", "urllib", "requests", "httpclient", "http_kalshi", ".post(", "JsonClient"):
    assert bad not in code, bad
assert "paper.db" not in code.replace("trial/paper.db", "").replace('"trial", "paper.db"', ""), "only trial/paper.db"
assert P.bytes_hash(os.path.join(WORK, "research", "PLAN21.md")) == S.PLAN_SHA256, "PLAN21.md is the frozen text"
assert S.PLAN_SHA256 == "6bc9db27688b4f961c4d0cc2f0427c1aba1c47d9118af1678b37a19b0d9ca448"
assert (S.SCREEN, S.CONFIRM, S.BOOT_DRAWS, S.PLACEBO_DRAWS, S.MIN_BETS, S.MIN_DAYS) == (0.005, 0.025, 20000, 20000, 300, 20)
assert (S.SLOTS, S.MAX_REG_PER_MONTH, S.MAX_SUCCESSORS, S.E_BOUND, S.E_ACTIVE, S.E_TOTAL) == (6, 2, 2, 200.0, 6, 12)
assert S.ALLOWED_V3 == ("v3@ecb9ddc276bf", "v3@eca51ea91f19") and S.RAIN_STRATEGY == "forecast_alpha.rain.v3"
assert (S.FIRST_MONTH, S.LAST_MONTH) == ("2026-12", "2028-11") and len(S.programme_months()) == 24
assert abs(S.L_CHEAP - 0.107) < 1e-9, S.L_CHEAP    # 10c + 0.7c fee per contract (section 5: "about 0.11")
assert [c["id"] for c in S.STARTING] == ["P20R-ALT", "P20R-BTCETH", "RAIN-CAL", "RAIN-MIX"]
print("boundaries ok")

# ---------- 1. months and windows ----------
assert S.month_start("2026-12") == datetime(2026, 12, 1, 4, tzinfo=timezone.utc).timestamp()
assert S.add_month("2026-12") == "2027-01" and S.add_month("2027-01", -2) == "2026-11"
assert not S.freeze_open("2026-12", lp(2026, 12, 1, 0, 5))[0] and S.freeze_open("2026-12", lp(2026, 12, 1, 0, 10))[0]
assert S.freeze_open("2026-12", lp(2026, 12, 2, 23, 58))[0] and not S.freeze_open("2026-12", lp(2026, 12, 2, 23, 59))[0]
assert not S.freeze_open("2026-12", lp(2026, 12, 3))[0] and S.freeze_deadline("2026-12") == lp(2026, 12, 2, 23, 59)
assert S.score_from("2026-12") == lp(2027, 1, 8)
print("months ok")

# ---------- 2. the sparse ridge equals plan20's ----------
rnd = random.Random(3)
rows = []
for i in range(120):
    cont = tuple(rnd.uniform(-1, 1) * (j + 1) for j in range(S.K_CONT))
    rest = tuple(sorted({(S.K_CONT + rnd.randrange(4), 1.0), (S.K_CONT + 4 + rnd.randrange(3), 1.0)}))
    rows.append((date(2026, 1, 1 + i % 25), cont, rest, float(rnd.random() < 0.3 + 0.1 * cont[0])))
width = S.K_CONT + 7
dense = []
for _, cont, rest, _ in rows:
    d = list(cont) + [0.0] * 7
    for j, v in rest:
        d[j] = v
    dense.append(d)
Y = [r[3] for r in rows]
for lam in (1e-3, 0.1):
    a = S.ridge_sparse(rows, lam, width)
    b = Q.ridge_fit(dense, Y, lam, "python")
    assert a[4] == b[4] and all(abs(x - y) < 1e-9 for x, y in zip([a[0]] + list(a[1]), [b[0]] + list(b[1]))), (a, b)
    mdl = dict(intercept=a[0], coef=a[1], mean=a[2], sd=a[3])
    assert abs(S.log_loss_sparse(mdl, rows) - Q.log_loss(mdl, dense, Y)) < 1e-12
b1, t1 = S.cross_validate(rows, width, workers=1)
b2, t2 = S.cross_validate(rows, width, workers=2)
q1, qt = Q.cross_validate(dense, Y, [r[0] for r in rows], "python")
assert b1["strength"] == b2["strength"] == q1["strength"] and all(
    abs(x["mean"] - y["mean"]) < 1e-12 for x, y in zip(t1, qt)), "same cross-validation as plan20, serial or parallel"
print("ridge ok")

# ---------- 3. e-process: bound, cap from above only, caps, validity ----------
assert S.e_step(1.0, 5.0, 0.5) == 1.5, "x capped at 1 from above"
assert S.e_step(1.0, -1.0, 4.0) is None, "1 + lambda x < 0 fails the assertion (never clipped from below)"
assert S.e_step(2.0, -0.107, 0.5 / 0.107) == 1.0
for _ in range(2000):   # rain: Brier(mid) - Brier(q) >= -2|m - q| for every market
    m, q, y = rnd.random(), rnd.random(), float(rnd.random() < 0.5)
    assert (m - y) ** 2 - (q - y) ** 2 >= -2 * abs(m - q) - 1e-12
dd = S.e_days_rain([dict(day=date(2027, 1, 2), mid=0.4, q=0.4, result="yes"),
                    dict(day=date(2027, 1, 3), mid=0.4, q=0.6, result="yes")], "q", "mid")
assert len(dd) == 1 and abs(dd[0][2] - 0.5 / 0.4) < 1e-12, "a day with mean 2|m-q| = 0 is skipped; lambda 0.5/mean"
# validity: under no edge (mean-zero day values bounded by L) the chance of ever reaching 200 is at most 0.5%
L = S.L_CHEAP
lam = 0.5 / L
hits = 0
for run in range(3000):
    W, mx = 1.0, 1.0
    for d in range(300):
        x = rnd.choice([-L, L])
        W = S.e_step(W, x, lam)
        mx = max(mx, W)
    hits += mx >= 200
assert hits / 3000.0 <= 0.005 + 0.004, hits
# a real edge crosses
st, ev = S.e_update(dict(instances=[], started=0), "2027-01", [("A", "screen", [("d%d" % i, 0.05, lam) for i in range(60)])], {})
assert st["instances"][0]["status"] == "crossed" and st["instances"][0]["crossed"] == "2027-01" and st["started"] == 1
st2, _ = S.e_update(st, "2027-02", [("A", "screen", [("x", 0.5, lam)])], {"A": True})
assert st2["started"] == 1 and len(st2["instances"]) == 1, "crossed and blocked: no second instance"
st3, _ = S.e_update(st, "2027-05", [("A", "screen", [("x", 0.01, lam)])], {"A": False})
assert st3["started"] == 2 and st3["instances"][-1]["status"] == "active", "after a failed confirmation: another of the 12"
# 6 at a time, 12 in all
st = dict(instances=[], started=0)
st, ev = S.e_update(st, "2027-01", [("c%d" % i, "screen", [("d", 0.0, lam)]) for i in range(8)], {})
assert sum(1 for i in st["instances"] if i["status"] == "active") == 6 and st["started"] == 6
assert sum(1 for e in ev if e["event"].startswith("waiting")) == 2
st["instances"] = [dict(i, status="crossed", crossed="2027-01") for i in st["instances"]]
st, _ = S.e_update(st, "2027-02", [("n%d" % i, "screen", [("d", 0.0, lam)]) for i in range(10)], {})
assert st["started"] == 12 and sum(1 for i in st["instances"] if i["status"] == "active") == 6
st["instances"] = [dict(i, status="crossed", crossed="2027-02") for i in st["instances"]]
st, ev = S.e_update(st, "2027-03", [("z", "screen", [("d", 0.0, lam)])], {})
assert st["started"] == 12 and ev[0]["event"].startswith("waiting"), "never more than 12 in the programme"
st, ev = S.e_update(dict(instances=[], started=0), "2027-01", [("A", "screen", [("d", -1.0, 4.0), ("e", 0.1, 4.0)])], {})
assert st["instances"][0]["status"] == "stopped" and st["instances"][0]["days"] == 0, "failed assertion stops it, reported"
st, ev = S.e_update(dict(instances=[], started=0), "2027-01", [("A", "screen", [])], {})
assert st["started"] == 0, "no instance without a scored day"
print("e-process ok")

# ---------- 4. alpha bookkeeping ----------
tr = dict(p_t=0.004)
assert S.judge(tr, [0.001, 0.0049], 0.005, 300, 20, {}) == (None, 0.0049, True)
assert S.judge(tr, [0.0051], 0.005, 300, 20, {})[2] is False, "every check must clear the level"
assert S.judge(tr, [0.001], 0.005, 299, 20, {})[0].startswith("fewer than 300"), "floor: 300 bets"
assert S.judge(tr, [0.001], 0.005, 300, 19, {})[0] is not None, "floor: 20 days"
assert "300 markets" in S.judge(tr, [0.001], 0.005, 299, 20, {}, "markets")[0], "the floor's unit is passed in"
assert "5%" in S.judge(tr, [], 0.005, 400, 25, dict(outcome_share=0.051))[0]
assert "20%" in S.judge(tr, [], 0.005, 400, 25, dict(missing_share=0.21))[0]
h = S.holm([dict(id="a", p=0.01), dict(id="b", p=0.012), dict(id="c", p=0.02)])
assert [round(x["holm_level"], 6) for x in h] == [0.008333, 0.0125, 0.025] and [x["holm_passed"] for x in h] == [False] * 3
h = S.holm([dict(id="a", p=0.008), dict(id="b", p=0.012), dict(id="c", p=None)])
assert [x["holm_passed"] for x in h] == [True, True, False], "a not-testable confirmation sorts last: not confirmed"
assert S.holm([dict(id="a", p=0.025)])[0]["holm_passed"], "one candidate confirms at 2.5%"


def fake_bets(edge, days=30, per=20, seed=1):
    r = random.Random(seed)
    bets, cands = [], []
    for k in range(days):
        d = date(2027, 1, 1) + timedelta(days=k)
        for i in range(per):
            price = r.choice([0.03, 0.05, 0.08])
            win = float(r.random() < price + Q.fee_per_contract(price) + edge)
            b = Q.bet_row(d, "KXSOL15M", "crypto", 1 + i % 13, "yes", price, price, win, 0.5, "T")
            bets.append(b)
            cands.append(b)
            for _ in range(2):
                cands.append(Q.bet_row(d, "KXSOL15M", "crypto", 1 + i % 13, "no", price, price,
                                       float(r.random() < price), 0.1, "U"))
    return bets, cands


period = [date(2027, 1, 1) + timedelta(days=k) for k in range(31)]
nodrop = dict(outcome_share=0.0, missing_share=0.0)
good = S.test_15(*fake_bets(0.30), period, nodrop, S.SCREEN)
assert good["passed"] and good["checks"]["p_boot"] <= 0.005 and good["checks"]["p_poisson_binomial"] <= 0.005
null = [S.test_15(*fake_bets(0.0, seed=s), period, nodrop, S.SCREEN)["passed"] for s in range(1, 9)]
assert sum(null) == 0, null
few = S.test_15(*fake_bets(0.3, days=10), period, nodrop, S.SCREEN)
assert not few["passed"] and few["not_testable"].startswith("fewer than"), "floors"
print("checks ok")

# ---------- 5. registry rules ----------
def entry(cid, registered="2026-12-20T10:00:00-04:00", first="2027-01", **kw):
    e = dict(id=cid, registered=registered, origin=kw.pop("origin", "user"), first_month=first, data="live20",
             fit="ridge", rule="p >= ask + fee + 0.01", statistic="profit", floors="300/20", placebo="matched",
             eprocess=dict(L=S.L_CHEAP), reviewed="statistician 2026-12-21", kind="p20ridge",
             params=dict(groups=["crypto"]))
    e.update(kw)
    e["sha256"] = S.entry_sha(e)
    return e


BYFIELD = lambda e: S.parse_iso(e["registered"])   # noqa: E731  (unit tests: the entry's own time stands for its commit)
VR = lambda ents: S.validate_registry(ents, BYFIELD)   # noqa: E731
v, bad = VR([entry("N1"), entry("N2")])
assert [c["id"] for c in v] == ["N1", "N2"] and not bad
v, bad = VR([entry("N1"), entry("N2"), entry("N3")])
assert "N3" in bad and "2 registrations" in bad["N3"], "at most 2 a month"
e = entry("N1"); e["rule"] = "changed"
assert "sha256" in VR([e])[1]["N1"], "definition hash"
assert "25th" in VR([entry("N1", registered="2026-12-26T00:00:00-04:00")])[1]["N1"], "deadline"
assert not VR([entry("N1", registered="2026-12-25T23:59:00-04:00")])[1]
assert "reused" in VR([entry("N1"), entry("N1", registered="2026-11-20T10:00:00-04:00")])[1]["N1"]
assert "reused" in VR([entry("RAIN-CAL")])[1]["RAIN-CAL"]
assert "report" in VR([entry("N1", origin="report-2026-12")])[1]["N1"], "report k -> first month k+2"
assert not VR([entry("N1", first="2027-02", origin="report-2026-12")])[1]
for o in ("User", "report-2026-1", "report-2026-12 ", "report-2026-12\n", "report-\u0662\u0660\u0662\u0666-12", "idea", "",
          None):
    assert "origin" in VR([entry("N1", origin=o)])[1]["N1"], o
assert "not implemented" in VR([entry("N1", kind="magic")])[1]["N1"]
for fmx in ("2027-02\n", "2027-0\u0662", "2027-2"):
    assert "first_month" in VR([entry("N1", first=fmx)])[1]["N1"], repr(fmx)
assert "review" in VR([entry("N1", reviewed="")])[1]["N1"]
assert "not committed" in S.validate_registry([entry("N1")], lambda e: None)[1]["N1"], "uncommitted entries never run"
succ = [entry("A1", registered="2026-12-01T10:00:00-04:00", supersedes="P20R-ALT"),
        entry("A2", registered="2027-01-01T10:00:00-04:00", first="2027-02", supersedes="A1"),
        entry("A3", registered="2027-01-02T10:00:00-04:00", first="2027-02", supersedes="P20R-ALT")]
v, bad = VR(succ)
assert [c["id"] for c in v] == ["A1", "A2"] and "successors" in bad["A3"], "at most 2 successors per original idea"
assert S.superseded_at(dict(id="P20R-ALT"), "2027-01", v) and not S.superseded_at(dict(id="P20R-ALT"), "2026-12", v)

# registration time and append-only from git (a temporary repository)
import subprocess, shutil
HAVE_GIT = shutil.which("git") is not None
if not HAVE_GIT:
    print("git sections skipped: git is not installed")
    print("PLAN21 tests passed (git sections skipped)")
    sys.exit(0)


def g(repo, *args, when=None):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@example.invalid")
    if when:
        env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    return subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True, check=True, env=env).stdout


def new_repo(name):
    repo = os.path.join(OUT, name)
    os.makedirs(os.path.join(repo, "research"))
    g(repo, "init", "-q")
    return repo


def commit_registry(repo, ents, when):
    path = os.path.join(repo, "research", "plan21_candidates.json")
    json.dump(dict(candidates=ents), open(path, "w"))
    g(repo, "add", "-A")
    g(repo, "commit", "-q", "-m", "registry", when=when)
    return path


GR = new_repo("gitreg")
S.REPO = GR
assert S.shallow_problem() is None, "a temporary repository is a full one"
late = entry("L1", registered="2026-12-20T10:00:00-04:00")   # its own field says Dec 20, but it was committed Dec 27
reg = commit_registry(GR, [], "2026-11-27T10:00:00-04:00")
reg = commit_registry(GR, [entry("N1")], "2026-12-20T10:00:00-04:00")
reg = commit_registry(GR, [entry("N1"), late], "2026-12-27T10:00:00-04:00")
assert abs(S.git_first_commit(entry("N1"), reg) - S.parse_iso("2026-12-20T10:00:00-04:00")) < 1
S.REGISTRY = reg
v, bad = S.validate_registry([entry("N1"), late])
assert [c["id"] for c in v] == ["N1"] and "committed after the 25th" in bad["L1"], "the commit time, not the field, counts"
text = "x %s y" % P.bytes_hash(reg)
assert S.registry_problems(reg, text) == [], "append-only over the whole history"
assert "not recorded" in S.registry_problems(reg, "nothing")[0]
reg = commit_registry(GR, [late], "2026-12-28T10:00:00-04:00")   # an entry removed in a later commit
assert "append-only" in S.registry_problems(reg, "x %s y" % P.bytes_hash(reg))[0], "history, not only the last version"
GR2 = new_repo("gitreg2")
S.REPO = GR2
reg2 = commit_registry(GR2, [entry("N1")], "2026-12-20T10:00:00-04:00")
json.dump(dict(candidates=[entry("N9")]), open(reg2, "w"))   # the working copy edits a committed entry
assert "append-only" in S.registry_problems(reg2, "x %s y" % P.bytes_hash(reg2))[0]
assert "missing" in S.registry_problems(os.path.join(OUT, "none.json"), "")[0]
SH = os.path.join(OUT, "shallow")   # a shallow clone (depth 1) of a repository with history fails closed
g(OUT, "clone", "-q", "--depth", "1", "file://" + GR, SH)
if g(SH, "rev-parse", "--is-shallow-repository").strip() == "true":
    S.REPO = SH
    shreg = os.path.join(SH, "research", "plan21_candidates.json")
    assert "shallow" in S.registry_problems(shreg, "x %s" % P.bytes_hash(shreg))[0]
    assert S.git_first_commit(late, shreg) is None
    try:
        S.trial_db_at(S.month_start("2026-12"))
        raise AssertionError("a shallow clone must not be read for trial/paper.db")
    except RuntimeError as ex:
        assert "shallow" in str(ex)
else:
    print("shallow-clone check skipped: git made a full clone")
S.REPO = GR2
outside = os.path.join(OUT, "outside.json")
json.dump(dict(candidates=[]), open(outside, "w"))
assert "git history" in S.registry_problems(outside, "x %s" % P.bytes_hash(outside))[0], "outside the repository: fail closed"
print("registry ok")

# ---------- 6. retirement and slots ----------
mk = lambda k, mean, sp=False: dict(month=k, mean=mean, screen_pass=sp, role="screen")   # noqa: E731
hist = {"X": dict(months=[mk("2027-01", 0.1), mk("2027-02", -0.1), mk("2027-03", 0.0), mk("2027-04", -0.2)],
                  passes=[], pending=None, confirmations=[], confirmed=None, confirm_failed=[])}
assert "3 scored months" in S.retired_at(dict(id="X"), "2027-06", hist)
hist["X"]["months"][-1]["mean"] = 0.2
assert S.retired_at(dict(id="X"), "2027-06", hist) is None
hist["X"]["months"] = [mk("2027-%02d" % i, 0.1 if i % 2 else -0.1) for i in range(1, 7)]
assert "6 scored months" in S.retired_at(dict(id="X"), "2027-08", hist)
hist["X"]["passes"] = [dict(month="2027-03")]
assert S.retired_at(dict(id="X"), "2027-08", hist) is None, "counted from the last screening pass"
many = [dict(id="c%d" % i, kind="p20ridge", params=dict(groups=["crypto"]), first_month="2027-01") for i in range(8)]
hh = {"c7": dict(months=[], passes=[], pending="2027-01", confirmations=[], confirmed=None, confirm_failed=[])}
hh["c7"]["months"] = [mk("2026-%02d" % i, -0.1) for i in (10, 11, 12)]   # would retire, but a confirmation is pending
many.append(dict(id="c8", kind="p20ridge", params=dict(groups=["crypto"]), first_month="2027-01", supersedes="c7"))
holders, waiting = S.plan_slots("2027-01", many, hh, text="")
assert len(holders) == 6 and holders[0] == ("c7", "confirmation"), "a confirming candidate takes a slot first"
assert "c7" not in waiting, "no retirement and no supersession while its confirmation is pending"
hh["c7"]["pending"] = None
assert "3 scored months" in S.plan_slots("2027-01", many, hh, text="")[1]["c7"], "once judged, retirement applies"
hh["c7"]["months"] = []
assert "superseded by c8" in S.plan_slots("2027-01", many, hh, text="")[1]["c7"], "once judged, supersession applies"
many.pop()
assert sum(1 for w in waiting.values() if "no slot" in w) == 3
print("slots ok")

# ---------- 7. waits checked by code (from the result file, never the heading's words) ----------
open(S.CHANGELOG, "w").write("# log\n## 2026-11-29 11:00 (La Paz) - PLAN20 scored once; statistics review\n")
assert "no stored result" in S.wait_plan20(), "a misleading heading with no result file does not count"
r20 = os.path.join(RES, "plan20_result.json")
json.dump(dict(plan_sha256="0" * 64, verdict="no edge shown", scored="2026-11-29T15:00:00+00:00"), open(r20, "w"))
open(S.CHANGELOG, "a").write("sha %s\n" % P.bytes_hash(r20))
assert "frozen plan" in S.wait_plan20(), "a result under another plan text does not count"
json.dump(dict(plan_sha256=Q.PLAN_SHA256, verdict="no edge shown", scored="2026-11-29T15:00:00+00:00"), open(r20, "w"))
assert "not recorded in CHANGELOG" in S.wait_plan20(), "the result file's SHA-256 must be in CHANGELOG.md"
json.dump(dict(plan_sha256=Q.PLAN_SHA256, verdict="no edge shown"), open(r20, "w"))
open(S.CHANGELOG, "a").write("sha %s\n" % P.bytes_hash(r20))
assert "stored time" in S.wait_plan20()
json.dump(dict(plan_sha256=Q.PLAN_SHA256, verdict="no edge shown", scored="2026-11-29T15:00:00.123456+00:00"), open(r20, "w"))
open(S.CHANGELOG, "w").write("## 2026-11-29 - the cheap-side test came back: no edge (result %s)\n" % P.bytes_hash(r20))
assert S.wait_plan20() is None, "a heading worded differently counts once the result and its hash are there"
r15 = os.path.join(RES, "plan15_result.json")
json.dump(dict(plan="research/PLAN15.md", scored="2027-01-02T14:00:00+00:00", tests=[dict(name="BTC k=2")]), open(r15, "w"))
open(S.CHANGELOG, "a").write("## 2027-01-02 - PLAN15 scored once (%s)\n" % P.bytes_hash(r15))
assert "frozen plan" in S.wait_plan15("2027-03"), "PLAN15's result needs its identity record's frozen plan hash"
json.dump({"identity": {"file:research/PLAN15.md": S.PLAN15_SHA256}}, open(os.path.join(RES, "plan15_identity.json"), "w"))
assert "no earlier than 2027-02" in S.wait_plan15("2027-01") and S.wait_plan15("2027-02") is None
json.dump({"identity": {"file:research/PLAN15.md": "1" * 64}}, open(os.path.join(RES, "plan15_identity.json"), "w"))
assert "frozen plan" in S.wait_plan15("2027-03")
os.remove(r15)
assert "PLAN7, PLAN8, PLAN9" in S.wait_plans789()
json.dump(dict(verdict="continue to the final look at 110 forward market days"), open(os.path.join(RES, "plan7_score_60.json"), "w"))
assert "PLAN7" in S.wait_plans789(), "a futility look that continues is not a final look"
json.dump(dict(verdict="stop: no edge demonstrated (futility look)"), open(os.path.join(RES, "plan8_score_60.json"), "w"))
json.dump(dict(verdict="no edge demonstrated"), open(os.path.join(RES, "plan7_score_110.json"), "w"))
assert S.wait_plans789() == "waits for the final looks of PLAN9"
json.dump(dict(look=110, tests={}), open(os.path.join(RES, "plan9_look110.json"), "w"))
assert S.wait_plans789() is None
print("waits ok")

# ---------- 8. fake live20 data (15-minute) ----------
json.dump(dict(series=[dict(ticker="KXSOL15M", group="crypto", title=""), dict(ticker="KXGOLD15M", group="metals", title=""),
                       dict(ticker="KXBTC15M", group="btceth", title="")],
               groups=dict(crypto=["KXSOL15M"], metals=["KXGOLD15M"], btceth=["KXBTC15M"])),
          open(os.path.join(RES, "plan20_series.json"), "w"))
results = {}
bundles = {}


def kc(o, m, yb, ya):
    blk = lambda v: dict(close_dollars="%.4f" % v, high_dollars="%.4f" % (v + 0.005), low_dollars="%.4f" % (v - 0.005))  # noqa
    return dict(end_period_ts=o + 60 * m, yes_bid=blk(yb), yes_ask=blk(ya), price=dict(close_dollars="%.4f" % ya),
                volume_fp="3", open_interest_fp="50")


def add_window(series, close, r, settled=None, fetched=None, result=None):
    o = close - 900
    t = "%s-%d" % (series, close)
    base = r.choice([0.03, 0.05, 0.07])
    cs = [kc(o, m, round(base - 0.02, 2), round(base + r.choice([-0.01, 0, 0.01]), 2)) for m in range(1, 15)]
    res = result or ("yes" if r.random() < 0.06 else "no")
    results[t] = dict(result=res, yes_pay=1.0 if res == "yes" else 0.0, no_pay=0.0 if res == "yes" else 1.0,
                      status="finalized", close=close, settled_ts=settled if settled is not None else close + 300)
    d = Q.lapaz_date(close)
    bundles.setdefault((series, d), {})[t] = dict(open=o, close=close, period_interval=1, candlesticks=cs,
                                                 fetched=fetched if fetched is not None else close + 600)
    return t


def write_live():
    os.makedirs(LIVE, exist_ok=True)
    json.dump(results, open(os.path.join(LIVE, "results.json"), "w"))
    for (s, d), ms in bundles.items():
        p = os.path.join(LIVE, "candles", s, "%s.json.gz" % d.isoformat())
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with gzip.open(p, "wt", encoding="utf-8") as f:
            json.dump(dict(markets=ms), f)
    S._BUNDLES.clear()
    S._GAP_CACHE.clear()


r = random.Random(7)
for k in range(26):   # fit data: Nov 1-26 (and two October days), 2 windows a day per series
    d0 = lp(2026, 11, 1) + 86400 * k
    for s in ("KXSOL15M", "KXGOLD15M"):
        for h in (3, 15):
            add_window(s, int(d0 + 3600 * h), r)
for k in range(31):   # December: 3 windows a day per series (scored)
    d0 = lp(2026, 12, 1) + 86400 * k
    for s in ("KXSOL15M", "KXGOLD15M"):
        for h in (2, 10, 18):
            add_window(s, int(d0 + 3600 * h), r)
edge_open = add_window("KXSOL15M", int(lp(2026, 12, 1, 0, 10)), r)   # first decision 23:56 Nov 30: not scored
edge_in = add_window("KXSOL15M", int(lp(2026, 12, 1, 0, 15)), r)     # first decision 00:01 Dec 1: scored
write_live()
# snapshots for every December minute (one row a minute), so live20 has no gaps there
os.makedirs(LIVE, exist_ok=True)
for k in range(32):
    d0 = int(lp(2026, 11, 30) + 86400 * k)
    name = datetime.fromtimestamp(d0, timezone.utc).strftime("snap-%Y%m%d-0400.jsonl.gz")
    with gzip.open(os.path.join(LIVE, name), "wt") as f:
        for mi in range(d0 - d0 % 60, d0 + 86400, 60):
            f.write(json.dumps(dict(minute=mi, ticker="X-%d" % mi, series="KXSOL15M")) + "\n")
S1 = S.STARTING[0]
groups = S.series_groups()
assert S.series_of_candidate(S1, groups) == ["KXGOLD15M", "KXSOL15M"] and S.series_of_candidate(S.STARTING[1], groups) == ["KXBTC15M", "KXETH15M"]
wins_, drops = S.score_windows(["KXGOLD15M", "KXSOL15M"], "2026-12", groups)
tick = {m["ticker"] for w in wins_ for m in w[4]}
assert edge_in in tick and edge_open not in tick, "only markets whose first decision moment is after the freeze"
assert drops["windows"] == 31 * 6 + 1 and drops["windows_no_candles"] == 0
assert S.gap_windows(["KXGOLD15M", "KXSOL15M"], "2026-12", {(w[3], w[1]) for w in wins_}) == 0
snap5 = os.path.join(LIVE, "snap-20261205-0400.jsonl.gz")   # live20 logged nothing on Dec 5 (La Paz)
os.rename(snap5, snap5 + ".off")
S._GAP_CACHE.clear()
assert S.gap_windows(["KXGOLD15M", "KXSOL15M"], "2026-12", {(w[3], w[1]) for w in wins_}) == 96 * 2 - 6, \
    "a slot with no snapshot row counts once per candidate series logged that day, known windows excepted"
os.rename(snap5 + ".off", snap5)
S._GAP_CACHE.clear()
st = dict(instances=[dict(no=1, id="R", status="active", W=3.0, days=5)], started=1)
S.end_retired(st, ["R"])
assert st["instances"][0]["status"] == "ended", "a retired candidate's e-process ends"
print("15-minute data ok")

# ---------- 9. no look-ahead in the 15-minute fit ----------
cut = S.month_start("2026-12")
m1, why = S.fit_p20ridge(S1, "2026-12", cut, workers=1, log=QUIET)
assert m1 is not None, why
assert m1["days"] == 26 and m1["series"] == ["KXGOLD15M", "KXSOL15M"]
# data on or after the cutoff: a late-settled November window, a November window whose candles were fetched late, a
# window closing at the cutoff, and every December window flipped to "yes"
add_window("KXSOL15M", int(lp(2026, 11, 27, 5)), r, settled=cut + 10)
add_window("KXGOLD15M", int(lp(2026, 11, 28, 5)), r, fetched=cut)
add_window("KXSOL15M", int(cut), r, result="yes")
for t, e in results.items():
    if e["close"] >= cut:
        e["result"] = "yes"
write_live()
m2, _ = S.fit_p20ridge(S1, "2026-12", cut, workers=1, log=QUIET)
assert m2["fit_rows_sha256"] == m1["fit_rows_sha256"] and m2["coef"] == m1["coef"], "no data on or after the cutoff"
assert m2["markets_left_out"] == m1["markets_left_out"] + 2
for t, e in results.items():   # restore December's results for the score
    if e["close"] >= cut:
        e["result"] = "yes" if random.Random(e["close"]).random() < 0.06 else "no"
write_live()
print("15-minute look-ahead ok")

# ---------- 10. fake trial/paper.db (rain) ----------
TDB = os.path.join(OUT, "trial_paper.db")
c = sqlite3.connect(TDB)
c.executescript("""create table obs(ticker text,version text,ts real,fc real,mid real,result text,market_type text,
                   primary key(ticker,version));
create table decisions(decision_id text primary key,ts real,strategy_id text,model_version text,ticker text);
create table market_results(ticker text primary key,result text,recorded_ts real);
create table v4_obs(ticker text primary key,ts real,fc real,mid real,result text);""")
CITIES = ["NYC", "SEA", "MIA", "CHI", "DEN", "PHX", "LAX", "BOS", "ATL", "DAL", "AUS", "SFO"]
rr = random.Random(11)
n_dec = 0


def add_market(d, city, recorded=None, version="v3@eca51ea91f19", off=0.001, v4ts=None):
    global n_dec
    t = "KXRAIN-%s-%s" % (d.strftime("%y%b%d").upper(), city)
    ts = datetime(d.year, d.month, d.day, 0, 55, tzinfo=timezone.utc).timestamp()
    p = rr.random()
    y = "yes" if rr.random() < p else "no"
    mid = min(0.99, max(0.01, p + rr.uniform(-0.1, 0.1)))
    fc = min(0.99, max(0.01, 0.6 * p + rr.uniform(-0.05, 0.05)))
    c.execute("insert into obs values(?,?,?,?,?,?,?)", (t, "v3", ts, fc, mid, y, "rain"))
    n_dec += 1
    c.execute("insert into decisions values(?,?,?,?,?)", ("d%d" % n_dec, ts + off, S.RAIN_STRATEGY, version, t))
    c.execute("insert into market_results values(?,?,?)", (t, y, recorded or ts + 86400 * 1.5))
    c.execute("insert into v4_obs values(?,?,?,?,?)", (t, v4ts or ts + 20, min(0.99, max(0.01, p + rr.uniform(-0.2, 0.2))), mid, y))
    return t


for k in range(61):   # October-November, 6 cities (Nov 30 is recorded after the cutoff)
    for city in CITIES[:6]:
        add_market(date(2026, 10, 1) + timedelta(days=k), city)
late = add_market(date(2026, 11, 30), "LAX", recorded=S.month_start("2026-12") + 3600)   # recorded after the cutoff
bad_join = add_market(date(2026, 11, 29), "LAX", off=10.0)                              # decision 10 s away
bad_ver = add_market(date(2026, 11, 28), "LAX", version="v3")                             # maker_spread's version
outside = add_market(date(2026, 11, 27), "LAX", v4ts=datetime(2026, 11, 27, 2, 0, tzinfo=timezone.utc).timestamp())
for k in range(31 + 31 + 28):   # December to February, 12 cities (day 1 of each month is logged before its freeze)
    for city in CITIES:
        add_market(date(2026, 12, 1) + timedelta(days=k), city)
c.commit()
c.close()
S.trial_db_at = lambda cutoff: (TDB, "fake-trial-sha")
S.TRIAL_DB = TDB
rows3, cnt3 = S.rain_rows(TDB, "obs", S.month_start("2026-12"))
tk = {x["ticker"] for x in rows3}
assert late not in tk and bad_join not in tk and bad_ver not in tk and cnt3["join_failed"] == 1 and cnt3["other_version"] == 1
rows4, cnt4 = S.rain_rows(TDB, "v4", S.month_start("2026-12"))
assert outside not in {x["ticker"] for x in rows4} and cnt4["outside_window"] == 1
RC = S.STARTING[2]
mr, why, sha = S.fit_rain(RC, "2026-12", S.month_start("2026-12"))
assert mr is not None and mr["rows"] == 366 - 6 + 1 and sha == "fake-trial-sha", (why, mr and mr["rows"])
assert mr["coef"][1] > 1.0, "the fit sees v3's low lean (planted)"
c = sqlite3.connect(TDB)   # change the result recorded after the cutoff: the fit must not move
c.execute("update market_results set result = case result when 'yes' then 'no' else 'yes' end where ticker = ?", (late,))
c.commit(); c.close()
mr2, _, _ = S.fit_rain(RC, "2026-12", S.month_start("2026-12"))
assert mr2["coef"] == mr["coef"] and mr2["fit_rows_sha256"] == mr["fit_rows_sha256"], "rain: no look-ahead"
m4, why, _ = S.fit_rain(S.STARTING[3], "2026-12", S.month_start("2026-12"))
assert m4 is not None and len(m4["coef"]) == 3 and len(m4["control"]) == 2, why
print("rain data ok")

# ---------- 11. trial_db_at reads trial/paper.db as committed at or before the cutoff (temporary repository) ----------
TR = new_repo("trialrepo")
os.makedirs(os.path.join(TR, "trial"))
shas = []
for val, when in ((1, "2026-11-30T22:00:00-04:00"), (2, "2026-12-01T00:30:00-04:00")):
    dbp = os.path.join(TR, "trial", "paper.db")
    if os.path.exists(dbp):
        os.remove(dbp)
    cc = sqlite3.connect(dbp); cc.execute("create table t(v)"); cc.execute("insert into t values(?)", (val,)); cc.commit(); cc.close()
    g(TR, "add", "-A"); g(TR, "commit", "-q", "-m", "trial %d" % val, when=when)
    shas.append(g(TR, "rev-parse", "HEAD").strip())
S.REPO = TR
pth, sha = ORIG_TRIAL_DB_AT(S.month_start("2026-12"))
cc = sqlite3.connect(pth); v = cc.execute("select v from t").fetchone()[0]; cc.close()
assert v == 1 and sha == shas[0], "the copy committed before the cutoff, never the one after"
assert os.path.basename(pth).startswith("plan21_trial_") and os.path.abspath(pth) != os.path.abspath(dbp)
os.remove(pth)
pth, sha = ORIG_TRIAL_DB_AT(S.month_start("2026-12") + 3600)
cc = sqlite3.connect(pth); assert cc.execute("select v from t").fetchone()[0] == 2; cc.close(); os.remove(pth)
try:
    ORIG_TRIAL_DB_AT(S.month_start("2026-11"))
    raise AssertionError("no commit before the cutoff must fail")
except RuntimeError:
    pass
print("trial_db_at ok")

# ---------- 12. the cycle: identity, freeze, score once ----------
CR = new_repo("cycle")
S.REPO = CR
S.REGISTRY = commit_registry(CR, [], "2026-11-27T10:00:00-04:00")
open(S.CHANGELOG, "a").write("registry %s\n" % P.bytes_hash(S.REGISTRY))
assert "no identity record" in S.freeze("2026-12", lp(2026, 12, 1, 1))[1]
rec, msg = S.make_identity()
assert rec, msg
assert S.make_identity()[0] is None, "identity stored once"
assert S.identity_problems() == []
assert "opens" in S.freeze("2026-12", lp(2026, 12, 1, 0, 5))[1]
ok, msg = S.freeze("2026-12", lp(2026, 12, 1, 1), log=QUIET, workers=1)
assert ok, msg
fr = S.freeze_rows()
sl = S.slots_row("2026-12", fr)
assert sl["slots"] == ["P20R-ALT", "RAIN-CAL", "RAIN-MIX"] and "PLAN15" in sl["waiting"]["P20R-BTCETH"], sl
for cid in sl["slots"]:
    row = S.freeze_row("2026-12", cid, fr)
    assert row["status"] == "frozen" and row["slots"] == sl["slots"] and row["allowed_model_versions"] == list(S.ALLOWED_V3)
    assert row["model_sha256"] == S.file_sha(S.model_file("2026-12", cid)) and row["cutoff_ts"] == S.month_start("2026-12")
    assert row["commit_sha"] == g(CR, "rev-parse", "HEAD").strip()
assert S.freeze_row("2026-12", "RAIN-CAL", fr)["trial_commit_sha"] == "fake-trial-sha"
n = len(fr)
ok, msg = S.freeze("2026-12", lp(2026, 12, 2, 9), log=QUIET, workers=1)
assert ok and "nothing new" in msg and len(S.freeze_rows()) == n, "frozen once per candidate and month"
# status before the score: counts only, never a scored figure
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    S.status(lp(2026, 12, 15))
assert "scored" in buf.getvalue() and "W =" not in buf.getvalue() and "Brier" not in buf.getvalue() and "p =" not in buf.getvalue()
assert "is scored from" in S.score("2026-12", lp(2027, 1, 7, 23))[1], "not before the 8th of M+1"
res, msg = S.score("2026-12", lp(2027, 1, 8, 1))
assert res, msg
assert S.score("2026-12", lp(2027, 1, 9))[0] is None and "already scored" in S.score("2026-12", lp(2027, 1, 9))[1]
t = {x["id"]: x for x in res["tests"]}
assert t["P20R-ALT"]["status"] == "scored" and t["P20R-ALT"]["not_testable"].startswith("fewer than 300 bets"), t["P20R-ALT"]["not_testable"]
assert t["RAIN-CAL"]["status"] == "scored" and t["RAIN-CAL"]["A"]["markets"] == 30 * 12, t["RAIN-CAL"]["A"]["markets"]
assert t["RAIN-CAL"]["A"]["drops"]["missing_days"] == 0 and t["RAIN-CAL"]["A"]["drops"]["expected_days"] == 30
assert t["RAIN-CAL"]["verdict"] in (S.VERDICT_LEAD, S.VERDICT_NONE)
assert t["RAIN-MIX"]["A"]["markets"] == 360 and ("B" in t["RAIN-MIX"])
assert res["eprocess"]["started"] == 3 and all(i["status"] in ("active", "crossed") for i in res["eprocess"]["instances"])
assert all(x["role"] == "screen" for x in res["tests"])
rep = open(S.report_file("2026-12"), encoding="utf-8").read()
assert "a lead, not a result" in rep and "exploratory" in rep.lower() and "E-process" in rep
assert "score 2027-01 first" in S.score("2027-02", lp(2027, 3, 9))[1], "months are scored in order"
print("cycle ok")

# ---------- 13. paper stage: paper_rows and paper() ----------
m12, _ = P._read_json(S.model_file("2026-12", "P20R-ALT"))
lo3, hi3 = lp(2026, 12, 3), lp(2026, 12, 15)
pb, pc, pd = S.paper_rows(["KXGOLD15M", "KXSOL15M"], lo3, hi3, groups, S.load_results20(), m12)
w3 = [w for w in S.score_windows(["KXGOLD15M", "KXSOL15M"], "2026-12", groups)[0] if lo3 <= w[3] - 900 and w[3] <= hi3]
cb, ccands, _ = S.collect(w3, m12)
assert [(b["ticker"], b["m"], b["side"]) for b in pb] == [(b["ticker"], b["m"], b["side"]) for b in cb], \
    "live20's paper path makes the same bets as the score's replay"
assert len(pc) == len(ccands) and pd["windows"] == 12 * 6 and pd["gap_windows"] == 0 and pd["missing_share"] == 0.0
os.rename(snap5, snap5 + ".off"); S._GAP_CACHE.clear()
pd2 = S.paper_rows(["KXGOLD15M", "KXSOL15M"], lo3, hi3, groups, S.load_results20(), m12)[2]
assert pd2["gap_windows"] == 96 * 2 - 6 and pd2["missing_share"] > 0, "paper_rows uses the same gap rule"
os.rename(snap5 + ".off", snap5); S._GAP_CACHE.clear()
real_stored = S.stored_scores
S.stored_scores = lambda before_ts=None: [("2026-12", dict(scored="2026-12-02T01:00:00-04:00", tests=[
    dict(id="P20R-ALT", role="confirmation", mean=0.1, confirmed=True),
    dict(id="P20R-BTCETH", role="confirmation", mean=0.1, confirmed=True)]))]
ok, msg = S.paper(lp(2026, 12, 20))
assert ok and "P20R-ALT:" in msg and "paper bets so far" in msg, msg
assert "P20R-BTCETH: no frozen model" in msg, "a confirmation month without a freeze record is skipped, not a crash"
led = [json.loads(x) for x in open(S.ledger_path())]
assert led and all(x["candidate"] == "P20R-ALT" and x["open"] >= lp(2026, 12, 3) for x in led)
assert not os.path.exists(S.paper_file("P20R-ALT"))
ok, msg = S.paper(lp(2027, 2, 1))
assert ok and os.path.exists(S.paper_file("P20R-ALT")), msg
pv = json.load(open(S.paper_file("P20R-ALT")))
assert pv["not_testable"] and "not confirmed" in pv["verdict"] and pv["id"] == "P20R-ALT", pv["verdict"]
before = open(S.paper_file("P20R-ALT")).read()
S.paper(lp(2027, 2, 2))
assert open(S.paper_file("P20R-ALT")).read() == before, "the day-42 verdict is stored once"
S.stored_scores = real_stored
print("paper ok")

# ---------- 14. Holm across two confirming candidates in score() ----------
sc = json.load(open(S.score_file("2026-12")))
for x in sc["tests"]:
    if x["id"] in ("RAIN-CAL", "RAIN-MIX"):
        x["screen_pass"] = True   # stands for two screening passes recorded at December's score (Jan 8)
json.dump(sc, open(S.score_file("2026-12"), "w"))
assert S.freeze("2027-01", lp(2027, 1, 1, 1), log=QUIET, workers=1)[0]
assert S.score("2027-01", lp(2027, 2, 8, 1))[0]
assert S.freeze("2027-02", lp(2027, 2, 1, 1), log=QUIET, workers=1)[0]
slf = S.slots_row("2027-02")
assert slf["roles"]["RAIN-CAL"] == "confirmation" and slf["roles"]["RAIN-MIX"] == "confirmation"
assert slf["slots"][:2] == ["RAIN-CAL", "RAIN-MIX"], "confirmations take their slots first"
res2, msg = S.score("2027-02", lp(2027, 3, 8, 1))
assert res2, msg
conf = sorted((x for x in res2["tests"] if x["role"] == "confirmation"), key=lambda x: x["holm_level"])
assert [round(x["holm_level"], 6) for x in conf] == [0.0125, 0.025], conf
for x in conf:
    assert x["verdict"] in (S.CONFIRMED_RAIN,) or x["verdict"].startswith(S.NOT_CONFIRMED)
    assert x["confirmed"] == (x["verdict"] == S.CONFIRMED_RAIN)
    assert x["level"] == S.CONFIRM
print("holm in score ok")

# ---------- 15. a stopped e-process never restarts (month k, then k+1) ----------
lamr = 4.0
stk, _ = S.e_update(dict(instances=[], started=0), "2027-01", [("Z", "screen", [("d1", -1.0, lamr)])], {})
assert stk["instances"][0]["status"] == "stopped" and stk["started"] == 1
hz = {"Z": dict(months=[], passes=[], pending=None, confirmations=[], confirmed=None, confirm_failed=[])}
assert S.e_blocked("Z", hz, stk) and S.e_blocked("Z", {}, stk), "stopped: blocked, with or without a history"
stk1, ev = S.e_update(stk, "2027-02", [("Z", "screen", [("d2", 0.1, lamr)])], {"Z": S.e_blocked("Z", hz, stk)})
assert stk1["started"] == 1 and len(stk1["instances"]) == 1 and stk1["instances"][0]["status"] == "stopped", \
    "month k+1 starts no new instance for a candidate stopped in month k"
print("stopped e-process ok")

# ---------- 15b. a missed freeze: recorded, never fitted late; January is the first real freeze ----------
keep_out = S.OUT
assert S.freeze_open("2026-12", lp(2026, 12, 2, 23, 58))[0], "still inside the window on the 2nd at 23:58"
S.OUT = os.path.join(OUT, "missed2", "plan21")
r0, msg = S.freeze("2026-12", lp(2026, 12, 5, 10))
assert r0 is None and "missed" in msg, msg
mrows = [r for r in S.freeze_rows() if r.get("month") == "2026-12"]
assert [r["kind"] for r in mrows] == ["missed"] and not os.path.exists(S.model_file("2026-12", "RAIN-CAL")), \
    "a late run records the month as missed and fits nothing"
assert S.freeze("2026-12", lp(2026, 12, 20))[0] is None and len(S.freeze_rows()) == 1, "recorded once"
assert S.record_missed_months(lp(2027, 1, 2, 23)) == [] and len(S.freeze_rows()) == 1
ok, msg = S.freeze("2027-01", lp(2027, 1, 1, 1), log=QUIET, workers=1)
assert ok and S.slots_row("2027-01")["slots"] == ["P20R-ALT", "RAIN-CAL", "RAIN-MIX"], msg
assert S.freeze_row("2027-01", "RAIN-CAL")["status"] == "frozen", "January is the first real freeze"
n_rows = len(S.freeze_rows())
r1, msg = S.freeze("2027-01", lp(2027, 1, 10))
assert r1 is None and "nothing is fitted late" in msg and len(S.freeze_rows()) == n_rows
res_m, msg = S.score("2026-12", lp(2027, 1, 8, 1))
assert res_m and res_m["tests"] == [] and "missed freeze" in res_m["note"], (msg, res_m and res_m.get("note"))
S.OUT = os.path.join(OUT, "missed3", "plan21")   # auto() records every closed, never-run month once
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    S.auto(lp(2027, 1, 5))
assert [r["month"] for r in S.freeze_rows() if r.get("kind") == "missed"] == ["2026-12", "2027-01"]
# the window is re-checked before each fit; a row written at or after the deadline counts as a missed freeze
S.OUT = os.path.join(OUT, "missed4", "plan21")
real_now = S.now_ts
tick = [lp(2030, 1, 1)]


def fake_now():
    tick[0] += 10
    return tick[0]


S.now_ts = fake_now
ok, msg = S.freeze("2027-01", S.freeze_deadline("2027-01") - 15, log=QUIET, workers=1)
S.now_ts = real_now
assert ok and "not fitted" in msg and "missed freeze" in msg, msg
late_rows = [r for r in S.freeze_rows() if r.get("kind") == "freeze"]
assert len(late_rows) == 1 and S.parse_iso(late_rows[0]["written"]) >= S.freeze_deadline("2027-01"), late_rows
assert S.score("2026-12", lp(2027, 1, 8, 1))[0]
res_l, msg = S.score("2027-01", lp(2027, 2, 8, 1))
assert res_l and all(x["status"] == "missed freeze" for x in res_l["tests"]) and len(res_l["tests"]) == 3, msg
assert "at or after the 2nd 23:59" in res_l["tests"][0]["not_testable"]
S.OUT = keep_out
print("missed freeze ok")

# ---------- 16. append-only registry, changed code, damaged model ----------
n1 = entry("N1", registered="2027-02-20T10:00:00-04:00", first="2027-03")
S.REGISTRY = commit_registry(CR, [n1], "2027-02-20T10:00:00-04:00")
assert "not recorded" in S.freeze("2027-03", lp(2027, 3, 1, 1), log=QUIET)[1], "a new registry hash must be in CHANGELOG"
open(S.CHANGELOG, "a").write("registry %s\n" % P.bytes_hash(S.REGISTRY))
ok, msg = S.freeze("2027-03", lp(2027, 3, 1, 1), log=QUIET, workers=1)
assert ok, msg
assert "N1" in S.slots_row("2027-03")["slots"], "a committed, reviewed, on-time entry takes a slot"
json.dump(dict(candidates=[entry("N9", registered="2027-02-20T10:00:00-04:00", first="2027-03")]), open(S.REGISTRY, "w"))
open(S.CHANGELOG, "a").write("registry %s\n" % P.bytes_hash(S.REGISTRY))
assert "append-only" in S.freeze("2027-03", lp(2027, 3, 2, 1), log=QUIET)[1], "an edited or removed entry stops the cycle"
json.dump(dict(candidates=[n1]), open(S.REGISTRY, "w"))
frozen3 = [r["id"] for r in S.freeze_rows() if r.get("kind") == "freeze" and r.get("month") == "2027-03" and r.get("status") == "frozen"]
assert frozen3, "some slot holder was frozen in March"
mp = S.model_file("2027-03", frozen3[0])
j = json.load(open(mp)); j["coef"][0] += 1e-6; json.dump(j, open(mp, "w"))
assert "differs from its freeze record" in S.score("2027-03", lp(2027, 4, 8, 1))[1], "a changed model stops the score"
idp = S.identity_path()
j = json.load(open(idp)); j["identity"]["research/plan21.py"] = "0" * 64; json.dump(j, open(idp, "w"))
assert "research/plan21.py" in S.freeze("2027-03", lp(2027, 3, 2, 2))[1], "changed code stops the cycle"
print("guards ok")

# ---------- 17. history: passes schedule a confirmation month ----------
fake = [("2027-01", dict(scored="2027-02-08T01:00:00-04:00", tests=[dict(id="X", role="screen", mean=0.1, screen_pass=True)])),
        ("2027-02", dict(scored="2027-03-08T01:00:00-04:00", tests=[dict(id="X", role="screen", mean=0.1, screen_pass=True)])),
        ("2027-03", dict(scored="2027-04-08T01:00:00-04:00", tests=[dict(id="X", role="confirmation", mean=0.0, confirmed=False)]))]
hx = S.history(fake[:1])
assert hx["X"]["pending"] == "2027-03", "first whole month whose freeze comes after the pass is recorded (k+2)"
hx = S.history(fake[:2])
assert hx["X"]["pending"] == "2027-03" and len(hx["X"]["passes"]) == 2, "a second pass schedules no second confirmation"
hx = S.history(fake)
assert hx["X"]["pending"] is None and hx["X"]["confirm_failed"] == ["2027-03"] and not hx["X"]["confirmed"]
st = dict(instances=[dict(no=1, id="X", status="crossed", crossed="2027-01", W=250, days=40)], started=1)
assert S.e_blocked("X", S.history(fake[:2]), st) and not S.e_blocked("X", hx, st)
print("history ok")
print("PLAN21 tests passed")
