"""PLAN29 (research/PLAN29.md): every pandas-ta indicator, followed and bet against, on Kalshi's 15-minute Bitcoin and
Ether windows: baseline table, choose on September, judge once on October.

    python research/plan29.py freeze
    python research/plan29.py signals [--budget-minutes N]   (pandas-ta environment; GitHub's runner only)
    python research/plan29.py choose                         (September only; writes plan29_chosen.json once)
    python research/plan29.py judge                          (October; once, after the choice is committed)
    python research/plan29.py status
Research and paper only: read-only GETs (Coinbase's public one-minute candles, kept in memory only, never written),
never an order endpoint, never paper.db or live.db. Only each window's signals (+, - or none per column) are stored."""
import argparse, hashlib, json, math, os, sys, time
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan15 as P15   # noqa: E402  (frozen: day files, Coinbase client, fee)
import plan20 as P20   # noqa: E402  (frozen: clustered SE, Poisson-binomial bound)
import plan27 as P27   # noqa: E402  (frozen: candles with volume, fill price, placebo pool, bootstrap, statistics)
from tbcommon import jsonio   # noqa: E402

PLAN = "research/PLAN29.md"
SCREEN = (date(2026, 9, 1), date(2026, 9, 30))
CONFIRM = (date(2026, 10, 1), date(2026, 10, 31))
ASSETS = ("BTC", "ETH")
DIRS = ("follow", "against")
K = 5                                  # decision minute (section 2)
WARMUP = 600                           # minutes of warm-up before the first window's 240-minute z history
MAX_SHORT = 0.05                       # a day with more windows short of candles is not saved (fetched again later)
CHECKS = 4                             # windows per day re-computed on the frame cut at their decision minute
VERSIONS = {"pandas_ta": "0.4.71b0", "pandas": "3.1.2", "numpy": "2.2.6"}
ZWIN, ZMIN, ZCUT = 240, 200, 1.0       # z of the column's own 240 values ending at minute k - 1
PICK, MIN_SCREEN_TRADES, MIN_SCREEN_DAYS, COPY = 5, 300, 20, 0.90
FAMILY = 0.025
MIN_TRADES, MIN_DAYS = 200, 20
BOOT_DRAWS, BOOT_SEED = 50000, 29
PLACEBO_DRAWS, PLACEBO_SEED = 20000, 129
RESULTS = os.path.join(HERE, "results")
SIG = os.path.join(RESULTS, "plan29", "signals")
COLUMNS = "research/results/probe27_indicators.json"
CODE = ("research/plan29.py", "research/plan27.py", "research/plan15.py", "research/plan20.py", "research/plan7.py",
        "tbcommon/jsonio.py", COLUMNS)


def _r(name):
    return os.path.join(RESULTS, name)


def sig_path(asset, d):
    return os.path.join(SIG, asset, "%s.json" % d.isoformat())


def all_days():
    return list(P15.days_of(SCREEN[0], CONFIRM[1]))


# ---------- identity (section 7) ----------
def identity_now(root=ROOT):
    return {f: P15.file_hash(os.path.join(root, *f.split("/"))) for f in (PLAN,) + CODE}


def identity_problems(root=ROOT):
    rec, ok = P15._read_json(_r("plan29_identity.json"))
    if not ok or not isinstance(rec, dict) or not isinstance(rec.get("identity"), dict):
        return ["no identity record (run freeze first)" if ok and rec is None else "identity record damaged"]
    now = identity_now(root)
    return sorted(k for k, v in rec["identity"].items() if now.get(k) != v)


def freeze(root=ROOT):
    path = _r("plan29_identity.json")
    if os.path.exists(path):
        return None, "already frozen; stored once"
    rec = dict(plan=PLAN, identity=identity_now(root), frozen=datetime.now(timezone.utc).isoformat())
    if any(v is None for v in rec["identity"].values()):
        return None, "a frozen file could not be read"
    jsonio.save(path, rec)
    return rec, "frozen: %s" % path


