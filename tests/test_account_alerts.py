"""account_alerts.py (trades not made by the bot, 2026-12-02): the 7-day and since-the-last-reading net from fake
logs/account.json data (yes, no, scalar and void settlements, "you", "mixed" and bot markets, hand sells), the alert
level from logs/user_settings.json (1 to 100, else $5.00), the MANUAL TRADES problem line and toast in ops/pc_report.py
(never sent to the AI), and escaping in real_view.py's panel. Fake data only, no network.
python test_account_alerts.py WORK OUT"""
import os, sys, json, time
from datetime import datetime, timezone
WORK, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
os.environ["TRADEBOT_PC_REPORT"] = ""
sys.path.insert(0, WORK)
sys.path.insert(0, os.path.join(WORK, "ops"))
import account_alerts as AA
import real_view as RV
import pc_report as P
assert "live" not in sys.modules, "live.py was imported"

src = open(os.path.join(WORK, "account_alerts.py"), encoding="utf-8").read()
for bad in ("import live", "from live", "sqlite3", "requests", "urllib", "/portfolio", "config"):
    assert bad not in src.replace("config.py", ""), bad   # the docstring names config.py; nothing imports it

T = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc).timestamp()
D = 86400.0
def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.123Z")
def st(tk, who, result, cost, rev, fee, ago):
    return dict(time=iso(T - ago * D), ticker=tk, result=result, cost=cost, revenue=rev, fee=fee, bot=who == "bot", who=who)
def fl(tk, bot, count, ago, action="buy"):
    return dict(time=iso(T - ago * D), ticker=tk, side="yes", action=action, count=count, price=0.40, fee=0.02, bot=bot)

sets = [st("KX-A", "you", "yes", 3.00, 5.00, 0.10, 1.0),      # +1.90
        st("KX-B", "you", "no", 4.00, 0.00, 0.20, 2.0),       # -4.20
        st("KX-C", "you", "scalar", 2.00, 0.70, 0.10, 3.0),   # -1.40 (Kalshi's own payout)
        st("KX-D", "you", "void", 1.00, 1.00, 0.05, 4.0),     # -0.05: cost returned, fee counted as lost (approximately)
        st("KX-E", "mixed", "yes", 2.00, 4.00, 0.12, 5.0),    # +1.88, your share 1 of 4 contracts: +0.47 (approximately)
        st("KX-F", "bot", "no", 1.00, 0.00, 0.05, 1.0),       # the bot's: never counted
        st("KX-G", "you", "no", 10.00, 0.00, 0.50, 8.0),      # older than 7 days
        st("KX-<script>H", "mixed", "yes", 1.0, 2.0, 0.0, 2.0)]   # mixed, no fills to split by: left out (approximately)
fills = [fl("KX-E", True, 3, 5.5), fl("KX-E", False, 1, 5.5), fl("KX-B", False, 1, 2.5), fl("KX-A", False, 2, 1.6),
         fl("KX-S", False, 1, 0.5, "sell"), fl("KX-A", True, 5, 1.2), fl("KX-OLD", False, 1, 10.0)]
acct = dict(env="prod", ts=T, ok=True, error=None, cash=8.0, portfolio_value=1.0, positions=[], fills=fills, settlements=sets, days=14)
hist = [dict(ts=T - 3 * D, env="prod", cash=9, portfolio_value=0, ok=True),
        dict(ts=T - 1.5 * D, env="prod", cash=9, portfolio_value=0, ok=True),     # the previous good reading
        dict(ts=T - 0.5 * D, env="demo", cash=999, portfolio_value=0, ok=True),   # another exchange: ignored
        dict(ts=T - 0.2 * D, env="prod", cash=None, portfolio_value=None, ok=False),   # a failed read: ignored
        dict(ts=T, env="prod", cash=8, portfolio_value=1, ok=True), "junk", None]

