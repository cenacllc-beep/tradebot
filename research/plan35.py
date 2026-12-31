"""PLAN35 (research/PLAN35.md): 85-97c rain favorites bought with a resting bid 1c or 2c below the ask (M1, M2) vs paying
the ask (T). Paper only: never connected to live.py, never places, changes or cancels an order, never writes paper.db or
live.db. Reads Kalshi's public minute candlesticks through shadow._candles after each market's day has begun.

    python research/plan35.py auto      settle job: record fills, status, the look when due
    python research/plan35.py status    running numbers (descriptive only)
    python research/plan35.py freeze    store the identity record once, by hand at the deploy"""
import hashlib, json, os, shutil, sys, time
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan7 as P7     # noqa: E402
import plan25 as K     # noqa: E402  (first_rows, results, fee)

PLAN = "research/PLAN35.md"
FROZEN = (PLAN, "research/plan35.py", "research/plan25.py", "research/plan7.py", "shadow.py")
FIRST_DAY, LAST_DAY = date(2027, 1, 1), date(2027, 5, 31)
BACKSTOP_LOOK = date(2027, 6, 8)
LOOK_DAYS = 60
LO, HI = 0.85, 0.97
ARMS = (("M1", 0.01), ("M2", 0.02))
ALPHA = 0.025
BOOT_BLOCK, BOOT_DRAWS, BOOT_SEED = 5, 50000, 35
PENDING_DAYS = 7
RESULTS = os.path.join(HERE, "results")
FILLS, STATUS, RESULT, IDENTITY, AMEND = ("plan35_fills.jsonl", "plan35_status.json", "plan35_result",
                                          "plan35_identity.json", "plan35_amendments.json")


