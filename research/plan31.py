"""PLAN31 (research/PLAN31.md): strong favorites (85-97c) on Polymarket's daily temperature markets, paper, forward,
and a one-week comparison with our Kalshi favorites (PLAN30 arm T, PLAN25 arm C) over the same market days.

Research and paper only: never part of the gate, never connected to live.py, never places, changes or cancels an order,
no account, no key. Network: GETs to gamma-api.polymarket.com only (User-Agent tradebot-paper-research/1.0).
Read-only on paper.db. Writes research/data/plan31/quotes_*.jsonl and research/results/plan31*.

    python research/plan31.py snap      the hourly job: quotes of events whose window is open
    python research/plan31.py auto      the settle job: identity record, results, status, the week look, the looks
    python research/plan31.py status    running numbers (descriptive only)
Python 3.9+ (zoneinfo); standard library plus requests (already used by research/markets.py)."""
import glob, hashlib, json, math, os, re, shutil, sys, time
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan7 as P7   # noqa: E402  (pinned functions: mean_se, t_upper, boot_means, boot_interval, connect_ro, default_db)

PLAN = "research/PLAN31.md"
CODE = "research/plan31.py"
FROZEN = (PLAN, CODE, "research/plan25.py", "research/plan30.py", "research/plan7.py", "core.py")
GAMMA = "https://gamma-api.polymarket.com"
UA = {"User-Agent": "tradebot-paper-research/1.0"}
FIRST_DAY = date(2026, 12, 25)
WEEK = (date(2026, 12, 25), date(2026, 12, 31))
WEEK_BY = date(2027, 1, 7)               # the week look runs with what there is from this date
FREEZE_BY = datetime(2026, 12, 24, 5, 0, tzinfo=timezone.utc).timestamp()   # before the first Dec 25 window (Wellington)
LAST_DAY = date(2027, 5, 31)
BACKSTOP_LOOK = date(2027, 6, 8)
LOOKS = (40, 100)
READY_AFTER = 7
WIN_OPEN, WIN_CLOSE = 6 * 3600, 1 * 3600   # the window: from 6 h to 1 h before the day start
FAV_LO, FAV_HI = 0.85, 0.97
DOCS_RATE = 0.05                         # docs' Weather coefficient: the cautious check, and the default
MIN_PER_DAY = 5
ALPHA = 0.025
MIN_BET_DAYS, MIN_BETS = 60, 200
BOOT_BLOCK, BOOT_DRAWS, BOOT_SEED = 3, 50000, 31
BANDS = ((0.85, 0.895, "85-89c"), (0.895, 0.935, "90-93c"), (0.935, 0.975, "94-97c"))
MAX_PAGES = 30
DATA = os.path.join(HERE, "data", "plan31")
RESULTS = os.path.join(HERE, "results")
IDENTITY = "plan31_identity.json"
AMEND = "plan31_amendments.json"
STATUS = "plan31_status.json"
RES_FILE = os.path.join("plan31", "results.json")
WEEK_FILE = "plan31_week"
SLUG = re.compile(r"^(highest|lowest)-temperature-in-([a-z-]+)-on-([a-z]+)-(\d{1,2})-(\d{4})$")
MONTHS = {m: i + 1 for i, m in enumerate(("january", "february", "march", "april", "may", "june", "july", "august",
                                          "september", "october", "november", "december"))}
TZ = {"amsterdam": "Europe/Amsterdam", "ankara": "Europe/Istanbul", "atlanta": "America/New_York",
      "austin": "America/Chicago", "beijing": "Asia/Shanghai", "buenos-aires": "America/Argentina/Buenos_Aires",
      "busan": "Asia/Seoul", "cape-town": "Africa/Johannesburg", "chengdu": "Asia/Shanghai", "chicago": "America/Chicago",
      "chongqing": "Asia/Shanghai", "dallas": "America/Chicago", "denver": "America/Denver",
      "guangzhou": "Asia/Shanghai", "helsinki": "Europe/Helsinki", "hong-kong": "Asia/Hong_Kong",
      "houston": "America/Chicago", "istanbul": "Europe/Istanbul", "jeddah": "Asia/Riyadh", "jinan": "Asia/Shanghai",
      "karachi": "Asia/Karachi", "kuala-lumpur": "Asia/Kuala_Lumpur", "london": "Europe/London",
      "los-angeles": "America/Los_Angeles", "lucknow": "Asia/Kolkata", "madrid": "Europe/Madrid",
      "manila": "Asia/Manila", "mexico-city": "America/Mexico_City", "miami": "America/New_York",
      "milan": "Europe/Rome", "moscow": "Europe/Moscow", "munich": "Europe/Berlin", "nyc": "America/New_York",
      "panama-city": "America/Panama", "paris": "Europe/Paris", "qingdao": "Asia/Shanghai",
      "san-francisco": "America/Los_Angeles", "sao-paulo": "America/Sao_Paulo", "seattle": "America/Los_Angeles",
      "seoul": "Asia/Seoul", "shanghai": "Asia/Shanghai", "shenzhen": "Asia/Shanghai", "singapore": "Asia/Singapore",
      "taipei": "Asia/Taipei", "tel-aviv": "Asia/Jerusalem", "tokyo": "Asia/Tokyo", "toronto": "America/Toronto",
      "warsaw": "Europe/Warsaw", "wellington": "Pacific/Auckland", "wuhan": "Asia/Shanghai",
      "zhengzhou": "Asia/Shanghai"}


