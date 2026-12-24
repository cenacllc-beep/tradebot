"""PLAN32 (research/PLAN32.md): the same bets on both venues. Every 2-degree daily-high bracket the evening scan quotes
on Kalshi in seven cities, paired with Polymarket's identical bracket priced right after the scan; three selections
(N neutral, K Kalshi-picked, P Polymarket-picked), 5 contracts a leg, price compared, results described.

Research and paper only: never part of the gate, never connected to live.py, never places, changes or cancels an order,
no account, no key. Network: GETs only, to gamma-api.polymarket.com and Kalshi's public market data (results),
User-Agent tradebot-paper-research/1.0. Read-only on paper.db. Writes research/data/plan32/ and research/results/plan32*.

    python research/plan32.py snap      evening scan, after backup.py postscan: Polymarket quotes (90-second limit)
    python research/plan32.py auto      settle job: results, status, the week readings, the look
    python research/plan32.py status    running numbers (descriptive only)
    python research/plan32.py freeze    store the identity record once, by hand at the deploy (nothing else creates it)"""
import glob, json, math, os, re, shutil, sys, time
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan7 as P7     # noqa: E402
import plan31 as Q     # noqa: E402  (get, parse_slug, fnum, result_of, TZ, file helpers)

PLAN = "research/PLAN32.md"
FROZEN = (PLAN, "research/plan32.py", "research/plan31.py", "research/plan7.py", "core.py")
FIRST_DAY = date(2026, 12, 25)
WEEK = (date(2026, 12, 25), date(2026, 12, 31))
WEEK_BY = date(2027, 1, 7)
FREEZE_BY = datetime(2026, 12, 25, 0, 50, tzinfo=timezone.utc).timestamp()
LAST_DAY = date(2027, 5, 31)
BACKSTOP_LOOK = date(2027, 6, 8)
LOOK_DAYS, MIN_PAIRS, ALPHA = 60, 100, 0.05
READY_AFTER = 7
MATCH_WINDOW = 90 * 60
SNAP_LIMIT = 90
FAV_LO, FAV_HI = 0.85, 0.97
N_CONTRACTS = 5
DOCS_RATE, KALSHI_RATE = 0.05, 0.07
SAVING_MIN, DAYS_MIN, MAX_AGAINST = 0.005, 5, 1
QUICK = 15 * 60
BOOT_BLOCK, BOOT_DRAWS, BOOT_SEED = 3, 50000, 32
CITIES = {"KXHIGHNY": "nyc", "KXHIGHCHI": "chicago", "KXHIGHMIA": "miami", "KXHIGHDEN": "denver",
          "KXHIGHLAX": "los-angeles", "KXHIGHTSEA": "seattle", "KXHIGHTHOU": "houston"}
SAME_STATION = ("miami", "denver", "los-angeles", "seattle", "houston")
KTICK = re.compile(r"^(KXHIGH[A-Z]+)-(\d{2}[A-Z]{3}\d{2})-B(-?\d+)\.5$")
PTITLE = re.compile("^\\s*(-?\\d+)\\s*\u00b0F to (-?\\d+)\\s*\u00b0F\\s*$")
MONTH = {m: i + 1 for i, m in enumerate(("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"))}
BANDS = ((0.85, 0.895, "85-89c"), (0.895, 0.935, "90-93c"), (0.935, 0.975, "94-97c"))
DATA = os.path.join(HERE, "data", "plan32")
RESULTS = os.path.join(HERE, "results")
IDENTITY, AMEND, STATUS = "plan32_identity.json", "plan32_amendments.json", "plan32_status.json"
PRES_FILE = os.path.join("plan32", "results.json")
KRES_FILE = os.path.join("plan32", "kalshi_results.json")
WEEK_FILE, WRES_FILE, LOOK_FILE = "plan32_week", "plan32_week_results", "plan32_look60"


# ---------- files (off-folder place: .../plan32/<folder>/<file>) ----------
def offsite_path(path):
    base = os.environ.get("TRADEBOT_OFFSITE_BACKUPS") or os.path.join(os.path.expanduser("~"), "Documents", "tradebot_backups")
    return os.path.join(base, "plan32", os.path.basename(os.path.dirname(path)), os.path.basename(path))


def keep_offsite(path, grow=False):
    saved = offsite_path(path)
    try:
        if os.path.exists(saved) and not (grow and os.path.getsize(path) > os.path.getsize(saved)):
            return None
        os.makedirs(os.path.dirname(saved), exist_ok=True)
        shutil.copy2(path, saved)
    except OSError as ex:
        return "PLAN32: off-folder copy of %s failed (%s)" % (os.path.basename(path), ascii(ex))
    return None


