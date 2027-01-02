"""Real-money (Kalshi) section of the dashboard. Presentation only (added 2026-11-13 at the user's request: "the
dashboard has not been updated to show real money orders").

dashboard.py reads live.db read-only and passes its rows here; this module never opens a file, a database or the
network, never places or changes an order, and never reads the Kalshi settings file. The value, peak, daily stop and
25% end rule are worked out exactly as live.py does (value_track, day_pnl, local_at_risk), from the same ledger, so
the page and the bot cannot disagree; a test checks that.

What it shows: the account's state (locked / unlocked / trial ended / kill switch), the bot's value with the room left
before the daily stop and the 25% end rule, a value chart with a marker at every real order (hover or tap: what was
bought, at what price, and how it settled), a calendar of market days, the order list (with skipped copies and why),
and paper vs real on the same markets.

Since 2026-11-27 (the user: the panel showed the bot's $26.37 while the real account held about $9.47) the headline is
Kalshi's own account total (cash + positions, from live.py's snapshot, logs/account.json) and the chart plots that total
over time from logs/account_history.jsonl (one line per snapshot); the bot's own value stays as a labelled second figure.
Without a real-exchange snapshot the panel falls back to the bot's value, with a note."""
import html
import json
import math
from datetime import datetime, timedelta, timezone

import account_alerts as AA   # trades not made by the bot: the same arithmetic as ops/pc_report.py's alert

STAKE = 56.0          # live.STAKE: the user's own money, the base of the value, the daily stop and the end rule ($25 until 2027-01-02)
STAKE_SINCE = datetime(2027, 1, 2, 14, 30, tzinfo=timezone.utc).timestamp()   # live.STAKE_SINCE: the value counts bets settled from here
OLD_STAKE = 25.0      # the base before STAKE_SINCE, for the chart's history only
MAX_AT_RISK = 50.0    # live.MAX_AT_RISK: copies and demo-order only since 2027-01-02 (favorites: the account itself)
FAV_CAP_ACCOUNT = True   # live.FAV_CAP_MODE == "account"
DAILY_STOP = 0.1 * STAKE   # live.DAILY_STOP (10% of $56)
DRAWDOWN = 0.25       # live.DRAWDOWN_PAUSE
TZ = timezone(timedelta(hours=-4))   # tbcommon.clock: the one zone for shown times (La Paz, UTC-4)
NOT_SENT = ("skipped", "rejected", "not placed")
CITY = {"ABQ": "Albuquerque", "ATL": "Atlanta", "AUS": "Austin", "BOS": "Boston", "CHI": "Chicago", "CLL": "College Station",
        "CMH": "Columbus", "DAL": "Dallas", "DC": "Washington", "DEN": "Denver", "DTW": "Detroit", "EWR": "Newark",
        "HOU": "Houston", "IND": "Indianapolis", "LAX": "Los Angeles", "LEX": "Lexington", "LV": "Las Vegas", "MIA": "Miami",
        "MIN": "Minneapolis", "MKE": "Milwaukee", "NOLA": "New Orleans", "NYC": "New York", "OKC": "Oklahoma City",
        "PHIL": "Philadelphia", "PHX": "Phoenix", "PIT": "Pittsburgh", "PVD": "Providence", "SATX": "San Antonio",
        "SEA": "Seattle", "SFO": "San Francisco", "SGF": "Springfield", "STL": "St. Louis", "TPA": "Tampa", "TTN": "Trenton",
        "WPB": "West Palm Beach"}   # weather.RAIN's codes (the tickers' last part); checked by tests/test_real_view.py
MON = dict(JAN=1, FEB=2, MAR=3, APR=4, MAY=5, JUN=6, JUL=7, AUG=8, SEP=9, OCT=10, NOV=11, DEC=12)

CSS = """
.real .rstate{display:inline-block;padding:3px 10px;border-radius:999px;font-size:12.5px;font-weight:600;margin-left:6px;vertical-align:middle;background:var(--chip,rgba(127,127,127,.15))}
.real .rstate.on{background:rgba(220,60,60,.15);color:var(--neg,#c33)}
.real .rstate.off{background:rgba(127,127,127,.15)}
.real .rtiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:12px 0}
.real .rtiles>div{border:1px solid var(--line,rgba(127,127,127,.25));border-radius:10px;padding:10px 12px}
.real .rtiles dt{font-size:12px;opacity:.75}.real .rtiles dd{margin:2px 0 0;font-size:20px;font-weight:650}
.real .rtiles p{margin:4px 0 0;font-size:12px;opacity:.8}
.real .rbar{display:block;height:6px;border-radius:3px;background:rgba(127,127,127,.18);margin-top:6px;overflow:hidden}
.real .rbar i{display:block;min-width:2px;height:100%;background:var(--acc,#2a7)}.real .rbar i.warn{background:#d90}.real .rbar i.bad{background:var(--neg,#c33)}
.real .rv-top{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:baseline}
.real .rv-top h2{margin:0}
.real .mk{cursor:pointer;outline:none}.real .mk circle{stroke:var(--surface,#fff);stroke-width:2}
.real .mk:focus circle,.real .mk:hover circle{stroke:var(--ink,#000);stroke-width:2}
.real .mk.buy circle{fill:#3b7ddd}.real .mk.won circle{fill:var(--good,#0ca30c)}.real .mk.lost circle{fill:var(--bad,#d03b3b)}
.real .rleg{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12.5px;color:var(--ink2);margin:2px 0 4px}
.real .rleg i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px;vertical-align:-1px}
.real .rrng{display:flex;flex-wrap:wrap;gap:4px;margin-top:4px}.real .rrng[hidden],.real .rv-js[hidden]{display:none}
.real .rrng button{font:600 13px/1 var(--text,system-ui);border:0;cursor:pointer;background:transparent;border-radius:99px;padding:8px 12px;min-height:32px;min-width:48px;color:var(--tonet,var(--ink2))}
.real .rrng button[aria-pressed=true]{background:var(--tonet,var(--ink2));color:var(--surface,#fff)}
.real .rrng button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.real .rv-static svg{width:100%;height:100%}
.real .rcal{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:4px;margin:8px 0;max-width:560px}
.real .rcal .h{font-size:11px;opacity:.6;text-align:center}
.real .rcal .d{border-radius:6px;padding:4px;min-height:44px;font-size:11px;background:rgba(127,127,127,.08);outline:none}
.real .rcal .d b{display:block;font-size:12px}.real .rcal .d.won{background:rgba(40,160,90,.18)}.real .rcal .d.lost{background:rgba(220,60,60,.16)}
.real .rv-sub .acct-v{font-size:26px}
.real .rv-k{margin:6px 0 2px;font-size:14px}.real .rv-b{margin:2px 0;font-size:14px}
.real .rv-b b{font-variant-numeric:tabular-nums}
.real .rcal .d.open{background:rgba(59,125,221,.16)}.real .rcal .d.none{opacity:.45}
"""


def e(s):
    return html.escape(str(s), quote=True)


def usd(v):
    return ("\u2212$%.2f" % -v) if v < -0.004 else "$%.2f" % abs(v)


def plus(v):
    return ("+$%.2f" % v) if v > 0.004 else (("\u2212$%.2f" % -v) if v < -0.004 else "$0.00")