# ---------- files ----------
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
        return None, "PLAN31: %s is damaged (%s); the looks stop until the user decides" % (os.path.basename(path), type(ex).__name__)


def offsite_path(path):
    base = os.environ.get("TRADEBOT_OFFSITE_BACKUPS") or os.path.join(os.path.expanduser("~"), "Documents", "tradebot_backups")
    return os.path.join(base, "plan31", os.path.basename(os.path.dirname(path)), os.path.basename(path))


def keep_offsite(path, grow=False):
    """Copy a record off the folder: once (never replaced), or with grow=True whenever the local file is larger
    (append-only files)."""
    saved = offsite_path(path)
    try:
        if os.path.exists(saved) and not (grow and os.path.getsize(path) > os.path.getsize(saved)):
            return None
        os.makedirs(os.path.dirname(saved), exist_ok=True)
        shutil.copy2(path, saved)
    except OSError as ex:
        return "PLAN31: off-folder copy of %s failed (%s)" % (os.path.basename(path), ex)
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
    return {f: file_hash(f, root) for f in FROZEN}


def ensure_identity(out_dir=None, root=ROOT, now=None):
    """(record, problem): stored once before FREEZE_BY, copied off the folder, never re-created after."""
    path = os.path.join(out_dir or RESULTS, IDENTITY)
    rec, problem = frozen_record(path)
    if problem:
        return None, problem
    if rec is None:
        now = time.time() if now is None else now
        if now >= FREEZE_BY:
            return None, "PLAN31: no identity record, and the freeze deadline has passed; the looks wait for the user's amendment"
        ids = identity_now(root)
        if any(v is None for v in ids.values()):
            return None, "PLAN31: a frozen file could not be read; no identity record"
        rec = dict(plan=PLAN, identity=ids, stored=datetime.fromtimestamp(now, timezone.utc).isoformat(), stored_ts=now)
        _write(path, json.dumps(rec, indent=1, sort_keys=True))
    err = keep_offsite(path)
    if err:
        print(err)
    return rec, None


def amended(out_dir=None):
    a = _read(os.path.join(out_dir or RESULTS, AMEND))[0]
    a = a if isinstance(a, dict) else {}
    return {(x.get("name"), x.get("sha256")) for x in a.get("amendments", []) if isinstance(x, dict) and x.get("name") and x.get("sha256")}


def identity_problems(out_dir=None, root=ROOT, now=None):
    rec, problem = ensure_identity(out_dir, root, now)
    if problem:
        return [problem]
    if not rec or not isinstance(rec.get("identity"), dict) or not isinstance(rec.get("stored_ts"), (int, float)):
        return ["identity record damaged"]
    ok = amended(out_dir)
    return sorted(k for k, v in identity_now(root).items() if (v is None or v != rec["identity"].get(k)) and (k, v) not in ok)


# ---------- Polymarket (GETs only) ----------
def get(path, params=None, tries=4):
    import requests
    for i in range(tries):
        try:
            r = requests.get(GAMMA + path, params=params, headers=UA, timeout=30)
        except requests.RequestException:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            if i == tries - 1:
                r.raise_for_status()
            time.sleep(3 * (i + 1))
            continue
        r.raise_for_status()
        return r.json()


def parse_slug(slug):
    """(kind, city, date) or None."""
    m = SLUG.match(slug or "")
    if not m or m.group(3) not in MONTHS:
        return None
    try:
        return m.group(1), m.group(2), date(int(m.group(5)), MONTHS[m.group(3)], int(m.group(4)))
    except ValueError:
        return None


