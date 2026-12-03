"""PLAN24 (research/PLAN24.md, frozen 2026-12-02, SHA-256 in CHANGELOG.md): NOAA's quality-controlled radar (MRMS)
against Kalshi's intraday rain price, market days 2026-11-11 to 2027-02-28. Research only: never part of the gate, never
connected to live.py, places nothing, never opens paper.db or live.db. Where this code and the plan differ, the plan
wins (plan section 6, step 3).

Stages (each refuses to run out of turn; cloud/workflows/plan24.yml adds once-only guards by commit history):
- freeze    once: identity record research/results/plan24_identity.json: SHA-256 of PLAN24.md, this file, PLAN11's
            and PLAN15's files, the source of every reused PLAN11 function (pinned in PINNED below), PLAN7's pins,
            v3's rain table, and the segment boundary (the freeze commit's time: the first commit whose CHANGELOG.md
            holds the plan's SHA-256, which CHANGELOG.md must also state as "PLAN24 freeze commit time: <ISO>Z").
- probe     once, before any scored-day value (plan section 6.4): three June 2026 days of MRMS (listings, LastModified
            delays, sizes; a few files per product decoded for grid, packing precision, flag codes, missing values,
            the no-coverage station list), candle fields of KXRAIN markets before 2026-07-15 (do quote-only candles
            exist?), and a listing count per product for every scored day already over. A different grid or a median
            delay over 8 minutes fails the probe: the plan stops until an amendment.
- markets   KXRAIN markets of every scored market day that is over (one per station and day, the highest volume;
            duplicates counted per station); each day listed once. The result field is dropped before anything is kept.
- download  [--budget-minutes N] [--final]: daily batches (the workflow's schedule), resumable, under the same 2
            requests a second. A failed listing, file, candle day or METAR month is tried again on every later run;
            only the final pass (--final, once, after the last scored day and its METAR month are available) stores
            what still fails as missing. A file that cannot be decoded or is over the size limit is missing at once. Bucket listings (LastModified per file), the files the
            selection rule picks for every decision time, each decoded with ecCodes (runner only) and reduced at once to
            station extracts (the raw file is never kept), Kalshi one-minute candles, METAR station-months that are over.
- signals   once, after the final download pass: the three rules on every market; no outcome is read (the gauge's
            own yes/no is worked out at the score). Recovery of a lost store: download everything again (daily runs,
            then --final) and run signals; the file is kept only if its SHA-256 equals the committed one. The
            workflow also keeps the signals file as its own artifact (plan24-signals).
- score     once, from 2027-03-08 when every included market has a yes/no result, on 2027-03-15 at the latest.
- status    counts only.

Storage (plan section 4): extracts, listings, markets, candles, METAR and the signals live in STORE (env PLAN24_STORE;
the workflow keeps it as a GitHub artifact). Only completeness counts (research/data/plan24/counts.json), the identity
and probe records, the signals file's SHA-256 and, at the end, the result are committed. Nothing prints an extract value.

Network (plan section 6.1, CLAUDE.md section 3): noaa-mrms-pds.s3.amazonaws.com, anonymous S3 ListObjectsV2 and GET
only, at most 2 requests a second; Kalshi's public API, GETs on market and candle paths only (PLAN11's client);
METAR through PLAN11's frozen fetch_metar (mesonet.agron.iastate.edu, as PLAN11 section 2: plan section 1). Redirects
are refused, every answer's host is checked, User-Agent tradebot-paper-research/1.0. No order endpoint, ever.

Readings of the plan's text (stated, not tuned; for the code review):
- File selection (section 2): stamp <= t - 4 min, stamp >= t - 12 min, LastModified <= t - 1 min, newest such file per
  product. S's "newest known pair" is the newest PrecipRate and the newest PrecipFlag file when both have the same
  stamp s (otherwise S is missing at t); "the pair 2 minutes earlier" is the two files stamped exactly s - 2 min, each
  also meeting all three conditions. No other file is substituted.
- Missing values: a 9-cell reading is missing if any cell is missing in the GRIB bitmap or negative (QPE and rate: -1
  missing, -3 no coverage); flag -1/-3 likewise. C counts valid cells of 20 dBZ or more whose centres lie within
  10 km (haversine, PLAN11's gc_km); cells of -99/-999 never count, so C cannot fire on them (counted, not missing).
- The station's cell is the one whose centre is nearest (the cell holding the station); the 9 cells are it and its 8
  neighbours. A station is "no coverage" in the probe when a cell of its 9 reads -3 in every decoded probe QPE file.
- Usable Q file (25% rule): the selected QPE file at t, stamped at or after day start + 60 min, with all 9 cells valid;
  only decision times at or after day start + 70 min count.
- Price: the candle ending at t + 1 min; else, if the probe found quote-only candles (candles without a trade, volume
  0, with a yes ask), the newest ending from t - 4 to t; else only the one ending at t. That candle must show
  0 < bid < ask < 1.00. A rule whose conditions hold at t but that has no price, or whose ask is above its cap, does
  not fire at t and keeps checking later decision times (its "first firing time" is the first time it fires at an
  allowed ask). This is exactly PLAN11's market_signals (no_price counted, then the next decision time; the cap
  checked as part of firing).
- No-coverage stations (from the probe) are left out of the markets before any scored data, listed in each day's
  market counts, and never count toward the 10% rule.
- Report extras: LastModified delays from the listings, and the MRMS version per day from the files' GRIB2 tables.
- Frozen days: a METAR in the day's window (start..close, any report) with a present-weather token (before RMK)
  containing SN, PL, GS, SG or UP, or FZRA/FZDZ; or flag 3 in any station cell of the selected flag file at any
  decision time.
- Segment of a day: archive if any of its markets started before the boundary, else forward.
- A market lost (any of the three sources) is left out; more than 10% lost makes the plan "not testable".

  python research/plan24.py freeze|probe|markets|signals|score|status
  python research/plan24.py download [--budget-minutes N]
Python 3.8+. Standard library, plus ecCodes and numpy on the runner only (imported inside decode functions)."""
import argparse
import ast
import calendar
import gzip
import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from xml.etree import ElementTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (HERE, ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan11 as E   # noqa: E402  (PLAN11's frozen gauge, candle, market and statistics functions; pinned below)
P = E.P               # PLAN15's helpers (hashes, gzip JSON, PLAN7's pinned statistics as P.P7)
from tbcommon import jsonio   # noqa: E402

PLAN = "research/PLAN24.md"
PLAN_SHA256 = "f8b719d63ec3adb12fd2fefd4d0a701a3924a8fe714e919cd04cd04f70edc704"   # CHANGELOG.md, 2026-12-02
SERIES = "KXRAIN"
FIRST_DAY, LAST_DAY = date(2026, 11, 11), date(2027, 2, 28)      # scored market days (section 4)
SCORE_FROM, SCORE_BY = date(2027, 3, 8), date(2027, 3, 15)        # section 4
BOUNDARY_LINE = re.compile(r"PLAN24 freeze commit time:\s*(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)")

# ---- section 2: decision times and what is known ----
STEP = 10 * 60
FIRST_AFTER, LAST_BEFORE = 30 * 60, 60 * 60
NEWEST_LAG = 4 * 60            # stamp at least 4 minutes before t
OLDEST_LAG = 12 * 60           # stamp no older than t - 12 minutes
LASTMOD_LAG = 60               # LastModified at or before t - 1 minute
PAIR_GAP = 2 * 60              # S: the pair 2 minutes earlier
MAX_MEDIAN_DELAY = 8 * 60      # probe: median (LastModified - stamp) above this stops the plan
GAUGE_LAG = E.GAUGE_LAG        # 10 minutes (PLAN11)
FILL_AFTER = 60
FILL_BACK_CONFIRMED, FILL_BACK_UNCONFIRMED = 5, 1

# ---- section 3: the three rules ----
RULES = ("Q", "S", "C")        # fixed order (section 5)
CAPS = {"Q": 0.90, "S": 0.90, "C": 0.85}
Q_MM = 0.254                   # 0.01 inch, compared with no rounding
Q_FROM = 60 * 60               # Q only in files stamped at or after day start + 60 minutes
MISS_FROM = 70 * 60            # the 25% rule counts decision times from day start + 70 minutes
S_RATE, S_CELLS = 1.0, 3
LIQUID = (1, 6, 10, 91, 96)
FLAG_KNOWN = (0, 1, 3, 6, 7, 10, 91, 96)
FLAG_MISSING = (-1, -3)
SNOW_FLAG = 3
C_DBZ, C_KM, C_CELLS = 20.0, 10.0, 4
FROZEN_WX = ("SN", "PL", "GS", "SG", "UP", "FZRA", "FZDZ")
FEE_RATE = 0.07

# ---- section 5: scoring ----
LEVEL = 0.025
T_FLOOR = 2.0
BOOT_BLOCK, BOOT_DRAWS, BOOT_SEED = 7, 20000, 24
MIN_SIGNALS, MIN_SIGNAL_DAYS = 30, 15
MAX_MISSING_Q = 0.25
MAX_LOST = 0.10
FORWARD_T = 1.0
VERDICT_LEAD = "lead: justifies a forward paper test"
VERDICT_NONE = "no lag shown"
NOT_TESTABLE = "not testable"
NOT_JUDGED = "not judged"

# ---- section 1: MRMS ----
S3_HOST = "noaa-mrms-pds.s3.amazonaws.com"
S3_BASE = "https://" + S3_HOST
S3_GAP = 0.5                   # at most 2 requests a second
PRODUCTS = {"Q": "RadarOnly_QPE_01H_00.00", "R": "PrecipRate_00.00", "F": "PrecipFlag_00.00",
            "C": "MergedReflectivityQCComposite_00.50"}
KEY_RE = re.compile(r"^CONUS/([A-Za-z0-9_]+_\d\d\.\d\d)/(\d{8})/MRMS_([A-Za-z0-9_]+_\d\d\.\d\d)_(\d{8})-(\d{6})"
                    r"\.grib2\.gz$")
EXPECT_GRID = dict(Ni=7000, Nj=3500, dlat=0.01, dlon=0.01, south=20.005, north=54.995, west=-129.995, east=-60.005)
GRID_TOL = 0.006
MAX_GZ_BYTES = 40 * 1024 * 1024
MAX_GRIB_BYTES = 200 * 1024 * 1024
MAX_LIST_BYTES = 5 * 1024 * 1024
PROBE_DAYS = (date(2026, 6, 10), date(2026, 6, 11), date(2026, 6, 12))
PROBE_HOURS = (0, 6, 12, 18)
PROBE_CANDLE_DAYS = (date(2026, 7, 1), date(2026, 7, 10))
PROBE_CANDLE_MARKETS = 6
HEADER_KEYS = ("Ni", "Nj", "latitudeOfFirstGridPointInDegrees", "longitudeOfFirstGridPointInDegrees",
               "latitudeOfLastGridPointInDegrees", "longitudeOfLastGridPointInDegrees", "iDirectionIncrementInDegrees",
               "jDirectionIncrementInDegrees", "scanningMode", "bitsPerValue", "binaryScaleFactor",
               "decimalScaleFactor", "referenceValue", "packingType", "tablesVersion", "localTablesVersion",
               "discipline", "parameterCategory", "parameterNumber", "bitmapPresent", "missingValue")
KALSHI_PATHS = re.compile(r"^/(markets|historical/markets|series/KXRAIN/markets/[A-Z0-9.\-]+/candlesticks|"
                          r"historical/markets/[A-Z0-9.\-]+/candlesticks)$")

# ---- reused PLAN11 code, pinned by source hash (frozen 2026-11-27; plan section 1) ----
PLAN11_FILE = "research/plan11.py"
PINNED = {
    'rain_table': '08cb7dfcf0130ec9b2a3b5a2b92cdf83dd11e076c8a5477fd6e6a11f82523517',
    'home_station': 'e449f85624989d1cd0d23fe5416ef9bd2d9336e2f7143e4530b75cdbf1705411',
    'station_of': '8ce2f5acdba6a859836589e6fc5bb5c81476af3b8ee3df7020ff2462cccb8f46',
    'ticker_day': '0c9cfc83796605d8663cd8a14710efdc59d0189b466f0e1af0266939f42bf30f',
    'kalshi_pages': 'a959e70153b4a74ab12e01a0994e56fd7950f42b1ff6ff7c9ba7a1a754b0bb2c',
    'http_kalshi': '75ef83c080aa6e4da1697b3ad9a4180b914d4b681aed63d9847fec4bc12f7174',
    'kalshi_base': 'f26e50f4c4aa32bebc4fefba2a603e85437d5e6c253b26ca9c856bc18bc69480',
    'BytesClient': '2f00a5cbd721481dc89237678258cd908f1bb686106e0bea204c09df825fc719',
    'parse_candles': 'fc0db06ab53a755e72566a0f5a98f69a4af17d134d5a4c5fa7e06b42b07b52d4',
    'fetch_candles': '06e0a0fd6579d1ef7a2f63f013f79346edc9f471588ebeed5485e65f714c02e5',
    'fee': 'e7069af1350e6cb3e1d8caf28ad0a06449ac5ba8599791239218eb1d06637e57',
    'p_group': '0c6ec7c961278e905ecec598e1b8cf81284c387770f5e33012b082d28beb169f',
    'is_cor': 'd5df8488891b5cc4fc715e3cb95ff1f2842b51fbe2d5ebe6297f9dd9ae38c026',
    'parse_metar_csv': 'bd8be3f5bffd0d9f0ebdf805b2e8f86f4e79022f640c91949001167b24bacaf2',
    'metar_id': '2220218008445d9aa2bf9c13cff887395400f3b14beef3cd863db411f7254219',
    'metar_ids': 'f26bb7437e271414614764521fafea403849239b53cb873ade7623730d2e6a02',
    'fetch_metar': '65d73b6c72e244fa2ebaa34811e9ac69126750b1ac94ae826b466a0533103c53',
    'merge_rows': '711f039a3aa663470a3398ebc34a4f378ce3942323b1d9085fc779c69a181f49',
    'gauge_reports': 'af5cc3ff886646179ab39840a990390aee9e015779bd5523834ce07b1a80bcb1',
    'gauge_known': '0a17dbf45a540797cf6ab6b1075f9acaa86ac23b97fb49baab42c4997b784f97',
    'http_iem': '3ab071a5eacca6e9e0b89df5c479f43d8242c367f109101f917ae32263d3406c',
    'gc_km': '88ef6dd0d44a1bf9284b4ba86c19b4f9d38e85a9788a50012541cf59403d8f22',
    't_cut': '4a88a46c1db1f618d62f64a7d5f016301b963b2f00e484d91be844de2687584a',
    'binom_tail_ge': 'be17a270b8cbe52090da9f4256649c0ef37255bac5953d6e797d792bc3a13729',
    'cp_lower': '49a04d79c7df7f042fc4005f7b0459ef845b76612be46f173713d48e182a7f09',
    'git_log': 'a42a0362e3dcefe56e84a8581bf99d47dcfd9e5bdf0d8871b6be26b007cafb09',
}
PINNED_CONST = dict(GAUGE_LAG=600, GAUGE_MIN=1, R_KM=10.0, MIN_PIXELS=4, DBZ_R=20.0, EARTH_KM=6371.0,
                    KALSHI_LIMIT=1000)

RESULTS = os.path.join(HERE, "results")
COUNTS_DIR = os.path.join(HERE, "data", "plan24")


def store():
    return os.environ.get("PLAN24_STORE") or os.path.join(os.path.expanduser("~"), ".plan24_store")


def _r(name):
    return os.path.join(RESULTS, name)


def identity_path():
    return _r("plan24_identity.json")


def probe_path():
    return _r("plan24_probe.json")


def signals_sha_path():
    return _r("plan24_signals_sha256.json")


def result_paths():
    return _r("plan24_result.json"), _r("plan24_result.md")


def counts_path():
    return os.path.join(COUNTS_DIR, "counts.json")


def sp(*parts):
    return os.path.join(store(), *parts)


def signals_path():
    return sp("signals.json.gz")


def markets_day_path(d):
    return sp("markets", "%s.json.gz" % d.isoformat())


def listing_path(prod, ud):
    return sp("listings", prod, "%s.json.gz" % ud.strftime("%Y%m%d"))


def extract_path(prod, ud):
    return sp("extracts", prod, "%s.json.gz" % ud.strftime("%Y%m%d"))


def candles_path(d):
    return sp("candles", "%s.json.gz" % d.isoformat())


def metar_path(st, ym, kind):
    return sp("metar", "%s_%s_%s.json.gz" % (st, ym, kind))


def state_path():
    return sp("state.json")


def now_ts(now=None):
    return time.time() if now is None else float(now)


def now_iso(now=None):
    return datetime.fromtimestamp(now_ts(now), timezone.utc).isoformat()


def utc_date(ts):
    return datetime.fromtimestamp(ts, timezone.utc).date()


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _gz(path):
    rec, ok = P._read_json(path)
    return rec if ok and isinstance(rec, dict) else None


def days_between(a, b):
    out, d = [], a
    while d <= b:
        out.append(d)
        d += timedelta(days=1)
    return out


# ---------- identity (plan sections 1, 4, 6) ----------
_SRC = {}


def source_hash(path, name):
    """SHA-256 of a top-level function's or class's source text (line endings normalized), or None."""
    try:
        st = os.stat(path)
        key = (path, st.st_mtime_ns, st.st_size)
    except OSError:
        return None
    if key not in _SRC:
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read().replace("\r\n", "\n")
            tree = ast.parse(text)
        except (OSError, SyntaxError, ValueError):
            return None
        out = {}
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name not in out:
                seg = ast.get_source_segment(text, node)
                out[node.name] = _sha(seg) if seg else None
        _SRC[key] = out
    return _SRC[key].get(name)


def pin_problems(root=ROOT):
    path = os.path.join(root, *PLAN11_FILE.split("/"))
    bad = sorted("%s:%s" % (PLAN11_FILE, n) for n, want in PINNED.items() if source_hash(path, n) != want)
    bad += ["%s:%s" % (PLAN11_FILE, k) for k, v in sorted(PINNED_CONST.items()) if getattr(E, k, None) != v]
    if P.USER_AGENT != "tradebot-paper-research/1.0":
        bad.append("research/plan15.py:USER_AGENT")
    return bad + P.plan7_problems(root)


def git_first_commit_time(root=ROOT):
    """The commit time (UTC, ISO with Z) of the first commit whose CHANGELOG.md gained PLAN_SHA256, or None (tests
    replace this)."""
    import subprocess
    try:
        r = subprocess.run(["git", "log", "--reverse", "--format=%ct", "-S", PLAN_SHA256, "--", "CHANGELOG.md"],
                           cwd=root, capture_output=True, text=True, timeout=1800)
    except (OSError, subprocess.SubprocessError):
        return None
    lines = r.stdout.split() if r.returncode == 0 else []
    if not lines:
        return None
    return datetime.fromtimestamp(int(lines[0]), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def boundary_problems(root=ROOT):
    """(boundary ISO, None) or (None, why). CHANGELOG.md's stated freeze commit time must equal git's."""
    try:
        with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return None, "CHANGELOG.md unreadable"
    if PLAN_SHA256 not in text:
        return None, "CHANGELOG.md does not hold PLAN24's SHA-256"
    stated = BOUNDARY_LINE.findall(text)
    if len(stated) != 1:
        return None, "CHANGELOG.md must state the boundary once as 'PLAN24 freeze commit time: YYYY-MM-DDTHH:MM:SSZ'"
    got = git_first_commit_time(root)
    if got is None:
        return None, "git history could not be read (run through the workflow)"
    if got != stated[0]:
        return None, "CHANGELOG.md states %s but the freeze commit's time is %s" % (stated[0], got)
    return stated[0], None


def identity_now(root=ROOT):
    out = {"file:" + PLAN: P.bytes_hash(os.path.join(root, *PLAN.split("/"))),
           "file:research/plan24.py": P.file_hash(os.path.join(root, "research", "plan24.py")),
           "file:research/plan11.py": P.file_hash(os.path.join(root, "research", "plan11.py")),
           "file:research/plan15.py": P.file_hash(os.path.join(root, "research", "plan15.py"))}
    path = os.path.join(root, *PLAN11_FILE.split("/"))
    out.update({"%s:%s" % (PLAN11_FILE, n): source_hash(path, n) for n in PINNED})
    try:
        out["weather.RAIN"] = _sha(canon(E.rain_table(root)))
    except (OSError, ValueError, SyntaxError, RuntimeError):
        out["weather.RAIN"] = None
    return out


def identity_problems(root=ROOT, path=None):
    rec, ok = P._read_json(path or identity_path())
    if not ok or not isinstance(rec, dict) or not isinstance(rec.get("identity"), dict):
        return ["no identity record (run freeze first)" if ok and rec is None else "identity record damaged"]
    now = identity_now(root)
    bad = sorted(k for k, v in rec["identity"].items() if now.get(k) != v)
    if P.bytes_hash(os.path.join(root, *PLAN.split("/"))) != PLAN_SHA256:
        bad.append("research/PLAN24.md differs from its frozen SHA-256")
    if not isinstance(rec.get("boundary"), str):
        bad.append("identity record has no boundary")
    return bad + pin_problems(root)


def freeze(root=ROOT, path=None, now=None):
    path = path or identity_path()
    if os.path.exists(path):
        return None, "already frozen (%s); stored once" % path
    if P.bytes_hash(os.path.join(root, *PLAN.split("/"))) != PLAN_SHA256:
        return None, "research/PLAN24.md differs from its frozen SHA-256; nothing saved"
    bad = pin_problems(root)
    if bad:
        return None, "reused code differs from its pins (%s); nothing saved" % ", ".join(bad)
    boundary, why = boundary_problems(root)
    if why:
        return None, "freeze refused: %s" % why
    rec = dict(plan=PLAN, plan_sha256=PLAN_SHA256, identity=identity_now(root), boundary=boundary,
               frozen=now_iso(now))
    if any(v is None for v in rec["identity"].values()):
        return None, "a frozen file could not be read"
    jsonio.save(path, rec)
    return rec, "frozen: %s (segment boundary %s)" % (path, boundary)


def identity():
    rec, ok = P._read_json(identity_path())
    return rec if ok and isinstance(rec, dict) else None


def boundary_ts():
    rec = identity() or {}
    return P.ts_of(rec.get("boundary"))


def load_probe():
    pr, ok = P._read_json(probe_path())
    return pr if ok and isinstance(pr, dict) else None


def require(stage, root=ROOT, need_probe=True):
    bad = identity_problems(root)
    if bad:
        return "%s refused: identity check failed (%s)" % (stage, "; ".join(bad))
    if need_probe:
        pr = load_probe()
        if pr is None or pr.get("passed") is not True:
            return "%s refused: the probe has not passed (a failed probe needs an amendment)" % stage
    return None


# ---------- network: S3 (anonymous list and get), Kalshi GETs, METAR ----------
class Stop(Exception):
    """The run stops. Fixed texts only: never a value from an answer."""


class TooLarge(ValueError):
    """An answer over its size limit: a file that large is recorded missing (never retried for ever)."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None   # a 3xx comes back as an HTTPError and is refused


def _urllib_transport(url, headers, timeout, limit):
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with opener.open(req, timeout=timeout) as r:
            if r.geturl() != url:
                raise Stop("redirect refused")
            body = r.read(limit + 1)
            if len(body) > limit:
                raise TooLarge("S3 answer over the size limit")
            return r.status, dict((k.lower(), v) for k, v in r.headers.items()), body
    except urllib.error.HTTPError as ex:
        if 300 <= ex.code < 400:
            raise Stop("redirect refused (HTTP %d)" % ex.code)
        return ex.code, dict((k.lower(), v) for k, v in (ex.headers.items() if ex.headers else [])), b""


TRANSPORT = _urllib_transport   # tests replace: (url, headers, timeout, limit) -> (status, headers, body)
CLOCK = time.time
SLEEP = time.sleep
_s3_last = [None]
S3_COUNT = [0]


def check_s3_url(url):
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https" or u.hostname != S3_HOST or u.port not in (None, 443) or u.username or u.password:
        raise Stop("host check: only https://%s is allowed" % S3_HOST)
    if u.path == "/":
        q = dict(urllib.parse.parse_qsl(u.query))
        if q.get("list-type") != "2" or set(q) - {"list-type", "prefix", "continuation-token"}:
            raise Stop("S3: only ListObjectsV2 listings are allowed")
        pre = q.get("prefix") or ""
        if not any(pre.startswith("CONUS/%s/" % p) for p in PRODUCTS.values()):
            raise Stop("S3: listing outside the four products")
        return "list"
    if u.query:
        raise Stop("S3: a GET takes no query")
    m = KEY_RE.match(u.path.lstrip("/"))
    if not m or m.group(1) not in PRODUCTS.values() or m.group(3) != m.group(1):
        raise Stop("S3: only MRMS files of the four products are allowed")
    return "get"


def s3_get(path_query, limit):
    """One anonymous GET on the MRMS bucket: body bytes, or None for 404. Retries 429/5xx/network errors."""
    url = S3_BASE + path_query
    check_s3_url(url)
    err = None
    for attempt in range(6):
        if _s3_last[0] is not None:
            wait = S3_GAP - (CLOCK() - _s3_last[0])
            if wait > 0:
                SLEEP(wait)
        _s3_last[0] = CLOCK()
        S3_COUNT[0] += 1
        try:
            status, headers, body = TRANSPORT(url, {"User-Agent": P.USER_AGENT}, 120, limit)
        except (Stop, TooLarge):
            raise
        except Exception as ex:   # noqa: BLE001  (network error: retried)
            err = "network %s" % type(ex).__name__
            SLEEP(min(60, 2 * (attempt + 1)))
            continue
        if len(body or b"") > limit:
            raise TooLarge("S3 answer over the size limit")
        if status == 200:
            return body
        if status == 404:
            return None
        if status == 429 or status >= 500:
            err = "HTTP %d" % status
            try:
                ra = float(headers.get("retry-after"))
            except (TypeError, ValueError):
                ra = 2 * (attempt + 1)
            SLEEP(min(60.0, max(0.0, ra)))
            continue
        raise RuntimeError("S3 HTTP %d" % status)
    raise RuntimeError("S3 giving up (%s)" % err)


S3NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"


def parse_listing(body):
    """([(key, lastmod_ts, size)], next continuation token or None) from a ListObjectsV2 answer."""
    if b"<!DOCTYPE" in body or b"<!ENTITY" in body:
        raise Stop("S3 listing with a DTD refused")
    root = ElementTree.fromstring(body)
    out = []
    for c in root.findall(S3NS + "Contents"):
        k, lm, sz = c.findtext(S3NS + "Key"), c.findtext(S3NS + "LastModified"), c.findtext(S3NS + "Size")
        ts = P.ts_of(lm)
        if k is None or ts is None:
            continue
        out.append((k, ts, int(sz) if sz and sz.isdigit() else None))
    trunc = (root.findtext(S3NS + "IsTruncated") or "").strip().lower() == "true"
    return out, (root.findtext(S3NS + "NextContinuationToken") if trunc else None)


def key_stamp(key):
    """(product, stamp ts) of an MRMS key, or None."""
    m = KEY_RE.match(key)
    if not m or m.group(1) != m.group(3):
        return None
    d, hms = m.group(4), m.group(5)
    try:
        return m.group(1), calendar.timegm(datetime.strptime(d + hms, "%Y%m%d%H%M%S").timetuple())
    except ValueError:
        return None


def list_day(prod_key, ud):
    """{stamp ts (str): [LastModified ts, size, key]} for one product and UTC date."""
    prod = PRODUCTS[prod_key]
    prefix = "CONUS/%s/%s/" % (prod, ud.strftime("%Y%m%d"))
    out, token = {}, None
    for _ in range(50):
        q = [("list-type", "2"), ("prefix", prefix)] + ([("continuation-token", token)] if token else [])
        body = s3_get("/?" + urllib.parse.urlencode(q), MAX_LIST_BYTES)
        if body is None:
            raise RuntimeError("S3 listing 404")
        rows, token = parse_listing(body)
        for k, lm, sz in rows:
            ks = key_stamp(k)
            if ks and ks[0] == prod and k.startswith(prefix):
                out[str(ks[1])] = [lm, sz, k]
        if not token:
            return out
    raise RuntimeError("S3 listing did not end")


def kalshi_guarded(path, params=None):
    """PLAN11's Kalshi client, allowed only market and candle GETs."""
    if not KALSHI_PATHS.match(path or "") or "portfolio" in (path or ""):
        raise Stop("Kalshi path not allowed")
    return _KALSHI_RAW[0](path, params)


_KALSHI_RAW = [None]


class Network(object):
    """For the length of a network stage: redirects never followed (global urllib opener, used by PLAN11's clients)
    and PLAN11's Kalshi function restricted to market and candle paths."""

    def __enter__(self):
        self._opener = getattr(urllib.request, "_opener", None)
        urllib.request.install_opener(urllib.request.build_opener(_NoRedirect))
        _KALSHI_RAW[0] = E.http_kalshi
        E.http_kalshi = kalshi_guarded
        return self

    def __exit__(self, *a):
        E.http_kalshi = _KALSHI_RAW[0]
        urllib.request._opener = self._opener
        return False


# ---------- GRIB2 decoding (ecCodes, runner only) and the station grid ----------
class Grid(object):
    """A decoded field: header dict and rows accessor. box(r0, r1, c0, c1) -> list of rows of float or None."""

    def __init__(self, header, box):
        self.h, self.box = header, box
        self.ni, self.nj = int(header["Ni"]), int(header["Nj"])
        self.lat0 = float(header["latitudeOfFirstGridPointInDegrees"])
        lon0 = float(header["longitudeOfFirstGridPointInDegrees"])
        self.lon0 = lon0 - 360.0 if lon0 > 180.0 else lon0
        self.dlat = float(header["jDirectionIncrementInDegrees"])
        self.dlon = float(header["iDirectionIncrementInDegrees"])
        sm = int(header.get("scanningMode") or 0)
        self.jpos = bool(sm & 0x40)
        if sm & 0x80 or sm & 0x20:
            raise ValueError("scanning mode %d not handled" % sm)

    def lat(self, r):
        return self.lat0 + (r if self.jpos else -r) * self.dlat

    def lon(self, c):
        return self.lon0 + c * self.dlon

    def cell(self, lat, lon):
        r = int(math.floor(((lat - self.lat0) if self.jpos else (self.lat0 - lat)) / self.dlat + 0.5))
        c = int(math.floor((lon - self.lon0) / self.dlon + 0.5))
        return r, c

    def inside(self, r, c):
        return 0 <= r < self.nj and 0 <= c < self.ni


def gunzip(body):
    try:
        with gzip.GzipFile(fileobj=__import__("io").BytesIO(body)) as f:
            raw = f.read(MAX_GRIB_BYTES + 1)
    except (OSError, EOFError) as ex:
        raise ValueError("not gzip (%s)" % type(ex).__name__)
    if len(raw) > MAX_GRIB_BYTES:
        raise ValueError("GRIB2 over the size limit")
    return raw


def eccodes_decode(raw):
    """Grid from one GRIB2 message with ecCodes and numpy (runner only)."""
    import eccodes
    import numpy as np
    h = eccodes.codes_new_from_message(raw)
    try:
        hdr = {}
        for k in HEADER_KEYS:
            try:
                hdr[k] = eccodes.codes_get(h, k)
            except Exception:   # noqa: BLE001  (an absent key is recorded as None)
                hdr[k] = None
        vals = eccodes.codes_get_values(h)
    finally:
        eccodes.codes_release(h)
    for k, v in list(hdr.items()):
        if hasattr(v, "item"):
            hdr[k] = v.item()
    arr = np.asarray(vals, dtype=np.float64).reshape(int(hdr["Nj"]), int(hdr["Ni"]))
    mv = hdr.get("missingValue") if hdr.get("bitmapPresent") else None

    def box(r0, r1, c0, c1):
        sub = arr[max(0, r0):max(0, r1), max(0, c0):max(0, c1)]
        rows = sub.tolist()
        if mv is not None:
            rows = [[None if v == mv else v for v in row] for row in rows]
        return rows
    g = Grid(hdr, box)
    g.unique = lambda: sorted(set(float(x) for x in np.unique(arr) if mv is None or x != mv))
    return g


DECODER = [eccodes_decode]   # tests inject a fake decoder


def nine(grid, lat, lon):
    """The 9 cells centred on the station's cell, row-major; None outside the grid."""
    r, c = grid.cell(lat, lon)
    if not (grid.inside(r - 1, c - 1) and grid.inside(r + 1, c + 1)):
        return None
    rows = grid.box(r - 1, r + 2, c - 1, c + 2)
    return [v for row in rows for v in row]


def c_reading(grid, lat, lon):
    """[cells >= 20 dBZ within 10 km, cells within 10 km, of them missing (None, -99, -999 or lower)]."""
    r, c = grid.cell(lat, lon)
    dr = int(math.ceil(C_KM / 111.0 / grid.dlat)) + 1
    dc = int(math.ceil(C_KM / (111.0 * max(0.05, math.cos(math.radians(lat)))) / grid.dlon)) + 1
    r0, r1, c0, c1 = max(0, r - dr), min(grid.nj, r + dr + 1), max(0, c - dc), min(grid.ni, c + dc + 1)
    rows = grid.box(r0, r1, c0, c1)
    n_ge, n_in, n_miss = 0, 0, 0
    for i, row in enumerate(rows):
        la = grid.lat(r0 + i)
        for j, v in enumerate(row):
            if E.gc_km(lat, lon, la, grid.lon(c0 + j)) > C_KM:
                continue
            n_in += 1
            if v is None or v <= -99:
                n_miss += 1
            elif v >= C_DBZ:
                n_ge += 1
    return [n_ge, n_in, n_miss]


def file_extract(prod_key, body, table):
    """({station: reading}, header summary) for one downloaded .grib2.gz, or raises ValueError (any decoder error: a
    corrupt file is recorded missing and never stalls a later run)."""
    raw = gunzip(body)
    try:
        grid = DECODER[0](raw)
    except Exception as ex:   # noqa: BLE001  (ecCodes raises its own types; a damaged file is a missing file)
        raise ValueError("decoder failed (%s)" % type(ex).__name__)
    gp = grid_problems(grid.h)
    if gp:
        raise ValueError("grid differs: %s" % "; ".join(gp))
    out = {}
    for st, (_, lat, lon) in sorted(table.items()):
        out[st] = c_reading(grid, lat, lon) if prod_key == "C" else nine(grid, lat, lon)
    hdr = {k: grid.h.get(k) for k in ("tablesVersion", "localTablesVersion", "bitsPerValue", "binaryScaleFactor",
                                      "decimalScaleFactor", "packingType")}
    return out, hdr


def grid_summary(h):
    lat0, lat1 = h.get("latitudeOfFirstGridPointInDegrees"), h.get("latitudeOfLastGridPointInDegrees")
    lon0, lon1 = h.get("longitudeOfFirstGridPointInDegrees"), h.get("longitudeOfLastGridPointInDegrees")
    norm = (lambda x: None if x is None else (x - 360.0 if x > 180.0 else x))
    return dict(Ni=h.get("Ni"), Nj=h.get("Nj"), dlat=h.get("jDirectionIncrementInDegrees"),
                dlon=h.get("iDirectionIncrementInDegrees"),
                south=None if lat0 is None or lat1 is None else min(lat0, lat1),
                north=None if lat0 is None or lat1 is None else max(lat0, lat1),
                west=norm(lon0), east=norm(lon1))


def grid_problems(h):
    g = grid_summary(h)
    bad = []
    for k, want in EXPECT_GRID.items():
        v = g.get(k)
        tol = 0 if k in ("Ni", "Nj") else (1e-6 if k in ("dlat", "dlon") else GRID_TOL)
        if v is None or abs(float(v) - want) > tol:
            bad.append("%s %r, expected %r" % (k, v, want))
    return bad


# ---------- values (section 3) ----------
def valid9(cells):
    return cells is not None and len(cells) == 9 and all(v is not None and v >= 0 for v in cells)


def q_mean(cells):
    """The 9-cell mean, or None when any cell is missing or no coverage."""
    return (sum(cells) / 9.0) if valid9(cells) else None


def q_fires(cells):
    m = q_mean(cells)
    return m is not None and m >= Q_MM


def q_centre_fires(cells):
    return valid9(cells) and cells[4] >= Q_MM


def flag_code(v):
    if v is None:
        return None
    return int(round(v))


def s_pair_ok(rate, flag):
    """At least 3 of the 9 cells with a liquid flag and a rate of 1.0 mm/h or more. None (missing) unless all 9 rate
    cells are valid and all 9 flag cells are present (not bitmap-missing, -1 or -3)."""
    if not valid9(rate) or flag is None or len(flag) != 9 or \
            any(flag_code(f) is None or flag_code(f) in FLAG_MISSING for f in flag):
        return None
    n = 0
    for r, f in zip(rate, flag):
        code = flag_code(f)
        if r is not None and r >= 0 and code in LIQUID and r >= S_RATE:
            n += 1
    return n >= S_CELLS


def unknown_codes(flag):
    out = {}
    for f in flag or []:
        code = flag_code(f)
        if code is not None and code not in FLAG_KNOWN and code not in FLAG_MISSING:
            out[code] = out.get(code, 0) + 1
    return out


def c_fires(reading):
    return reading is not None and reading[0] >= C_CELLS


# ---------- file selection (section 2) ----------
def decision_times(start, end):
    """Every :00, :10, ... UTC time from start + 30 min to end - 60 min, inclusive."""
    first = start + FIRST_AFTER
    t = -(-first // STEP) * STEP
    out = []
    while t <= end - LAST_BEFORE:
        out.append(t)
        t += STEP
    return out


def known(listing, stamp, t):
    """True when the file stamped `stamp` meets all three conditions at t."""
    row = listing.get(str(int(stamp)))
    return (row is not None and stamp <= t - NEWEST_LAG and stamp >= t - OLDEST_LAG
            and row[0] is not None and row[0] <= t - LASTMOD_LAG)


def select(listing, t):
    """The newest stamp meeting all three conditions at t, or None. listing: {stamp str: [lastmod, size, key]}."""
    best = None
    for k in listing:
        s = int(k)
        if known(listing, s, t) and (best is None or s > best):
            best = s
    return best


def select_s(lr, lf, t):
    """(s, s - 2 min) for S, or None: the newest rate and flag files share a stamp and the pair 2 minutes earlier is
    known too."""
    a, b = select(lr, t), select(lf, t)
    if a is None or a != b:
        return None
    e = a - PAIR_GAP
    if not (known(lr, e, t) and known(lf, e, t)):
        return None
    return a, e


def merged_listing(listings, prod_key, t):
    """The listing of the two UTC dates a decision time can reach."""
    out = {}
    for ud in sorted({utc_date(t - OLDEST_LAG), utc_date(t)}):
        out.update(listings.get((prod_key, ud)) or {})
    return out


def needed_files(t, listings):
    """{(product key, stamp)} the selection rule picks at t."""
    out = set()
    lq, lr, lf, lc = (merged_listing(listings, k, t) for k in ("Q", "R", "F", "C"))
    for k, lst in (("Q", lq), ("C", lc), ("R", lr), ("F", lf)):
        s = select(lst, t)
        if s is not None:
            out.add((k, s))
    pr = select_s(lr, lf, t)
    if pr:
        for s in pr:
            out.add(("R", s))
            out.add(("F", s))
    return out


# ---------- markets (plan section 1) ----------
def list_markets_day(table, d, rows, no_cov=()):
    """(markets, counts) for one market day from Kalshi records. Kept per (station, day): the highest volume; the result
    is never kept."""
    counts = dict(listed=0, no_station=0, not_in_table=0, no_close_time=0, duplicates_dropped=0, no_coverage=0)
    no_cov_markets = []
    dup_by_station = {}
    best = {}
    for m in rows:
        t = m.get("ticker")
        if not t or E.ticker_day(t) != d:
            continue
        counts["listed"] += 1
        st = E.station_of(m)
        if not st:
            counts["no_station"] += 1
            continue
        st = E.home_station(st, table)
        if st not in table:
            counts["not_in_table"] += 1
            continue
        if st in no_cov:   # left out before any scored data (plan section 1); never counted as lost
            counts["no_coverage"] += 1
            no_cov_markets.append(t)
            continue
        close = P.ts_of(m.get("close_time"))
        if close is None:
            counts["no_close_time"] += 1
            continue
        vol = P.num(m.get("volume_fp"))
        vol = vol if vol is not None else (P.num(m.get("volume")) or 0.0)
        rec = dict(ticker=t, day=d.isoformat(), station=st, close=int(close), start=int(close) - 86400, volume=vol,
                   hist=bool(m.get("_hist")))
        if st in best:
            counts["duplicates_dropped"] += 1
            dup_by_station[st] = dup_by_station.get(st, 0) + 1
            if vol <= best[st]["volume"]:
                continue
        best[st] = rec
    counts["included"] = len(best)
    counts["duplicates_by_station"] = dup_by_station
    counts["no_coverage_markets"] = sorted(no_cov_markets)
    return sorted(best.values(), key=lambda r: r["station"]), counts


def day_over(d, now):
    """A market day is listed once every market of it has closed with margin (its close is about d + 1 day)."""
    return now_ts(now) >= calendar.timegm((d + timedelta(days=3)).timetuple())


def fetch_kalshi_rows(first, last):
    rows = {}
    lo = calendar.timegm(first.timetuple())
    hi = calendar.timegm((last + timedelta(days=3)).timetuple())
    for path, extra in (("/historical/markets", {}), ("/markets", dict(min_close_ts=lo, max_close_ts=hi))):
        for m in E.kalshi_pages(path, dict(series_ticker=SERIES, limit=E.KALSHI_LIMIT, **extra), "markets"):
            t = m.get("ticker")
            if not t or t in rows:
                continue
            keep = {k: m.get(k) for k in ("ticker", "rules_primary", "rules_secondary", "close_time", "volume",
                                          "volume_fp")}   # never the result
            keep["_hist"] = path.startswith("/historical")
            rows[t] = keep
    return list(rows.values())


def make_markets(now=None):
    why = require("markets")
    if why:
        return None, why
    todo = [d for d in days_between(FIRST_DAY, LAST_DAY) if day_over(d, now) and not os.path.exists(markets_day_path(d))]
    if not todo:
        return {}, "markets: nothing new to list"
    table = E.rain_table()
    with Network():
        rows = fetch_kalshi_rows(todo[0], todo[-1])
    done = {}
    for d in todo:
        ms, counts = list_markets_day(table, d, rows, no_coverage())
        P.save_gz(markets_day_path(d), dict(day=d.isoformat(), listed_at=now_iso(now), counts=counts, markets=ms))
        done[d.isoformat()] = counts["included"]
    return done, "markets listed for %d days" % len(done)


def load_markets(days=None):
    out = []
    for d in days or days_between(FIRST_DAY, LAST_DAY):
        rec = _gz(markets_day_path(d))
        if rec and isinstance(rec.get("markets"), list):
            out.extend(rec["markets"])
    nc = no_coverage()   # defence in depth: a no-coverage station never enters the markets
    return [m for m in out if m.get("station") not in nc]


def no_coverage():
    return set((load_probe() or {}).get("no_coverage") or [])


def station_table():
    """v3's rain table minus the probe's no-coverage stations."""
    nc = no_coverage()
    return {k: v for k, v in E.rain_table().items() if k not in nc}


# ---------- probe (section 6.4) ----------
def probe(now=None, log=print):
    if os.path.exists(probe_path()):
        return None, "probe already stored (%s); stored once" % probe_path()
    why = guard("probe") or require("probe", need_probe=False)
    if why:
        return None, why
    table = E.rain_table()
    rec = dict(plan=PLAN, probed=now_iso(now), problems=[], days=[d.isoformat() for d in PROBE_DAYS],
               expected_grid=EXPECT_GRID, products={})
    delays, qpe_cov = [], {}
    with Network():
        for pk, prod in sorted(PRODUCTS.items()):
            info = dict(files=0, sizes=[], seconds={}, headers=[], codes={}, missing_values=[], decode_seconds=[])
            for d in PROBE_DAYS:
                try:
                    lst = list_day(pk, d)
                except (RuntimeError, ValueError, ElementTree.ParseError) as ex:
                    rec["problems"].append("%s %s listing failed (%s)" % (prod, d, str(ex)[:60]))
                    continue
                info["files"] += len(lst)
                for k, (lm, sz, key) in lst.items():
                    delays.append(lm - int(k))
                    if sz:
                        info["sizes"].append(sz)
                    sec = str(int(k) % 60)
                    info["seconds"][sec] = info["seconds"].get(sec, 0) + 1
                for hh in PROBE_HOURS:
                    want = calendar.timegm((d.year, d.month, d.day, hh, 0, 0))
                    stamps = sorted(int(k) for k in lst if int(k) >= want)
                    if not stamps:
                        continue
                    key = lst[str(stamps[0])][2]
                    body = s3_get("/" + key, MAX_GZ_BYTES)
                    if body is None:
                        rec["problems"].append("%s listed but missing" % prod)
                        continue
                    t0 = CLOCK()
                    try:
                        grid = DECODER[0](gunzip(body))
                    except Exception as ex:   # noqa: BLE001
                        rec["problems"].append("%s could not be decoded (%s)" % (prod, type(ex).__name__))
                        continue
                    info["decode_seconds"].append(round(CLOCK() - t0, 3))
                    info["headers"].append({k: grid.h.get(k) for k in HEADER_KEYS})
                    rec["problems"].extend("%s: %s" % (prod, p) for p in grid_problems(grid.h)
                                           if "%s: %s" % (prod, p) not in rec["problems"])
                    if grid_problems(grid.h):
                        continue
                    uniq = getattr(grid, "unique", None)
                    vals = uniq() if uniq else []
                    if pk == "F":
                        for v in vals:
                            c = str(flag_code(v))
                            info["codes"][c] = info["codes"].get(c, 0) + 1
                    info["missing_values"] = sorted(set(info["missing_values"]) | {v for v in vals if v < 0})[:20]
                    if pk == "Q":
                        for st, (_, lat, lon) in table.items():
                            cells = nine(grid, lat, lon)
                            nc = cells is None or any(v is not None and v == -3 for v in cells)
                            qpe_cov.setdefault(st, []).append(nc)
            if not info["files"]:
                rec["problems"].append("%s: no files listed on the probe days" % prod)
            sz = sorted(info.pop("sizes"))
            info["size_median"] = sz[len(sz) // 2] if sz else None
            info["size_max"] = sz[-1] if sz else None
            ds = sorted(info["decode_seconds"])
            info["decode_seconds_median"] = ds[len(ds) // 2] if ds else None
            info["unknown_flag_codes"] = sorted(c for c in info["codes"]
                                                if int(c) not in FLAG_KNOWN and int(c) not in FLAG_MISSING)
            rec["products"][pk] = info
        rec["candles"] = candle_probe()
        rec["scored_day_counts"] = listing_counts(now)
    delays.sort()
    med = delays[len(delays) // 2] if delays else None
    rec["delay_median_s"], rec["delay_files"] = med, len(delays)
    rec["delay_p90_s"] = delays[int(0.9 * len(delays))] if delays else None
    if med is None or med > MAX_MEDIAN_DELAY:
        rec["problems"].append("median LastModified delay %r s exceeds %d s (or unknown): the plan stops" % (
            med, MAX_MEDIAN_DELAY))
    rec["no_coverage"] = sorted(st for st, v in qpe_cov.items() if v and all(v))
    rec["quote_only_candles"] = bool(rec["candles"].get("quote_only", 0) > 0)
    rec["fill_back"] = FILL_BACK_CONFIRMED if rec["quote_only_candles"] else FILL_BACK_UNCONFIRMED
    rec["passed"] = not rec["problems"]
    jsonio.save(probe_path(), rec)
    return rec, ("probe passed" if rec["passed"] else "PROBE FAILED: %s; the plan stops until an amendment"
                 % "; ".join(rec["problems"][:6]))


def candle_probe():
    """Candles of a few KXRAIN markets of market days before 2026-07-15: do candles without a trade carry quotes?"""
    out = dict(markets=0, candles=0, quote_only=0, errors=0, fields=[])
    try:
        ms = [m for m in E.kalshi_pages("/historical/markets", dict(series_ticker=SERIES, limit=E.KALSHI_LIMIT),
                                        "markets")
              if E.ticker_day(m.get("ticker") or "") and
              PROBE_CANDLE_DAYS[0] <= E.ticker_day(m["ticker"]) <= PROBE_CANDLE_DAYS[1]]
    except (RuntimeError, ValueError, OSError, KeyError, TypeError):
        out["errors"] += 1
        return out
    fields = set()
    for m in sorted(ms, key=lambda m: m["ticker"])[:PROBE_CANDLE_MARKETS]:
        close = P.ts_of(m.get("close_time"))
        if close is None:
            continue
        try:
            cs = E.fetch_candles(dict(ticker=m["ticker"], start=int(close) - 86400, close=int(close), hist=True))
        except (RuntimeError, ValueError, OSError, KeyError, TypeError):
            out["errors"] += 1
            continue
        out["markets"] += 1
        for c in cs:
            out["candles"] += 1
            fields |= set(c)
            vol = P.num(c.get("volume_fp"))
            vol = vol if vol is not None else P.num(c.get("volume"))
            ask = E.ohlc_field(c.get("yes_ask") or {}, "close")
            if vol == 0 and ask is not None:
                out["quote_only"] += 1
    out["fields"] = sorted(fields)
    return out


def listing_counts(now=None):
    """{date: {product: files}} for every scored UTC date already over (metadata only)."""
    out = {}
    end = utc_date(now_ts(now)) - timedelta(days=1)
    for d in days_between(FIRST_DAY, min(end, LAST_DAY + timedelta(days=1))):
        out[d.isoformat()] = {}
        for pk in sorted(PRODUCTS):
            try:
                out[d.isoformat()][pk] = len(list_day(pk, d))
            except (RuntimeError, ValueError, ElementTree.ParseError):
                out[d.isoformat()][pk] = None
    return out


# ---------- download (weekly batches; resumable) ----------
def _load_state():
    s, ok = P._read_json(state_path())
    return s if ok and isinstance(s, dict) else {}


def utc_dates_of(ms):
    s = set()
    for m in ms:
        for t in decision_times(m["start"], m["close"]):
            s.add(utc_date(t - OLDEST_LAG))
            s.add(utc_date(t))
    return sorted(s)


def listing_ready(ud, now):
    """A UTC date's listing is final once the date is over by an hour (later uploads fail the LastModified test)."""
    return now_ts(now) >= calendar.timegm((ud + timedelta(days=1)).timetuple()) + 3600


def load_listings(dates):
    out = {}
    for ud in dates:
        for pk in PRODUCTS:
            rec = _gz(listing_path(pk, ud))
            if rec is not None and isinstance(rec.get("files"), dict):
                out[(pk, ud)] = rec["files"]
    return out


def load_extracts(dates):
    out = {}
    for ud in dates:
        for pk in PRODUCTS:
            rec = _gz(extract_path(pk, ud))
            for k, v in ((rec or {}).get("files") or {}).items():
                out[(pk, int(k))] = v
    return out


def all_needed(ms, listings):
    need = set()
    for t in sorted({t for m in ms for t in decision_times(m["start"], m["close"])}):
        need |= needed_files(t, listings)
    return need


def _failed(state, kind, key, ex, final):
    """Count a failed fetch. Before the final pass nothing is stored, so the item is tried again on every later run;
    in the final pass (download --final, run once before the signals) the failure is stored as missing."""
    tries = state.setdefault(kind, {})
    tries[key] = tries.get(key, 0) + 1
    state.setdefault("failed_this_run", {})
    state["failed_this_run"][kind] = state["failed_this_run"].get(kind, 0) + 1
    return final


def download_listings(ms, deadline, state, now, log, final=False):
    for ud in utc_dates_of(ms):
        if not listing_ready(ud, now):
            continue
        for pk in sorted(PRODUCTS):
            path = listing_path(pk, ud)
            if os.path.exists(path):
                continue
            if CLOCK() > deadline:
                return False
            try:
                files = list_day(pk, ud)
                P.save_gz(path, dict(product=PRODUCTS[pk], date=ud.isoformat(), listed=now_iso(now), files=files))
                log("  listing %s %s: %d files" % (pk, ud, len(files)))
            except (RuntimeError, ValueError, OSError, ElementTree.ParseError) as ex:
                if _failed(state, "listing_tries", "%s_%s" % (pk, ud), ex, final):
                    P.save_gz(path, dict(product=PRODUCTS[pk], date=ud.isoformat(), listed=now_iso(now), files={},
                                         error=str(ex)[:120]))
    return True


def download_files(ms, deadline, state, now, log, final=False):
    """Each needed file decoded and reduced at once. A file that is unreadable (any decoder error) or over the size
    limit is recorded missing at once (it would fail the same way again); a network failure is tried again on later
    runs, and recorded missing only in the final pass."""
    table = station_table()
    dates = utc_dates_of(ms)
    listings = load_listings(dates)
    need = sorted(all_needed(ms, listings), key=lambda x: (x[1], x[0]))
    by_file = {}
    for pk, s in need:
        by_file.setdefault((pk, utc_date(s)), []).append(s)
    for (pk, ud), stamps in sorted(by_file.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        path = extract_path(pk, ud)
        rec = _gz(path) or dict(product=PRODUCTS[pk], date=ud.isoformat(), files={})
        todo = [s for s in stamps if str(s) not in rec["files"]]
        changed = 0
        for s in todo:
            if CLOCK() > deadline:
                if changed:
                    P.save_gz(path, rec)
                return False
            row = (listings.get((pk, ud)) or {}).get(str(s))
            try:
                body = s3_get("/" + row[2], MAX_GZ_BYTES)
                if body is None:
                    raise RuntimeError("listed but not found (404)")
                t0 = CLOCK()
                try:
                    ex, hdr = file_extract(pk, body, table)
                    rec["files"][str(s)] = dict(s=ex, h=hdr)
                except ValueError as er:
                    rec["files"][str(s)] = dict(missing="unreadable (%s)" % str(er)[:80])
                state["decode_seconds"] = state.get("decode_seconds", 0.0) + (CLOCK() - t0)
                changed += 1
            except TooLarge:
                rec["files"][str(s)] = dict(missing="over %d bytes" % MAX_GZ_BYTES)
                changed += 1
            except (RuntimeError, OSError) as er:
                if _failed(state, "file_tries", "%s_%d" % (pk, s), er, final):
                    rec["files"][str(s)] = dict(missing="failed in the final pass (%s)" % str(er)[:60])
                    changed += 1
            if changed and changed % 50 == 0:
                P.save_gz(path, rec)
        if changed:
            P.save_gz(path, rec)
            log("  %s %s: %d files" % (pk, ud, len(rec["files"])))
    return True


def download_candles(ms, deadline, state, now, log, final=False):
    by_day = {}
    for m in ms:
        by_day.setdefault(m["day"], []).append(m)
    for day, items in sorted(by_day.items()):
        path = candles_path(date.fromisoformat(day))
        if os.path.exists(path):
            continue
        if CLOCK() > deadline:
            return False
        rec, held = dict(day=day, fetched=now_iso(now), markets={}), False
        for m in items:
            try:
                rec["markets"][m["ticker"]] = dict(c=E.parse_candles(E.fetch_candles(m), m["start"]))
            except (RuntimeError, ValueError, OSError, KeyError, TypeError) as ex:
                if _failed(state, "candle_tries", m["ticker"], ex, final):
                    rec["markets"][m["ticker"]] = dict(error=str(ex)[:120])
                else:
                    held = True
        if held:
            continue
        P.save_gz(path, rec)
        log("  candles %s: %d markets" % (day, len(items)))
    return True


def station_months(ms):
    out = {}
    for m in ms:
        for ts in (m["start"], m["close"]):
            out.setdefault(m["station"], set()).add(utc_date(ts).strftime("%Y%m"))
    return {k: sorted(v) for k, v in out.items()}


def month_over(ym, now):
    y, mo = int(ym[:4]), int(ym[4:])
    ny, nm = (y + 1, 1) if mo == 12 else (y, mo + 1)
    return now_ts(now) >= calendar.timegm((ny, nm, 3, 0, 0, 0))


def download_gauge(ms, deadline, state, now, log, final=False):
    for st, months in sorted(station_months(ms).items()):
        for ym in months:
            if not month_over(ym, now):
                continue
            for kind in ("routine", "special"):
                path = metar_path(st, ym, kind)
                if os.path.exists(path):
                    continue
                if CLOCK() > deadline:
                    return False
                try:
                    parts, used = [], []
                    for sid in E.metar_ids(st):
                        got = E.fetch_metar(sid, ym, kind)
                        parts.append(got)
                        if got:
                            used.append(sid)
                    P.save_gz(path, dict(station=st, ids=used, month=ym, kind=kind, fetched=now_iso(now),
                                         rows=E.merge_rows(parts)))
                except (RuntimeError, ValueError, OSError, KeyError, TypeError) as ex:
                    if _failed(state, "metar_tries", "%s_%s_%s" % (st, ym, kind), ex, final):
                        P.save_gz(path, dict(station=st, month=ym, kind=kind, fetched=now_iso(now),
                                             error=str(ex)[:120]))
    return True


def download(budget_minutes=None, now=None, log=print, final=False):
    """One batch (the workflow runs it daily). final=True is the last pass before the signals: it needs every scored
    day listed, tries every outstanding item once more and stores what still fails as missing."""
    why = guard("download") or require("download")
    if why:
        return False, why
    if final and not all(os.path.exists(markets_day_path(d)) for d in days_between(FIRST_DAY, LAST_DAY)):
        return False, "download --final refused: not every scored market day is listed yet"
    ms = load_markets()
    deadline = CLOCK() + (budget_minutes * 60 if budget_minutes is not None else 10 ** 9)
    state = _load_state()
    state["failed_this_run"] = {}
    done = True
    try:
        with Network():
            for fn in (download_listings, download_files, download_candles, download_gauge):
                if not fn(ms, deadline, state, now, log, final):
                    done = False
                    break
        if final and done:
            state["final_pass"] = now_iso(now)
    finally:
        jsonio.save(state_path(), state)
    c = completeness(now)
    c["failed_this_run"] = state.get("failed_this_run") or {}
    save_counts(c, now)
    return done, "download %s%s; still to fetch: %s; failed this run (tried again later): %s" % (
        "final pass " if final else "", "finished" if done else "stopped at the time budget",
        json.dumps(c["left"], sort_keys=True), json.dumps(c["failed_this_run"], sort_keys=True))


def completeness(now=None):
    """Counts only: days listed, listings, files needed/stored/missing, candle days, METAR files, Q decision times."""
    days = days_between(FIRST_DAY, LAST_DAY)
    listed_days = [d for d in days if os.path.exists(markets_day_path(d))]
    ms = load_markets(listed_days)
    dates = utc_dates_of(ms)
    listings = load_listings(dates)
    need = all_needed(ms, listings)
    ext = load_extracts(dates)
    stored = sum(1 for k in need if k in ext)
    missing = sum(1 for k in need if k in ext and "s" not in ext[k])
    left = dict(market_days=len(days) - len(listed_days),
                listings=sum(1 for ud in dates for pk in PRODUCTS if not os.path.exists(listing_path(pk, ud))),
                files=len(need) - stored,
                candle_days=sum(1 for d in sorted({m["day"] for m in ms})
                                if not os.path.exists(candles_path(date.fromisoformat(d)))),
                metar_files=sum(1 for st, mo in station_months(ms).items() for ym in mo for k in ("routine", "special")
                                if not os.path.exists(metar_path(st, ym, k))))
    backfilled = {}
    for ud in dates:
        for pk in PRODUCTS:
            lst = listings.get((pk, ud)) or {}
            late = sum(1 for k, row in lst.items() if row[0] is not None and row[0] - int(k) > 3600)
            if late:
                backfilled.setdefault(ud.isoformat(), {})[pk] = late
    return dict(counted=now_iso(now), market_days_listed=len(listed_days), markets=len(ms), files_needed=len(need),
                files_stored=stored, files_missing=missing, files_late_over_1h_by_date=backfilled, left=left,
                s3_requests_this_run=S3_COUNT[0])


def save_counts(c, now=None):
    jsonio.save(counts_path(), c)


# ---------- gauge and METAR (PLAN11's frozen functions) ----------
def load_metar(ms):
    out = {}
    for st, months in station_months(ms).items():
        for ym in months:
            for kind in ("routine", "special"):
                rec = _gz(metar_path(st, ym, kind))
                out[(st, ym, kind)] = rec.get("rows") if rec and "rows" in rec else None
    return out


def market_rows(m, gauge):
    rows, lost = {"routine": [], "special": []}, False
    for ym in sorted({utc_date(m["start"]).strftime("%Y%m"), utc_date(m["close"]).strftime("%Y%m")}):
        for kind in ("routine", "special"):
            r = gauge.get((m["station"], ym, kind))
            if r is None:
                lost = True
            else:
                rows[kind].extend(r)
    return rows, lost


def market_gauge(m, gauge):
    """(counted reports or None, lost) as PLAN11's market_gauge."""
    rows, lost = market_rows(m, gauge)
    counted, has_routine = E.gauge_reports(rows["routine"], rows["special"], m["start"], m["close"])
    return (None if lost or not has_routine else counted), (lost or not has_routine)


WX_TOKEN = re.compile(r"^(-|\+|VC)?([A-Z]{2})+$")


def frozen_metar(text):
    """True when a present-weather group (before RMK) carries SN, PL, GS, SG, UP, FZRA or FZDZ."""
    head = (" " + (text or "") + " ").split(" RMK ", 1)[0]
    for tok in head.split():
        if not WX_TOKEN.match(tok):
            continue
        body = tok.lstrip("+-")
        body = body[2:] if body.startswith("VC") else body
        pairs = [body[i:i + 2] for i in range(0, len(body), 2)]
        if any(p in ("SN", "PL", "GS", "SG", "UP") for p in pairs) or "FZRA" in body or "FZDZ" in body:
            return True
    return False


# ---------- prices (section 2) ----------
def price_at(cmap, start, t, back):
    """(bid, ask) at decision time t: the candle ending at t + 1 min, else the newest ending in [t + 1 - back, t]
    (back = 5 if the probe found quote-only candles, else 1: only the one ending at t)."""
    if not cmap:
        return None
    target = (t + FILL_AFTER - start) // 60
    for k in range(target, target - back - 1, -1):
        q = cmap.get(str(k))
        if q is None:
            continue
        bid, ask = q
        if bid is None or ask is None or not (0 < bid < ask < 1.0 - 1e-9):
            return None
        return bid, ask
    return None


# ---------- signals (sections 2 and 3; no outcome is read) ----------
def reading(ext, pk, s, st):
    v = ext.get((pk, s)) if s is not None else None
    if v is None or "s" not in v:
        return None
    return v["s"].get(st)


def market_signals(m, cmap, counted, listings, ext, back):
    """Signals and per-market counts; never reads an outcome."""
    st = m["station"]
    out, no_price = {}, {r: 0 for r in RULES}
    q_centre = None
    miss_q = tot_q = 0
    miss_by_hour = {}
    frozen_flag, unknown = False, {}
    for t in decision_times(m["start"], m["close"]):
        lq, lr, lf, lc = (merged_listing(listings, k, t) for k in ("Q", "R", "F", "C"))
        g = counted is not None and E.gauge_known(counted, t)
        sq = select(lq, t)
        q_cells = reading(ext, "Q", sq, st) if sq is not None and sq >= m["start"] + Q_FROM else None
        if t >= m["start"] + MISS_FROM:
            tot_q += 1
            if not valid9(q_cells):
                miss_q += 1
                h = datetime.fromtimestamp(t, timezone.utc).hour
                miss_by_hour[str(h)] = miss_by_hour.get(str(h), 0) + 1
        pair = select_s(lr, lf, t)
        s_ok = None
        if pair:
            a = s_pair_ok(reading(ext, "R", pair[0], st), reading(ext, "F", pair[0], st))
            b = s_pair_ok(reading(ext, "R", pair[1], st), reading(ext, "F", pair[1], st))
            s_ok = None if a is None or b is None else (a and b)
        sf = select(lf, t)
        fl = reading(ext, "F", sf, st)
        if fl:
            if any(flag_code(v) == SNOW_FLAG for v in fl):
                frozen_flag = True
            for c, n in unknown_codes(fl).items():
                unknown[str(c)] = unknown.get(str(c), 0) + n
        cr = reading(ext, "C", select(lc, t), st)
        gate = counted is not None and not g
        cond = dict(Q=gate and q_fires(q_cells), S=gate and s_ok is True, C=gate and c_fires(cr))
        if q_centre is None and gate and q_centre_fires(q_cells):
            q = price_at(cmap, m["start"], t, back)
            if q and q[1] <= CAPS["Q"] + 1e-9:
                q_centre = dict(t=t, bid=q[0], ask=q[1])
        price = None
        for rule in RULES:
            if rule in out or not cond[rule]:
                continue
            if price is None:
                price = price_at(cmap, m["start"], t, back) or False
            if price is False:
                no_price[rule] += 1
                continue
            if price[1] <= CAPS[rule] + 1e-9:
                out[rule] = dict(t=t, bid=price[0], ask=price[1])
    return dict(signals=out, no_price=no_price, q_centre=q_centre, q_missing=miss_q, q_total=tot_q,
                q_missing_by_hour=miss_by_hour, frozen_flag=frozen_flag, unknown_codes=unknown)


def q_lost(miss, tot):
    return tot == 0 or miss > MAX_MISSING_Q * tot


def compute_signals(ms, candles, gauge, listings, ext, back, boundary):
    sig, lost, per = [], {}, {}
    no_price = {r: 0 for r in RULES}
    for m in ms:
        cmap = candles.get(m["ticker"])
        counted, glost = market_gauge(m, gauge)
        r = market_signals(m, cmap, counted, listings, ext, back)
        ls = []
        if not cmap:
            ls.append("candles")
        if glost:
            ls.append("gauge")
        if q_lost(r["q_missing"], r["q_total"]):
            ls.append("radar")
        if ls:
            lost[m["ticker"]] = ls
        rows, _ = market_rows(m, gauge)
        fz_metar = any(m["start"] <= ts <= m["close"] and frozen_metar(txt)
                       for ts, txt in rows["routine"] + rows["special"])
        per[m["ticker"]] = dict(frozen=bool(fz_metar or r["frozen_flag"]), q_missing=r["q_missing"],
                                q_total=r["q_total"], q_missing_by_hour=r["q_missing_by_hour"],
                                unknown_codes=r["unknown_codes"], archive=m["start"] < boundary)
        for rule in RULES:
            no_price[rule] += r["no_price"][rule]
        extra = dict(r["signals"])
        if r["q_centre"]:
            extra["Qc"] = r["q_centre"]
        for rule, x in sorted(extra.items()):
            later = price_at(cmap, m["start"], x["t"] + 30 * 60, back)
            first_gauge = None
            if counted:
                after = [ts for ts, h in counted if h >= E.GAUGE_MIN and ts > x["t"] - GAUGE_LAG]
                first_gauge = round((min(after) - x["t"]) / 60.0, 1) if after else None
            sig.append(dict(rule=rule, ticker=m["ticker"], day=m["day"], station=m["station"], t=x["t"],
                            local_hour=local_hour(m["station"], x["t"]), bid=x["bid"], ask=x["ask"],
                            fee=E.fee(x["ask"]), ask_30min_later=later[1] if later else None,
                            gauge_minutes_after=first_gauge))
    return dict(signals=sig, lost=lost, per_market=per, no_price=no_price, markets=len(ms), fill_back=back,
                boundary=boundary, delays=delay_summary(listings), mrms_version=mrms_versions(ext))


def delay_summary(listings):
    """LastModified minus stamp, in seconds, by product: quantiles and the share over 1, 4 and 60 minutes."""
    out = {}
    for pk in sorted(PRODUCTS):
        d = sorted(row[0] - int(k) for (p, _), lst in listings.items() if p == pk for k, row in lst.items()
                   if row and row[0] is not None)
        if not d:
            out[pk] = dict(files=0)
            continue
        q = lambda f: d[min(len(d) - 1, int(f * len(d)))]
        out[pk] = dict(files=len(d), p10=q(0.1), median=q(0.5), p90=q(0.9), p99=q(0.99), max=d[-1],
                       over_60s=sum(1 for x in d if x > 60) / float(len(d)),
                       over_240s=sum(1 for x in d if x > 240) / float(len(d)),
                       over_3600s=sum(1 for x in d if x > 3600) / float(len(d)))
    return out


def mrms_versions(ext):
    """MRMS version per UTC day, as the files' GRIB2 tables show it: {date: {product: [[tablesVersion,
    localTablesVersion], ...]}}. NWS service change notices are recorded by hand next to the result."""
    out = {}
    for (pk, s), v in ext.items():
        h = (v or {}).get("h") if isinstance(v, dict) else None
        if not h:
            continue
        day = out.setdefault(utc_date(s).isoformat(), {}).setdefault(pk, [])
        key = [h.get("tablesVersion"), h.get("localTablesVersion")]
        if key not in day:
            day.append(key)
    return {d: {p: sorted(v, key=str) for p, v in x.items()} for d, x in sorted(out.items())}


def local_hour(st, t):
    h = E.FETCH_TZ.get(st[1:])
    return None if h is None else datetime.fromtimestamp(t - 3600 * h, timezone.utc).hour


SIG_KEYS = ("signals", "lost", "per_market", "no_price", "markets", "fill_back", "boundary", "delays", "mrms_version")


def git_log(rel):
    return E.git_log(rel)


GUARDED = {"probe": ("research/results/plan24_probe.json",),
           "signals": ("research/results/plan24_result.json", "research/results/plan24_result.md"),
           "score": ("research/results/plan24_result.json", "research/results/plan24_result.md")}


def guard(stage):
    """None, or why the stage refuses: a once-only output was ever committed (signals and download: the result), or
    git could not be asked. After the signals' SHA-256 is committed, download and signals may still run to rebuild a
    lost store; make_signals then keeps the signals only if they reproduce the committed SHA-256 exactly."""
    rels = GUARDED.get(stage) or (GUARDED["signals"] if stage == "download" else ())
    for rel in rels:
        out = git_log(rel)
        if out is None:
            return "%s refused: git history could not be read; run through the workflow" % stage
        if out.strip():
            return "%s refused: %s was committed once" % (stage, rel)
    return None


def all_downloaded(now=None):
    c = completeness(now)
    return not any(c["left"].values()) and c["market_days_listed"] == len(days_between(FIRST_DAY, LAST_DAY)), c


def make_signals(now=None):
    if os.path.exists(signals_path()):
        return None, "signals already stored; worked out once"
    why = guard("signals") or require("signals")
    if why:
        return None, why
    committed, ok = P._read_json(signals_sha_path())
    if not ok or (committed is not None and not isinstance(committed, dict)):
        return None, "signals refused: the committed SHA-256 record is damaged"
    if committed is None:
        out = git_log("research/results/plan24_signals_sha256.json")
        if out is None or out.strip():
            return None, "signals refused: the SHA-256 record was committed but is missing here (or git unreadable)"
    if not _load_state().get("final_pass"):
        return None, "signals refused: run the final download pass (download --final) first"
    ok, c = all_downloaded(now)
    if not ok:
        return None, "signals refused: the download is not complete (%s)" % json.dumps(c["left"], sort_keys=True)
    ms = load_markets()
    dates = utc_dates_of(ms)
    candles = {}
    for d in sorted({m["day"] for m in ms}):
        for t, v in ((_gz(candles_path(date.fromisoformat(d))) or {}).get("markets") or {}).items():
            candles[t] = v.get("c") if isinstance(v, dict) and "c" in v else None
    rec = compute_signals(ms, candles, load_metar(ms), load_listings(dates), load_extracts(dates),
                          int(load_probe()["fill_back"]), boundary_ts())
    rec.update(plan=PLAN, made=(committed or {}).get("made") or now_iso(now))
    rec["sha256"] = _sha(canon({k: rec[k] for k in SIG_KEYS}))
    if committed is not None:   # recovery of a lost store: only an exact reproduction is kept
        if rec["sha256"] != committed.get("sha256"):
            return None, "signals refused: recomputed SHA-256 %s differs from the committed %s; nothing saved" % (
                rec["sha256"][:12], str(committed.get("sha256"))[:12])
        P.save_gz(signals_path(), rec)
        return rec, "signals recovered: the recomputed SHA-256 equals the committed one (%s)" % rec["sha256"][:12]
    P.save_gz(signals_path(), rec)
    jsonio.save(signals_sha_path(), dict(plan=PLAN, made=rec["made"], sha256=rec["sha256"], markets=len(ms)))
    return rec, "signals stored (SHA-256 %s); markets %d, lost %d" % (rec["sha256"][:12], len(ms), len(rec["lost"]))


def load_signals():
    rec = _gz(signals_path())
    if rec is None or rec.get("sha256") != _sha(canon({k: rec.get(k) for k in SIG_KEYS})):
        return None
    sh, ok = P._read_json(signals_sha_path())
    if not ok or not isinstance(sh, dict) or sh.get("sha256") != rec["sha256"]:
        return None
    return rec


# ---------- score (sections 4 and 5) ----------
def score_ready(today, results):
    """(go, leave_out, why). results: {ticker: result string or None}."""
    if today < SCORE_FROM:
        return False, [], "score refused: the score runs from %s" % SCORE_FROM
    pending = sorted(t for t, r in results.items() if r not in ("yes", "no"))
    if not pending:
        return True, [], None
    if today >= SCORE_BY:
        return True, pending, None
    return False, pending, "score waits: %d included markets without a yes/no result (left out from %s)" % (
        len(pending), SCORE_BY)


def fetch_results(tickers):
    out = {t: None for t in tickers}
    tk = sorted(tickers)
    for i in range(0, len(tk), 100):
        part = ",".join(tk[i:i + 100])
        for path in ("/markets", "/historical/markets"):
            for m in E.kalshi_pages(path, dict(tickers=part, limit=E.KALSHI_LIMIT), "markets"):
                t = m.get("ticker")
                if t in out and out[t] not in ("yes", "no"):
                    out[t] = m.get("result") or out[t]
    return out


def day_stats(bets, days):
    by = {d: 0.0 for d in days}
    sd = {}
    for b in bets:
        by[b["day"]] += b["profit"]
        sd[b["day"]] = sd.get(b["day"], True) and b["win"]
    x = [by[d] for d in days]
    mean, se = P.P7.mean_se(x) if len(x) >= 2 else (None, None)
    t = (mean / se) if se else None
    cost = (sum(b["cost"] for b in bets) / len(bets)) if bets else None
    win_days = sum(1 for v in sd.values() if v)
    return dict(signals=len(bets), signal_days=len(sd), days=len(days), mean_day=mean, se=se, df=len(x) - 1, t=t,
                wins=sum(1 for b in bets if b["win"]), winning_days=win_days, mean_cost=cost,
                win_rate=(win_days / float(len(sd))) if sd else None,
                signals_per_signal_day=(len(bets) / float(len(sd))) if sd else None,
                profit_total=sum(b["profit"] for b in bets), x=x)


def judge(rule, pooled, forward, boot=None):
    boot = boot or (lambda x: P.P7.boot_means(x, block=BOOT_BLOCK, n=BOOT_DRAWS, seed=BOOT_SEED))
    if pooled["signals"] < MIN_SIGNALS or pooled["signal_days"] < MIN_SIGNAL_DAYS:
        return dict(passed=False, verdict="%s: %d signals on %d market days (needs %d on %d)" % (
            NOT_TESTABLE, pooled["signals"], pooled["signal_days"], MIN_SIGNALS, MIN_SIGNAL_DAYS))
    cut = E.t_cut(LEVEL, pooled["df"])
    ms = boot(pooled["x"]) if len(pooled["x"]) >= BOOT_BLOCK else None
    lower = ms[int(LEVEL * len(ms))] if ms else None
    wr = E.cp_lower(pooled["winning_days"], pooled["signal_days"], LEVEL)
    c1 = pooled["t"] is not None and pooled["t"] > cut
    c2 = lower is not None and lower > 0
    c3 = pooled["mean_cost"] is not None and wr > pooled["mean_cost"]
    f1 = forward["t"] is not None and forward["t"] >= FORWARD_T
    f2 = forward["win_rate"] is not None and forward["mean_cost"] is not None and forward["win_rate"] > forward["mean_cost"]
    ok = c1 and c2 and c3 and f1 and f2
    return dict(passed=ok, verdict=VERDICT_LEAD if ok else VERDICT_NONE,
                checks=dict(t=pooled["t"], t_cut=cut, boot_lower=lower, win_rate_lower=wr,
                            mean_cost=pooled["mean_cost"], t_ok=c1, boot_ok=c2, win_rate_ok=c3,
                            forward_t=forward["t"], forward_t_ok=f1, forward_win_rate=forward["win_rate"],
                            forward_mean_cost=forward["mean_cost"], forward_win_rate_ok=f2))


def sequence(judgements):
    """Q, then S only if Q passed, then C only if S passed (fixed order); later rules read "not judged"."""
    out, going = {}, True
    for rule in RULES:
        if not going:
            out[rule] = dict(passed=False, verdict=NOT_JUDGED)
            continue
        out[rule] = judgements[rule]() if callable(judgements[rule]) else judgements[rule]
        going = out[rule]["passed"]
    return out


def score_from(ms, srec, results, leave_out, gauge_rain=None):
    lost = srec.get("lost") or {}
    per = srec.get("per_market") or {}
    inc = [m for m in ms if m["ticker"] not in lost and m["ticker"] not in leave_out]
    by_t = {m["ticker"]: m for m in inc}
    seg_of_day = {}
    for m in inc:
        arch = (per.get(m["ticker"]) or {}).get("archive", True)
        seg_of_day[m["day"]] = "archive" if (arch or seg_of_day.get(m["day"]) == "archive") else "forward"
    days = {"pooled": sorted(seg_of_day)}
    days["archive"] = [d for d in days["pooled"] if seg_of_day[d] == "archive"]
    days["forward"] = [d for d in days["pooled"] if seg_of_day[d] == "forward"]
    bets = {r: [] for r in RULES + ("Qc",)}
    for s in srec["signals"]:
        m = by_t.get(s["ticker"])
        if m is None:
            continue
        y = 1.0 if results[s["ticker"]] == "yes" else 0.0
        cost = s["ask"] + s["fee"]
        bets[s["rule"]].append(dict(s, win=y == 1.0, cost=cost, profit=y - cost))
    cols = {}
    for rule in RULES + ("Qc",):
        cols[rule] = {seg: day_stats([b for b in bets[rule] if b["day"] in set(days[seg])], days[seg])
                      for seg in ("archive", "forward", "pooled")}
    lost_share = len(lost) / float(len(ms)) if ms else 1.0
    plan_nt = "no markets" if not ms else ("%.1f%% of markets lost data (more than %d%%)" % (
        100 * lost_share, int(100 * MAX_LOST)) if lost_share > MAX_LOST else None)
    if plan_nt:
        verdicts = {r: dict(passed=False, verdict=NOT_TESTABLE + ": " + plan_nt) for r in RULES}
    else:
        verdicts = sequence({r: (lambda r=r: judge(r, cols[r]["pooled"], cols[r]["forward"])) for r in RULES})
    for rule in cols:
        for seg in cols[rule]:
            cols[rule][seg].pop("x", None)
    return dict(plan=PLAN, plan_sha256=PLAN_SHA256, markets=len(ms), included=len(inc), lost=len(lost),
                lost_share=lost_share, left_out=sorted(leave_out), plan_not_testable=plan_nt,
                days={k: len(v) for k, v in days.items()}, verdicts=verdicts, columns=cols,
                descriptive=describe(bets, inc, srec, results, days, gauge_rain or {}))


def describe(bets, inc, srec, results, days, gauge_rain=None):
    per = srec.get("per_market") or {}
    out = {}
    for rule in RULES:
        b = bets[rule]
        fired = {x["ticker"] for x in b}
        yes = [m for m in inc if results[m["ticker"]] == "yes"]
        no = [m for m in inc if results[m["ticker"]] == "no"]
        hours = {}
        for x in b:
            hours[str(x["local_hour"])] = hours.get(str(x["local_hour"]), 0) + 1
        lags = sorted(x["gauge_minutes_after"] for x in b if x.get("gauge_minutes_after") is not None)
        moves = [x["ask_30min_later"] - x["ask"] for x in b if x.get("ask_30min_later") is not None]
        fz = [x for x in b if (per.get(x["ticker"]) or {}).get("frozen")]
        out[rule] = dict(
            firing_rate_yes=(sum(1 for m in yes if m["ticker"] in fired) / float(len(yes))) if yes else None,
            firing_rate_no=(sum(1 for m in no if m["ticker"] in fired) / float(len(no))) if no else None,
            by_local_hour=hours,
            gauge_after_signal=dict(n=len(lags), never=len(b) - len(lags), median_minutes=lags[len(lags) // 2]
                                    if lags else None) if rule in ("Q", "S") else None,
            ask_move_30min_mean=(sum(moves) / len(moves)) if moves else None, ask_move_30min_n=len(moves),
            frozen_days=dict(signals=len(fz), wins=sum(1 for x in fz if x["win"]),
                             profit=round(sum(x["profit"] for x in fz), 4)),
            not_frozen=dict(signals=len(b) - len(fz), wins=sum(1 for x in b if x["win"]) - sum(1 for x in fz if x["win"]),
                            profit=round(sum(x["profit"] for x in b) - sum(x["profit"] for x in fz), 4)))
    qc = bets["Qc"]
    out["Q_centre_cell"] = dict(signals=len(qc), wins=sum(1 for x in qc if x["win"]),
                                profit=round(sum(x["profit"] for x in qc), 4))
    miss_out, miss_hour, miss_date, unknown = {}, {}, {}, {}
    for t, p in per.items():
        res = results.get(t) or "unknown"
        d = t.split("-")[1] if "-" in t else "?"
        x = miss_out.setdefault(res, dict(missing=0, total=0))
        x["missing"] += p.get("q_missing", 0)
        x["total"] += p.get("q_total", 0)
        miss_date[d] = miss_date.get(d, 0) + p.get("q_missing", 0)
        for h, n in (p.get("q_missing_by_hour") or {}).items():
            miss_hour[h] = miss_hour.get(h, 0) + n
        for c, n in (p.get("unknown_codes") or {}).items():
            unknown[c] = unknown.get(c, 0) + n
    out["missing_q_decision_times"] = dict(by_outcome=miss_out, by_utc_hour=miss_hour, by_market_date=miss_date)
    out["unknown_flag_codes"] = unknown
    out["frozen_markets"] = sum(1 for m in inc if (per.get(m["ticker"]) or {}).get("frozen"))
    out["no_price"] = srec.get("no_price")
    out["lastmodified_delay_seconds"] = srec.get("delays")
    out["mrms_version_by_day"] = srec.get("mrms_version")
    agree = [(gauge_rain.get(m["ticker"]), results[m["ticker"]] == "yes") for m in inc]
    agree = [(g, y) for g, y in agree if g is not None]
    out["gauge_agrees_with_result"] = dict(n=len(agree), agree=sum(1 for g, y in agree if g == y),
                                           gauge_yes_result_no=sum(1 for g, y in agree if g and not y),
                                           gauge_no_result_yes=sum(1 for g, y in agree if y and not g))
    return out


def gauge_rain_of(ms):
    """{ticker: the gauge's own reports showed 0.01 inch that day (None if lost)}, worked out at the score only."""
    gauge = load_metar(ms)
    out = {}
    for m in ms:
        counted, _ = market_gauge(m, gauge)
        out[m["ticker"]] = None if counted is None else any(h >= E.GAUGE_MIN for _, h in counted)
    return out


def _f(v, fmt="%+.4f"):
    return "n/a" if v is None else fmt % v


def result_md(res):
    L = ["# PLAN24 result (scored once)", "",
         "Plan: research/PLAN24.md (SHA-256 %s). Scored %s. Research only: nothing here justifies money." % (
             PLAN_SHA256[:12], res["scored"]), "",
         "Markets: %d listed, %d included, %d lost (%.1f%%), %d left out without a yes/no result." % (
             res["markets"], res["included"], res["lost"], 100 * res["lost_share"], len(res["left_out"]))]
    if res["plan_not_testable"]:
        L.append("**The whole plan reads not testable: %s.**" % res["plan_not_testable"])
    L += ["", "| rule | verdict |", "|---|---|"]
    for r in RULES:
        L.append("| %s | %s |" % (r, res["verdicts"][r]["verdict"]))
    L += ["", "| rule | column | signals | signal days | days | day mean | t | win rate | mean cost |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in RULES + ("Qc",):
        for seg, label in (("archive", "archive (outcomes partly seen)"), ("forward", "forward"), ("pooled", "pooled")):
            c = res["columns"][r][seg]
            L.append("| %s | %s | %d | %d | %d | %s | %s | %s | %s |" % (
                r, label, c["signals"], c["signal_days"], c["days"], _f(c["mean_day"]), _f(c["t"], "%.2f"),
                _f(c["win_rate"], "%.3f"), _f(c["mean_cost"], "%.4f")))
    L += ["", "Qc (centre cell) is descriptive only.", "", "## Checks", "", "```",
          json.dumps({r: res["verdicts"][r].get("checks") for r in RULES}, indent=1, sort_keys=True), "```", "",
          "## Descriptive only", "", "```", json.dumps(res["descriptive"], indent=1, sort_keys=True), "```"]
    return "\n".join(L) + "\n"


def score(now=None, today=None):
    jp, mp = result_paths()
    if os.path.exists(jp) or os.path.exists(mp):
        return None, "already scored; the plan is scored once"
    why = guard("score") or require("score")
    if why:
        return None, why
    today = today or utc_date(now_ts(now))
    if today < SCORE_FROM:
        return None, "score refused: the score runs from %s" % SCORE_FROM
    srec = load_signals()
    if srec is None:
        return None, "score refused: no intact signals file (or its SHA-256 differs from the committed one)"
    ms = load_markets()
    inc = [m["ticker"] for m in ms if m["ticker"] not in (srec.get("lost") or {})]
    with Network():
        results = fetch_results(inc)
    go, leave_out, why = score_ready(today, results)
    if not go:
        return None, why
    res = score_from(ms, srec, results, set(leave_out), gauge_rain_of(ms))
    res["scored"] = now_iso(now)
    with open(mp + ".tmp", "w", encoding="utf-8") as f:
        f.write(result_md(res))
    os.replace(mp + ".tmp", mp)
    jsonio.save(jp, res)
    return res, "scored: %s\nNOTE: copy research/results/plan24_result.* off the folder after the next pull." % (
        "; ".join("%s %s" % (r, res["verdicts"][r]["verdict"]) for r in RULES))


def status(now=None):
    lines = ["PLAN24:", "  identity: %s" % ("; ".join(identity_problems()) or "ok")]
    pr = load_probe()
    lines.append("  probe: %s" % ("not run" if pr is None else ("passed" if pr.get("passed") else "FAILED")))
    c, ok = P._read_json(counts_path())
    lines.append("  counts: %s" % (json.dumps((c or {}).get("left"), sort_keys=True) if ok and c else "none yet"))
    lines.append("  signals: %s" % ("stored" if os.path.exists(signals_sha_path()) else "not yet"))
    lines.append("  result: %s" % ("stored" if os.path.exists(result_paths()[0]) else "not yet"))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="PLAN24: MRMS radar against Kalshi's intraday rain price (research)")
    ap.add_argument("stage", choices=("freeze", "probe", "markets", "download", "signals", "score", "status"))
    ap.add_argument("--budget-minutes", type=float, default=None)
    ap.add_argument("--final", action="store_true", help="download only: the last pass before the signals")
    a = ap.parse_args(argv)
    if a.stage == "status":
        print(status())
        return 0
    if a.stage == "download":
        ok, msg = download(a.budget_minutes, final=a.final)
        print(msg)
        return 1 if "refused" in msg else 0
    fn = dict(freeze=freeze, probe=probe, markets=make_markets, signals=make_signals, score=score)[a.stage]
    rec, msg = fn()
    print(msg)
    if a.stage == "probe" and rec is not None and not rec.get("passed"):
        return 1
    return 0 if rec is not None else 1


if __name__ == "__main__":
    sys.exit(main())