def when(ts):
    d = datetime.fromtimestamp(ts, TZ)
    return d.strftime("%b %d, %I:%M %p").replace(" 0", " ")


def market(ticker):
    """KXRAIN-26NOV12-STL -> (date(2026,11,12), 'St. Louis', 'rain'). Unknown shapes give (None, ticker, '')."""
    try:
        s, d, c = ticker.split("-")[:3]
        day = datetime(2000 + int(d[:2]), MON[d[2:5]], int(d[5:7])).date()
        kind = "rain" if s.startswith("KXRAIN") else ("high temperature" if s.startswith("KXHIGH") else s)
        return day, CITY.get(c, c), kind
    except (ValueError, KeyError, IndexError):
        return None, ticker, ""


def bet_words(o):
    _, city, kind = market(o["ticker"])
    side = (("YES (%s)" % kind) if kind else "YES") if o["side"] == "yes" else ("NO (no %s)" % kind) if kind == "rain" else o["side"].upper()
    return city, side


# ---------- the numbers, as live.py works them out ----------
def last_event(events, env, kinds):
    for ev in sorted(events, key=lambda x: x["id"], reverse=True):   # as live.last_event: the latest by id
        if ev["env"] == env and ev["kind"] in kinds:
            return ev
    return None


def value_track(orders, events, env="prod"):
    """live.value_track: (value, peak since the later of the last resume and STAKE_SINCE, paused). Value = STAKE + the net
    of bets settled since STAKE_SINCE."""
    r = last_event(events, env, ("resume",))
    since = max(r["ts"] if r else 0, STAKE_SINCE)
    cum, peak = 0.0, None
    for o in sorted((o for o in orders if o["env"] == env and o.get("settled_ts") is not None and o["settled_ts"] >= STAKE_SINCE),
                    key=lambda o: (o["settled_ts"], o["id"])):
        if o["settled_ts"] >= since and peak is None:
            peak = STAKE + cum
        cum += o.get("pnl") or 0
        if o["settled_ts"] >= since:
            peak = max(peak, STAKE + cum)
    if peak is None:
        peak = STAKE + cum if since else max(STAKE, STAKE + cum)
    v = STAKE + cum
    return v, peak, v < (1 - DRAWDOWN) * peak


def day_pnl(orders, now, env="prod"):
    """live.day_pnl: net of orders settled in the last 24 hours."""
    return sum(o.get("pnl") or 0 for o in orders if o["env"] == env and (o.get("settled_ts") or -1) >= now - 86400)


def at_risk(orders, env="prod"):
    """live.local_at_risk: filled and unsettled cost + fees, plus orders still being sent or unknown."""
    a = sum((o.get("cost") or 0) + (o.get("fees") or 0) for o in orders
            if o["env"] == env and (o.get("fill_count") or 0) > 0 and o.get("result") is None)
    for o in orders:
        if o["env"] == env and o["status"] in ("sending", "unknown"):
            p = o["limit_cents"] / 100.0
            a += o["count"] * p + fee(p, o["count"])
    return a


try:
    from core import fee   # the bot's own fee rule, so the page's at-risk figure is live.py's to the cent
except Exception:   # only if core cannot load; live.py cannot run then either
    def fee(p, n):
        import math
        return math.ceil(0.07 * n * p * (1 - p) * 100 - 1e-9) / 100.0


def day_stop(orders, now, env="prod"):
    """live.day_stop: DAILY_STOP times the largest favorites order (contracts) settled in the last 24 hours, at most
    max(DAILY_STOP, STAKE x DRAWDOWN) = 25% of STAKE (since 2026-12-22; $14 on $56)."""
    k = max([int(o.get("fill_count") or 0) for o in orders if o["env"] == env and (o.get("settled_ts") or -1) >= now - 86400
             and (o.get("fill_count") or 0) > 0 and (o.get("paper_id") or 0) < 0] or [1])
    return min(DAILY_STOP * max(1, k), max(DAILY_STOP, STAKE * DRAWDOWN))


def stops(orders, events, now):
    """live.stops and the unknown-order hold, as far as live.db shows them: [plain reasons new orders are held]."""
    out = []
    m = last_event(events, "prod", ("mismatch", "reconciled", "resume"))
    if m and m["kind"] == "mismatch":
        out.append("a position on Kalshi differs from the ledger (%s); the next sync clears it if they agree" % (m.get("detail") or ""))
    ds = day_stop(orders, now)
    if day_pnl(orders, now) <= -ds + 1e-9:
        out.append("the daily loss stop: %s of settled losses in 24 hours" % usd(ds))
    v, p, paused = value_track(orders, events)
    if paused:
        out.append("the 25%% drawdown: value %s, peak %s" % (usd(v), usd(p)))
    if any(o["env"] == "prod" and o["status"] in ("sending", "unknown") for o in orders):
        out.append("an order's outcome is unknown until the next sync")
    return out


def state(events, killed, today, stop_date, orders=(), now=None):
    """(short label, css class, sentence) for the account's lock state, from live.db only. The settings file's half
    of the unlock is not read here (live.py checks both), so an unlock is described as what live.db records, and
    `.\\run live status` is named as the full answer."""
    if killed:
        return "Halted", "on", "The kill switch is on: no orders go out on any exchange."
    if today < stop_date:
        return "Locked", "off", "Real money is locked until %s." % stop_date.strftime("%b %d, %Y").replace(" 0", " ")
    t = last_event(events, "prod", ("resume", "trial_end"))
    if t and t["kind"] == "trial_end":
        return "Trial ended", "off", ("The real-money trial ended at the 25% drawdown (your rule of Nov 7). Starting again "
                                      "needs you to type .\\run live resume and .\\run live unlock.")
    u = last_event(events, "prod", ("unlock", "lock"))
    if u and u["kind"] == "unlock":
        held = stops(list(orders), events, now) if now is not None else []
        if held:
            return "Unlocked, paused", "off", ("live.db records an unlock (since %s), but new orders are held: %s. "
                                               ".\\run live status shows the full state." % (when(u["ts"]), "; ".join(held)))
        return "Unlocked", "on", ("live.db records a real-money unlock (since %s). Orders go out after each evening scan "
                                  "while the exchange is set to prod; .\\run live status confirms it. Stop at any time: "
                                  ".\\run live lock." % when(u["ts"]))
    return "Locked", "off", "Real money is locked. Only you can unlock it (.\\run live unlock)."


