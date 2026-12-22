"""PLAN30 (research/PLAN30.md): strong favorites (85-97c) on Kalshi's daily temperature markets, $1 paper bets, forward.

Research and paper only: never part of the gate, never connected to live.py, never places, changes or cancels an order,
no network call at all. Read-only on paper.db. Writes only research/results/plan30_*.json and .md.

    python research/plan30.py status    running numbers (descriptive only)
    python research/plan30.py auto      the settle job: identity record, status, and any look that is due
Python 3.8+, standard library only."""
import hashlib, json, math, os, shutil, sys
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan7 as P7   # noqa: E402  (pinned functions: market_day, mean_se, t_upper, boot_means, boot_interval, connect_ro)

PLAN = "research/PLAN30.md"
CODE = "research/plan30.py"
FIRST_DAY = date(2026, 12, 24)          # section 2: the first market day whose evening scan (Dec 23) runs after the freeze
FREEZE_BY = datetime(2026, 12, 24, 0, 50, tzinfo=timezone.utc).timestamp()   # the identity record is stored before this
LAST_DAY = date(2027, 5, 31)
BACKSTOP_LOOK = date(2027, 6, 8)
LOOKS = (40, 100)
READY_AFTER = 7
STRATEGY = "forecast_alpha.temp.v3"
FAV_LO, FAV_HI = 0.85, 0.97
ALPHA = 0.025
MIN_BET_DAYS, MIN_BETS = 60, 200
BOOT_BLOCK, BOOT_DRAWS, BOOT_SEED = 3, 50000, 30
BANDS = ((0.85, 0.895, "85-89c"), (0.895, 0.935, "90-93c"), (0.935, 0.975, "94-97c"))
RESULTS = os.path.join(HERE, "results")
IDENTITY = "plan30_identity.json"
AMEND = "plan30_amendments.json"
STATUS = "plan30_status.json"


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def _read(path):
    """(object or None, problem or None)."""
    if not os.path.exists(path):
        return None, None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f), None
    except (OSError, ValueError) as ex:
        return None, "PLAN30: %s is damaged (%s); the looks stop until the user decides" % (os.path.basename(path), type(ex).__name__)


def offsite_path(path):
    base = os.environ.get("TRADEBOT_OFFSITE_BACKUPS") or os.path.join(os.path.expanduser("~"), "Documents", "tradebot_backups")
    return os.path.join(base, "plan30", "results", os.path.basename(path))


def keep_offsite(path):
    """Copy a once-written record off the folder unless a copy is already there (never replaced)."""
    saved = offsite_path(path)
    if os.path.exists(saved):
        return None
    try:
        os.makedirs(os.path.dirname(saved), exist_ok=True)
        shutil.copy2(path, saved)
    except OSError as ex:
        return "PLAN30: off-folder copy of %s failed (%s)" % (os.path.basename(path), ex)
    return None


def frozen_record(path):
    """(object, problem): the local record, else its off-folder copy (restored locally)."""
    got, problem = _read(path)
    if problem or got is not None:
        return got, problem
    saved = offsite_path(path)
    got, problem = _read(saved)
    if problem or got is None:
        return None, problem
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        shutil.copy2(saved, path)
    except OSError:
        pass
    return got, None


def file_hash(rel, root=ROOT):
    try:
        with open(os.path.join(root, *rel.split("/")), encoding="utf-8") as f:
            return hashlib.sha256(f.read().replace("\r\n", "\n").encode("utf-8")).hexdigest()
    except (OSError, ValueError):
        return None


def identity_now(root=ROOT):
    return {f: file_hash(f, root) for f in (PLAN, CODE, "research/plan7.py", "core.py")}


def ensure_identity(out_dir=None, root=ROOT, now=None):
    """(record, problem): stored once before FREEZE_BY, copied off the folder, never re-created after."""
    path = os.path.join(out_dir or RESULTS, IDENTITY)
    rec, problem = frozen_record(path)
    if problem:
        return None, problem
    if rec is None:
        now = datetime.now(timezone.utc).timestamp() if now is None else now
        if now >= FREEZE_BY:
            return None, "PLAN30: no identity record, and the first counted scan has run; the looks wait for the user's amendment"
        ids = identity_now(root)
        if any(v is None for v in ids.values()):
            return None, "PLAN30: a frozen file could not be read; no identity record"
        rec = dict(plan=PLAN, identity=ids, stored=datetime.now(timezone.utc).isoformat())
        _write(path, json.dumps(rec, indent=1, sort_keys=True))
    err = keep_offsite(path)
    if err:
        print(err)
    return rec, None