def day_start(city, d):
    """The earlier of local midnight (the city's time zone) and UTC midnight of d, as a UTC timestamp."""
    from zoneinfo import ZoneInfo
    local = datetime(d.year, d.month, d.day, tzinfo=ZoneInfo(TZ[city])).timestamp()
    return min(local, datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())


def fnum(v):
    try:
        return None if v in (None, "") else float(v)
    except (TypeError, ValueError):
        return None


def open_events():
    """Open temperature events (tags weather and temperature, deduplicated by slug)."""
    seen = {}
    for tag in ("weather", "temperature"):
        for page in range(MAX_PAGES):
            j = get("/events", {"tag_slug": tag, "closed": "false", "limit": 100, "offset": 100 * page})
            if not j:
                break
            for e in j:
                if parse_slug(e.get("slug")):
                    seen[e["slug"]] = e
            if len(j) < 100:
                break
    return list(seen.values())


def quote_rows(events, now):
    """Rows for every bracket of an event whose window is open at now; and the count of events of unknown cities."""
    rows, unknown = [], 0
    for e in events:
        p = parse_slug(e.get("slug"))
        if not p:
            continue
        kind, city, d = p
        if city not in TZ:
            unknown += 1
            continue
        start = day_start(city, d)
        if not (start - WIN_OPEN <= now < start - WIN_CLOSE):
            continue
        for m in e.get("markets") or []:
            if m.get("id") in (None, ""):
                continue
            fs = m.get("feeSchedule") if isinstance(m.get("feeSchedule"), dict) else {}
            rows.append(dict(ts=now, slug=e["slug"], kind=kind, city=city, day=str(d), day_start=start,
                             window_open=start - WIN_OPEN, id=str(m.get("id")), title=m.get("groupItemTitle"),
                             bid=fnum(m.get("bestBid")), ask=fnum(m.get("bestAsk")), liq=fnum(m.get("liquidityNum")),
                             fees=m.get("feesEnabled"), rate=fnum(fs.get("rate")), exp=fnum(fs.get("exponent")),
                             min_size=fnum(m.get("orderMinSize")), closed=bool(m.get("closed"))))
    return rows, unknown


def snap(now=None, data=None, out_dir=None, root=ROOT):
    now = time.time() if now is None else now
    data = data or DATA
    _, problem = ensure_identity(out_dir, root, now)   # stored once, before the first quote that could count
    if problem:
        print(problem)
    try:
        events = open_events()
    except Exception as ex:   # network trouble: nothing recorded, the next hour tries again
        print("PLAN31 snap: could not read Polymarket (%s); nothing recorded" % type(ex).__name__)
        return 0
    rows, unknown = quote_rows(events, now)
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
    print("PLAN31 snap (paper, Polymarket temperature, read-only): %d events open, %d bracket quotes in window recorded%s"
          % (len(events), len(rows), (", %d events of cities not in the plan skipped" % unknown) if unknown else ""))
    return len(rows)


# ---------- data (plan section 2) ----------
def restore_quotes(data=None):
    """Bring back any quote file that is missing or shorter here than its off-folder copy."""
    data = data or DATA
    for saved in glob.glob(os.path.join(os.path.dirname(offsite_path(os.path.join(data, "x"))), "quotes_*.jsonl")):
        local = os.path.join(data, os.path.basename(saved))
        try:
            if not os.path.exists(local) or os.path.getsize(local) < os.path.getsize(saved):
                os.makedirs(data, exist_ok=True)
                shutil.copy2(saved, local)
                print("PLAN31: restored %s from the off-folder copy" % os.path.basename(local))
        except OSError as ex:
            print("PLAN31: could not restore %s (%s)" % (os.path.basename(local), ex))


def all_quotes(data=None):
    restore_quotes(data)
    out = []
    for path in sorted(glob.glob(os.path.join(data or DATA, "quotes_*.jsonl"))):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue   # a half-written last line (power cut): skipped
    return out


def first_rows(quotes, stored_ts):
    """Per bracket, the first valid quote inside its window, for brackets whose window opened after stored_ts and whose
    day is FIRST_DAY..LAST_DAY (section 2)."""
    seen, out = set(), []
    for q in sorted(quotes, key=lambda r: (r.get("ts", 0), r.get("id", ""))):
        try:
            d = date.fromisoformat(q["day"])
            ts, wo, ds = float(q["ts"]), float(q["window_open"]), float(q["day_start"])
        except (KeyError, TypeError, ValueError):
            continue
        k = q.get("id")
        if not k or k in seen or d < FIRST_DAY or d > LAST_DAY or wo < stored_ts:
            continue
        if not (wo <= ts < ds - WIN_CLOSE) or q.get("closed"):
            continue
        bid, ask = q.get("bid"), q.get("ask")
        if bid is None or ask is None or not (0 < bid < ask < 1):
            continue
        seen.add(k)
        out.append(dict(q, day=d, yes_ask=ask, no_ask=round(1.0 - bid, 6)))
    return out


