"""Loss-risk model for the 85-97c rain favorites (descriptive, research only; the user's "Implement all your
recommendations above", 2026-12-31). Plain Python, no new package: a logistic regression (Newton's method with a small
ridge) of "the favorite lost" on what was known at the evening scan:
  implied  log((1-p)/p): the market's own odds of a loss at price p (a perfectly priced market gives it slope 1)
  disagree the v3 forecast's chance of a loss minus the market's (positive: the forecast is more worried than the price)
  no_side  1 if the favorite is NO (no rain)
  west     1 for the Pacific coast cities (SEA, SFO, LAX)
Every favorite since October counts (in-sample, few losses), so it describes the past and chooses nothing: no
coefficient here changes real money; any rule built on it needs its own pre-registered test. The `west` term was added
after the user raised Seattle on seeing these same losses, and widening it to SFO and LAX was also chosen after the
fact, so its p-value confirms nothing; four terms are tested, and with about 3 losses per coefficient the standard
errors are rough.
Never connected to live.py, no orders, no network, read-only on paper.db. Writes research/results/loss_model.json/.md.

    python research/loss_model.py"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan7 as P7     # noqa: E402

LO, HI = 0.85, 0.97
WEST = ("SEA", "SFO", "LAX")
NAMES = ("intercept", "implied", "disagree", "no_side", "west")
RIDGE = 0.01
RESULTS = os.path.join(HERE, "results")


def rows(c):
    """[(ticker, side, price, lost, fc_loss)] every 85-97c rain favorite at its first evening-scan quote before its day."""
    res = {t: r for t, r in c.execute("select ticker, result from obs where version = 'v3' and ticker like 'KXRAIN-%'"
                                      " and result in ('yes', 'no')")}
    try:
        res.update({t: r for t, r in c.execute("select ticker, result from market_results where ticker like 'KXRAIN-%'"
                                               " and result in ('yes', 'no')")})
    except Exception:  # noqa: BLE001  (older databases have no market_results)
        pass
    fc = {t: f for t, f in c.execute("select ticker, fc from obs where version = 'v3' and ticker like 'KXRAIN-%' and fc is not null")}
    q = ("select d.ticker, d.bid, d.ask from decisions d join scans s on s.scan_id = d.scan_id where s.kind = 'scan'"
         " and d.strategy_id = 'forecast_alpha.rain.v3' and d.ticker like 'KXRAIN-%' and d.day_start_ts is not null and d.ts < d.day_start_ts and d.bid > 0"
         " and d.ask > d.bid and d.ask < 1 order by d.ts, d.rowid")
    seen, out = set(), []
    for t, bid, ask in c.execute(q):
        if t in seen:
            continue
        seen.add(t)
        if t not in res or t not in fc:
            continue
        fav = [(s, p) for s, p in (("yes", float(ask)), ("no", round(1 - float(bid), 6))) if LO - 1e-9 <= p <= HI + 1e-9]
        if len(fav) != 1:
            continue
        side, p = fav[0]
        f = float(fc[t])
        out.append((t, side, p, res[t] != side, (1 - f) if side == "yes" else f))
    return out


def features(r):
    t, side, p, lost, fl = r
    return [1.0, math.log((1 - p) / p), fl - (1 - p), 1.0 if side == "no" else 0.0,
            1.0 if t.rsplit("-", 1)[-1] in WEST else 0.0]


def _solve(A, b):
    n = len(b)
    M = [A[i][:] + [b[i]] for i in range(n)]
    for i in range(n):
        piv = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[piv] = M[piv], M[i]
        if abs(M[i][i]) < 1e-12:
            raise ValueError("singular")
        for r in range(n):
            if r != i:
                f = M[r][i] / M[i][i]
                M[r] = [x - f * y for x, y in zip(M[r], M[i])]
    return [M[i][n] / M[i][i] for i in range(n)]


def _inv(A):
    n = len(A)
    return [list(col) for col in zip(*[_solve(A, [1.0 if i == j else 0.0 for i in range(n)]) for j in range(n)])]


def fit(X, y, ridge=RIDGE, iters=50):
    """Logistic regression by Newton's method; ridge on every coefficient but the intercept. Returns (beta, se)."""
    k = len(X[0])
    beta = [0.0] * k
    for _ in range(iters):
        g = [0.0] * k
        H = [[0.0] * k for _ in range(k)]
        for x, yi in zip(X, y):
            z = sum(b * v for b, v in zip(beta, x))
            p = 1 / (1 + math.exp(-max(-30, min(30, z))))
            w = p * (1 - p)
            for i in range(k):
                g[i] += (yi - p) * x[i]
                for j in range(k):
                    H[i][j] += w * x[i] * x[j]
        for i in range(1, k):
            g[i] -= ridge * beta[i]
            H[i][i] += ridge
        step = _solve(H, g)
        beta = [b + s for b, s in zip(beta, step)]
        if max(abs(s) for s in step) < 1e-9:
            break
    cov = _inv(H)
    return beta, [math.sqrt(max(cov[i][i], 0.0)) for i in range(k)]