def amended(out_dir=None):
    """{(file, sha256)} the user approved (research/results/plan30_amendments.json)."""
    a = _read(os.path.join(out_dir or RESULTS, AMEND))[0]
    a = a if isinstance(a, dict) else {}
    return {(x.get("name"), x.get("sha256")) for x in a.get("amendments", []) if isinstance(x, dict) and x.get("name") and x.get("sha256")}


def identity_problems(out_dir=None, root=ROOT, now=None):
    rec, problem = ensure_identity(out_dir, root, now)
    if problem:
        return [problem]
    if not rec or not isinstance(rec.get("identity"), dict):
        return ["identity record damaged"]
    ok = amended(out_dir)
    return sorted(k for k, v in identity_now(root).items() if (v is None or v != rec["identity"].get(k)) and (k, v) not in ok)


def fee(p, k):
    import core
    return core.fee(p, k)


def first_rows(c):
    """The first valid evening-scan quote per KXHIGH ticker with a v3 obs row, before its day began, market days
    FIRST_DAY..LAST_DAY (section 2)."""
    q = ("select d.ticker, d.ts, d.bid, d.ask from decisions d join scans s on s.scan_id = d.scan_id"
         " where s.kind = 'scan' and d.strategy_id = ? and d.ticker like 'KXHIGH%' and d.day_start_ts is not null"
         " and d.ts < d.day_start_ts and d.bid > 0 and d.ask > d.bid and d.ask < 1"
         " and d.ticker in (select ticker from obs where version = 'v3') order by d.ts, d.rowid")
    seen, out = set(), []
    for t, ts, bid, ask in c.execute(q, (STRATEGY,)):
        day = P7.market_day(t)
        if t in seen or day is None or day < FIRST_DAY or day > LAST_DAY:
            continue
        seen.add(t)
        out.append(dict(ticker=t, day=day, ts=float(ts), yes_ask=float(ask), no_ask=round(1.0 - float(bid), 6)))
    return out


def results(c):
    """market_results, else the v3 obs row's result."""
    out = {t: r for t, r in c.execute("select ticker, result from obs where version = 'v3' and ticker like 'KXHIGH%'"
                                      " and result is not null and result != ''")}
    out.update({t: r for t, r in c.execute("select ticker, result from market_results where ticker like 'KXHIGH%'")})
    return out


def bets(rows):
    """Arm T (section 3): exactly one side asking 85-97c, one contract at that ask."""
    out = []
    for r in rows:
        fav = [(s, p) for s, p in (("yes", r["yes_ask"]), ("no", r["no_ask"])) if FAV_LO - 1e-9 <= p <= FAV_HI + 1e-9]
        if len(fav) != 1:
            continue
        s, p = fav[0]
        out.append(dict(ticker=r["ticker"], day=r["day"], side=s, price=p, k=1, fee=fee(p, 1)))
    return out


def profit(b, result):
    return round(b["k"] * ((1.0 if result == b["side"] else 0.0) - b["price"]) - b["fee"], 6)


def counted(rows, res, today):
    """Counted market days in order (a ready prefix) and the left-out tickers."""
    days = {}
    for r in rows:
        days.setdefault(r["day"], []).append(r["ticker"])
    use, left = [], {}
    for d in sorted(days):
        settled = all(res.get(t) in ("yes", "no", "scalar", "void") for t in days[d])
        if not (settled or today >= d + timedelta(days=READY_AFTER)):
            break
        for t in days[d]:
            if res.get(t) not in ("yes", "no"):
                left[t] = res.get(t) or "no result after 7 days"
        use.append(d)
    return use, left


