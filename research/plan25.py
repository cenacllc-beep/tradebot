"""PLAN25 (research/PLAN25.md): flip the bot's cheap bets (B) or buy the strong favorites (C), $1 paper bets on new markets.

Research and paper only: never part of the gate, never connected to live.py, never places, changes or cancels an order,
no network call at all. Read-only on paper.db (the decision ledger and market results the bot already logs). Writes only
research/results/plan25_*.json and .md, and a copy of each look and of the identity record off the folder
(TRADEBOT_OFFSITE_BACKUPS, else Documents\\tradebot_backups, under plan25\\).

    python research/plan25.py status    running numbers (descriptive only, PLAN25 section 6)
    python research/plan25.py auto      the settle job: identity record, status, and any look that is due
Python 3.8+, standard library only."""
import ast, hashlib, json, math, os, shutil, sys
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan7 as P7   # noqa: E402  (pinned functions only)

PLAN = "research/PLAN25.md"
FIRST_DAY = date(2026, 12, 10)          # section 2: first scanned on the evening of Dec 9, after the freeze
LAST_DAY = date(2027, 5, 31)            # section 5: market days after this never count
BACKSTOP_LOOK = date(2027, 6, 8)        # from here the final look runs with what there is
FREEZE_BY = datetime(2026, 12, 10, 0, 50, tzinfo=timezone.utc).timestamp()   # section 8
LOOKS = (40, 100)
READY_AFTER = 7                          # a result missing 7 days after its market day is left out
STRATEGY = "forecast_alpha.rain.v3"
BUDGET = 1.00
FLIP_UNDER = 0.25
FAV_LO, FAV_HI, FAV_CAP = 0.85, 0.97, 5
ALPHA = 0.025
MIN_BET_DAYS = 60
BOOT_BLOCK, BOOT_DRAWS, BOOT_SEED = 3, 10000, 23   # section 4 (PLAN7's pinned boot_means, called with these)
LAPAZ = timezone(timedelta(hours=-4))
ARMS = ("A", "B", "C")
TESTED = ("B", "C")
NAMES = {"A": "the bot as it is", "B": "flip the bot's bets under 25c", "C": "strong favorites 85-97c"}
RESULTS = os.path.join(HERE, "results")
IDENTITY = "plan25_identity.json"
AMEND = "plan25_amendments.json"
STATUS = "plan25_status.json"
REUSED = ("t_upper", "_betacf", "boot_means", "boot_interval", "connect_ro", "default_db", "mean_se", "market_day")


# ---------- files ----------
def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _read_json(path):
    """(object, True) readable; (None, False) damaged; (None, True) missing."""
    if not os.path.exists(path):
        return None, True
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f), True
    except (OSError, ValueError, RecursionError):
        return None, False


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def offsite_path(path):
    base = os.environ.get("TRADEBOT_OFFSITE_BACKUPS") or os.path.join(os.path.expanduser("~"), "Documents", "tradebot_backups")
    return os.path.join(base, "plan25", "results", os.path.basename(path))


def keep_offsite(path):
    """Copy a once-written record off the folder unless a copy is already there (never replaced)."""
    saved = offsite_path(path)
    if os.path.exists(saved):
        return None
    try:
        os.makedirs(os.path.dirname(saved), exist_ok=True)
        shutil.copy2(path, saved)
    except OSError as ex:
        return "PLAN25: off-folder copy of %s failed (%s)" % (os.path.basename(path), ex)
    return None


def frozen_record(path):
    """(object, problem): the local record, else its off-folder copy (restored locally); a damaged one is a problem."""
    got, ok = _read_json(path)
    if not ok:
        return None, "%s is damaged; the looks wait for the user (restore it from %s)" % (os.path.basename(path), offsite_path(path))
    if got is not None:
        return got, None
    saved = offsite_path(path)
    got, ok = _read_json(saved)
    if not ok:
        return None, "the off-folder copy %s is damaged; the looks wait for the user" % saved
    if got is None:
        return None, None
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        shutil.copy2(saved, path)
    except OSError:
        pass
    return got, None


# ---------- identity (plan section 8) ----------
def file_hash(path):
    try:
        with open(path, encoding="utf-8") as f:
            return _sha(f.read().replace("\r\n", "\n"))
    except (OSError, ValueError):
        return None


def source_hash(path, name):
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read().replace("\r\n", "\n")
        tree = ast.parse(text)
    except (OSError, SyntaxError, ValueError):
        return None
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            seg = ast.get_source_segment(text, node)
            return _sha(seg) if seg else None
    return None


