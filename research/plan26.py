"""PLAN26 (research/PLAN26.md): resting limit orders on Kalshi's 15-minute markets, past data, scored once.

Arm L: PLAN20's frozen model picks a long shot (ask 1-10c, p >= order price + 0.01). Arm F: the favorite (ask 90-97c).
Each rests a buy at bid + 1c (or joins the bid) and fills only when a later candle's ask low reaches it (through it when
joined). Markets closing 2026-11-01..2026-11-25 La Paz; crypto (not BTC/ETH), metals, energy and fx. Research and paper
only: read-only GETs on Kalshi's public API (already approved), never an order endpoint, never paper.db or live.db.

    python research/plan26.py freeze | download [--budget-minutes N] [--max-days N] | score | status
Python 3.8+, standard library only (PLAN20's and PLAN15's pinned helpers)."""
import argparse, hashlib, json, math, os, random, sys, time
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan20 as P20   # noqa: E402  (frozen: candles, features, the model's prob, statistics helpers)
P = P20.P
from tbcommon import jsonio   # noqa: E402

PLAN = "research/PLAN26.md"
PERIOD = (date(2026, 11, 1), date(2026, 11, 25))   # La Paz dates of the close (section 1; Nov 26 on was seen by live20)
TESTED = ("crypto", "metals", "energy", "fx")
ARMS = ("L", "F")
LONG = (0.01, 0.10)
FAV = (0.90, 0.97)
MARGIN = 0.01
BET = 1.00
FAMILY = 0.025
BOOT_BLOCK, BOOT_DRAWS, SEED = 2, 10000, 26
MIN_FILLS, MIN_DAYS = 300, 20
RESULTS = os.path.join(HERE, "results")
DATA = os.path.join(HERE, "data", "plan26")
CODE = ("research/plan26.py", "research/plan20.py", "research/plan15.py", "research/plan7.py", "tbcommon/ohlc.py",
        "tbcommon/jsonio.py")
FROZEN_INPUTS = ("research/results/plan20_model.json", "research/results/plan20_series.json")


def _r(name):
    return os.path.join(RESULTS, name)


def identity_path():
    return _r("plan26_identity.json")


def result_paths():
    return _r("plan26_result.json"), _r("plan26_result.md")


def day_path(series, d):
    return os.path.join(DATA, "days", series, "%s.json.gz" % d.isoformat())


def orders_path():
    return _r("plan26_orders.json.gz")


def failures_path():
    return os.path.join(DATA, "candle_failures.json")


# ---------- the period guard (nothing outside 2026-11-01 .. 2026-11-25 La Paz is ever kept) ----------
def lo_ts():
    return P20.lapaz_start(PERIOD[0])


def hi_ts():
    return P20.lapaz_start(PERIOD[1] + timedelta(days=1))


def allowed_close(c):
    return c is not None and lo_ts() <= c < hi_ts()


# ---------- identity (section 6) ----------
def identity_now(root=ROOT):
    out = {f: P.file_hash(os.path.join(root, *f.split("/"))) for f in (PLAN,) + CODE}
    out.update({f: P20.file_sha(os.path.join(root, *f.split("/"))) for f in FROZEN_INPUTS})
    return out


def identity_problems(root=ROOT, path=None):
    rec, ok = P._read_json(path or identity_path())
    if not ok or not isinstance(rec, dict) or not isinstance(rec.get("identity"), dict):
        return ["no identity record (run freeze first)" if ok and rec is None else "identity record damaged"]
    now = identity_now(root)
    return sorted(k for k, v in rec["identity"].items() if now.get(k) != v)


def freeze(root=ROOT, path=None, now=None):
    path = path or identity_path()
    if os.path.exists(path):
        return None, "already frozen (%s); stored once" % path
    rec = dict(plan=PLAN, identity=identity_now(root), frozen=P20.now_iso(now))
    if any(v is None for v in rec["identity"].values()):
        return None, "a frozen file could not be read"
    jsonio.save(path, rec)
    return rec, "frozen: %s" % path