def frozen_record(path):
    got, problem = Q._read(path)
    if problem or got is not None:
        return got, (problem.replace("PLAN31", "PLAN32") if problem else None)
    got, problem = Q._read(offsite_path(path))
    if problem or got is None:
        return None, (problem.replace("PLAN31", "PLAN32") if problem else None)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        shutil.copy2(offsite_path(path), path)
    except OSError:
        pass
    return got, None


def store_once(out_dir, name, rec, md=None):
    path = os.path.join(out_dir or RESULTS, name + ".json")
    paths = [path]
    if md is not None:
        Q._write(os.path.join(out_dir or RESULTS, name + ".md"), md)
        paths.append(os.path.join(out_dir or RESULTS, name + ".md"))
    Q._write(path, json.dumps(rec, indent=1, sort_keys=True, default=str))
    for p_ in paths:
        err = keep_offsite(p_)
        if err:
            print(err)


def identity_now(root=ROOT):
    return {f: Q.file_hash(f, root) for f in FROZEN}


def ensure_identity(out_dir=None, root=ROOT, now=None, create=False):
    """(record, problem). Only `freeze` (create=True) stores it: once, before FREEZE_BY, copied off the folder."""
    path = os.path.join(out_dir or RESULTS, IDENTITY)
    rec, problem = frozen_record(path)
    if problem:
        return None, problem
    if rec is None and not create:
        return None, "PLAN32: no identity record yet (run `plan32.py freeze` once at the deploy); the readings wait"
    if rec is None:
        now = time.time() if now is None else now
        if now >= FREEZE_BY:
            return None, "PLAN32: no identity record, and the freeze deadline has passed; the looks wait for the user's amendment"
        ids = identity_now(root)
        if any(v is None for v in ids.values()):
            return None, "PLAN32: a frozen file could not be read; no identity record"
        rec = dict(plan=PLAN, identity=ids, stored=datetime.fromtimestamp(now, timezone.utc).isoformat(), stored_ts=now)
        Q._write(path, json.dumps(rec, indent=1, sort_keys=True))
    err = keep_offsite(path)
    if err:
        print(err)
    return rec, None


def identity_problems(out_dir=None, root=ROOT):
    rec, problem = ensure_identity(out_dir, root)
    if problem:
        return [problem]
    if not rec or not isinstance(rec.get("identity"), dict):
        return ["identity record damaged"]
    a = Q._read(os.path.join(out_dir or RESULTS, AMEND))[0]
    ok = {(x.get("name"), x.get("sha256")) for x in a.get("amendments", []) if isinstance(x, dict)} if isinstance(a, dict) else set()
    return sorted(k for k, v in identity_now(root).items() if (v is None or v != rec["identity"].get(k)) and (k, v) not in ok)


# ---------- Polymarket snapshot ----------
MONTH_NAME = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
              "november", "december")


def events_quick(limit=SNAP_LIMIT, now=None):
    """The seven cities' daily-high events for the next three dates, asked for by slug (two tries each); paging through
    tags weather and temperature only if none came back. Stops at the time limit, keeping what was read."""
    t0, seen = time.time(), {}
    d0 = datetime.fromtimestamp(time.time() if now is None else now, timezone.utc).date()
    for city in sorted(set(CITIES.values())):
        for k in range(3):
            d = d0 + timedelta(days=k)
            if time.time() - t0 > limit:
                print("PLAN32 snap: time limit reached; recording what was read")
                return list(seen.values())
            slug = "highest-temperature-in-%s-on-%s-%d-%d" % (city, MONTH_NAME[d.month - 1], d.day, d.year)
            try:
                j = Q.get("/events", {"slug": slug}, tries=2)
            except Exception:
                continue
            for e in j or []:
                if e.get("slug") == slug:
                    seen[slug] = e
    if seen:
        return list(seen.values())
    for tag in ("weather", "temperature"):
        for page in range(Q.MAX_PAGES):
            if time.time() - t0 > limit:
                print("PLAN32 snap: time limit reached; recording what was read")
                return list(seen.values())
            j = Q.get("/events", {"tag_slug": tag, "closed": "false", "limit": 100, "offset": 100 * page}, tries=2)
            if not j:
                break
            for e in j:
                if Q.parse_slug(e.get("slug")):
                    seen[e["slug"]] = e
            if len(j) < 100:
                break
    return list(seen.values())


def snap_rows(events, now):
    """Quotes of every bracket of the seven cities' daily-high events whose local day has not begun."""
    from zoneinfo import ZoneInfo
    rows, cities = [], set(CITIES.values())
    for e in events:
        p = Q.parse_slug(e.get("slug"))
        if not p or p[0] != "highest" or p[1] not in cities:
            continue
        _, city, d = p
        local0 = datetime(d.year, d.month, d.day, tzinfo=ZoneInfo(Q.TZ[city])).timestamp()
        if now >= local0:
            continue
        for m in e.get("markets") or []:
            if m.get("id") in (None, ""):
                continue
            fs = m.get("feeSchedule") if isinstance(m.get("feeSchedule"), dict) else {}
            rows.append(dict(ts=now, slug=e["slug"], city=city, day=str(d), local0=local0, id=str(m.get("id")),
                             title=m.get("groupItemTitle"), bid=Q.fnum(m.get("bestBid")), ask=Q.fnum(m.get("bestAsk")),
                             liq=Q.fnum(m.get("liquidityNum")), fees=m.get("feesEnabled"), rate=Q.fnum(fs.get("rate")),
                             exp=Q.fnum(fs.get("exponent")), closed=bool(m.get("closed"))))
    return rows