def columns(root=ROOT, found=()):
    """{column: class} kept from PROBE27's run: look-ahead columns, too-sparse ones and ZIGZAG* (a repainting pivot
    indicator) are left out, and so is any column in found (look-ahead seen on market data, section 2)."""
    with open(os.path.join(root, *COLUMNS.split("/")), encoding="utf-8") as f:
        pr = json.load(f)
    drop = set(pr.get("lookahead_dropped") or []) | set(found)
    return {c: k for c, k in sorted(pr["classes"].items()) if k in ("continuous", "level", "state") and c not in drop
            and not c.upper().startswith("ZIGZAG")}


def lookahead_found():
    """Every column any saved signal file found looking ahead (both assets, both months)."""
    out = set()
    for asset in ASSETS:
        for d in all_days():
            sg, ok = P15._read_json(sig_path(asset, d))
            if ok and sg:
                out.update(sg.get("lookahead_found") or [])
    return sorted(out)


# ---------- signals (section 2) ----------
def _finite(v):
    try:
        return v is not None and math.isfinite(float(v))
    except (TypeError, ValueError):
        return False


def z_signal(vals):
    """vals: the 241 values ending at minute k (oldest first). '+' when z > 1, '-' when z < -1, '.' otherwise."""
    hist = [float(v) for v in vals[:-1] if _finite(v)]
    x = vals[-1]
    if not _finite(x) or len(hist) < ZMIN:
        return "."
    m = sum(hist) / len(hist)
    sd = (sum((h - m) ** 2 for h in hist) / (len(hist) - 1)) ** 0.5
    if sd <= 0:
        return "."
    z = (float(x) - m) / sd
    return "+" if z > ZCUT else "-" if z < -ZCUT else "."


def state_signal(prev, x):
    """A fresh switch: '+' when x > 0 and x differs from the value at minute k - 1, '-' when x < 0 and it differs.
    Both values must exist (a value appearing after a missing one is not counted as a switch)."""
    if not (_finite(prev) and _finite(x)) or float(x) == float(prev):
        return "."
    return "+" if float(x) > 0 else "-" if float(x) < 0 else "."


def day_signals(asset, ws, spot, cols):
    """{column: string with one character per window of ws ('+', '-', '.')}, windows without a full 241-candle run
    ending at minute k counted, and the columns pandas-ta did not make."""
    import numpy as np
    import pandas as pd
    import pandas_ta   # noqa: F401  (registers df.ta)
    from importlib.metadata import version
    got = {k: version(k.replace("_", "-")) for k in VERSIONS}
    if got != VERSIONS:
        raise RuntimeError("versions %s, frozen %s" % (got, VERSIONS))
    ends = sorted(spot)
    df = pd.DataFrame([spot[t][:5] for t in ends], columns=["open", "high", "low", "close", "volume"],
                      index=pd.to_datetime(ends, unit="s", utc=True))

    def study(frame):
        o = frame.copy()
        o.ta.study("all", lookahead=False, verbose=False)
        return {c: pd.to_numeric(o[c], errors="coerce").to_numpy(dtype="float64", na_value=np.nan)
                for c in cols if c in o.columns}

    arr = study(df)
    pos = {t: i for i, t in enumerate(ends)}
    made = set(arr)
    # look-ahead check on market data (section 2): CHECKS windows re-computed on the frame cut at their decision
    # minute; every one of the 241 values used must be the same, else the column is recorded as looking ahead
    found = set()
    full = [w for w in ws if all(int(w["open"]) + 60 * K - 60 * i in pos for i in range(ZWIN + 1))]
    picks = sorted(set(full[int(round(j * (len(full) - 1) / float(CHECKS - 1)))]["ticker"] for j in range(CHECKS))) if full else []
    for w in full:
        if w["ticker"] not in picks:
            continue
        e = pos[int(w["open"]) + 60 * K]
        cut = study(df.iloc[:e + 1])
        for c in made:
            a, b = arr[c][e - ZWIN:e + 1], cut.get(c, np.full(e + 1, np.nan))[e - ZWIN:e + 1]
            fa, fb = np.isfinite(a), np.isfinite(b)
            if (fa != fb).any() or (np.abs(a[fa] - b[fa]) > 1e-9 * np.maximum(1.0, np.abs(a[fa]))).any():
                found.add(c)
    close = df["close"].to_numpy(dtype="float64")
    res = {c: [] for c in cols}
    short = 0
    for w in ws:
        end = int(w["open"]) + 60 * K
        need = [end - 60 * i for i in range(ZWIN, -1, -1)]
        ok = all(t in pos for t in need)
        if not ok:
            short += 1
        idx = [pos[t] for t in need] if ok else None
        for c in cols:
            if not ok or c not in arr:
                res[c].append(".")
                continue
            v = arr[c][idx]
            kind = cols[c]
            if kind == "state":
                res[c].append(state_signal(v[-2], v[-1]))
            elif kind == "level":
                cl = close[idx]
                res[c].append(z_signal(list((cl - v) / cl)))
            else:
                res[c].append(z_signal(list(v)))
    return {c: "".join(s) for c, s in res.items()}, short, sorted(set(cols) - made), sorted(found), picks