# ---------- download (section 1; PLAN20's code with this plan's period) ----------
def series_groups(counts=None):
    """{series: group} for the tested groups with fee type "quadratic" (section 1); counts (a dict) gets the series left
    out by fee type."""
    srec = P20.load_series()
    if srec is None:
        raise ValueError("no PLAN20 series table")
    out = {}
    for s in srec["series"]:
        if s.get("group") not in TESTED:
            continue
        if s.get("fee_type") != "quadratic":
            if counts is not None:
                counts[s["ticker"]] = s.get("fee_type")
            continue
        out[s["ticker"]] = s.get("group")
    return out


def market_list(series, first, last):
    lo = max(P20.lapaz_start(first), lo_ts())
    hi = min(P20.lapaz_start(last + timedelta(days=1)), hi_ts())
    out, skipped = {}, dict(not_yes_no=0)
    base = dict(series_ticker=series, limit=P20.KALSHI_PAGE_LIMIT)
    for path, q in (("/historical/markets", base),
                    ("/markets", dict(base, min_close_ts=int(lo), max_close_ts=int(hi) - 1))):
        for m in P20.kalshi_pages(path, q, "markets"):
            c = P.ts_of(m.get("close_time"))
            if c is None or not (lo <= c < hi) or not allowed_close(c) or m.get("ticker") in out:
                continue
            if m.get("result") not in ("yes", "no"):
                skipped["not_yes_no"] += 1
                continue
            out[m["ticker"]] = dict(ticker=m["ticker"], close=c, open=c - P20.T * 60, result=m["result"],
                                    hist=path.startswith("/historical"))
    return out, skipped


def fetch_candles(m):
    if not allowed_close(m.get("close")):
        raise ValueError("refused: %s closes outside the plan's period" % m.get("ticker"))
    q = dict(start_ts=int(m["open"]), end_ts=int(m["close"]), period_interval=1)
    if m.get("hist"):
        j = P20.http_kalshi("/historical/markets/%s/candlesticks" % m["ticker"], q) or {}
    else:
        j = P20.http_kalshi("/series/%s/markets/%s/candlesticks" % (m["ticker"].split("-")[0], m["ticker"]), q) or {}
    return j.get("candlesticks") or []


def build_day(series, d, recs, failures):
    ms, waiting = [], []
    for m in sorted(recs, key=lambda x: (x["close"], x["ticker"])):
        try:
            cs = fetch_candles(m)
        except P20.NET_ERRORS as ex:
            n = int(failures.get(m["ticker"], 0)) + 1
            failures[m["ticker"]] = n
            if n < P20.CANDLE_TRIES:
                waiting.append("%s (%s)" % (m["ticker"], ex))
                continue
            ms.append(dict(ticker=m["ticker"], close=m["close"], open=m["open"], result=m["result"], c={},
                           candles_error=True))
            continue
        ms.append(dict(ticker=m["ticker"], close=m["close"], open=m["open"], result=m["result"],
                       c=P20.parse_candles(cs, m["open"]), n_candles=len(cs)))
    if waiting:
        raise RuntimeError("candles not read: %s" % "; ".join(waiting[:5]))
    return dict(series=series, day=d.isoformat(), markets=ms, complete=True)