def snap(now=None, data=None, out_dir=None, root=ROOT):
    now = time.time() if now is None else now
    data = data or DATA
    try:
        events = events_quick(now=now)
    except Exception as ex:
        print("PLAN32 snap: could not read Polymarket (%s); nothing recorded" % type(ex).__name__)
        return 0
    rows = snap_rows(events, now)
    if rows:
        path = os.path.join(data, "quotes_%s.jsonl" % datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d"))
        os.makedirs(data, exist_ok=True)
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, sort_keys=True) + "\n")
    for path in glob.glob(os.path.join(data, "quotes_*.jsonl")):
        err = keep_offsite(path, grow=True)
        if err:
            print(err)
    print("PLAN32 snap (paper, same bets on Polymarket, read-only): %d bracket quotes for the seven cities recorded" % len(rows))
    return len(rows)


def all_quotes(data=None):
    data = data or DATA
    for saved in glob.glob(os.path.join(os.path.dirname(offsite_path(os.path.join(data, "x"))), "quotes_*.jsonl")):
        local = os.path.join(data, os.path.basename(saved))
        try:
            if not os.path.exists(local) or os.path.getsize(local) < os.path.getsize(saved):
                os.makedirs(data, exist_ok=True)
                shutil.copy2(saved, local)
                print("PLAN32: restored %s from the off-folder copy" % os.path.basename(local))
        except OSError as ex:
            print("PLAN32: could not restore %s (%s)" % (os.path.basename(local), ascii(ex)))
    out = []
    for path in sorted(glob.glob(os.path.join(data, "quotes_*.jsonl"))):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return out


# ---------- the Kalshi side and pairs ----------
def kalshi_key(ticker):
    m = KTICK.match(ticker or "")
    if not m or m.group(1) not in CITIES:
        return None
    s = m.group(2)
    try:
        d = date(2000 + int(s[:2]), MONTH[s[2:5]], int(s[5:]))
    except (KeyError, ValueError):
        return None
    return CITIES[m.group(1)], d, int(m.group(3))


def poly_key(q):
    m = PTITLE.match(q.get("title") or "")
    if not m or int(m.group(2)) != int(m.group(1)) + 1:
        return None
    try:
        return q["city"], date.fromisoformat(q["day"]), int(m.group(1))
    except (KeyError, TypeError, ValueError):
        return None


def kalshi_rows(c):
    """Per 2-degree bracket of the seven cities: the first valid evening-scan quote before its day began."""
    q = ("select d.ticker, d.ts, d.bid, d.ask from decisions d join scans s on s.scan_id = d.scan_id"
         " where s.kind = 'scan' and d.ticker like 'KXHIGH%-B%' and d.day_start_ts is not null and d.ts < d.day_start_ts"
         " and d.bid > 0 and d.ask > d.bid and d.ask < 1 order by d.ts, d.rowid")
    seen, out = set(), []
    for t, ts, bid, ask in c.execute(q):
        k = kalshi_key(t)
        if t in seen or not k or not (FIRST_DAY <= k[1] <= LAST_DAY):
            continue
        seen.add(t)
        out.append(dict(ticker=t, day=k[1], city=k[0], key=k, ts=float(ts), bid=float(bid), ask=float(ask)))
    return out


def fav(yes_ask, no_ask):
    s = [(x, p) for x, p in (("yes", yes_ask), ("no", no_ask)) if FAV_LO - 1e-9 <= p <= FAV_HI + 1e-9]
    return s[0][0] if len(s) == 1 else None


def kalshi_fee_each(p, fine=False):
    import core
    if fine:
        return KALSHI_RATE * p * (1 - p)
    return core.fee(p, N_CONTRACTS) / N_CONTRACTS


def poly_fee_each(p, q=None):
    if q is None:
        rate, exp = DOCS_RATE, 1.0
    else:
        rate = 0.0 if q.get("fees") is False else (DOCS_RATE if q.get("rate") is None else q["rate"])
        exp = 1.0 if q.get("exp") is None else q["exp"]
    return math.ceil(rate * N_CONTRACTS * (p * (1 - p)) ** exp * 10000 - 1e-9) / 10000 / N_CONTRACTS


