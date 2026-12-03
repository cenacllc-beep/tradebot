"""Trades on the Kalshi account that the bot did not make (added 2026-12-02 at the user's request: "lets fully implement
all your recommendations"). Presentation and alerts only: shared by real_view.py (the dashboard's real-money panel) and
ops/pc_report.py (the PC's own report and its Windows toast).

It reads nothing but the account snapshot that live.py already writes (logs/account.json: Kalshi's own fills and
settlements of the last two weeks, each marked as the bot's, "mixed" or not the bot's) and the account readings in
logs/account_history.jsonl. It never opens paper.db or live.db, never imports live.py, never uses the network, and never
blocks, cancels or places anything: a loss here only shows a line and raises the PC's toast.

HOW TO CHANGE THE ALERT THRESHOLD: the level is read from logs\\user_settings.json, key "manual_alert_usd" (written by
the settings page, `.\\run settings`, or by hand, e.g. {"manual_alert_usd": 10}). Only a number from 1 to 100 is used;
a missing or unreadable file, a missing key or any other value falls back to MANUAL_ALERT_USD = 5.00 below (to change
that default instead, edit the number in that line in Notepad and save). The next report and the next dashboard use
it; nothing needs restarting. The alert fires when the net loss of your own settled trades in the last 7 days is MORE
than that many dollars. This is separate from config.py on purpose: it changes no trading rule, lock or limit.

The arithmetic, per settled market in the window (Kalshi's own fields from the snapshot):
  net = revenue - cost - fee            (revenue = what Kalshi paid out, cost = yes_total_cost + no_total_cost,
                                          fee = fee_cost; this holds for yes, no and scalar results alike)
  void: net = -fee                      (the cost is returned; whether Kalshi refunds the fee is not documented, so it is
                                          counted as lost, as live.py and strategy.settled_pnl do: "approximately")
  "you" markets count whole. A "mixed" market (bot and hand trades on the same market) counts only the hand share,
  estimated as the hand-traded contracts' share of the contracts bought on it in the snapshot's fills: approximate,
  because a settlement record is per market, not per order, and the two groups may have paid different prices.
Also approximate: hand sells before settlement (their gain or loss is not in a settlement record), and settlements with
a missing payout or time. Open positions are not counted until they settle."""
import json
import math
import os
from datetime import datetime, timezone

MANUAL_ALERT_USD = 5.00   # default: alert when the 7-day net LOSS of trades not made by the bot is more than this (dollars)
ALERT_MIN, ALERT_MAX = 1.0, 100.0   # the only values logs/user_settings.json may set
WINDOW_DAYS = 7
SETTINGS_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "user_settings.json")


def get_manual_alert_usd(path=None):
    """The alert level in dollars: logs/user_settings.json's "manual_alert_usd" when it is a number from 1 to 100,
    else MANUAL_ALERT_USD (5.00): missing or damaged file, missing key, text, true/false, NaN or out of range. Never raises."""
    try:
        with open(path or SETTINGS_JSON, encoding="utf-8") as f:
            v = json.load(f).get("manual_alert_usd")
    except Exception:  # noqa: BLE001  (missing file, bad JSON, not an object)
        return MANUAL_ALERT_USD
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return MANUAL_ALERT_USD
    v = float(v)
    return v if math.isfinite(v) and ALERT_MIN <= v <= ALERT_MAX else MANUAL_ALERT_USD