def download(max_days=None, budget_minutes=None, log=print, now=None, root=ROOT):
    bad = identity_problems(root)
    if bad:
        return False, "not frozen or changed (%s); no download" % ", ".join(bad)
    start, now = time.time(), (time.time() if now is None else now)
    failures = P20._load_state(failures_path())
    done = waiting = 0
    for s in sorted(series_groups()):
        want = [d for d in P.days_of(*PERIOD) if not os.path.exists(day_path(s, d))
                and P20.lapaz_start(d) + 86400 + P20.SETTLE_LAG <= now]
        if not want:
            continue
        over = lambda: (max_days is not None and done >= max_days) or \
            (budget_minutes is not None and time.time() - start > 60 * budget_minutes)   # noqa: E731
        if over():
            waiting += len(want)
            continue
        try:
            recs, skipped = market_list(s, want[0], want[-1])
        except P20.NET_ERRORS as ex:
            log("PLAN26 %s: listing failed (%s); run again" % (s, ex))
            waiting += len(want)
            continue
        by_day = {}
        for m in recs.values():
            by_day.setdefault(P20.lapaz_date(m["close"]), []).append(m)
        for d in want:
            if over():
                waiting += 1
                continue
            try:
                obj = build_day(s, d, by_day.get(d, []), failures)
            except P20.NET_ERRORS as ex:
                jsonio.save(failures_path(), failures)
                log("PLAN26 %s %s: not saved (%s); run again" % (s, d, str(ex)[:200]))
                waiting += 1
                continue
            jsonio.save(failures_path(), failures)
            obj["listing_skipped"] = skipped
            P.save_gz(day_path(s, d), obj)
            done += 1
    have = sum(1 for s in series_groups() for d in P.days_of(*PERIOD) if os.path.exists(day_path(s, d)))
    total = len(series_groups()) * len(list(P.days_of(*PERIOD)))
    return True, "download: %d series-days saved this run, %d waiting; %d of %d saved" % (done, waiting, have, total)


# ---------- orders (section 2) ----------
def order_price(bid, ask):
    """(q, joined): bid + 1c when the spread is at least 2c, else the bid."""
    if ask - bid >= 0.02 - 1e-9:
        return round(bid + 0.01, 4), False
    return round(bid, 4), True


def filled(cs, m, side, q, joined, need_volume=True):
    """True when a candle m+1..14 exists, shows volume above zero (unless need_volume is False: the sensitivity check),
    and the side's ask low is at most q (improved) or q - 1c (joined). The NO side's ask low is 1 - the YES bid high
    (P20.side_prices); a missing low falls back to the candle's ask close; a missing candle never fills."""
    line = q - (0.01 if joined else 0.0) + 1e-9
    for j in range(m + 1, P20.LAST_CANDLE + 1):
        c = cs.get(str(j), cs.get(j))
        if c is None:
            continue
        rec = P20.as_record(c)
        if need_volume and not (rec[P20.VOL] or 0) > 0:
            continue
        _, ask, _, low = P20.side_prices(rec, side)
        low = low if low is not None else ask
        if low is not None and low <= line:
            return True
    return False


def window_orders(day, series, group, markets, model):
    """The window's first order of each arm (section 2): {arm: order dict}."""
    out = {}
    for m in P20.MINUTES:
        for mk in markets:
            if mk.get("candles_error") or len(out) == len(ARMS):
                continue
            cs = mk.get("c") or {}
            c = cs.get(str(m), cs.get(m))
            if c is None:
                continue
            for side in ("yes", "no"):
                bid, ask = P20.side_prices(P20.as_record(c), side)[:2]
                if bid is None or ask is None or not (0 < bid < ask):
                    continue
                q, joined = order_price(bid, ask)
                arm = None
                if "F" not in out and FAV[0] - 1e-9 <= ask <= FAV[1] + 1e-9:
                    arm, p = "F", None
                elif "L" not in out and LONG[0] - 1e-9 <= ask <= LONG[1] + 1e-9:
                    f = P20.features(cs, side, m, dict(series=series, group=group, open=mk["open"]))
                    p = None if f is None else P20.prob(model, P20.design_row(f, model["series"]))
                    if p is not None and p >= q + MARGIN - 1e-12:
                        arm = "L"
                if arm is None:
                    continue
                win = P20.wins(side, P20.y_of(mk))
                k = int(math.floor(BET / q + 1e-9))
                fill = filled(cs, m, side, q, joined)
                fill_any = filled(cs, m, side, q, joined, need_volume=False)
                nxt = cs.get(str(m + 1), cs.get(m + 1))   # the taker comparison buys at the ask of candle m + 1 (PLAN20)
                tb, ta = P20.side_prices(P20.as_record(nxt), side)[:2] if nxt is not None else (None, None)
                ok_t = tb is not None and ta is not None and 0 < tb < ta < 1   # as PLAN20's fill(): 0 < bid < ask
                tk = int(math.floor(BET / ta + 1e-9)) if ok_t else 0
                taker_fee = math.ceil(P20.FEE_RATE * tk * ta * (1 - ta) * 100 - 1e-9) / 100 if tk else 0.0
                r = (win - q) / q   # profit per dollar staked: k(win - q) / (k q)
                out[arm] = dict(arm=arm, day=str(day), series=series, group=group, ticker=mk["ticker"], m=m, side=side,
                                bid=bid, ask=ask, q=q, joined=joined, p=p, win=win, k=k, filled=fill, filled_any=fill_any,
                                profit=round(r, 6) if fill else None, profit_any=round(r, 6) if fill_any else None,
                                breakeven=q,
                                taker_profit=round((tk * (win - ta) - taker_fee) / (tk * ta), 6) if tk else None)
    return out


