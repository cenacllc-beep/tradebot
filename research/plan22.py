"""PLAN22 (research/PLAN22.md, frozen 2026-12-02): Deribit's 30-day implied volatility (DVOL) as the volatility of a
random-walk model for Kalshi's 15-minute BTC and ETH "up or down" markets. Research and paper only: never part of the
gate, never connected to live.py, never writes paper.db or live.db, never calls an order endpoint. Not financial advice.

Stages (each refuses to run out of turn):
- freeze: the identity record, stored once in research/results/plan22_identity.json: SHA-256 of research/PLAN22.md
  (must be PLAN_SHA256), research/plan22.py and PLAN15's inspect.json, and the source hashes of every reused function
  of research/plan15.py, research/plan18.py and research/probe22.py (PINNED) and PLAN7's pinned statistics helpers.
- download: hourly DVOL (resolution 3600) for BTC and ETH from www.deribit.com's public get_volatility_index_data,
  with PROBE22's hardened client (host check, refused redirects, error 10028 retried, run budget, no response value in
  any error). Before the model exists: the fit part only (candles starting 2026-05-31 21:00 to 2026-08-31 23:00 UTC);
  after it: the score part (2026-08-31 21:00 to 2026-10-31 23:00 UTC). Nothing at or after 2026-11-01 00:00 UTC is
  requested or kept (a candle stamped there stops the run, nothing saved). Saved under research/data/plan22/.
- fit: once. Per asset, m (plan section 2) by log-loss on windows closing 2026-06-01..08-31: grid 0.20..3.00 step
  0.01, then golden-section within one step of the grid minimum to 1e-6; a grid minimum at a bound is "not testable
  (misspecified)". Also the Brier-fitted m (check), the constant-DVOL and realized-SD controls' own m, the fit
  period's floors (DVOL coverage, missing windows, the 97% agreement check). research/results/plan22_model.json,
  carrying the SHA-256 of its own content.
- score: once, windows closing 2026-09-01..10-31: Q-A and Q-M per asset, one Holm family of four at 10% one-sided;
  each test's p is the largest of the day-mean t, a Newey-West t (lag 6), a 7-day block bootstrap and the placebo
  (Q-M side flip; Q-A DVOL derangement). Coinbase minutes PLAN15's day files lack (minute 13) are re-read in memory
  with PLAN15's fetch_spot, never written. research/results/plan22_result.md, then .json.
- download2 / score2: stage 2 (windows closing 2027-01-01..02-28), only for the tests that passed stage 1, m frozen,
  Holm at 2.5% with the t floor 2.0. Both refuse before 2027-03-02. Nothing timestamped before 2027-01-01 00:00 UTC is
  requested or kept from any source (a request or answer that would breaks the run, nothing saved); windows whose
  inputs would need earlier data drop out. Stage 2 day files under research/data/plan22/stage2/; result in
  research/results/plan22_stage2_result.md and .json. Incomplete by 2027-04-30: "not confirmed".
- status: counts only.

Network: www.deribit.com (approved 2026-11-26), Coinbase Exchange's public candles and Kalshi's public API through
PLAN15's functions (approved earlier); User-Agent tradebot-paper-research/1.0; GETs only. Standard library only (the
plan does not allow numpy here).
  python research/plan22.py freeze|download|fit|score|download2|score2|status [--budget-minutes M]
Python 3.8+."""
import argparse
import ast
import hashlib
import json
import math
import os
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (HERE, ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import plan15 as P     # noqa: E402  (frozen; reused functions pinned by source hash below)
import plan18 as Q     # noqa: E402  (frozen; saved Jun-Aug data reading, payment, placebo)
import probe22 as PR   # noqa: E402  (PROBE22's hardened Deribit transport)
from tbcommon import jsonio   # noqa: E402

PLAN = "research/PLAN22.md"
PLAN_SHA256 = "59eab0f34b99a30ca38919a7a782ea6bb194a8719f31fa77d46b70c068f5d1bf"   # frozen 2026-12-02 (CHANGELOG)
ASSETS = ("BTC", "ETH")
KS = (2, 5, 10, 13)                       # decision minutes (section 2)
TAU_OFFSET = 2.0 / 3.0                    # tau = (15 - k) - 2/3 minutes (section 2)
YEAR_MIN = 525600.0                       # minutes in a 365-day year
CLIP = (0.005, 0.995)
STALE_S = 2 * 3600                        # D missing if its candle ended more than 2 hours before t_k
HOUR = 3600
GRID = (0.20, 3.00, 0.01)
GOLDEN_TOL = 1e-6
EDGE = 0.04                               # PLAN15's margin (P.EDGE, checked)
FILL_DELAY = 1
LATE = (3, 5)
FAMILY1, FAMILY2 = 0.10, 0.025            # stage 1 screen, stage 2 confirmation (section 5)
T_FLOOR2 = 2.0
NW_LAG = 6
BOOT_BLOCK_DAYS, BOOT_DRAWS = 7, 20000
PLACEBO_DRAWS = 2000
SEED = 22
MIN_SIGNALS, MIN_SIGNAL_DAYS = 200, 20    # Q-M floors
MIN_QA_DAYS, MIN_QA_ROWS = 20, 2000       # Q-A floors
MIN_DVOL_COVERAGE = 0.95
MAX_MISSING = 0.10
MIN_AGREE = 0.97                          # plan15.MIN_AGREE (checked)
Z80 = 0.8416

FIT = (date(2026, 6, 1), date(2026, 8, 31))
SCORE1 = (date(2026, 9, 1), date(2026, 10, 31))
STAGE2 = (date(2027, 1, 1), date(2027, 2, 28))
STAGE2_FROM = date(2027, 3, 2)
STAGE2_LATEST = date(2027, 4, 30)
FORBIDDEN = (date(2026, 11, 1), date(2026, 12, 31))   # never read (section 1)


def _ts(d, h=0):
    return int(datetime(d.year, d.month, d.day, h, tzinfo=timezone.utc).timestamp())


CUT1 = _ts(date(2026, 11, 1))             # stage 1: nothing at or after this, from any source
CUT2 = _ts(date(2027, 1, 1))              # stage 2: nothing before this, from any source
DVOL_PARTS = {                            # [first candle start, end) in seconds; candles stamped at the START of the hour
    "fit": (_ts(date(2026, 5, 31), 21), _ts(date(2026, 8, 31), 23)),
    "score": (_ts(date(2026, 8, 31), 21), _ts(date(2026, 10, 31), 23)),
    "stage2": (CUT2, _ts(date(2027, 2, 28), 23)),
}

RESULTS = os.path.join(HERE, "results")
DATA = os.path.join(HERE, "data", "plan22")
IDENTITY = os.path.join(RESULTS, "plan22_identity.json")
MODEL = os.path.join(RESULTS, "plan22_model.json")
RESULT = os.path.join(RESULTS, "plan22_result.json")
RESULT2 = os.path.join(RESULTS, "plan22_stage2_result.json")
AMENDMENTS = os.path.join(RESULTS, "plan22_amendments.json")

VERDICT_PASS1 = "passed the stage 1 screen: goes to stage 2 (not a lead)"
VERDICT_PASS2 = "confirmed on new windows: a lead that earns a forward paper rule (never real money directly)"
VERDICT_FAIL = "no edge shown"
VERDICT_NC = "not confirmed"
NOT_TESTABLE = "not testable"

# ---------- identity (section 7: reuse by source hash) ----------
PINNED = {
    'research/plan15.py:spot_close': 'ba8b683d3c9894af5fb2a0126e9873cd26cc05b46b0bd339763acbe1e85aa707',
    'research/plan15.py:spot_up': '308f371ad20c6f4e409343ad7189d7ec966898d7cb91e6959e2ff3374a6c78d8',
    'research/plan15.py:rw_prob': 'ced6926591a08f9907f3b18604a76447bccf2790e0842d1e28aae71a8bb484c6',
    'research/plan15.py:sigma_from': '5d85d21d53a040d66ad3f32f6ebf5361f0ae0f10b7bcee56d3ca1ace75773123',
    'research/plan15.py:phi': 'ba4efdc1bbc63c20601dfaa55591c042eff16ba6a47f5a7ccf6476282bb615f9',
    'research/plan15.py:quote': '0a32da65c644ec9996352d47ddd43f6a3ba0c613746868ca89ed650e9fb329d1',
    'research/plan15.py:mid_of': '2651f70fc8630e4d866d187050b082833f643aabad7af0e5244f42319f154494',
    'research/plan15.py:side_ask': '4eea807da670492d90b22ab929c17e82bcfd5460ff18110ecc93938cbd4e5c64',
    'research/plan15.py:fill': 'fffe8074bb1f3755ba23e68461357898489aff3193064b3fe70a0bfb690a0fb6',
    'research/plan15.py:fee': '07632d41b655d7badfe143dad98a2e2e3479c747090eb600d311a8d64dc20b74',
    'research/plan15.py:signal': '319fb26ad9bed1fff294a579cfe552990416ae5e599059b5961f009e507c941e',
    'research/plan15.py:multiplier_at': '21a4ea6760fd163b23c1cc7e6da6be08b9c6ec3b4e235a267fb3cd88322c20f4',
    'research/plan15.py:fee_schedule': 'c6e025117b7d533fec3b9eeb7b4837e9d812a71d6a212188c2d5c99b13486e7b',
    'research/plan15.py:y_of': '7f058abca5a116a30a7b63bb0ec1509210eacaa90f9fad3dd89eac7a9bfeedd1',
    'research/plan15.py:reference': 'c412dd4d18934d2c58c8f0992da7642c257815a872ae49cfc31a2458008c311c',
    'research/plan15.py:profit': 'a33defdb5585de44230f8c3266964d829964bf8fbdd4c5d28791755eec72d5ff',
    'research/plan15.py:p_one_sided': '5cffc0dfa3defd3847dae2f6d62b827164532509287223888994b1bff1942b4c',
    'research/plan15.py:median': 'a4a46d6a1f4965731913e929470686518f563fdd845466c317d4e02b3aae9f2f',
    'research/plan15.py:_read_json': '48376e0a94a734b264d9e690e4699fa423d9f79bec6b236f52e26f6c50298a98',
    'research/plan15.py:save_gz': 'a4918c964d2166b9c26a432ef6eecc3e81f6c27c999c1b7410915a2b8aec5861',
    'research/plan15.py:day_start': 'f75988aef74032546f4e48e45d3ec38d53f37ba3d589fd129f8fa9140e32f077',
    'research/plan15.py:days_of': 'db26d6e05195f068f394ae1e4e57ed411594ab53f5d1bd727d98b32aeee7dcb1',
    'research/plan15.py:utc_day': '8c73342fcd387bbdb04576338c2e24142e3abaee4de5790ccd48d829bf20f450',
    'research/plan15.py:window_day': 'cfc9b5bf7e72b9a296dcabfb6b51714d75dfa5926ba53af62711deb04b9c0b04',
    'research/plan15.py:num': 'e12d2fd69e485d481d9bbce060d70b617b85386d839731e16cd8f89cdea8cc64',
    'research/plan15.py:ts_of': 'd38be6954a3abfce9d0b0c9182acf0de4b2c6d675e2674dcd18054ed85e8babf',
    'research/plan15.py:fetch_spot': '6cf6f8b3fe7864a6dc992cc9a7e3634b317fe80b572973e9b29ac5faedeea891',
    'research/plan15.py:fetch_candles': '5ca444c75bfdc218f3e5c48397b671c39c37b56e3a0e5a13d766b5118359a00e',
    'research/plan15.py:fetch_trades': '574675aa7821730753f64b9177a283c3e31b08ccf6d25a26c3bef51fc35ae08c',
    'research/plan15.py:kalshi_minutes': '24c67c0a8b04ff171a420334c4b0cad67693163625c15dc961a716abbc04fca2',
    'research/plan15.py:trade_minutes': '942634a3df45b3b09635f899b844d0f93e17640db251dd80e0facb62fb5dfbb3',
    'research/plan15.py:coinbase_ohlc': 'f60319388b88eefc3f8d5b4be3baf310bf3f7ab930576c5739d1c509815ce5c0',
    'research/plan15.py:kalshi_end': 'fc6ad807fbf3fbcf3f841619295ef7789c00733274df8e707adc918952d6773a',
    'research/plan15.py:_cfield': '90cbe573fffe47134ac3a4b62102c3b5574d6fad80038388182688f394c0820f',
    'research/plan15.py:kalshi_pages': 'a959e70153b4a74ab12e01a0994e56fd7950f42b1ff6ff7c9ba7a1a754b0bb2c',
    'research/plan15.py:load_days': 'e25c169996a1257c7a84eca749455ca4554f975a103cde7fe1b343837571c009',
    'research/plan15.py:day_path': '208a0a9ed7b14497e16c9de9f4b018b3ee1d45dc8ca40969ecccc46273a1e675',
    'research/plan15.py:load_inspect': '5e261eb3b77fcf0ca8b6d03f59fb4aba45c4466091f4f2a27ef2d6fd5132a995',
    'research/plan18.py:pay': '718f4e6bf91ff515f6efb605407974f38c6268474105f8f84f126a7c89849534',
    'research/plan18.py:fee_fine': 'bedf2f89553fc4c93d10c14a6d25b7a736d894d4b419ea3a67c94bc64a84ad19',
    'research/plan18.py:filled': 'f34d995bacb6ac435ffb082d3241532aa55c04c34d5d17d81136cdc7c4891186',
    'research/plan18.py:profit': '6814c84a7cc077c525c154f48057e7b6fc9a5b6484560df5807ccb944d4b4291',
    'research/plan18.py:day_means': '20f341d89632e53c12ce0aab0d33ec7401b41771d675336c8e183f21962b4673',
    'research/plan18.py:placebo_p': '01a0b459c2aa8c365d401dcbda8b4a33837bd6f869b33ff2a46d32423987ae5e',
    'research/plan18.py:comp_path': '895dbd4f17c2df7636cff6dffc8775b34c16a76e099d70c9dfcdeb3993b5717f',
    'research/plan18.py:kal_path': 'f7436dd3757867913183bfa7f29a8bdcac92c5e692fef4b738a88aeb0db2dacd',
    'research/plan18.py:load_comps': '4ae6ecf0c8573588207f9b4834508a4eb2f95d37730da8962a142c76d860a233',
    'research/plan18.py:load_kalshi': '8f9ed5fa4872eb2eb61941f3bff6a15b0dc318099f7c59a1f24cd4d8ac0e4446',
    'research/plan18.py:windows_of': '747b7832f7872c78e61ebc014a2b346600aabaf2d185ca5b686924357a93c934',
    'research/plan18.py:amendment_steps': '877272357cf4ba542c653e1418e4f6febd1c91233355904b0bedd7f47eaed5ea',
    'research/plan18.py:_approved': '337b60046a5e4255d07e0931e30d7a139b7e02b85eb9883acb7334f683b7550e',
    'research/plan18.py:amendment_ids': '17a6306dbc5d7e79d475ce56c06298b0208368a990bf53cfbe75a191d59998dd',
    'research/plan18.py:_reaches': '8c264a9f3d28a4251af1267b9a057ab2bd8800857e033315a3820a0795a68954',
    'research/probe22.py:_NoRedirect': '749119d48b88d40dc199e619fb185adcadda1a7f840704613f55cfdd5882753c',
    'research/probe22.py:_read': '7415355550d78e64c7f4c9ed4ad977a52262a0dc6f1918474be06aa7aed2d7a4',
    'research/probe22.py:_urllib_transport': '5e9902e19a422e44294c9e0c24fc9f4305f1ec38b772a26916cd6a1bb5b2b66e',
    'research/probe22.py:_retry_after': 'cbab570c6b61aad98518f041c5c9aed4887232b3d4cd0746d0ccc4739a472d9e',
    'research/probe22.py:_is_int': '552834c49af8fd035430a151ecc2ddb14a93b1566424108c50f6abd6679efd05',
    'research/probe22.py:_is_num': '8f8afca391a935fd89adf825f21484ac7f91b9c04ffb77c49c50ba6a35905523',
    'research/plan15.py:http_kalshi': 'b44cc1e770191a70412a3ca1a9a8dcf73372175827f7f2b48c5b5a7d9418d7c0',
    'research/plan15.py:http_coinbase': 'c51c3a3c39f4bbb7682a80533689b83a719c02dfc0d33aaa533f0d824358bedb',
    'research/plan15.py:_client': '98a346533f53a286da2005c66ae263d530df83bdc76683fd158be03d69539805',
    'research/plan15.py:UrllibClient': 'c92e5b778998503f948b3880636dfcb8a77abf45bd46d533446f8848157dc4c6',
}
PINNED_FILES = {"tbcommon/httpclient.py": 'eed6e77023dec549dea38db4027b0d872bc35db4edf77e30a07ff77b0b4bef6d'}   # the JSON client under PLAN15's UrllibClient (retries, rate limit)
HOSTS = {"kalshi": "api.elections.kalshi.com", "coinbase": "api.exchange.coinbase.com"}
PINNED_CONSTANTS = dict(T_MIN=15, SIGMA_MIN=60, EDGE=0.04, MIN_AGREE=0.97, SPOT_AGREE_MEASURE="ohlc15",
                        CARRY_FORWARD_QUOTE=True, CARRY_MAX_MIN=5, WINDOWS_PER_DAY=96, COINBASE_MAX=300,
                        COINBASE="https://api.exchange.coinbase.com")
FROZEN_FILES = ("research/PLAN22.md", "research/plan22.py")


_SRC = {}


def _sources(path):
    """{name: SHA-256 of its source} for a file's top-level functions and classes, parsed once per file version."""
    try:
        st = os.stat(path)
        key = (path, st.st_mtime_ns, st.st_size)
    except OSError:
        return {}
    if key not in _SRC:
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read().replace("\r\n", "\n")
            tree = ast.parse(text)
        except (OSError, SyntaxError, ValueError):
            return {}
        out = {}
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name not in out:
                seg = ast.get_source_segment(text, node)
                out[node.name] = P._sha(seg) if seg else None
        _SRC[key] = out
    return _SRC[key]


def source_hash(path, name):
    """SHA-256 of a top-level function's or class's source text (line endings normalized), or None."""
    return _sources(path).get(name)


def pin_problems(root=ROOT):
    bad = []
    for k, want in sorted(PINNED.items()):
        f, name = k.split(":")
        if source_hash(os.path.join(root, *f.split("/")), name) != want:
            bad.append(k)
    for f, want in PINNED_FILES.items():
        if P.file_hash(os.path.join(root, *f.split("/"))) != want:
            bad.append(f)
    for name, want in PINNED_CONSTANTS.items():
        if getattr(P, name, None) != want:
            bad.append("research/plan15.py:%s" % name)
    if P.SERIES != {"BTC": "KXBTC15M", "ETH": "KXETH15M"} or P.SPOT != {"BTC": "BTC-USD", "ETH": "ETH-USD"}:
        bad.append("research/plan15.py:SERIES/SPOT")
    return bad + P.plan7_problems(root)


def identity_now(root=ROOT):
    out = {"file:research/PLAN22.md": P.bytes_hash(os.path.join(root, "research", "PLAN22.md")),
           "file:research/plan22.py": P.file_hash(os.path.join(root, "research", "plan22.py")),
           "file:research/results/plan15/inspect.json": P.file_hash(P.INSPECT)}
    for k in PINNED:
        f, name = k.split(":")
        out[k] = source_hash(os.path.join(root, *f.split("/")), name)
    for f in PINNED_FILES:
        out["file:" + f] = P.file_hash(os.path.join(root, *f.split("/")))
    return out


def amendment_ids(path=None):
    return Q.amendment_ids(path or AMENDMENTS)


def identity_problems(root=ROOT, path=None, amend_path=None):
    rec, ok = P._read_json(path or IDENTITY)
    if not ok or not isinstance(rec, dict) or not isinstance(rec.get("identity"), dict):
        return ["no identity record (run freeze first)" if ok and rec is None else "identity record damaged"]
    now = identity_now(root)
    steps = Q.amendment_steps(amend_path or AMENDMENTS)
    bad = sorted(k for k, v in rec["identity"].items() if not Q._reaches(steps.get(k, {}), v, now.get(k)))
    if P.bytes_hash(os.path.join(root, *PLAN.split("/"))) != PLAN_SHA256:
        bad.append("research/PLAN22.md differs from its frozen SHA-256")
    return bad + pin_problems(root)


def freeze(root=ROOT, path=None, now=None):
    path = path or IDENTITY
    if os.path.exists(path):
        return None, "already frozen (%s); stored once" % path
    if P.bytes_hash(os.path.join(root, *PLAN.split("/"))) != PLAN_SHA256:
        return None, "research/PLAN22.md differs from its frozen SHA-256; nothing saved"
    bad = pin_problems(root)
    if bad:
        return None, "reused code differs from its pins (%s); nothing saved" % ", ".join(bad)
    rec = dict(plan=PLAN, plan_sha256=PLAN_SHA256, identity=identity_now(root),
               frozen=datetime.fromtimestamp(time.time() if now is None else now, timezone.utc).isoformat())
    if any(v is None for v in rec["identity"].values()):
        return None, "a frozen file could not be read"
    jsonio.save(path, rec)
    return rec, "frozen: %s" % path


# ---------- time guards (sections 1 and 4) ----------
class Stop(Exception):
    """The run stops and saves nothing. Fixed texts only: never a value from a response."""


def utc_today(now=None):
    return datetime.fromtimestamp(time.time() if now is None else now, timezone.utc).date()


def assert_stage1_day(d):
    if d >= FORBIDDEN[0]:
        raise Stop("stage 1 must not read anything dated 2026-11-01 or later (PLAN22 sections 1 and 4)")


def assert_stage2_day(d):
    if d < STAGE2[0]:
        raise Stop("stage 2 must not read anything dated before 2027-01-01 (PLAN22 section 4)")


COINBASE_PATH = re.compile(r"^/products/(BTC|ETH)-USD/candles$")


class Guard(object):
    """Wraps PLAN15's two HTTP functions for the length of a stage. Stage 1: no Kalshi request at all (saved files
    only) and Coinbase only before 2026-11-01 00:00 UTC. Stage 2: every request bounded below by 2027-01-01 00:00 UTC
    and every answer's timestamps at or after it; anything else stops the run (fail closed)."""

    def __init__(self, stage):
        self.stage = stage
        self.kalshi_calls = self.coinbase_calls = 0

    def __enter__(self):
        for name, host in HOSTS.items():
            got = urllib.parse.urlsplit(P._client(name).base)
            if got.scheme != "https" or got.hostname != host:
                raise Stop("the %s client does not point at https://%s" % (name, host))
        self._opener = getattr(urllib.request, "_opener", None)
        urllib.request.install_opener(urllib.request.build_opener(PR._NoRedirect))   # a 3xx is never followed
        self._k, self._c = P.http_kalshi, P.http_coinbase
        P.http_kalshi, P.http_coinbase = self.kalshi, self.coinbase
        return self

    def __exit__(self, *a):
        P.http_kalshi, P.http_coinbase = self._k, self._c
        urllib.request._opener = self._opener
        return False

    # Coinbase: params start/end are ISO times; each row [start, low, high, open, close, volume] covers [start, start+60)
    def coinbase(self, path, params=None):
        if not COINBASE_PATH.match(path or ""):
            raise Stop("Coinbase path not allowed")
        q = params or {}
        a, b = P.ts_of(q.get("start")), P.ts_of(q.get("end"))
        if a is None or b is None:
            raise Stop("Coinbase request without a start and end")
        if self.stage == 1 and not (b + 60 <= CUT1 and a + 60 <= CUT1):
            raise Stop("stage 1 Coinbase request would reach 2026-11-01 (PLAN22 section 1)")
        if self.stage == 2 and a < CUT2:
            raise Stop("stage 2 Coinbase request would read before 2027-01-01 (PLAN22 section 4)")
        self.coinbase_calls += 1
        rows = self._c(path, params)
        for r in rows if isinstance(rows, list) else []:
            if not (isinstance(r, list) and r and isinstance(r[0], (int, float))):
                continue
            if self.stage == 1 and int(r[0]) + 60 > CUT1:
                raise Stop("Coinbase answered with a minute of 2026-11-01 or later; nothing saved")
            if self.stage == 2 and int(r[0]) < CUT2:
                raise Stop("Coinbase answered with a minute before 2027-01-01; nothing saved")
        return rows

    def kalshi(self, path, params=None):
        if self.stage == 1:
            raise Stop("stage 1 reads Kalshi only from the saved day files")
        q = dict(params or {})
        lows = dict(markets=("min_close_ts", CUT2 + 900), candles=("start_ts", CUT2), trades=("min_ts", CUT2))
        if path.startswith("/series/") and path.endswith("/candlesticks") or \
                (path.startswith("/historical/markets/") and path.endswith("/candlesticks")):
            kind = "candles"
        elif path == "/markets":
            kind = "markets"
        elif path == "/historical/markets":
            kind = "archive"
        elif path in ("/markets/trades", "/historical/trades"):
            kind = "trades"
        elif path in ("/series/%s" % s for s in P.SERIES.values()):
            kind = "series"
        else:
            raise Stop("stage 2: Kalshi path not allowed")
        if kind == "archive":   # the archive ignores time filters: only explicit stage 2 tickers, never unbounded
            tk = [t for t in str(q.get("tickers") or "").split(",") if t]
            extra = set(q) - {"tickers", "limit", "cursor"}
            if not tk or extra or any(t not in ALLOWED2 for t in tk):
                raise Stop("stage 2: the archive is asked only for explicit 2027 tickers")
        elif kind != "series":
            key, low = lows[kind]
            v = P.num(q.get(key))
            if v is None or v < low:
                raise Stop("stage 2 Kalshi request without a lower time bound at or after 2027-01-01")
        self.kalshi_calls += 1
        j = self._k(path, params) or {}
        for m in j.get("markets") or []:
            c, o = P.ts_of(m.get("close_time")), P.ts_of(m.get("open_time"))
            if c is None or c < CUT2 + 900 or (o is not None and o < CUT2):
                raise Stop("Kalshi answered with a market record before 2027-01-01; nothing saved")
        for c in j.get("candlesticks") or []:
            e = P.num(c.get("end_period_ts"))
            if e is None or e - 60 < CUT2:
                raise Stop("Kalshi answered with a candle before 2027-01-01; nothing saved")
        for t in j.get("trades") or []:
            x = P.ts_of(t.get("created_time"))
            if x is None or x < CUT2:
                raise Stop("Kalshi answered with a trade before 2027-01-01; nothing saved")
        return j


# ---------- Deribit (PROBE22's hardened client, bounds per stage) ----------
UA = PR.UA
HOST, PATH = PR.HOST, PR.PATH
TRANSPORT = PR._urllib_transport          # replaceable in tests: (url, headers, timeout) -> (status, headers, body)
CLOCK = time.time
SLEEP = time.sleep
MIN_GAP_S = 1.0
RETRIES = 3
BUDGET_S = [60 * 60]
_last = [None]
RUN_START = [None]
MAX_PAGES = 200


def check_url(url, lo_ms, hi_ms):
    """Only https GETs to Deribit's public volatility index endpoint, the start and end inside [lo_ms, hi_ms)."""
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https" or u.hostname != HOST or u.port not in (None, 443) or u.username or u.password:
        raise Stop("host check: only https://%s is allowed" % HOST)
    if u.path != PATH:
        raise Stop("host check: only %s is allowed" % PATH)
    q = dict(urllib.parse.parse_qsl(u.query))
    if set(q) != {"currency", "start_timestamp", "end_timestamp", "resolution"} or q["resolution"] != "3600":
        raise Stop("host check: unexpected query fields")
    a, b = int(q["start_timestamp"]), int(q["end_timestamp"])
    if a < lo_ms or b >= hi_ms or a > b:
        raise Stop("DVOL request outside the stage's dates (PLAN22 sections 1 and 4)")
    if b >= CUT1 * 1000 and a < CUT2 * 1000:
        raise Stop("DVOL request would touch 2026-11-01..12-31 (PLAN22 section 1)")
    return url


def dvol_get(currency, start_ms, end_ms, lo_ms, hi_ms):
    """One GET, as probe22.get: at most one a second, Retry-After honoured up to 60 s, retried on 429, 5xx, Deribit's
    error 10028 and network errors; fixed error texts."""
    url = "https://%s%s?%s" % (HOST, PATH, urllib.parse.urlencode(
        [("currency", currency), ("start_timestamp", str(int(start_ms))), ("end_timestamp", str(int(end_ms))),
         ("resolution", "3600")]))
    check_url(url, lo_ms, hi_ms)
    err = None
    for attempt in range(RETRIES + 1):
        if RUN_START[0] is not None and CLOCK() - RUN_START[0] > BUDGET_S[0]:
            raise RuntimeError("run budget reached")
        if _last[0] is not None:
            wait = MIN_GAP_S - (CLOCK() - _last[0])
            if wait > 0:
                SLEEP(wait)
        _last[0] = CLOCK()
        last_try = attempt == RETRIES
        try:
            status, headers, body = TRANSPORT(url, {"User-Agent": UA, "Accept": "application/json"}, 30)
        except PR.ProbeStop:
            raise Stop("redirect or oversized answer refused")
        except Exception as e:   # noqa: BLE001  (network error: retried)
            err = "network %s" % type(e).__name__
            if not last_try:
                SLEEP(2 * (attempt + 1))
            continue
        try:
            j = json.loads(body.decode("utf-8"))
            if not isinstance(j, dict):
                raise ValueError
        except Exception:   # noqa: BLE001
            j = None
        e = (j or {}).get("error")
        code = e.get("code") if isinstance(e, dict) else None
        if status == 429 or status >= 500 or code == 10028:
            err = "HTTP %d%s" % (status, ", error code 10028" if code == 10028 else "")
            if not last_try:
                ra = PR._retry_after(headers)
                SLEEP(ra if ra is not None else 5 * (attempt + 1))
            continue
        if j is None:
            raise RuntimeError("HTTP %d, body is not a JSON object" % status)
        if status != 200 or e is not None:
            raise RuntimeError("HTTP %d, error code %s" % (status, code if PR._is_int(code) else "?"))
        return j
    raise RuntimeError("gave up after %d tries (%s)" % (RETRIES + 1, err))


def dvol_range(currency, part):
    """{start ms: [t, o, h, l, c]} for candles starting in the part's [first, end), paging back with `continuation`.
    A candle stamped outside the stage's hard bounds stops the run; one outside the part is dropped."""
    first, end = DVOL_PARTS[part]
    lo_ms, hi_ms = first * 1000, end * 1000
    hard = (CUT2 * 1000, None) if part == "stage2" else (None, CUT1 * 1000)
    if part == "stage2" and first < CUT2:
        raise Stop("stage 2 DVOL part starts before 2027-01-01")
    if part != "stage2" and end > CUT1:
        raise Stop("stage 1 DVOL part reaches 2026-11-01")
    out = {}
    cur_end = hi_ms - 1
    for _ in range(MAX_PAGES):
        j = dvol_get(currency, lo_ms, cur_end, lo_ms, hi_ms)
        try:
            res = j["result"]
            data = res["data"]
            cont = res.get("continuation")
            if not isinstance(data, list) or not (cont is None or PR._is_int(cont)):
                raise ValueError
        except Exception:   # noqa: BLE001
            raise RuntimeError("malformed response (result, data or continuation)")
        for c in data:
            if not (isinstance(c, list) and len(c) == 5 and PR._is_int(c[0]) and all(PR._is_num(x) for x in c[1:5])):
                raise Stop("malformed DVOL candle; nothing saved")
            t = c[0]
            if (hard[0] is not None and t < hard[0]) or (hard[1] is not None and t >= hard[1]):
                raise Stop("a DVOL candle %s came back (PLAN22 sections 1 and 4); nothing saved" % (
                    "before 2027-01-01" if part == "stage2" else "at or after 2026-11-01"))
            if t % (HOUR * 1000):
                raise Stop("a DVOL candle off the hour came back; nothing saved")
            if lo_ms <= t < hi_ms:
                out[t] = [int(t)] + [float(x) for x in c[1:5]]
        if cont is None or not data or cont >= cur_end or cont < lo_ms:
            break
        cur_end = cont
    else:
        raise RuntimeError("page limit reached")
    return out


def dvol_path(part, currency):
    return os.path.join(DATA, "dvol_%s_%s.json.gz" % (part, currency))


def load_dvol(part, currency):
    """{start s: close} from the saved part, or None."""
    o, ok = P._read_json(dvol_path(part, currency))
    if not (ok and isinstance(o, dict) and isinstance(o.get("candles"), list)):
        return None
    return {int(c[0]) // 1000: float(c[4]) for c in o["candles"]}


def download(budget_minutes=None, now=None, log=print):
    bad = identity_problems()
    if bad:
        return False, "not frozen or changed (%s); no download" % ", ".join(bad)
    part = "score" if os.path.exists(MODEL) else "fit"
    if part == "score":
        _, why = load_model()
        if why:
            return False, why
    return _download_parts([part], budget_minutes, now, log)


def _download_parts(parts, budget_minutes=None, now=None, log=print, assets=ASSETS):
    RUN_START[0] = CLOCK() if now is None else now
    if budget_minutes is not None:
        BUDGET_S[0] = 60 * budget_minutes
    done = 0
    for part in parts:
        for c in assets:
            path = dvol_path(part, c)
            if os.path.exists(path):
                continue
            got = dvol_range(c, part)
            P.save_gz(path, dict(currency=c, part=part, resolution="3600", label="start of the hour",
                                 range=[DVOL_PARTS[part][0], DVOL_PARTS[part][1]],
                                 candles=[got[t] for t in sorted(got)],
                                 saved=datetime.now(timezone.utc).isoformat()))
            done += 1
            log("PLAN22 DVOL %s %s: %d hourly candles saved" % (part, c, len(got)))
    return True, "download: %d DVOL files saved (%s)" % (done, ", ".join(parts))


# ---------- the model (section 2) ----------
def dvol_at(dv, t, shift=0):
    """D_k: the close of the latest hourly candle (stamped at its START) that has ended by t + shift, i.e. stamped
    T with T + 3600 <= t + shift; None when that candle ended more than 2 hours before (section 2)."""
    tt = int(t + shift)
    top = (tt - HOUR) // HOUR * HOUR
    for j in range(3):
        T = top - j * HOUR
        if T in dv and tt - (T + HOUR) <= STALE_S:
            return dv[T]
    return None


def tau_min(k):
    return (P.T_MIN - k) - TAU_OFFSET


def z_of(lnr, sd_per_min, k):
    """ln(S_k/S_0) over the per-minute volatility times sqrt(tau); None when it cannot be formed."""
    if sd_per_min is None or not sd_per_min > 0:
        return None
    return lnr / (sd_per_min * math.sqrt(tau_min(k)))


def dvol_sd(D):
    """DVOL (annualised percent, 365-day year) as a per-minute SD."""
    return None if D is None or not D > 0 else (D / 100.0) / math.sqrt(YEAR_MIN)


_SQ2 = math.sqrt(2.0)


def prob(z, m):
    """p = Phi(z / m) clipped to 0.5%-99.5%; z = 0 (S_k = S_0) gives 0.5."""
    if z == 0:
        return 0.5
    p = 0.5 * (1.0 + math.erf(z / (m * _SQ2)))
    return min(max(p, CLIP[0]), CLIP[1])


def logloss(zs, ys, m):
    s = 0.0
    for z, y in zip(zs, ys):
        p = prob(z, m)
        s -= math.log(p) if y == 1.0 else math.log(1.0 - p)
    return s


def brier_sum(zs, ys, m):
    return sum((prob(z, m) - y) ** 2 for z, y in zip(zs, ys))


def grid_values():
    lo, hi, st = GRID
    n = int(round((hi - lo) / st))
    return [round(lo + i * st, 2) for i in range(n + 1)]


def golden(f, a, b, tol=GOLDEN_TOL):
    g = (math.sqrt(5.0) - 1) / 2
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = f(c), f(d)
    while b - a > tol:
        if fc <= fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = f(d)
    return (a + b) / 2


def fit_m(zs, ys, loss=logloss):
    """Grid 0.20..3.00 step 0.01, then golden-section within one step of the grid minimum to 1e-6 (section 2).
    A grid minimum at either bound: misspecified (no refinement)."""
    if len(zs) < 2:
        return dict(m=None, misspecified=True, rows=len(zs), reason="no rows")
    g = grid_values()
    losses = [loss(zs, ys, m) for m in g]
    i = min(range(len(g)), key=lambda j: (losses[j], j))
    out = dict(grid_min=g[i], grid_loss=losses[i], rows=len(zs), misspecified=i in (0, len(g) - 1))
    if out["misspecified"]:
        out.update(m=None, reason="grid minimum at the bound %.2f" % g[i])
        return out
    m = golden(lambda x: loss(zs, ys, x), g[i] - GRID[2], g[i] + GRID[2])
    out.update(m=m, loss=loss(zs, ys, m))
    return out


# ---------- rows (window, k) ----------
def coinbase_closes(comps):
    """{end of minute: close} from PLAN18's composite files (Coinbase's close, "CB", labelled by the end of the minute)."""
    cb = {}
    for d, c in comps.items():
        t0 = int(P.day_start(d))
        for j, v in enumerate(c["CB"]):
            if v is not None:
                cb[t0 + 60 * (j + 1)] = v
    return cb


def spot_at(w, i, cb):
    """S_i = plan15.spot_close(w, i); a minute the day file lacks is taken from the in-memory Coinbase closes."""
    v = P.spot_close(w, i)
    if v is None and cb is not None:
        v = cb.get(int(w["open"]) + 60 * i)
    return v


def realized_sd(w, cb):
    """PLAN15's 60-minute SD: the window's stored sigma, else plan15.sigma_from of the 61 Coinbase closes to the open."""
    s = (w.get("spot") or {}).get("sigma")
    if s:
        return s
    if cb is None:
        return None
    o = int(w["open"])
    return P.sigma_from([cb.get(o - 60 * i) for i in range(P.SIGMA_MIN, -1, -1)])


def make_rows(kal, cb, dv, drop=None):
    """[(day, window, k, row)] for windows with a yes/no result and S_0, S_k present. row: z_dvol (None when D_k is
    missing), lnr, D, mid (None when the minute-k candle is crossed or absent), q, sd_real, t_k. drop(w): True when
    a stage 2 window would need data from before 2027-01-01."""
    out = []
    for d in sorted(kal):
        for w in sorted(kal[d]["windows"], key=lambda x: x["close"]):
            if drop is not None and drop(w):
                continue
            y = P.y_of(w)
            s0 = spot_at(w, 0, cb)
            if y is None or not s0 or s0 <= 0:
                continue
            sr = realized_sd(w, cb)
            for k in KS:
                sk = spot_at(w, k, cb)
                if not sk or sk <= 0:
                    continue
                t = int(w["open"]) + 60 * k
                D = dvol_at(dv, t)
                lnr = math.log(sk / s0)
                q = P.quote(w, k)
                out.append(dict(day=d, w=w, k=k, y=y, lnr=lnr, D=D, t=t, z=z_of(lnr, dvol_sd(D), k),
                                zr=z_of(lnr, sr, k), sr=sr, sk=sk, s0=s0, q=q, mid=P.mid_of(q)))
    return out


def window_ok(w, cb):
    if P.y_of(w) is None or not spot_at(w, 0, cb):
        return False
    return all(spot_at(w, k, cb) and P.quote(w, k) is not None for k in KS)


def missing_share(kal, days, cb, drop=None):
    """Share of expected windows (96 a UTC day) absent, without a yes/no result, without Coinbase S_0 or S_k, or
    without a raw Kalshi candle at a decision minute (section 5's floor)."""
    exp = miss = 0
    for d in days:
        obj = kal.get(d) or {}
        ws = [w for w in obj.get("windows", []) if not (drop and drop(w))]
        n_drop = len(obj.get("windows", [])) - len(ws) + int(obj.get("dropped_before_2027") or 0)
        e = P.WINDOWS_PER_DAY - n_drop
        exp += e
        miss += max(0, e - len(ws)) + sum(1 for w in ws if not window_ok(w, cb))
    return (miss / float(exp)) if exp else 1.0


def agreement(kal, drop=None):
    """plan15.spot_up(w, use_ref=False) against Kalshi's result (section 1)."""
    n = a = 0
    for d in sorted(kal):
        for w in kal[d]["windows"]:
            if drop is not None and drop(w):
                continue
            y, u = P.y_of(w), P.spot_up(w, False)
            if y is None or u is None:
                continue
            n += 1
            a += int(bool(u) == (y == 1.0))
    return dict(windows=n, agree=(a / float(n)) if n else None)


def dvol_coverage(dv, first, last):
    a, b = int(P.day_start(first)), int(P.day_start(last)) + 86400
    hours = (b - a) // HOUR
    have = sum(1 for t in dv if a <= t < b)
    return have / float(hours) if hours else 0.0


def dvol_ratio_by_month(rows):
    """Mean of DVOL / (PLAN15's realized SD, annualised) by month of the window's close, one value per window (k=2)."""
    by = {}
    for r in rows:
        if r["k"] != KS[0] or r["D"] is None or not r["sr"]:
            continue
        key = r["day"].strftime("%Y-%m")
        by.setdefault(key, []).append((r["D"] / 100.0) / (r["sr"] * math.sqrt(YEAR_MIN)))
    return {k: dict(windows=len(v), mean_ratio=sum(v) / len(v)) for k, v in sorted(by.items())}


def median_of(v):
    return P.median(v)


# ---------- fit (section 2) ----------
def load_model(path=None):
    m, ok = P._read_json(path or MODEL)
    if not (ok and isinstance(m, dict) and isinstance(m.get("assets"), dict)):
        return None, "no model yet (run fit first)"
    body = {k: v for k, v in m.items() if k != "content_sha256"}
    if m.get("content_sha256") != P._sha(json.dumps(body, sort_keys=True)) or m.get("plan_sha256") != PLAN_SHA256:
        return None, "the model file differs from its recorded SHA-256 or was not fitted under this plan"
    return m, None


def fit_data(asset):
    comps, why = Q.load_comps(asset, FIT[0] - timedelta(days=1), FIT[1])
    if comps is None:
        return None, why
    kal, why = Q.load_kalshi(asset, FIT[0], FIT[1])
    if kal is None:
        return None, why
    dv = load_dvol("fit", asset)
    if dv is None:
        return None, "DVOL fit part for %s is not saved yet (run download)" % asset
    return (comps, kal, dv), None


def fit(path=None, data=None, now=None):
    """data (tests): {asset: (comps May31-Aug31, kalshi Jun1-Aug31, {DVOL start s: close})}."""
    path = path or MODEL
    if os.path.exists(path):
        return None, "already fitted (%s); fitted once" % path
    if data is None:
        bad = identity_problems()
        if bad:
            return None, "not frozen or changed (%s); no fit" % ", ".join(bad)
    model = dict(plan=PLAN, plan_sha256=PLAN_SHA256, period=[FIT[0].isoformat(), FIT[1].isoformat()],
                 grid=list(GRID), golden_tol=GOLDEN_TOL, ks=list(KS), clip=list(CLIP), assets={},
                 amendments=amendment_ids(),
                 notes=["fit rows: every (window, k) with a yes/no result, Coinbase S_0 and S_k and D_k present "
                        "(a crossed or absent minute-k candle does not remove a fit row: the fit does not use the mid)",
                        "S_k = plan15.spot_close(w, k); minutes the Kalshi day file lacks (always minute 13) come from "
                        "PLAN18's saved Coinbase closes",
                        "a fit-period floor failure makes the asset not testable for all its tests"],
                 fitted=datetime.fromtimestamp(time.time() if now is None else now, timezone.utc).isoformat())
    for a in ASSETS:
        if data is None:
            got, why = fit_data(a)
            if got is None:
                return None, why
            comps, kal, dv = got
        else:
            comps, kal, dv = data[a]
        for d in kal:
            if not (FIT[0] <= d <= FIT[1]):
                raise Stop("fit read a day outside June-August")
        if dv and max(dv) + HOUR > int(P.day_start(SCORE1[0])):
            raise Stop("fit was handed a DVOL candle that ends after 2026-08-31 (look-ahead)")
        cb = coinbase_closes(comps)
        rows = make_rows(kal, cb, dv)
        days = P.days_of(FIT[0], FIT[1])
        ent = dict(dvol_coverage=dvol_coverage(dv, FIT[0], FIT[1]), missing_share=missing_share(kal, days, cb),
                   agreement=agreement(kal), rows_all=len(rows))
        fr = [r for r in rows if r["z"] is not None]
        zs, ys = [r["z"] for r in fr], [r["y"] for r in fr]
        ent["fit"] = fit_m(zs, ys)
        ent["fit_brier"] = fit_m(zs, ys, brier_sum)
        ent["m_one_logloss"] = logloss(zs, ys, 1.0) if zs else None
        med = median_of([v for t, v in dv.items() if int(P.day_start(FIT[0])) <= t < int(P.day_start(FIT[1])) + 86400])
        ent["median_dvol"] = med
        zc = [z_of(r["lnr"], dvol_sd(med), r["k"]) for r in fr] if med else []
        ent["fit_constant"] = fit_m(zc, ys) if med else dict(m=None, misspecified=True, reason="no DVOL")
        rr = [r for r in rows if r["zr"] is not None]
        ent["fit_realized"] = fit_m([r["zr"] for r in rr], [r["y"] for r in rr])
        ent["dvol_ratio_by_month"] = dvol_ratio_by_month(rows)
        ent["s_k_check"] = _s_check(kal, cb)
        why = []
        if ent["dvol_coverage"] < MIN_DVOL_COVERAGE:
            why.append("DVOL covers under 95% of the fit period's hours")
        if ent["missing_share"] > MAX_MISSING:
            why.append("more than 10% of the fit period's windows miss Coinbase or Kalshi data")
        if ent["agreement"]["agree"] is None or ent["agreement"]["agree"] < MIN_AGREE:
            why.append("the 97% agreement check fails in the fit period")
        if ent["fit"]["misspecified"]:
            why.append("misspecified: m's grid minimum is at a bound")
        if why:
            ent["not_testable"] = "; ".join(why)
        model["assets"][a] = ent
    model["content_sha256"] = P._sha(json.dumps(model, sort_keys=True))
    jsonio.save(path, model)
    return model, "fitted; saved %s" % path


# ---------- statistics (section 5) ----------
def mean_se(v):
    return P.P7.mean_se(v)


def t_p(vals):
    """(t, df, one-sided p) for mean > 0."""
    m, se = mean_se(vals)
    if m is None:
        return None, None, 1.0
    t = (m / se) if se else (float("inf") if m > 0 else float("-inf"))
    df = len(vals) - 1
    p = P.p_one_sided(t, df) if math.isfinite(t) else (0.0 if t > 0 else 1.0)
    return t, df, p


def newey_west(vals, lag=NW_LAG):
    """(t, one-sided p for mean > 0) from a Bartlett-kernel long-run variance (lag 6), compared with the normal.
    vals: the day values in date order; a calendar day without a value is skipped, so the days on either side of it
    count as neighbours (the number of such gaps is reported with each test)."""
    n = len(vals)
    if n < 2:
        return None, 1.0
    m = sum(vals) / n
    e = [v - m for v in vals]
    lrv = sum(x * x for x in e) / n
    for l in range(1, min(lag, n - 1) + 1):
        g = sum(e[t] * e[t - l] for t in range(l, n)) / n
        lrv += 2 * (1 - l / float(lag + 1)) * g
    if not lrv > 0:
        return None, 1.0   # no usable long-run variance: fail closed
    t = m / math.sqrt(lrv / n)
    return t, 1.0 - P.phi(t)


def boot_p(dm, period, draws=None, seed=SEED):
    """Non-overlapping 7-day calendar blocks of the period (a short last block kept), resampled with replacement;
    statistic = the mean of the drawn day values; p = share of draws at or below zero (dm holds 'gain' values, > 0
    good)."""
    draws = draws or BOOT_DRAWS
    blocks = [period[i:i + BOOT_BLOCK_DAYS] for i in range(0, len(period), BOOT_BLOCK_DAYS)]
    blocks = [[dm[d] for d in b if d in dm] for b in blocks]
    if not any(blocks):
        return None
    rnd = random.Random(seed)
    n = low = 0
    while n < draws:
        vals = []
        for _ in range(len(blocks)):
            vals.extend(blocks[rnd.randrange(len(blocks))])
        if vals:
            n += 1
            low += int(sum(vals) / len(vals) <= 0)
    return low / float(draws)


def derangement(n, rnd):
    if n < 2:
        raise ValueError("a derangement needs at least two days")
    while True:
        p = list(range(n))
        rnd.shuffle(p)
        if all(p[i] != i for i in range(n)):
            return p


def qa_rows(rows):
    """Q-A rows: all inputs present and an uncrossed minute-k candle (section 3)."""
    return [r for r in rows if r["z"] is not None and r["mid"] is not None]


def qa_value(r, m, D=None, k=None):
    z = r["z"] if D is None else z_of(r["lnr"], dvol_sd(D), r["k"])
    if z is None:
        return None
    p = prob(z, m)
    return (p - r["y"]) ** 2 - (r["mid"] - r["y"]) ** 2


def qa_placebo_p(rows, m, dv, period, real, draws=None, seed=SEED):
    """Shuffled DVOL (section 5): each draw a random derangement of the period's days; a day's windows read the
    partner day's DVOL at the same hours (t shifted by whole days), m unchanged; statistic = mean of day means of
    Brier(p) - Brier(mid); p = (1 + draws at most the real one) / (draws + 1). Day values per (day, partner) are
    computed once (each depends only on the pair)."""
    draws = draws or PLACEBO_DRAWS
    by_day = {}
    for r in rows:
        by_day.setdefault(r["day"], []).append(r)
    idx = {d: i for i, d in enumerate(period)}
    table = {}
    for d, rs in by_day.items():
        for e in period:
            if e == d:
                continue
            shift = (e - d).days * 86400
            v = [qa_value(r, m, dvol_at(dv, r["t"], shift)) for r in rs]
            v = [x for x in v if x is not None]
            table[(d, e)] = (sum(v) / len(v)) if v else None
    rnd = random.Random(seed)
    hit = 0
    days_ = sorted(by_day)
    for _ in range(draws):
        perm = derangement(len(period), rnd)
        vals = [table[(d, period[perm[idx[d]]])] for d in days_]
        vals = [x for x in vals if x is not None]
        if vals and sum(vals) / len(vals) <= real + 1e-12:
            hit += 1
    return (1.0 + hit) / (1.0 + draws)


def qm_signals(rows, m, insp, asset):
    """Q-M: one contract per signal (p minus a side's ask at minute k at least 4 points), paid by plan18.pay (PLAN15's
    fill at the close of minute k + 1, fee to the hundredth of a cent and PLAN15's whole cent)."""
    out = []
    for r in qa_rows(rows):
        w, k = r["w"], r["k"]
        p = prob(r["z"], m)
        side = P.signal(p, r["q"])
        if side is None:
            continue
        other = "no" if side == "yes" else "yes"
        out.append(dict(day=r["day"], ticker=w["ticker"], k=k, side=side, y=r["y"], p=p,
                        fill=Q.pay(w, k, side, FILL_DELAY, insp, asset),
                        flip=Q.pay(w, k, other, FILL_DELAY, insp, asset),
                        late={dl: Q.pay(w, k, side, dl, insp, asset) for dl in LATE if k + dl <= P.T_MIN},
                        cap=(w.get("t") or {}).get(str(k + FILL_DELAY), 0.0)))
    return out


def qm_stats(sigs, period):
    fs = Q.filled(sigs)
    fc = Q.filled(sigs, cent=True)
    dm = Q.day_means(fs)
    st = dict(signals=len(sigs), signal_days=len({s["day"] for s in sigs}), filled=len(fs), days=len(dm))
    if st["signals"] < MIN_SIGNALS or st["signal_days"] < MIN_SIGNAL_DAYS:
        st["not_testable"] = "fewer than %d signals or fewer than %d days with a signal" % (MIN_SIGNALS, MIN_SIGNAL_DAYS)
    vals = [dm[d] for d in sorted(dm)]
    st["mean"], st["se"] = mean_se(vals)
    dmc = Q.day_means(fc)
    st["mean_cent"], st["se_cent"] = mean_se([dmc[d] for d in sorted(dmc)])
    if fs:
        st.update(per_contract=sum(x["profit"] for x in fs) / len(fs),
                  per_contract_cent=sum(x["profit"] for x in fc) / len(fc),
                  win_rate=sum(x["win"] for x in fs) / len(fs), mean_price=sum(x["price"] for x in fs) / len(fs),
                  capacity_median=P.median([x["cap"] for x in fs]))
        byw = {}
        for x in fs:
            byw.setdefault((x["day"], x["ticker"]), []).append(x["profit"])
        wd = {}
        for (d, _), v in byw.items():
            wd.setdefault(d, []).append(sum(v) / len(v))
        st["per_window_day_mean"], st["per_window_se"] = mean_se([sum(v) / len(v) for _, v in sorted(wd.items())])
        st["windows_with_fill"] = len(byw)
    st["by_minute"] = {}
    for k in KS:
        dk = Q.day_means([x for x in fs if x["k"] == k])
        dkc = Q.day_means([x for x in fc if x["k"] == k])
        a, b = mean_se([dk[d] for d in sorted(dk)])
        c, e = mean_se([dkc[d] for d in sorted(dkc)])
        st["by_minute"][str(k)] = dict(filled=sum(1 for x in fs if x["k"] == k), mean=a, se=b, mean_cent=c, se_cent=e)
    late = {}
    for dl in LATE:
        v = [P.profit(s["side"], s["late"][dl][0], s["late"][dl][1], s["y"]) for s in sigs
             if s["late"].get(dl) is not None]
        late["k+%d" % dl] = dict(filled=len(v), per_contract=(sum(v) / len(v)) if v else None)
    st["delayed_fills"] = late
    return st, fs, dm


def qa_stats(rows, m):
    qa = qa_rows(rows)
    by = {}
    for r in qa:
        by.setdefault(r["day"], []).append(qa_value(r, m))
    dm = {d: sum(v) / len(v) for d, v in by.items()}
    st = dict(rows=len(qa), days=len(dm))
    if st["days"] < MIN_QA_DAYS or st["rows"] < MIN_QA_ROWS:
        st["not_testable"] = "fewer than %d days or %d rows" % (MIN_QA_DAYS, MIN_QA_ROWS)
    st["mean"], st["se"] = mean_se([dm[d] for d in sorted(dm)])
    if qa:
        st["brier_p"] = sum((prob(r["z"], m) - r["y"]) ** 2 for r in qa) / len(qa)
        st["brier_mid"] = sum((r["mid"] - r["y"]) ** 2 for r in qa) / len(qa)
    return st, qa, dm


def run_tests(tests, period, family, floor):
    """Each test's p = the largest of the day-mean t, the Newey-West t, the block bootstrap and the placebo; Holm
    over the family (not-testable tests stay in it and do not pass). tests: dicts with name, kind, stats, gain
    (day -> value, > 0 good), placebo (callable returning p)."""
    for x in tests:
        st = x["stats"]
        if "not_testable" in st or not x["gain"] or len(x["gain"]) < 2:
            st.setdefault("not_testable", "fewer than 2 days")
            x["p"] = None
            continue
        vals = [x["gain"][d] for d in sorted(x["gain"])]
        st["t"], st["df"], st["p_t"] = t_p(vals)
        st["t_newey_west"], st["p_newey_west"] = newey_west(vals)
        ds = sorted(x["gain"])
        st["newey_west_gaps"] = sum(1 for a, b in zip(ds, ds[1:]) if (b - a).days > 1)
        st["p_boot"] = boot_p(x["gain"], period)
        st["p_placebo"] = x["placebo"]()
        x["p"] = max(st["p_t"], st["p_newey_west"], 1.0 if st["p_boot"] is None else st["p_boot"], st["p_placebo"])
    m = len(tests)
    order = sorted(tests, key=lambda x: (x["p"] if x["p"] is not None else 2.0, x["name"]))
    going = True
    for rank, x in enumerate(order):
        lvl = family / (m - rank)
        x["holm_rank"], x["holm_level"] = rank + 1, lvl
        st = x["stats"]
        if x["p"] is None:
            x["passed"] = False
            going = False
            continue
        tq = P.P7.t_quantile(lvl, st["df"])
        tcut = max(floor, tq) if floor else tq
        ok = going and x["p"] <= lvl and st["t"] > tcut
        st["t_cut"] = tcut
        x["passed"] = bool(ok)
        going = going and ok
    return order


def calibration(rows, m):
    cal = sorted((prob(r["z"], m), r["y"]) for r in qa_rows(rows))
    n = len(cal)
    return [dict(n=len(part), predicted=sum(p for p, _ in part) / len(part), actual=sum(y for _, y in part) / len(part))
            for part in (cal[i * n // 10:(i + 1) * n // 10] for i in range(10)) if part]


def controls(rows, ent):
    """Descriptive Briers on the Q-A rows: p (fitted m), m = 1, the constant-DVOL and realized-SD controls with their
    own m, PLAN15's RW as is, and the mid on each control's own rows."""
    qa = qa_rows(rows)
    out = {}

    def summ(name, pairs):
        if not pairs:
            out[name] = dict(rows=0)
            return
        by = {}
        for d, a, b in pairs:
            by.setdefault(d, []).append(a - b)
        mm, se = mean_se([sum(v) / len(v) for _, v in sorted(by.items())])
        out[name] = dict(rows=len(pairs), brier=sum(a for _, a, _ in pairs) / len(pairs),
                         brier_mid_same_rows=sum(b for _, _, b in pairs) / len(pairs), day_mean_vs_mid=mm, se=se)

    def bm(r):
        return (r["mid"] - r["y"]) ** 2
    m = ent["fit"]["m"]
    summ("dvol_fitted_m", [(r["day"], (prob(r["z"], m) - r["y"]) ** 2, bm(r)) for r in qa])
    summ("dvol_m_1", [(r["day"], (prob(r["z"], 1.0) - r["y"]) ** 2, bm(r)) for r in qa])
    mc, med = (ent.get("fit_constant") or {}).get("m"), ent.get("median_dvol")
    if mc and med:
        summ("constant_dvol", [(r["day"], (prob(z_of(r["lnr"], dvol_sd(med), r["k"]), mc) - r["y"]) ** 2, bm(r))
                               for r in qa])
    mr = (ent.get("fit_realized") or {}).get("m")
    rr = [r for r in rows if r["mid"] is not None and r["zr"] is not None]
    if mr:
        summ("realized_sd", [(r["day"], (prob(r["zr"], mr) - r["y"]) ** 2, bm(r)) for r in rr])
    summ("plan15_rw_as_is", [(r["day"], (P.rw_prob(r["sk"], r["s0"], r["sr"], r["k"]) - r["y"]) ** 2, bm(r))
                             for r in rr])
    return out


def power(st, family, days2=59):
    """Edge (or Brier gain) detectable at 80% power from the observed day-level SE: stage 1 at its first and last
    Holm levels, and stage 2 (59 days, 2.5%, t at least 2.0) scaled to 59 days."""
    se, df = st.get("se"), st.get("df") or (st.get("days", 0) - 1)
    if se is None or not df or df < 1:
        return None
    days = df + 1
    return dict(first_level=(P.P7.t_quantile(family / 4, df) + Z80) * se,
                last_level=(P.P7.t_quantile(family, df) + Z80) * se,
                stage2=(max(T_FLOOR2, P.P7.t_quantile(FAMILY2, days2 - 1)) + Z80) * se * math.sqrt(days / float(days2)))


# ---------- stage 1 score ----------
def score_spot(asset, kal, fetch=None):
    """In-memory Coinbase closes for the minutes PLAN15's Sep-Oct day files lack (minute 13 and any gap), with
    plan15.fetch_spot under the stage 1 guard. Never written."""
    fetch = fetch or P.fetch_spot
    cb = {}
    for d in sorted(kal):
        assert_stage1_day(d)
        a = int(P.day_start(d)) - P.T_MIN * 60 + 60 - (P.SIGMA_MIN + 1) * 60
        b = int(P.day_start(d)) + 86400 - P.T_MIN * 60
        if b > CUT1 - 60:
            raise Stop("stage 1 Coinbase re-read would reach 2026-11-01")
        for t, v in fetch(asset, a, b).items():
            if t > CUT1:
                raise Stop("a Coinbase minute of 2026-11-01 or later; nothing saved")
            cb[t] = v[3]
    return cb


def score(out_path=None, data=None, insp=None, model=None, fetch=None, now=None):
    """Stage 1, once. data (tests): {asset: (kalshi Sep-Oct day objects, {DVOL start s: close}, cb or None)}."""
    out_path = out_path or RESULT
    md_path = out_path[:-5] + ".md"
    if os.path.exists(out_path):
        return None, "already scored (%s exists); scored once" % out_path
    if data is None:
        bad = identity_problems()
        if bad:
            return None, "not frozen or changed (%s); no score" % ", ".join(bad)
    if model is None:
        model, why = load_model()
        if why:
            return None, why
    elif model.get("plan_sha256") != PLAN_SHA256:
        return None, "the model was not fitted under this plan; no score"
    insp = insp or P.load_inspect()
    if not insp:
        return None, "PLAN15's inspect.json is missing"
    period = P.days_of(SCORE1[0], SCORE1[1])
    res = dict(plan=PLAN, plan_sha256=PLAN_SHA256, stage=1, model_sha256=model.get("content_sha256"),
               scored=datetime.fromtimestamp(time.time() if now is None else now, timezone.utc).isoformat(),
               period=[period[0].isoformat(), period[-1].isoformat()], family=FAMILY1, assets={}, tests=[],
               amendments=amendment_ids(),
               settings=dict(ks=list(KS), edge=EDGE, clip=list(CLIP), nw_lag=NW_LAG, boot_block_days=BOOT_BLOCK_DAYS,
                             boot_draws=BOOT_DRAWS, placebo_draws=PLACEBO_DRAWS, seed=SEED, min_signals=MIN_SIGNALS,
                             min_signal_days=MIN_SIGNAL_DAYS, min_qa_days=MIN_QA_DAYS, min_qa_rows=MIN_QA_ROWS))
    tests = []
    with Guard(1):
        for a in ASSETS:
            ent = model["assets"].get(a) or {}
            info = dict(m=(ent.get("fit") or {}).get("m"), m_brier=(ent.get("fit_brier") or {}).get("m"),
                        fit=ent.get("fit"), fit_brier=ent.get("fit_brier"), fit_constant=ent.get("fit_constant"),
                        fit_realized=ent.get("fit_realized"), median_dvol_fit=ent.get("median_dvol"),
                        fit_floors=dict(dvol_coverage=ent.get("dvol_coverage"), missing_share=ent.get("missing_share"),
                                        agreement=ent.get("agreement")))
            res["assets"][a] = info
            if data is None:
                kal, missing = P.load_days(a, SCORE1[0], SCORE1[1])
                if missing:
                    return None, "PLAN15's day file %s %s is not saved" % (a, missing[0])
                dv = load_dvol("score", a)
                if dv is None:
                    return None, "DVOL score part for %s is not saved yet (run download)" % a
                cb = None
            else:
                kal, dv, cb = data[a]
            for d in kal:
                assert_stage1_day(d)
                if not (SCORE1[0] <= d <= SCORE1[1]):
                    raise Stop("score read a day outside September-October")
            if dv and max(dv) + HOUR > CUT1:
                raise Stop("a DVOL candle ending after 2026-11-01 00:00 UTC was handed to stage 1")
            unknown = [d for d in period if P.multiplier_at(insp, a, P.day_start(d) + 43200) is None]
            if unknown:
                return None, "fee multiplier unknown for %s on %d days; no score" % (a, len(unknown))
            if ent.get("not_testable"):
                for kind in ("Q-A", "Q-M"):
                    tests.append(dict(name="%s %s" % (a, kind), asset=a, kind=kind, gain={},
                                      stats=dict(not_testable=ent["not_testable"]), placebo=None))
                continue
            if cb is None:
                cb = score_spot(a, kal, fetch)
            ent_res = _score_asset(a, kal, dv, cb, ent, insp, period, tests, info)
            if ent_res:
                return None, ent_res
    run_tests(tests, period, FAMILY1, None)
    for x in tests:
        x["verdict"] = VERDICT_PASS1 if x.get("passed") else (NOT_TESTABLE if x["p"] is None else VERDICT_FAIL)
        x["stats"]["power"] = power(x["stats"], FAMILY1)
        res["tests"].append({k: v for k, v in x.items() if k not in ("gain", "placebo", "rows")})
    passed = [x["name"] for x in res["tests"] if x.get("passed")]
    res["passed"] = passed
    res["verdict"] = ("stage 1 screen passed by %s: stage 2 from 2027-03-02 (not a lead yet)" % ", ".join(passed)) \
        if passed else VERDICT_FAIL + " (stage 1 passed nothing: the plan ends)"
    res = _jsonable(res)
    with open(md_path + ".tmp", "w", encoding="utf-8") as f:
        f.write(markdown(res))
    os.replace(md_path + ".tmp", md_path)
    jsonio.save(out_path, res)
    return res, res["verdict"]


def _score_asset(a, kal, dv, cb, ent, insp, period, tests, info, stage=1, drop=None, which=("Q-A", "Q-M")):
    """Rows, floors and both tests for one asset (appended to tests). Returns an error text or None."""
    m = ent["fit"]["m"]
    rows = make_rows(kal, cb, dv, drop)
    agr = agreement(kal, drop)
    floors = dict(dvol_coverage=dvol_coverage(dv, period[0], period[-1]),
                  missing_share=missing_share(kal, period, cb, drop), agreement=agr)
    why = []
    if floors["dvol_coverage"] < MIN_DVOL_COVERAGE:
        why.append("DVOL covers under 95% of the period's hours")
    if floors["missing_share"] > MAX_MISSING:
        why.append("more than 10% of the period's windows miss Coinbase or Kalshi data")
    if agr["agree"] is None or agr["agree"] < MIN_AGREE:
        why.append("the 97% agreement check fails")
    info.update(floors=floors, rows_all=len(rows), rows_with_dvol=sum(1 for r in rows if r["z"] is not None),
                calibration_deciles=calibration(rows, m), controls=controls(rows, ent),
                dvol_ratio_by_month=dvol_ratio_by_month(rows),
                s_k_check=_s_check(kal, cb))
    if "Q-A" in which:
        st, qa, dm = qa_stats(rows, m)
        if why:
            st["not_testable"] = "; ".join(why)
        gain = {d: -v for d, v in dm.items()}
        real = st["mean"]
        tests.append(dict(name="%s Q-A" % a, asset=a, kind="Q-A", stats=st, gain=gain,
                          placebo=lambda qa=qa, m=m, dv=dv, real=real: qa_placebo_p(qa, m, dv, period, real)))
    if "Q-M" in which:
        sigs = qm_signals(rows, m, insp, a)
        st, fs, dm = qm_stats(sigs, period)
        if why:
            st["not_testable"] = "; ".join(why)
        real = st["mean"]
        tests.append(dict(name="%s Q-M" % a, asset=a, kind="Q-M", stats=st, gain=dm,
                          placebo=lambda fs=fs, real=real: Q.placebo_p(fs, real, PLACEBO_DRAWS, SEED)))
    return None


def _s_check(kal, cb):
    """How often plan15.spot_close(w, k) equals the in-memory Coinbase close at a kept minute (k = 2, 5, 10)."""
    if not cb:
        return None
    n = same = 0
    for d in kal:
        for w in kal[d]["windows"]:
            for k in (2, 5, 10):
                a, b = P.spot_close(w, k), cb.get(int(w["open"]) + 60 * k)
                if a is not None and b is not None:
                    n += 1
                    same += int(abs(a - b) < 0.005 + 1e-9)
    return dict(compared=n, equal=same)


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, date):
        return o.isoformat()
    if isinstance(o, float) and not math.isfinite(o):
        return str(o)
    return o


# ---------- stage 2 (section 4) ----------
KEEP2 = tuple(sorted({0, P.T_MIN} | set(KS) | {k + 1 for k in KS}))


def stage2_open(now=None):
    return utc_today(now) >= STAGE2_FROM


def drop2(w):
    """A stage 2 window whose inputs would need data from before 2027-01-01 (S_0 is the close of the minute ending
    at the open; the realized control reads the 61 closes ending at the open) drops out."""
    return int(w["open"]) - (P.SIGMA_MIN + 1) * 60 < CUT2


def stage1_passes(path=None):
    r, ok = P._read_json(path or RESULT)
    if not (ok and isinstance(r, dict) and r.get("plan_sha256") == PLAN_SHA256 and r.get("stage") == 1):
        return None
    return list(r.get("passed") or [])


def day2_path(asset, d):
    return os.path.join(DATA, "stage2", asset, "%s.json.gz" % d.isoformat())


MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")


def _first_sunday(y, mo, nth):
    d = date(y, mo, 1)
    d += timedelta(days=(6 - d.weekday()) % 7)
    return d + timedelta(days=7 * (nth - 1))


def eastern_offset(ts):
    """US Eastern offset in seconds (Kalshi's ticker clock): daylight time from the second Sunday of March 07:00 UTC to
    the first Sunday of November 06:00 UTC, standard time otherwise."""
    y = datetime.fromtimestamp(ts, timezone.utc).year
    a = _ts(_first_sunday(y, 3, 2), 7)
    b = _ts(_first_sunday(y, 11, 1), 6)
    return -4 * 3600 if a <= ts < b else -5 * 3600


def ticker_of(asset, close_ts):
    """A 15-minute market's ticker from its close time: SERIES-YYMONDDHHMM-MM in US Eastern time (checked against the
    saved files by ticker_format_problems and against the live listing before any archive request)."""
    lt = datetime.fromtimestamp(int(close_ts) + eastern_offset(int(close_ts)), timezone.utc)
    return "%s-%02d%s%02d%02d%02d-%02d" % (P.SERIES[asset], lt.year % 100, MONTHS[lt.month - 1], lt.day, lt.hour,
                                           lt.minute, lt.minute)


def stage2_closes():
    return list(range(CUT2 + 900, int(P.day_start(STAGE2[1])) + 86400, 900))


ALLOWED2 = set()   # the only tickers the archive may be asked for (filled by market_list2)


def ticker_format_problems(kals=None):
    """(windows checked, mismatches) of ticker_of against the saved Sep-Oct day files of both assets (and any day
    objects given)."""
    n = bad = 0
    srcs = []
    if kals is None:
        for a in ASSETS:
            got, _ = P.load_days(a, SCORE1[0], SCORE1[1])
            srcs.append((a, got))
    else:
        srcs = list(kals.items())
    for a, got in srcs:
        for d, o in got.items():
            for w in o.get("windows") or []:
                n += 1
                bad += int(ticker_of(a, w["close"]) != w["ticker"])
    return n, bad


def market_list2(asset, batch=50):
    """Stage 2 windows (closing 2027-01-01 00:15 to 2027-02-28 23:45 UTC). The live listing is asked with a close-time
    filter. Kalshi's archive ignores time filters (research/results/probe18.json), so windows the live listing lacks
    are asked of the archive only by explicit tickers built from their close times, after ticker_of matches every
    ticker the live listing returned (a mismatch stops the run). The guard refuses any other archive request."""
    s = P.SERIES[asset]
    closes = stage2_closes()
    lo, hi = closes[0], closes[-1] + 1
    out = {}

    def keep(m, hist):
        c = P.ts_of(m.get("close_time"))
        if c is None or not (lo <= c < hi) or m.get("ticker") in out:
            return
        out[m["ticker"]] = dict(ticker=m["ticker"], close=c, open_listed=P.ts_of(m.get("open_time")),
                                open=c - P.T_MIN * 60, strike=P.num(m.get(P.REF_FIELD)),
                                strike_type=m.get("strike_type"),
                                result=m.get("result") if m.get("result") in ("yes", "no") else None, hist=hist)
    for m in P.kalshi_pages("/markets", dict(series_ticker=s, limit=1000, min_close_ts=lo, max_close_ts=hi - 1),
                            "markets"):
        keep(m, False)
    if any(ticker_of(asset, m["close"]) != t for t, m in out.items()):
        raise Stop("stage 2: the ticker format differs from the live listing; no archive request")
    have = {m["close"] for m in out.values()}
    want = [ticker_of(asset, c) for c in closes if c not in have]
    ALLOWED2.update(want)
    for i in range(0, len(want), batch):
        for m in P.kalshi_pages("/historical/markets", dict(tickers=",".join(want[i:i + batch]), limit=1000), "markets"):
            if m.get("ticker") in want[i:i + batch]:
                keep(m, True)
    return out


def derive2(spot, open_ts):
    o = int(open_ts)
    sig = None
    if o - (P.SIGMA_MIN + 1) * 60 >= CUT2:
        sig = P.sigma_from([(spot.get(o + 60 * i) or [None] * 4)[3] for i in range(-P.SIGMA_MIN, 1)])
    keep = {str(i): spot[o + 60 * i] for i in KEEP2 if spot.get(o + 60 * i) is not None}
    return dict(complete=all(str(i) in keep for i in KEEP2), sigma=sig, m=keep)


def build_day2(asset, d, markets):
    """One stage 2 asset-day, as plan15.build_day but never reading before 2027-01-01: Coinbase from the first minute
    of 2027 at the earliest, only windows that open at or after 2027-01-01 01:01 (drop2)."""
    assert_stage2_day(d)
    start_end = max(int(P.day_start(d)) - P.T_MIN * 60 - (P.SIGMA_MIN + 1) * 60 + 60, CUT2 + 120)
    spot = P.fetch_spot(asset, start_end, int(P.day_start(d)) + 86400 - P.T_MIN * 60)
    wins, dropped = [], 0
    for m in sorted(markets, key=lambda x: x["close"]):
        if drop2(m):
            dropped += 1
            continue
        cs = P.fetch_candles(m)
        tr = P.fetch_trades(m)
        wins.append(dict(ticker=m["ticker"], open=m["open"], close=m["close"], open_listed=m["open_listed"],
                         strike=m["strike"], strike_type=m.get("strike_type"), result=m["result"], s0_source="spot",
                         c=P.kalshi_minutes(cs, m["open"]), t=P.trade_minutes(tr, m["open"]),
                         spot=derive2(spot, m["open"]), n_candles=len(cs), n_trades=len(tr)))
    return dict(asset=asset, day=d.isoformat(), windows=wins, dropped_before_2027=dropped,
                expected=P.WINDOWS_PER_DAY, complete=True)


TERMS_KEYS = ("fee_type", "fee_multiplier", "settlement_sources", "contract_url", "frequency")


def download2(now=None, log=print, budget_minutes=None):
    if not stage2_open(now):
        return False, "stage 2 does not run before %s" % STAGE2_FROM
    bad = identity_problems()
    if bad:
        return False, "not frozen or changed (%s); no download" % ", ".join(bad)
    passes = stage1_passes()
    if passes is None:
        return False, "no stage 1 result: score stage 1 first"
    if not passes:
        return False, "stage 1 passed nothing: the plan ended there (no edge shown)"
    _, why = load_model()
    if why:
        return False, why
    assets = passed_assets(passes)
    n, bad = ticker_format_problems()
    if not n or bad:
        return False, "the ticker format does not match PLAN15's saved Sep-Oct files (%d of %d); no download" % (bad, n)
    start = time.time()
    _download_parts(["stage2"], budget_minutes, assets=assets)   # first: small, and inside the run's one budget
    done = waiting = 0
    with Guard(2):
        for a in assets:
            tp = os.path.join(DATA, "stage2", "terms_%s.json" % a)
            if not os.path.exists(tp):
                rec = (P.http_kalshi("/series/%s" % P.SERIES[a]) or {}).get("series") or {}
                jsonio.save(tp, dict(series=P.SERIES[a], read=datetime.now(timezone.utc).isoformat(),
                                     record={k: rec.get(k) for k in TERMS_KEYS}))
            ms = None
            for d in P.days_of(STAGE2[0], STAGE2[1]):
                path = day2_path(a, d)
                if os.path.exists(path):
                    continue
                if budget_minutes is not None and time.time() - start > 60 * budget_minutes:
                    waiting += 1
                    continue
                if ms is None:
                    ms = market_list2(a)
                try:
                    obj = build_day2(a, d, [m for m in ms.values() if P.window_day(m["close"]) == d])
                except (RuntimeError, ValueError, OSError, KeyError, TypeError) as ex:
                    log("PLAN22 stage 2 %s %s: not saved (%s); run again" % (a, d, type(ex).__name__))
                    waiting += 1
                    continue
                P.save_gz(path, obj)
                done += 1
                log("PLAN22 stage 2 %s %s: %d windows" % (a, d, len(obj["windows"])))
    return True, "download2: %d day files saved, %d waiting" % (done, waiting)


def passed_assets(passes):
    return tuple(a for a in ASSETS if any(n.startswith(a + " ") for n in passes))


def terms_changed(insp, path_of=None, assets=ASSETS):
    """Assets whose series terms (fee type, multiplier, settlement sources, contract) differ from PLAN15's
    inspect.json (section 4: a change during January-February reads "not confirmed" without an amendment)."""
    out = []
    for a in assets:
        p = (path_of or (lambda x: os.path.join(DATA, "stage2", "terms_%s.json" % x)))(a)
        t, ok = P._read_json(p)
        if not (ok and isinstance(t, dict)):
            out.append(a)
            continue
        old = ((insp.get("series") or {}).get(a) or {}).get("record") or {}
        if any(t["record"].get(k) != old.get(k) for k in TERMS_KEYS if k in old or k in t["record"]):
            out.append(a)
    return out


def score2(out_path=None, data=None, insp=None, model=None, passes=None, now=None, terms=None):
    """Stage 2, once, from 2027-03-02. data (tests): {asset: (stage 2 day objects, {DVOL start s: close})}."""
    out_path = out_path or RESULT2
    md_path = out_path[:-5] + ".md"
    if not stage2_open(now):
        return None, "stage 2 does not run before %s" % STAGE2_FROM
    if os.path.exists(out_path):
        return None, "already scored (%s exists); scored once" % out_path
    if data is None:
        bad = identity_problems()
        if bad:
            return None, "not frozen or changed (%s); no score" % ", ".join(bad)
    passes = stage1_passes() if passes is None else passes
    if passes is None:
        return None, "no stage 1 result: score stage 1 first"
    if not passes:
        return None, "stage 1 passed nothing: the plan ended there (no edge shown)"
    if model is None:
        model, why = load_model()
        if why:
            return None, why
    insp = insp or P.load_inspect()
    if not insp:
        return None, "PLAN15's inspect.json is missing"
    period = P.days_of(STAGE2[0], STAGE2[1])
    res = dict(plan=PLAN, plan_sha256=PLAN_SHA256, stage=2, model_sha256=model.get("content_sha256"),
               scored=datetime.fromtimestamp(time.time() if now is None else now, timezone.utc).isoformat(),
               period=[period[0].isoformat(), period[-1].isoformat()], family=FAMILY2, assets={}, tests=[],
               stage1_passed=passes, amendments=amendment_ids())
    loaded = {}
    incomplete = []
    for a in passed_assets(passes):   # only the assets with a test in stage 2
        if data is None:
            got, miss = {}, []
            for d in period:
                o, ok = P._read_json(day2_path(a, d))
                if ok and isinstance(o, dict) and o.get("complete"):
                    got[d] = o
                else:
                    miss.append(d)
            dv = load_dvol("stage2", a)
            if miss or dv is None:
                incomplete.append(a)
            loaded[a] = (got, dv or {})
        else:
            loaded[a] = data.get(a, ({}, {}))
    if incomplete:
        if utc_today(now) <= STAGE2_LATEST:
            return None, "stage 2 data incomplete for %s; waiting (until %s)" % (", ".join(incomplete), STAGE2_LATEST)
        res["verdict"] = VERDICT_NC + " (windows not complete by %s)" % STAGE2_LATEST
        for name in passes:
            res["tests"].append(dict(name=name, passed=False, verdict=VERDICT_NC, stats={}))
        return _write2(res, md_path, out_path)
    changed = terms_changed(insp, assets=passed_assets(passes)) if terms is None else terms
    if changed and "stage2_terms" not in amendment_ids():
        res["verdict"] = VERDICT_NC + " (series terms changed for %s without an approved amendment)" % ", ".join(changed)
        for name in passes:
            res["tests"].append(dict(name=name, passed=False, verdict=VERDICT_NC, stats={}))
        return _write2(res, md_path, out_path)
    tests = []
    for a in ASSETS:
        which = tuple(n.split(" ", 1)[1] for n in passes if n.startswith(a + " "))
        if not which:
            continue
        kal, dv = loaded.get(a, ({}, {}))
        for d, o in kal.items():
            assert_stage2_day(d)
            for w in o["windows"]:
                if not drop2(w) and int(w["open"]) < CUT2:
                    raise Stop("a stage 2 window opens before 2027-01-01")
        if dv and min(dv) < CUT2:
            raise Stop("a DVOL candle before 2027-01-01 was handed to stage 2")
        ent = model["assets"][a]
        info = dict(m=ent["fit"]["m"])
        res["assets"][a] = info
        _score_asset(a, kal, dv, None, ent, insp, period, tests, info, stage=2, drop=drop2, which=which)
    run_tests(tests, period, FAMILY2, T_FLOOR2)
    for x in tests:
        x["verdict"] = VERDICT_PASS2 if x.get("passed") else (NOT_TESTABLE + " (" + VERDICT_NC + ")"
                                                               if x["p"] is None else VERDICT_NC)
        x["stats"]["power"] = power(x["stats"], FAMILY2)
        res["tests"].append({k: v for k, v in x.items() if k not in ("gain", "placebo", "rows")})
    ok = [x["name"] for x in res["tests"] if x.get("passed")]
    res["passed"] = ok
    res["verdict"] = ("confirmed: %s" % ", ".join(ok)) if ok else VERDICT_NC
    return _write2(_jsonable(res), md_path, out_path)


def _write2(res, md_path, out_path):
    res = _jsonable(res)
    with open(md_path + ".tmp", "w", encoding="utf-8") as f:
        f.write(markdown(res))
    os.replace(md_path + ".tmp", md_path)
    jsonio.save(out_path, res)
    return res, res["verdict"]


# ---------- report ----------
def _f(v, fmt="%+.4f"):
    return "-" if v is None or isinstance(v, str) else fmt % v


def markdown(res):
    st_ = res.get("stage")
    out = ["# PLAN22 stage %s result (scored once)" % st_, "",
           "Plan: %s (SHA-256 %s). Windows closing %s to %s. Scored %s. Holm family level %s, one-sided." % (
               res["plan"], res["plan_sha256"][:16], res["period"][0], res["period"][1], res["scored"],
               res.get("family")),
           "", "**Verdict: %s**" % res["verdict"], "",
           "Amendments in force: %s." % (", ".join(res.get("amendments") or []) or "none"), ""] + ([
           "Series terms check (section 4): the KXBTC15M/KXETH15M series record (fee type, fee multiplier, settlement "
           "sources, contract, frequency) read at the stage 2 download is compared with PLAN15's inspect.json of "
           "2026-11-13; any difference, including one made before January, reads \"not confirmed\" unless the user "
           "approved an amendment (id stage2_terms) first.", ""] if st_ == 2 else []) + [
           "Q-A: day mean of Brier(p) - Brier(mid) (below zero: DVOL's model beats Kalshi's price). Q-M: profit per "
           "contract, one contract per signal, paid at the ask one minute later with Kalshi's fee to a hundredth of a "
           "cent (PLAN15's whole cent in brackets).", "",
           "| Test | Rows / signals | Days | Day mean (SE) | t | p t | p NW | p boot | p placebo | p | Holm level | Verdict |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in res["tests"]:
        s = x.get("stats") or {}
        n = s.get("rows") if x.get("kind") == "Q-A" else s.get("signals")
        out.append("| %s | %s | %s | %s (%s) | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            x["name"], n if n is not None else "-", s.get("days", "-"), _f(s.get("mean")), _f(s.get("se"), "%.4f"),
            _f(s.get("t"), "%.2f"), _f(s.get("p_t"), "%.4f"), _f(s.get("p_newey_west"), "%.4f"),
            _f(s.get("p_boot"), "%.4f"), _f(s.get("p_placebo"), "%.4f"), _f(x.get("p"), "%.4f"),
            _f(x.get("holm_level"), "%.4f"),
            x.get("verdict", "") + (" (%s)" % s["not_testable"] if s.get("not_testable") else "")))
    out += ["", "## Descriptive", ""]
    for x in res["tests"]:
        s = x.get("stats") or {}
        if x.get("kind") == "Q-M":
            out.append("- %s: %s filled, win rate %s at an average price %s; per contract %s (whole-cent %s); per "
                       "window then day %s (SE %s); median contracts in the fill minute %s; by minute %s; delayed "
                       "fills %s; detectable at 80%% power %s" % (
                           x["name"], s.get("filled", "-"), _f(s.get("win_rate"), "%.3f"), _f(s.get("mean_price"), "%.3f"),
                           _f(s.get("per_contract")), _f(s.get("per_contract_cent")), _f(s.get("per_window_day_mean")),
                           _f(s.get("per_window_se"), "%.4f"), s.get("capacity_median", "-"),
                           ", ".join("k=%s %s (SE %s; whole-cent %s) n=%s" % (k, _f(v.get("mean")), _f(v.get("se"), "%.4f"),
                                                                             _f(v.get("mean_cent")), v.get("filled"))
                                     for k, v in sorted((s.get("by_minute") or {}).items(), key=lambda kv: int(kv[0]))),
                           ", ".join("%s %s (%s)" % (k, _f(v.get("per_contract")), v.get("filled"))
                                     for k, v in sorted((s.get("delayed_fills") or {}).items())),
                           s.get("power")))
        elif x.get("kind") == "Q-A":
            out.append("- %s: Brier p %s, mid %s; detectable at 80%% power %s" % (
                x["name"], _f(s.get("brier_p"), "%.5f"), _f(s.get("brier_mid"), "%.5f"), s.get("power")))
    for a, info in sorted((res.get("assets") or {}).items()):
        out.append("- %s: m %s (Brier-fitted %s); floors %s; rows %s (with DVOL %s); controls %s; DVOL / realized by "
                   "month %s; calibration deciles %s; spot check %s" % (
                       a, _f(info.get("m"), "%.6f"), _f(info.get("m_brier"), "%.6f"), info.get("floors"),
                       info.get("rows_all"), info.get("rows_with_dvol"), info.get("controls"),
                       info.get("dvol_ratio_by_month"), info.get("calibration_deciles"), info.get("s_k_check")))
    out += ["", "Stage 1 is a loose screen on months earlier plans already read: a pass earns only stage 2. Only a stage 2 "
            "pass is a lead, and it earns a forward paper rule, never real money directly. Not financial advice.", ""]
    return "\n".join(out)


def status():
    rec, _ = P._read_json(IDENTITY)
    dv = {p: [c for c in ASSETS if os.path.exists(dvol_path(p, c))] for p in DVOL_PARTS}
    n2 = {a: sum(1 for d in P.days_of(STAGE2[0], STAGE2[1]) if os.path.exists(day2_path(a, d))) for a in ASSETS}
    return "PLAN22: frozen %s; DVOL files %s; fitted %s; stage 1 scored %s; stage 2 day files %s of %d; stage 2 scored %s" % (
        bool(rec), dv, os.path.exists(MODEL), os.path.exists(RESULT), n2, len(P.days_of(STAGE2[0], STAGE2[1])),
        os.path.exists(RESULT2))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["freeze", "download", "fit", "score", "download2", "score2", "status"])
    ap.add_argument("--budget-minutes", type=float)
    a = ap.parse_args(argv)
    try:
        if a.stage == "freeze":
            rec, msg = freeze()
        elif a.stage == "download":
            rec, msg = download(a.budget_minutes)
        elif a.stage == "fit":
            rec, msg = fit()
        elif a.stage == "score":
            rec, msg = score()
        elif a.stage == "download2":
            rec, msg = download2(budget_minutes=a.budget_minutes)
        elif a.stage == "score2":
            rec, msg = score2()
        else:
            rec, msg = True, status()
    except Stop as e:
        print("PLAN22 stopped: %s" % e)
        return 2
    print(msg)
    return 0 if rec else 1


if __name__ == "__main__":
    sys.exit(main())
