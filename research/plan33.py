"""PLAN33 (research/PLAN33.md): pure flips. Take the other side of the paper bot's v3 rain bets that cost under 25c,
and nothing else; paper, forward from market day 2026-12-25. Reuses PLAN25's frozen data and fee code.

Research and paper only: never part of the gate, never connected to live.py, never places, changes or cancels an order;
no network. Read-only on paper.db. Writes research/results/plan33*.

    python research/plan33.py auto      settle job: status and the looks
    python research/plan33.py status    running numbers (descriptive only)
    python research/plan33.py freeze    store the identity record once, by hand at the deploy"""
import json, os, shutil, sys, time
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan7 as P7     # noqa: E402
import plan25 as K     # noqa: E402  (first_rows, results, _bet, counted, profit, bets, night, FLIP_UNDER, file helpers)

PLAN = "research/PLAN33.md"
FROZEN = (PLAN, "research/plan33.py", "research/plan25.py", "research/plan7.py", "core.py#fee")
FIRST_DAY = date(2026, 12, 25)
LAST_DAY = date(2027, 5, 31)
BACKSTOP_LOOK = date(2027, 6, 8)
FREEZE_BY = datetime(2026, 12, 25, 0, 50, tzinfo=timezone.utc).timestamp()
LOOKS = (40, 100)
ALPHA = 0.025
MIN_FLIPS = 60
BOOT_BLOCK, BOOT_DRAWS, BOOT_SEED = 3, 50000, 33
BANDS = ((0.0, 0.845, "75-84c"), (0.845, 0.975, "85-97c"), (0.975, 1.0, "98-99c"))
RESULTS = os.path.join(HERE, "results")
IDENTITY, AMEND, STATUS = "plan33_identity.json", "plan33_amendments.json", "plan33_status.json"


# ---------- files ----------
def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def _read(path):
    if not os.path.exists(path):
        return None, None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f), None
    except (OSError, ValueError) as ex:
        return None, "PLAN33: %s is damaged (%s); the looks stop until the user decides" % (os.path.basename(path), type(ex).__name__)


def offsite_path(path):
    base = os.environ.get("TRADEBOT_OFFSITE_BACKUPS") or os.path.join(os.path.expanduser("~"), "Documents", "tradebot_backups")
    return os.path.join(base, "plan33", os.path.basename(os.path.dirname(path)), os.path.basename(path))


def keep_offsite(path):
    saved = offsite_path(path)
    try:
        if os.path.exists(saved):
            return None
        os.makedirs(os.path.dirname(saved), exist_ok=True)
        shutil.copy2(path, saved)
    except OSError as ex:
        return "PLAN33: off-folder copy of %s failed (%s)" % (os.path.basename(path), ascii(ex))
    return None


def frozen_record(path):
    got, problem = _read(path)
    if problem or got is not None:
        return got, problem
    got, problem = _read(offsite_path(path))
    if problem or got is None:
        return None, problem
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        shutil.copy2(offsite_path(path), path)
    except OSError:
        pass
    return got, None


def file_hash(rel, root=ROOT):
    """SHA-256 of a file (CRLF folded), or of one function's source for 'file.py#name'."""
    import hashlib
    if "#" in rel:
        import ast
        path, name = rel.split("#", 1)
        try:
            with open(os.path.join(root, *path.split("/")), encoding="utf-8") as f:
                src = f.read().replace("\r\n", "\n")
            node = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == name)
            return hashlib.sha256(ast.get_source_segment(src, node).encode("utf-8")).hexdigest()
        except (OSError, ValueError, SyntaxError, StopIteration):
            return None
    try:
        with open(os.path.join(root, *rel.split("/")), encoding="utf-8") as f:
            return hashlib.sha256(f.read().replace("\r\n", "\n").encode("utf-8")).hexdigest()
    except (OSError, ValueError):
        return None


def identity_now(root=ROOT):
    return {f: file_hash(f, root) for f in FROZEN}


def ensure_identity(out_dir=None, root=ROOT, now=None, create=False):
    path = os.path.join(out_dir or RESULTS, IDENTITY)
    rec, problem = frozen_record(path)
    if problem:
        return None, problem
    if rec is None and not create:
        return None, "PLAN33: no identity record yet (run `plan33.py freeze` once at the deploy); the looks wait"
    if rec is None:
        now = time.time() if now is None else now
        if now >= FREEZE_BY:
            return None, "PLAN33: no identity record, and the freeze deadline has passed; the looks wait for the user's amendment"
        ids = identity_now(root)
        if any(v is None for v in ids.values()):
            return None, "PLAN33: a frozen file could not be read; no identity record"
        rec = dict(plan=PLAN, identity=ids, stored=datetime.fromtimestamp(now, timezone.utc).isoformat(), stored_ts=now)
        _write(path, json.dumps(rec, indent=1, sort_keys=True))
    err = keep_offsite(path)
    if err:
        print(err)
    return rec, None