def signals(budget_minutes=None, root=ROOT, log=print):
    bad = identity_problems(root)
    if bad:
        return False, "not frozen or changed (%s); no signals" % ", ".join(bad)
    cols = columns(root)
    start, done, waiting = time.time(), 0, 0
    for asset in ASSETS:
        for d in all_days():
            path = sig_path(asset, d)
            if os.path.exists(path):
                continue
            if budget_minutes is not None and time.time() - start > 60 * budget_minutes:
                waiting += 1
                continue
            obj, ok = P15._read_json(P15.day_path(asset, d))
            if not ok or not obj or not obj.get("complete"):
                log("PLAN29 %s %s: PLAN15 day file missing" % (asset, d))
                waiting += 1
                continue
            ws = sorted((w for w in obj["windows"] if w.get("strike") is not None), key=lambda w: int(w["open"]))
            if not ws:
                jsonio.save(path, dict(asset=asset, day=str(d), tickers=[], cols={}, short=0, missing_cols=[],
                                   lookahead_found=[], lookahead_checked=[]))
                continue
            lo = int(ws[0]["open"]) + 60 * K - 60 * (WARMUP + ZWIN)   # 840 minutes before the first decision
            hi = int(ws[-1]["open"]) + 60 * K
            spot = P27.fetch_spot_v(asset, lo, hi)   # in memory only (PLAN15 section 2)
            sig, short, missing, found, picks = day_signals(asset, ws, spot, cols)
            if short > MAX_SHORT * len(ws):
                log("PLAN29 %s %s: %d of %d windows short of candles: not saved, fetched again later" % (
                    asset, d, short, len(ws)))
                waiting += 1
                continue
            jsonio.save(path, dict(asset=asset, day=str(d), tickers=[w["ticker"] for w in ws], cols=sig, short=short,
                                   missing_cols=missing, lookahead_found=found, lookahead_checked=picks))
            done += 1
            log("PLAN29 %s %s: %d windows, %d without 241 candles, %d columns not made" % (asset, d, len(ws), short,
                                                                                         len(missing)))
    return True, "signals: %d days this run, %d waiting" % (done, waiting)


# ---------- trades (section 2) ----------
def load(asset, period):
    """[(day, window, multiplier, {column: char})] for windows with a yes/no result, or (None, reason)."""
    rows = []
    for d in P15.days_of(*period):
        obj, ok = P15._read_json(P15.day_path(asset, d))
        sg, ok2 = P15._read_json(sig_path(asset, d))
        if not ok or not obj:
            return None, "PLAN15 day file %s %s missing" % (asset, d)
        if not ok2 or sg is None:
            return None, "signal file %s %s missing" % (asset, d)
        at = {t: i for i, t in enumerate(sg["tickers"])}
        mult = obj.get("fee_multiplier") or 1.0
        for w in obj["windows"]:
            i = at.get(w.get("ticker"))
            if i is None or w.get("result") not in ("yes", "no"):
                continue
            rows.append((str(d), w, mult, {c: s[i] for c, s in sg["cols"].items()}))
    return rows, None