def day_values(bl, res, use):
    """Day values (the mean profit per contract of the day's bets; days without a bet are skipped) and totals."""
    use_set = set(use)
    per_day = {}
    info = dict(bets=0, won=0, total=0.0, price_sum=0.0, left_out=0, total_fine_fee=0.0)
    bands = {name: dict(bets=0, won=0, total=0.0, price_sum=0.0) for _, _, name in BANDS}
    cities = {}
    for b in bl:
        if b["day"] not in use_set:
            continue
        r = res.get(b["ticker"])
        if r not in ("yes", "no"):
            info["left_out"] += 1
            continue
        p = profit(b, r)
        won = r == b["side"]
        info["total_fine_fee"] += p + b["fee"] - math.ceil(0.07 * b["k"] * b["price"] * (1 - b["price"]) * 10000 - 1e-9) / 10000
        per_day.setdefault(b["day"], []).append(p)
        for d_ in [info] + [bands[n] for lo, hi, n in BANDS if lo <= b["price"] < hi]:
            d_["bets"] += 1
            d_["won"] += won
            d_["total"] += p
            d_["price_sum"] += b["price"]
        city = b["ticker"].split("-")[0]
        cs = cities.setdefault(city, dict(bets=0, won=0, total=0.0))
        cs["bets"] += 1
        cs["won"] += won
        cs["total"] += p
    vals = [round(sum(per_day[d]) / len(per_day[d]), 6) for d in use if d in per_day]
    for d_ in [info] + list(bands.values()) + list(cities.values()):
        d_["total"] = round(d_["total"], 2)
        if "price_sum" in d_:
            ps = d_.pop("price_sum")
            d_["avg_price"] = round(ps / d_["bets"], 4) if d_["bets"] else None
        d_["win_rate"] = round(d_["won"] / d_["bets"], 4) if d_["bets"] else None
    info["bet_days"] = len(vals)
    info["total_fine_fee"] = round(info["total_fine_fee"], 2)
    info["mean_per_bet"] = round(info["total"] / info["bets"], 5) if info["bets"] else None
    return vals, info, bands, cities


def summary(x):
    m, se = P7.mean_se(x)
    t = (m / se) if (m is not None and se) else None
    p = None
    if t is not None and len(x) > 1:
        p = P7.t_upper(t, len(x) - 1) if t >= 0 else 1.0 - P7.t_upper(-t, len(x) - 1)
    out = dict(days=len(x), mean=None if m is None else round(m, 5), se=None if se is None else round(se, 5),
               t=None if t is None else round(t, 3), p=p)
    if len(x) >= 2 * BOOT_BLOCK:
        ms = P7.boot_means(x, block=BOOT_BLOCK, n=BOOT_DRAWS, seed=BOOT_SEED)
        lo, hi = P7.boot_interval(ms)
        out["boot95"] = [round(lo, 5), round(hi, 5)]
        bm = sum(ms) / len(ms)
        out["boot_se"] = round((sum((v - bm) ** 2 for v in ms) / (len(ms) - 1)) ** 0.5, 5)
        out["boot_se_wider"] = bool(se and out["boot_se"] > 1.2 * se)
    if len(x) >= 2:
        y = sorted(x)[:-1]
        out["mean_without_best_day"] = round(sum(y) / len(y), 5)
    run = peak = low = 0.0
    for v in x:
        run += v
        peak = max(peak, run)
        low = min(low, run - peak)
    out["worst_fall"] = round(low, 4)
    return out


def _path(out_dir, n, ext="json"):
    return os.path.join(out_dir or RESULTS, "plan30_look%d.%s" % (n, ext))


def look(c, n, today, out_dir=None, root=ROOT, backstop=False):
    have, problem = frozen_record(_path(out_dir, n))
    if problem:
        return None, problem
    if have:
        return have, "already stored"
    bad = identity_problems(out_dir, root)
    if bad:
        return None, "PLAN30 looks stopped: %s; needs the user's amendment (plan section 6)" % ", ".join(bad)
    if n == LOOKS[-1]:
        prior, problem = frozen_record(_path(out_dir, LOOKS[0]))
        if problem:
            return None, problem
        if prior is None and not backstop:
            return None, "not due"
        if prior and "stopped" in prior.get("verdict", ""):
            return None, "stopped at the futility look"
    rows, res = first_rows(c), results(c)
    use, left = counted(rows, res, today)
    if not backstop:
        if len(use) < n:
            return None, "not due"
        use = use[:n]
    vals, info, bands, cities = day_values(bets(rows), res, use)
    s = summary(vals)
    if n == LOOKS[0] and not backstop:   # fewer than 2 days with a bet gives no mean: stopped, as "not above zero"
        verdict = "continues to the final look" if (s["mean"] is not None and s["mean"] > 0) else "no edge shown (stopped at the futility look)"
    else:
        ok = (info["bet_days"] >= MIN_BET_DAYS and info["bets"] >= MIN_BETS and s["p"] is not None and s["p"] <= ALPHA
              and "boot95" in s and s["boot95"][0] > 0 and s.get("mean_without_best_day", -1) > 0)
        verdict = "edge shown on new markets" if ok else "no edge shown"
    rec = dict(plan=PLAN, look=n, backstop=backstop, stored=datetime.now(timezone.utc).isoformat(), today=str(today),
               days=len(use), days_used=[str(d) for d in use], left_out=left, info=info, stats=s, bands=bands,
               cities=cities, verdict=verdict)
    _write(_path(out_dir, n, "md"), markdown(rec))
    _write(_path(out_dir, n), json.dumps(rec, indent=1, sort_keys=True))
    for p_ in (_path(out_dir, n), _path(out_dir, n, "md")):
        err = keep_offsite(p_)
        if err:
            print(err)
    return rec, "stored"


