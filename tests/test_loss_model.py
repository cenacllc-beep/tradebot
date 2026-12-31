"""Loss model: the plain-Python logistic fit recovers known coefficients; rows() picks favorites as real money does."""
import math, os, random, sqlite3, sys, tempfile, shutil
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp()
sys.path[:0] = [ROOT, os.path.join(ROOT, "research")]
import loss_model as L
rnd = random.Random(7); X, y = [], []
for _ in range(4000):
    a, b = rnd.gauss(0, 1), rnd.random() < 0.5
    x = [1.0, a, 1.0 if b else 0.0]
    p = 1 / (1 + math.exp(-(-1.0 + 0.8 * a - 0.5 * x[2])))
    X.append(x); y.append(1.0 if rnd.random() < p else 0.0)
beta, se = L.fit(X, y, ridge=0.0)
assert abs(beta[0] + 1.0) < 0.15 and abs(beta[1] - 0.8) < 0.12 and abs(beta[2] + 0.5) < 0.15, beta
assert all(0 < s < 0.2 for s in se), se
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
db = os.path.join(OUT, "p.db"); c = sqlite3.connect(db)
c.executescript("""create table scans(scan_id text, kind text);
create table decisions(ticker text, ts real, scan_id text, bid real, ask real, day_start_ts real, strategy_id text);
create table obs(ticker text, version text, result text, fc real);
create table market_results(ticker text, result text);
insert into scans values('s','scan');""")
def add(t, bid, ask, result, fc):
    c.execute("insert into decisions values(?,?,?,?,?,?,?)", (t, 1.0, "s", bid, ask, 100.0, "forecast_alpha.rain.v3"))
    c.execute("insert into obs values(?,?,?,?)", (t, "v3", result, fc))
for i in range(40):
    add("KXRAIN-26DEC%02d-A%02d" % (1 + i % 28, i), 0.88, 0.90, "no" if i % 10 == 0 else "yes", 0.7)   # YES favorites, 4 losses
add("KXRAIN-26DEC01-SEA", 0.05, 0.07, "no", 0.2)    # NO favorite 95c, west, won
add("KXRAIN-26DEC02-XXX", 0.40, 0.45, "no", 0.5)    # no favorite
c.commit()
cr = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
rs = L.rows(cr)
assert len(rs) == 41 and sum(r[3] for r in rs) == 4
sea = [r for r in rs if r[0].endswith("SEA")][0]
assert sea[1] == "no" and abs(sea[2] - 0.95) < 1e-9 and abs(sea[4] - 0.2) < 1e-9 and L.features(sea)[3:] == [1.0, 1.0]
rep, md = L.run(cr, OUT)
assert rep["counts"]["west"] == [0, 1] and rep["counts"]["yes_side"] == [4, 40] and "Raw counts" in md
assert rep["favorites"] == 41 and rep["losses"] == 4 and os.path.isfile(os.path.join(OUT, "loss_model.md")) and "in-sample" in md
src = open(os.path.join(ROOT, "research", "loss_model.py")).read()
assert "import live" not in src and "requests" not in src
print("loss model tests passed")