def trade(d, w, mult, side):
    price = P27.fill_price(w, side)
    if price is None:
        return None
    f = P15.fee(price, mult)
    y = 1 if w["result"] == "yes" else 0
    win = y if side == "yes" else 1 - y
    return dict(day=d, ticker=w["ticker"], side=side, price=price, fee=f, win=win, profit=round(win - price - f, 6),
                breakeven=price + f)


def side_of(ch, direction):
    if ch not in ("+", "-"):
        return None
    up = ch == "+"
    if direction == "against":
        up = not up
    return "yes" if up else "no"


def candidate_rows(data, col, direction):
    out = []
    for d, w, mult, sig in data:
        sd = side_of(sig.get(col), direction)
        if sd:
            t = trade(d, w, mult, sd)
            if t:
                out.append(t)
    return out


def placebo_mean(rows, pool):
    """Expected profit of random window-sides at the same prices (same day and 5c band, else band): the baseline."""
    by_day, by_band = pool
    cells = [by_day.get((r["day"], P27.band_of(r["price"]))) or by_band.get(P27.band_of(r["price"])) for r in rows]
    cells = [c for c in cells if c]
    return sum(sum(c) / len(c) for c in cells) / len(cells) if cells else None


def baseline(data, cols, pool):
    """Section 3: one row per column with both directions."""
    table = {}
    for c in cols:
        row = {}
        for direction in DIRS:
            rows = candidate_rows(data, c, direction)
            st = P27.test_stats(rows)
            row[direction] = dict(trades=st["trades"], days=st["days"],
                                  win_rate=(st["won"] / float(st["trades"])) if st["trades"] else None,
                                  avg_price=(sum(r["price"] for r in rows) / len(rows)) if rows else None,
                                  implied_win_rate=(sum(r["price"] for r in rows) / len(rows)) if rows else None,
                                  breakeven=(sum(r["breakeven"] for r in rows) / len(rows)) if rows else None,
                                  profit=st["mean"], se=st["se"], t=st["t"], placebo_mean=placebo_mean(rows, pool))
        table[c] = row
    return table


# ---------- choose (section 4, September only) ----------
def choose(root=ROOT):
    path = _r("plan29_chosen.json")
    if os.path.exists(path):
        return None, "already chosen; stored once"
    bad = identity_problems(root)
    if bad:
        return None, "not frozen or changed (%s); not chosen" % ", ".join(bad)
    have = sum(1 for x in ASSETS for d in all_days() if os.path.exists(sig_path(x, d)))
    if have < 2 * len(all_days()):
        return None, "signals for both months are not all saved (%d of %d): the look-ahead check covers both" % (
            have, 2 * len(all_days()))
    found = lookahead_found()
    cols = columns(root, found)
    chosen, tables = {}, {}
    for asset in ASSETS:
        data, err = load(asset, SCREEN)
        if err:
            return None, err
        ws = [(d, w, m) for d, w, m, _ in data]
        pool = P27.pool_of(ws)
        tables[asset] = baseline(data, cols, pool)
        cands = []
        for c in cols:
            for direction in DIRS:
                s = tables[asset][c][direction]
                if s["trades"] >= MIN_SCREEN_TRADES and s["days"] >= MIN_SCREEN_DAYS and s["t"] is not None:
                    cands.append((-s["t"], -s["trades"], c, direction))
        cands.sort()
        picked = []
        for _, _, c, direction in cands:
            if len(picked) >= PICK:
                break
            mine = {r["ticker"]: r["side"] for r in candidate_rows(data, c, direction)}
            copy = False
            for pc, pd_ in picked:
                theirs = {r["ticker"]: r["side"] for r in candidate_rows(data, pc, pd_)}
                both = [t for t in mine if t in theirs]
                if both and sum(1 for t in both if mine[t] == theirs[t]) / float(len(both)) > COPY:
                    copy = True
                    break
            if not copy:
                picked.append((c, direction))
        chosen[asset] = [dict(column=c, direction=dr, cls=cols[c], september=tables[asset][c][dr]) for c, dr in picked]
    obj = dict(plan=PLAN, chosen=chosen, lookahead_found=found, written=datetime.now(timezone.utc).isoformat())
    jsonio.save(path, obj)
    save_baseline("september", tables, found)
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    with open(_r("plan29_chosen.sha256"), "w", encoding="utf-8") as f:
        f.write(sha + "\n")
    return obj, "chosen: %s (sha256 %s)" % ({a: len(v) for a, v in chosen.items()}, sha)