def pairs(kr, quotes):
    """Every Kalshi bracket with a Polymarket twin quoted in time: (pairs, unmatched with reasons)."""
    by = {}
    for q in sorted(quotes, key=lambda r: (r.get("ts", 0), r.get("id", ""))):
        k = poly_key(q)
        if k:
            by.setdefault(k, []).append(q)
    out, unmatched = [], []
    for r in kr:
        cand = by.get(r["key"])
        if not cand:
            unmatched.append(dict(ticker=r["ticker"], city=r["city"], why="no identical Polymarket bracket recorded"))
            continue
        timely = [x for x in cand if r["ts"] <= x["ts"] <= r["ts"] + MATCH_WINDOW and x["ts"] < x["local0"]]
        q = next((x for x in timely if not x.get("closed") and x.get("bid") is not None and x.get("ask") is not None
                  and 0 < x["bid"] < x["ask"] < 1), None)
        if q is None:
            unmatched.append(dict(ticker=r["ticker"], city=r["city"], why=("no buyable Polymarket price" if timely
                                                                           else "no Polymarket quote within 90 minutes after Kalshi's")))
            continue
        out.append(dict(ticker=r["ticker"], id=q["id"], slug=q["slug"], city=r["city"], day=r["day"],
                        k_bid=r["bid"], k_ask=r["ask"], p_bid=q["bid"], p_ask=q["ask"], q=q,
                        lag=round(q["ts"] - r["ts"], 1), spread=round(q["ask"] - q["bid"], 6), liq=q.get("liq")))
    return out, unmatched


def select(pl, which):
    """Bets of selection N, K or P (section 3), with both legs' prices and costs per contract at 5 contracts."""
    out = []
    for x in pl:
        if which == "N":
            m = ((x["k_bid"] + x["k_ask"]) / 2 + (x["p_bid"] + x["p_ask"]) / 2) / 2
            side = fav(m, 1 - m)
        elif which == "K":
            side = fav(x["k_ask"], round(1 - x["k_bid"], 6))
        else:
            side = fav(x["p_ask"], round(1 - x["p_bid"], 6))
        if not side:
            continue
        kp = x["k_ask"] if side == "yes" else round(1 - x["k_bid"], 6)
        pp = x["p_ask"] if side == "yes" else round(1 - x["p_bid"], 6)
        out.append(dict({k: v for k, v in x.items() if k != "q"}, side=side, k_price=kp, p_price=pp,
                        k_cost=round(kp + kalshi_fee_each(kp), 6), k_cost_fine=round(kp + kalshi_fee_each(kp, True), 6),
                        p_cost=round(pp + poly_fee_each(pp), 6), p_cost_own=round(pp + poly_fee_each(pp, x["q"]), 6)))
    return out


def ret(cost, won):
    return round(1.0 / cost - 1.0, 6) if won else -1.0


# ---------- results ----------
def load(out_dir, name):
    got, problem = frozen_record(os.path.join(out_dir or RESULTS, name))
    return ({}, problem) if problem else ((got if isinstance(got, dict) else {}), None)


def kalshi_result(m):
    r = str(m.get("result") or "").lower()
    if r in ("yes", "no"):
        return r
    if r in ("scalar", "void"):
        return "other"
    return None


def settle(bets, today, out_dir=None, sleep=0.2):
    """Results of the selected pairs whose day has passed: Kalshi (GET /markets/<ticker>) and Polymarket (gamma)."""
    kres, kp = load(out_dir, KRES_FILE)
    pres, pp = load(out_dir, PRES_FILE)
    for p in (kp, pp):
        if p:
            print(p + " (no results recorded)")
    added = [0, 0]
    due = [b for b in bets if today - timedelta(days=14) <= b["day"] < today]
    if not kp:
        import kalshi
        fails = 0
        for t in sorted({b["ticker"] for b in due if b["ticker"] not in kres}):
            try:
                r = kalshi_result(kalshi.get(t))
                fails = 0
            except Exception as ex:
                fails += 1
                print("PLAN32 settle: could not read Kalshi %s (%s)" % (t, type(ex).__name__))
                if fails >= 3:
                    print("PLAN32 settle: 3 failures in a row; the rest waits for the next run")
                    break
                continue
            if r:
                kres[t] = r
                added[0] += 1
            time.sleep(sleep)
    if not pp:
        want = {}
        for b in due:
            if b["id"] not in pres:
                want.setdefault(b["slug"], set()).add(b["id"])
        fails = 0
        for slug, ids in sorted(want.items()):
            try:
                j = Q.get("/events", {"slug": slug}, tries=2)
                fails = 0
            except Exception as ex:
                fails += 1
                print("PLAN32 settle: could not read %s (%s)" % (slug, type(ex).__name__))
                if fails >= 3:
                    print("PLAN32 settle: 3 failures in a row; the rest waits for the next run")
                    break
                continue
            for e in j or []:
                for m in e.get("markets") or []:
                    mid, r = str(m.get("id")), Q.result_of(m)
                    if mid in ids and r and mid not in pres:
                        pres[mid] = r
                        added[1] += 1
            time.sleep(sleep)
    for name, res, n in ((KRES_FILE, kres, added[0]), (PRES_FILE, pres, added[1])):
        if n:
            path = os.path.join(out_dir or RESULTS, name)
            Q._write(path, json.dumps(res, indent=1, sort_keys=True))
            err = keep_offsite(path, grow=True)
            if err:
                print(err)
    return kres, pres, added