# ---------- the section ----------
def tiles(orders, events, now):
    real = [o for o in orders if o["env"] == "prod" and o["status"] not in NOT_SENT and (o.get("fill_count") or 0) > 0]
    settled = [o for o in real if o.get("settled_ts") is not None]
    nopen = sum(1 for o in real if o.get("result") is None) + sum(1 for o in orders if o["env"] == "prod" and o["status"] in ("sending", "unknown") and not (o.get("fill_count") or 0))
    won = [o for o in settled if (o.get("pnl") or 0) > 0]
    v, peak, paused = value_track(orders, events)
    risk = at_risk(orders)
    dp = day_pnl(orders, now)
    floor = (1 - DRAWDOWN) * peak
    net = sum(o.get("pnl") or 0 for o in settled)
    fees = sum(o.get("fees") or 0 for o in real)

    def bar(used, room, warn=0.6):
        f = 0 if room <= 0 else max(0.0, min(1.0, used / room))
        return '<span class=rbar><i class="%s" style="width:%.0f%%"></i></span>' % ("bad" if f >= 1 else "warn" if f >= warn else "", 100 * f)

    ds = day_stop(orders, now)
    out = [
        ("Open bets", usd(risk), ("%d bet%s waiting for Kalshi's result. Each evening bets up to half of the weather money; "
                                  "the account's own cash is the limit." % (nopen, "" if nopen == 1 else "s")) if FAV_CAP_ACCOUNT else
         ("%d bet%s waiting for Kalshi's result. At most %s at risk at once." % (nopen, "" if nopen == 1 else "s", usd(MAX_AT_RISK))
          + bar(risk, MAX_AT_RISK)), ""),
        ("Settled bets", "%d won, %d lost" % (len(won), len(settled) - len(won)),
         "Net %s, fees included. Fees paid on all bets so far: %s." % (plus(net), usd(fees)), ""),
        ("Daily loss stop", usd(max(0.0, -dp)) + " of " + usd(ds),
         ("Net loss of bets settled in the last 24 hours. At %s, no new orders for the day (it grows with the bet size, up to %s)."
          % (usd(ds), usd(max(DAILY_STOP, STAKE * DRAWDOWN)))) + bar(max(0.0, -dp), ds), "neg" if dp <= -ds + 1e-9 else ""),
        ("25% end rule", usd(max(0.0, v - floor)) + " to go",
         ("The real-money trial ends if the value falls below %s (25%% under its peak)." % usd(floor)) + bar(peak - v, peak - floor), "neg" if paused else ""),
    ]
    return '<dl class=rtiles>%s</dl>' % "".join(
        '<div><dt>%s</dt><dd class="%s">%s</dd><p>%s</p></div>' % (e(a), c, e(b), p) for a, b, p, c in out)


def groups(items, key):
    """Markers closer than 45 minutes to a group's first item are one marker (bets placed in one scan, results
    recorded in one settle); otherwise they would sit on top of each other and only one could be read."""
    out = []
    for it in sorted(items, key=key):
        if out and key(it) - key(out[-1][0]) <= 2700:
            out[-1].append(it)
        else:
            out.append([it])
    return out


def chart_data(orders, events, now):
    """What the chart draws: dict(t0, now, start, steps=[[settled_ts, change]], markers=[{t, kind, tip}]), or None
    without real orders. The value at t is $25 plus the net of orders settled at or before t until STAKE_SINCE, where it
    is re-based to STAKE (one step, marked), then STAKE plus the net settled since, as live.py counts it (fees are part of
    a settled order's P&L, so the line moves only when a bet settles)."""
    real = [o for o in orders if o["env"] == "prod" and o["status"] not in NOT_SENT and (o.get("fill_count") or 0) > 0]
    if not real:
        return None
    u = last_event(events, "prod", ("unlock",))
    t0 = min([min(o["ts"] for o in real)] + ([u["ts"]] if u else [])) - 3600
    steps = [[o["settled_ts"], round(o.get("pnl") or 0, 6)]
             for o in sorted((o for o in real if o.get("settled_ts") is not None), key=lambda o: (o["settled_ts"], o["id"]))]
    rebase = None
    if t0 < STAKE_SINCE <= now:   # the re-base falls inside the chart
        before = OLD_STAKE + sum(c for ts, c in steps if ts < STAKE_SINCE)
        rebase = round(STAKE - before, 6)
        steps = sorted(steps + [[STAKE_SINCE, rebase]], key=lambda x: x[0])

    def bought(o):
        city, side = bet_words(o)
        return "%s %s, %d contract%s at %d\u00a2 (cost %s + fee %s)%s" % (
            city, side, o["fill_count"], "" if o["fill_count"] == 1 else "s", o["limit_cents"],
            usd(o.get("cost") or 0), usd(o.get("fees") or 0),
            ", waiting for Kalshi's result" if o.get("result") is None else ", settled %s: %s" % (o["result"].upper(), plus(o.get("pnl") or 0)))

    marks = []
    for grp in groups(real, lambda o: o["ts"]):
        t = grp[0]["ts"]
        marks.append(dict(t=t, kind="buy", tip="%s: %s placed. %s." % (
            when(t), "1 bet" if len(grp) == 1 else "%d bets" % len(grp), "; ".join(bought(o) for o in grp))))
    for grp in groups([o for o in real if o.get("settled_ts") is not None], lambda o: o["settled_ts"]):
        t = grp[-1]["settled_ts"]
        net = sum(o.get("pnl") or 0 for o in grp)
        parts = []
        for o in grp:
            city, side = bet_words(o)
            p = o.get("pnl") or 0
            parts.append("%s %s %s %s (paid %s + fee %s)" % (city, side, "void, fee kept" if o.get("result") == "void" else
                                                             "won" if p > 0 else "lost", plus(p), usd(o.get("cost") or 0), usd(o.get("fees") or 0)))
        marks.append(dict(t=t, kind="won" if net > 0 else "lost", tip="%s: %s settled, net %s. %s." % (
            when(t), "1 bet" if len(grp) == 1 else "%d bets" % len(grp), plus(net), "; ".join(parts))))
    if rebase is not None:
        marks.append(dict(t=STAKE_SINCE, kind="buy", tip="%s: the stops were re-based to %s after your $40 deposit (the value counts from here)." % (
            when(STAKE_SINCE), usd(STAKE))))
    return dict(t0=t0, first=min(o["ts"] for o in real), now=now, start=OLD_STAKE, steps=steps, markers=sorted(marks, key=lambda m: m["t"]))


def value_at(d, t):
    return d["start"] + sum(c for ts, c in d["steps"] if ts <= t)


def static_svg(d):
    """The chart without JavaScript (all time, markers with their text), replaced by the interactive one."""
    what = d.get("what") or "The bot's real-money value"
    W, H, PT, PB, PR = 720, 220, 22, 26, 10
    start, now = d["t0"], d["now"]
    pts = [[start, value_at(d, start)]] + [[t, value_at(d, t)] for t, _ in d["steps"] if start < t <= now] + [[now, value_at(d, now)]]
    lo = min(p[1] for p in pts); hi = max(p[1] for p in pts)
    pad = max((hi - lo) * 0.15, 0.25); lo -= pad; hi += pad
    X = lambda t: (t - start) / max(1.0, now - start) * (W - PR)
    Y = lambda v: PT + (hi - v) / (hi - lo) * (H - PT - PB)
    path = "M%.1f %.1f" % (X(pts[0][0]), Y(pts[0][1])) + "".join(" H%.1f V%.1f" % (X(t), Y(v)) for t, v in pts[1:])
    ch = pts[-1][1] - pts[0][1]
    tone = "up" if ch > 0.004 else "down" if ch < -0.004 else "flat"
    g = ['<line class=bl x1=0 x2=%d y1=%.1f y2=%.1f />' % (W, Y(pts[0][1]), Y(pts[0][1])), '<path class=ln d="%s" />' % path]
    for m in d["markers"]:
        if start <= m["t"] <= now:
            g.append('<g class="mk %s" tabindex=0 data-tip="%s"><title>%s</title><circle cx=%.1f cy=%.1f r=6 /></g>' % (
                m["kind"], e(m["tip"]), e(m["tip"]), X(m["t"]), Y(value_at(d, m["t"]))))
    return '<svg viewBox="0 0 %d %d" class=%s role=img aria-label="%s">%s</svg>' % (W, H, tone, e(what + ", " + (d.get("all") or "since the first real order").lower()), "".join(g))