def identity_problems(out_dir=None, root=ROOT):
    rec, problem = ensure_identity(out_dir, root)
    if problem:
        return [problem]
    if not isinstance(rec.get("identity"), dict):
        return ["identity record damaged"]
    a = _read(os.path.join(out_dir or RESULTS, AMEND))[0]
    ok = {(x.get("name"), x.get("sha256")) for x in a.get("amendments", []) if isinstance(x, dict)} if isinstance(a, dict) else set()
    return sorted(k for k, v in identity_now(root).items() if (v is None or v != rec["identity"].get(k)) and (k, v) not in ok)


# ---------- the arm ----------
def rows_of(c):
    return [r for r in K.first_rows(c) if FIRST_DAY <= r["day"] <= LAST_DAY]


def flips(rows):
    """Arm F (section 3): the other side of every TRADE row whose side's ask is under 25c."""
    out = []
    for r in rows:
        ask = {"yes": r["yes_ask"], "no": r["no_ask"]}
        if r["reason"] == "TRADE" and r["side"] in ask and ask[r["side"]] < K.FLIP_UNDER:
            o = "no" if r["side"] == "yes" else "yes"
            b = K._bet("F", r, o, ask[o])
            if b:
                out.append(b)
    return out


def tally(items):
    t = dict(bets=len(items), won=sum(1 for _, p, w in items if w), total=round(sum(p for _, p, w in items), 4))
    t["avg_price"] = round(sum(b["price"] for b, _, _ in items) / len(items), 4) if items else None
    t["win_rate"] = round(t["won"] / len(items), 4) if items else None
    return t


def day_values(fl, res, use, c_keys=frozenset()):
    idx = {d: i for i, d in enumerate(use)}
    vals, items, left = [0.0] * len(use), [], 0
    for b in fl:
        if b["day"] not in idx:
            continue
        r = res.get(b["ticker"])
        if r not in ("yes", "no"):
            left += 1
            continue
        p = K.profit(b, r)
        vals[idx[b["day"]]] += p
        items.append((b, p, r == b["side"]))
    info = tally(items)
    info["left_out"] = left
    info["bands"] = {n: tally([x for x in items if lo <= x[0]["price"] < hi]) for lo, hi, n in BANDS}
    info["also_arm_c"] = sum(1 for b, _, _ in items if (b["ticker"], b["side"]) in c_keys)
    info["losses"] = [dict(ticker=b["ticker"], side=b["side"], price=b["price"], profit=p) for b, p, w in items if not w]
    info["win_p"] = win_p(items)
    info["expected_losses_at_break_even"] = round(sum(1 - min(1.0, b["price"] + b["fee"] / b["k"]) for b, _, _ in items), 2)
    return [round(v, 6) for v in vals], info


def win_p(items):
    """Exact one-sided p: chance of at least the observed wins if each flip won with its break-even chance
    q = price + fee / k (independent flips; a Poisson-binomial tail by dynamic programming)."""
    dist = [1.0]
    for b, _, _ in items:
        q = min(1.0, b["price"] + b["fee"] / b["k"])
        nxt = [0.0] * (len(dist) + 1)
        for i, v in enumerate(dist):
            nxt[i] += v * (1 - q)
            nxt[i + 1] += v * q
        dist = nxt
    wins = sum(1 for _, _, w in items if w)
    return round(sum(dist[wins:]), 6) if items else None


def summary(x):
    m, se = P7.mean_se(x)
    t = (m / se) if (m is not None and se) else None
    p = None
    if t is not None and len(x) > 1:
        p = P7.t_upper(t, len(x) - 1) if t >= 0 else 1.0 - P7.t_upper(-t, len(x) - 1)
    out = dict(days=len(x), mean=None if m is None else round(m, 5), se=None if se is None else round(se, 5),
               t=None if t is None else round(t, 3), p=p, total=round(sum(x), 2))
    if len(x) >= 2 * BOOT_BLOCK:
        lo, hi = P7.boot_interval(P7.boot_means(x, block=BOOT_BLOCK, n=BOOT_DRAWS, seed=BOOT_SEED))
        out["boot95"] = [round(lo, 5), round(hi, 5)]
    if len(x) >= 2:
        y = sorted(x)[:-1]
        out["mean_without_best_day"] = round(sum(y) / len(y), 5)
    return out


def scored(c, today):
    rows = rows_of(c)
    res = K.results(c)
    use, left = K.counted(rows, res, today)
    c_keys = {(b["ticker"], b["side"]) for b in K.bets(K.first_rows(c)) if b["arm"] == "C"}   # C's nightly cap over all its rows
    return rows, res, use, left, c_keys