def constants_sha():
    return _sha(json.dumps(dict(BOOT_BLOCK=BOOT_BLOCK, BOOT_DRAWS=BOOT_DRAWS, BOOT_SEED=BOOT_SEED, FLIP_UNDER=FLIP_UNDER,
                                FAV_LO=FAV_LO, FAV_HI=FAV_HI, FAV_CAP=FAV_CAP, LOOKS=list(LOOKS), ALPHA=ALPHA,
                                MIN_BET_DAYS=MIN_BET_DAYS), sort_keys=True))


def identity(root=ROOT):
    p7 = os.path.join(root, "research", "plan7.py")
    out = {"file:research/plan25.py": file_hash(os.path.join(root, "research", "plan25.py")),
           "file:research/PLAN25.md": file_hash(os.path.join(root, "research", "PLAN25.md")),
           "core.py:fee": source_hash(os.path.join(root, "core.py"), "fee"),
           "plan25:constants": constants_sha()}
    out.update({"research/plan7.py:" + n: source_hash(p7, n) for n in REUSED})
    return out


def ensure_identity(out_dir=None, root=ROOT, now=None):
    """(record, problem): stored once before the first counted scan, copied off the folder, never re-created after."""
    path = os.path.join(out_dir or RESULTS, IDENTITY)
    got, problem = frozen_record(path)
    if problem:
        return None, problem
    if got is None:
        now = datetime.now(timezone.utc).timestamp() if now is None else now
        if now >= FREEZE_BY:
            return None, "no identity record, and the first counted scan has run; the looks wait for the user's amendment (plan section 8)"
        got = dict(identity(root), stored=now)
        _write(path, json.dumps(got, indent=1, sort_keys=True))
    err = keep_offsite(path)
    if err:
        print(err)
    return got, None


def amended(out_dir=None):
    a = _read_json(os.path.join(out_dir or RESULTS, AMEND))[0]
    a = a if isinstance(a, dict) else {}
    return {(x.get("name"), x.get("sha256")) for x in a.get("amendments", []) if isinstance(x, dict) and x.get("name") and x.get("sha256")}


def identity_problems(out_dir=None, root=ROOT, now=None):
    stored, problem = ensure_identity(out_dir, root, now)
    if problem:
        return [problem]
    ok = amended(out_dir)
    return sorted(k for k, v in identity(root).items() if (v is None or v != stored.get(k)) and (k, v) not in ok)


# ---------- data (plan section 2) ----------
def fee(p, k):
    import core
    return core.fee(p, k)


def first_rows(c):
    """The first valid evening-scan quote per KXRAIN ticker with a v3 obs row, before its day began, market days
    FIRST_DAY..LAST_DAY (section 2)."""
    q = ("select d.ticker, d.ts, d.scan_id, d.reason, d.side, d.bid, d.ask from decisions d join scans s on s.scan_id = d.scan_id"
         " where s.kind = 'scan' and d.strategy_id = ? and d.ticker like 'KXRAIN-%' and d.day_start_ts is not null"
         " and d.ts < d.day_start_ts and d.bid > 0 and d.ask > d.bid and d.ask < 1"
         " and d.ticker in (select ticker from obs where version = 'v3') order by d.ts, d.rowid")
    seen, out = set(), []
    for t, ts, scan, reason, side, bid, ask in c.execute(q, (STRATEGY,)):
        day = P7.market_day(t)
        if t in seen or day is None or day < FIRST_DAY or day > LAST_DAY:
            continue
        seen.add(t)
        out.append(dict(ticker=t, day=day, ts=float(ts), scan=scan, reason=reason, side=(side or "").lower(),
                        yes_ask=float(ask), no_ask=round(1.0 - float(bid), 6)))
    return out


def results(c):
    """market_results, else the v3 obs row's result (section 2)."""
    out = {t: r for t, r in c.execute("select ticker, result from obs where version = 'v3' and ticker like 'KXRAIN-%'"
                                      " and result is not null and result != ''")}
    out.update({t: r for t, r in c.execute("select ticker, result from market_results where ticker like 'KXRAIN-%'")})
    return out


def _bet(arm, row, side, price):
    k = int(math.floor(BUDGET / price + 1e-9))
    if price <= 0 or price >= 1 or k < 1:
        return None
    return dict(arm=arm, ticker=row["ticker"], day=row["day"], side=side, price=price, k=k, fee=fee(price, k))


def night(ts):
    """The evening a scan row belongs to (La Paz date of ts - 12 h; scans run 20:50 to 01:00 La Paz)."""
    return (datetime.fromtimestamp(ts, LAPAZ) - timedelta(hours=12)).date()