def predict(beta, x):
    z = sum(b * v for b, v in zip(beta, x))
    return 1 / (1 + math.exp(-z))


def run(c, out_dir=RESULTS):
    rs = rows(c)
    if len(rs) < 30 or sum(r[3] for r in rs) < 3:
        return None, "loss model: too few favorites or losses to fit (%d, %d)" % (len(rs), sum(r[3] for r in rs))
    X = [features(r) for r in rs]
    y = [1.0 if r[3] else 0.0 for r in rs]
    beta, se = fit(X, y)
    coefs = {}
    for n, b, s in zip(NAMES, beta, se):
        z = b / s if s else None
        coefs[n] = dict(coef=b, se=s, z=z, p_two_sided=(math.erfc(abs(z) / math.sqrt(2)) if z is not None else None))
    losses = [dict(ticker=r[0], side=r[1], price=r[2], model_loss=predict(beta, x), market_loss=1 - r[2])
              for r, x in zip(rs, X) if r[3]]
    def cnt(sel):
        g = [r for r in rs if sel(r)]
        return [sum(r[3] for r in g), len(g)]
    counts = dict(west=cnt(lambda r: r[0].rsplit("-", 1)[-1] in WEST), rest=cnt(lambda r: r[0].rsplit("-", 1)[-1] not in WEST),
                  no_side=cnt(lambda r: r[1] == "no"), yes_side=cnt(lambda r: r[1] == "yes"))
    rep = dict(favorites=len(rs), losses=int(sum(y)), counts=counts, coefficients=coefs, lost=losses,
               note="in-sample and descriptive: few losses, so the coefficients are very uncertain")
    lines = ["# Loss-risk model: 85-97c rain favorites (descriptive, in-sample)", "",
             "%d favorites, %d lost. Logistic regression of a loss on what was known at the scan." % (len(rs), int(sum(y))), "",
             "Raw counts (lost / favorites): Pacific coast %d/%d, the rest %d/%d; NO favorites %d/%d, YES %d/%d." % tuple(
                 counts["west"] + counts["rest"] + counts["no_side"] + counts["yes_side"]), "",
             "| term | coefficient | std. error | p (two-sided) |", "|---|---|---|---|"]
    for n in NAMES:
        x = coefs[n]
        lines.append("| %s | %+.2f | %.2f | %s |" % (n, x["coef"], x["se"], "n/a" if x["p_two_sided"] is None else "%.2f" % x["p_two_sided"]))
    lines += ["", "How to read it: a positive `disagree` would mean favorites lost more often when the v3 forecast was more",
              "worried than the price; `no_side` and `west` compare NO favorites and the Pacific coast with the rest, other",
              "things equal. `west` was added after the user raised Seattle on seeing these same losses, and widened to SFO",
              "and LAX after the fact, so its small p confirms nothing (it is the data that suggested the idea; with four",
              "terms tested, 0.02 is about 0.08 after a correction). With about 3 losses per term the standard errors are",
              "rough. A lead to test on new markets, not a rule. Even if Pacific favorites lose 2-3 times as often, buying",
              "the other side costs 3-15c plus fee and is not obviously profitable.", "",
              "Losses, the model's fitted chance (in-sample: the model saw these losses) vs the market's:"]
    for x in losses:
        lines.append("- %s %s %dc: model %.0f%%, market %.0f%%" % (x["ticker"], x["side"].upper(), round(x["price"] * 100),
                                                                 100 * x["model_loss"], 100 * x["market_loss"]))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "loss_model.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=1)
    with open(os.path.join(out_dir, "loss_model.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return rep, "\n".join(lines)


def main(argv):
    c = P7.connect_ro(P7.default_db())
    try:
        print(run(c)[1])
    finally:
        c.close()


if __name__ == "__main__":
    main(sys.argv)