def markdown(rec):
    s, i = rec["stats"], rec["info"]
    out = ["# PLAN30 look at %d market days%s" % (rec["look"], " (backstop)" if rec["backstop"] else ""), "",
           "Research and paper only (research/PLAN30.md): strong favorites 85-97c on the daily temperature markets.", "",
           "**Verdict: %s.**" % rec["verdict"], "",
           "- %d bets on %d market days, %d won (average price %s), total %+.2f" % (
               i["bets"], i["bet_days"], i["won"], "-" if i.get("avg_price") is None else "%.1fc" % (100 * i["avg_price"]), i["total"]),
           "- mean day value %s a contract (SE %s, t %s, one-sided p %s), bootstrap 95%% %s, without the best day %s, worst fall %s" % (
               s["mean"], s["se"], s["t"], "n/a" if s["p"] is None else "%.4f" % s["p"], s.get("boot95"),
               s.get("mean_without_best_day"), s["worst_fall"]),
           "- per bet %s; total with Kalshi's finer fee rounding %+.2f; bootstrap SE %s%s" % (
               i.get("mean_per_bet"), i.get("total_fine_fee", 0.0), s.get("boot_se"),
               " (more than 20% larger than the t test's: weather systems last several days)" if s.get("boot_se_wider") else ""),
           "", "By price band (descriptive):"]
    fmt = lambda k, v: "- %s: %d bets, %d won (win rate %s, average price %s), %+.2f" % (   # noqa: E731
        k, v["bets"], v["won"], "-" if v.get("win_rate") is None else "%.1f%%" % (100 * v["win_rate"]),
        "-" if v.get("avg_price") is None else "%.1fc" % (100 * v["avg_price"]), v["total"])
    out += [fmt(k, v) for k, v in rec["bands"].items()]
    out += ["", "By city (descriptive):"] + [fmt(k, v) for k, v in sorted(rec["cities"].items())]
    out += ["", "Logged markets left out (scalar, void or no result after 7 days, bet or not): %d; bets left out: %d."
            % (len(rec["left_out"]), i["left_out"])]
    return "\n".join(out) + "\n"


def status(c, today, out_dir=None, root=ROOT):
    rows, res = first_rows(c), results(c)
    use, _ = counted(rows, res, today)
    vals, info, _, _ = day_values(bets(rows), res, use)
    done = [n for n in LOOKS if frozen_record(_path(out_dir, n))[0]]
    nxt = next((n for n in LOOKS if n not in done), None)
    bad = identity_problems(out_dir, root)
    st = dict(plan=PLAN, updated=datetime.now(timezone.utc).isoformat(), market_days=len(use), next_look=nxt,
              bets=info["bets"], won=info["won"], total=info["total"], code_changed=bad)
    try:
        _write(os.path.join(out_dir or RESULTS, STATUS), json.dumps(st, indent=1, sort_keys=True))
    except OSError:
        pass
    msg = ("PLAN30 (paper, temperature favorites 85-97c, research only): %d market days counted; %d bets, %d won, %+.2f; %s%s"
           % (len(use), info["bets"], info["won"], info["total"],
              ("next look at %d market days" % nxt) if nxt else "the final look is stored",
              ("; CODE CHANGED: " + ", ".join(bad)) if bad else ""))
    print(msg)
    return msg


def auto(db=None, today=None, out_dir=None, root=ROOT):
    _, problem = ensure_identity(out_dir, root)
    if problem:
        print(problem)
    c = P7.connect_ro(db or P7.default_db())
    try:
        today = today or datetime.now(timezone.utc).date()
        status(c, today, out_dir, root)
        for n in LOOKS:
            res, msg = look(c, n, today, out_dir, root)
            if res is None and msg == "not due" and today >= BACKSTOP_LOOK:
                res, msg = look(c, LOOKS[-1], today, out_dir, root, backstop=True)
            if res is None:
                if msg not in ("not due", "stopped at the futility look"):
                    print(msg)
                break
            if msg == "stored":
                print("PLAN30 look at %d days stored: %s" % (res["look"], res["verdict"]))
            if "stopped" in res.get("verdict", ""):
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
                status(c, datetime.now(timezone.utc).date())
            finally:
                c.close()
        else:
            print(__doc__)
            return 2
    except (Exception, SystemExit) as ex:   # research only: never fail the settle job
        print("PLAN30: %s" % str(ex)[:300])
    return 0


if __name__ == "__main__":
    sys.exit(main())
