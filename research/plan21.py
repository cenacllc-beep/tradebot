"""PLAN21 (research/PLAN21.md, frozen 2026-11-26): a walk-forward learning engine. Every month each candidate is
re-fitted on the past only, frozen, and judged once on the next month's markets: a 0.5% screen, a 2.5% confirmation
month (Holm), one e-process per candidate, and a 42-day forward paper stage for a confirmed 15-minute candidate.
Research and paper only: never part of the gate, never connected to live.py, places nothing, no network at all.

Stages (each refuses to run out of turn; `auto` runs the ones that are due):
- identity: SHA-256 of research/PLAN21.md, this file and the reused code (research/plan20.py, research/plan15.py,
  research/live20.py) plus PLAN7's pinned statistics functions; stored once in research/results/plan21_identity.json.
  Every freeze and score checks it, and checks that the candidate registry's SHA-256 is recorded in CHANGELOG.md.
- freeze [--month YYYY-MM]: from the 1st 00:10 to the 2nd 23:59:59 La Paz of month M. The first run of M writes M's
  slots (at most 6: confirming candidates first, then by registration order) to research/results/plan21/freezes.jsonl;
  then each slot holder is fitted once on data the bot had recorded before M's 1st 00:00 La Paz and written to
  research/results/plan21/models/YYYY-MM/<id>.json, with a freeze row (model SHA-256, commit SHA, cutoffs, allowed rain
  model_versions, the slots). A slot holder that is not frozen by the deadline "missed its freeze" (the score counts it).
- score [--month YYYY-MM]: once per month, from the 8th of M+1 00:00 La Paz, in month order:
  research/results/plan21/scores/YYYY-MM.json (never recomputed) and research/results/plan21/report-YYYY-MM.md.
  It includes the e-process update (section 5) and, for candidates in their confirmation month, the 2.5% Holm verdict.
- paper: the 42-day forward paper stage of a confirmed 15-minute candidate (research/data/plan21/ledger.jsonl, rebuilt
  in full each run by live20's paper path; one verdict stored once in research/results/plan21/paper-<id>.json).
- status: counts only (never a scored figure).

Readings of the frozen text that the code had to choose (each is a reading, not a change; the plan wins):
- Start conditions are checked by code, from the result file, never from CHANGELOG.md's wording. S1:
  research/results/plan20_result.json stored under PLAN20's frozen text (its plan_sha256), with a readable stored time,
  and the file's SHA-256 recorded in CHANGELOG.md. S2: the same for research/results/plan15_result.json (its file has no
  plan_sha256, so PLAN15's identity record's PLAN15.md hash must equal the frozen one); its first freeze month starts
  no earlier than the 1st of the month after the result's stored time (La Paz). S3/S4: the final look of PLAN7 (plan7_score_110.json, or a plan7_score_60.json whose verdict stopped
  the test, since then no final look exists), PLAN8 (the same files of plan8) and PLAN9 (plan9_look110.json).
- 15-minute fit data: a market counts only when live20's results.json has its yes/no result with settled_ts before
  the cutoff AND its candle bundle entry was fetched before the cutoff (no data read on or after the cutoff).
  Rain fit data: trial/paper.db as committed at or before the cutoff (git), and market_results.recorded_ts before it.
- The day-clustered t reading is the mean of the day means over its standard error (days - 1 degrees of freedom); the
  2-day block bootstrap resamples those day means; the matched placebo and the Poisson-binomial bound are PLAN20's own.
- 15-minute: a market with a scalar or void result is left out of its window (as PLAN20 and live20 do); a window with
  a market not resolved by the score is left out whole; both are outcome-dependent drops (share of markets). A window
  with a market lacking candles is missing data; so is a 15-minute slot in which live20 logged no row at all, counted
  once for each candidate series that has a known window that La Paz day (snapshots used only to count gaps).
- Rain: a market day d of M is expected when its evening scan falls after the freeze (d from the 2nd); a market day
  with no row of the source table is missing. Obs rows that fail the decision join are counted, not "missing".
- S4 passes its screen (and its confirmation) only when test A passes and then test B passes at the same level.
- A month whose freeze never ran inside its window is recorded "missed" (one row in freezes.jsonl) by the first run
  after the window closed (the 2nd at 23:59 La Paz); nothing is ever fitted late, and that month's score has no test.
  The window is re-checked before each candidate's fit, and the score counts a freeze row written at or after the
  deadline as a missed freeze. Whether a month is frozen in its window or recorded missed after it is decided and
  recorded by this code itself, December 2026 included. Git history is read only from a full clone (a shallow clone
  fails closed).
- A slot is used up by its holder even when the holder sits out or misses its freeze. A confirming candidate that
  sits out, misses its freeze or reads "not testable" is "not confirmed".
- The e-process is read once a month, at the score, on its value after the month's last day.
- A screening pass while a confirmation is pending or running schedules no second confirmation.
- No retirement and no supersession while a confirmation is pending (both wait until the confirmation month is
  scored): a confirmation takes its slot ahead of every other (section 5), so
  the retirement check waits until the confirmation is judged. Retirement counts scored months that have a mean (confirmation months included), in month order, from the scores
  recorded before the freeze; "6 scored months without a screening pass" counts from the start or the last pass. A
  registry entry that supersedes a candidate retires it from the successor's first month.
- A registry entry's registration time is the first git commit of research/plan21_candidates.json that contains it
  (found by its sha256; the committer date, git's %cI, not the author date): an entry not committed yet, or first committed after the 25th of the month before its first
  month, is rejected, and "at most 2 a month" counts commit months. Append-only is checked over every committed
  version and the working copy. An origin is exactly "user" or "report-YYYY-MM".
- A candidate whose e-process stopped (failed assertion) never starts another.
- Registry entries run only for the kinds this file implements (p20ridge, rain_cal, rain_mix, with their params);
  another kind waits for a code amendment (counted, never scored).

Data are read-only: research/data/live20/ (results.json, candles/, snap-*), research/results/plan20_series.json and
trial/paper.db (through tbcommon.db's read-only connection; never the PC's paper.db). Writes only
research/results/plan21_identity.json, research/results/plan21/ and research/data/plan21/. Standard library only (no
numpy: PLAN21 section 9); the ridge fit is plain Python Newton (sparse rows, the same algorithm as plan20's, using
the runner's processor cores for the cross-validation).
    python research/plan21.py identity|freeze|score|paper|status|auto [--month YYYY-MM]
Python 3.8+."""
import argparse
import glob
import gzip
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (HERE, ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan20 as Q   # noqa: E402  (frozen: features, rule, fill, fee, ridge procedure, placebo, bound, bootstrap)
import live20 as L20   # noqa: E402  (its data files, candle cache format, paper path, kill-switch check)
from tbcommon import jsonio, db as tdb   # noqa: E402
from tbcommon.parse import market_day   # noqa: E402

P = Q.P          # research/plan15.py: hashes, JSON readers, PLAN7's pinned statistics (P.P7)
P7 = P.P7

PLAN = "research/PLAN21.md"
PLAN_SHA256 = "6bc9db27688b4f961c4d0cc2f0427c1aba1c47d9118af1678b37a19b0d9ca448"   # frozen 2026-11-26
CODE_FILES = ("research/plan21.py", "research/plan20.py", "research/plan15.py", "research/live20.py")
LAPAZ = Q.LAPAZ

# ---------- the plan's numbers ----------
FIRST_MONTH, LAST_MONTH = "2026-12", "2028-11"          # section 1: 24 months
FREEZE_START = 600                                      # the job runs from 00:10 on the 1st
FREEZE_DAYS = 2
FREEZE_END = FREEZE_DAYS * 86400 - 60                   # the deadline: the 2nd at 23:59 La Paz (section 1)
SCORE_DAY = 8                                           # score from the 8th of M+1 00:00
SCREEN, CONFIRM = 0.005, 0.025
BOOT_DRAWS, PLACEBO_DRAWS, SEED = 20000, 20000, 21
MIN_BETS, MIN_DAYS = 300, 20                            # rain: 300 markets, 20 market days
MAX_OUTCOME_DROP, MAX_MISSING = 0.05, 0.20
SLOTS, MAX_REG_PER_MONTH, MAX_SUCCESSORS, REG_DAY = 6, 2, 2, 25
E_BOUND, E_ACTIVE, E_TOTAL = 200.0, 6, 12               # 1/0.005; at most 6 at a time and 12 in the programme
E_FRACTION = 0.5
FIT_MONTHS = 2
FIT_MIN_DAYS = 20                                       # S1/S2
RAIN_FIT_MARKETS, RAIN_FIT_DAYS = 300, 20               # S3/S4
PAPER_DAYS, PAPER_LAG = 42, 6 * 3600
WINDOW_SEC = 15 * 60
RAIN_STRATEGY = "forecast_alpha.rain.v3"
ALLOWED_V3 = ("v3@ecb9ddc276bf", "v3@eca51ea91f19")    # section 2, written literally; never another without amendment
JOIN_TOL = 5.0
V4_WINDOW = (50 * 60, 90 * 60)                          # v4_obs rows logged 00:50-01:30 UTC (both ends included)
CHEAP_GROUPS = ("crypto", "metals", "energy", "fx")
BTCETH = ("KXBTC15M", "KXETH15M")
REGISTERED_START = "2026-11-26T23:59:00-04:00"          # the starting candidates were fixed in the frozen plan


def cheap_max_loss():
    """L for 1-10c cheap sides: the top ask plus the largest whole-cent fee per contract in the band (about 0.11)."""
    return max(c / 100.0 + Q.fee_per_contract(c / 100.0) for c in range(1, 11))


L_CHEAP = round(cheap_max_loss(), 6)
STARTING = (
    dict(id="P20R-ALT", slot_name="S1", kind="p20ridge", params=dict(groups=list(CHEAP_GROUPS), exclude=list(BTCETH)),
         wait="plan20", L=L_CHEAP),
    dict(id="P20R-BTCETH", slot_name="S2", kind="p20ridge", params=dict(series=list(BTCETH)), wait="plan15", L=L_CHEAP),
    dict(id="RAIN-CAL", slot_name="S3", kind="rain_cal", params={}, wait="plans789"),
    dict(id="RAIN-MIX", slot_name="S4", kind="rain_mix", params={}, wait="plans789"),
)
KINDS = ("p20ridge", "rain_cal", "rain_mix")
REG_FIELDS = ("id", "registered", "origin", "first_month", "data", "fit", "rule", "statistic", "floors", "placebo",
              "eprocess", "reviewed", "kind", "params", "sha256")

VERDICT_LEAD = "screen pass: a lead, not a result"
VERDICT_NONE = "no edge shown"
NOT_TESTABLE = "not testable"
CONFIRMED = "confirmed (earns the paper stage)"
CONFIRMED_RAIN = "confirmed (earns only a new trading plan)"
NOT_CONFIRMED = "not confirmed"

RESULTS = os.path.join(HERE, "results")
OUT = os.path.join(RESULTS, "plan21")
DATA = os.path.join(HERE, "data", "plan21")
REPO = ROOT                                             # the git repository (registry history, trial/paper.db)
REGISTRY = os.path.join(HERE, "plan21_candidates.json")
PLAN15_SHA256 = "f185768108ae6bc324bad673f81b637374f5952b9984038bfbcf320090eae30d"   # PLAN15.md as frozen (CHANGELOG)
CHANGELOG = os.path.join(ROOT, "CHANGELOG.md")
TRIAL_DB = os.path.join(ROOT, "trial", "paper.db")


def identity_path():
    return os.path.join(RESULTS, "plan21_identity.json")


def freezes_path():
    return os.path.join(OUT, "freezes.jsonl")


def model_file(month, cid):
    return os.path.join(OUT, "models", month, "%s.json" % cid)


def score_file(month):
    return os.path.join(OUT, "scores", "%s.json" % month)


def report_file(month):
    return os.path.join(OUT, "report-%s.md" % month)


def paper_file(cid):
    return os.path.join(OUT, "paper-%s.json" % cid)


def ledger_path():
    return os.path.join(DATA, "ledger.jsonl")


def live20_dir():
    return os.environ.get("PLAN21_LIVE20") or L20.DATA


def now_ts():
    return time.time()


# ---------- months (La Paz) ----------
def ym(k):
    y, m = k.split("-")
    return int(y), int(m)


def add_month(k, n=1):
    y, m = ym(k)
    i = y * 12 + (m - 1) + n
    return "%04d-%02d" % (i // 12, i % 12 + 1)


def month_start(k):
    y, m = ym(k)
    return datetime(y, m, 1, tzinfo=LAPAZ).timestamp()


def month_of_ts(ts):
    d = datetime.fromtimestamp(ts, LAPAZ)
    return "%04d-%02d" % (d.year, d.month)


def month_days(k):
    y, m = ym(k)
    d, out = date(y, m, 1), []
    while d.month == m:
        out.append(d)
        d += timedelta(days=1)
    return out


def programme_months():
    out, k = [], FIRST_MONTH
    while k <= LAST_MONTH:
        out.append(k)
        k = add_month(k)
    return out


def freeze_open(k, now):
    """(True, None) inside M's freeze window, else (False, why)."""
    s = month_start(k)
    if now < s + FREEZE_START:
        return False, "the freeze of %s opens on its 1st at 00:10 La Paz" % k
    if now >= s + FREEZE_END:
        return False, "the freeze window of %s closed on its 2nd at 23:59 La Paz" % k
    return True, None


def freeze_deadline(k):
    return month_start(k) + FREEZE_END


def score_from(k):
    return month_start(add_month(k)) + (SCORE_DAY - 1) * 86400


def iso(ts):
    return datetime.fromtimestamp(ts, LAPAZ).isoformat()


def parse_iso(s):
    """ISO time with an offset -> epoch, or None (a time without an offset is refused, not guessed)."""
    try:
        d = datetime.fromisoformat(str(s))
    except (TypeError, ValueError):
        return None
    return d.timestamp() if d.tzinfo is not None else None


def file_sha(path):
    return Q.file_sha(path)


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


# ---------- identity, registry hash, CHANGELOG (section 9) ----------
def identity_now(root=ROOT):
    out = {PLAN: P.bytes_hash(os.path.join(root, *PLAN.split("/")))}
    out.update({f: P.file_hash(os.path.join(root, *f.split("/"))) for f in CODE_FILES})
    return out


def identity_problems(root=ROOT, path=None):
    rec, ok = P._read_json(path or identity_path())
    if not ok or not isinstance(rec, dict) or not isinstance(rec.get("identity"), dict):
        return ["no identity record (run identity first)" if ok and rec is None else "identity record damaged"]
    now = identity_now(root)
    bad = sorted(k for k, v in rec["identity"].items() if now.get(k) != v)
    if now.get(PLAN) != PLAN_SHA256:
        bad.append("research/PLAN21.md differs from its frozen SHA-256")
    return bad + P.plan7_problems(root)


def make_identity(root=ROOT, path=None, now=None):
    path = path or identity_path()
    if os.path.exists(path):
        return None, "already stored (%s); stored once" % path
    if P.bytes_hash(os.path.join(root, *PLAN.split("/"))) != PLAN_SHA256:
        return None, "research/PLAN21.md differs from its frozen SHA-256; nothing saved"
    p7 = P.plan7_problems(root)
    if p7:
        return None, "PLAN7's pinned functions differ (%s); nothing saved" % ", ".join(p7)
    rec = dict(plan=PLAN, plan_sha256=PLAN_SHA256, identity=identity_now(root), stored=iso(now or now_ts()))
    if any(v is None for v in rec["identity"].values()):
        return None, "a file could not be read; nothing saved"
    jsonio.save(path, rec)
    return rec, "identity stored: %s" % path


def changelog_text(path=None):
    try:
        with open(path or CHANGELOG, encoding="utf-8") as f:
            return f.read()
    except (OSError, ValueError):
        return ""


# ---------- start conditions (section 3; checked by code) ----------
def score_record(name, plan_sha, text=None):
    """(scored time, None) when research/results/<name> is a stored result under the frozen plan text (its
    plan_sha256, or for PLAN15, whose result file has none, its identity record's PLAN15.md hash) with a readable
    stored time, and its SHA-256 is recorded in CHANGELOG.md; else (None, why). Heading words are never read."""
    path = os.path.join(RESULTS, name)
    rec, ok = P._read_json(path)
    if not ok or not isinstance(rec, dict) or not rec.get("verdict") and not rec.get("tests"):
        return None, "no stored result %s" % name
    sha = rec.get("plan_sha256")
    if sha is None and name == "plan15_result.json":
        ident, iok = P._read_json(os.path.join(RESULTS, "plan15_identity.json"))
        if iok and isinstance(ident, dict) and rec.get("plan") == "research/PLAN15.md":
            sha = (ident.get("identity") or {}).get("file:research/PLAN15.md")
    if sha != plan_sha:
        return None, "%s was not scored under the frozen plan text" % name
    ts = parse_iso(rec.get("scored"))
    if ts is None:
        return None, "%s has no readable stored time" % name
    fsha = P.bytes_hash(path)
    text = changelog_text() if text is None else text
    if not fsha or fsha not in text:
        return None, "%s's SHA-256 (%s) is not recorded in CHANGELOG.md" % (name, fsha)
    return ts, None


def wait_plan20(text=None):
    ts, why = score_record("plan20_result.json", Q.PLAN_SHA256, text)
    return None if ts is not None else "waits for PLAN20's score (%s)" % why


def wait_plan15(month, text=None):
    ts, why = score_record("plan15_result.json", PLAN15_SHA256, text)
    if ts is None:
        return "waits for PLAN15's score (%s)" % why
    first = add_month(month_of_ts(ts))
    if month < first:
        return "first freeze no earlier than %s (the month after PLAN15's score, %s)" % (first, iso(ts)[:10])
    return None


def _look_final(prefix):
    """True when plan7/plan8 stored a final look: the look at 110, or a futility look at 60 that stopped the test."""
    r110, ok = P._read_json(os.path.join(RESULTS, "%s_score_110.json" % prefix))
    if ok and isinstance(r110, dict) and r110.get("verdict"):
        return True
    r60, ok = P._read_json(os.path.join(RESULTS, "%s_score_60.json" % prefix))
    return bool(ok and isinstance(r60, dict) and str(r60.get("verdict") or "").startswith("stop"))


def wait_plans789():
    missing = []
    if not _look_final("plan7"):
        missing.append("PLAN7")
    if not _look_final("plan8"):
        missing.append("PLAN8")
    r9, ok = P._read_json(os.path.join(RESULTS, "plan9_look110.json"))
    if not (ok and isinstance(r9, dict) and r9.get("look") == 110):
        missing.append("PLAN9")
    return ("waits for the final looks of %s" % ", ".join(missing)) if missing else None


def wait_of(c, month, text=None):
    w = c.get("wait")
    if w == "plan20":
        return wait_plan20(text)
    if w == "plan15":
        return wait_plan15(month, text)
    if w == "plans789":
        return wait_plans789()
    if c["kind"] in ("rain_cal", "rain_mix"):   # every rain candidate waits as S3/S4 do
        return wait_plans789()
    if c["kind"] == "p20ridge" and (set(c["params"].get("series") or []) & set(BTCETH)
                                    or "btceth" in (c["params"].get("groups") or [])):
        return wait_plan15(month, text)   # BTC/ETH data from Nov 2026 belong to PLAN15's check period
    return None


# ---------- the registry (section 4) ----------
def entry_sha(e):
    return hashlib.sha256(canon({k: v for k, v in e.items() if k != "sha256"}).encode("utf-8")).hexdigest()


def load_registry(path=None):
    """(entries, problem). A missing or damaged file, or one that is not {"candidates": [...]}, is a problem."""
    rec, ok = P._read_json(path or REGISTRY)
    if not ok or not isinstance(rec, dict) or not isinstance(rec.get("candidates"), list):
        return None, "the candidate registry %s is missing or damaged" % (path or REGISTRY)
    return rec["candidates"], None


def git(*args, binary=False):
    """Output of a read-only git command in the repository (REPO); raises on failure."""
    r = subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, text=not binary, check=True)
    return r.stdout


def shallow_problem():
    """None for a full clone; else why git history cannot be trusted (a shallow clone hides old commits: fail closed)."""
    try:
        out = git("rev-parse", "--is-shallow-repository").strip()
    except (OSError, subprocess.CalledProcessError) as ex:
        return "git could not read the repository (%s)" % str(ex)[:80]
    return "the repository is a shallow clone (its history is cut)" if out == "true" else None


def registry_rel(path=None):
    rel = os.path.relpath(os.path.abspath(path or REGISTRY), os.path.abspath(REPO))
    if rel.startswith(".."):
        raise ValueError("the registry is outside the repository")
    return rel.replace(os.sep, "/")


def git_first_commit(e, path=None):
    """Commit time (epoch) of the first commit of the registry that contains the entry (found by its sha256), or
    None when it was never committed (or git cannot say)."""
    if shallow_problem():
        return None
    try:
        out = git("log", "--reverse", "--format=%cI", "-S%s" % e.get("sha256"), "--", registry_rel(path))
    except (OSError, ValueError, subprocess.CalledProcessError):
        return None
    for ln in out.splitlines():
        t = parse_iso(ln.strip())
        if t is not None:
            return t
    return None


def registry_history_problems(path=None):
    """[] when every committed version of the registry, and the working copy, keeps every earlier version's entries
    unchanged and in order (append-only over the whole history); fails closed when git cannot read it."""
    sp = shallow_problem()
    if sp:
        return ["the registry's git history could not be read (%s)" % sp]
    try:
        rel = registry_rel(path)
        shas = git("log", "--reverse", "--format=%H", "--", rel).split()
        versions = []
        for h in shas:
            try:
                versions.append((h[:12], json.loads(git("show", "%s:%s" % (h, rel)))))
            except subprocess.CalledProcessError:
                versions.append((h[:12], dict(candidates=[])))   # the file deleted in that commit
    except (OSError, ValueError, subprocess.CalledProcessError) as ex:
        return ["the registry's git history could not be read (%s)" % str(ex)[:120]]
    cur, prob = load_registry(path)
    if prob:
        return [prob]
    versions.append(("working copy", dict(candidates=cur)))
    prev = []
    for name, v in versions:
        ents = [canon(e) for e in (v.get("candidates") if isinstance(v, dict) else None) or []]
        if ents[:len(prev)] != prev:
            return ["the registry is not append-only (%s changed or removed an earlier entry)" % name]
        prev = ents
    return []


def registry_problems(path=None, text=None):
    """Problems that stop the cycle: an unreadable registry, a registry whose SHA-256 is not in CHANGELOG.md, or a
    history in which an entry was ever edited or removed."""
    path = path or REGISTRY
    ents, prob = load_registry(path)
    if prob:
        return [prob]
    sha = P.bytes_hash(path)
    text = changelog_text() if text is None else text
    if not sha or sha not in text:
        return ["the registry's SHA-256 (%s) is not recorded in CHANGELOG.md" % sha]
    return registry_history_problems(path)


def validate_registry(entries, committed=None):
    """(valid candidates in registration order, {id: why rejected}). Never edits anything. The registration time is
    the first commit that contains the entry (committed(entry) -> epoch or None; git by default): an entry not
    committed yet, or first committed after the 25th of the month before its first month, is rejected."""
    committed = committed or git_first_commit
    start_ids = {c["id"] for c in STARTING}
    valid, bad, seen, per_month, succ = [], {}, set(), {}, {}
    known = {c["id"]: c for c in STARTING}
    for e in entries:
        cid = e.get("id") if isinstance(e, dict) else None
        if not isinstance(cid, str) or not cid:
            bad["entry %d" % (len(valid) + len(bad) + 1)] = "no id"
            continue
        why = None
        miss = [k for k in REG_FIELDS if k not in e]
        reg = committed(e) if not [k for k in REG_FIELDS if k not in e] else None
        fm = e.get("first_month")
        origin = e.get("origin")
        if miss:
            why = "missing fields: %s" % ", ".join(miss)
        elif cid in seen or cid in start_ids:
            why = "id reused"
        elif e.get("sha256") != entry_sha(e):
            why = "sha256 differs from the definition"
        elif parse_iso(e.get("registered")) is None:
            why = "registered is not a La Paz time with its offset"
        elif reg is None:
            why = "not committed to the repository yet (the registration time is the first commit holding it)"
        elif not (origin == "user" or (isinstance(origin, str) and re.fullmatch(r"report-[0-9]{4}-[0-9]{2}", origin))):
            why = "origin must be exactly \"user\" or \"report-YYYY-MM\""
        elif not (isinstance(fm, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}", fm)) or fm < FIRST_MONTH or fm > LAST_MONTH:
            why = "first_month outside the programme"
        elif reg >= datetime(*ym(add_month(fm, -1)), REG_DAY + 1, tzinfo=LAPAZ).timestamp():
            why = "committed after the 25th of the month before its first month"
        elif not str(e.get("reviewed") or "").strip():
            why = "no statistics review recorded"
        else:
            rm = month_of_ts(reg)
            if per_month.get(rm, 0) >= MAX_REG_PER_MONTH:
                why = "more than 2 registrations in %s" % rm
            om = re.fullmatch(r"report-([0-9]{4}-[0-9]{2})", origin)
            if why is None and om and fm < add_month(om.group(1), 2):
                why = "an idea from report %s is scored from %s at the earliest" % (om.group(1), add_month(om.group(1), 2))
            sup = e.get("supersedes")
            if why is None and sup is not None:
                if sup not in known:
                    why = "supersedes an unknown candidate"
                else:
                    root = known[sup].get("root", sup)
                    if succ.get(root, 0) >= MAX_SUCCESSORS:
                        why = "more than 2 successors of %s" % root
            if why is None and e.get("kind") not in KINDS:
                why = "kind %r is not implemented (needs a code amendment)" % e.get("kind")
        seen.add(cid)
        if why:
            bad[cid] = why
            continue
        per_month[month_of_ts(reg)] = per_month.get(month_of_ts(reg), 0) + 1
        c = dict(id=cid, kind=e["kind"], params=e.get("params") or {}, first_month=fm, registered=reg,
                 supersedes=e.get("supersedes"), L=(e.get("eprocess") or {}).get("L"), sha256=e["sha256"])
        if c["kind"] == "p20ridge" and not (isinstance(c["L"], (int, float)) and c["L"] > 0):
            bad[cid] = "a 15-minute candidate needs eprocess.L > 0"
            continue
        if e.get("supersedes"):
            root = known[e["supersedes"]].get("root", e["supersedes"])
            c["root"] = root
            succ[root] = succ.get(root, 0) + 1
        known[cid] = c
        valid.append(c)
    return valid, bad


def candidates(path=None):
    """(every runnable candidate in priority order, rejected entries)."""
    ents, prob = load_registry(path)
    if prob:
        return None, {"registry": prob}
    valid, bad = validate_registry(ents, lambda e: git_first_commit(e, path))
    start = [dict(c, first_month=FIRST_MONTH, registered=parse_iso(REGISTERED_START)) for c in STARTING]
    return start + valid, bad


# ---------- freezes.jsonl ----------
def freeze_rows():
    return [r for r in jsonio.lines(freezes_path()) if isinstance(r, dict)]


def slots_row(month, rows=None):
    for r in (rows if rows is not None else freeze_rows()):
        if r.get("kind") == "slots" and r.get("month") == month:
            return r
    return None


def freeze_row(month, cid, rows=None):
    for r in (rows if rows is not None else freeze_rows()):
        if r.get("kind") == "freeze" and r.get("month") == month and r.get("id") == cid:
            return r
    return None


def append_row(row):
    L20.append_rows(freezes_path(), [row])


# ---------- history from stored scores ----------
def stored_scores(before_ts=None):
    """[(month, score dict)] in month order; only scores recorded before before_ts when it is given."""
    out = []
    for k in programme_months():
        rec, ok = P._read_json(score_file(k))
        if ok and isinstance(rec, dict) and rec.get("month") == k:
            if before_ts is None or (parse_iso(rec.get("scored")) or 1e18) < before_ts:
                out.append((k, rec))
    return out


def history(scores):
    """Per candidate: scored months, screening passes, pending confirmation month, confirmations, confirmed."""
    h = {}
    for k, s in scores:
        st = parse_iso(s.get("scored"))
        for t in s.get("tests") or []:
            e = h.setdefault(t["id"], dict(months=[], passes=[], pending=None, confirmations=[], confirmed=None,
                                           confirm_failed=[]))
            e["months"].append(dict(month=k, mean=t.get("mean"), screen_pass=bool(t.get("screen_pass")),
                                    role=t.get("role")))
            if t.get("role") == "confirmation":
                e["confirmations"].append(dict(month=k, passed=bool(t.get("confirmed"))))
                if t.get("confirmed"):
                    e["confirmed"] = dict(month=k, recorded=st)
                else:
                    e["confirm_failed"].append(k)
                e["pending"] = None
            if t.get("screen_pass") or t.get("eprocess_crossed"):
                e["passes"].append(dict(month=k, recorded=st, how="eprocess" if t.get("eprocess_crossed") and not
                                        t.get("screen_pass") else "screen"))
                if e["pending"] is None and e["confirmed"] is None and t.get("role") != "confirmation":
                    e["pending"] = add_month(month_of_ts(st))
    return h


def retired_at(c, month, hist):
    """Why the candidate is retired at month's freeze, or None (scores recorded before that freeze only)."""
    e = hist.get(c["id"])
    if e:
        means = [x for x in e["months"] if x["mean"] is not None]
        if len(means) >= 3 and all(x["mean"] <= 0 for x in means[-3:]):
            return "3 scored months in a row with a mean at or below zero (to %s)" % means[-1]["month"]
        last_pass = max([p["month"] for p in e["passes"]] or [""])
        since = len([x for x in means if x["month"] > last_pass])
        if since >= 6:
            return "6 scored months without a screening pass"
    return None


def superseded_at(c, month, cands):
    for o in cands:
        if o.get("supersedes") == c["id"] and o["first_month"] <= month:
            return "superseded by %s from %s" % (o["id"], o["first_month"])
    return None


def plan_slots(month, cands, hist, text=None):
    """(slot holders [(id, role)], waiting {id: why}) for month M, from data that exist before its freeze."""
    eligible, waiting = [], {}
    for c in cands:
        e = hist.get(c["id"]) or {}
        if c["first_month"] > month:
            continue
        if e.get("confirmed"):
            waiting[c["id"]] = "confirmed in %s (paper stage)" % e["confirmed"]["month"]
            continue
        why = None if e.get("pending") is not None else (retired_at(c, month, hist) or superseded_at(c, month, cands))
        if why:
            waiting[c["id"]] = "retired: " + why
            continue
        w = wait_of(c, month, text)
        if w:
            waiting[c["id"]] = w
            continue
        role = "confirmation" if e.get("pending") is not None and e["pending"] <= month else "screen"
        eligible.append((c["id"], role))
    first = [x for x in eligible if x[1] == "confirmation"] + [x for x in eligible if x[1] != "confirmation"]
    for cid, _ in first[SLOTS:]:
        waiting[cid] = "no slot this month (at most 6)"
    return first[:SLOTS], waiting


# ---------- 15-minute data (live20's files) ----------
_BUNDLES = {}


def load_results20():
    try:
        r = jsonio.load(os.path.join(live20_dir(), "results.json"), {})
        return r if isinstance(r, dict) else {}
    except (OSError, ValueError):
        return {}


def bundle(series, d):
    p = os.path.join(live20_dir(), "candles", series, "%s.json.gz" % d.isoformat())
    if p not in _BUNDLES:
        ms = {}
        if os.path.exists(p):
            try:
                with gzip.open(p, "rt", encoding="utf-8") as f:
                    j = json.load(f)
                if isinstance(j, dict) and isinstance(j.get("markets"), dict):
                    ms = j["markets"]
            except (OSError, ValueError, EOFError):
                ms = {}
        _BUNDLES[p] = ms
    return _BUNDLES[p]


def candle_entry(series, ticker, close):
    e = bundle(series, Q.lapaz_date(close)).get(ticker)
    if isinstance(e, dict) and isinstance(e.get("candlesticks"), list):
        return e
    p = os.path.join(live20_dir(), "candles", series, "%s.json" % ticker)   # the old one-file-a-market cache
    if os.path.exists(p):
        try:
            j = jsonio.load(p)
            if isinstance(j, dict) and isinstance(j.get("candlesticks"), list):
                return j
        except (OSError, ValueError):
            pass
    return None


def series_groups():
    srec = Q.load_series()
    return {} if srec is None else {s["ticker"]: s["group"] for s in srec["series"]}


def series_of_candidate(c, groups):
    p = c["params"]
    if p.get("series"):
        return sorted(set(p["series"]))
    gs = set(p.get("groups") or [])
    ex = set(p.get("exclude") or [])
    return sorted(s for s, g in groups.items() if g in gs and s not in ex)


def known_markets(series, lo, hi, res):
    """{ticker: (series, close)} of every market of the series closing in [lo, hi): live20's results and candles."""
    out = {}
    ss = set(series)
    for t, r in res.items():
        s = t.split("-")[0]
        c = r.get("close") if isinstance(r, dict) else None
        if s in ss and isinstance(c, (int, float)) and lo <= c < hi:
            out[t] = (s, int(c))
    d, last = Q.lapaz_date(lo), Q.lapaz_date(hi - 1)
    while d <= last:
        for s in series:
            for t, e in bundle(s, d).items():
                c = e.get("close") if isinstance(e, dict) else None
                if isinstance(c, (int, float)) and lo <= c < hi:
                    out.setdefault(t, (s, int(c)))
        d += timedelta(days=1)
    return out


def market_dict(t, close, res_e, cand):
    o = close - WINDOW_SEC
    return dict(ticker=t, close=close, open=o, result=res_e["result"], c=Q.parse_candles(cand["candlesticks"], o))


def fit_windows(series, lo, hi, cutoff, groups):
    """Windows for a fit: only markets whose yes/no result was settled and whose candles were fetched before cutoff."""
    res = load_results20()
    w, left_out = {}, 0
    for t, (s, c) in known_markets(series, lo, hi, res).items():
        r, e = res.get(t), candle_entry(s, t, c)
        ok = (isinstance(r, dict) and r.get("result") in ("yes", "no") and isinstance(r.get("settled_ts"), (int, float))
              and r["settled_ts"] < cutoff and e is not None and isinstance(e.get("fetched"), (int, float))
              and e["fetched"] < cutoff and e["candlesticks"] and c <= cutoff)
        if not ok:
            left_out += 1
            continue
        w.setdefault((c, s), []).append(market_dict(t, c, r, e))
    out = [(Q.lapaz_date(c), s, groups.get(s, "other"), c, sorted(ms, key=lambda m: m["ticker"]))
           for (c, s), ms in sorted(w.items())]
    return out, left_out


def score_windows(series, month, groups, res=None):
    """Scored windows of M (first decision moment after M's freeze, close inside M) and the drop counts."""
    res = load_results20() if res is None else res
    lo, hi = month_start(month), month_start(add_month(month))
    w = {}
    for t, (s, c) in known_markets(series, lo, hi, res).items():
        if c - WINDOW_SEC + 60 > lo:
            w.setdefault((c, s), []).append(t)
    drops = dict(markets=0, scalar_or_void=0, unresolved=0, windows=0, windows_no_candles=0, windows_unresolved=0)
    out = []
    for (c, s) in sorted(w):
        tickers = sorted(w[(c, s)])
        drops["windows"] += 1
        drops["markets"] += len(tickers)
        rs = [res.get(t) for t in tickers]
        if any(not (isinstance(r, dict) and r.get("result")) for r in rs):
            drops["windows_unresolved"] += 1
            drops["unresolved"] += len(tickers)
            continue
        cands = [candle_entry(s, t, c) for t in tickers]
        if any(e is None or not e["candlesticks"] for e in cands):
            drops["windows_no_candles"] += 1
            continue
        ms = []
        for t, r, e in zip(tickers, rs, cands):
            if r["result"] not in ("yes", "no"):
                drops["scalar_or_void"] += 1
                continue
            ms.append(market_dict(t, c, r, e))
        out.append((Q.lapaz_date(c), s, groups.get(s, "other"), c, ms))
    return out, drops


def gap_windows(series, month=None, known=(), lo=None, hi=None, in_scope=None):
    """Missing windows from live20's gaps: 15-minute slots (closing in [lo, hi); by default month M's, after its
    freeze) with no snapshot row at all, counted once for each candidate series with a known window that La Paz day
    and no known window in that slot. in_scope(close) says which slots count (default: first decision after lo)."""
    if month is not None:
        lo, hi = month_start(month), month_start(add_month(month))
    in_scope = in_scope or (lambda c: c - WINDOW_SEC + 60 > lo)
    key = (live20_dir(), lo, hi)
    minutes = _GAP_CACHE.get(key)
    if minutes is None:
        minutes = _GAP_CACHE[key] = snapshot_minutes(lo, hi)
    days = {}
    for (c, s) in known:
        days.setdefault(Q.lapaz_date(c), set()).add(s)
    n = 0
    c = int(lo // WINDOW_SEC) * WINDOW_SEC + WINDOW_SEC
    while c < hi:
        if in_scope(c) and not any(m in minutes for m in range(c - WINDOW_SEC, c, 60)):
            for s in days.get(Q.lapaz_date(c), ()):
                if s in series and (c, s) not in known:
                    n += 1
        c += WINDOW_SEC
    return n


_GAP_CACHE = {}


def snapshot_minutes(lo, hi):
    """The minute boundaries in [lo - 15 minutes, hi) at which live20 logged at least one snapshot row."""
    minutes = set()
    first = datetime.fromtimestamp(lo - WINDOW_SEC, timezone.utc).strftime("%Y%m%d")
    last = datetime.fromtimestamp(hi, timezone.utc).strftime("%Y%m%d")
    files = {}   # live20's snapshot names (its SNAP_NAME pattern), only the range's UTC days
    for f in glob.glob(os.path.join(live20_dir(), "snap-*.jsonl*")):
        m = L20.SNAP_NAME.match(os.path.basename(f))
        if m:
            files.setdefault(m.group(1), []).append(f)
    for d in sorted(k for k in files if first <= k <= last):
        for f in files[d]:
            try:
                for r in L20._read_lines(f):
                    mi = r.get("minute") if isinstance(r, dict) else None
                    if isinstance(mi, (int, float)) and lo - WINDOW_SEC <= mi < hi:
                        minutes.add(int(mi) // 60 * 60)
            except (OSError, EOFError):
                continue   # an unreadable file counts as no rows (its minutes are gaps)
    return minutes


def collect(windows, model):
    """PLAN20's collect() for forward windows (plan20.collect refuses closes after 2026-10-31): the rule's bets (one per
    window per series, first pass that fills), every filled cheap chance (placebo pools) and counts."""
    bets, cands = [], []
    cnt = dict(windows=0, windows_with_bet=0, chances=0, passed=0)
    for day, s, g, close, ms in windows:
        cnt["windows"] += 1
        got = None
        for m, mk, side, f in Q.chances(ms, dict(series=s, group=g)):
            y = Q.y_of(mk)
            if y is None:
                continue
            cnt["chances"] += 1
            d = Q.decide(model, f)
            win = Q.wins(side, y)
            price, _ = Q.fill(mk.get("c") or {}, m, side)
            row = None
            if price is not None:
                row = Q.bet_row(day, s, g, m, side, f["ask"], price, win, d["p"], mk["ticker"])
                row.update(move=Q.move3(f["d3"]), hour=f["hour_band"])
                cands.append(row)
            if got is not None or not d["bet"]:
                continue
            cnt["passed"] += 1
            if row is not None:
                got = row
        if got is not None:
            bets.append(got)
            cnt["windows_with_bet"] += 1
    return bets, cands, cnt


# ---------- the ridge fit (PLAN20 section 4's procedure; sparse rows, plain Python) ----------
K_CONT = len(Q.CONT)


def sparse_rows(windows):
    """[(day, cont values (CONT), [indices of the other nonzero design columns with their values], win)] and the
    series list, for every chance with a yes/no result. Column order is plan20.design_row's."""
    rows = []
    for day, s, g, close, ms in windows:
        for m, mk, side, f in Q.chances(ms, dict(series=s, group=g)):
            y = Q.y_of(mk)
            if y is not None:
                rows.append((day, f, Q.wins(side, y)))
    series_list = sorted({r[1]["series"] for r in rows})
    out = []
    for day, f, win in rows:
        d = Q.design_row(f, series_list)
        out.append((day, tuple(d[:K_CONT]), tuple((j, v) for j, v in enumerate(d[K_CONT:], K_CONT) if v != 0.0), win))
    return out, series_list


def _z_rows(rows, mu, sd):
    """Each row as [(weight index, value)] with the intercept (index 0) and the standardised continuous columns."""
    out = []
    for _, cont, rest, _ in rows:
        z = [(0, 1.0)] + [(j + 1, (v - mu[j]) / sd[j]) for j, v in enumerate(cont)]
        z += [(j + 1, v) for j, v in rest]
        out.append(z)
    return out


def _loss_sparse(Z, Y, w, lam):
    s = 0.0
    for z, y in zip(Z, Y):
        t = sum(w[i] * v for i, v in z)
        s += (math.log1p(math.exp(-abs(t))) + max(t, 0.0)) - y * t
    return s / len(Y) + 0.5 * lam * sum(b * b for b in w[1:])


def newton_sparse(Z, Y, lam, k, steps=Q.MAX_STEPS, tol=1e-10):
    """plan20._newton_py on sparse rows: the same objective, Newton step, step halving and stopping rule."""
    n = len(Y)
    w = [0.0] * k
    cur = _loss_sparse(Z, Y, w, lam)
    for it in range(steps):
        g = [0.0] * k
        H = [[0.0] * k for _ in range(k)]
        for z, y in zip(Z, Y):
            p = P7.sigmoid(sum(w[i] * v for i, v in z))
            r, v = p - y, p * (1 - p)
            for a, (i, xi) in enumerate(z):
                g[i] += r * xi
                vi = v * xi
                Hi = H[i]
                for j, xj in z[a:]:
                    Hi[j] += vi * xj
        for i in range(k):   # rows hold indices in increasing order, so only the upper triangle (i <= j) is filled
            g[i] /= n
            for j in range(i, k):
                H[i][j] /= n
                H[j][i] = H[i][j]
        for i in range(1, k):
            g[i] += lam * w[i]
            H[i][i] += lam
        step = P._solve(H, [-v for v in g])
        if step is None:
            return None
        t = 1.0
        while True:
            nw = [a + t * s for a, s in zip(w, step)]
            nl = _loss_sparse(Z, Y, nw, lam)
            if nl <= cur + 1e-15 or t < 1e-6:
                break
            t /= 2
        w, cur = nw, nl
        if max(abs(t * s) for s in step) < tol:
            return w, it + 1
    return None


def ridge_sparse(rows, lam, width):
    """(intercept, slopes, means, sds, steps) or None, as plan20.ridge_fit (backend python) on the same rows."""
    X = [r[1] for r in rows]
    mu, sd = Q.standardise(X, K_CONT)
    got = newton_sparse(_z_rows(rows, mu, sd), [r[3] for r in rows], lam, width + 1)
    if got is None:
        return None
    w, steps = got
    return w[0], w[1:], mu, sd, steps


def log_loss_sparse(model, rows):
    s = 0.0
    for _, cont, rest, y in rows:
        z = model["intercept"] + sum(c * (v - m) / d for c, v, m, d in zip(model["coef"], cont, model["mean"], model["sd"]))
        z += sum(model["coef"][j] * v for j, v in rest)
        p = min(1 - 1e-15, max(1e-15, P7.sigmoid(z)))
        s -= y * math.log(p) + (1 - y) * math.log(1 - p)
    return s / len(rows)


_CV = {}


def _cv_task(args):
    lam, f = args
    rows, folds, width = _CV["rows"], _CV["folds"], _CV["width"]
    tr = [r for r in rows if folds[r[0]] != f]
    te = [r for r in rows if folds[r[0]] == f]
    if not tr or not te:
        return lam, f, None
    got = ridge_sparse(tr, lam, width)
    if got is None:
        return lam, f, None
    return lam, f, log_loss_sparse(dict(intercept=got[0], coef=got[1], mean=got[2], sd=got[3]), te)


def cross_validate(rows, width, workers=None, log=None):
    """plan20.cross_validate on sparse rows: 13 strengths x 5 day-grouped folds; the lowest mean log-loss wins and a
    tie goes to the larger strength. Folds run in parallel processes when the system forks (same numbers)."""
    folds = Q.fold_of([r[0] for r in rows])
    tasks = [(lam, f) for lam in Q.STRENGTHS for f in range(Q.FOLDS)]
    _CV.update(rows=rows, folds=folds, width=width)
    got = None
    workers = workers if workers is not None else (os.cpu_count() or 1)
    if workers > 1:
        try:
            import multiprocessing
            ctx = multiprocessing.get_context("fork")
            with ctx.Pool(min(workers, len(tasks))) as pool:
                got = pool.map(_cv_task, tasks, chunksize=1)
        except (ImportError, ValueError, OSError):
            got = None
    if got is None:
        got = [_cv_task(t) for t in tasks]
    by = {(lam, f): v for lam, f, v in got}
    table = []
    for lam in Q.STRENGTHS:
        losses = [by[(lam, f)] for f in range(Q.FOLDS)]
        ok = [v for v in losses if v is not None]
        table.append(dict(strength=lam, fold_losses=losses, mean=(sum(ok) / len(ok)) if len(ok) == Q.FOLDS else None))
        if log:
            log("PLAN21 fit: strength %.4g mean log-loss %s" % (lam, table[-1]["mean"]))
    best = None
    for e in table:
        if e["mean"] is not None and (best is None or e["mean"] <= best["mean"] + 1e-15):
            best = e
    _CV.clear()
    return best, table


def rows_hash(items):
    h = hashlib.sha256()
    for x in items:
        h.update(canon(x).encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()


def fit_p20ridge(c, month, cutoff, workers=None, log=print):
    """S1/S2's fit: PLAN20's ridge procedure on the two whole calendar months before the freeze (dict or why)."""
    groups = series_groups()
    if not groups:
        return None, "no PLAN20 series table"
    series = series_of_candidate(c, groups)
    lo, hi = month_start(add_month(month, -FIT_MONTHS)), month_start(month)
    windows, left = fit_windows(series, lo, hi, cutoff, groups)
    rows, series_list = sparse_rows(windows)
    days = sorted({r[0] for r in rows})
    if len(days) < FIT_MIN_DAYS:
        return None, "sits out: %d fit days (at least %d needed)" % (len(days), FIT_MIN_DAYS)
    width = len(Q.input_names(series_list))
    best, table = cross_validate(rows, width, workers, log)
    if best is None:
        return None, "sits out: cross-validation failed for every strength"
    got = ridge_sparse(rows, best["strength"], width)
    if got is None:
        return None, "sits out: the final fit did not converge"
    b0, b, mu, sd, steps = got
    model = dict(inputs=Q.input_names(series_list), continuous=list(Q.CONT), series=series_list, groups=list(Q.GROUPS),
                 mean=mu, sd=sd, intercept=b0, coef=b, strength=best["strength"], cv=table, steps=steps,
                 rows=len(rows), days=len(days), wins=int(sum(r[3] for r in rows)), markets_left_out=left,
                 scored_series=series, fit_rows_sha256=rows_hash([(r[0].isoformat(), r[1], r[2], r[3]) for r in rows]),
                 rule="PLAN20: bet when p >= ask + whole-cent fee per contract + 0.01, one bet per window per series",
                 plan20_sha256=Q.PLAN_SHA256)
    return model, None


# ---------- rain data (trial/paper.db, read-only) ----------
def trial_db_at(cutoff):
    """(path to trial/paper.db as committed at or before cutoff, commit SHA): the file is read from git into a temporary
    copy (never written back). Tests replace this function."""
    sp = shallow_problem()
    if sp:
        raise RuntimeError(sp)
    iso_utc = datetime.fromtimestamp(cutoff, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sha = git("rev-list", "-1", "--before=%s" % iso_utc, "HEAD", "--", "trial/paper.db").strip()
    if not sha:
        raise RuntimeError("no commit of trial/paper.db at or before %s" % iso_utc)
    blob = git("show", "%s:trial/paper.db" % sha, binary=True)
    fd, path = tempfile.mkstemp(prefix="plan21_trial_", suffix=".db")
    with os.fdopen(fd, "wb") as f:
        f.write(blob)
    return path, sha


def trial_db_now():
    """(path, commit SHA of HEAD or None) of the working copy's trial/paper.db (the score's data)."""
    return TRIAL_DB, head_sha()


def head_sha():
    try:
        return git("rev-parse", "HEAD").strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def rain_rows(path, kind, cutoff=None):
    """Rain rows from trial/paper.db (read-only): [dict(ticker, day, ts, mid, fc, result, recorded)] and the counts of
    rows left out. kind "obs": v3 rain obs joined to their decision row (section 2's join and versions); kind "v4":
    v4_obs logged 00:50-01:30 UTC. Results from market_results; with cutoff, only results recorded before it."""
    c = tdb.connect_ro(path)
    try:
        res = {t: (r, ts) for t, r, ts in c.execute("select ticker, result, recorded_ts from market_results")}
        out, counts = [], dict(join_failed=0, other_version=0, outside_window=0, no_inputs=0)
        if kind == "obs":
            dec = {}
            for t, ts, mv in c.execute("select ticker, ts, model_version from decisions where strategy_id = ? "
                                       "order by ticker, ts", (RAIN_STRATEGY,)):
                dec.setdefault(t, (ts, mv))
            q = c.execute("select ticker, ts, fc, mid from obs where version = 'v3' and market_type = 'rain'")
            for t, ts, fc, mid in q:
                d = dec.get(t)
                if d is None or ts is None or abs(d[0] - ts) > JOIN_TOL:
                    counts["join_failed"] += 1
                    continue
                if d[1] not in ALLOWED_V3:
                    counts["other_version"] += 1
                    continue
                out.append(dict(ticker=t, ts=ts, fc=fc, mid=mid))
        else:
            for t, ts, fc, mid in c.execute("select ticker, ts, fc, mid from v4_obs"):
                if ts is None:
                    counts["no_inputs"] += 1
                    continue
                sec = int(ts) % 86400
                if not (V4_WINDOW[0] <= sec <= V4_WINDOW[1]):
                    counts["outside_window"] += 1
                    continue
                out.append(dict(ticker=t, ts=ts, fc=fc, mid=mid))
    finally:
        c.close()
    keep = []
    for r in out:
        r["day"] = market_day(r["ticker"])
        rr = res.get(r["ticker"])
        r["result"], r["recorded"] = (rr[0], rr[1]) if rr else (None, None)
        if r["day"] is None or r["fc"] is None or r["mid"] is None:
            counts["no_inputs"] += 1
            continue
        if cutoff is not None and (r["recorded"] is None or r["recorded"] >= cutoff or r["ts"] >= cutoff):
            continue
        keep.append(r)
    return keep, counts


def logistic(X, Y):
    """Plain logistic regression by Newton's method (plan20's solver with no penalty): (weights, steps) or None."""
    return Q._newton_py(X, Y, 0.0)


def rain_x(r, kind):
    if kind == "rain_cal":
        return [P7.logit(P7.clip(r["fc"]))]
    return [P7.logit(P7.clip(r["mid"])), P7.logit(P7.clip(r["fc"]))]


def fit_rain(c, month, cutoff):
    """S3/S4's fit on the two months of market days before the freeze (and S4's mid-only control)."""
    path, sha = trial_db_at(cutoff)
    kind = "obs" if c["kind"] == "rain_cal" else "v4"
    try:
        rows, counts = rain_rows(path, kind, cutoff)
    finally:
        if os.path.basename(path).startswith("plan21_trial_"):
            try:
                os.remove(path)
            except OSError:
                pass
    first, last = month_days(add_month(month, -FIT_MONTHS))[0], month_days(add_month(month, -1))[-1]
    rows = [r for r in rows if first <= r["day"] <= last and r["result"] in ("yes", "no")]
    days = sorted({r["day"] for r in rows})
    if len(rows) < RAIN_FIT_MARKETS or len(days) < RAIN_FIT_DAYS:
        return None, "sits out: %d markets on %d market days (at least %d and %d)" % (
            len(rows), len(days), RAIN_FIT_MARKETS, RAIN_FIT_DAYS), sha
    Y = [1.0 if r["result"] == "yes" else 0.0 for r in rows]
    got = logistic([rain_x(r, c["kind"]) for r in rows], Y)
    if got is None:
        return None, "sits out: the fit did not converge", sha
    model = dict(kind=c["kind"], coef=got[0], steps=got[1], rows=len(rows), days=len(days), wins=int(sum(Y)),
                 left_out=counts, clip=P.PLAN7_EPS,
                 fit_rows_sha256=rows_hash([(r["ticker"], r["fc"], r["mid"], r["result"]) for r in rows]))
    if c["kind"] == "rain_mix":
        g0 = logistic([[P7.logit(P7.clip(r["mid"]))] for r in rows], Y)
        if g0 is None:
            return None, "sits out: the control fit did not converge", sha
        model["control"] = g0[0]
    return model, None, sha


def rain_q(model, r):
    w = model["coef"]
    x = rain_x(r, model["kind"])
    return P7.sigmoid(w[0] + sum(a * b for a, b in zip(w[1:], x)))


def rain_q0(model, r):
    w = model["control"]
    return P7.sigmoid(w[0] + w[1] * P7.logit(P7.clip(r["mid"])))


# ---------- the checks (section 5) ----------
def day_series(values):
    """{day: mean} of [(day, value)]."""
    d = {}
    for k, v in values:
        s = d.setdefault(k, [0.0, 0])
        s[0] += v
        s[1] += 1
    return {k: s[0] / s[1] for k, s in d.items()}


def t_check(dm):
    vals = [dm[k] for k in sorted(dm)]
    m, se = P7.mean_se(vals)
    if m is None:
        return dict(mean=m, se=se, days=len(vals), t=None, df=None, p_t=None)
    t = m / se if se > 0 else (float("inf") if m > 0 else float("-inf"))
    p = P.p_one_sided(t, len(vals) - 1) if math.isfinite(t) else (0.0 if t > 0 else 1.0)
    return dict(mean=m, se=se, days=len(vals), t=t if math.isfinite(t) else None, df=len(vals) - 1, p_t=p)


def boot_check(dm, period):
    return Q.boot_p([dict(day=k, x=v) for k, v in dm.items()], period, key="x", draws=BOOT_DRAWS, seed=SEED)


def judge(tr, ps, level, n, days, drops, unit="bets", floor_n=MIN_BETS, floor_days=MIN_DAYS):
    """Not testable reason or None, the combined p (the largest), and passed at level."""
    why = None
    if drops.get("outcome_share", 0) > MAX_OUTCOME_DROP:
        why = "more than 5%% of markets dropped for an outcome-dependent reason (%.1f%%)" % (100 * drops["outcome_share"])
    elif drops.get("missing_share", 0) > MAX_MISSING:
        why = "more than 20%% missing (%.1f%%)" % (100 * drops["missing_share"])
    elif n < floor_n or days < floor_days:
        why = "fewer than %d %s or %d days" % (floor_n, unit, floor_days)
    elif tr.get("p_t") is None:
        why = "no day-mean standard error"
    if why:
        return why, None, False
    p = max([tr["p_t"]] + [1.0 if v is None else v for v in ps])
    return None, p, p <= level + 1e-15


def test_15(bets, cands, period, drops, level):
    dm = day_series([(b["day"], b["profit"]) for b in bets])
    tr = t_check(dm)
    st = Q.describe(bets)
    out = dict(stats=st, t=tr, days=sorted(dm), day_values={k.isoformat(): v for k, v in dm.items()}, drops=drops)
    why, p, ok = judge(tr, [], level, len(bets), len(dm), drops, "bets")
    if why is None:
        pb = boot_check(dm, period)
        pp = Q.placebo_p(bets, cands, sum(b["profit"] for b in bets) / len(bets), draws=PLACEBO_DRAWS, seed=SEED)
        pt = Q.pb_tail(bets)
        out["checks"] = dict(p_t=tr["p_t"], p_boot=pb, p_placebo=pp, p_poisson_binomial=pt)
        why, p, ok = judge(tr, [pb, pp, pt], level, len(bets), len(dm), drops, "bets")
    out.update(not_testable=why, p=p, passed=ok, mean=tr["mean"])
    return out


def test_rain(rows, key_q, key_ref, period, drops, level):
    """x = Brier(ref) - Brier(q) per market, day means (a positive mean favours q)."""
    vals = []
    for r in rows:
        y = 1.0 if r["result"] == "yes" else 0.0
        vals.append((r["day"], (r[key_ref] - y) ** 2 - (r[key_q] - y) ** 2))
    dm = day_series(vals)
    tr = t_check(dm)
    out = dict(markets=len(rows), t=tr, days=sorted(dm), day_values={k.isoformat(): v for k, v in dm.items()}, drops=drops)
    why, p, ok = judge(tr, [], level, len(rows), len(dm), drops, "markets")
    if why is None:
        pb = boot_check(dm, period)
        out["checks"] = dict(p_t=tr["p_t"], p_boot=pb)
        why, p, ok = judge(tr, [pb], level, len(rows), len(dm), drops, "markets")
    out.update(not_testable=why, p=p, passed=ok, mean=tr["mean"])
    return out


def holm(tests, family=CONFIRM):
    """Holm step-down across candidates confirming in one month; a not-testable one sorts last and stops it."""
    order = sorted(tests, key=lambda x: (x["p"] if x["p"] is not None else 2.0, x["id"]))
    going, m = True, len(order)
    for rank, x in enumerate(order):
        x["holm_level"] = family / (m - rank)
        ok = going and x["p"] is not None and x["p"] <= x["holm_level"] + 1e-15
        x["holm_passed"] = bool(ok)
        going = going and ok
    return order


# ---------- the e-process (section 5) ----------
def e_step(W, x, lam):
    """W x (1 + lam x), x capped at 1 from above only; None when 1 + lam x < 0 (the asserted bound failed)."""
    x = min(x, 1.0)
    f = 1.0 + lam * x
    if not f >= 0.0:
        return None
    return W * f


def e_days_15(test, L):
    lam = E_FRACTION / L
    return [(d, test["day_values"][d], lam) for d in sorted(test["day_values"])]


def e_days_rain(rows, key_q, key_ref):
    """[(day, x_d, lambda_d)]: x_d = day mean of Brier(mid) - Brier(q); lambda_d = 0.5 / day mean of 2|m - q|, known
    before the outcome; a day where that mean is 0 is skipped."""
    by = {}
    for r in rows:
        y = 1.0 if r["result"] == "yes" else 0.0
        e = by.setdefault(r["day"], [0.0, 0.0, 0])
        e[0] += (r[key_ref] - y) ** 2 - (r[key_q] - y) ** 2
        e[1] += 2.0 * abs(r[key_ref] - r[key_q])
        e[2] += 1
    out = []
    for d in sorted(by):
        s, b, n = by[d]
        if b / n > 0:
            out.append((d.isoformat(), s / n, E_FRACTION / (b / n)))
    return out


def e_update(state, month, scored, crossed_hist):
    """New e-process state after month's score. state: dict(instances=[...], started=n). scored: [(id, role, days or
    None)] in priority order (days: [(day, x, lambda)]). crossed_hist: {id: True when a new instance is not allowed}."""
    inst = [dict(i) for i in (state or {}).get("instances", [])]
    started = (state or {}).get("started", 0)
    events = []
    for cid, role, days in scored:
        cur = next((i for i in inst if i["id"] == cid and i["status"] == "active"), None)
        if cur is None:
            if crossed_hist.get(cid) or not days:   # an instance starts only with a scored day to read
                continue
            active = sum(1 for i in inst if i["status"] == "active")
            if active >= E_ACTIVE or started >= E_TOTAL:
                events.append(dict(id=cid, event="waiting (6 active or 12 started)"))
                continue
            started += 1
            cur = dict(no=started, id=cid, started=month, status="active", W=1.0, days=0, max_W=1.0)
            inst.append(cur)
            events.append(dict(id=cid, event="started instance %d" % started))
        for d, x, lam in days or []:
            nw = e_step(cur["W"], x, lam)
            if nw is None:
                cur["status"] = "stopped"
                cur["stopped"] = "assertion failed: 1 + lambda x < 0 on %s" % d
                events.append(dict(id=cid, event=cur["stopped"]))
                break
            cur["W"] = nw
            cur["days"] += 1
            cur["max_W"] = max(cur["max_W"], nw)
        if cur["status"] == "active" and cur["W"] >= E_BOUND:
            cur["status"] = "crossed"
            cur["crossed"] = month
            events.append(dict(id=cid, event="crossed %g: counts as a screening pass once" % E_BOUND))
    return dict(instances=inst, started=started), events


def e_blocked(cid, hist, state):
    """True when the candidate may not start a new e-process: confirmed, a confirmation pending or running, or an
    instance that crossed with no failed confirmation after it (section 5: a new one only after a failed one)."""
    e = hist.get(cid) or {}
    if e.get("confirmed") or e.get("pending") is not None:
        return True
    if any(i["id"] == cid and i["status"] == "stopped" for i in (state or {}).get("instances", [])):
        return True   # a failed assertion ends the candidate's e-process for good
    crossed = [i.get("crossed") for i in (state or {}).get("instances", []) if i["id"] == cid and i["status"] == "crossed"]
    if not crossed:
        return False
    return not any(f > max(crossed) for f in e.get("confirm_failed") or [])


def end_retired(state, ids):
    for i in state.get("instances", []):
        if i["status"] == "active" and i["id"] in ids:
            i["status"] = "ended"
            i["ended"] = "retired"


# ---------- freeze (section 1) ----------
def cycle_problems(root=ROOT):
    return identity_problems(root) + registry_problems()


def freeze(month=None, now=None, log=print, workers=None, root=ROOT):
    now = now_ts() if now is None else now
    t0 = now_ts()
    clock = lambda: now + (now_ts() - t0)   # noqa: E731  (the run's time; `now` plus the time spent since it began)
    month = month or month_of_ts(now)
    if month < FIRST_MONTH or month > LAST_MONTH:
        return None, "%s is outside the programme (%s to %s)" % (month, FIRST_MONTH, LAST_MONTH)
    ok, why = freeze_open(month, now)
    if not ok:
        if now >= freeze_deadline(month):   # too late: never a late fit (section 1)
            return None, record_missed(month, now)
        return None, why
    bad = cycle_problems(root)
    if bad:
        return None, "the cycle is stopped (%s); no freeze" % "; ".join(bad)
    cands, rejected = candidates()
    if cands is None:
        return None, "registry unreadable; no freeze"
    rows = freeze_rows()
    ents, _ = load_registry()
    reg_shas = [e.get("sha256") for e in ents]
    earlier = [r for r in rows if r.get("kind") == "slots"]
    if earlier:
        prev = earlier[-1].get("registry_entries") or []
        if reg_shas[:len(prev)] != prev:
            return None, "the registry is not append-only (an earlier entry changed or went); the cycle is stopped"
    cutoff = month_start(month)
    sl = slots_row(month, rows)
    if sl is None:
        hist = history(stored_scores(before_ts=cutoff))
        holders, waiting = plan_slots(month, cands, hist)
        sl = dict(kind="slots", month=month, slots=[h[0] for h in holders], roles={h[0]: h[1] for h in holders},
                  waiting=waiting, rejected=rejected, registry_sha256=P.bytes_hash(REGISTRY),
                  registry_entries=reg_shas, cutoff_ts=cutoff, cutoff=iso(cutoff), written=iso(now))
        append_row(sl)
        log("PLAN21 %s slots: %s; waiting: %d" % (month, ", ".join(sl["slots"]) or "none", len(waiting)))
    by_id = {c["id"]: c for c in cands}
    done = []
    for cid in sl["slots"]:
        if freeze_row(month, cid, rows):
            continue
        c = by_id.get(cid)
        if c is None:
            continue
        ok, why = freeze_open(month, clock())   # re-checked before each fit: a fit never starts after the deadline
        if not ok:
            done.append("%s not fitted (%s; missed freeze)" % (cid, why))
            break
        rec = dict(kind="freeze", month=month, id=cid, role=sl["roles"].get(cid, "screen"), cutoff_ts=cutoff,
                   cutoff=iso(cutoff), slots=sl["slots"], allowed_model_versions=list(ALLOWED_V3),
                   commit_sha=head_sha(), code_sha256=P.file_hash(os.path.join(root, "research", "plan21.py")))
        trial_sha = None
        rec["fit_window"] = [add_month(month, -FIT_MONTHS), add_month(month, -1)]
        try:
            if c["kind"] == "p20ridge":
                model, why = fit_p20ridge(c, month, cutoff, workers, log)
            else:
                model, why, trial_sha = fit_rain(c, month, cutoff)
                rec["trial_commit_sha"] = trial_sha
        except (RuntimeError, OSError, subprocess.CalledProcessError) as ex:   # e.g. a shallow clone: retried later
            done.append("%s not fitted (%s); no row written, the next run tries again" % (cid, str(ex)[:120]))
            continue
        if model is None:
            rec.update(status="sits out", reason=why, written=iso(clock()))
        else:
            model.update(plan=PLAN, plan_sha256=PLAN_SHA256, id=cid, kind=c["kind"], month=month, cutoff_ts=cutoff,
                         cutoff=iso(cutoff), code_sha256=rec["code_sha256"], frozen=iso(clock()),
                         L=c.get("L"))
            path = model_file(month, cid)
            if not os.path.exists(path):
                jsonio.save(path, model)
            rec.update(status="frozen", model=os.path.relpath(path, ROOT).replace(os.sep, "/"),
                       model_sha256=file_sha(path), fit_rows=model["rows"], fit_days=model["days"],
                       fit_rows_sha256=model["fit_rows_sha256"], written=iso(clock()))
        append_row(rec)
        done.append("%s %s" % (cid, rec["status"]))
    return True, "PLAN21 freeze %s: %s" % (month, "; ".join(done) or "nothing new (every slot holder already frozen)")


def missed_row(month, rows=None):
    for r in (rows if rows is not None else freeze_rows()):
        if r.get("kind") == "missed" and r.get("month") == month:
            return r
    return None


def record_missed(month, now):
    """After M's freeze window closed (the 2nd 23:59:59 La Paz): nothing is fitted late. The slot holders of M not
    frozen by then missed their freeze (their slots are used up). A month whose freeze never ran gets one "missed" row
    in freezes.jsonl (written once); the score of that month then has no test. Returns the message."""
    rows = freeze_rows()
    sl = slots_row(month, rows)
    if sl is not None:
        left = [c for c in sl.get("slots", []) if not freeze_row(month, c, rows)]
        return ("the freeze window of %s closed on its 2nd at 23:59 La Paz; nothing is fitted late%s" % (
            month, "; missed freeze: %s" % ", ".join(left) if left else ""))
    if missed_row(month, rows) is None:
        append_row(dict(kind="missed", month=month, slots=[], cutoff_ts=month_start(month), cutoff=iso(month_start(month)),
                        reason="the freeze never ran inside its window (the 1st 00:10 to the 2nd 23:59:59 La Paz); "
                               "nothing is fitted late, and the month's slots are used up", written=iso(now)))
    return "the freeze of %s was missed (its window closed on its 2nd at 23:59 La Paz); recorded as missed, nothing " \
           "fitted" % month


def record_missed_months(now):
    """Every programme month whose freeze window has closed with no freeze run gets its "missed" row (once)."""
    out = []
    rows = freeze_rows()
    for k in programme_months():
        if freeze_deadline(k) > now:
            break
        if slots_row(k, rows) is None and missed_row(k, rows) is None:
            out.append(record_missed(k, now))
    return out


# ---------- score (sections 1, 5) ----------
def score_15(c, model, month, level):
    groups = series_groups()
    series = model.get("scored_series") or series_of_candidate(c, groups)
    windows, d = score_windows(series, month, groups)
    known = {(w[3], w[1]) for w in windows}
    gaps = gap_windows(series, month, known)
    outcome = d["scalar_or_void"] + d["unresolved"]
    d["gap_windows"] = gaps
    d["outcome_share"] = outcome / float(d["markets"]) if d["markets"] else 0.0
    denom = d["windows"] + gaps
    d["missing_share"] = (d["windows_no_candles"] + gaps) / float(denom) if denom else 0.0
    bets, cands, cnt = collect(windows, model)
    period = month_days(month)
    out = test_15(bets, cands, period, d, level)
    out["counts"] = cnt
    out["bets"] = [dict(b, day=b["day"].isoformat()) for b in bets]
    out["eprocess_days"] = e_days_15(out, model.get("L") or L_CHEAP)
    return out


def score_rain(c, model, month, level):
    path, sha = trial_db_now()
    kind = "obs" if c["kind"] == "rain_cal" else "v4"
    rows, counts = rain_rows(path, kind)
    lo = month_start(month)
    days_m = month_days(month)
    allrows = [r for r in rows if days_m[0] <= r["day"] <= days_m[-1] and r["ts"] > lo]
    expected = [d for d in days_m[1:]]
    have = {r["day"] for r in allrows}
    kept = [r for r in allrows if r["result"] in ("yes", "no")]
    outcome = len(allrows) - len(kept)
    d = dict(markets=len(allrows), outcome_dropped=outcome, left_out=counts, expected_days=len(expected),
             missing_days=sum(1 for x in expected if x not in have), trial_commit_sha=sha)
    d["outcome_share"] = outcome / float(len(allrows)) if allrows else 0.0
    d["missing_share"] = d["missing_days"] / float(len(expected)) if expected else 0.0
    for r in kept:
        r["q"] = rain_q(model, r)
        if c["kind"] == "rain_mix":
            r["q0"] = rain_q0(model, r)
    A = test_rain(kept, "q", "mid", days_m, d, level)
    out = dict(A=A, mean=A["mean"], not_testable=A["not_testable"], p=A["p"], passed=A["passed"])
    if c["kind"] == "rain_mix":
        if A["passed"]:
            B = test_rain(kept, "q", "q0", days_m, d, level)
            out["B"] = B
            out["p"] = max(A["p"], B["p"]) if B["p"] is not None else None
            out["passed"] = bool(B["passed"])
            if B["not_testable"]:
                out["not_testable"] = "B: " + B["not_testable"]
        else:
            out["B"] = dict(judged=False, why="B is judged only when A passes")
    out["markets_rows"] = [dict(ticker=r["ticker"], day=r["day"].isoformat(), mid=r["mid"], fc=r["fc"], q=r["q"],
                                result=r["result"]) for r in kept]
    out["eprocess_days"] = e_days_rain(kept, "q", "mid")
    return out


def score(month=None, now=None, root=ROOT):
    """Once per month, in month order, from the 8th of M+1."""
    now = now_ts() if now is None else now
    if month is None:
        todo = [k for k in programme_months() if score_from(k) <= now and not os.path.exists(score_file(k))]
        if not todo:
            return None, "no month is due for its score"
        month = todo[0]
    if os.path.exists(score_file(month)):
        return None, "%s was already scored (%s); scored once, never recomputed" % (month, score_file(month))
    if now < score_from(month):
        return None, "%s is scored from %s" % (month, iso(score_from(month)))
    for k in programme_months():
        if k < month and not os.path.exists(score_file(k)):
            return None, "score %s first (months are scored in order)" % k
    bad = cycle_problems(root)
    if bad:
        return None, "the cycle is stopped (%s); no score" % "; ".join(bad)
    cands, _ = candidates()
    by_id = {c["id"]: c for c in (cands or [])}
    rows = freeze_rows()
    sl = slots_row(month, rows)
    prev = [s for k, s in stored_scores() if k < month]
    state = prev[-1]["eprocess"] if prev else dict(instances=[], started=0)
    state = json.loads(json.dumps(state))
    end_retired(state, [cid for cid, w in ((sl or {}).get("waiting") or {}).items() if str(w).startswith("retired")])
    hist = history(stored_scores())
    tests = []
    for cid in (sl or {}).get("slots", []):
        c = by_id.get(cid)
        fr = freeze_row(month, cid, rows)
        role = (sl.get("roles") or {}).get(cid, "screen")
        t = dict(id=cid, role=role, kind=(c or {}).get("kind"))
        if c is None:
            t.update(status="not scored: no longer in the registry", not_testable="not in the registry")
        elif fr is None or (parse_iso(fr.get("written")) or 1e18) >= freeze_deadline(month):
            t.update(status="missed freeze", not_testable="missed freeze" if fr is None else
                     "missed freeze (its freeze row was written at or after the 2nd 23:59 La Paz)")
        elif fr.get("status") != "frozen":
            t.update(status="sat out", not_testable=fr.get("reason"))
        else:
            mpath = os.path.join(ROOT, *fr["model"].split("/"))
            if file_sha(mpath) != fr.get("model_sha256"):
                return None, "the model of %s for %s differs from its freeze record; the cycle is stopped" % (cid, month)
            model, _ = P._read_json(mpath)
            level = CONFIRM if role == "confirmation" else SCREEN
            res = score_15(c, model, month, level) if c["kind"] == "p20ridge" else score_rain(c, model, month, level)
            t.update(status="scored", model_sha256=fr["model_sha256"], level=level, **res)
        tests.append(t)
    # e-process (screen and confirmation months alike: all scored days count)
    blocked = {cid: e_blocked(cid, hist, state) for cid in set(hist) | {t["id"] for t in tests}}
    state, events = e_update(state, month, [(t["id"], t["role"], t.get("eprocess_days") if t.get("status") == "scored"
                                             else None) for t in tests], blocked)
    for t in tests:
        inst = [i for i in state["instances"] if i["id"] == t["id"]]
        t["eprocess"] = inst[-1] if inst else None
        t["eprocess_crossed"] = bool(inst and inst[-1]["status"] == "crossed" and inst[-1].get("crossed") == month)
        t["screen_pass"] = bool(t.get("role") == "screen" and t.get("passed"))
        if t.get("role") == "screen":
            t["verdict"] = (NOT_TESTABLE + " (%s)" % t["not_testable"]) if t.get("not_testable") else \
                (VERDICT_LEAD if t.get("passed") else VERDICT_NONE)
            if t["eprocess_crossed"] and not t["screen_pass"]:
                t["verdict"] += "; the e-process crossed 200: a screening pass (a lead, not a result)"
    conf = [t for t in tests if t["role"] == "confirmation"]
    order = holm([dict(id=t["id"], p=None if t.get("not_testable") else t.get("p")) for t in conf])
    for x in order:
        t = next(t for t in conf if t["id"] == x["id"])
        t["holm_level"], t["confirmed"] = x["holm_level"], bool(x["holm_passed"])
        rain = t.get("kind") in ("rain_cal", "rain_mix")
        t["verdict"] = (CONFIRMED_RAIN if rain else CONFIRMED) if t["confirmed"] else \
            NOT_CONFIRMED + (" (%s)" % t["not_testable"] if t.get("not_testable") else "")
    waiting_e = [e for e in events if e["event"].startswith("waiting")]
    res = dict(plan=PLAN, plan_sha256=PLAN_SHA256, month=month, scored=iso(now), tests=tests,
               slots=(sl or {}).get("slots", []), waiting=(sl or {}).get("waiting", {}),
               rejected=(sl or {}).get("rejected", {}), eprocess=state,
               note=None if sl else ("missed freeze: %s" % (missed_row(month, rows) or {}).get(
                   "reason", "no freeze ran for this month (no slots were recorded)")), eprocess_events=events,
               eprocess_waiting=len(waiting_e), registry_sha256=P.bytes_hash(REGISTRY),
               settings=dict(screen=SCREEN, confirm=CONFIRM, boot_draws=BOOT_DRAWS, placebo_draws=PLACEBO_DRAWS,
                             seed=SEED, min_bets=MIN_BETS, min_days=MIN_DAYS, e_bound=E_BOUND, e_fraction=E_FRACTION))
    res = json.loads(json.dumps(res, default=str))
    jsonio.save(score_file(month), res)
    with open(report_file(month) + ".tmp", "w", encoding="utf-8") as f:
        f.write(report_md(res, history(stored_scores())))
    os.replace(report_file(month) + ".tmp", report_file(month))
    return res, "PLAN21 %s scored: %s" % (month, "; ".join("%s %s" % (t["id"], t.get("verdict") or t.get("status"))
                                                         for t in tests) or "no slot holders")


# ---------- report (section 7) ----------
def _f(v, fmt="%+.4f"):
    return "-" if v is None else fmt % v


def _band_gap(r):
    g = abs(r["fc"] - r["mid"]) * 100
    return "<10" if g < 10 else "10-20" if g < 20 else "20-30" if g < 30 else "30+"


def exploratory(t):
    out = []
    if t.get("bets") is not None:
        bets = t["bets"]
        for key, name in (("band", "ask band"), ("left", "minutes left"), ("move", "last-3-minute move"),
                          ("hour", "hour band"), ("group", "group")):
            cells = {}
            for b in bets:
                cells.setdefault(str(b.get(key)), []).append(b)
            out.append("  - by %s: %s" % (name, "; ".join(
                "%s %d bets, %d won (prices implied %.1f), %+.4f a contract" % (
                    k, len(v), int(sum(b["win"] for b in v)), sum(b["price"] for b in v),
                    sum(b["profit"] for b in v) / len(v)) for k, v in sorted(cells.items()))))
    elif t.get("markets_rows") is not None:
        ms = t["markets_rows"]
        for name, fn in (("city", lambda r: r["ticker"].split("-")[-1]), ("forecast-price gap (points)", _band_gap)):
            cells = {}
            for r in ms:
                cells.setdefault(fn(r), []).append(r)
            out.append("  - by %s: %s" % (name, "; ".join(
                "%s %d markets, %d rained (prices implied %.1f)" % (
                    k, len(v), sum(1 for r in v if r["result"] == "yes"), sum(r["mid"] for r in v))
                for k, v in sorted(cells.items()))))
    return out


def report_md(res, hist):
    out = ["# PLAN21 monthly report: %s" % res["month"], "",
           "Research and paper only (research/PLAN21.md, SHA-256 %s). Scored %s, once; never recomputed. "
           "A screening pass is **a lead, not a result**: only the confirmation month and the 42-day paper stage can "
           "confirm it. Expected result: no edge shown. Not financial advice." % (res["plan_sha256"][:16], res["scored"]),
           "", "## Tests", ""]
    for t in res["tests"]:
        out.append("- **%s** (%s, %s): %s" % (t["id"], t["kind"], t["role"], t.get("verdict") or t.get("status")))
        if t.get("status") != "scored":
            continue
        if t.get("stats"):
            st = t["stats"]
            out.append("  %d bets on %d days, %d won where prices implied %.1f; mean profit per contract (day means) "
                       "%s, SE %s; p = %s at level %s." % (
                           st.get("bets", 0), st.get("days", 0), st.get("wins", 0),
                           sum(b["price"] for b in t["bets"]), _f(t["t"]["mean"]), _f(t["t"]["se"], "%.4f"),
                           _f(t.get("p"), "%.5f"), t["level"]))
        else:
            A = t["A"]
            out.append("  Test A: %d markets on %d market days, day-mean Brier(mid) - Brier(q) %s (SE %s), p = %s; "
                       "%s." % (A["markets"], A["t"]["days"], _f(A["t"]["mean"]), _f(A["t"]["se"], "%.4f"),
                                _f(A.get("p"), "%.5f"), "test B: %s" % (
                                    _f((t.get("B") or {}).get("t", {}).get("mean")) if (t.get("B") or {}).get("t")
                                    else (t.get("B") or {}).get("why", "-")) if t["kind"] == "rain_mix" else "no test B"))
        dr = (t.get("drops") or (t.get("A") or {}).get("drops") or {})
        out.append("  Rows dropped: %s." % ", ".join("%s %s" % (k, v) for k, v in sorted(dr.items())
                                                       if not isinstance(v, dict)))
        e = t.get("eprocess")
        if e:
            out.append("  E-process instance %d (from %s): W = %.4g after %d days, %s." % (
                e["no"], e["started"], e["W"], e["days"], e["status"]))
        out.append("  Exploratory breakdowns (labelled exploratory: nothing in them can pass):")
        out += exploratory(t)
    out += ["", "## Registry and slots", "",
            "- Slots this month (at most 6): %s." % (", ".join(res["slots"]) or "none"),
            "- Waiting: %s." % ("; ".join("%s: %s" % kv for kv in sorted(res["waiting"].items())) or "none"),
            "- Rejected registry entries: %s." % ("; ".join("%s: %s" % kv for kv in sorted(res["rejected"].items()))
                                                   or "none"),
            "- E-processes started in the programme: %d of 12; waiting for one this month: %d." % (
                res["eprocess"]["started"], res["eprocess_waiting"]), "", "## Confirmation and paper stage", ""]
    for cid, e in sorted(hist.items()):
        out.append("- %s: screening passes %s; confirmation %s; %s." % (
            cid, ", ".join("%s (%s)" % (p["month"], p["how"]) for p in e["passes"]) or "none",
            e["pending"] or ", ".join("%s %s" % (x["month"], "confirmed" if x["passed"] else "not confirmed")
                                      for x in e["confirmations"]) or "none",
            "paper stage from its confirmation" if e["confirmed"] else "no paper stage"))
    out.append("")
    return "\n".join(out)


# ---------- paper stage (section 6) ----------
def paper_start(confirmed_ts):
    return Q.lapaz_start(Q.lapaz_date(confirmed_ts) + timedelta(days=1))


def paper(now=None, log=print):
    """Rebuild research/data/plan21/ledger.jsonl for every confirmed 15-minute candidate (live20's paper path on its
    confirmation month's frozen model, cached candles only), and store each one's day-42 verdict once."""
    now = now_ts() if now is None else now
    bad = cycle_problems()
    if bad:
        return None, "the cycle is stopped (%s); no paper stage" % "; ".join(bad)
    k = L20.halted()
    if k:
        return None, "halted by the kill switch (%s); nothing written" % k
    hist = history(stored_scores())
    cands, _ = candidates()
    by_id = {c["id"]: c for c in (cands or [])}
    groups = series_groups()
    res = load_results20()
    ledger, msgs = [], []
    for cid, e in sorted(hist.items()):
        c = by_id.get(cid)
        if not e["confirmed"] or c is None or c["kind"] != "p20ridge":
            continue
        fr = freeze_row(e["confirmed"]["month"], cid)
        if not fr or fr.get("status") != "frozen" or not fr.get("model"):
            msgs.append("%s: no frozen model recorded for its confirmation month; skipped" % cid)
            continue
        mpath = os.path.join(ROOT, *fr["model"].split("/"))
        if file_sha(mpath) != fr.get("model_sha256"):
            msgs.append("%s: model differs from its freeze record; skipped" % cid)
            continue
        model, _ = P._read_json(mpath)
        start = paper_start(e["confirmed"]["recorded"])
        end = start + PAPER_DAYS * 86400
        series = model.get("scored_series") or series_of_candidate(c, groups)
        bets, cands_all, drops = paper_rows(series, start, min(end, now), groups, res, model)
        for b in bets:
            ledger.append(dict(b, candidate=cid, model_sha256=fr["model_sha256"]))
        if now >= end + PAPER_LAG and not os.path.exists(paper_file(cid)):
            period = Q.P.days_of(Q.lapaz_date(start), Q.lapaz_date(end - 1))
            t = test_15(bets, cands_all, period, drops, CONFIRM)
            t["verdict"] = (NOT_TESTABLE + " (%s): not confirmed" % t["not_testable"]) if t["not_testable"] else \
                ("passed the paper stage (real money stays the user's own decision)" if t["passed"] else NOT_CONFIRMED)
            t.update(id=cid, start=iso(start), end=iso(end), stored=iso(now))
            jsonio.save(paper_file(cid), json.loads(json.dumps(t, default=str)))
            msgs.append("%s: paper verdict stored" % cid)
        else:
            msgs.append("%s: %d paper bets so far (day-42 verdict from %s)" % (cid, len(bets), iso(end + PAPER_LAG)))
    if not ledger and not os.path.exists(ledger_path()):
        return True, "PLAN21 paper: %s" % ("; ".join(msgs) or "no confirmed 15-minute candidate")
    os.makedirs(DATA, exist_ok=True)
    tmp = ledger_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for b in ledger:
            f.write(json.dumps(b, sort_keys=True, separators=(",", ":"), default=str) + "\n")
    os.replace(tmp, ledger_path())
    return True, "PLAN21 paper: %s" % ("; ".join(msgs) or "no confirmed 15-minute candidate")


def paper_rows(series, lo, hi, groups, res, model):
    """Windows opened in [lo, hi) and closed by hi: each window's bet by live20.window_bet (live20's paper path), the
    filled chances for the placebo, and the drop counts."""
    w = {}
    for t, (s, c) in known_markets(series, lo, hi + WINDOW_SEC, res).items():
        if lo <= c - WINDOW_SEC < hi and c <= hi:
            w.setdefault((c, s), []).append(t)
    drops = dict(markets=0, scalar_or_void=0, unresolved=0, windows=0, windows_no_candles=0, windows_unresolved=0)
    bets, cands = [], []
    for (c, s) in sorted(w):
        tickers = sorted(w[(c, s)])
        drops["windows"] += 1
        drops["markets"] += len(tickers)
        rs = [res.get(t) for t in tickers]
        if any(not (isinstance(r, dict) and r.get("result")) for r in rs):
            drops["windows_unresolved"] += 1
            drops["unresolved"] += len(tickers)
            continue
        es = [candle_entry(s, t, c) for t in tickers]
        if any(e is None or not e["candlesticks"] for e in es):
            drops["windows_no_candles"] += 1
            continue
        ms = [market_dict(t, c, r, e) for t, r, e in zip(tickers, rs, es) if r["result"] in ("yes", "no")]
        drops["scalar_or_void"] += len(tickers) - len(ms)
        g = groups.get(s, "other")
        b = L20.window_bet(Q, model, Q.lapaz_date(c), s, g, ms)
        _, cc, _ = collect([(Q.lapaz_date(c), s, g, c, ms)], model)
        cands += cc
        if b is not None:
            bets.append(dict(b, open=c - WINDOW_SEC, close=c, fill_minute=b["m"] + 1))
    drops["outcome_share"] = (drops["scalar_or_void"] + drops["unresolved"]) / float(drops["markets"]) \
        if drops["markets"] else 0.0
    gaps = gap_windows(series, None, set(w), lo=lo, hi=hi + 1,
                       in_scope=lambda c: lo <= c - WINDOW_SEC and c <= hi)   # the same gap rule as the score
    drops["gap_windows"] = gaps
    denom = drops["windows"] + gaps
    drops["missing_share"] = (drops["windows_no_candles"] + gaps) / float(denom) if denom else 0.0
    return bets, cands, drops


# ---------- status (counts only) ----------
def status(now=None):
    now = now_ts() if now is None else now
    rows = freeze_rows()
    scored = [k for k, _ in stored_scores()]
    cands, rejected = candidates()
    msg = ["PLAN21 (research, paper only): identity %s; registry %s; %d candidates (%d rejected)" % (
        "ok" if not identity_problems() else "NOT OK (%s)" % "; ".join(identity_problems()),
        "ok" if not registry_problems() else "NOT OK (%s)" % "; ".join(registry_problems()),
        len(cands or []), len(rejected or {}))]
    for k in programme_months():
        if month_start(k) > now:
            break
        sl = slots_row(k, rows)
        fr = [r for r in rows if r.get("kind") == "freeze" and r.get("month") == k]
        msg.append("  %s: slots %s; frozen %d, sat out %d; %s" % (
            k, ", ".join((sl or {}).get("slots", [])) or "none", sum(1 for r in fr if r.get("status") == "frozen"),
            sum(1 for r in fr if r.get("status") == "sits out"), "scored" if k in scored else "not scored yet"))
    for c in cands or []:
        w = wait_of(c, month_of_ts(now))
        if w:
            msg.append("  %s: %s" % (c["id"], w))
    out = "\n".join(msg)
    print(out)
    return out


def auto(now=None, log=print):
    """What is due now: the freeze inside its window, the score from the 8th, the paper stage, then status."""
    now = now_ts() if now is None else now
    k = month_of_ts(now)
    msgs = record_missed_months(now)
    if FIRST_MONTH <= k <= LAST_MONTH and freeze_open(k, now)[0]:
        msgs.append(freeze(k, now, log)[1])
    while True:
        r, m = score(None, now)
        if r is None:
            if not m.startswith("no month"):
                msgs.append(m)
            break
        msgs.append(m)
    msgs.append(paper(now, log)[1])
    for m in msgs:
        log(m)
    status(now)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="PLAN21 walk-forward learning engine (research, paper only)")
    ap.add_argument("stage", choices=["identity", "freeze", "score", "paper", "status", "auto"])
    ap.add_argument("--month")
    a = ap.parse_args(argv)
    if a.month and not re.fullmatch(r"[0-9]{4}-[0-9]{2}", a.month):
        ap.error("--month is YYYY-MM")
    if a.stage == "identity":
        rec, msg = make_identity()
    elif a.stage == "freeze":
        rec, msg = freeze(a.month)
    elif a.stage == "score":
        rec, msg = score(a.month)
    elif a.stage == "paper":
        rec, msg = paper()
    elif a.stage == "status":
        status()
        return 0
    else:
        return auto()
    print(msg)
    return 0 if rec else 1


if __name__ == "__main__":
    sys.exit(main())