# ---------- statistics (section 3) ----------
def stats(rows):
    mean, se, D = P20.clustered(rows, "profit")
    t = (mean / se) if (mean is not None and se) else None
    p = None if t is None else (P.P7.t_upper(t, D - 1) if t >= 0 else 1.0 - P.P7.t_upper(-t, D - 1))
    return dict(fills=len(rows), days=D, mean=mean, se=se, t=t, p=p)


def boot_lower(rows, level, draws=BOOT_DRAWS, seed=SEED):
    """The level-quantile of the mean over 2-day block resamples of the days (section 3)."""
    days = [str(d) for d in P.days_of(*PERIOD)]   # every period day, so blocks are consecutive calendar days
    if not rows or len(days) < BOOT_BLOCK:
        return None
    by = {d: [r["profit"] for r in rows if r["day"] == d] for d in days}
    blocks = [days[i:i + BOOT_BLOCK] for i in range(len(days) - BOOT_BLOCK + 1)]
    rng = random.Random(seed)
    need = int(math.ceil(len(days) / float(BOOT_BLOCK)))
    ms = []
    for _ in range(draws):
        s = n = 0
        for _ in range(need):
            for d in rng.choice(blocks):
                s += sum(by[d])
                n += len(by[d])
        ms.append(s / n if n else 0.0)
    ms.sort()
    return ms[max(0, min(len(ms) - 1, int(math.ceil(level * len(ms))) - 1))]


def without_best_day(rows):
    """The mean of r with the best day (largest summed r) left out; None when fewer than 2 days."""
    by = {}
    for r in rows:
        by.setdefault(r["day"], []).append(r["profit"])
    if len(by) < 2:
        return None
    best = max(by, key=lambda d: sum(by[d]))
    rest = [v for d, vs in by.items() if d != best for v in vs]
    return sum(rest) / len(rest) if rest else None


def verdicts(st, lows, pbs=None, nobest=None):
    """Holm over the two arms (section 3) with the bootstrap and floor conditions."""
    order = sorted(ARMS, key=lambda a: (st[a]["p"] is None, st[a]["p"] if st[a]["p"] is not None else 1.0))
    out, still = {}, True
    for i, a in enumerate(order):
        level = FAMILY / (len(order) - i)
        s = st[a]
        if s["fills"] < MIN_FILLS or s["days"] < MIN_DAYS:
            out[a] = "not testable (fewer than %d fills or %d days)" % (MIN_FILLS, MIN_DAYS)
            still = False
            continue
        lo = lows[a].get(level)
        pb = (pbs or {}).get(a)
        nb = (nobest or {}).get(a)
        ok = (still and s["p"] is not None and s["p"] <= level and lo is not None and lo > 0
              and pb is not None and pb <= level and nb is not None and nb > 0)
        out[a] = "edge shown" if ok else "no edge shown"
        still = still and ok
    return out


def band(o):
    a = o["ask"]
    return "1-2c" if a < 0.03 else "3-5c" if a < 0.06 else "6-10c" if a <= 0.10 + 1e-9 else "90-93c" if a < 0.94 else "94-97c"