def bets(rows):
    """Every arm's bets (section 3), before results are known."""
    out, per_night = [], {}
    for r in rows:
        ask = {"yes": r["yes_ask"], "no": r["no_ask"]}
        if r["reason"] == "TRADE" and r["side"] in ask:
            s = r["side"]
            out.append(_bet("A", r, s, ask[s]))
            o = "no" if s == "yes" else "yes"
            out.append(_bet("B", r, o, ask[o]) if ask[s] < FLIP_UNDER else _bet("B", r, s, ask[s]))
    for r in sorted(rows, key=lambda x: (night(x["ts"]), x["day"], x["ticker"])):
        fav = [(s, p) for s, p in (("yes", r["yes_ask"]), ("no", r["no_ask"])) if FAV_LO - 1e-9 <= p <= FAV_HI + 1e-9]
        n = night(r["ts"])
        if len(fav) != 1 or per_night.get(n, 0) >= FAV_CAP:   # both sides qualifying (a very wide spread): skipped
            continue
        per_night[n] = per_night.get(n, 0) + 1
        s, p = fav[0]
        b = _bet("C", r, s, p)
        if b:
            b["k"], b["fee"] = 1, fee(p, 1)
        out.append(b)
    return [b for b in out if b]


def profit(b, result, exact=False):
    f = (math.ceil(0.07 * b["k"] * b["price"] * (1 - b["price"]) * 10000 - 1e-9) / 10000) if exact else b["fee"]   # Kalshi's finer rounding, up
    return round(b["k"] * ((1.0 if result == b["side"] else 0.0) - b["price"]) - f, 6)


def ready_days(rows, res, today):
    """Market days in order, each 'ready' (every ticker settled, or past the 7-day mark) or 'waiting'."""
    days = {}
    for r in rows:
        days.setdefault(r["day"], []).append(r["ticker"])
    out = []
    for d in sorted(days):
        settled = all(res.get(t) in ("yes", "no", "scalar", "void") for t in days[d])
        out.append((d, settled or today >= d + timedelta(days=READY_AFTER)))
    return out, days


def counted(rows, res, today):
    """The counted market days in order (a ready prefix: section 2's 'a day counts' rule) and the left-out tickers."""
    order, days = ready_days(rows, res, today)
    use, left = [], {}
    for d, ok in order:
        if not ok:
            break
        good = [t for t in days[d] if res.get(t) in ("yes", "no")]
        for t in days[d]:
            if t not in good:
                left[t] = res.get(t) or "no result after 7 days"
        if good:
            use.append(d)
    return use, left


def day_values(bl, res, use):
    """{arm: [day value for each counted day]} and per-arm totals (section 3)."""
    idx = {d: i for i, d in enumerate(use)}
    vals = {a: [0.0] * len(use) for a in ARMS}
    info = {a: dict(bets=0, won=0, staked=0.0, bet_days=set(), left_out=0, total_fine_fee=0.0) for a in ARMS}
    for b in bl:
        r = res.get(b["ticker"])
        if b["day"] not in idx:
            continue
        if r not in ("yes", "no"):
            info[b["arm"]]["left_out"] += 1
            continue
        info[b["arm"]]["total_fine_fee"] += profit(b, r, exact=True)
        vals[b["arm"]][idx[b["day"]]] += profit(b, r)
        i = info[b["arm"]]
        i["bets"] += 1
        i["won"] += r == b["side"]
        i["staked"] += b["k"] * b["price"] + b["fee"]
        i["bet_days"].add(b["day"])
    for a in ARMS:
        vals[a] = [round(v, 6) for v in vals[a]]
        info[a]["bet_days"] = len(info[a]["bet_days"])
        info[a]["staked"] = round(info[a]["staked"], 2)
        info[a]["total_fine_fee"] = round(info[a]["total_fine_fee"], 2)
    return vals, info


# ---------- the statistic (plan section 4) ----------
def p_one_sided(t, df):
    if t is None or df < 1:
        return None
    return P7.t_upper(t, df) if t >= 0 else 1.0 - P7.t_upper(-t, df)


def worst_fall(x):
    run = peak = low = 0.0
    for v in x:
        run += v
        peak = max(peak, run)
        low = min(low, run - peak)
    return round(low, 2)