# ---------- readings ----------
def price_summary(bl, cost_k="k_cost"):
    n = len(bl)
    if not n:
        return dict(pairs=0)
    sav = [x[cost_k] - x["p_cost"] for x in bl]
    by_day = {}
    for x, s in zip(bl, sav):
        by_day.setdefault(x["day"], []).append(s)
    days = [sum(v) / len(v) for _, v in sorted(by_day.items())]
    return dict(pairs=n, days=len(days), mean_saving_c=round(100 * sum(sav) / n, 3),
                price_part_c=round(100 * sum(x["k_price"] - x["p_price"] for x in bl) / n, 3),
                fee_part_c=round(100 * sum((x[cost_k] - x["k_price"]) - (x["p_cost"] - x["p_price"]) for x in bl) / n, 3),
                saving_own_fee_c=round(100 * sum(x[cost_k] - x["p_cost_own"] for x in bl) / n, 3),
                days_positive=sum(1 for v in days if v > 0), days_negative=sum(1 for v in days if v < 0),
                day_means_c=[round(100 * v, 3) for v in days], day_interval95_c=day_interval(days),
                k_mean_price=round(sum(x["k_price"] for x in bl) / n, 4), p_mean_price=round(sum(x["p_price"] for x in bl) / n, 4))


def day_interval(days):
    """Descriptive 95% interval of the mean day saving, in cents (not a test)."""
    if len(days) < 2:
        return None
    m, se = P7.mean_se(days)
    if not se:
        return [round(100 * m, 3), round(100 * m, 3)]
    tq = 2.0
    while P7.t_upper(tq, len(days) - 1) > 0.025:
        tq += 0.01
    return [round(100 * (m - tq * se), 3), round(100 * (m + tq * se), 3)]


def verdict(s_round, s_fine):
    def side(s, sign):
        with_ = s["days_positive"] if sign > 0 else s["days_negative"]
        against = s["days_negative"] if sign > 0 else s["days_positive"]
        return bool(s.get("pairs") and s["days"] >= DAYS_MIN and sign * s["mean_saving_c"] > 100 * SAVING_MIN
                    and with_ >= DAYS_MIN and against <= MAX_AGAINST)
    if side(s_round, 1) and side(s_fine, 1):
        return "Polymarket was cheaper for the same bets"
    if side(s_round, -1) and side(s_fine, -1):
        return "Kalshi was cheaper for the same bets"
    return "No clear price difference for the same bets"


def match_rate(kr, pl):
    """Kalshi favorites (exactly one side asking 85-97c on Kalshi) with a buyable Polymarket twin."""
    paired = {x["ticker"] for x in pl}
    rows = []
    for r in kr:
        s = fav(r["ask"], round(1 - r["bid"], 6))
        if s:
            rows.append((r, s, r["ask"] if s == "yes" else round(1 - r["bid"], 6), r["ticker"] in paired))
    rate = lambda sub: dict(favorites=len(sub), paired=sum(1 for x in sub if x[3]))
    return dict(all=rate(rows), by_city={c: rate([x for x in rows if x[0]["city"] == c]) for c in sorted({x[0]["city"] for x in rows})},
                by_side={s: rate([x for x in rows if x[1] == s]) for s in ("yes", "no")},
                by_band={n: rate([x for x in rows if lo <= x[2] < hi]) for lo, hi, n in BANDS})


def _same(bl):
    return [x for x in bl if x["city"] in SAME_STATION]