def describe(orders, key):
    out = {}
    for o in orders:
        k = key(o) if callable(key) else o[key]
        out.setdefault(k, []).append(o)
    rows = {}
    for k, os_ in sorted(out.items(), key=lambda kv: str(kv[0])):
        f = [o for o in os_ if o["filled"]]
        rows[str(k)] = dict(orders=len(os_), fills=len(f), won=sum(o["win"] for o in f),
                            avg_price=round(sum(o["q"] for o in f) / len(f), 4) if f else None,
                            profit_per_bet=round(sum(o["profit"] for o in f) / len(f), 4) if f else None,
                            taker_profit_per_bet=(lambda t: round(sum(t) / len(t), 4) if t else None)(
                                [o["taker_profit"] for o in os_ if o["taker_profit"] is not None]))
    return rows


def score(root=ROOT, now=None):
    jp, mp = result_paths()
    if os.path.exists(jp):
        return None, "already scored (%s); scored once" % jp
    bad = identity_problems(root)
    if bad:
        return None, "not frozen or changed (%s); not scored" % ", ".join(bad)
    left = {}
    groups = series_groups(left)
    data, why = _load(groups)
    if data is None:
        return None, why
    check = format_check(data)
    if check["problems"]:
        return None, "format check failed (%s); not scored" % "; ".join(check["problems"][:5])
    model, ok = P._read_json(_r("plan20_model.json"))
    if not ok or not isinstance(model, dict):
        return None, "PLAN20's model could not be read"
    orders = []
    for day, s, g, close, ms in _windows(data, groups):
        orders.extend(window_orders(day, s, g, ms, model).values())
    res = dict(plan=PLAN, scored=P20.now_iso(now), period=[str(x) for x in PERIOD], arms={}, verdicts={},
               series_left_out_by_fee_type=left)
    st, lows, pbs, nobest = {}, {}, {}, {}
    for a in ARMS:
        ao = [o for o in orders if o["arm"] == a]
        rows = [o for o in ao if o["filled"]]
        st[a] = stats(rows)
        lows[a] = {lv: boot_lower(rows, lv) for lv in (FAMILY / 2, FAMILY)}
        pbs[a] = P20.pb_tail(rows, key="breakeven") if rows else None
        nobest[a] = without_best_day(rows)
        anyf = [o for o in ao if o["filled_any"]]
        res["arms"][a] = dict(st[a], orders=len(ao), fill_rate=round(len(rows) / len(ao), 4) if ao else None,
                              won=sum(o["win"] for o in rows),
                              avg_price=round(sum(o["q"] for o in rows) / len(rows), 4) if rows else None,
                              taker_profit_per_bet=(lambda t: round(sum(t) / len(t), 4) if t else None)(
                                  [o["taker_profit"] for o in ao if o["taker_profit"] is not None]),
                              per_placed_order=round(sum(o["profit"] for o in rows) / len(ao), 5) if ao else None,
                              poisson_binomial_p=pbs[a], mean_without_best_day=nobest[a],
                              no_volume_check=dict(fills=len(anyf), mean=round(sum(o["profit_any"] for o in anyf) / len(anyf), 5) if anyf else None),
                              boot_low={str(k): v for k, v in lows[a].items()},
                              by_group=describe(ao, "group"), by_minutes_left=describe(ao, lambda o: 15 - o["m"]),
                              by_price_band=describe(ao, band))
    res["verdicts"] = verdicts(st, lows, pbs, nobest)
    lt = {(o["day"], o["series"], o["ticker"]): o["side"] for o in orders if o["arm"] == "L"}
    res["opposite_sides_same_market"] = sum(1 for o in orders if o["arm"] == "F" and lt.get((o["day"], o["series"], o["ticker"]))
                                            not in (None, o["side"]))
    ltf = {(o["day"], o["series"], o["ticker"]): o["side"] for o in orders if o["arm"] == "L" and o["filled"]}
    res["opposite_sides_same_market_filled"] = sum(1 for o in orders if o["arm"] == "F" and o["filled"] and
                                                   ltf.get((o["day"], o["series"], o["ticker"])) not in (None, o["side"]))
    res["format_check"] = check
    P.save_gz(orders_path(), dict(plan=PLAN, orders=orders))
    jsonio.save(jp, res)
    with open(mp, "w", encoding="utf-8") as f:
        f.write(markdown(res))
    return res, "scored: %s" % "; ".join("%s %s" % kv for kv in sorted(res["verdicts"].items()))