def _path(out_dir, n, ext="json"):
    return os.path.join(out_dir or RESULTS, "plan33_look%d.%s" % (n, ext))


def look(c, n, today, out_dir=None, root=ROOT, backstop=False):
    have, problem = frozen_record(_path(out_dir, n))
    if problem:
        return None, problem
    if have:
        return have, "already stored"
    bad = identity_problems(out_dir, root)
    if bad:
        return None, "PLAN33 looks stopped: %s; needs the user's amendment (plan section 5)" % ", ".join(bad)
    if n == LOOKS[-1]:
        prior, problem = frozen_record(_path(out_dir, LOOKS[0]))
        if problem:
            return None, problem
        if prior is None and not backstop:
            return None, "not due"
        if prior and "stopped" in prior.get("verdict", ""):
            return None, "stopped at the futility look"
    rows, res, use, left, c_keys = scored(c, today)
    if not backstop:
        if len(use) < n:
            return None, "not due"
        use = use[:n]
    vals, info = day_values(flips(rows), res, use, c_keys)
    s = summary(vals)
    if n == LOOKS[0] and not backstop:
        verdict = "continues to the final look" if (s["mean"] is not None and s["mean"] > 0) else "no edge shown (stopped at the futility look)"
    else:
        ok = (info["bets"] >= MIN_FLIPS and info["win_p"] is not None and info["win_p"] <= ALPHA
              and s["p"] is not None and s["p"] <= ALPHA and "boot95" in s and s["boot95"][0] > 0
              and s.get("mean_without_best_day", -1) > 0)
        verdict = "edge shown on new markets" if ok else "no edge shown"
    rec = dict(plan=PLAN, look=n, backstop=backstop, stored=datetime.now(timezone.utc).isoformat(), today=str(today),
               days_used=[str(d) for d in use], left_out=left, info=info, stats=s, verdict=verdict)
    md = "# PLAN33 look at %d market days%s\n\n**Verdict: %s.**\n\n- flips: %s\n- day values: %s\n" % (
        n, " (backstop)" if backstop else "", verdict, json.dumps({k: v for k, v in info.items() if k != "losses"}), json.dumps(s))
    _write(_path(out_dir, n, "md"), md)
    _write(_path(out_dir, n), json.dumps(rec, indent=1, sort_keys=True))
    for p_ in (_path(out_dir, n), _path(out_dir, n, "md")):
        err = keep_offsite(p_)
        if err:
            print(err)
    return rec, "stored"


def status(c, today, out_dir=None, root=ROOT):
    rows, res, use, left, c_keys = scored(c, today)
    fl = flips(rows)
    _, info = day_values(fl, res, use, c_keys)
    used = set(use)
    pending = sum(1 for b in fl if b["day"] not in used)
    bad = identity_problems(out_dir, root)
    msg = ("PLAN33 (paper, pure flips of the bot's rain bets under 25c, research only): %d market days counted; %d flips, %d won, "
           "%+.2f; %d also arm C bets; %d waiting for results%s" % (
               len(use), info["bets"], info["won"], info["total"], info["also_arm_c"], pending,
               ("; " + "; ".join(bad)) if bad else ""))
    try:
        _write(os.path.join(out_dir or RESULTS, STATUS), json.dumps(dict(updated=datetime.now(timezone.utc).isoformat(), message=msg), indent=1))
    except OSError:
        pass
    print(msg)
    return msg


def auto(db=None, today=None, out_dir=None, root=ROOT):
    today = today or datetime.now(timezone.utc).date()
    c = P7.connect_ro(db or P7.default_db())
    try:
        status(c, today, out_dir, root)
        for n in LOOKS:
            r, msg = look(c, n, today, out_dir, root)
            if r is None and msg == "not due" and today >= BACKSTOP_LOOK:
                r, msg = look(c, LOOKS[-1], today, out_dir, root, backstop=True)
            if r is None:
                if msg not in ("not due", "stopped at the futility look"):
                    print(msg)
                break
            if msg == "stored":
                print("PLAN33 look at %d days stored: %s" % (r["look"], r["verdict"]))
            if "stopped" in r.get("verdict", ""):
                break
    finally:
        c.close()


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    cmd = a[0] if a else "status"
    try:
        if cmd == "freeze":
            rec, problem = ensure_identity(create=True)
            print(problem or "PLAN33 identity record stored %s: %s" % (rec["stored"], json.dumps(rec["identity"], sort_keys=True)))
        elif cmd == "auto":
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
    except Exception as ex:   # research only: never break the scheduled job
        print("PLAN33 %s failed: %s: %s" % (cmd, type(ex).__name__, ascii(ex)))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