# ---------- judge (section 4, October, once) ----------
def verdicts(tests, days):
    def rank_p(k):
        s = tests[k]
        return 1.0 if (s["trades"] < MIN_TRADES or s["days"] < MIN_DAYS or s["p"] is None) else s["p"]
    order = sorted(tests, key=lambda k: (rank_p(k), k))
    out, still = {}, True
    for i, k in enumerate(order):
        level = FAMILY / (len(order) - i)
        s, rows = tests[k], tests[k]["_rows"]
        if s["trades"] < MIN_TRADES or s["days"] < MIN_DAYS:
            out[k] = "not testable (fewer than %d trades or %d days)" % (MIN_TRADES, MIN_DAYS)
            still = False
            continue
        lo = P27.boot_lower(rows, level, days, draws=BOOT_DRAWS, seed=BOOT_SEED)
        pb = P20.pb_tail(rows, key="breakeven")
        nb = P27.without_best_day(rows)
        pl = P27.placebo_p(rows, tests[k]["_pool"], draws=PLACEBO_DRAWS, seed=PLACEBO_SEED)
        s.update(boot_low=lo, poisson_binomial_p=pb, mean_without_best_day=nb, placebo_p=pl, holm_level=level)
        ok = (still and s["p"] is not None and s["p"] <= level and lo is not None and lo > 0
              and pb <= level and nb is not None and nb > 0 and pl is not None and pl <= level)
        out[k] = "edge shown" if ok else "no edge shown"
        still = still and ok
    return out