def week_price(kr, quotes, today, out_dir=None, root=ROOT):
    path = os.path.join(out_dir or RESULTS, WEEK_FILE + ".json")
    have, problem = frozen_record(path)
    if problem:
        return None, problem
    if have:
        return have, "already stored"
    if today <= WEEK[1]:
        return None, "not due"
    bad = identity_problems(out_dir, root)
    if bad:
        return None, "PLAN32 week reading stopped: %s; needs the user's amendment (plan section 9)" % ", ".join(bad)
    wk = [r for r in kr if WEEK[0] <= r["day"] <= WEEK[1]]
    pl, unmatched = pairs(wk, quotes)
    sel = {w: select(pl, w) for w in "NKP"}
    prim_r, prim_f = price_summary(_same(sel["N"])), price_summary(_same(sel["N"]), "k_cost_fine")
    mode = {}
    for r in wk:
        k = (r["city"], r["day"])
        mid = (r["bid"] + r["ask"]) / 2
        if k not in mode or mid > mode[k][0]:
            mode[k] = (mid, r["key"][2])
    pos = lambda x: ("below" if x["key_lo"] < mode[(x["city"], x["day"])][1] else
                     "above" if x["key_lo"] > mode[(x["city"], x["day"])][1] else "at")
    for x in sel["N"]:
        x["key_lo"] = int(re.match(r".*-B(-?\d+)\.5$", x["ticker"]).group(1))
    rec = dict(plan=PLAN, stored=datetime.now(timezone.utc).isoformat(), today=str(today), week=[str(WEEK[0]), str(WEEK[1])],
               verdict=verdict(prim_r, prim_f), primary=dict(rounded_kalshi_fee=prim_r, unrounded_kalshi_fee=prim_f),
               K_same_station=price_summary(_same(sel["K"])), P_same_station=price_summary(_same(sel["P"])),
               N_different_station=price_summary([x for x in sel["N"] if x["city"] not in SAME_STATION]),
               N_quick=price_summary([x for x in _same(sel["N"]) if x["lag"] <= QUICK]),
               by_city={c: price_summary([x for x in sel["N"] if x["city"] == c]) for c in sorted(set(CITIES.values()))},
               by_side={s: price_summary([x for x in _same(sel["N"]) if x["side"] == s]) for s in ("yes", "no")},
               by_position={w: price_summary([x for x in _same(sel["N"]) if pos(x) == w]) for w in ("below", "at", "above")},
               match_rate=match_rate(wk, pl), kalshi_brackets=len(wk), pairs=len(pl),
               unmatched_reasons={w: sum(1 for u in unmatched if u["why"] == w) for w in sorted({u["why"] for u in unmatched})},
               median_spread=(sorted(x["spread"] for x in pl)[len(pl) // 2] if pl else None),
               median_lag_min=(round(sorted(x["lag"] for x in pl)[len(pl) // 2] / 60.0, 1) if pl else None))
    store_once(out_dir, WEEK_FILE, rec, week_md(rec))
    return rec, "stored"


def _p(name, s):
    if not s.get("pairs"):
        return "- %s: no pairs" % name
    return ("- %s: %d pairs on %d days; saving with Polymarket %+.2fc a contract (price %+.2fc, fees %+.2fc; at the markets' "
            "own Polymarket fee %+.2fc); cheaper on Polymarket on %d days, on Kalshi on %d; average price Kalshi %.1fc, "
            "Polymarket %.1fc" % (name, s["pairs"], s["days"], s["mean_saving_c"], s["price_part_c"], s["fee_part_c"],
                                  s["saving_own_fee_c"], s["days_positive"], s["days_negative"], 100 * s["k_mean_price"],
                                  100 * s["p_mean_price"]))


def week_md(rec):
    mr = rec["match_rate"]["all"]
    out = ["# PLAN32: the same bets on Kalshi and Polymarket, prices (%s to %s)" % tuple(rec["week"]), "",
           "Paper only (research/PLAN32.md). Same city, date, 2-degree bracket and side, 5 contracts on each venue. Our "
           "real-money bets are Kalshi rain markets, which Polymarket does not list, so they have no twin.", "",
           "**Reading (neutral pairs, the five cities with the same station on both venues, cautious Polymarket fee, "
           "both Kalshi fee versions): %s.**" % rec["verdict"], "",
           _p("Primary (Kalshi fee rounded to the cent)", rec["primary"]["rounded_kalshi_fee"]),
           _p("Primary (Kalshi fee unrounded)", rec["primary"]["unrounded_kalshi_fee"]),
           "- day-level 95%% interval of the saving (descriptive): %s cents. This is a one-week description, not a test." % (
               rec["primary"]["rounded_kalshi_fee"].get("day_interval95_c"),),
           _p("Your literal same bets (picked by Kalshi's price)", rec["K_same_station"]),
           _p("Picked by Polymarket's price", rec["P_same_station"]),
           _p("New York and Chicago (different stations: different questions)", rec["N_different_station"]),
           _p("Pairs priced within 15 minutes", rec["N_quick"]),
           _p("Brackets below the most likely one (Kalshi's mids)", rec["by_position"]["below"]),
           _p("The most likely bracket", rec["by_position"]["at"]),
           _p("Brackets above the most likely one", rec["by_position"]["above"]),
           "Even at one station the venues measure differently (Kalshi: the official daily maximum; Polymarket: the highest "
           "hourly reading, never above it), so part of a price gap can be the measure, not the venue: if the saving changes "
           "sign between brackets below and above the most likely one, the measure explains it.", "",
           "Match rate: %d of %d Kalshi favorites had a buyable identical Polymarket bracket; unmatched reasons %s; "
           "median Polymarket spread %s, median %s minutes after Kalshi's quote." % (
               mr["paired"], mr["favorites"], json.dumps(rec["unmatched_reasons"]), rec["median_spread"], rec["median_lag_min"]),
           "", "By city:"] + [_p(c, s) for c, s in rec["by_city"].items()]
    out += ["", "Prices are the clean comparison (both legs face the same weather). Results follow in plan32_week_results.md. "
            "Polymarket's minimum order is 5 shares; opening an account is your decision, and real money there would need "
            "a new reviewed order path and your typed go-ahead."]
    return "\n".join(out) + "\n"


def scored(bl, kres, pres, today, last):
    days = {}
    for b in bl:
        if b["day"] <= last:
            days.setdefault(b["day"], []).append(b)
    use, done, left = [], [], []
    for d in sorted(days):
        ok = all(b["ticker"] in kres and b["id"] in pres for b in days[d])
        if not (ok or today >= d + timedelta(days=READY_AFTER)):
            break
        use.append(d)
        for b in days[d]:
            kr_, pr_ = kres.get(b["ticker"]), pres.get(b["id"])
            if kr_ in ("yes", "no") and pr_ in ("yes", "no"):
                done.append(dict(b, k_won=kr_ == b["side"], p_won=pr_ == b["side"]))
            else:
                left.append(dict(ticker=b["ticker"], kalshi=kr_ or "none", polymarket=pr_ or "none"))
    return use, done, left


def outcome_summary(done):
    n = len(done)
    if not n:
        return dict(pairs=0)
    kr = [ret(x["k_cost"], x["k_won"]) for x in done]
    pr = [ret(x["p_cost"], x["p_won"]) for x in done]
    return dict(pairs=n, k_won=sum(x["k_won"] for x in done), p_won=sum(x["p_won"] for x in done),
                ended_differently=sum(x["k_won"] != x["p_won"] for x in done),
                k_return_per_dollar=round(sum(kr) / n, 5), p_return_per_dollar=round(sum(pr) / n, 5),
                k_total=round(sum(kr), 4), p_total=round(sum(pr), 4))


def week_results(kr, quotes, kres, pres, today, out_dir=None, root=ROOT):
    path = os.path.join(out_dir or RESULTS, WRES_FILE + ".json")
    have, problem = frozen_record(path)
    if problem:
        return None, problem
    if have:
        return have, "already stored"
    if today <= WEEK[1]:
        return None, "not due"
    bad = identity_problems(out_dir, root)
    if bad:
        return None, "PLAN32 week results stopped: %s" % ", ".join(bad)
    wk = [r for r in kr if WEEK[0] <= r["day"] <= WEEK[1]]
    pl, _ = pairs(wk, quotes)
    rec = dict(plan=PLAN, stored=datetime.now(timezone.utc).isoformat(), today=str(today))
    for w in "NKP":
        bl = select(pl, w)
        use, done, left = scored(bl, kres, pres, today, WEEK[1])
        if today < WEEK_BY and len(use) < len({b["day"] for b in bl}):
            return None, "not due"
        rec[w] = dict(same_station=outcome_summary(_same(done)),
                      different_station=outcome_summary([x for x in done if x["city"] not in SAME_STATION]), left_out=left,
                      ended_differently=[dict(ticker=x["ticker"], side=x["side"], kalshi_won=x["k_won"], polymarket_won=x["p_won"])
                                         for x in done if x["k_won"] != x["p_won"]])
    md = ["# PLAN32: the same bets, results (%s to %s), descriptive" % (WEEK[0], WEEK[1]), "",
          "Seven days cannot show which venue makes money: a loss costs a whole stake on both.", ""]
    for w, name in (("N", "Neutral pairs"), ("K", "Your literal same bets (Kalshi-picked)"), ("P", "Polymarket-picked")):
        for part in ("same_station", "different_station"):
            s = rec[w][part]
            md.append("- %s, %s: %s" % (name, part.replace("_", " "), "no pairs" if not s.get("pairs") else
                      "%d pairs; won Kalshi %d, Polymarket %d; ended differently %d; return per $1 Kalshi %+.3f, Polymarket %+.3f"
                      % (s["pairs"], s["k_won"], s["p_won"], s["ended_differently"], s["k_return_per_dollar"], s["p_return_per_dollar"])))
    store_once(out_dir, WRES_FILE, rec, "\n".join(md) + "\n")
    return rec, "stored"


def look(kr, quotes, kres, pres, today, out_dir=None, root=ROOT):
    path = os.path.join(out_dir or RESULTS, LOOK_FILE + ".json")
    have, problem = frozen_record(path)
    if problem:
        return None, problem
    if have:
        return have, "already stored"
    pl, _ = pairs(kr, quotes)
    bl = _same(select(pl, "N"))
    use, done, left = scored(bl, kres, pres, today, LAST_DAY)
    days_with = sorted({x["day"] for x in done})
    backstop = today >= BACKSTOP_LOOK
    if len(days_with) < LOOK_DAYS and not backstop:
        return None, "not due"
    bad = identity_problems(out_dir, root)
    if bad:
        return None, "PLAN32 look stopped: %s; needs the user's amendment" % ", ".join(bad)
    if not backstop:
        keep = set(days_with[:LOOK_DAYS])
        done = [x for x in done if x["day"] in keep]
    by = {}
    for x in done:
        by.setdefault(x["day"], []).append(ret(x["p_cost"], x["p_won"]) - ret(x["k_cost"], x["k_won"]))
    vals = [sum(v) / len(v) for _, v in sorted(by.items())]
    m, se = P7.mean_se(vals)
    t = (m / se) if (m is not None and se) else None
    p = (2 * P7.t_upper(abs(t), len(vals) - 1)) if t is not None and len(vals) > 1 else None
    lo = hi = None
    if len(vals) >= 2 * BOOT_BLOCK:
        lo, hi = P7.boot_interval(P7.boot_means(vals, block=BOOT_BLOCK, n=BOOT_DRAWS, seed=BOOT_SEED))
    ok = len(done) >= MIN_PAIRS and p is not None and p <= ALPHA and lo is not None
    v = ("Polymarket did better on the same bets" if ok and m > 0 and lo > 0 else
         "Kalshi did better on the same bets" if ok and m < 0 and hi < 0 else "no clear difference")
    rec = dict(plan=PLAN, stored=datetime.now(timezone.utc).isoformat(), today=str(today), backstop=backstop, days=len(vals),
               outcomes=outcome_summary(done), price=price_summary(done), mean=m, se=se, t=t, p=p, boot95=[lo, hi], verdict=v)
    store_once(out_dir, LOOK_FILE, rec)
    return rec, "stored"


def status(kr, quotes, kres, pres, today, out_dir=None, root=ROOT):
    pl, unmatched = pairs(kr, quotes)
    n = _same(select(pl, "N"))
    s = price_summary(n)
    bad = identity_problems(out_dir, root)
    msg = ("PLAN32 (paper, the same Kalshi daily-high brackets on Polymarket, research only): %d pairs of %d Kalshi brackets; "
           "%d neutral favorites in same-station cities%s%s" % (
               len(pl), len(kr), len(n), ("; saving with Polymarket %+.2fc a contract (price %+.2fc, fees %+.2fc)"
                                          % (s["mean_saving_c"], s["price_part_c"], s["fee_part_c"])) if n else "",
               ("; CODE CHANGED: " + ", ".join(bad)) if bad else ""))
    try:
        Q._write(os.path.join(out_dir or RESULTS, STATUS), json.dumps(dict(updated=datetime.now(timezone.utc).isoformat(), message=msg), indent=1))
    except OSError:
        pass
    print(msg)
    return msg


def auto(db=None, today=None, out_dir=None, root=ROOT, data=None):
    today = today or datetime.now(timezone.utc).date()
    quotes = all_quotes(data)
    try:
        c = P7.connect_ro(db or P7.default_db())
        try:
            kr = kalshi_rows(c)
        finally:
            c.close()
    except Exception as ex:
        print("PLAN32: paper.db could not be read (%s); waits for the next run" % type(ex).__name__)
        return
    pl, _ = pairs(kr, quotes)
    bets = [b for w in "NKP" for b in select(pl, w)]
    kres, pres, added = settle(bets, today, out_dir)
    if any(added):
        print("PLAN32: %d Kalshi and %d Polymarket results recorded" % tuple(added))
    status(kr, quotes, kres, pres, today, out_dir, root)
    for fn, name, args in ((week_price, "one-week price reading", (kr, quotes, today)),
                           (week_results, "one-week results", (kr, quotes, kres, pres, today)),
                           (look, "paired look", (kr, quotes, kres, pres, today))):
        r, msg = fn(*args, out_dir=out_dir, root=root)
        if msg == "stored":
            print("PLAN32 %s stored%s" % (name, (": " + r["verdict"]) if r.get("verdict") else ""))
        elif r is None and msg != "not due":
            print(msg)


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    cmd = a[0] if a else "status"
    try:
        if cmd == "freeze":
            rec, problem = ensure_identity(create=True)
            print(problem or "PLAN32 identity record stored %s: %s" % (rec["stored"], json.dumps(rec["identity"], sort_keys=True)))
        elif cmd == "snap":
            snap()
        elif cmd == "auto":
            auto()
        elif cmd == "status":
            c = P7.connect_ro(P7.default_db())
            try:
                kr = kalshi_rows(c)
            finally:
                c.close()
            status(kr, all_quotes(), load(None, KRES_FILE)[0], load(None, PRES_FILE)[0], datetime.now(timezone.utc).date())
        else:
            print(__doc__)
            return 2
    except Exception as ex:   # research only: never break the scheduled job
        print("PLAN32 %s failed: %s: %s" % (cmd, type(ex).__name__, ascii(ex)))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