def format_check(data):
    """Counts and a check of the day files before any result is used (section 1): markets per series-day, candle errors,
    quotes with bid >= ask, markets closing outside the day or period, listings skipped. Problems block the score."""
    out = dict(series_days=len(data), markets=0, candles_error=0, crossed_candles=0, listing_skipped=0, short_days=[],
               problems=[])
    for (s, d), obj in sorted(data.items()):
        ms = obj.get("markets") or []
        out["markets"] += len(ms)
        out["listing_skipped"] += int((obj.get("listing_skipped") or {}).get("not_yes_no", 0))
        if 0 < len(ms) < P20.MARKETS_PER_DAY // 2:
            out["short_days"].append("%s %s (%d)" % (s, d, len(ms)))
        for m in ms:
            if m.get("candles_error"):
                out["candles_error"] += 1
            c = m.get("close")
            if not allowed_close(c) or P20.lapaz_date(c) != d:
                out["problems"].append("%s closes outside its day or the period" % m.get("ticker"))
            if m.get("result") not in ("yes", "no"):
                out["problems"].append("%s has no yes/no result" % m.get("ticker"))
            for v in (m.get("c") or {}).values():
                r = P20.as_record(v)
                if r[P20.YB] is not None and r[P20.YA] is not None and r[P20.YB] >= r[P20.YA]:
                    out["crossed_candles"] += 1
    return out


def _load(groups):
    out = {}
    for s in sorted(groups):
        for d in P.days_of(*PERIOD):
            obj, ok = P._read_json(day_path(s, d))
            if not (ok and isinstance(obj, dict) and obj.get("complete")):
                return None, "%s %s is not saved yet" % (s, d)
            out[(s, d)] = obj
    return out, None


def _windows(data, groups):
    w = {}
    for (s, d), obj in data.items():
        for m in obj.get("markets") or []:
            if not allowed_close(m.get("close")):
                continue
            w.setdefault((m["close"], s), dict(day=P20.lapaz_date(m["close"]), ms=[]))["ms"].append(m)
    for (close, s) in sorted(w):
        e = w[(close, s)]
        yield e["day"], s, groups[s], close, sorted(e["ms"], key=lambda m: m["ticker"])


def markdown(res):
    names = dict(L="the model's long shots (limit order)", F="the favorite, 90-97c (limit order)")
    out = ["# PLAN26 result (scored once)", "", "Research and paper only (research/PLAN26.md). Markets closing %s to %s La Paz."
           % tuple(res["period"]), ""]
    for a in ARMS:
        s = res["arms"][a]
        out.append("- **%s (%s): %s.** %d orders, %d filled (%s), %d won at an average price %s; mean %s per dollar staked "
                   "(day-clustered SE %s, t %s, one-sided p %s, %d days). Bought at the ask with the fee instead: %s per dollar."
                   % (a, names[a], res["verdicts"][a], s["orders"], s["fills"], s["fill_rate"], s["won"], s["avg_price"],
                      _f(s["mean"]), _f(s["se"]), _f(s["t"]), _f(s["p"]), s["days"], _f(s["taker_profit_per_bet"])))
    return "\n".join(out) + "\n"


def _f(v):
    return "-" if v is None else ("%+.4f" % v)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["freeze", "download", "score", "status"])
    ap.add_argument("--budget-minutes", type=float)
    ap.add_argument("--max-days", type=int)
    a = ap.parse_args(argv)
    if a.stage == "freeze":
        r, msg = freeze()
    elif a.stage == "download":
        r, msg = download(a.max_days, a.budget_minutes)
    elif a.stage == "score":
        r, msg = score()
    else:
        r, msg = True, "identity problems: %s" % (identity_problems() or "none")
    print("PLAN26: " + msg)
    return 0 if r else 1


if __name__ == "__main__":
    sys.exit(main())
