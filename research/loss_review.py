"""Loss review (monitoring, added 2026-12-24 at the user's request "go ahead with implementing all your
recommendations"): after each settle, record every losing favorite or flip once, with what the bot saw before it bet,
so a pattern in the losses can be looked for later. Descriptive only: it changes no rule and no bet; a pattern found
here would need its own pre-registered forward test before it touches money (CLAUDE.md section 11a).

Sources: real-money favorites (live.db orders with paper_id < 0, opened read-only), PLAN25 arm C and PLAN33 flips
(paper, through their frozen code). For each loss: side, price, contracts, profit, result, and from the evening scan's
v3 decision row: the bot's forecast for the bet side, the market's mid, the spread and the NWS day/night chances.
ECMWF's view is NOT included until PLAN28 is scored (its plan forbids interim looks at its forecasts).

Read-only on paper.db and live.db; no network; never places an order. Writes research/results/loss_reviews.jsonl
(append-only) and prints one "LOSS REVIEW:" line per new loss.

    python research/loss_review.py        record new losses (the settle job)"""
import json, os, sqlite3, sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
OUT = os.path.join(HERE, "results", "loss_reviews.jsonl")


def connect_ro(path):
    from pathlib import Path
    return sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)


def seen(path=OUT):
    out = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                    out.add((r["source"], r["ticker"], r["side"], r.get("order_id")))
                except (ValueError, KeyError):
                    continue
    return out


def real_losses(live_db):
    """Settled real-money favorites that lost (prod, paper_id < 0, a yes/no result on the other side; void and scalar
    results are left out on purpose: a void returns the cost, a scalar is not a favorite's loss)."""
    if not os.path.exists(live_db):
        return []
    c = connect_ro(live_db)
    try:
        rows = c.execute("select id, ticker, side, limit_cents, fill_count, cost, fees, result, pnl from orders where env = 'prod'"
                         " and paper_id < 0 and fill_count > 0 and pnl is not null and lower(result) in ('yes', 'no')"
                         " and lower(result) != lower(side)").fetchall()
    finally:
        c.close()
    return [dict(source="real", order_id=i, ticker=t, side=(s or "").lower(),
                 price=round(cost / n, 4) if cost and n else (lc or 0) / 100.0, contracts=n, profit=round(p, 4),
                 result=(r or "").lower()) for i, t, s, lc, n, cost, fee, r, p in rows]


def paper_losses(c):
    """PLAN25 arm C and PLAN33 flips that lost, from their frozen code."""
    import plan25 as K
    import plan33 as F
    res = K.results(c)
    out = []
    rows = K.first_rows(c)
    for b in [b for b in K.bets(rows) if b["arm"] == "C"] + F.flips(F.rows_of(c)):
        r = res.get(b["ticker"])
        if r in ("yes", "no") and r != b["side"]:
            out.append(dict(source="PLAN25 C" if b["arm"] == "C" else "PLAN33 flip", ticker=b["ticker"], side=b["side"],
                            price=b["price"], contracts=b["k"], profit=K.profit(b, r), result=r))
    return out


def context(c, ticker, side):
    """What the evening scan's v3 decision row said before the bet (the first valid row before the day began)."""
    row = c.execute("select d.p_model, d.mid, d.bid, d.ask, d.inputs from decisions d join scans s on s.scan_id = d.scan_id"
                    " where s.kind = 'scan' and d.ticker = ? and d.strategy_id = 'forecast_alpha.rain.v3'"
                    " and d.day_start_ts is not null and d.ts < d.day_start_ts and d.bid > 0 and d.ask > d.bid and d.ask < 1"
                    " order by d.ts, d.rowid limit 1", (ticker,)).fetchone()   # the same first valid row the bets used
    if not row:
        return {}
    p, mid, bid, ask, inputs = row
    try:
        inp = json.loads(inputs or "{}")
    except ValueError:
        inp = {}
    flip = (lambda x: None if x is None else round(1 - x, 4)) if side == "no" else (lambda x: x)
    return dict(v3_for_side=flip(p), market_for_side=flip(mid), spread=None if bid is None or ask is None else round(ask - bid, 4),
                nws_day=inp.get("day"), nws_night=inp.get("night"), nws_prev=inp.get("prev"))


def run(db=None, live_db=None, out=OUT, log=print):
    import plan7 as P7
    db = db or P7.default_db()
    live_db = live_db or os.path.join(os.path.dirname(db), "live.db")
    have = seen(out)
    if not os.path.exists(db):
        log("LOSS REVIEW: skipped (no paper.db)")
        return []
    c = P7.connect_ro(db)
    new, found = [], []
    for name, fn in (("real money", lambda: real_losses(live_db)), ("paper", lambda: paper_losses(c))):
        try:
            found += fn()
        except Exception as ex:   # one source failing (a locked live.db, say) never stops the other
            log("LOSS REVIEW: %s skipped this run (%s: %s)" % (name, type(ex).__name__, ascii(ex)))
    try:
        for x in found:
            k = (x["source"], x["ticker"], x["side"], x.get("order_id"))
            if k in have:
                continue
            have.add(k)
            x.update(context(c, x["ticker"], x["side"]), recorded=datetime.now(timezone.utc).isoformat())
            new.append(x)
    finally:
        c.close()
    if new:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "a", encoding="utf-8", newline="\n") as f:
            for x in new:
                f.write(json.dumps(x, sort_keys=True) + "\n")
    for x in new:
        pct = lambda v: "-" if v is None else "%.0f%%" % (100 * v)
        log("LOSS REVIEW: %s %s %s at %.0fc x%s lost %+.2f; before the bet the bot's forecast gave this side %s, the market %s "
            "(NWS day %s, night %s); ECMWF view after PLAN28's score" % (
                x["source"], x["ticker"], x["side"].upper(), 100 * x["price"], x["contracts"], x["profit"],
                pct(x.get("v3_for_side")), pct(x.get("market_for_side")), pct(x.get("nws_day")), pct(x.get("nws_night"))))
    if not new:
        log("LOSS REVIEW: no new losing favorites or flips")
    return new


if __name__ == "__main__":
    try:
        run()
    except (Exception, SystemExit) as ex:   # monitoring only: never break the settle job
        print("LOSS REVIEW failed: %s: %s" % (type(ex).__name__, ascii(ex)))
    sys.exit(0)