JS = r"""
(function(){var el=document.getElementById('rv-data');if(!el)return;
var D=JSON.parse(el.textContent),rng='ALL';
var RANGES={'1D':86400,'1W':7*86400,'1M':30*86400,'ALL':0};
var PER={'1D':'Past 24 hours','1W':'Past week','1M':'Past month','ALL':D.all||'Since the first real order'};
var TZ='America/La_Paz';
function $(i){return document.getElementById(i)}
function money(x){return (x<-0.004?'−$':'$')+Math.abs(x).toFixed(2)}
function signed(x){return (x>0.004?'+':(x<-0.004?'−':''))+'$'+Math.abs(x).toFixed(2)}
function dt(ts){var d=new Date(ts*1000);return d.toLocaleDateString(undefined,{month:'short',day:'numeric',timeZone:TZ})+', '+d.toLocaleTimeString(undefined,{hour:'numeric',minute:'2-digit',timeZone:TZ})}
function valueAt(t){var v=D.start;D.steps.forEach(function(s){if(s[0]<=t)v+=s[1]});return v}
var NS='http://www.w3.org/2000/svg';
function sv(tag,a){var n=document.createElementNS(NS,tag);for(var k in a)n.setAttribute(k,a[k]);return n}
function tone(ch){return ch>0.004?'up':(ch<-0.004?'down':'flat')}
function headline(v,base,label){var ch=v-base,d=$('rv-d');
  $('rv-v').textContent=money(v);
  d.className='acct-d '+(ch>0.004?'pos':(ch<-0.004?'neg':''));
  d.querySelector('.arr').textContent=ch>0.004?'▲':(ch<-0.004?'▼':'');
  $('rv-dv').textContent='$'+Math.abs(ch).toFixed(2)+(D.nopct?'':' ('+(base?Math.abs(ch/base*100):0).toFixed(2)+'%)');
  $('rv-sg').textContent=ch>0.004?'up ':(ch<-0.004?'down ':'no change ');
  $('rv-per').textContent=label}
var view=null;
function draw(){
  var now=D.now,span=RANGES[rng],start=span?Math.max(D.t0,now-span):D.t0;
  var base=valueAt(start),cur=valueAt(now),pts=[[start,base]];
  D.steps.forEach(function(s){if(s[0]>start&&s[0]<=now)pts.push([s[0],valueAt(s[0])])});
  pts.push([now,cur]);
  var box=$('rv-chart'),W=Math.max(280,box.clientWidth),H=box.clientHeight||220,PT=22,PB=26,PR=10;
  var lo=Math.min.apply(null,pts.map(function(p){return p[1]})),hi=Math.max.apply(null,pts.map(function(p){return p[1]}));
  var pad=Math.max((hi-lo)*0.15,0.25);lo-=pad;hi+=pad;
  var X=function(t){return now>start?(t-start)/(now-start)*(W-PR):0},Y=function(v){return PT+(hi-v)/(hi-lo)*(H-PT-PB)};
  var d='M'+X(pts[0][0]).toFixed(1)+' '+Y(pts[0][1]).toFixed(1);
  for(var j=1;j<pts.length;j++){d+=' H'+X(pts[j][0]).toFixed(1)+' V'+Y(pts[j][1]).toFixed(1)}
  var cls=tone(cur-base);
  var s=sv('svg',{viewBox:'0 0 '+W+' '+H,role:'img',tabindex:'0','class':cls,
    'aria-label':(D.what||"The bot's real-money value")+': '+money(cur)+' now, '+signed(cur-base)+' '+PER[rng].toLowerCase()+'. Drag or use the arrow keys to read past values; the markers are the bets.'});
  s.appendChild(sv('line',{'class':'bl',x1:0,x2:W,y1:Y(base),y2:Y(base)}));
  s.appendChild(sv('path',{'class':'ln',d:d}));
  var xh=sv('line',{'class':'xh',x1:0,x2:0,y1:4,y2:H-PB+6,visibility:'hidden'});s.appendChild(xh);
  var tl=sv('text',{'class':'tl',x:0,y:H-6,'text-anchor':'middle',visibility:'hidden'});s.appendChild(tl);
  var dot=sv('circle',{'class':'dot',cx:X(now),cy:Y(cur),r:4.5});s.appendChild(dot);
  var shown=0;
  D.markers.forEach(function(m){if(m.t<start||m.t>now)return;shown++;
    var g=sv('g',{'class':'mk '+m.kind,tabindex:'0','data-tip':m.tip,role:'img','aria-label':m.tip});
    g.appendChild(sv('circle',{cx:X(m.t),cy:Y(valueAt(m.t)),r:6}));s.appendChild(g)});
  if(!D.steps.length){var m=sv('text',{'class':'emptyc',x:W/2,y:Math.min(Y(base)+28,H-PB-4),'text-anchor':'middle'});
    m.textContent=shown?'No bets settled yet: the line moves when Kalshi settles them':'No bets in this period';s.appendChild(m)}
  box.innerHTML='';box.appendChild(s);box.className='acct-chart '+cls;
  $('rv-rng').className='rrng '+cls;
  view={start:start,now:now,X:X,Y:Y,W:W,base:base,cur:cur,xh:xh,tl:tl,dot:dot,svg:s,k:-1,pts:pts,label:PER[rng]+' · from '+money(base)};
  headline(cur,base,view.label);
  s.addEventListener('pointermove',scrub);s.addEventListener('pointerdown',scrub);
  s.addEventListener('pointerleave',reset);s.addEventListener('pointerup',function(ev){if(ev.pointerType!=='mouse')reset()});
  s.addEventListener('keydown',keys);s.addEventListener('blur',reset)}
function show(t){var v=valueAt(t),x=view.X(t);
  view.xh.setAttribute('x1',x);view.xh.setAttribute('x2',x);view.xh.setAttribute('visibility','visible');
  view.tl.textContent=dt(t);view.tl.setAttribute('x',Math.min(Math.max(x,48),view.W-48));view.tl.setAttribute('visibility','visible');
  view.dot.setAttribute('cx',x);view.dot.setAttribute('cy',view.Y(v));headline(v,view.base,dt(t))}
function scrub(ev){if(!view)return;if(ev.target.closest&&ev.target.closest('.mk')){reset();return}
  var r=view.svg.getBoundingClientRect(),f=Math.min(Math.max((ev.clientX-r.left)/r.width,0),1);show(view.start+f*(view.now-view.start))}
function keys(ev){if(!view)return;var n=view.pts.length;
  if(ev.key==='ArrowLeft'||ev.key==='ArrowRight'){ev.preventDefault();view.k=(view.k<0?n-1:view.k)+(ev.key==='ArrowLeft'?-1:1);view.k=Math.min(Math.max(view.k,0),n-1);show(view.pts[view.k][0])}
  else if(ev.key==='Escape'){reset()}}
function reset(){if(!view)return;view.k=-1;view.xh.setAttribute('visibility','hidden');view.tl.setAttribute('visibility','hidden');
  view.dot.setAttribute('cx',view.X(view.now));view.dot.setAttribute('cy',view.Y(view.cur));headline(view.cur,view.base,view.label)}
$('rv-rng').hidden=false;Array.prototype.forEach.call(document.querySelectorAll('#real .rv-js'),function(n){n.hidden=false});
Array.prototype.forEach.call(document.querySelectorAll('#rv-rng button'),function(b){b.addEventListener('click',function(){rng=b.getAttribute('data-r');
  Array.prototype.forEach.call(document.querySelectorAll('#rv-rng button'),function(x){x.setAttribute('aria-pressed',x===b?'true':'false')});draw()})});
try{draw()}catch(err){}
var rt;window.addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(function(){try{draw()}catch(err){}},150)});
})();
"""