def summary(x, info):
    m, se = P7.mean_se(x)
    t = (m / se) if (m is not None and se) else None
    out = dict(days=len(x), mean=None if m is None else round(m, 4), se=None if se is None else round(se, 4),
               t=None if t is None else round(t, 3), p=p_one_sided(t, len(x) - 1), total=round(sum(x), 2),
               worst_fall=worst_fall(x), **info)
    if len(x) >= BOOT_BLOCK:
        ms = P7.boot_means(x, block=BOOT_BLOCK, n=BOOT_DRAWS, seed=BOOT_SEED)
        lo, hi = P7.boot_interval(ms)
        out["boot95"] = [round(lo, 4), round(hi, 4)]
        bm = sum(ms) / len(ms)
        out["boot_se"] = round((sum((v - bm) ** 2 for v in ms) / (len(ms) - 1)) ** 0.5, 4)
        out["boot_se_wider"] = bool(se and out["boot_se"] > 1.2 * se)
    return out


def holm(ps):
    """{arm: passes} for Holm at family-wise ALPHA over the arms given ({arm: p or None})."""
    order = sorted(ps, key=lambda a: (ps[a] is None, ps[a] if ps[a] is not None else 1.0))
    out, still = {a: False for a in ps}, True
    for i, a in enumerate(order):
        line = ALPHA / (len(order) - i)
        if still and ps[a] is not None and ps[a] <= line:
            out[a] = True
        else:
            still = False
    return out


# ---------- the looks (plan section 5) ----------
def _path(out_dir, n, ext="json"):
    return os.path.join(out_dir or RESULTS, "plan25_look%d.%s" % (n, ext))


def stored(n, out_dir=None):
    return frozen_record(_path(out_dir, n))


def look(c, n, today=None, out_dir=None, root=ROOT, backstop=False, now=None):
    """The look at n counted market days, once. (result or None, message)."""
    today = today or datetime.now(timezone.utc).date()
    have, problem = stored(n, out_dir)
    if problem:
        return None, problem
    if have:
        return have, "already stored"
    bad = identity_problems(out_dir, root, now)
    if bad:
        return None, "PLAN25 looks stopped: %s; needs the user's amendment (plan section 8)" % ", ".join(bad)
    prior = None
    if n == LOOKS[-1]:
        prior, problem = stored(LOOKS[0], out_dir)
        if problem:
            return None, problem
        if prior is None and not backstop:
            return None, "not due"
    rows, res = first_rows(c), results(c)
    use, left = counted(rows, res, today)
    if not backstop:
        if len(use) < n:
            return None, "not due"
        use = use[:n]
    vals, info = day_values(bets(rows), res, use)
    rec = dict(plan=PLAN, look=n, backstop=backstop, stored=datetime.now(timezone.utc).isoformat(), today=str(today),
               days=len(use), days_used=[str(d) for d in use], left_out=left, arms={})
    for a in ARMS:
        rec["arms"][a] = summary(vals[a], info[a])
    rec["arms"]["B-A"] = summary([b - x for b, x in zip(vals["B"], vals["A"])],
                                 dict(bets=0, won=0, staked=0.0, bet_days=0, left_out=0, total_fine_fee=0.0))
    verdicts = {}
    if n == LOOKS[0] and not backstop:
        for a in TESTED:
            m = rec["arms"][a]["mean"]
            verdicts[a] = "continues to the final look" if (m is not None and m > 0) else "no edge shown (stopped at the futility look)"
    else:
        running = {a for a in TESTED if not (prior and "stopped" in prior.get("verdicts", {}).get(a, ""))}
        passes = holm({a: (rec["arms"][a]["p"] if a in running else 1.0) for a in TESTED})   # section 4: a stopped arm takes p = 1
        for a in TESTED:
            if a not in running:
                verdicts[a] = prior["verdicts"][a]
            elif passes[a] and rec["arms"][a]["bet_days"] >= MIN_BET_DAYS and rec["arms"][a]["mean"] > 0:
                verdicts[a] = "edge shown on new markets"
            else:
                verdicts[a] = "no edge shown"
    rec["verdicts"] = verdicts
    _write(_path(out_dir, n, "md"), markdown(rec))
    _write(_path(out_dir, n), json.dumps(rec, indent=1, sort_keys=True))
    for p in (_path(out_dir, n), _path(out_dir, n, "md")):
        err = keep_offsite(p)
        if err:
            print(err)
    return rec, "stored"


