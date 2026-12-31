"""PLAN34 (research/PLAN34.md): Seattle, the opposite of the 85-97c favorite vs the favorite, market days Jan 1-7, 2027.
Research and paper only: never connected to live.py, no orders, no network, read-only on paper.db.

    python research/plan34.py report     write research/results/plan34_report.json and .md"""
import json, math, os, sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan7 as P7     # noqa: E402
import plan25 as K     # noqa: E402  (first_rows, results, fee)

FIRST_DAY, LAST_DAY = date(2027, 1, 1), date(2027, 1, 7)
CITY = "SEA"
LO, HI = 0.85, 0.97
STAKE = 5.00
RESULTS = os.path.join(HERE, "results")


def contracts(p, stake=STAKE):
    """Whole contracts at price p whose cost plus fee fit in stake."""
    if not 0 < p < 1:
        return 0
    n = int(stake / p + 1e-9)
    while n > 0 and n * p + K.fee(p, n) > stake + 1e-9:
        n -= 1
    return n


def leg(side, price, result):
    n = contracts(price)
    cost = round(n * price + (K.fee(price, n) if n else 0), 4)
    won = result == side
    return dict(side=side, price=round(price, 4), n=n, cost=cost, won=won, pnl=round((n if won else 0) - cost, 4))


def rows(c):
    res = K.results(c)
    out, left_out = [], []
    for r in K.first_rows(c):
        if not r["ticker"].endswith("-" + CITY) or not FIRST_DAY <= r["day"] <= LAST_DAY:
            continue
        fav = [(s, p) for s, p in (("yes", r["yes_ask"]), ("no", r["no_ask"])) if LO - 1e-9 <= p <= HI + 1e-9]
        if len(fav) != 1:
            out.append(dict(ticker=r["ticker"], day=str(r["day"]), favorite=None))
            continue
        side, p = fav[0]
        opp = "no" if side == "yes" else "yes"
        op = r["no_ask"] if opp == "no" else r["yes_ask"]
        result = res.get(r["ticker"])
        if result not in ("yes", "no"):
            left_out.append(dict(ticker=r["ticker"], day=str(r["day"]), result=result or "pending"))
            continue
        out.append(dict(ticker=r["ticker"], day=str(r["day"]), result=result, favorite=leg(side, p, result),
                        opposite=leg(opp, op, result)))
    return out, left_out


def totals(rs, key):
    b = [r[key] for r in rs if r.get("favorite")]
    return dict(bets=len(b), wins=sum(x["won"] for x in b), staked=round(sum(x["cost"] for x in b), 2),
                profit=round(sum(x["pnl"] for x in b), 2))


def report(c, out_dir=RESULTS):
    rs, left = rows(c)
    rep = dict(plan="research/PLAN34.md", days=[str(FIRST_DAY), str(LAST_DAY)], stake=STAKE, markets=rs, left_out=left,
               opposite=totals(rs, "opposite"), favorite=totals(rs, "favorite"))
    lines = ["# PLAN34: Seattle, opposite of the favorite vs the favorite (%s to %s, $%.2f a bet, paper)" % (FIRST_DAY, LAST_DAY, STAKE), ""]
    for k, name in (("opposite", "Opposite (your theory)"), ("favorite", "Favorite (the real-money rule, before order-time checks)")):
        t = rep[k]
        lines.append("- %s: %d bets, %d won, staked $%.2f, profit %s$%.2f" % (name, t["bets"], t["wins"], t["staked"],
                                                                               "+" if t["profit"] >= 0 else "-", abs(t["profit"])))
    lines.append("")
    for r in rs:
        if not r.get("favorite"):
            lines.append("- %s: no favorite (no bet)" % r["day"]); continue
        f, o = r["favorite"], r["opposite"]
        lines.append("- %s: favorite %s %dc, opposite %s %dc, result %s: opposite %+.2f, favorite %+.2f" % (
            r["day"], f["side"].upper(), round(f["price"] * 100), o["side"].upper(), round(o["price"] * 100),
            r["result"].upper(), o["pnl"], f["pnl"]))
    for r in left:
        lines.append("- %s: %s" % (r["day"], "not settled yet (pending)" if r["result"] == "pending" else "left out (result %s)" % r["result"]))
    lines += ["", "Descriptive only (PLAN34 section 3): one week is far too few bets to prove or disprove the theory. One opposite "
              "win shows about +$30-40 and happens about 1 week in 4 by chance alone at these prices, so a winning week does not "
              "support the theory and a losing week does not refute it."]
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "plan34_report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=1)
    with open(os.path.join(out_dir, "plan34_report.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return rep, "\n".join(lines)


def main(argv):
    if len(argv) < 2 or argv[1] != "report":
        raise SystemExit(__doc__)
    c = P7.connect_ro(P7.default_db())
    try:
        print(report(c)[1])
    finally:
        c.close()


if __name__ == "__main__":
    main(sys.argv)