BOT = dict(what="The bot's real-money value", all="Since the first real order",
           note='The bot&#8217;s value: your stake ($25, then $56 from Jan 2 after your deposit) plus the net of settled bets, as live.py counts it for its stops. It moves only when '
                'Kalshi settles a bet.')
ACCT = dict(what="The Kalshi account's total", all="Since the first saved reading (not profit: deposits, withdrawals and your own trades are in it)",
            note='Kalshi&#8217;s own total: cash plus open positions as Kalshi marks them, one point per reading. It includes trades '
                 'made outside the bot; the markers are the bot&#8217;s own bets.')
NO_ORDERS = '<p class=note>No real orders yet. The first ones appear here after an evening scan.</p>'
KEEP_ALL = 48 * 3600   # account readings: all of the last 48 hours, one an hour before that (as the paper chart's marks)


def _finite(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def kalshi_now(acct):
    """Kalshi's own account total from live.py's snapshot (logs/account.json): dict(total, cash, pv, ts, ok, error), or
    None without a real-exchange snapshot that has a cash figure (none yet, demo, or damaged)."""
    if not isinstance(acct, dict) or acct.get("env") != "prod":   # a missing env is not taken as the real exchange
        return None
    cash, ts = _finite(acct.get("cash")), _finite(acct.get("ts"))
    if cash is None or not ts:
        return None
    pv = _finite(acct.get("portfolio_value"))
    return dict(total=cash + (pv or 0.0), cash=cash, pv=pv, ts=ts, ok=bool(acct.get("ok")), error=acct.get("error"))


def account_points(history, k, now):
    """[[ts, total]] oldest first: the good real-exchange readings in logs/account_history.jsonl plus the snapshot itself,
    one per ts, none in the future or after the snapshot; older than 48 hours, one an hour. Bad or demo lines are skipped."""
    by = {}
    for r in history or []:
        if not isinstance(r, dict) or r.get("ok") is not True or r.get("env") != "prod":
            continue
        t, c = _finite(r.get("ts")), _finite(r.get("cash"))
        if not t or c is None or t > now + 60 or (k and t > k["ts"]):   # never past the snapshot: the headline is its total
            continue
        by[t] = c + (_finite(r.get("portfolio_value")) or 0.0)
    if k and k["ts"] <= now + 60:
        by.setdefault(k["ts"], k["total"])
    out, hours = [], set()
    for t in sorted(by):
        if t < now - KEEP_ALL:
            h = int(t // 3600)
            if h in hours:
                continue
            hours.add(h)
        out.append([t, by[t]])
    return out


def account_data(pts, orders, events, now):
    """The account chart's data, in chart_data's shape (start + steps), with the bot's bet markers on it."""
    bot = chart_data(orders, events, now)
    steps = [[pts[i][0], pts[i][1] - pts[i - 1][1]] for i in range(1, len(pts))]
    return dict(t0=pts[0][0], first=pts[0][0], now=max(now, pts[-1][0]), start=pts[0][1], steps=steps,
                markers=bot["markers"] if bot else [], what=ACCT["what"], all=ACCT["all"], nopct=True)


def lifetime(k, acct):
    """Your overall result (2026-12-22, the user's choice: count the promotional credit as money put in): Kalshi's
    total now minus deposits and credits plus withdrawals, all time, from the snapshot's funding (Kalshi's deposit,
    withdrawal and credit lists, applied only). Unknown when the snapshot has no funding. Presentation only."""
    fu = acct.get("funding") if isinstance(acct, dict) else None
    if not isinstance(fu, dict):
        why = acct.get("funding_error") if isinstance(acct, dict) else None
        return ('<p class=rv-k><b>Your overall result:</b> unknown <span class=note>(Kalshi&#8217;s deposit, withdrawal and '
                'credit lists were not read in the last snapshot%s)</span></p>') % (": " + e(str(why)[:120]) if why else "")
    try:
        d, w, c = float(fu["deposits"]), float(fu["withdrawals"]), float(fu["credits"])
        df, wf = float(fu.get("deposit_fees") or 0), float(fu.get("withdrawal_fees") or 0)
    except (KeyError, TypeError, ValueError):
        return '<p class=rv-k><b>Your overall result:</b> unknown <span class=note>(the funding figures could not be read)</span></p>'
    put = d + c - w
    res = k["total"] - put
    return ('<p class=rv-k><b>Your overall result: <span class=%s>%s</span></b> <span class=note>(Kalshi&#8217;s total %s minus '
            '%s you put in: deposits %s%s plus credits %s%s; all time, from Kalshi&#8217;s own records%s. This includes your '
            'own trades and the bot&#8217;s.)</span></p>') % (
        "pos" if res > 0.004 else "neg" if res < -0.004 else "", e(AA.money(res)), e(usd(k["total"])), e(usd(put)), e(usd(d)),
        (" (%s in deposit fees shown, not added to what you put in)" % e(usd(df))) if df > 0.004 else "", e(usd(c)),
        (", less withdrawals %s%s" % (e(usd(w)), (" (%s in fees)" % e(usd(wf))) if wf > 0.004 else "")) if w > 0.004 else "",
        ("; %d deposit%s still pending (not counted yet)" % (fu.get("deposits_pending"), "" if fu.get("deposits_pending") == 1 else "s"))
        if isinstance(fu.get("deposits_pending"), int) and fu.get("deposits_pending") > 0 else "")


def account_breakdown(pts, k, orders, acct):
    """Why Kalshi's total changed since the first saved reading (2026-12-22, after the user pointed out that "+118%"
    counted a deposit and ignored his own trades): the bot's settled bets, his own settled trades (only what the snapshot
    still lists, about 14 days), and the rest (deposits, withdrawals, open positions' current marks, older own trades),
    which no reading can split further. Presentation only."""
    t0, v0 = pts[0]
    ch = k["total"] - v0
    bot = sum(o.get("pnl") or 0 for o in orders if o["env"] == "prod" and o.get("settled_ts") is not None and t0 < o["settled_ts"] <= k["ts"])
    fills = [x for x in (acct.get("fills") or []) if isinstance(x, dict)] if isinstance(acct, dict) else []
    sets = [x for x in (acct.get("settlements") or []) if isinstance(x, dict)] if isinstance(acct, dict) else []
    days = _finite(acct.get("days")) if isinstance(acct, dict) else None
    days = 14 if days is None or days < 1 else days
    known_from = max(t0, k["ts"] - days * 86400)
    listed = isinstance(acct, dict) and acct.get("ok") is True and isinstance(acct.get("fills"), list) and isinstance(acct.get("settlements"), list)
    mine, _, _, why = AA._window(fills, sets, known_from, k["ts"]) if listed else (0.0, 0, 0, [])
    rest = ch - bot - mine
    since = datetime.fromtimestamp(t0, TZ).strftime("%b %d").replace(" 0", " ")
    part = datetime.fromtimestamp(known_from, TZ).strftime("%b %d").replace(" 0", " ")
    return ('<p class=rv-k><b>What the %s change since %s is made of:</b> the bot&#8217;s settled bets %s; your own settled trades %s%s; '
            'everything else %s <span class=note>(deposits, withdrawals, the current value of open bets, bets bought before %s%s; '
            'Kalshi does not tell the bot which). This is not a profit figure: the bot&#8217;s own result is its value below.</span></p>') % (
        e(AA.money(ch)), e(since), e(AA.money(bot)), "approximately " if (why and listed) else "",
        ("unknown (the last snapshot did not list them)" if not listed else e(AA.money(mine)) + (
            " (known from %s only: Kalshi&#8217;s list goes back %d days)" % (e(part), int(days))
            if known_from > t0 + 3600 else "")),
        e(AA.money(rest)) if listed else e(AA.money(ch - bot)), e(since),
        ", and your own trades before %s" % e(part) if (listed and known_from > t0 + 3600) else (", and your own trades" if not listed else ""))


def account_head(k, orders, events, now):
    """Under the headline: what the total is made of, when it was read (and whether that is stale), the bot's own value
    as a labelled second figure, and why the two differ."""
    v = value_track(orders, events)[0]
    read = when(k["ts"])
    out = ['<p class=rv-k>Kalshi account total: cash %s + positions %s, read %s <span class=note>(Kalshi&#8217;s own figures, '
           'real exchange; Kalshi&#8217;s portfolio value is taken to exclude cash, to be confirmed against the Kalshi app)</span></p>' % (e(usd(k["cash"])), "not reported" if k["pv"] is None else e(usd(k["pv"])), e(read))]
    if not k["ok"]:
        out.append('<p class=neg>%s</p>' % e("The last read failed (%s); these figures are from %s." % (k["error"] or "no reason given", read)))
    elif now - k["ts"] > STALE_SECONDS:
        out.append('<p class=neg>This reading is over two hours old: the hourly job may not have run.</p>')
    out.append('<p class=rv-b><b>The bot&#8217;s own value: %s</b> <span class=note>your $56 (since Jan 2) plus the net of the bot&#8217;s bets settled since then '
               '(live.db); live.py&#8217;s daily loss stop and 25%% end rule use this figure, not Kalshi&#8217;s total.</span></p>' % e(usd(v)))
    diff = k["total"] - v
    if abs(diff) >= 0.005:
        out.append('<p class=note>The two differ by %s: trades made outside the bot (in the Kalshi app or elsewhere), deposits and '
                   'withdrawals, and the current marks of open positions count only in Kalshi&#8217;s total.</p>' % e(usd(abs(diff))))
    return "".join(out)


def _value_chart(d, mode, sub=""):
    """Headline, `sub` (extra lines under it), chart (interactive with JavaScript, a static drawing without), ranges, legend."""
    d = dict(d, what=mode["what"], all=mode["all"])
    v0, v1 = value_at(d, d["t0"]), value_at(d, d["now"])
    ch = v1 - v0
    js = json.dumps(d, separators=(",", ":"), allow_nan=False).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    tone = "up" if ch > 0.004 else "down" if ch < -0.004 else "flat"
    first = datetime.fromtimestamp(d["first"], TZ).strftime("%b %d").replace(" 0", " ")
    line = '<span><i style="background:var(--ink2,#666);border-radius:2px;height:3px;vertical-align:3px"></i>Line: Kalshi account total</span>' if mode is ACCT else ""
    return ('<p class=acct-v id=rv-v>%s</p>'
            '<p class="acct-d %s" id=rv-d><span class=arr aria-hidden=true>%s</span><span class=sr id=rv-sg>%s </span>'
            '<span id=rv-dv>$%.2f%s</span> <span class=per id=rv-per>%s (%s) \u00b7 from %s</span></p>%s'
            '<div class="acct-chart rv-static %s" id=rv-chart>%s</div>'
            '<div class="rrng %s" id=rv-rng role=group aria-label="Time range for the real-money chart" hidden>%s</div>'
            '<p class=rleg>%s<span><i style="background:#3b7ddd"></i>Bets placed</span><span><i style="background:var(--good,#0ca30c)"></i>Settled, net won</span>'
            '<span><i style="background:var(--bad,#d03b3b)"></i>Settled, net lost</span></p>'
            '<p class=note>%s<span class=rv-js hidden> Drag across the chart (or use the arrow keys) to read past values; hover over or tap a marker to see the bets.</span></p>'
            '<script type="application/json" id=rv-data>%s</script>') % (
        usd(v1), "pos" if ch > 0.004 else "neg" if ch < -0.004 else "", "\u25b2" if ch > 0.004 else "\u25bc" if ch < -0.004 else "",
        "up" if ch > 0.004 else "down" if ch < -0.004 else "no change", abs(ch),
        "" if d.get("nopct") else " (%.2f%%)" % (abs(ch) / v0 * 100 if v0 else 0.0), e(mode["all"]), first, usd(v0),
        sub, tone, static_svg(d), tone,
        "".join('<button type=button data-r="%s" aria-pressed=%s>%s</button>' % (r, "true" if r == "ALL" else "false", r)
                for r in ("1D", "1W", "1M", "ALL")), line, mode["note"], js)


def chart(orders, events, now, account=None, history=None):
    """The value panel. Headline: Kalshi's own account total when a real-exchange snapshot exists (chart: that total over
    time from the saved readings, once there are two); otherwise the bot's own value, as before, with a note."""
    k = kalshi_now(account)
    d = chart_data(orders, events, now)
    if k is None:
        demo = isinstance(account, dict) and account.get("env") not in (None, "prod")   # named another exchange
        why = ("the last account snapshot is of the %s exchange (fake money)" % e(account.get("env")) if demo else
               "there is no usable account snapshot yet (<code>.\\run live snapshot</code> takes one)")
        note = '<p class=note>Kalshi&#8217;s own account total is not shown here: %s. The figures below are the bot&#8217;s own value.</p>' % why
        return note + (_value_chart(d, BOT) if d else NO_ORDERS)
    head = account_head(k, orders, events, now)
    pts = account_points(history, k, now)
    if len(pts) >= 2:
        return _value_chart(account_data(pts, orders, events, now), ACCT, lifetime(k, account) + account_breakdown(pts, k, orders, account) + head)
    out = ['<p class=acct-v>%s</p>' % e(usd(k["total"])), lifetime(k, account), head,
           '<p class=note>The account chart starts once two readings are saved (one per snapshot). Until then the chart below is '
           'the bot&#8217;s own value.</p>']
    if d:
        out.append('<h3>The bot&#8217;s own value over time</h3><div class=rv-sub>%s</div>' % _value_chart(d, BOT))
    return "".join(out)


def calendar(orders, now):
    real = [o for o in orders if o["env"] == "prod" and o["status"] not in NOT_SENT and (o.get("fill_count") or 0) > 0]
    by = {}
    for o in real:
        d = market(o["ticker"])[0]
        if d:
            by.setdefault(d, []).append(o)
    if not by:
        return ""
    first = min(by)
    last = max(max(by), datetime.fromtimestamp(now, TZ).date())
    start = first - timedelta(days=first.weekday())
    cells = ['<div class=h>%s</div>' % d for d in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")]
    d = start
    while d <= last:
        os_ = by.get(d, [])
        lab = d.strftime("%b %d").replace(" 0", " ")
        if not os_:
            cells.append('<div class="d none"><b>%s</b>%s</div>' % (lab, "" if d < first else "no bets"))
        else:
            done = [o for o in os_ if o.get("result") is not None]
            net = sum(o.get("pnl") or 0 for o in done)
            cls = "open" if len(done) < len(os_) else ("won" if net > 0 else "lost")
            lines = []
            for o in os_:
                city, side = bet_words(o)
                lines.append("%s %s x%d at %d¢: %s" % (city, side, o["fill_count"], o["limit_cents"],
                                                            "open" if o.get("result") is None else plus(o.get("pnl") or 0)))
            tip = "Market day %s. %s" % (lab, "; ".join(lines))
            cells.append('<div class="d %s" tabindex=0 data-tip="%s"><b>%s</b>%d bet%s<br>%s</div>' % (
                cls, e(tip), lab, len(os_), "" if len(os_) == 1 else "s", "open" if cls == "open" else plus(net)))
        d += timedelta(days=1)
    return '<h3>Calendar <span class=note>by market day; hover or tap a day</span></h3><div class=rcal>%s</div>' % "".join(cells)


def order_rows(orders):
    rows, skipped, unknown = [], [], []
    for o in sorted((o for o in orders if o["env"] == "prod"), key=lambda o: o["ts"], reverse=True):
        city, side = bet_words(o)
        day = market(o["ticker"])[0]
        dl = day.strftime("%b %d").replace(" 0", " ") if day else ""
        if o["status"] in ("sending", "unknown"):
            unknown.append([e(dl), e(city), e(side), "%d" % o["count"], "%d\u00a2" % o["limit_cents"],
                            "outcome unknown: no new orders until the next sync looks it up"])
            continue
        if o["status"] in NOT_SENT or not (o.get("fill_count") or 0):
            skipped.append([e(dl), e(city), e(side), "%d" % o["count"], "%d¢" % o["limit_cents"], e(o["status"]), e(o.get("note") or "")])
            continue
        res = ("open" if o.get("result") is None else "void (fee kept)" if o["result"] == "void"
               else "won" if (o.get("pnl") or 0) > 0 else "lost")
        rows.append([e(dl), e(city), e(side), "%d" % o["fill_count"], "%d¢" % o["limit_cents"],
                     usd((o.get("cost") or 0) + (o.get("fees") or 0)), res, "" if o.get("result") is None else plus(o.get("pnl") or 0)])
    return rows, skipped, unknown


def paper_vs_real(orders, paper):
    """For every market a real order was copied on: the paper trade's result next to the real one's."""
    pid = {t.get("id"): t for t in paper}
    rows, pt, rt = [], 0.0, 0.0
    for o in sorted((o for o in orders if o["env"] == "prod" and o["status"] not in NOT_SENT and (o.get("fill_count") or 0) > 0
                     and not (o.get("paper_id") or 0) < 0),   # favorites orders (negative keys, 2026-12-08) copy no paper trade
                    key=lambda o: o["ts"]):
        t = pid.get(o.get("paper_id"))
        city, side = bet_words(o)
        pp = None if not t or t.get("status") != "settled" else (t.get("pnl") or 0)
        rp = None if o.get("result") is None else (o.get("pnl") or 0)
        if pp is not None and rp is not None:   # totals only where both sides have settled
            pt += pp
            rt += rp
        d = market(o["ticker"])[0]
        rows.append([e(d.strftime("%b %d").replace(" 0", " ") if d else ""), e(city), e(side), "%s" % (t.get("n") if t else "?"), "%d" % o["fill_count"],
                     "open" if pp is None else plus(pp), "open" if rp is None else plus(rp)])
    return rows, pt, rt


STALE_SECONDS = 2 * 3600   # the snapshot is taken hourly: older than two hours means a run was missed


def _iso_when(t):
    """Kalshi's ISO time ("2026-11-18T01:02:03.456Z") as a local label; the text itself when it cannot be read."""
    try:
        d = datetime.strptime(str(t)[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
        return when(d.timestamp())
    except (TypeError, ValueError):
        return str(t or "")


def _num(v, fmt):
    return "" if v is None else fmt % v


def _by(x):
    w = x.get("who") or ("bot" if x.get("bot") else "you")
    return {"bot": "the bot", "mixed": "<b>the bot and you</b>"}.get(w, "<b>you (not the bot)</b>")


def account_block(acct, now, table, history=None, alert_usd=None):
    """Kalshi's own view of the account (live.py snapshot, logs/account.json): cash, open positions, fills and settlements
    of the last two weeks, each marked as the bot's or not, and the net of the trades not made by the bot
    (account_alerts.py). "" when there is no snapshot yet."""
    try:
        return _account_block(acct, now, table, history, alert_usd)
    except Exception as ex:   # a damaged snapshot never hides the rest of the real-money panel
        return '<h3>Kalshi account right now</h3><p class=neg>The account snapshot could not be shown (%s).</p>' % e(ex)


def _account_block(acct, now, table, history=None, alert_usd=None):
    if isinstance(acct, dict) and acct.get("env") not in (None, "prod"):
        return ('<h3>Kalshi account right now</h3><p class=note>The last snapshot is of the %s exchange (fake money), so it is '
                'not shown here.</p>' % e(acct.get("env")))
    if not isinstance(acct, dict) or "cash" not in acct:
        if isinstance(acct, dict) and acct.get("error"):
            return ('<h3>Kalshi account right now</h3><p class=neg>No account snapshot yet: %s</p>' % e(acct["error"]))
        return ('<h3>Kalshi account right now</h3><p class=note>No account snapshot yet. It is taken every hour by the scheduled '
                'job (<code>.\\run live snapshot</code> takes one now).</p>')
    age = now - float(acct.get("ts") or 0)
    stale = (not acct.get("ok")) or age > STALE_SECONDS
    fills, sets, pos = acct.get("fills") or [], acct.get("settlements") or [], acct.get("positions") or []
    mine = [x for x in fills if not x.get("bot")]
    other = mine or [x for x in pos + sets if not x.get("bot")]
    out = ['<h3>Kalshi account right now <span class=note>real exchange, Kalshi&#8217;s own figures, read %s</span></h3>' % e(when(float(acct.get("ts") or 0)))]
    if stale:
        out.append('<p class=neg>%s</p>' % e(
            "The last read failed (%s); these figures are from %s." % (acct.get("error") or "no reason given", when(float(acct.get("ts") or 0)))
            if not acct.get("ok") else "This snapshot is over two hours old: the hourly job may not have run."))
    pv = acct.get("portfolio_value")
    t = [("Cash", usd(acct["cash"]), "Available to trade now (Kalshi&#8217;s balance)."),
         ("Positions", "" if pv is None else usd(pv), "Value of open positions as Kalshi marks them."),
         ("Open markets", str(len(pos)), "%d held only by the bot&#8217;s orders, %d with trades not by the bot." % (sum(1 for x in pos if x.get("bot")), sum(1 for x in pos if not x.get("bot")))),
         ("Trades not by the bot", str(len(mine)), "Fills in the last %d days made in the app or elsewhere." % int(acct.get("days") or 14))]
    out.append('<dl class=rtiles>%s</dl>' % "".join('<div><dt>%s</dt><dd>%s</dd><p>%s</p></div>' % (e(a), e(b), c) for a, b, c in t))
    out.append(manual_block(acct, history, alert_usd))
    if other:
        out.append('<p class=neg>Kalshi shows trades the bot did not make. The bot&#8217;s loss stops and its value count only its own '
                   'bets, so these are outside every limit it keeps; they also use the cash it copies paper bets with.</p>')
    if pos:
        out.append(table(["Market", "Side", "Contracts", "At risk", "Made by"],
                         [[e(x.get("ticker") or ""), e((x.get("side") or "").upper()), _num(x.get("count"), "%g"),
                           _num(x.get("exposure"), "$%.2f"), _by(x)] for x in pos], "", num=(2, 3)))
    if fills:
        out.append('<details><summary>Fills in the last %d days (%d)</summary>%s</details>' % (int(acct.get("days") or 14), len(fills), table(
            ["Time", "Market", "Bet", "Contracts", "Price", "Fee", "Made by"],
            [[e(_iso_when(x.get("time"))), e(x.get("ticker") or ""), e(("%s %s" % (x.get("action") or "", (x.get("side") or "").upper())).strip()),
              _num(x.get("count"), "%g"), _num(x.get("price"), "$%.2f"), _num(x.get("fee"), "$%.2f"), _by(x)] for x in fills],
            "", num=(3, 4, 5))))
    if sets:
        out.append('<details><summary>Settlements in the last %d days (%d)</summary>%s</details>' % (int(acct.get("days") or 14), len(sets), table(
            ["Settled", "Market", "Result", "Cost", "Paid out", "Fees", "Made by"],
            [[e(_iso_when(x.get("time"))), e(x.get("ticker") or ""), e(x.get("result") or ""), _num(x.get("cost"), "$%.2f"),
              _num(x.get("revenue"), "$%.2f"), _num(x.get("fee"), "$%.2f"), _by(x)] for x in sets],
            "", num=(3, 4, 5))))
    return "".join(out)


def manual_block(acct, history=None, alert_usd=None):
    """'Your own trades (not the bot): last 7 days net $X (N fills)', the same since the previous saved reading, and why
    the figure is approximate when it is (account_alerts.py; presentation only). alert_usd: the alert level the caller
    read (account_alerts.get_manual_alert_usd); this module never opens a file, so None shows the $5.00 default."""
    s = AA.manual_summary(acct, history)
    level = AA.MANUAL_ALERT_USD if alert_usd is None else alert_usd
    if not s:
        return ""
    cls = "neg" if s["net"] < -0.004 else ("pos" if s["net"] > 0.004 else "")
    out = ['<p class="rv-b %s"><b>%s</b> <span class=note>settled markets only (open positions count once they settle): '
           'Kalshi&#8217;s payout minus cost minus fees. The PC&#8217;s report raises a toast when the 7-day loss is more than '
           '%s (manual_alert_usd in logs\\user_settings.json, 1 to 100, default $5.00). Nothing here blocks or places an order.</span></p>'
           % (cls, e(AA.headline(s)), e("$%.2f" % level))]
    x = s["since"]
    if x:
        out.append('<p class=note>Since the previous reading (%s): %s%s net (%d fill%s).</p>' % (
            e(when(x["prev_ts"])), "approximately " if x["approx"] else "", e(AA.money(x["net"])), x["fills"], "" if x["fills"] == 1 else "s"))
    else:
        out.append('<p class=note>Since the previous reading: not shown (no earlier saved reading).</p>')
    if s["approx"]:
        out.append('<p class=note>Why &#8220;approximately&#8221;: %s.</p>' % e("; ".join(s["approx"])))
    return "".join(out)


def section(orders, events, paper, now, killed, stop_date, table, account=None, history=None, alert_usd=None):
    """The whole real-money panel. table(headers, rows, empty, num=...) is dashboard.table."""
    today = datetime.fromtimestamp(now, TZ).date()
    lab, cls, sent = state(events, killed, today, stop_date, orders, now)
    demo = [o for o in orders if o["env"] == "demo" and o["status"] not in NOT_SENT and (o.get("fill_count") or 0) > 0]
    rows, skipped, unknown = order_rows(orders)
    pv, pt, rt = paper_vs_real(orders, paper)
    head = ('<section class="panel real acct" id=real aria-labelledby=real-h><div class=rv-top><h2 id=real-h>Real money on Kalshi</h2>'
            '<span class="rstate %s">%s</span></div>') % (cls, e(lab))
    body = [head, chart(orders, events, now, account, history), tiles(orders, events, now),
            '<p class=note>%s Orders come only from live.py after each evening scan, within your limits: since Dec 9, 2026 '
            '(your decision) it buys strong favorites (85&#8211;97&#162;, one contract, at most 5 an evening) instead of copying the paper bot&#8217;s rain bets. The headline and chart are Kalshi&#8217;s own figures when a real-exchange snapshot exists; the tiles '
            'count only the bot&#8217;s own bets (live.db). Kalshi&#8217;s figures are read every hour, after each scan and settle, and '
            'every 2 minutes while <code>.\\run dashboard live</code> is open.</p>' % e(sent), account_block(account, now, table, history, alert_usd), calendar(orders, now),
            '<h3>Real orders</h3>',
            table(["Market day", "City", "Bet", "Contracts", "Limit price", "Cost incl. fee", "Result", "P&amp;L"], rows,
                  "No real orders yet.", num=(3, 4, 5, 7)),
            '<h3>Paper vs real <span class=note>the same markets</span></h3>',
            table(["Market day", "City", "Bet", "Paper contracts", "Real contracts", "Paper P&amp;L", "Real P&amp;L"], pv,
                  "Nothing to compare yet.", num=(3, 4, 5, 6)),
            '<p class=note>Where both have settled: paper %s, real %s (contract counts can differ: a real copy can be smaller, if '
            'the price moved or a limit cut it). Some paper bets are not copied at all (below).</p>' % (plus(pt), plus(rt))]
    if unknown:
        body.append('<h3>Orders with an unknown outcome</h3><p class=note>The bot sent these but did not hear back. It never re-sends '
                    'them; the next sync looks them up on Kalshi, and no new orders go out until it has.</p>%s' % table(
                        ["Market day", "City", "Bet", "Contracts", "Limit price", "Status"], unknown, "", num=(3, 4)))
    if skipped:
        body.append('<details><summary>Paper bets not copied with real money (%d)</summary>%s</details>' % (
            len(skipped), table(["Market day", "City", "Bet", "Contracts", "Price", "Status", "Why"], skipped, "", num=(3, 4))))
    if demo:
        body.append('<p class=note>Demo exchange (fake money): %d filled order%s; not counted here.</p>' % (len(demo), "" if len(demo) == 1 else "s"))
    body.append('<p class=fine>Real money. Results depend on Kalshi&#8217;s settlement; fees are the bot&#8217;s whole-cent estimate. Not financial advice.</p></section>')
    return "".join(body)