s = AA.manual_summary(acct, hist)
assert abs(s["net"] - (1.90 - 4.20 - 1.40 - 0.05 + 0.47)) < 1e-9 and s["net"] == -3.28, s
assert s["fills"] == 4 and s["markets"] == 5 and s["days"] == 7, s   # 4 hand fills in 7 days (bot fills and the 10-day one left out)
why = " | ".join(s["approx"])
assert "KX-D was voided" in why and "KX-E holds both" in why and "KX-<script>H" in why and "you sold contracts on KX-S" in why, why
assert "KX-F" not in why and "KX-G" not in why
x = s["since"]
assert x["prev_ts"] == T - 1.5 * D and x["net"] == 1.90 and x["fills"] == 1 and x["markets"] == 1, x   # A settled; the sell
assert AA.headline(s) == "Your own trades (not the bot): last 7 days net approximately -$3.28 (4 fills)", AA.headline(s)
# exact arithmetic: no void, no mixed, no sell -> no "approximately"
s2 = AA.manual_summary(dict(acct, fills=[fl("KX-A", False, 1, 1.5)], settlements=sets[:3]), [])
assert s2["net"] == -3.70 and s2["approx"] == [] and s2["since"] is None and s2["fills"] == 1, s2
assert AA.headline(s2) == "Your own trades (not the bot): last 7 days net -$3.70 (1 fill)"
# a "mixed" market whose bot buys are older than the snapshot (only your fills left): left out, never 100% yours (review fix)
s3 = AA.manual_summary(dict(acct, fills=[fl("KX-M", False, 2, 1.0)], settlements=[st("KX-M", "mixed", "no", 3.0, 0.0, 0.1, 1.0)]), [])
assert s3["net"] == 0 and s3["markets"] == 0 and any("KX-M" in w and "left out" in w for w in s3["approx"]), s3
# a settlement with no payout, an unreadable time, and old snapshots whose settlements only carry bot=True/False
s3 = AA.manual_summary(dict(acct, fills=[], settlements=[dict(sets[0], revenue=None), dict(sets[1], time="garbage"),
                                                          dict(ticker="KX-Z", time=iso(T - D), result="no", cost=1.0, revenue=0.0, fee=0.0, bot=False)]), None)
assert s3["net"] == -1.00 and s3["markets"] == 1 and len(s3["approx"]) == 2, s3
# nothing for the demo exchange, a damaged or missing snapshot
for bad in (None, {}, "x", dict(acct, env="demo"), dict(acct, env=None), dict(acct, ts=None)):
    assert AA.manual_summary(bad, hist) is None
assert AA.manual_summary(dict(acct, fills=None, settlements=None), None)["net"] == 0.0
print("arithmetic ok")

# the alert: only a loss MORE than the level
assert AA.alert_line(s) is None and AA.alert_line(None) is None
assert AA.alert_line(dict(s, net=-5.00)) is None and AA.alert_line(dict(s, net=-5.01))
a = AA.alert_line(s, 3.0)
assert a.startswith("MANUAL TRADES: ") and "lost approximately $3.28 net in the last 7 days (4 fills, 5 settled markets)" in a and "$3.00 alert level" in a and "Nothing was blocked" in a, a
assert P.ACCOUNT.search(a), "the line has a dollar figure, so it never goes to the AI"
assert AA.MANUAL_ALERT_USD == 5.00
# the level from logs/user_settings.json: a number from 1 to 100, else $5.00
sp = os.path.join(OUT, "user_settings.json")
def lvl(content):
    if content is None:
        if os.path.exists(sp): os.remove(sp)
    else:
        with open(sp, "w", encoding="utf-8") as f: f.write(content)
    return AA.get_manual_alert_usd(sp)
assert lvl(None) == 5.00
for c, want in (('{"manual_alert_usd": 10}', 10.0), ('{"manual_alert_usd": 1}', 1.0), ('{"manual_alert_usd": 100}', 100.0),
                ('{"manual_alert_usd": 7.5, "other": 1}', 7.5), ('{"manual_alert_usd": 0.99}', 5.0), ('{"manual_alert_usd": 100.01}', 5.0),
                ('{"manual_alert_usd": 0}', 5.0), ('{"manual_alert_usd": -10}', 5.0), ('{"manual_alert_usd": "10"}', 5.0),
                ('{"manual_alert_usd": true}', 5.0), ('{"manual_alert_usd": null}', 5.0), ('{"manual_alert_usd": NaN}', 5.0),
                ('{"manual_alert_usd": Infinity}', 5.0), ('{"other": 9}', 5.0), ('[10]', 5.0), ('{bad json', 5.0), ('', 5.0)):
    assert lvl(c) == want, (c, lvl(c))
assert AA.get_manual_alert_usd(os.path.join(OUT, "nowhere", "user_settings.json")) == 5.0
assert AA.SETTINGS_JSON == os.path.join(WORK, "logs", "user_settings.json")
print("alert level ok")