def judge(root=ROOT):
    jp, mp = _r("plan29_result.json"), _r("plan29_result.md")
    if os.path.exists(jp):
        return None, "already judged; scored once"
    bad = identity_problems(root)
    if bad:
        return None, "not frozen or changed (%s); not judged" % ", ".join(bad)
    cp = _r("plan29_chosen.json")
    try:
        with open(cp, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        with open(_r("plan29_chosen.sha256"), encoding="utf-8") as f:
            stored = f.read().strip()
    except OSError:
        return None, "no choice yet (run choose first)"
    if sha != stored:
        return None, "plan29_chosen.json differs from its recorded SHA-256; not judged"
    try:
        with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as f:
            logged = sha in f.read()
    except OSError:
        logged = False
    if not logged:
        return None, "the choice's SHA-256 is not recorded in CHANGELOG.md; not judged"
    with open(cp, encoding="utf-8") as f:
        ch = json.load(f)
    chosen, found = ch["chosen"], ch.get("lookahead_found") or []
    cols = columns(root, found)
    days = [str(d) for d in P15.days_of(*CONFIRM)]
    tests, tables = {}, {}
    for asset in ASSETS:
        data, err = load(asset, CONFIRM)
        if err:
            return None, err
        pool = P27.pool_of([(d, w, m) for d, w, m, _ in data])
        tables[asset] = baseline(data, cols, pool)
        for ch in chosen.get(asset, []):
            rows = candidate_rows(data, ch["column"], ch["direction"])
            st = P27.test_stats(rows)
            tests["%s %s %s" % (asset, ch["column"], ch["direction"])] = dict(st, september=ch["september"], _rows=rows,
                                                                            _pool=pool)
        for j in range(len(chosen.get(asset, [])), PICK):   # Holm over 10: a missing pick counts, not testable
            tests["%s (no candidate %d)" % (asset, j + 1)] = dict(trades=0, days=0, mean=None, se=None, t=None, p=None,
                                                                won=0, ci95=None, september=None, _rows=[], _pool=pool)
    v = verdicts(tests, days)
    res = dict(plan=PLAN, scored=datetime.now(timezone.utc).isoformat(), chosen_sha256=sha, verdicts=v,
               tests={k: {a: b for a, b in s.items() if not a.startswith("_")} for k, s in tests.items()})
    save_baseline("october", tables, found)
    jsonio.save(jp, res)
    with open(mp, "w", encoding="utf-8") as f:
        f.write(markdown(res))
    return res, "judged: %d chosen, %d edge shown" % (len(v), sum(1 for x in v.values() if x == "edge shown"))


CAVEAT = ("A description, not a finding: with 1,036 candidates, about 46 show |t| > 2 by chance alone; September figures"
          " of chosen candidates are biased upward; October figures of candidates not chosen are descriptive only and"
          " can never seed a new plan on these windows.")


def save_baseline(period, tables, found):
    """research/results/plan29_baseline_<period>.json and .md (section 3)."""
    jsonio.save(_r("plan29_baseline_%s.json" % period), dict(plan=PLAN, period=period, caveat=CAVEAT,
                                                            lookahead_found=found, table=tables))
    f = lambda v, fmt="%+.4f": "-" if v is None else fmt % v   # noqa: E731
    out = ["# PLAN29 baseline, %s 2026" % period.capitalize(), "", CAVEAT, "",
           "| Asset | Column | Direction | Trades | Days | Win rate | Implied | Profit/contract | SE | t | Placebo |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for asset in sorted(tables):
        for c in sorted(tables[asset]):
            for dr in DIRS:
                s = tables[asset][c][dr]
                out.append("| %s | %s | %s | %d | %d | %s | %s | %s | %s | %s | %s |" % (
                    asset, c, dr, s["trades"], s["days"], f(s["win_rate"], "%.3f"), f(s["implied_win_rate"], "%.3f"),
                    f(s["profit"]), f(s["se"], "%.4f"), f(s["t"], "%.2f"), f(s["placebo_mean"])))
    with open(_r("plan29_baseline_%s.md" % period), "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")


def markdown(res):
    f = lambda v, fmt="%+.4f": "-" if v is None else fmt % v   # noqa: E731
    out = ["# PLAN29 result (judged once)", "", "Research and paper only (research/PLAN29.md). Chosen on September 2026,"
           " judged on October 2026; decision at minute 5, one contract per signal, after Kalshi's fee.", "",
           "| Candidate | Verdict | Oct trades | Oct won | Oct profit/contract | 95% interval | t | p | Sep profit/contract |",
           "|---|---|---|---|---|---|---|---|---|"]
    for k in sorted(res["tests"]):
        s = res["tests"][k]
        ci = s.get("ci95")
        out.append("| %s | %s | %d | %d | %s | %s | %s | %s | %s |" % (
            k, res["verdicts"][k], s["trades"], s["won"], f(s["mean"]),
            "-" if not ci else "%+.4f to %+.4f" % tuple(ci), f(s["t"], "%.2f"), f(s["p"], "%.4f"),
            f((s.get("september") or {}).get("profit"))))
    out += ["", "With about 1,000 candidates in the baseline tables, about 46 show |t| > 2 by chance alone; the September"
            " figures of chosen candidates are biased upward."]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["freeze", "signals", "choose", "judge", "status"])
    ap.add_argument("--budget-minutes", type=float)
    a = ap.parse_args(argv)
    if a.stage == "freeze":
        r, msg = freeze()
    elif a.stage == "signals":
        r, msg = signals(a.budget_minutes)
    elif a.stage == "choose":
        r, msg = choose()
    elif a.stage == "judge":
        r, msg = judge()
    else:
        have = sum(1 for x in ASSETS for d in all_days() if os.path.exists(sig_path(x, d)))
        r, msg = True, "identity problems: %s; signal days saved %d of %d" % (identity_problems() or "none", have,
                                                                             2 * len(all_days()))
    print("PLAN29: " + msg)
    return 0 if r else 1


if __name__ == "__main__":
    sys.exit(main())