def _num(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def iso_ts(t):
    """Kalshi's ISO time ("2026-11-18T01:02:03.456Z") as a Unix time; None when it cannot be read."""
    try:
        return datetime.strptime(str(t)[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    except (TypeError, ValueError):
        return None


def _who(x):
    w = x.get("who")
    if w in ("bot", "mixed", "you"):
        return w
    return "bot" if x.get("bot") else "you"


def _prev_reading(acct_ts, history):
    """The latest good real-exchange reading before this snapshot (account_history.jsonl), or None."""
    best = None
    for r in history or []:
        if not isinstance(r, dict) or r.get("ok") is not True or r.get("env") != "prod":
            continue
        t = _num(r.get("ts"))
        if t is not None and t < acct_ts - 0.5 and (best is None or t > best):
            best = t
    return best


def _window(fills, sets, start, end):
    """(net, hand fills, settled markets counted, reasons it is approximate) for settlements and fills in (start, end]."""
    net, why, counted = 0.0, [], 0
    for s in sets:
        w = _who(s)
        if w == "bot":
            continue
        t = iso_ts(s.get("time"))
        if t is None:
            why.append("a settlement on %s has no readable time and is left out" % (s.get("ticker") or "a market"))
            continue
        if not (start < t <= end):
            continue
        result = str(s.get("result") or "").lower()
        fee = _num(s.get("fee")) or 0.0
        if result == "void":
            m = -fee
            why.append("%s was voided: the cost is returned, the fee is counted as lost (Kalshi does not document a fee refund)"
                       % (s.get("ticker") or "a market"))
        else:
            rev, cost = _num(s.get("revenue")), _num(s.get("cost"))
            if rev is None or cost is None:
                why.append("%s has no payout or cost figure and is left out" % (s.get("ticker") or "a market"))
                continue
            m = rev - cost - fee
        if w == "mixed":
            bought = [f for f in fills if f.get("ticker") == s.get("ticker") and (f.get("action") or "buy") == "buy"]
            allc = sum(_num(f.get("count")) or 0.0 for f in bought)
            mine = sum(_num(f.get("count")) or 0.0 for f in bought if not f.get("bot"))
            botc = allc - mine
            if allc <= 0 or botc <= 0:
                why.append("%s holds both the bot's and your contracts, and its fills are older than the snapshot, so your "
                           "share cannot be split out (no bot buy is left in the 14-day snapshot): it is left out" % (s.get("ticker") or "a market"))
                continue
            m *= mine / allc
            why.append("%s holds both the bot's and your contracts: your share is estimated by contract count (Kalshi "
                       "settles per market, not per order)" % (s.get("ticker") or "a market"))
        net += m
        counted += 1
    n = 0
    for f in fills:
        if f.get("bot"):
            continue
        t = iso_ts(f.get("time"))
        if t is None or not (start < t <= end):
            continue
        n += 1
        if (f.get("action") or "buy") == "sell":
            why.append("you sold contracts on %s before settlement; that sale's gain or loss is not in Kalshi's settlement "
                       "records" % (f.get("ticker") or "a market"))
    seen, uniq = set(), []
    for w in why:
        if w not in seen:
            seen.add(w)
            uniq.append(w)
    return round(net, 2), n, counted, uniq


def manual_summary(acct, history=None, days=WINDOW_DAYS):
    """The net result of trades not made by the bot, from a real-exchange snapshot (logs/account.json):
    dict(ts, days, net, fills, markets, approx, since) where `since` is the same for the time after the previous saved
    reading (dict(prev_ts, net, fills, markets, approx), or None without one). None without a usable real-exchange
    snapshot (none yet, the demo exchange, or no time)."""
    if not isinstance(acct, dict) or acct.get("env") != "prod":
        return None
    ts = _num(acct.get("ts"))
    if not ts:
        return None
    fills = [x for x in (acct.get("fills") or []) if isinstance(x, dict)]
    sets = [x for x in (acct.get("settlements") or []) if isinstance(x, dict)]
    net, n, k, why = _window(fills, sets, ts - days * 86400, ts)
    out = dict(ts=ts, days=days, net=net, fills=n, markets=k, approx=why, since=None, ok=bool(acct.get("ok")))
    prev = _prev_reading(ts, history)
    if prev is not None:
        net2, n2, k2, why2 = _window(fills, sets, prev, ts)
        out["since"] = dict(prev_ts=prev, net=net2, fills=n2, markets=k2, approx=why2)
    return out


def money(v):
    return ("-$%.2f" % -v) if v < -0.004 else ("+$%.2f" % v if v > 0.004 else "$0.00")


def headline(s):
    """'Your own trades (not the bot): last 7 days net $X (N fills)' in plain text (the caller escapes it)."""
    return "Your own trades (not the bot): last %d days net %s%s (%d fill%s)" % (
        s["days"], "approximately " if s["approx"] else "", money(s["net"]), s["fills"], "" if s["fills"] == 1 else "s")


def alert_line(s, threshold=None):
    """A problem line for ops/pc_report.py when the 7-day net loss of hand trades is more than the threshold; else None.
    It only reports: nothing is blocked, cancelled or placed."""
    threshold = MANUAL_ALERT_USD if threshold is None else threshold
    if not s or s["net"] >= -threshold - 1e-9:
        return None
    return ("MANUAL TRADES: your own Kalshi trades (not the bot) lost %s%s net in the last %d days (%d fill%s, %d settled "
            "market%s), more than the $%.2f alert level (manual_alert_usd in logs\\user_settings.json, default $5.00). These are outside every limit "
            "the bot keeps. Nothing was blocked or changed.") % (
        "approximately " if s["approx"] else "", "$%.2f" % -s["net"], s["days"], s["fills"], "" if s["fills"] == 1 else "s",
        s["markets"], "" if s["markets"] == 1 else "s", threshold)


def read_snapshot(folder):
    """(account.json as a dict or None, account_history.jsonl rows) from `folder` (logs/). Missing or damaged files give
    None / []; damaged history lines are skipped. Only the last 4 MB of the history is read."""
    acct = None
    try:
        with open(os.path.join(folder, "account.json"), encoding="utf-8") as f:
            acct = json.load(f)
    except (OSError, ValueError):
        acct = None
    rows = []
    try:
        with open(os.path.join(folder, "account_history.jsonl"), "rb") as f:
            f.seek(0, 2)
            n = f.tell()
            f.seek(max(0, n - 4 * 1024 * 1024))
            raw = f.read().splitlines()
        if n > 4 * 1024 * 1024 and raw:
            raw = raw[1:]
        for line in raw:
            try:
                r = json.loads(line)
                if isinstance(r, dict):
                    rows.append(r)
            except ValueError:
                pass
    except OSError:
        pass
    return acct, rows