# ops/pc_report.py: the settle report adds the line and raises the toast; nothing without a loss over the level
def logdir(name, acct_, settings=None):
    d = os.path.join(OUT, name, "logs"); os.makedirs(d, exist_ok=True)
    t0 = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(T - 600))
    with open(os.path.join(d, "tasks.log"), "w", encoding="utf-8") as f:
        f.write("===== %s settle\nFRESHNESS: all current (12 checks)\n===== %s settle done (exit 0)\n" % (t0, t0))
    if acct_ is not None:
        with open(os.path.join(d, "account.json"), "w", encoding="utf-8") as f: json.dump(acct_, f)
    with open(os.path.join(d, "account_history.jsonl"), "w", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(r) for r in hist[:2]) + "\n")
    if settings is not None:
        with open(os.path.join(d, "user_settings.json"), "w", encoding="utf-8") as f: f.write(settings)
    return os.path.join(d, "tasks.log")
none_key = lambda: (None, "no key")
big = dict(acct, settlements=sets + [st("KX-L", "you", "no", 6.00, 0.0, 0.30, 0.5)])   # -3.28 - 6.30 = -9.58
calls = []
pop = lambda *a, **k: calls.append((a, k))
path, line = P.report("settle", log=logdir("loss", big), key_loader=none_key, popen=pop, now=T)
md = open(path, encoding="utf-8").read()
assert "MANUAL TRADES: your own Kalshi trades (not the bot) lost approximately $9.58 net" in md and "$5.00 alert level" in md, md
assert "1 problems" in line and "toast shown" in line and len(calls) == 1 and "MANUAL TRADES" in calls[0][1]["env"]["TB_TOAST_BODY"], (line, calls)
calls.clear()
path, line = P.report("settle", log=logdir("level20", big, '{"manual_alert_usd": 20}'), key_loader=none_key, popen=pop, now=T)
assert "MANUAL TRADES" not in open(path, encoding="utf-8").read() and "all clear" in line and not calls, line   # under the $20 level
path, line = P.report("settle", log=logdir("level500", big, '{"manual_alert_usd": 500}'), key_loader=none_key, popen=pop, now=T)
assert "MANUAL TRADES" in open(path, encoding="utf-8").read(), "an out-of-range level falls back to $5.00"
calls.clear()
for name, a_ in (("small", acct), ("none", None), ("demo", dict(big, env="demo"))):
    path, line = P.report("settle", log=logdir(name, a_), key_loader=none_key, popen=pop, now=T)
    assert "MANUAL TRADES" not in open(path, encoding="utf-8").read() and "all clear" in line and not calls, (name, line)
d = os.path.join(OUT, "broken", "logs"); p_ = logdir("broken", None)
open(os.path.join(d, "account.json"), "w").write("{not json")
path, line = P.report("settle", log=p_, key_loader=none_key, popen=pop, now=T)
assert "all clear" in line, "a damaged snapshot adds nothing and never stops the report"
# with an AI key, the line never leaves the PC: render(ai=True) shows only the neutral mention
F = dict(P.facts(P.latest(open(logdir("loss", big), encoding="utf-8").read(), "settle"), "settle", T))
F["problems"] = F["problems"] + [P.manual_problem(os.path.join(OUT, "loss", "logs"))]
sent = P.render(F, ai=True)
assert "9.58" not in sent and "MANUAL TRADES" not in sent and "A Kalshi account problem" in sent, sent
print("pc report ok")

# real_view: the panel line, escaped; the level the dashboard read is shown
table = lambda h, rows, empty="", num=(): "<table>%d</table>" % len(rows)
h = RV.account_block(acct, T + 60, table, hist, 12.0)
assert "Your own trades (not the bot): last 7 days net approximately -$3.28 (4 fills)" in h, h
assert "toast when the 7-day loss is more than $12.00" in h and "approximately +$1.90 net (1 fill)" in h, h
assert "<script>" not in h and "KX-&lt;script&gt;H" in h, "tickers are escaped"
h0 = RV.account_block(acct, T + 60, table)
assert "more than $5.00" in h0
assert "no earlier saved reading" in RV.account_block(acct, T + 60, table, [])
assert "Your own trades" not in RV.account_block(dict(acct, env="demo"), T + 60, table, hist)
evil = dict(acct, settlements=[st('"><img src=x onerror=alert(1)>', "you", "no", 1.0, 0.0, 0.0, 1.0),
                               st("<b>v</b>", "you", "void", 1.0, 1.0, 0.01, 1.0)])
h = RV.manual_block(evil, hist)
assert "<img" not in h and "<b>v</b>" not in h and "&lt;b&gt;v&lt;/b&gt;" in h, h
src = open(os.path.join(WORK, "real_view.py"), encoding="utf-8").read()
assert "get_manual_alert_usd(" not in src.split("def manual_block")[1].split("def section")[0], "real_view never opens a file"
print("real view ok")
print("account_alerts: all checks passed")