# ---------- files ----------
def _path(name, out_dir=None):
    return os.path.join(out_dir or RESULTS, name)


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def _sha_file(rel, root=ROOT):
    with open(os.path.join(root, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def identity(root=ROOT):
    """{file: sha256}; a missing file gives None (the look then stops instead of crashing)."""
    out = {}
    for rel in FROZEN:
        try:
            out[rel] = _sha_file(rel, root)
        except OSError:
            out[rel] = None
    return out


def offsite_dir():
    base = os.environ.get("TRADEBOT_OFFSITE_BACKUPS") or os.path.join(os.path.expanduser("~"), "Documents", "tradebot_backups")
    return os.path.join(base, "plan35")


def keep_offsite(path, grow_only=False):
    """Copy a record off the folder (the folder was wiped once). Once-written records are copied once; the fills file is
    copied again whenever it is at least as long as the copy (never replaced by a shorter one)."""
    try:
        saved = os.path.join(offsite_dir(), os.path.basename(path))
        if os.path.exists(saved) and (not grow_only or os.path.getsize(saved) > os.path.getsize(path)):
            return
        os.makedirs(os.path.dirname(saved), exist_ok=True)
        shutil.copy2(path, saved)
    except OSError as ex:
        print("plan35: off-folder copy of %s failed (%s)" % (os.path.basename(path), ex))


def freeze(out_dir=None, root=ROOT):
    p = _path(IDENTITY, out_dir)
    if os.path.exists(p):
        return False, "identity already stored (never re-created)"
    ids = identity(root)
    if None in ids.values():
        return False, "cannot freeze: missing " + ", ".join(k for k, v in ids.items() if v is None)
    _write(p, json.dumps(dict(stored_utc=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ"), files=ids), indent=1))
    keep_offsite(p)
    return True, "identity stored"


def identity_problems(out_dir=None, root=ROOT):
    p = _path(IDENTITY, out_dir)
    if not os.path.exists(p):
        return ["no identity record (run freeze)"]
    try:
        rec = json.load(open(p, encoding="utf-8"))["files"]
    except Exception:  # noqa: BLE001
        return ["identity record unreadable"]
    approved = set()   # (file, sha256) pairs the user approved in plan35_amendments.json: [{"files": {file: sha256}, ...}]
    a = _path(AMEND, out_dir)
    if os.path.exists(a):
        try:
            for x in json.load(open(a, encoding="utf-8")):
                approved.update((k, v) for k, v in (x.get("files") or {}).items())
        except Exception:  # noqa: BLE001
            return ["amendments file unreadable"]
    now = identity(root)
    out = []
    for k, v in rec.items():
        if now.get(k) is None:
            out.append("%s missing" % k)
        elif now[k] != v and (k, now[k]) not in approved:
            out.append("%s changed" % k)
    return out


def read_fills(out_dir=None):
    out = {}
    p = _path(FILLS, out_dir)
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
                out.setdefault(r["ticker"], r)   # the first line per market counts
            except (ValueError, KeyError, TypeError):
                print("plan35: skipped a damaged line in %s (that market is retried)" % FILLS)
    return out


def _append(rows, out_dir=None):
    if not rows:
        return
    p = _path(FILLS, out_dir)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    keep_offsite(p, grow_only=True)


# ---------- favorites ----------
def favorites(c):
    """[(dict)] every 85-97c rain favorite at PLAN25's first quote, market days FIRST_DAY..LAST_DAY (section 2)."""
    out = []
    for r in K.first_rows(c):
        if not FIRST_DAY <= r["day"] <= LAST_DAY:
            continue
        fav = [(s, p) for s, p in (("yes", r["yes_ask"]), ("no", r["no_ask"])) if LO - 1e-9 <= p <= HI + 1e-9]
        if len(fav) != 1:
            continue
        side, ask = fav[0]
        yes_bid, yes_ask = round(1 - r["no_ask"], 6), r["yes_ask"]
        side_bid = yes_bid if side == "yes" else round(1 - yes_ask, 6)
        ds = c.execute("select day_start_ts from decisions where ticker = ? and ts = ? and day_start_ts is not null limit 1",
                       (r["ticker"], r["ts"])).fetchone()
        if not ds:
            continue
        out.append(dict(ticker=r["ticker"], day=r["day"], ts=r["ts"], day_start=float(ds[0]), side=side,
                        ask=round(ask, 6), side_bid=side_bid))
    return out


def legs(f):
    """The M orders for favorite f: [(arm, price, first_in_line)]."""
    out = []
    for arm, k in ARMS:
        p = round(f["ask"] - k, 2)
        out.append((arm, p, p > f["side_bid"] + 1e-9))
    return out


def strict_fill(side, price, t0, t1, cs):
    """Strict rule (PLAN35 section 3, reported only): the first whole minute after t0, up to t1, with a trade strictly
    through our price (the candle's trade price, not the offer)."""
    for x in cs:
        e = x["end_period_ts"]
        if e - 60 < t0 or e > t1:
            continue
        pr = x.get("price") or {}
        if side == "yes":
            v = pr.get("low_dollars")
            if v not in (None, "") and 0 < float(v) < price - 1e-9:
                return e
        else:
            v = pr.get("high_dollars")
            if v not in (None, "") and 1 - price + 1e-9 < float(v) < 1:
                return e
    return None


def record(c, now=None, candles=None, out_dir=None):
    """Fills for favorites whose day has begun and that have no line yet; a candle failure leaves them pending."""
    if candles is None:
        import shadow
        candles = shadow._candles
    import shadow as S
    now = time.time() if now is None else now
    known = read_fills(out_dir)
    today = datetime.fromtimestamp(now, timezone(timedelta(hours=-4))).date()
    todo = [f for f in favorites(c) if f["ticker"] not in known and f["day_start"] <= now - 60
            and (today - f["day"]).days <= PENDING_DAYS]   # unreadable candles: retried for 7 days, then left out
    groups = {}
    for f in todo:
        groups.setdefault(f["day"], []).append(f)
    rows, failed = [], 0
    for day, g in sorted(groups.items()):
        try:
            cs = candles(sorted(f["ticker"] for f in g), min(f["ts"] for f in g) - 60, max(f["day_start"] for f in g))
        except Exception as ex:  # noqa: BLE001
            print("plan35: candles failed for %s (%s); pending" % (day, type(ex).__name__))
            failed += len(g)
            continue
        for f in g:
            if not cs.get(f["ticker"]):   # no candles returned (an outage, or none yet): pending, retried for 7 days
                failed += 1
                continue
            r = dict(ticker=f["ticker"], day=str(f["day"]), side=f["side"], ask=f["ask"], side_bid=f["side_bid"],
                     ts=f["ts"], day_start=f["day_start"])
            for arm, p, imp in legs(f):
                ft = S.fill_time(f["side"], p, imp, f["ts"], f["day_start"], cs[f["ticker"]])
                r[arm] = dict(price=p, first=imp, fill_ts=ft,
                              fill_strict_ts=strict_fill(f["side"], p, f["ts"], f["day_start"], cs[f["ticker"]]))
            rows.append(r)
    _append(rows, out_dir)
    return len(rows), failed


# ---------- score ----------
def results(c):
    """PLAN25's results; on an old database without market_results, the v3 obs rows only."""
    try:
        return K.results(c)
    except Exception:  # noqa: BLE001
        return {t: r for t, r in c.execute("select ticker, result from obs where version = 'v3' and ticker like 'KXRAIN-%'"
                                           " and result is not null and result != ''")}


def profits(r, result):
    """Per contract: T (core.fee, as frozen), T_raw (fee unrounded), M1/M2 (optimistic fill), M1s/M2s (strict fill)."""
    won = result == r["side"]
    gross = 1 - r["ask"] if won else -r["ask"]
    out = dict(T=gross - K.fee(r["ask"], 1), T_raw=gross - 0.07 * r["ask"] * (1 - r["ask"]))
    for arm, _ in ARMS:
        m = r[arm]
        val = 1 - m["price"] if won else -m["price"]
        out[arm] = 0.0 if m["fill_ts"] is None else val
        out[arm + "s"] = 0.0 if m.get("fill_strict_ts") is None else val
    return out, won


def days(c, out_dir=None, today=None):
    """{market day: [(record, result, profits, won)]} for complete market days (section 4): every favorite of the day has
    a fill line and a final result, or the day is more than PENDING_DAYS old; then its markets with a fill line and a
    yes/no result."""
    today = today or date.today()
    res = results(c)
    fills = read_fills(out_dir)
    favs = {}
    for f in favorites(c):
        favs.setdefault(str(f["day"]), []).append(f["ticker"])
    out = {}
    for d, ts in favs.items():
        done = all(t in fills and res.get(t) for t in ts)
        if not done and (today - date.fromisoformat(d)).days <= PENDING_DAYS:
            continue
        for t in ts:
            if t in fills and res.get(t) in ("yes", "no"):
                p, won = profits(fills[t], res[t])
                out.setdefault(d, []).append((fills[t], res[t], p, won))
    return dict(sorted(out.items()))


def summary(dd):
    info = dict(days=len(dd), markets=sum(len(v) for v in dd.values()))
    for arm, _ in ARMS:
        x = [sum(m[2][arm] - m[2]["T"] for m in v) for v in dd.values()]
        mean, se = P7.mean_se(x)
        t = None if not se else mean / se
        p = K.p_one_sided(t, len(x) - 1) if t is not None else None
        lo = hi = None
        if len(x) >= BOOT_BLOCK:
            ms = P7.boot_means(x, BOOT_BLOCK, BOOT_DRAWS, BOOT_SEED)
            lo, hi = P7.boot_interval(ms)
        allm = [m for v in dd.values() for m in v]
        filled = [m for m in allm if m[0][arm]["fill_ts"] is not None]
        unfilled = [m for m in allm if m[0][arm]["fill_ts"] is None]
        def cnt(g):
            return dict(n=len(g), filled=sum(m[0][arm]["fill_ts"] is not None for m in g), won=sum(m[3] for m in g))
        xs = [sum(m[2][arm + "s"] - m[2]["T"] for m in v) for v in dd.values()]
        xr = [sum(m[2][arm] - m[2]["T_raw"] for m in v) for v in dd.values()]
        info[arm] = dict(mean_daily_gain=mean, se=se, t=t, p=p, boot=[lo, hi],
                         total=round(sum(m[2][arm] for m in allm), 4), total_T=round(sum(m[2]["T"] for m in allm), 4),
                         fill_rate=(len(filled) / len(allm)) if allm else None,
                         filled_won=[sum(m[3] for m in filled), len(filled)], unfilled_won=[sum(m[3] for m in unfilled), len(unfilled)],
                         win_filled=(sum(m[3] for m in filled) / len(filled)) if filled else None,
                         win_unfilled=(sum(m[3] for m in unfilled) / len(unfilled)) if unfilled else None,
                         first_in_line=cnt([m for m in allm if m[0][arm]["first"]]),
                         joined=cnt([m for m in allm if not m[0][arm]["first"]]),
                         strict_fill_rate=(sum(m[0][arm].get("fill_strict_ts") is not None for m in allm) / len(allm)) if allm else None,
                         mean_daily_gain_strict=(sum(xs) / len(xs)) if xs else None,
                         mean_daily_gain_fee_unrounded=(sum(xr) / len(xr)) if xr else None)
    return info


def holm(ps):
    order = sorted(ps, key=lambda a: (ps[a] is None, ps[a] if ps[a] is not None else 1.0))
    out, still = {a: False for a in ps}, True
    for i, a in enumerate(order):
        if still and ps[a] is not None and ps[a] <= ALPHA / (len(order) - i):
            out[a] = True
        else:
            still = False
    return out


def verdict(info):
    h = holm({arm: info[arm]["p"] for arm, _ in ARMS})
    return {arm: bool(h[arm] and info[arm]["boot"][0] is not None and info[arm]["boot"][0] > 0 and info[arm]["total"] > 0)
            for arm, _ in ARMS}


def look_due(n_days, today):
    return n_days >= LOOK_DAYS or today >= BACKSTOP_LOOK


def take_look(c, today=None, out_dir=None, root=ROOT):
    today = today or date.today()
    if os.path.exists(_path(RESULT + ".json", out_dir)):
        return "look already taken (stored once, never recomputed)"
    probs = identity_problems(out_dir, root)
    if probs:
        return "look stopped: " + "; ".join(probs)
    dd = days(c, out_dir, today)
    if not look_due(len(dd), today):
        return "look not due: %d of %d market days" % (len(dd), LOOK_DAYS)
    first = sorted(dd)[:LOOK_DAYS] if len(dd) >= LOOK_DAYS else sorted(dd)
    dd = {d: dd[d] for d in first}
    info = summary(dd)
    v = verdict(info)
    rec = dict(plan=PLAN, taken=str(today), info=info, passes=v, identity=identity(root))
    _write(_path(RESULT + ".json", out_dir), json.dumps(rec, indent=1, default=str))
    lines = ["# PLAN35 result: resting orders 1-2c below the ask vs paying the ask (rain favorites, paper)", "",
             "%d market days, %d favorites. Paying the ask (T): total $%.2f a contract each." % (
                 info["days"], info["markets"], info[ARMS[0][0]]["total_T"])]
    for arm, k in ARMS:
        a = info[arm]
        lines.append("- %s (ask - %dc): %s. Mean gain per market day %s, one-sided p %s, 95%% interval %s; total $%.2f; "
                     "filled %s (strict rule %s); won %d of %d filled, %d of %d unfilled; first in line %d (filled %d), "
                     "joined %d (filled %d). Strict-fill gain %s a day; with T's fee unrounded %s a day." % (
                         arm, round(k * 100), "PASS" if v[arm] else "no gain shown", _c(a["mean_daily_gain"]), _n(a["p"]),
                         "[%s, %s]" % (_c(a["boot"][0]), _c(a["boot"][1])), a["total"], _pc(a["fill_rate"]),
                         _pc(a["strict_fill_rate"]), a["filled_won"][0], a["filled_won"][1], a["unfilled_won"][0],
                         a["unfilled_won"][1], a["first_in_line"]["n"], a["first_in_line"]["filled"], a["joined"]["n"],
                         a["joined"]["filled"], _c(a["mean_daily_gain_strict"]), _c(a["mean_daily_gain_fee_unrounded"])))
    lines += ["", "One-contract orders only (real money's are up to 50 contracts). A pass earns at most a forward test with real "
              "money's exact rule, after the user's go-ahead (PLAN35 section 5)."]
    _write(_path(RESULT + ".md", out_dir), "\n".join(lines) + "\n")
    keep_offsite(_path(RESULT + ".json", out_dir)); keep_offsite(_path(RESULT + ".md", out_dir))
    return "look taken: " + ", ".join("%s %s" % (a, "PASS" if v[a] else "no gain") for a, _ in ARMS)


def _c(x):
    return "n/a" if x is None else "%+.2fc" % (x * 100)


def _n(x):
    return "n/a" if x is None else "%.3f" % x


def _pc(x):
    return "n/a" if x is None else "%.0f%%" % (x * 100)


def status(c, out_dir=None):
    dd = days(c, out_dir, date.today())
    st = dict(updated=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ"), counted_days=len(dd), look_at=LOOK_DAYS,
              markets=sum(len(v) for v in dd.values()))
    _write(_path(STATUS, out_dir), json.dumps(st, indent=1))
    return "PLAN35: %d of %d market days counted (%d favorites); descriptive only until the look" % (len(dd), LOOK_DAYS, st["markets"])


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "freeze":
        print(freeze()[1]); return
    if cmd not in ("auto", "status"):
        raise SystemExit(__doc__)
    c = P7.connect_ro(P7.default_db())
    try:
        if cmd == "auto":
            n, failed = record(c)
            print("plan35: %d markets recorded, %d pending" % (n, failed))
            print(take_look(c))
        print(status(c))
    finally:
        c.close()


if __name__ == "__main__":
    main(sys.argv)