def fee(p, rate, exp):
    rate = DOCS_RATE if rate is None else rate
    exp = 1.0 if exp is None else exp
    f = rate * (p * (1 - p)) ** exp
    return math.ceil(f * 10000 - 1e-9) / 10000


def bets(rows):
    """Arm P (section 3): exactly one side asking 85-97c, one share at that ask."""
    out = []
    for r in rows:
        fav = [(s, p) for s, p in (("yes", r["yes_ask"]), ("no", r["no_ask"])) if FAV_LO - 1e-9 <= p <= FAV_HI + 1e-9]
        if len(fav) != 1:
            continue
        s, p = fav[0]
        out.append(dict(id=r["id"], slug=r["slug"], city=r["city"], day=r["day"], side=s, price=p, k=1,
                        fee=fee(p, 0.0 if (r.get("fees") is False and r.get("rate") == 0) else r.get("rate"), r.get("exp")), fee_docs=fee(p, DOCS_RATE, 1.0),
                        spread=round(r["ask"] - r["bid"], 6), liq=r.get("liq")))
    return out


def profit(b, result, docs=False):
    return round(b["k"] * ((1.0 if result == b["side"] else 0.0) - b["price"]) - (b["fee_docs"] if docs else b["fee"]), 6)


def result_of(market):
    """'yes', 'no', 'other' (closed, resolved, another payout) or None (not resolved yet)."""
    if not market.get("closed"):
        return None
    v = market.get("outcomePrices")
    try:
        op = [float(x) for x in (v if isinstance(v, list) else json.loads(v or "null"))]
    except (TypeError, ValueError):
        op = None
    if op == [1.0, 0.0]:
        return "yes"
    if op == [0.0, 1.0]:
        return "no"
    status = str(market.get("umaResolutionStatus") or "").lower()
    return "other" if status == "resolved" else None


def load_results(out_dir=None):
    """(results, problem): the local file, else its off-folder copy; a damaged file is a problem, never {}."""
    got, problem = frozen_record(os.path.join(out_dir or RESULTS, RES_FILE))
    if problem:
        return {}, problem
    return (got if isinstance(got, dict) else {}), None


def settle(quotes, today, out_dir=None, sleep=0.2):
    """Results of logged brackets whose date has passed (stored once each, append-only)."""
    res, problem = load_results(out_dir)
    if problem:
        print(problem + " (no results recorded)")
        return res, 0
    want = {}
    for q in quotes:
        try:
            d = date.fromisoformat(q["day"])
        except (KeyError, TypeError, ValueError):
            continue
        if d < today and q.get("id") and q["id"] not in res and FIRST_DAY - timedelta(days=1) <= d >= today - timedelta(days=14):
            want.setdefault(q["slug"], set()).add(q["id"])
    added = 0
    for slug, ids in sorted(want.items()):
        try:
            j = get("/events", {"slug": slug})
        except Exception as ex:   # network trouble: keep what is settled, try the rest next run
            print("PLAN31 settle: could not read %s (%s); the rest waits for the next run" % (slug, type(ex).__name__))
            break
        for e in j or []:
            for m in e.get("markets") or []:
                mid = str(m.get("id"))
                r = result_of(m)
                if mid in ids and r and mid not in res:
                    res[mid] = dict(result=r, slug=slug, title=m.get("groupItemTitle"), at=datetime.now(timezone.utc).isoformat())
                    added += 1
        time.sleep(sleep)
    if added:
        path = os.path.join(out_dir or RESULTS, RES_FILE)
        _write(path, json.dumps(res, indent=1, sort_keys=True))
        err = keep_offsite(path, grow=True)
        if err:
            print(err)
    return res, added


# ---------- scoring ----------
def counted(rows, res, today, last=LAST_DAY):
    """Counted market days in order (a ready prefix) and the left-out brackets."""
    days = {}
    for r in rows:
        if r["day"] <= last:
            days.setdefault(r["day"], []).append(r["id"])
    use, left = [], {}
    for d in sorted(days):
        done = all((res.get(k) or {}).get("result") in ("yes", "no", "other") for k in days[d])
        if not (done or today >= d + timedelta(days=READY_AFTER)):
            break
        for k in days[d]:
            r = (res.get(k) or {}).get("result")
            if r not in ("yes", "no"):
                left[k] = r or "no result after 7 days"
        use.append(d)
    return use, left