def _line(a, s):
    if s["mean"] is None:
        return "- %s: no counted days." % a
    return ("- %s (%s): %d bets, %d won, total %+.2f, mean %+.3f a day +/- %.3f (t %s, one-sided p %s), worst fall %+.2f%s"
            % (a, NAMES.get(a, "B minus A"), s["bets"], s["won"], s["total"], s["mean"], s["se"] or 0,
               s["t"], "n/a" if s["p"] is None else "%.4f" % s["p"], s["worst_fall"],
               (", bootstrap 95%% %+.3f to %+.3f" % tuple(s["boot95"])) if "boot95" in s else "")
            + ("; the bootstrap standard error is more than 20% larger than the t test's (weather systems last several days)"
               if s.get("boot_se_wider") else "")
            + ("; %d markets left out; total with Kalshi's finer fee rounding %+.2f" % (s["left_out"], s["total_fine_fee"])
               if a in ARMS else ""))


def markdown(rec):
    out = ["# PLAN25 look at %d market days%s" % (rec["look"], " (backstop)" if rec.get("backstop") else ""), "",
           "Research and paper only (research/PLAN25.md). Stored %s; %d counted market days (%s to %s)."
           % (rec["stored"][:16], rec["days"], rec["days_used"][0] if rec["days_used"] else "-",
              rec["days_used"][-1] if rec["days_used"] else "-"), ""]
    out += ["- **%s (%s): %s.**" % (a, NAMES[a], v) for a, v in sorted(rec["verdicts"].items())]
    out += [""] + [_line(a, rec["arms"][a]) for a in ("A", "B", "C", "B-A")]
    out += ["", "Left out (scalar, void or no result after 7 days): %d markets." % len(rec["left_out"])]
    return "\n".join(out) + "\n"


# ---------- status and the settle job ----------
def status(c, today=None, out_dir=None, root=ROOT, now=None):
    """Running numbers, descriptive only (section 6)."""
    today = today or datetime.now(timezone.utc).date()
    rows, res = first_rows(c), results(c)
    use, _ = counted(rows, res, today)
    vals, info = day_values(bets(rows), res, use)
    arms = {a: dict(bets=info[a]["bets"], won=info[a]["won"], total=round(sum(vals[a]), 2),
                    mean_per_day=round(sum(vals[a]) / len(use), 3) if use else None) for a in ARMS}
    done = [n for n in LOOKS if stored(n, out_dir)[0]]
    nxt = next((n for n in LOOKS if n not in done), None)
    bad = identity_problems(out_dir, root, now)
    st = dict(plan=PLAN, updated=datetime.now(timezone.utc).isoformat(), market_days=len(use),
              next_look=nxt, arms=arms, code_changed=bad)
    try:
        _write(os.path.join(out_dir or RESULTS, STATUS), json.dumps(st, indent=1, sort_keys=True))
    except OSError:
        pass
    msg = ("PLAN25 (paper, $1 bets, research only): %d market days counted; %s; %s%s"
           % (len(use), "; ".join("%s %s %d bets, %d won, %+.2f" % (a, NAMES[a], arms[a]["bets"], arms[a]["won"], arms[a]["total"])
                                  for a in ARMS),
              ("next look at %d market days" % nxt) if nxt else "the final look is stored",
              ("; CODE CHANGED: " + ", ".join(bad)) if bad else ""))
    print(msg)
    return msg


def auto(db=None, today=None, out_dir=None, root=ROOT, now=None):
    _, problem = ensure_identity(out_dir, root, now)
    if problem:
        print("PLAN25: " + problem)
    c = P7.connect_ro(db or P7.default_db())
    try:
        today = today or datetime.now(timezone.utc).date()
        status(c, today, out_dir, root, now)
        for n in LOOKS:
            if stored(LOOKS[-1], out_dir)[0]:
                break
            have, problem = stored(n, out_dir)
            if problem:
                print(problem)
                break
            if have:
                continue
            res, msg = look(c, n, today, out_dir, root, now=now)
            if res is None and msg == "not due" and today >= BACKSTOP_LOOK:
                res, msg = look(c, LOOKS[-1], today, out_dir, root, backstop=True, now=now)
            if res is None:
                if msg != "not due":
                    print(msg)
                break
            print("PLAN25 look at %d days stored: %s" % (res["look"], "; ".join("%s %s" % kv for kv in sorted(res["verdicts"].items()))))
            if res["look"] == LOOKS[-1]:
                break
    finally:
        c.close()


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    cmd = a[0] if a else "status"
    try:
        if cmd == "auto":
            auto()
        elif cmd == "status":
            c = P7.connect_ro(P7.default_db())
            try:
                status(c)
            finally:
                c.close()
        else:
            print(__doc__)
            return 2
    except (Exception, SystemExit) as ex:   # research only: never fail the settle job
        print("PLAN25: %s" % str(ex)[:300])
    return 0


if __name__ == "__main__":
    sys.exit(main())