def tally(items):
    """items: (bet, profit, won). Totals with win rate and average price."""
    t = dict(bets=0, won=0, total=0.0, price_sum=0.0)
    for b, p, w in items:
        t["bets"] += 1
        t["won"] += w
        t["total"] += p
        t["price_sum"] += b["price"]
    ps = t.pop("price_sum")
    t["total"] = round(t["total"], 4)
    t["avg_price"] = round(ps / t["bets"], 4) if t["bets"] else None
    t["win_rate"] = round(t["won"] / t["bets"], 4) if t["bets"] else None
    t["mean_per_bet"] = round(t["total"] / t["bets"], 5) if t["bets"] else None
    return t


def day_values(bl, res, use):
    """Day values (mean profit per share of the day's bets; days without a bet skipped), totals, bands, cities."""
    use_set, per_day, items, docs = set(use), {}, [], 0.0
    for b in bl:
        if b["day"] not in use_set:
            continue
        r = (res.get(b["id"]) or {}).get("result")
        if r not in ("yes", "no"):
            continue
        p = profit(b, r)
        docs += profit(b, r, docs=True)
        items.append((b, p, r == b["side"]))
        per_day.setdefault(b["day"], []).append(p)
    vals = [round(sum(per_day[d]) / len(per_day[d]), 6) for d in use if d in per_day]
    info = tally(items)
    info["total_docs_fee"] = round(docs, 4)
    info["bet_days"] = len(vals)
    info["left_out"] = sum(1 for b in bl if b["day"] in use_set and (res.get(b["id"]) or {}).get("result") not in ("yes", "no"))
    bands = {n: tally([x for x in items if lo <= x[0]["price"] < hi]) for lo, hi, n in BANDS}
    cities = {c: tally([x for x in items if x[0]["city"] == c]) for c in sorted({x[0]["city"] for x in items})}
    tight = [x for x in items if x[0]["spread"] <= 0.04 + 1e-9]
    liqs = sorted(x[0]["liq"] for x in items if x[0].get("liq") is not None)
    info["share_spread_4c"] = round(len(tight) / len(items), 4) if items else None
    info["median_liquidity"] = liqs[len(liqs) // 2] if liqs else None
    info["losses"] = [dict(day=str(b["day"]), city=b["city"], slug=b["slug"], side=b["side"], price=b["price"])
                      for b, p, w in items if not w]
    info["expected_losses"] = round(sum(1 - x[0]["price"] for x in items), 2)
    info["by_side"] = {s_: tally([x for x in items if x[0]["side"] == s_]) for s_ in ("yes", "no")}
    info["spread_4c_or_less"] = tally(tight)
    info["share_low_liquidity"] = (round(sum(1 for x in items if x[0].get("liq") is None or x[0]["liq"] < 5 * x[0]["price"])
                                         / len(items), 4) if items else None)
    info["left_out_bets"] = [dict(day=str(b["day"]), city=b["city"], slug=b["slug"], side=b["side"], price=b["price"],
                                  result=(res.get(b["id"]) or {}).get("result") or "none")
                             for b in bl if b["day"] in use_set and (res.get(b["id"]) or {}).get("result") not in ("yes", "no")]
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
    if len(x) >= 2:
        y = sorted(x)[:-1]
        out["mean_without_best_day"] = round(sum(y) / len(y), 5)
    return out


# ---------- Kalshi side of the week (frozen plan code, paper.db read-only) ----------
def kalshi_week(c, today):
    """Kalshi favorites on WEEK's market days: (ready, {'T': tally, 'C': tally, 'both': tally, 'per_day': {...}})."""
    import plan25 as K25
    import plan30 as K30
    days = set(WEEK[0] + timedelta(days=i) for i in range((WEEK[1] - WEEK[0]).days + 1))
    out, ready, per_day = {}, True, {}
    both = []
    for arm, mod, bl, res in (
            ("T", K30, K30.bets(K30.first_rows(c)), K30.results(c)),
            ("C", K25, [b for b in K25.bets(K25.first_rows(c)) if b["arm"] == "C"], K25.results(c))):
        items = []
        for b in bl:
            if b["day"] not in days:
                continue
            r = res.get(b["ticker"])
            if r not in ("yes", "no"):
                if r not in ("scalar", "void") and today < WEEK_BY:
                    ready = False
                continue
            p = mod.profit(b, r)
            items.append((b, p, r == b["side"]))
            per_day[str(b["day"])] = per_day.get(str(b["day"]), 0) + 1
        out[arm] = tally(items)
        both += items
    out["both"] = tally(both)
    out["per_day"] = per_day
    return ready, out


def week_look(quotes, res, stored_ts, c, today, out_dir=None, root=ROOT):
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
        return None, "PLAN31 week look stopped: %s; needs the user's amendment (plan section 7)" % ", ".join(bad)
    rows = [r for r in first_rows(quotes, stored_ts) if WEEK[0] <= r["day"] <= WEEK[1]]
    n_days = (WEEK[1] - WEEK[0]).days + 1
    if today < WEEK_BY and len({r["day"] for r in rows}) < n_days:
        return None, "not due"   # a week day with no quotes (data lost or not restored yet): wait, never store a short week
    if not rows:
        return None, "PLAN31 week look: no quotes at all for the week; not stored (the user decides)"
    use, left = counted(rows, res, today, last=WEEK[1])
    pm_ready = today >= WEEK_BY or all((res.get(r["id"]) or {}).get("result") in ("yes", "no", "other") for r in rows)
    k_ready, k = kalshi_week(c, today)
    if not (pm_ready and k_ready):
        return None, "not due"
    bl = bets(rows)
    vals, info, bands, cities = day_values(bl, res, use)
    per_day = info["bets"] / float(n_days)
    checks = dict(
        total_above_zero_both_fees=bool(info["bets"] and info["total"] > 0 and info["total_docs_fee"] > 0),
        enough_bets=per_day >= MIN_PER_DAY)
    verdict = ("Polymarket's favorites made money this week at both fees and offered enough bets" if all(checks.values())
               else "Polymarket's favorites did not make money this week at both fees with enough bets")
    n_all = info["bets"] + info["left_out"]
    left_share = (info["left_out"] / float(n_all)) if n_all else 0.0
    kt = k["T"]
    descriptive = dict(
        per_bet_vs_kalshi_temperature=("not comparable (no Kalshi temperature bets)" if kt["mean_per_bet"] is None or not info["bets"]
                                       else "%+.2fc vs %+.2fc" % (100 * info["mean_per_bet"], 100 * kt["mean_per_bet"])),
        left_out_share=round(left_share, 4), left_out_flag=left_share > 0.02)
    per_day_pm = {}
    for b in bl:
        if b["day"] in set(use):
            per_day_pm[str(b["day"])] = per_day_pm.get(str(b["day"]), 0) + 1
    rec = dict(plan=PLAN, stored=datetime.now(timezone.utc).isoformat(), today=str(today), week=[str(WEEK[0]), str(WEEK[1])],
               days_used=[str(d) for d in use], left_out=left, polymarket=info, bands=bands, cities=cities,
               polymarket_per_day=per_day_pm, bets_per_day=round(per_day, 2), kalshi=k, checks=checks, verdict=verdict,
               descriptive=descriptive)
    _write(os.path.join(out_dir or RESULTS, WEEK_FILE + ".md"), week_markdown(rec))
    _write(path, json.dumps(rec, indent=1, sort_keys=True))
    for p_ in (path, os.path.join(out_dir or RESULTS, WEEK_FILE + ".md")):
        err = keep_offsite(p_)
        if err:
            print(err)
    return rec, "stored"


def _fmt(name, v):
    return "- %s: %d bets, %d won (win rate %s, average price %s), total %+.2f, per bet %s" % (
        name, v["bets"], v["won"], "-" if v.get("win_rate") is None else "%.1f%%" % (100 * v["win_rate"]),
        "-" if v.get("avg_price") is None else "%.1fc" % (100 * v["avg_price"]), v["total"],
        "-" if v.get("mean_per_bet") is None else "%+.2fc" % (100 * v["mean_per_bet"]))


def week_markdown(rec):
    i, k = rec["polymarket"], rec["kalshi"]
    out = ["# PLAN31: one week of favorites, Polymarket vs Kalshi (%s to %s)" % tuple(rec["week"]), "",
           "Paper only (research/PLAN31.md). **Seven days cannot show an edge**: one loss costs 85-97c and wipes out 10-30 "
           "wins, so either venue can look perfect or bad by chance. This reading answers practical questions (how many "
           "favorites, what prices and fees, did they lose money), not whether the strategy works.", "",
           "**Reading: %s.**" % rec["verdict"]
           + (" More than 2%% of bets had no clean result (%.1f%%): read with care." % (100 * rec["descriptive"]["left_out_share"])
              if rec["descriptive"]["left_out_flag"] else ""), "",
           "Checks: profit above zero at both fees: %s; at least %d bets a day: %s (%.1f)." % (
               rec["checks"]["total_above_zero_both_fees"], MIN_PER_DAY, rec["checks"]["enough_bets"], rec["bets_per_day"]),
           "Losses: %d, against %.1f that the prices imply (the sum of 1 - price)." % (len(i["losses"]), i["expected_losses"]),
           "Per bet, Polymarket vs Kalshi temperature favorites (like for like; descriptive, Kalshi's week has too few bets "
           "to rank the venues): %s." % rec["descriptive"]["per_bet_vs_kalshi_temperature"], "",
           _fmt("Polymarket (market's own fee)", i),
           "- Polymarket total at the docs' 0.05 fee: %+.2f; spread 4c or less on %s of bets; median liquidity %s" % (
               i["total_docs_fee"], "-" if i["share_spread_4c"] is None else "%.0f%%" % (100 * i["share_spread_4c"]),
               i["median_liquidity"]),
           _fmt("Kalshi temperature favorites (PLAN30 T)", k["T"]),
           _fmt("Kalshi rain favorites (PLAN25 C)", k["C"]),
           _fmt("Kalshi both", k["both"]),
           _fmt("Polymarket YES bets", i["by_side"]["yes"]), _fmt("Polymarket NO bets", i["by_side"]["no"]),
           _fmt("Polymarket bets with a spread of 4c or less", i["spread_4c_or_less"]),
           "- share of Polymarket bets whose market liquidity was under 5 shares' cost: %s" % (
               "-" if i["share_low_liquidity"] is None else "%.0f%%" % (100 * i["share_low_liquidity"])),
           "", "Polymarket by price band:"]
    out += [_fmt(n, v) for n, v in rec["bands"].items()]
    out += ["", "Polymarket losses:"] + (["- %(day)s %(city)s %(slug)s %(side)s at %(price)s" % x for x in i["losses"]] or ["- none"])
    out += ["", "Polymarket by city:"] + [_fmt(n, v) for n, v in rec["cities"].items()]
    out += ["", "Bets left out (other result or none after 7 days):"] + (
        ["- %(day)s %(city)s %(slug)s %(side)s at %(price)s: %(result)s" % x for x in i["left_out_bets"]] or ["- none"])
    out += ["", "Brackets left out (bet or not): %d." % len(rec["left_out"]),
            "Polymarket's minimum order is 5 shares; the paper bets assume a fill at the best ask. Opening an account is "
            "your decision; real money there would need a new reviewed order path and your typed go-ahead."]
    return "\n".join(out) + "\n"


def _path(out_dir, n, ext="json"):
    return os.path.join(out_dir or RESULTS, "plan31_look%d.%s" % (n, ext))


def look(quotes, res, stored_ts, n, today, out_dir=None, root=ROOT, backstop=False):
    have, problem = frozen_record(_path(out_dir, n))
    if problem:
        return None, problem
    if have:
        return have, "already stored"
    bad = identity_problems(out_dir, root)
    if bad:
        return None, "PLAN31 looks stopped: %s; needs the user's amendment (plan section 7)" % ", ".join(bad)
    if n == LOOKS[-1]:
        prior, problem = frozen_record(_path(out_dir, LOOKS[0]))
        if problem:
            return None, problem
        if prior is None and not backstop:
            return None, "not due"
        if prior and "stopped" in prior.get("verdict", ""):
            return None, "stopped at the futility look"
    rows = first_rows(quotes, stored_ts)
    use, left = counted(rows, res, today)
    if not backstop:
        if len(use) < n:
            return None, "not due"
        use = use[:n]
    vals, info, bands, cities = day_values(bets(rows), res, use)
    s = summary(vals)
    if n == LOOKS[0] and not backstop:
        verdict = "continues to the final look" if (s["mean"] is not None and s["mean"] > 0) else "no edge shown (stopped at the futility look)"
    else:
        ok = (info["bet_days"] >= MIN_BET_DAYS and info["bets"] >= MIN_BETS and s["p"] is not None and s["p"] <= ALPHA
              and "boot95" in s and s["boot95"][0] > 0 and s.get("mean_without_best_day", -1) > 0)
        verdict = "edge shown on new markets" if ok else "no edge shown"
    rec = dict(plan=PLAN, look=n, backstop=backstop, stored=datetime.now(timezone.utc).isoformat(), today=str(today),
               days=len(use), days_used=[str(d) for d in use], left_out=left, info=info, stats=s, bands=bands,
               cities=cities, verdict=verdict)
    md = ["# PLAN31 look at %d market days%s" % (n, " (backstop)" if backstop else ""), "", "**Verdict: %s.**" % verdict, "",
          _fmt("Polymarket favorites", info), "- day values: %s" % json.dumps(s), "", "By price band:"]
    md += [_fmt(k_, v) for k_, v in bands.items()]
    _write(_path(out_dir, n, "md"), "\n".join(md) + "\n")
    _write(_path(out_dir, n), json.dumps(rec, indent=1, sort_keys=True))
    for p_ in (_path(out_dir, n), _path(out_dir, n, "md")):
        err = keep_offsite(p_)
        if err:
            print(err)
    return rec, "stored"


def status(quotes, res, stored_ts, today, out_dir=None, root=ROOT):
    rows = first_rows(quotes, stored_ts)
    use, _ = counted(rows, res, today)
    _, info, _, _ = day_values(bets(rows), res, use)
    pending = sum(1 for b in bets(rows) if b["day"] not in set(use))
    bad = identity_problems(out_dir, root)
    st = dict(plan=PLAN, updated=datetime.now(timezone.utc).isoformat(), market_days=len(use), bets=info["bets"],
              won=info["won"], total=info["total"], total_docs_fee=info["total_docs_fee"], pending_bets=pending,
              code_changed=bad)
    try:
        _write(os.path.join(out_dir or RESULTS, STATUS), json.dumps(st, indent=1, sort_keys=True))
    except OSError:
        pass
    msg = ("PLAN31 (paper, Polymarket temperature favorites 85-97c, research only): %d market days counted; %d bets, "
           "%d won, %+.2f (%+.2f at the 0.05 fee); %d bets waiting for results%s"
           % (len(use), info["bets"], info["won"], info["total"], info["total_docs_fee"], pending,
              ("; CODE CHANGED: " + ", ".join(bad)) if bad else ""))
    print(msg)
    return msg


def auto(db=None, today=None, out_dir=None, root=ROOT, data=None):
    rec, problem = ensure_identity(out_dir, root)
    if problem:
        print(problem)
        return
    today = today or datetime.now(timezone.utc).date()
    quotes = all_quotes(data)
    res, added = settle(quotes, today, out_dir)
    if added:
        print("PLAN31: %d bracket results recorded" % added)
    stored_ts = rec["stored_ts"]
    status(quotes, res, stored_ts, today, out_dir, root)
    if today > WEEK[1] and not frozen_record(os.path.join(out_dir or RESULTS, WEEK_FILE + ".json"))[0]:
        try:
            c = P7.connect_ro(db or P7.default_db())
            try:
                w, msg = week_look(quotes, res, stored_ts, c, today, out_dir, root)
            finally:
                c.close()
            if msg == "stored":
                print("PLAN31 one-week comparison stored: %s" % w["verdict"])
            elif w is None and msg != "not due":
                print(msg)
        except Exception as ex:   # paper.db locked or the Kalshi side failed: the week waits, the looks still run
            print("PLAN31 week look waits: %s: %s" % (type(ex).__name__, ex))
    for n in LOOKS:
        r, msg = look(quotes, res, stored_ts, n, today, out_dir, root)
        if r is None and msg == "not due" and today >= BACKSTOP_LOOK:
            r, msg = look(quotes, res, stored_ts, LOOKS[-1], today, out_dir, root, backstop=True)
        if r is None:
            if msg not in ("not due", "stopped at the futility look"):
                print(msg)
            break
        if msg == "stored":
            print("PLAN31 look at %d days stored: %s" % (r["look"], r["verdict"]))
        if "stopped" in r.get("verdict", ""):
            break


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    cmd = a[0] if a else "status"
    try:
        if cmd == "snap":
            snap()
        elif cmd == "auto":
            auto()
        elif cmd == "status":
            rec, problem = ensure_identity()
            if problem:
                print(problem)
                return 0
            status(all_quotes(), load_results()[0], rec["stored_ts"], datetime.now(timezone.utc).date())
        else:
            print(__doc__)
            return 2
    except Exception as ex:   # research only: never let it break the scheduled job
        print("PLAN31 %s failed: %s: %s" % (cmd, type(ex).__name__, ex))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
