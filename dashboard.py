"""Read-only dashboard: python dashboard.py [--no-open] [--live]  ->  dashboard.html
Opens paper.db read-only (sqlite URI mode=ro), only lists backup file names and dates (never opens or changes them),
and writes only dashboard.html. The page makes no network requests (system fonts only). It reads marks.jsonl (live prices
of open paper trades, written by marks.py) when it exists, for the account chart. --live (used by `run watch`) makes the
page reload itself every 5 minutes when opened from this PC. It also reads live.db (the Kalshi
account ledger written by live.py) read-only for one tile.
Also shows the shadow tests from shadow.py (research only, never part of the gate) when their tables exist, and the
past-data test summary from research/results/rain_backtest.json when it exists (read-only).
Python 3.8+, no dependencies.
(Rebuilt 2026-10-13 after the original project folder was lost; same read-only contract and same gate rules.)"""
import sqlite3, os, sys, html, webbrowser, json, glob
from datetime import datetime, date, timedelta, timezone
from pathlib import Path
try: import config as C
except Exception: C=None
try: from core import killed, kill_file   # the bot's own kill-switch rule (KILL, KILL.txt, any case, in the tradebot folder)
except Exception:   # core.py missing or broken: the same rule (tests/test_kill.py checks this copy), failing closed
    def kill_file():
        here=os.path.dirname(os.path.abspath(__file__))
        for d in (here,os.getcwd()):
            try: names=sorted(os.listdir(d))
            except OSError:
                if d==here: return os.path.join(here,"KILL (the tradebot folder could not be read)")
                continue
            for n in names:
                if n.lower()=="kill" or n.lower().startswith("kill."): return os.path.join(d,n)
        return None
    def killed(): return kill_file() is not None
try: import control_view as CV   # control center: strategies, selector, calibration, risk, audit (presentation only)
except Exception as ex: CV=None; print("control center unavailable:",ex)
try: from dashboard_assets import CSS, JS   # static page assets (text only)
except Exception as ex: CSS=JS=""; print("page styles unavailable (dashboard_assets.py: %s); the page is written unstyled"%ex)
try: import account_view as AV   # paper account chart, activity, statements, gains report (presentation only)
except Exception as ex: AV=None; print("account view unavailable:",ex)
try: import real_view as RV   # real-money (Kalshi) section: presentation only, from live.db rows (added 2026-11-13)
except Exception as ex: RV=None; print("real-money view unavailable:",ex)
try: import freshness as FR   # data freshness checks (read-only; added 2026-10-23)
except Exception as ex: FR=None; print("freshness checks unavailable:",ex)
# Times on the page are in the bot's zone, La Paz (UTC-4 all year), whatever zone this PC uses (2026-10-23).
try: from tbcommon.clock import BOT_TZ
except Exception: BOT_TZ=timezone(timedelta(hours=-4))
def g(k,d): return getattr(C,k,d) if C else d
BANK=g("BANKROLL",25.0); CAP=g("MAX_OPEN_PCT",0.15); DLL=g("DAILY_LOSS_LIMIT",0.10); DB=g("DB","paper.db")
EDGE=g("MIN_EDGE",0.08); BLEND=g("BLEND",0.5)
GV=os.getenv("GATE_VERSION","v3"); e=html.escape
RESTART=date(2026,10,13)    # the test restarted this day after the data loss; its first market day is the next day
OFFSITE=os.getenv("TRADEBOT_OFFSITE_BACKUPS",os.path.join(os.path.expanduser("~"),"Documents","tradebot_backups"))
DAY_START_UTC=5             # Kalshi's day starts at local standard midnight; Eastern cities are first, at 05:00 UTC

# ---------- data helpers ----------
def load(c,t,where="",args=()):
    cols=[r[1] for r in c.execute("pragma table_info(%s)"%t)]
    out=[dict(zip(cols,r)) for r in c.execute("select * from %s %s"%(t,where),args)] if cols else []
    for r in out:
        r["version"]=r.get("version") or "v1"
        r["mtype"]=r.get("market_type") or ("rain" if str(r.get("ticker","")).startswith("KXRAIN") else "temp")
    return out
def brier(rs,k): return sum(((r["result"]=="yes")-r[k])**2 for r in rs)/len(rs) if rs else None
def mean(x): return sum(x)/len(x) if x else None
# The gate's rules come from gate.py: standard library only, so the page renders even when the trading modules cannot
# be imported. strategy.py keeps an identical copy until stage 2 (tests/test_fix.py checks they agree).
try:
    import gate as _gate
    GATE_OK=True
except Exception as ex:   # gate.py missing or broken: never show a pass, and say so on the page
    _gate=None; GATE_OK=False; print("gate rules unavailable (gate.py could not be imported: %s)"%ex)
STOP=_gate.STOP_DATE if _gate else date(2026,11,11)
T975=_gate.T975 if _gate else {}
TRADE_AFTER_LOOK=bool(getattr(_gate,"TRADE_AFTER_LOOK",False)); LOOK_DEADLINE=getattr(_gate,"LOOK_DEADLINE",None)
def tcrit(days): return _gate.tcrit(days) if _gate else float("inf")
def clear(mg): return _gate.clear(mg) if _gate else False
def margin(rg):
    """The gate's 'clear margin' on dashboard rows: (mean, standard error, days), or None under 5 days."""
    return _gate.margin([(r["ticker"],r["fc"],r["mid"],r["result"]) for r in rg]) if _gate else None
def final(): return date.today()>=STOP   # the gate is judged once, on the stop date
def f3(x): return "n/a" if x is None else "%.3f"%x
def usd(x): return ("-$%.2f"%-x) if x<-0.004 else "$%.2f"%abs(x)
def plus(x): return ("+"+usd(x)) if x>0.004 else usd(x)
def pct(x): return "%.0f%%"%(x*100)
def mdate(t):
    try: return datetime.strptime(t.split("-")[1],"%y%b%d").date()
    except Exception: return None
def dstr(d): return d.strftime("%b ")+str(d.day)            # "Oct 14" (no zero padding; works on Windows)
def tstr(dt): return dt.strftime("%I:%M %p").lstrip("0")    # "10:25 PM"
def when(dt): return "%s, %s"%(dstr(dt),tstr(dt))
def loc(ts): return datetime.fromtimestamp(ts,BOT_TZ)        # bot time (UTC-4); before 2026-10-23, this PC's zone
def dstart(d): return datetime(d.year,d.month,d.day,DAY_START_UTC,tzinfo=timezone.utc)
def days_list(ds): return ", ".join(dstr(d) for d in ds)
def city(t):   # Kalshi's renamed daily-high series put a T before the city (KXHIGHTSEA): shown as SEA
    s=t.split("-")[0]
    return t.split("-")[-1] if t.startswith("KXRAIN") else (s[7:] if s.startswith("KXHIGHT") else s.replace("KXHIGH",""))+" "+t.split("-")[-1]
def won(r):
    """A settled trade won: its side came true, or, for Kalshi's scalar and void settlements (2026-11-06), it made money."""
    if r.get("result") in ("scalar","void"): return (r.get("pnl") or 0)>0
    return bool(r.get("side")) and r.get("result")==r.get("side")
def tip(s): return ' data-tip="%s"'%e(s,quote=True)
def s_(n,word): return "%d %s%s"%(n,word,"" if n==1 else "s")

# ---------- small components ----------
def table(heads,rows,empty="Nothing yet.",num=()):
    th="".join("<th%s>%s</th>"%(" class=n" if i in num else "",h) for i,h in enumerate(heads))
    if not rows: body="<tr><td colspan=%d class=empty>%s</td></tr>"%(len(heads),empty)
    else:
        body=""
        for r in rows:
            tds=""
            for i,cell in enumerate(r):
                txt,cl=cell if isinstance(cell,tuple) else (cell,"")
                k=" ".join(x for x in (("n" if i in num else ""),cl) if x)
                tds+="<td%s>%s</td>"%(' class="%s"'%k if k else "",txt)
            body+="<tr>%s</tr>"%tds
    return "<div class=scroll><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>"%(th,body)
def meter(frac,over=False):
    return '<div class=meter><i class="%s" style="width:%.1f%%"></i></div>'%("over" if over else "",max(0,min(1,frac))*100)

# ---------- sections ----------
def verdict(rg,bf,bm,rain,passed,mg,look=None):
    n=len(rg)
    if passed: return "All four gate checks pass on paper. Real money still needs your go-ahead, starting tiny."
    cut=(" (markets still unsettled on %s are left out)"%dstr(LOOK_DEADLINE)) if LOOK_DEADLINE else ""
    if final() and not look: return ("The gate's single look is pending: it is taken once every market of the test's days has settled%s,"
                                     " by the next report or scan. %s"%(cut,"Meanwhile the rain bot keeps paper-trading (your decision of Nov 6)."
                                     if TRADE_AFTER_LOOK else "Until then the rain bot opens no paper trades for new market days."))
    if look: return ("The gate's single look (%s) did not pass: no edge demonstrated. %s"%(dstr(datetime.fromtimestamp(look[0]["ts"]).date()),
                     "By your decision of Nov 6 the rain bot keeps paper-trading, and live.py copies its bets with real money once you switch"
                     " it to prod and type the unlock." if TRADE_AFTER_LOOK else "The rain bot opens no new paper trades, so live.py has nothing to copy."))
    if n==0:
        pend=sorted({d for d in (mdate(r["ticker"]) for r in rain if r.get("result") not in ("yes","no")) if d})
        if pend:
            k=sum(1 for r in rain if mdate(r["ticker"])==pend[0])
            return "No answer yet. The first %d rain markets settle on %s."%(k,dstr(pend[0]+timedelta(days=1)))
        return "No answer yet. Run the first scan in the evening, before 1:00 AM."
    sc="(%s vs %s, lower is better)"%(f3(bf),f3(bm))
    lead="The forecast leads" if bf<bm else "The market leads"
    if n<100: return "Too early to tell. %s after %d of 100 markets %s."%(lead,n,sc)
    if clear(mg): return ("The forecast beat the market by a clear margin over %d markets %s."%(n,sc)) if final() else ("So far the forecast leads by more than the noise over %d markets %s. The gate is judged once, on %s."%(n,sc,dstr(STOP)))
    if bf<bm: return "The forecast leads over %d markets %s, but not yet by more than the day-to-day noise."%(n,sc)
    return "So far the market's prices score better than the forecast over %d markets %s."%(n,sc)
def gate_chips(rg,bf,bm,sg,pnl,left,mg):
    def pace(n,target,unit):
        if n>=target or left<=0: return ""
        k=max(1,int(round((target-n)/float(left)))); return "<small>About %d %s a day to pass by %s</small>"%(k,unit if k!=1 else unit[:-1],dstr(STOP))
    items=[("Resolved rain markets","%d <small>of 100</small>"%len(rg),len(rg)>=100,meter(len(rg)/100.0)+pace(len(rg),100,"markets")),
           ("Forecast beats market",("%s <small>vs %s</small>"%(f3(bf),f3(bm))) if bf is not None else "<small>no results yet</small>",clear(mg) and final(),mtext(rg,mg)),
           ("Settled rain trades","%d <small>of 50</small>"%len(sg),len(sg)>=50,meter(len(sg)/50.0)+pace(len(sg),50,"trades")),
           ("Net paper P&amp;L",plus(pnl),pnl>0 and len(sg)>0,"<small>Rain trades, after fees</small>")]
    out="".join('<li class="%s"><span class=ic aria-hidden=true>%s</span><span class=gl>%s</span><b class=gv>%s</b>%s<span class=sr>%s</span></li>'
                %("ok" if ok else "wait","✓" if ok else "○",lab,val,extra,"passes" if ok else "not yet") for lab,val,ok,extra in items)
    return '<ul class=gate>%s</ul>'%out, sum(1 for x in items if x[2])
def mtext(rg,mg):
    if mg is None: return "<small>Brier score, lower is better. Needs a clear margin over 5+ market days (%d so far), judged once on %s.</small>"%(len({r["ticker"].split("-")[1] for r in rg}),dstr(STOP))
    if mg[0]>=0: return "<small>Market ahead by %.3f a market over %d days. Judged once on %s.</small>"%(mg[0],mg[2],dstr(STOP))
    return "<small>Lead %.3f a market; clear above %.3f (%.2f standard errors, %d days). Judged once on %s.</small>"%(-mg[0],tcrit(mg[2])*mg[1],tcrit(mg[2]),mg[2],dstr(STOP))
def day_pnl(tr):
    """{market day: [net P&L of its settled paper trades after fees, won, lost, still open]} for the main bot's paper
    trades, all of them, as in the paper account (added 2026-11-06 at the user's request: the calendar shows each day's
    result). Won and lost use the page's own rule, won(r) (the result is the side bought)."""
    out={}
    for r in tr:
        d=mdate(r.get("ticker") or "")
        if not d: continue
        x=out.setdefault(d,[0.0,0,0,0])
        if r.get("status")=="settled" and r.get("pnl") is not None:
            x[0]+=r["pnl"]; x[1 if won(r) else 2]+=1
        elif r.get("status")=="open": x[3]+=1
    return out
def day_amt(x):
    """A day's result for its calendar cell: (text, class, words for its tip)."""
    if not x or not (x[1] or x[2] or x[3]): return "","",""
    pl,nw,nl,opn=x
    words=[]
    if nw or nl: words.append("paper bets %s after fees (%d won, %d lost)"%(plus(pl).replace("-","\u2212"),nw,nl))
    if opn: words.append("%s still open"%s_(opn,"bet"))
    if not (nw or nl): return "open","",". ".join(words)
    return plus(pl).replace("-","\u2212"),sgn(pl),". ".join(words)
def calendar(rain,nd,tr=()):
    days=[RESTART+timedelta(days=i) for i in range(1,(STOP-RESTART).days)]   # market days that can settle by the stop date
    money=day_pnl(tr)
    by={}
    for r in rain: by.setdefault(mdate(r["ticker"]),[]).append(r)
    now=datetime.now(timezone.utc); cells=""
    for d in days:
        rs=by.get(d,[]); nres=sum(r.get("result") in ("yes","no") for r in rs)
        if rs and nres==len(rs): st,t="settled","%s: %s, all settled"%(dstr(d),s_(len(rs),"market"))
        elif rs: st,t="logged","%s: %s logged, %d settled"%(dstr(d),s_(len(rs),"market"),nres)
        elif dstart(d)<=now: st,t="missed","%s: no scan before the day started"%dstr(d)
        else: st,t="upcoming","%s: upcoming"%dstr(d)
        nx=" next" if d==nd else ""
        amt,cls,words=day_amt(money.get(d))
        t+=(". "+words[0].upper()+words[1:]) if words else ""
        cells+='<li class="%s%s" tabindex=0%s><i></i><span>%d</span><b class="amt %s">%s</b></li>'%(
            st,nx,tip(t+(". Next scan is for this day." if nx else "")),d.day,cls,e(amt))
    today=date.today(); dn=max(1,min((today-RESTART).days+1,(STOP-RESTART).days+1))
    legend=('<p class=calkey><span><i class=settled></i>Settled</span><span><i class=logged></i>Waiting for results</span>'
            '<span><i class=missed></i>Missed scan</span><span><i class=upcoming></i>Upcoming</span><span><i class="upcoming next"></i>Next scan</span>'
            '<span>Under each day: its paper bets&#8217; result after fees</span></p>')
    head='<div class=calhead><b>Day %d of %d</b><span>%s market days can settle before the %s stop date. %s left.</span></div>'%(
        dn,(STOP-RESTART).days+1,len(days),dstr(STOP),s_(max((STOP-today).days,0),"day"))
    return '<div class=cal>%s<ol class=days style="--n:%d">%s</ol>%s</div>'%(head,min(len(days),15),cells,legend)   # up to 15 a row (7 on narrow screens)
def plan(obs):
    now=datetime.now(timezone.utc); today=date.today()
    nd=now.date() if now<dstart(now.date()) else now.date()+timedelta(days=1)   # next market day that has not begun
    ds=[d for d in (mdate(r["ticker"]) for r in obs) if d]
    if ds and max(ds)>=nd: nd=max(ds)+timedelta(days=1)                          # already scanned: the next one is the day after
    pend=sorted({d for d in (mdate(r["ticker"]) for r in obs if r.get("result") not in ("yes","no")) if d})
    due=[d for d in pend if d<today]; later=[d for d in pend if d>=today]; rows=[]
    if due: rows.append(("Settle %s markets"%days_list(due),"Results should be in now",".\\run settle",True))
    if later: rows.append(("Settle %s markets"%days_list(later),"On the afternoon of %s"%dstr(max(later)+timedelta(days=1)),".\\run settle",False))
    rows.append(("Scan for %s markets"%dstr(nd),"In the evening, before %s"%when(dstart(nd).astimezone().replace(tzinfo=None)),".\\run scan",False))
    return nd,rows
def newest(path):
    try: fs=[f.stat().st_mtime for f in os.scandir(path) if f.is_file() and f.name.lower().endswith(".db")]
    except OSError: return None,0
    return (max(fs) if fs else None),len(fs)
def backups():
    dbm=os.path.getmtime(DB) if os.path.exists(DB) else 0; parts=[]; missing=stale=False; newest_all=0
    for label,path in (("backups","backups"),(os.path.join(*Path(OFFSITE).parts[-2:]),OFFSITE)):
        m,n=newest(path)
        if not m: parts.append("none in %s"%e(label)); missing=True; continue
        parts.append("%d in %s"%(n,e(label))); newest_all=max(newest_all,m)
        if m<dbm-5: stale=True
    detail=", ".join(parts)+(". Newest %s."%when(loc(newest_all)) if newest_all else ".")
    if missing: return "warn","Missing",detail+" Back up paper.db, including the off-folder copy, before the next scan."
    if stale: return "warn","Behind",detail+" paper.db has changed since then."
    return "ok","Up to date",detail
def rules_tile(rw,ra):
    """Settlement-rules watch from shadow.py: has a market's station or wording changed?"""
    if not rw: return '<div><dt>Market rules</dt><dd>Not checked yet</dd><p>Checked at each evening scan: the station each market settles on, and its wording.</p></div>'
    last=max(r.get("last_seen") or 0 for r in rw); wk=datetime.now().timestamp()-7*86400
    rec=[r for r in ra if (r.get("ts") or 0)>=wk]
    if rec:
        notes="; ".join(sorted({"%s %s: %s"%(r["series"],(r["key"] or "").replace("station:","").replace("wording:","wording "),r["note"]) for r in rec}))
        return '<div><dt>Market rules</dt><dd class=warn><span class=ic aria-hidden=true>!</span>Changed</dd><p>%s. Check before trusting those markets.</p></div>'%e(notes)
    return '<div><dt>Market rules</dt><dd class=ok><span class=ic aria-hidden=true>✓</span>Unchanged</dd><p>Stations and wording match what the bot assumes. Checked %s.</p></div>'%when(loc(last))
def backtest_panel(v4p=()):
    """Summary of research/backtest.py (past Kalshi rain markets). Empty string until it has run."""
    try: r=json.load(open(os.path.join("research","results","rain_backtest.json"),encoding="utf-8"))
    except (OSError,ValueError): return ""
    h=r["holdout"]; vm=r["vs_market"]; b=r["brier"]; tk=r["trading"]["taker"]; mk=r["trading"]["maker"]; cm=vm["C"]
    acc=("The airport forecast scored clearly better than Kalshi&#8217;s prices" if cm["clear"] else
         "The airport forecast scored slightly better than Kalshi&#8217;s prices, but within the day-to-day noise" if cm["mean"]<0 else
         "Kalshi&#8217;s prices were as accurate as the airport forecast")
    if r["verdict"].startswith("edge"): say="On past data the airport forecast beat Kalshi&#8217;s prices by a clear margin and paper trading made money after fees. That is evidence, not proof: it still has to hold up live."
    else:
        say=acc+", so by the rules set in advance no edge is demonstrated."
        if mk.get("clear") or tk.get("clear"): say+=" One lead: %s on the bot&#8217;s blend made money on past markets. It was the best of several looks, so after allowing for that it is at best a 3&ndash;6&cent; edge, and paper fills flatter it. It is being re-tested on new markets before anyone trusts it."%("limit orders" if mk.get("clear") else "paying the ask")
        else: say+=" Paper trading on it would not have made money reliably."
    pc=lambda v:(fpts(100*v["per_contract"])+"&cent;") if v.get("n") else "\u2013"
    tiles=statrow([("Markets tested","{:,}".format(h["markets"]),"%d market days, %s to %s"%(h["days"],dstr(datetime.strptime(h["first"],"%Y-%m-%d")),dstr(datetime.strptime(h["last"],"%Y-%m-%d"))),""),
                   ("Airport forecast","%.3f"%b["C"],"Brier score; market %.3f"%b["M"],"pos" if cm["clear"] else ""),
                   ("Paying the ask",pc(tk),("a contract over %d trades; %s"%(tk["n"],"clear of the noise" if tk.get("clear") else "within the noise")) if tk.get("n") else "no trades",sgn(tk.get("per_contract") or 0) if tk.get("clear") else ""),
                   ("Limit orders",pc(mk),("a contract over %d fills of %d tried; %s"%(mk["n"],mk.get("attempts",0),"clear of the noise" if mk.get("clear") else "within the noise")) if mk.get("n") else "%d tried, none filled"%mk.get("attempts",0),sgn(mk.get("per_contract") or 0) if mk.get("clear") else "")])
    rows=[[lab,"%.4f"%b[k],"<span%s>%s</span>"%(tip("Lead %+.4f per market; noise (2 standard errors over %d days) %.4f"%(-vm[k]["mean"],vm[k]["days"],2*vm[k]["se"])),("%+.4f"%(-vm[k]["mean"])).replace("-","\u2212")),
           ('<span class="tag %s">%s</span>'%(("won","Yes") if vm[k]["clear"] else ("excluded","No")),"")]
          for k,lab in (("R","Airport, raw"),("C","Airport, calibrated"),("B","Bot&#8217;s blend"))]
    rows.insert(0,["Market price","%.4f"%b["M"],"",""])
    fw=[]
    for kind,lab in (("maker","Limit orders, live"),("taker","Paying the ask, live")):
        ks=[x for x in v4p if x.get("kind")==kind]; done=[x for x in ks if x.get("filled") and x.get("pnl") is not None]
        days=len({mdate(x["ticker"]) for x in done})
        if done: fw.append((lab,fpts(100*mean([x["pnl"] for x in done]))+"&cent;","a contract over %s%s, %s"%(s_(len(done),"fill" if kind=="maker" else "trade"),(" of %d orders"%len(ks)) if kind=="maker" else "",s_(days,"market day")),sgn(mean([x["pnl"] for x in done]))))
        else: fw.append((lab,"\u2013","%s so far; results start after the Oct 15 markets settle"%s_(len(ks),"order" if kind=="maker" else "signal"),""))
    fwd=('<h3 class=fwh>Forward test on new markets <span>same rules; dropped at 60 market days if not ahead, verdict at 110</span></h3>'+statrow(fw))
    return ('<section class="panel bt"><h2>Past-data test <span>research only, never part of the gate</span></h2><p class=lead>%s</p>%s%s'
            '<p class=note>Kalshi&#8217;s own prices at 8:55 PM the evening before each market day, against the airport forecast that was available then. '
            'The calibration was fitted on July 2025 to June 2026 only, and these markets were scored once, by a plan written before any data was fetched '
            '(research/PLAN.md). It tests the next-version candidate, not the bot&#8217;s current model. Cities share weather, so the real sample is the %d days, '
            'not the market count. Lead = how much lower the forecast&#8217;s Brier score is than the market&#8217;s, per market; clear = at least twice the day-to-day noise.</p>%s</section>')%(
            say,tiles+table(["Forecast","Brier","Lead","Clear?"],rows,num=(1,2)),fwd,h["days"],plan2_block())
def live_db_path():
    return os.getenv("LIVE_DB") or os.path.join(os.path.dirname(os.path.abspath(DB)),"live.db")   # next to paper.db; an empty LIVE_DB counts as unset, as in live.py
def read_live():
    """live.db's orders and events as dicts, read-only (for real_view). ([], []) when there is no ledger."""
    p=live_db_path()
    if not os.path.exists(p): return [],[]
    c=sqlite3.connect(Path(p).resolve().as_uri()+"?mode=ro",uri=True)
    try:
        c.row_factory=sqlite3.Row
        return [dict(r) for r in c.execute("select * from orders")],[dict(r) for r in c.execute("select id,ts,env,kind,detail from events")]
    finally: c.close()
def read_account():
    """live.py's account snapshot (logs/account.json: Kalshi's own balance, positions, fills, settlements), or None."""
    p=os.path.join(os.path.dirname(os.path.abspath(__file__)),"logs","account.json")
    try:
        with open(p,encoding="utf-8") as f: return json.load(f)
    except (OSError,ValueError): return None
def read_account_history(most_bytes=4*1024*1024,folder=None):
    """live.py's account readings (logs/account_history.jsonl: one {ts,env,cash,portfolio_value,ok} line per snapshot),
    read from the end: at most `most_bytes`, the first partial line dropped; the rolled-over account_history.1.jsonl is
    read too when the current file is shorter than that. Damaged lines are skipped; missing files give []."""
    d=folder or os.path.join(os.path.dirname(os.path.abspath(__file__)),"logs"); out=[]; left=most_bytes
    for name in ("account_history.jsonl","account_history.1.jsonl"):
        if left<=0: break
        try:
            with open(os.path.join(d,name),"rb") as f:
                f.seek(0,2); n=f.tell(); f.seek(max(0,n-left)); raw=f.read()
        except OSError: continue
        left-=len(raw); lines=raw.splitlines()
        if n>len(raw) and lines: lines=lines[1:]   # started mid-line
        rows=[]
        for l in lines:
            try:
                r=json.loads(l)
                if isinstance(r,dict): rows.append(r)
            except ValueError: pass
        out=rows+out   # the older file's lines go first
    return out
def real_section(D,tr,now):
    """The real-money panel (real_view.py) from read_db()'s live.db rows, or "" when there is no prod activity; an
    unreadable ledger shows a line."""
    if not RV: return ""
    try:
        if D.get("live_error"): raise RuntimeError(D["live_error"])
        orders,events=D.get("live_orders") or [],D.get("live_events") or []
        acct=read_account()
        prod_snap=isinstance(acct,dict) and acct.get("env")=="prod" and acct.get("cash") is not None
        if not prod_snap and not any(o.get("env")=="prod" for o in orders) and not any(v.get("env")=="prod" and v.get("kind")!="setup" for v in events): return ""
        try:
            import account_alerts; lvl=account_alerts.get_manual_alert_usd()   # logs/user_settings.json, else $5.00
        except Exception: lvl=None
        return RV.section(orders,events,tr,now,killed(),STOP,table,acct,read_account_history(),lvl)
    except Exception as ex:
        print("real-money view failed:",ex)
        return '<section class=panel><h2>Real money on Kalshi</h2><p class=neg>The real-money ledger could not be read (%s). <code>.\\run live status</code> shows the account.</p></section>'%e(str(ex))
REPO_URL="https://github.com/cenacllc-beep/tradebot"
def settings_section():
    """Settings panel (added 2026-12-28 after the user's "Don't see a settings option in the dashboard to update api keys").
    Presentation only: this page is a static file anyone holding it could read, so it never takes a key itself. It says what
    the private settings page (settings.py: 127.0.0.1 only, one-time address) holds and how to open it. Placed at the end of
    the page with the backup AI panel, so no panel above it moves (test_ui.py); the header links here."""
    return ('<div class=panel id=settings role=region aria-labelledby=settings-h><h2 id=settings-h>Settings <span>API keys and switches</span></h2>'
      '<p class=note><b>To open the settings page:</b> in the tradebot folder, double-click <code>Settings.cmd</code> '
      '(or run <code>.\\run settings</code> in PowerShell there). It opens a private page in your browser that only this PC can reach, '
      'at a one-time address. Keys are never typed into this dashboard: it is a plain file that anyone holding it could read.</p>'
      '<ul class=note>'
      '<li><b>Kalshi key for the Oracle server:</b> sends your Kalshi private key over SSH straight into a protected file on the server '
      '(never saved on this PC, never shown again). First log in to the server once in a terminal and answer yes to its fingerprint.</li>'
      '<li><b>NVIDIA API key</b> for the backup AI: saved straight to GitHub&#8217;s encrypted secrets (needs GitHub&#8217;s <code>gh</code> tool).</li>'
      '<li><b>Alert level</b> for trades you place yourself on Kalshi (default $5 lost in 7 days).</li>'
      '<li><b>Stop all trading now</b> (the kill switch; letting the bot trade again stays the typed <code>.\\run unkill</code>).</li></ul>'
      '<p class=note>The Kalshi key for this PC is set with <code>.\\run live setup</code>. Switching real money on '
      '(<code>live use prod</code>, <code>live unlock</code>), the real-money cap and the loss stops are deliberately not on any page.</p></div>')
def backup_ai_section():
    """Backup AI (NVIDIA, on GitHub; CLAUDE.md section 3, 2026-11-26): links only. The key is never typed into this page:
    it is a static file that anyone holding it could read, so the button opens GitHub's own secret form, which stores the
    key encrypted where only the GitHub jobs can use it. Presentation only; no network, no file read.
    Shown last on the page, as a div (not a section), so it moves no other panel and adds no menu link."""
    sec=REPO_URL+"/settings/secrets/actions/new"
    return ('<div class=panel id=backupai role=region aria-labelledby=backupai-h><h2 id=backupai-h>Backup AI <span>NVIDIA, runs on GitHub when Claude is not available</span></h2>'
      '<p class=note>The research and detection jobs (PLAN19, PLAN20, the 15-minute logger, the trial scan and settle) run on GitHub and on this PC '
      'without Claude. The backup AI watches them every 3 hours, emails you through a GitHub issue when something fails or goes stale, '
      're-runs a failed research job once and, after 24 hours without Claude, proposes fixes as pull requests for review. '
      'It never places orders, never touches live.py, your Kalshi key, limits, locks or rules.</p>'
      '<p class=note><b>Settings: add or change the NVIDIA API key.</b> In the tradebot folder run <code>.\\run settings</code>: '
      'a settings page opens with a key box and saves the key straight to GitHub&#8217;s encrypted secrets; it is kept on this PC '
      '(encrypted) only if you tick that box, and never shown again. First time only: install GitHub&#8217;s tool with <code>winget install --id GitHub.cli</code>, then sign in with '
      '<code>gh auth login</code>. Or use <a href="%s" target=_blank rel=noopener>GitHub&#8217;s own secret form</a> '
      '(name <code>NVIDIA_API_KEY</code>). Never paste the key into this page, a chat or a file.</p>'
      '<p class=note><b>Other switches on the same settings page:</b> the alert level for trades you place yourself (default $5 lost in 7 days), '
      'and a <b>Stop all trading now</b> button (the kill switch; letting the bot trade again stays the typed <code>.\\run unkill</code>). '
      'The 9:25 PM Claude evening report is switched in Claude&#8217;s scheduled tasks. The real-money cap and the loss stops are '
      'deliberately not on any page.</p>'
      '<p class=note><a href="%s/actions/workflows/backup-ai.yml" target=_blank rel=noopener>Backup AI runs</a> &middot; '
      '<a href="%s/blob/main/ops/status/status.md" target=_blank rel=noopener>latest status report</a> &middot; '
      '<a href="%s/issues?q=label%%3Abackup-ai" target=_blank rel=noopener>alerts</a></p></div>')%(sec,REPO_URL,REPO_URL,REPO_URL)
def attribution_section():
    """Win/loss attribution (attribution.py's research/results/attribution.json, read-only; added 2026-11-26): per bet source the
    profit split into claimed edge, the market's view, luck and costs, and the Brier scores. Presentation only; descriptive.
    Shown only once the report exists; an unreadable file shows one line."""
    p=os.path.join(os.environ.get("TRADEBOT_RESULTS") or os.path.join(os.path.dirname(os.path.abspath(__file__)),"research","results"),"attribution.json")
    if not os.path.exists(p): return ""
    head='<section class="panel" id=attribution><h2>Win/loss attribution <span>every settled bet: skill, luck or cost? descriptive only</span></h2>'
    try:
        with open(p,encoding="utf-8") as fh: A=json.load(fh)
        S=A.get("sources") or {}; lab=A.get("labels") or {}; mlab=A.get("model_labels") or {}; rows=[]; words=[]
        for k in ("paper_v3","shadow_maker","v4_taker","v4_maker","live15","live20"):
            a=S.get(k) or {}
            if not a.get("bets"): continue
            sp=a["split"]; cm=((a.get("calibration") or {}).get("model") or {}).get("parts") or {}; ck=((a.get("calibration") or {}).get("market") or {}).get("parts") or {}
            z=sp.get("luck_z")
            who=str(a.get("model_label") or mlab.get(k) or "model")
            rows.append(["%s<br><small>bets on: %s</small>"%(e(str(lab.get(k,k))),e(who)),str(a["bets"]),str(a["days"]),(plus(sp["pnl"]),"pos" if sp["pnl"]>0.004 else ("neg" if sp["pnl"]<-0.004 else "")),
                         plus(sp["claimed_edge"]),plus(sp["spread_vs_market"]),"%s%s"%(plus(sp["luck"]),"" if z is None else " (%+.1f SE)"%z),
                         usd(sp["fees"]+sp["execution"]),"%.3f / %.3f"%(cm.get("brier") or 0,ck.get("brier") or 0) if cm and ck else "–"])
            words.append("<li><b>%s.</b> %s</li>"%(e(str(lab.get(k,k))),e(str(a.get("verdict") or ""))))
        when_=e(str(A.get("generated") or ""))
        ac=A.get("account") if isinstance(A.get("account"),dict) else None; acct=""
        if ac and isinstance(ac.get("groups"),dict):
            acct='<p class=note>Kalshi account (%s exchange, last %s days, descriptive): %s. Trades outside the bot are not in the rows above.</p>'%(
                e(str(ac.get("env") or "unknown")),e(str(ac.get("days") or "?")),
                "; ".join("%s %d fills, %d settlements"%(e(str(w)),int(g.get("fills") or 0),int(g.get("settlements") or 0)) for w,g in ac["groups"].items() if isinstance(g,dict)))
        return (head+'<p class=note>For each source of settled bets: the edge the model claimed (for the weather ledgers the model is the blend (50/50 model+market), not the raw forecast), what the same bets were worth at the market&#8217;s own chances '
          '(the spread paid), luck (outcomes against the market&#8217;s chances, in standard errors) and fees. A loss within about 2 standard errors of luck is what chance alone gives. '
          'Report of %s; full detail, calibration tables and rolling 14-day windows in <code>research\\results\\attribution.md</code> (<code>.\\run attribution</code>). '
          'It changes no rule.</p>%s%s%s</section>')%(when_,
          table(["Source","Bets","Days","Net","Edge claimed","Worth at market chances","Luck, SE (not clustered)","Fees and execution","Brier model / market"],rows,"No settled bets found yet.",num=(1,2,3,4,5,6,7,8)),
          ("<details><summary>In words</summary><ul>%s</ul></details>"%"".join(words)) if words else "",acct)
    except Exception as ex:
        return head+'<p class=note>The attribution report could not be read (%s).</p></section>'%e(str(ex))
def plan25_section():
    """PLAN25's running paper numbers (research/plan25.py's research/results/plan25_status.json, read-only; added 2026-12-09 at the
    user's request to monitor his strategy). Descriptive only: the verdict comes once, at the plan's looks. Shown once the file exists."""
    p=os.path.join(os.environ.get("TRADEBOT_RESULTS") or os.path.join(os.path.dirname(os.path.abspath(__file__)),"research","results"),"plan25_status.json")
    if not os.path.exists(p): return ""
    head='<section class="panel" id=plan25><h2>Your strategy test (PLAN25) <span>$1 paper bets on new markets; descriptive until its looks</span></h2>'
    try:
        with open(p,encoding="utf-8") as fh: S=json.load(fh)
        A=S.get("arms") or {}; names={"A":"The bot as it is","B":"Flip the bot&#8217;s bets under 25&#162; (your strategy)","C":"Strong favorites 85&#8211;97&#162;"}
        rows=[]
        for k in ("A","B","C"):
            a=A.get(k) or {}; tot=float(a.get("total") or 0)
            rows.append([names[k],str(int(a.get("bets") or 0)),str(int(a.get("won") or 0)),(plus(tot),"pos" if tot>0.004 else ("neg" if tot<-0.004 else ""))])
        nxt=S.get("next_look"); bad=S.get("code_changed") or []
        try: age=(datetime.now(timezone.utc)-datetime.fromisoformat(str(S.get("updated")))).total_seconds()
        except (TypeError,ValueError): age=None
        stale=' <b>Not updated for over 2 days: the settle job may not have run.</b>' if (age is None or age>2*86400) else ""
        return (head+'<p class=note>%d market days counted since Dec 10 (updated %s). %s Paper money only: nothing here places a bet. Early numbers are noise; '
          'only the looks at 40 and 100 market days give a verdict (research/PLAN25.md).%s%s</p>%s</section>')%(
          int(S.get("market_days") or 0),e(str(S.get("updated") or "?")[:16].replace("T"," "))+" UTC",
          ("Next look at %d market days."%int(nxt)) if nxt else "The final look is stored.",
          (' <b>Code changed: %s; the looks wait.</b>'%e(", ".join(map(str,bad)))) if bad else "",stale,
          table(["Strategy","Bets","Won","Net"],rows,"No settled bets yet.",num=(1,2,3)))
    except Exception as ex:
        return head+'<p class=note>The PLAN25 status could not be read (%s).</p></section>'%e(str(ex))
def live15_section(now=None):
    """PLAN15F's live paper bets on the 15-minute BTC/ETH markets (research/live15.py's own ledger, read-only;
    descriptive). Before the job's first run, a short "not started yet" note; an unreadable ledger shows a line."""
    p=os.environ.get("LIVE15_DB") or os.path.join(os.path.dirname(os.path.abspath(__file__)),"research","data","live15.db")
    if not os.path.exists(p) and os.environ.get("GITHUB_ACTIONS"): return ""   # the cloud copy has no PC job
    if not os.path.exists(p):   # not started yet: say how to start it (installing a Windows task is the user's step)
        return ('<section class=panel id=live15><h2>15-minute paper bets (live) <span>research only, PLAN15F</span></h2>'
          '<p class=note><b>Not started yet.</b> No paper bet has been made: the job that makes them is not installed or has not run. '
          'To start it, double-click <code>tasks\\install_live15.cmd</code> in the tradebot folder once (it should print a line starting with OK). '
          'From then on the PC makes paper bets on Kalshi&#8217;s 15-minute Bitcoin and Ethereum markets every 15 minutes while you are signed in, '
          'and this panel shows them at the next hourly dashboard refresh. No real orders are ever placed.</p></section>')
    try:
        rp=os.path.join(os.path.dirname(os.path.abspath(__file__)),"research")
        if rp not in sys.path: sys.path.insert(0,rp)
        import live15 as L15
        c=sqlite3.connect(Path(p).resolve().as_uri()+"?mode=ro",uri=True)
        try: bets=L15.rows(c)
        finally: c.close()
        s=L15.stats(bets)
        last=max((b["ts"] for b in bets),default=None)
        def grp(f):
            out=[]
            for key in sorted({f(b) for b in bets}):
                g=L15.stats([b for b in bets if f(b)==key])
                out.append([e(str(key)),str(g["filled"]),str(g["settled"]),str(g["won"]),"%+.2f"%g["net"]])
            return out
        se=(" (&#177; %.1fc over %d UTC days)"%(100*s["day_se"],s["days"])) if s["day_se"] is not None else ""
        per=("%+.1fc a bet%s"%(100*s["per_bet"],se)) if s["per_bet"] is not None else "none settled yet"
        rec=[b for b in bets if b["status"] in ("open","settled")][-10:][::-1]
        recent=[[when(datetime.fromtimestamp(b["ts"],BOT_TZ)),e(b["asset"]),"min %d"%b["k"],e(b["side"] or ""),"%.0fc"%(100*b["price"]),
                 "%.0f%%"%(100*b["p_up"]) if b["p_up"] is not None else "",e(b["result"] or "open"),("%+.2f"%b["pnl"]) if b["pnl"] is not None else ""] for b in rec]
        return ('<section class=panel id=live15><h2>15-minute paper bets (live) <span>research only, PLAN15F</span></h2>'
          '<p class=note>Paper bets on Kalshi&#8217;s 15-minute Bitcoin and Ethereum up-or-down markets, made by the PC every 15 minutes with PLAN15&#8217;s frozen model: one contract at the live ask when the model is 4+ points above it, at minutes 2, 5 and 10. No real orders are ever placed. Last decision: %s.</p>'
          '<dl class=rtiles><div><dt>Paper bets</dt><dd>%d</dd><p>%d open, %d settled, %d won</p></div>'
          '<div><dt>Net after fees</dt><dd>%+.2f</dd><p>%s; fees on settled bets %.2f</p></div>'
          '<div><dt>Decisions</dt><dd>%d</dd><p>%d no signal, %d no fill, %d missed</p></div></dl>'
          '<h3>By asset</h3>%s<h3>By decision minute</h3>%s<h3>Latest paper bets</h3>%s'
          '<p class=fine>Descriptive only: a few days of 15-minute bets are noise, and the fee needs about 52%% wins at 50c just to break even. These bets cannot change PLAN15&#8217;s single score (after Dec 31); if that shows no edge, they stop.</p></section>')%(
          when(datetime.fromtimestamp(last,BOT_TZ)) if last else "none yet",s["filled"],s["open"],s["settled"],s["won"],s["net"],per,s["fees"],
          s["decisions"],s["no_signal"],s["no_fill"],s["missed"],
          table(["Asset","Bets","Settled","Won","Net $"],grp(lambda b:b["asset"])) if bets else "",
          table(["Minute","Bets","Settled","Won","Net $"],grp(lambda b:b["k"])) if bets else "",
          table(["Time","Asset","Minute","Side","Price","Model up","Result","P&amp;L $"],recent) if recent else "<p>No paper bet yet.</p>")
    except Exception as ex:
        print("15-minute paper view failed:",ex)
        return '<section class=panel id=live15><h2>15-minute paper bets (live)</h2><p class=neg>Its ledger could not be read (%s). <code>python research\\live15.py report</code> prints it.</p></section>'%e(str(ex))
def live_tile():
    """Kalshi account tile (live.py's ledger, live.db), read-only. Added 2026-10-14 with live.py."""
    p=live_db_path()
    lock=("Real money locked until %s, then your call (<code>.\\run live unlock</code>)."%dstr(STOP)) if date.today()<STOP else "Real money stays locked until you run <code>.\\run live unlock</code>."
    if not os.path.exists(p):
        return '<div><dt>Kalshi account</dt><dd>Not connected</dd><p>Paper only so far. Demo account first (fake money): <code>.\\run live setup</code>. %s</p></div>'%lock
    try:
        c=sqlite3.connect(Path(p).resolve().as_uri()+"?mode=ro",uri=True)
        rows=c.execute("select env,status,fill_count,cost,fees,pnl,settled_ts,result from orders").fetchall()
        ev=c.execute("select env,kind from events where kind in ('unlock','lock') and env='prod' order by id desc limit 1").fetchone()
        nsetup=c.execute("select count(*) from events where kind='setup'").fetchone()[0]; c.close()
    except Exception as ex: return '<div><dt>Kalshi account</dt><dd class=neg>Unreadable</dd><p>%s</p></div>'%e(str(ex))
    if not rows and not nsetup:
        return '<div><dt>Kalshi account</dt><dd>Not connected</dd><p>Paper only so far. Demo account first (fake money): <code>.\\run live setup</code>. %s</p></div>'%lock
    out=[]
    for env,lab in (("prod","Real"),("demo","Demo")):
        r=[x for x in rows if x[0]==env and x[1] not in ("skipped","rejected","not placed")]
        if not r: continue
        net=sum(x[5] or 0 for x in r if x[6]); opn=sum((x[3] or 0)+(x[4] or 0) for x in r if (x[2] or 0)>0 and x[7] is None)
        out.append((lab,"%s: %s, %d contracts, open %s, settled %s"%(lab,s_(len(r),"order"),sum(x[2] or 0 for x in r),usd(opn),plus(net)),net))
    unl=ev is not None and ev[1]=="unlock" and date.today()>=STOP
    head=("%s <small>settled, %s</small>"%(plus(out[0][2]),"real money" if out[0][0]=="Real" else "demo, fake money")) if out else "Connected"
    detail=" ".join(x[1]+"." for x in out) or "No orders yet."
    return '<div><dt>Kalshi account</dt><dd class="%s">%s</dd><p>%s %s Favorites: up to half of the weather money a night, at most what the account holds (since Jan 2); copies of paper bets at most $10.</p></div>'%(
        "neg" if out and out[0][2]<-0.004 else ("pos" if out and out[0][2]>0.004 else ""),head,e(detail),
        ("Real money is unlocked, but the kill switch halts all orders." if killed() else
         "<b class=neg>Real money is unlocked.</b> Orders go out while the exchange is set to prod (<code>.\\run live status</code> shows it). Stop: <code>.\\run live lock</code>.") if unl else lock)
def plan2_block():
    """Summary of research/backtest2.py (temperature, overnight drift, later scan). Empty until it has run."""
    try: r=json.load(open(os.path.join("research","results","plan2.json"),encoding="utf-8"))
    except (OSError,ValueError): return ""
    A=r["A_temperature"]; tk=A["trading"]["taker"]; mk=A["trading"]["maker"]; B=r["B_drift"]; Cl=r["C_later"]
    pc=lambda v:(fpts(100*v["per_contract"])+"&cent;") if v.get("n") else "\u2013"
    lead=("Nothing in these three tests beat the market." if not r["clear_results"] else
          "Clear on past data, so only re-tested forward: %s."%e(", ".join(r["clear_results"])))
    def later_txt(k):
        v=Cl[k]
        return ("%s: %s a market day (2 SE %.1f&cent;)"%(k,fpts(100*v["diff_day_mean"])+"&cent;",200*v["diff_day_se"])) if "diff_day_mean" in v else "%s: not enough data"%k
    tiles=statrow([("Temperature markets","%.3f"%A["brier"]["F"],"Brier of the weather-service model; market %.3f (lower wins). %s markets, %d days"%(A["brier"]["M"],"{:,}".format(A["markets"]),A["days"]),""),
                   ("Temperature trades",pc(tk),"a contract paying the ask over {:,} trades; limit orders {}".format(tk.get("n",0),pc(mk)),""),
                   ("Overnight drift",pc(B["rain"]["taker"]),"a contract on rain (buy at 8:55 PM, sell at midnight); temperature %s"%pc(B["temperature"]["taker"]),""),
                   ("Scanning later","No better","11:30 PM vs 8:55 PM, limit orders: "+"; ".join(later_txt(k) for k in ("rain","temperature")),"")])
    return ('<div class=p2><h3 class=fwh>More past-data tests, Oct 14 <span>temperature, overnight drift, later scan (research/PLAN2.md)</span></h3><p class=note>%s '
            'Kalshi&#8217;s temperature prices were clearly more accurate than the weather service&#8217;s station forecast, so trading temperature on that forecast lost money. '
            'Several questions were asked at once, which makes a lucky &#8220;clear&#8221; more likely; none was clear.</p>%s</div>')%(lead,tiles)
def results(st):
    if not st: return '<p class=empty>Appears after the first paper trades settle. A rain trade settles the afternoon after its market day ends.</p>'
    w=[r for r in st if won(r)]; lo=[r for r in st if not won(r)]
    gn=sum(r["pnl"] or 0 for r in w); ls=sum(r["pnl"] or 0 for r in lo); net=gn+ls; nc=sum(r["n"] or 0 for r in st)
    sign=lambda x:"pos" if x>0.004 else ("neg" if x<-0.004 else "")
    cells=[("Win rate",pct(len(w)/float(len(st))),"%d won, %d lost"%(len(w),len(lo)),""),
           ("Gains",plus(gn),"from "+s_(len(w),"winning trade"),sign(gn)),
           ("Losses",usd(ls),"from "+s_(len(lo),"losing trade"),sign(ls)),
           ("Net",plus(net),"after approximate fees",sign(net))]
    out='<div class=stats>'+"".join('<div><span class=sl>%s</span><b class="sv %s">%s</b><small>%s</small></div>'%(a,c,b,d) for a,b,d,c in cells)+'</div>'
    if nc:
        be=sum((r["cost"] or 0)+(r["fee"] or 0) for r in st)/nc
        out+='<p class=note>At the prices paid so far (about %d&cent; a contract with fees), trades need to win about %s of the time just to break even, so the win rate alone can mislead. Net P&amp;L after fees is what counts.</p>'%(round(be*100),pct(be))
    groups=[("Rain (%s gate)"%e(GV),[r for r in st if r["version"]==GV and r["mtype"]=="rain"]),("Temperature",[r for r in st if r["mtype"]=="temp"]),
            ("Rain, older versions",[r for r in st if r["mtype"]=="rain" and r["version"]!=GV]),("All trades",st)]
    rows=[]
    for lab,rs in groups:
        if not rs: continue
        ww=[r for r in rs if won(r)]; a=sum(r["pnl"] or 0 for r in ww); b=sum(r["pnl"] or 0 for r in rs if not won(r))
        rows.append([lab,str(len(rs)),str(len(ww)),str(len(rs)-len(ww)),pct(len(ww)/float(len(rs))),(plus(a),"pos" if a>0.004 else ""),(usd(b),"neg" if b<-0.004 else ""),(plus(a+b),sign(a+b))])
    return out+table(["Type","Trades","Won","Lost","Win rate","Gains","Losses","Net"],rows,num=(1,2,3,4,5,6,7))
def dumbbell(rows):
    if not rows: return "<p class=empty>No %s rain markets logged yet. Run a scan before a market's day begins.</p>"%e(GV)
    thr=EDGE/BLEND*100 if BLEND else 100
    L,W,R,RH,T=64,520,118,26,28; H=T+RH*len(rows)+8; X=lambda p:L+p*W
    s=['<svg viewBox="0 0 %d %d" role="img" aria-label="Forecast and market price for each rain market">'%(L+W+R,H)]
    for gp in (0,.25,.5,.75,1):
        s.append('<line class=grid x1="%.1f" x2="%.1f" y1="%d" y2="%d"/><text class=ax x="%.1f" y="%d" text-anchor="middle">%d%%</text>'%(X(gp),X(gp),T-8,H-2,X(gp),T-14,gp*100))
    s.append('<text class=ax x="%d" y="%d" text-anchor="end">gap</text><text class=ax x="%d" y="%d" text-anchor="middle">result</text>'%(L+W+56,T-14,L+W+94,T-14))
    for i,r in enumerate(rows):
        y=T+RH*i+RH/2; fc,md=r["fc"],r["mid"]; gap=(fc-md)*100; gi=int(round(gap)); res=r.get("result")
        big=abs(gap)>=25; cand=abs(gap)>=thr and not big
        st=" (%s)"%r["station"] if r.get("station") else ""
        t="%s%s: forecast %s, market %s, gap %+.1f points, %s%s"%(city(r["ticker"]),st,pct(fc),pct(md),gap,("result "+res.upper()) if res in ("yes","no") else "not settled yet",
          ". A gap this big usually means a data or definition problem, not an edge." if big else (". Big enough to trade if the bid/ask spread is tight." if cand else ""))
        s.append('<g class=row%s><rect class=hit x=0 y="%.1f" width="%d" height="%d"/>'%(tip(t),y-RH/2,L+W+R,RH))
        s.append('<text class=lb x="%d" y="%.1f" text-anchor="end">%s</text>'%(L-12,y+4,e(city(r["ticker"]))))
        s.append('<line class=link x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f"/>'%(X(fc),X(md),y,y))
        s.append('<circle class=mk cx="%.1f" cy="%.1f" r="5"/><circle class=fc cx="%.1f" cy="%.1f" r="5"/>'%(X(md),y,X(fc),y))
        lab=(("%+d"%gi).replace("-","−") if gi else "0")+(" ⚠" if big else "")
        s.append('<text class="gap%s" x="%d" y="%.1f" text-anchor="end">%s</text>'%(" warn" if big else (" cand" if cand else ""),L+W+56,y+4,lab))
        s.append('<text class="res%s" x="%d" y="%.1f" text-anchor="middle">%s</text></g>'%("" if res in ("yes","no") else " p",L+W+94,y+4,res.upper() if res in ("yes","no") else "–"))
    s.append("</svg>")
    return "".join(s)
def brier_view(bf,bm,n,mg):
    if bf is None: return "<p class=empty>No resolved %s rain markets yet. The first ones resolve after their day ends.</p>"%e(GV)
    top=max(0.30,max(bf,bm)*1.15); ref=0.25/top*100; out="<div class=bars>"
    for name,v,cl in (("NWS forecast",bf,"fc"),("Market price",bm,"mk")):
        out+='<div class=bar%s><span class=bl>%s</span><div class=track><i class=%s style="width:%.1f%%"></i><b class=refm style="left:%.1f%%"></b></div><span class=bv>%.3f</span></div>'%(
            tip("%s: Brier %.3f over %d markets (lower is better)"%(name,v,n)),name,cl,v/top*100,ref,v)
    lead="The forecast is ahead" if bf<bm else "The market is ahead"
    if mg is None: m=" The gate also needs the lead to be clear of day-to-day noise, judged once on %s (needs 5+ market days)."%dstr(STOP)
    else: m=" Counting each market day once, the forecast&#8217;s lead is %.3f against a bar of %.3f (%.2f standard errors): %s. The gate looks once, on %s, because checking every day would let luck through more often."%(-mg[0],tcrit(mg[2])*mg[1],tcrit(mg[2]),"clear so far" if clear(mg) else "not clear",dstr(STOP))
    return out+"</div><p class=note>%s over %d resolved markets. Lower is better. The thin line marks 0.25, the score for always guessing 50%%.%s Early samples are noise.</p>"%(lead,n,m)
def statrow(cells): return '<div class=stats>'+"".join('<div><span class=sl>%s</span><b class="sv %s">%s</b><small>%s</small></div>'%(a,c,b,d) for a,b,d,c in cells)+'</div>'
def sgn(x,eps=0.004): return "pos" if x>eps else ("neg" if x<-eps else "")
def fpts(x): return ("%+.1f"%x).replace("-","−")
def moves_panel(sm,tr):
    """Shadow test 1: did prices move toward the forecast between our scan and the market's day start?
    (Adds 'gap' and 'tw' to the measured rows, as before.)"""
    thr=EDGE/BLEND if BLEND else 1.0
    mv=[r for r in sm if r.get("status")=="ok" and None not in (r.get("mid_start"),r.get("mid_scan"),r.get("fc")) and r["version"]==GV and r["mtype"]=="rain"]
    for r in mv:
        r["gap"]=r["fc"]-r["mid_scan"]; r["tw"]=(r["mid_start"]-r["mid_scan"])*(1 if r["gap"]>0 else -1)
    big=[r for r in mv if abs(r["gap"])>=0.05]
    if not mv: a='<p class=empty>Measured from Kalshi&#8217;s price history at each afternoon settle, once a market&#8217;s day has started. Nothing measured yet.</p>'
    else:
        avg=sum(r["tw"] for r in big)/len(big)*100 if big else None
        cells=[("Toward the forecast",("%d <small>of %d</small>"%(sum(r["tw"]>0.004 for r in big),len(big))) if big else "–","markets with a gap of 5+ points",""),
               ("Average move",fpts(avg) if big else "–","points toward the forecast",sgn(avg or 0,0.05)),
               ("Measured",str(len(mv)),"%s rain markets"%e(GV),"")]
        ms={r["ticker"]:r["mid_start"] for r in mv}
        cl=[((ms[r["ticker"]] if r["side"]=="yes" else 1-ms[r["ticker"]])-r["price"])*100 for r in tr if r["version"]==GV and r["ticker"] in ms and r.get("price") is not None]
        if cl: cells.append(("Main bot&#8217;s trades",fpts(sum(cl)/len(cl))+"&cent;","day-start value vs price paid, %s"%s_(len(cl),"trade"),sgn(sum(cl)/len(cl),0.05)))
        a=statrow(cells); rows=[]
        for lo,hi,lab in ((0.05,0.10,"5–10 pts"),(0.10,thr,"10–%d pts"%round(thr*100)),(thr,9,"%d+ pts"%round(thr*100))):
            rs=[r for r in big if lo<=abs(r["gap"])<hi]
            if not rs: continue
            m=sum(r["tw"] for r in rs)/len(rs)*100
            rows.append([lab,str(len(rs)),str(sum(r["tw"]>0.004 for r in rs)),str(sum(r["tw"]<-0.004 for r in rs)),(fpts(m),sgn(m,0.05))])
        a+=table(["Gap at scan","Markets","Toward","Away","Avg move"],rows,"No market has differed from the forecast by 5 or more points yet.",num=(1,2,3,4))
    a+=('<p class=note>Compares each market&#8217;s mid price when we scanned with its mid when the market&#8217;s day started, in points toward the forecast '
        '(below zero means away). A noisy evening price tends to drift back toward any sensible forecast, so movement toward the forecast alone does not prove it knows more; the money tests decide.</p>')
    return a
def maker_panel(so,tr):
    """Shadow test 2: the hypothetical limit-order ledger."""
    now=datetime.now(timezone.utc).timestamp()
    mo=[r for r in so if (r.get("strategy") or "maker")=="maker"]
    if not mo: b='<p class=empty>Each evening scan also places hypothetical limit orders on a separate $%d paper ledger. None yet.</p>'%round(BANK)
    else:
        stl=[r for r in mo if r.get("status")=="settled"]; fil=[r for r in mo if r.get("status") in ("filled","settled")]
        dec=[r for r in mo if r.get("status") in ("filled","settled","unfilled")]; rest=[r for r in mo if r.get("status")=="pending"]
        w=[r for r in stl if won(r)]; pnl=sum(r.get("pnl") or 0 for r in stl)
        mst=[r for r in tr if r.get("status")=="settled" and r["version"]==GV]; mp=sum(r.get("pnl") or 0 for r in mst)
        b=statrow([("Orders",str(len(mo)),("%d resting now"%len(rest)) if rest else "placed so far",""),
                   ("Filled",("%d <small>of %d</small>"%(len(fil),len(dec))) if dec else "–",("fill rate "+pct(len(fil)/float(len(dec)))) if dec else "decided when each day starts",""),
                   ("Win rate",pct(len(w)/float(len(stl))) if stl else "–",("%d won, %d lost"%(len(w),len(stl)-len(w))) if stl else "after filled orders settle",""),
                   ("Net P&amp;L",plus(pnl) if stl else "–","main bot: %s"%plus(mp),sgn(pnl) if stl else "")])
        rows=[]
        for r in sorted(mo,key=lambda r:-(r.get("ts") or 0))[:12]:
            st=r.get("status"); d=mdate(r["ticker"])
            if st=="settled": tg=("won","Won") if won(r) else ("lost","Lost")
            elif st=="filled": tg=("filled","Filled")
            elif st=="unfilled": tg=("excluded","Not filled")
            else: tg=("rest","Resting") if (r.get("cancel_ts") or 0)>now else ("rest","Checked at settle")
            pl=(plus(r["pnl"]),sgn(r["pnl"])) if st=="settled" and r.get("pnl") is not None else "–"
            q="1¢ better than the best bid" if r.get("improved") else "joined the best bid"
            rows.append(["%s <small>%s</small>"%(e(city(r["ticker"])),dstr(d) if d else ""),
                         '<span%s>%s %d at %d&cent;</span>'%(tip("%s: %d contracts at %d¢, %s, fair value %d¢"%(city(r["ticker"]),r.get("n") or 0,round((r.get("price") or 0)*100),q,round((r.get("fair") or 0)*100))),
                                                          e((r.get("side") or "").upper()),r.get("n") or 0,round((r.get("price") or 0)*100)),
                         '<span class="tag %s">%s</span>'%tg,pl])
        b+=table(["Market","Order","Status","P&amp;L"],rows,num=(3,))
        imp=[r for r in dec if r.get("improved")]; jn=[r for r in dec if not r.get("improved")]
        fr=lambda rs:"%d of %d"%(sum(r.get("status") in ("filled","settled") for r in rs),len(rs))
        if dec: b+='<p class=note>Filled by queue position: 1&cent; better than the best bid %s, joined the best bid %s.</p>'%(fr(imp),fr(jn))
    b+=('<p class=note>Same forecasts, blend, %d-point edge and size limits as the main bot, on its own hypothetical $%d. Instead of paying the ask it rests a limit order '
        '1&cent; better than the best bid (or joins the best bid when the spread is 1&cent;) and cancels it when the market&#8217;s day starts. It counts as filled only if Kalshi&#8217;s '
        'minute-by-minute history shows a trade or an offer reaching that price after the order, or going through it when the order only joined the queue. Makers pay no Kalshi fee on '
        'weather markets. Read the fill rate with the win rate: resting orders tend to fill when the price moves against them.</p>')%(round(EDGE*100),round(BANK))
    return b
def airport_panel(v4,obs):
    """Shadow test 3: the airport forecast (candidate for the next version) against the market and v3."""
    rs=[r for r in v4 if r.get("result") in ("yes","no") and None not in (r.get("fc"),r.get("mid"),r.get("bid"),r.get("ask")) and r["ask"]-r["bid"]<=0.06+1e-9]
    if not v4: c4='<p class=empty>Starts with the next evening scan: a forecast made for the exact airport each rain market settles on (the National Blend of Models), calibrated on a year of history, logged for every rain market.</p>'
    elif not rs: c4='<p class=empty>%s logged so far. The first results come the afternoon after their market day.</p>'%s_(len(v4),"forecast")
    else:
        y=lambda r:1.0 if r["result"]=="yes" else 0.0; bs=lambda k,xs:mean([(x[k]-y(x))**2 for x in xs])
        o3={x["ticker"]:x["fc"] for x in obs if x["version"]==GV and x.get("fc") is not None}
        both=[dict(r,v3=o3[r["ticker"]]) for r in rs if r["ticker"] in o3]; mg=margin(rs)
        bv,bm=bs("fc",rs),bs("mid",rs)
        c4=statrow([("Resolved",str(len(rs)),"rain markets",""),
                    ("Airport forecast","%.3f"%bv,"Brier score; market %.3f"%bm,"pos" if bv<bm else ""),
                    ("Current model (v3)",("%.3f"%bs("v3",both)) if both else "\u2013",("on the same %s; airport forecast %.3f"%(s_(len(both),"market"),bs("fc",both))) if both else "no shared markets yet",""),
                    ("Clear margin",("Yes" if clear(mg) else "Not yet") if mg else "\u2013","vs the market, needs 5+ market days" if not mg else "lead %.3f vs bar %.3f"%(-mg[0],tcrit(mg[2])*mg[1]),"")])
    c4+=('<p class=note>The candidate for a future version: the National Blend of Models forecast for the airport named in each market&#8217;s rules, '
         'calibrated on July 2025 to June 2026 and then frozen. Lower Brier is better. It never trades and never counts toward the gate; switching the bot to it needs your go-ahead and a fresh test.</p>')
    return c4
def shadow_view(so,sm,tr,v4=(),obs=()):
    """Shadow tests from shadow.py: research only, never part of the gate."""
    a,b,c4=moves_panel(sm,tr),maker_panel(so,tr),airport_panel(v4,obs)
    return ('<section class="panel shadow"><h2>Shadow tests <span>research only, never part of the gate</span></h2>'
            '<div class=sub><h3>Do prices move toward the forecast?</h3>%s</div><div class=sub><h3>Limit orders instead of paying the ask</h3>%s</div>'
            '<div class=sub><h3>Airport forecast (candidate for the next version)</h3>%s</div></section>')%(a,b,c4)
def read_marks(path="marks.jsonl",now=None):
    """Price snapshots from marks.py, oldest first: all of the last 48 hours, one per hour before that (keeps the page
    small). Unreadable lines are skipped; no file means no live prices."""
    now=now or datetime.now().timestamp(); out=[]; hours=set()
    try: lines=open(path,encoding="utf-8").read().splitlines()
    except OSError: return []
    rows=[]
    for ln in lines:
        try:
            x=json.loads(ln)
            if isinstance(x,dict) and isinstance(x.get("ts"),(int,float)) and isinstance(x.get("marks"),dict): rows.append(x)
        except ValueError: continue
    rows.sort(key=lambda x:x["ts"])
    for x in rows:
        if x["ts"]>now+60: continue
        if x["ts"]<now-48*3600:
            h=int(x["ts"]//3600)
            if h in hours: continue
            hours.add(h)
        out.append(x)
    return out
# ---------- page assembly: read (read-only I/O) -> numbers -> HTML -> atomic write ----------
def read_db(db=None):
    """Every table the page shows, from paper.db opened read-only. Exits with a message if the file cannot be opened."""
    db=db or DB
    try:
        c=sqlite3.connect(Path(db).resolve().as_uri()+"?mode=ro",uri=True)
        D={t:load(c,t) for t in ("obs","trades","shadow_orders","shadow_moves","rules_watch","rules_alerts","v4_obs","v4_paper","gate_look")}
        AU={t:load(c,t) for t in ("scans","scan_ends","decision_events","market_results")}
        # decisions grow by about 300 rows a scan: the page needs the last few days and every trade's own row
        AU["decisions"]=load(c,"decisions","where ts>=? or trade_ref is not null",(datetime.now().timestamp()-4*86400,)) if AU["scans"] else []
        AU["decisions_total"]=c.execute("select count(*) from decisions").fetchone()[0] if AU["scans"] else 0; c.close()
    except Exception as ex: sys.exit("Cannot open %s read-only: %s"%(db,ex))
    D["audit"]=AU
    try: D["live_orders"],D["live_events"]=read_live(); D["live_error"]=None   # live.db, read-only (the real-money section)
    except Exception as ex: D["live_orders"],D["live_events"],D["live_error"]=[],[],str(ex)
    return D
def read_research():
    """(last market-structure run, research summaries, PLAN5 L sample count): text read for display, never acted on."""
    sr=[]
    try: sr=[json.loads(x) for x in open(os.path.join("research","data","structure","runs.jsonl"),encoding="utf-8").read().splitlines()[-1:]]
    except (OSError,ValueError): pass
    notes=[]; lip_n=None
    for f,_ in (CV.RESEARCH_FILES if CV else ()):
        p=os.path.join("research","results",f)
        try:
            al=[x.strip() for x in open(p,encoding="utf-8").read().splitlines() if x.strip() and not x.startswith(("#","|"))]
            txt=al[:4]+([al[-1]] if len(al)>4 else [])   # the first lines and the closing caveat
            notes.append((f,os.path.getmtime(p),txt))
        except OSError: pass
    try:
        with open(os.path.join("research","data","lip","MOVED.txt"),encoding="utf-8") as fh:   # sampling moved to GitHub (2026-10-28)
            lip_n=(fh.read().strip().splitlines() or ["sampled elsewhere"])[0]
    except OSError:
        for f in sorted(glob.glob(os.path.join("research","data","lip","samples*.jsonl"))):   # samples.jsonl and the daily files (2026-10-28)
            try:
                with open(f,encoding="utf-8") as fh: lip_n=(lip_n or 0)+sum(1 for _ in fh)
            except OSError: pass
        if lip_n is not None and os.path.exists(os.path.join("research","data","lip","SECONDARY.txt")):   # two samplers (2026-10-29)
            if datetime.now(timezone.utc).timestamp()>=1795233600:   # 2026-11-21 00:00 La Paz: PLAN5 L's window closed; scored once on Nov 25 (r94)
                lip_n=("%d market-hours sampled on this PC; sampling ended Nov 20 and the test was scored once from the"
                       " merged copy in the repository (not testable)."%lip_n)
            else:
                lip_n=("%d market-hours sampled on this PC so far; GitHub samples too, and the two copies are merged before"
                       " the single score (interim, not actionable)."%lip_n)
    return sr,notes,lip_n
def last_scan_line(obs,tr):
    last=max([r["ts"] or 0 for r in obs] or [0])
    if not last: return "No scan yet."
    b=[r for r in obs if (r["ts"] or 0)>=last-900]; bt=[r for r in tr if (r["ts"] or 0)>=last-900]; nr=sum(r["mtype"]=="rain" for r in b)
    return "Last scan %s logged %s (%d rain, %d temperature) and opened %s."%(when(loc(last)),s_(len(b),"market"),nr,len(b)-nr,"no paper trades" if not bt else s_(len(bt),"paper trade"))
def money_panel(ocost,capusd,allpnl,today,stopped,kill,rw,ra):
    bcls,btitle,bdetail=backups()
    return ('<dl class=facts>'
           '<div><dt>Open positions</dt><dd>%s <small>of %s cap</small></dd>%s<p>%s of the bankroll can be in open trades at once.</p></div>'
           '<div><dt>Paper P&amp;L, all trades</dt><dd class="%s">%s</dd><p>%s</p></div>'
           '<div><dt>Backups</dt><dd class="%s"><span class=ic aria-hidden=true>%s</span>%s</dd><p>%s</p></div>'
           '<div><dt>Kill switch</dt><dd class="%s">%s</dd><p>%s</p></div>%s%s</dl>')%(
           usd(ocost),usd(capusd),meter(ocost/capusd if capusd else 0,ocost>capusd+1e-9),pct(CAP),
           "pos" if allpnl>0.004 else ("neg" if allpnl<-0.004 else ""),plus(allpnl),("<b class=neg>Daily stop on.</b> The last 24 hours lost %s, past the %s limit, so new paper trades pause for about a day. Markets are still logged."%(usd(-today),usd(BANK*DLL))) if stopped else
           ("Last 24 hours %s. At %s new paper trades pause for a day; markets are still logged."%(plus(today),usd(-BANK*DLL))),
           bcls,"✓" if bcls=="ok" else "!",btitle,bdetail,
           "neg" if kill else "","On: the bot is halted" if kill else "Off",("No scans, paper trades or Kalshi orders. Resume: <code>.\\run unkill</code> (or delete %s)."%e(os.path.basename(kill_file() or "KILL"))) if kill else "Halt all trading: <code>.\\run kill</code> (or create a file named KILL in the tradebot folder).",live_tile(),rules_tile(rw,ra))
def latest_day(rain):
    """(market day, its rows by largest gap, subtitle, explanation, table) for the forecast-vs-market chart."""
    v3=[r for r in rain if r.get("fc") is not None and r.get("mid") is not None]
    lday=max([d for d in (mdate(r["ticker"]) for r in v3) if d] or [None]) if v3 else None
    lrows=sorted([r for r in v3 if mdate(r["ticker"])==lday],key=lambda r:-abs(r["fc"]-r["mid"]))
    nres=sum(r.get("result") in ("yes","no") for r in lrows); thr=EDGE/BLEND*100 if BLEND else 0
    dsub=("%s markets, %d cities. %s"%(dstr(lday),len(lrows),"All settled." if lrows and nres==len(lrows) else ("%d of %d settled."%(nres,len(lrows)) if nres else "Not settled yet."))) if lday else ""
    why=("A paper trade needs the blended value (%d%% forecast, %d%% market) to beat the price by %d or more points, so the forecast has to differ from the market by at least %d points plus the bid/ask spread. Bold gaps clear %d points; ⚠ marks 25 or more, which usually means a data problem."
         %(round(BLEND*100),round((1-BLEND)*100),round(EDGE*100),round(thr),round(thr)))
    if lrows: why+=" Largest gap for %s: %.1f points (%s)."%(dstr(lday),abs(lrows[0]["fc"]-lrows[0]["mid"])*100,e(city(lrows[0]["ticker"])))
    trows=[[e(city(r["ticker"])),e(r.get("station") or ""),pct(r["fc"]),pct(r["mid"]),("%+.1f"%((r["fc"]-r["mid"])*100)).replace("-","−"),(r.get("result") or "–").upper()] for r in lrows]
    chart_table=("<details><summary>Show these markets as a table</summary>%s</details>"%table(["City","Station","Forecast","Market","Gap (pts)","Result"],trows,num=(2,3,4))) if lrows else ""
    return lrows,dsub,why,chart_table
def record_rows(obs,tr,res,rg,st,op):
    """(calibration, open positions, recent settled trades, data by version) table rows."""
    bk={}
    for r in rg: bk.setdefault(min(int(r["fc"]*10),9),[]).append(r)
    cal_rows=[["%d–%d%%"%(b*10,b*10+10),str(len(v)),pct(sum(x["fc"] for x in v)/len(v)),pct(sum(x["result"]=="yes" for x in v)/len(v)),pct(sum(x["mid"] for x in v)/len(v))] for b,v in sorted(bk.items())]
    open_rows=[[e(r["ticker"]),e(r["version"]),r["side"].upper(),str(r["n"]),"$%.2f"%r["price"],pct(r["fair"]),usd((r["cost"] or 0)+(r["fee"] or 0))] for r in op]
    done_rows=[[e(r["ticker"]),e(r["version"]),r["side"].upper(),(r["result"] or "").upper(),('<span class="tag %s">%s</span>'%(("won","Won") if won(r) else ("lost","Lost")),""),(plus(r["pnl"] or 0),"pos" if (r["pnl"] or 0)>0 else "neg")] for r in sorted(st,key=lambda r:-(r["ts"] or 0))[:15]]
    ver_rows=[]
    for v in sorted({r["version"] for r in obs+tr}) or [GV]:
        for mt in ("rain","temp"):
            o=[r for r in obs if r["version"]==v and r["mtype"]==mt]
            if not o: continue
            rv=[r for r in res if r["version"]==v and r["mtype"]==mt]; sv=[r for r in st if r["version"]==v and r["mtype"]==mt]
            role="Gate" if (v==GV and mt=="rain") else ("Exploratory" if mt=="temp" else "Excluded")
            ver_rows.append(["%s %s"%(e(v),"rain" if mt=="rain" else "temperature"),'<span class="tag %s">%s</span>'%(role.lower(),role),str(len(o)),str(len(rv)),f3(brier(rv,"fc")),f3(brier(rv,"mid")),str(len(sv)),usd(sum(r["pnl"] or 0 for r in sv))])
    return cal_rows,open_rows,done_rows,ver_rows
def fresh_chip(rows):
    """A header chip when a freshness check failed or is stale (the page's own age is left out: it is being rebuilt)."""
    bad=[r for r in (rows or []) if r.get("key")!="page" and r.get("status") in ("stale","fail")]
    if not bad: return ""
    nf=sum(r["status"]=="fail" for r in bad)
    txt=", ".join(x for x in ("%d failed"%nf if nf else "","%d out of date"%(len(bad)-nf) if len(bad)>nf else "") if x)
    return '<a class="chip %s" href="#freshness" title="%s"><span aria-hidden=true>!</span> Data checks: %s</a>'%(
        "halt" if nf else "warn",e("; ".join(r["name"] for r in bad[:6]),quote=True),txt)
def status_chips(kill,live,stopped,AU,obs,ra,fresh=None):
    killchip='<span class="chip halt"><span aria-hidden=true>✕</span> Bot halted (kill switch)</span>' if kill else ""
    livechip='<span class="chip live" id=pricechip title="Prices of open paper trades and this page refresh every 5 minutes while run watch is open">Prices update every 5 min</span>' if live else ""
    if stopped and not kill: killchip='<span class="chip warn"><span aria-hidden=true>!</span> Daily loss stop: no new paper trades</span>'
    if not GATE_OK: killchip+='<span class="chip halt"><span aria-hidden=true>!</span> Gate rules unavailable: the gate is not judged on this page</span>'
    try:
        if CV and CV.blocked(dict(AU,obs=obs)): killchip+='<span class="chip halt"><span aria-hidden=true>!</span> Trades blocked: audit ledger</span>'
    except Exception as ex: print("ledger check failed:",ex)
    if [r for r in ra if (r.get("ts") or 0)>=datetime.now().timestamp()-7*86400]: killchip+='<span class="chip warn"><span aria-hidden=true>!</span> Market rules changed</span>'
    return killchip+fresh_chip(fresh)+livechip
def write_page(page,live):
    """Atomic write: a reader never sees a half-written page. run watch writes its own file, so the phone page is never
    the live one. One temp file per process, because scan, hourly and watch can overlap."""
    out=Path("dashboard_live.html" if live else "dashboard.html")
    tmp=out.with_name("%s.%d.tmp"%(out.stem,os.getpid())); tmp.write_text(page,encoding="utf-8")
    for k in range(5):   # an antivirus scan can hold the file a moment
        try: os.replace(str(tmp),str(out)); break
        except PermissionError:
            if k==4: raise
            import time as _t; _t.sleep(1+k)
    print("wrote",out.name)
    return out
def build_page(D,live=False):
    """The whole page as one HTML string, from read_db()'s tables. No writes."""
    obs,tr,so,sm,rw,ra,v4,v4p,AU=(D[k] for k in ("obs","trades","shadow_orders","shadow_moves","rules_watch","rules_alerts","v4_obs","v4_paper","audit"))
    res=[r for r in obs if r.get("result") in ("yes","no") and r.get("fc") is not None and r.get("mid") is not None]
    st=[r for r in tr if r.get("status")=="settled"]; op=[r for r in tr if r.get("status")=="open"]
    rain=[r for r in obs if r["version"]==GV and r["mtype"]=="rain"]
    rg=[r for r in res if r["version"]==GV and r["mtype"]=="rain"]; sg=[r for r in st if r["version"]==GV and r["mtype"]=="rain"]
    bf,bm=brier(rg,"fc"),brier(rg,"mid"); pnl=sum(r["pnl"] or 0 for r in sg); allpnl=sum(r["pnl"] or 0 for r in st)
    ocost=sum((r["cost"] or 0)+(r["fee"] or 0) for r in op); capusd=BANK*CAP
    now=datetime.now(timezone.utc)
    today=sum(r["pnl"] or 0 for r in st if (r.get("settled_ts") or 0)>=now.timestamp()-86400); kill=killed()   # core.killed: KILL, KILL.txt, any case, in this folder
    mg=margin(rg); stopped=today<=-BANK*DLL+1e-9   # the same daily stop as strategy.scan
    passed=final() and len(rg)>=100 and bf is not None and bf<bm and clear(mg) and len(sg)>=50 and pnl>0   # single look on the stop date
    look=[r for r in D.get("gate_look") or [] if r.get("stop_date")==str(STOP)]
    if final(): passed=bool(look[0]["passed"]) if look else False   # judged once (2026-10-28): only the look stored by strategy.py decides
    left=(STOP-date.today()).days
    gate,npass=gate_chips(rg,bf,bm,sg,pnl,left,mg)
    nd,todo=plan(obs)
    lastline=last_scan_line(obs,tr)
    todo_html="".join('<li class="%s"><div><b>%s</b><span>%s</span></div><code>%s</code></li>'%("due" if u else "",a,w_,c_) for a,w_,c_,u in todo)
    money=money_panel(ocost,capusd,allpnl,today,stopped,kill,rw,ra)
    lrows,dsub,why,chart_table=latest_day(rain)
    cal_rows,open_rows,done_rows,ver_rows=record_rows(obs,tr,res,rg,st,op)
    marks=[]   # read once for both views, and only when a view uses it; an unreadable file must not stop the page
    if AV or CV:
        try: marks=read_marks()
        except Exception as ex: print("live prices unreadable:",ex)
    fresh=None   # one read of every freshness check, for the chip and the control center
    if FR:
        try: fresh=FR.checks(root=os.getcwd(),db=os.path.abspath(DB))
        except Exception as ex: print("freshness check failed:",ex)
    acct=""
    if AV:
        try: acct=AV.section(tr,so,BANK,min([r["ts"] for r in obs+tr if r.get("ts")] or [now.timestamp()]),now.timestamp(),marks=marks,live=live)
        except Exception as ex: print("account view failed:",ex)
    ctl=""
    if CV:
        try:
            sr,notes,lip_n=read_research()
            ctl=CV.section(dict(AU,trades=tr,shadow_orders=so,obs=obs,v4_paper=v4p,v4_obs=v4,marks=marks,structure_runs=sr,research_notes=notes,lip_samples=lip_n,freshness=fresh),table,now.timestamp())
        except Exception as ex: print("control center failed:",ex)
    chips=status_chips(kill,live,stopped,AU,obs,ra,fresh)
    real=real_section(D,tr,now.timestamp())
    body=('<div class=wrap>'
      '<header class=top><div><h1>Tradebot</h1><p>Kalshi weather test: paper bets, and real-money copies of them placed only by live.py, within your limits.</p></div>'
      '<div class=meta>%s<span>Updated %s</span> <a href="#settings">Settings</a></div></header>%s%s'
      '<section class=hero><p class=q>Does the NWS forecast beat Kalshi&#8217;s prices on rain markets?</p><p class=answer>%s</p>'
      '<div class=gatehead><span>Go-live gate, %s rain markets only</span><b>%d of 4 checks pass</b></div>%s%s</section>'
      '<div class=two><section class="panel"><h2>What to do next</h2><ol class=todo>%s</ol><p class=foot>%s Run commands from the tradebot folder.</p></section>'
      '<section class="panel"><h2>Money and safety</h2>%s</section></div>'
      '%s<section class=panel><h2>Win rate and P&amp;L <span>settled paper trades</span></h2>%s</section>'
      '<section class=panel><h2>Forecast vs market price <span>%s</span></h2>'
      '<p class=legend><span><i class=fc></i>NWS forecast</span><span><i class=mk></i>Market price (mid)</span></p><p class=swipe>Swipe sideways to see the whole chart, or open the table below it.</p><div class=chart>%s</div><p class=note>%s</p>%s</section>'
      '<section class=panel><h2>Score <span>%s rain, resolved markets</span></h2>%s</section>%s%s'
      '<section class="panel records"><h2>Calibration <span>%s rain</span></h2><p class=note>When the forecast says X%%, how often did it rain, and what did the market say?</p>%s'
      '<h2>Open paper positions</h2>%s<h2>Recent settled trades</h2>%s'
      '<details><summary>Data by estimator version</summary>%s</details></section>%s'
      '<p class=fine><b>Read with caution.</b> Early samples are noise. Cities share weather systems, so the effective sample is far smaller than the market count. Paper results ignore slippage and use approximate fees. The shadow tests are research only and never count toward the gate. Not financial advice. Data before Oct 13, 2026 was lost when the project folder was deleted; the test restarted that day.</p>'
      '%s</div><div id=tip role=tooltip></div>')%(
      chips,when(datetime.now(BOT_TZ))+" (UTC-4)",real,acct+live15_section(),verdict(rg,bf,bm,rain,passed,mg,look),e(GV),npass,gate,calendar(rain,nd,tr),
      todo_html,lastline,money,backtest_panel(v4p),results(st),
      dsub,dumbbell(lrows),why,chart_table,
      e(GV),brier_view(bf,bm,len(rg),mg),shadow_view(so,sm,tr,v4,obs),ctl,
      e(GV),table(["Forecast","Markets","Avg forecast","Actual rain","Avg market"],cal_rows,"Appears after %s rain markets resolve."%e(GV),num=(1,2,3,4)),
      table(["Market","Ver","Side","Contracts","Price","Fair","Cost incl. fee"],open_rows,"No open paper positions.",num=(3,4,5,6)),
      table(["Market","Ver","Side","Result","Outcome","P&amp;L"],done_rows,"No settled trades yet.",num=(5,)),
      table(["Version and type","Role","Logged","Resolved","Brier forecast","Brier market","Settled trades","P&amp;L"],ver_rows,"Nothing yet.",num=(2,3,4,5,6,7)),
      attribution_section()+plan25_section(),settings_section()+backup_ai_section())   # last on the page: placed above the verdict it pushed it below the fold, so its
                             # entrance animation was still running when the tooltip check hovered it (test_ui.py)
    return ('<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">'
          '<title>Tradebot Dashboard</title><style>'+CSS+(AV.ACCT_CSS if AV else "")+(RV.CSS if RV else "")+(CV.CSS if CV else "")+'</style></head><body'+(' data-live=1' if live else '')+'>'+body+'<script>'+JS+(AV.ACCT_JS if AV else "")+(RV.JS if RV else "")+'</script></body></html>')
# ---- Latest report (added 2026-11-27; ops/README.md "When Claude is unavailable"): presentation only. Reads the text file
# that ops/pc_report.py writes after each settle and evening job, escapes every line, and shows it right under the header
# (as a div: no menu link). No database, no network. Kept as one block so build_page is untouched. The file: PC_REPORT_PATH
# when set, else the TRADEBOT_PC_REPORT environment variable (empty = read nothing; the tests and golden.py set it so),
# else logs/report_latest.md next to the paper database (so a test database never reads the real logs).
PC_REPORT_PATH=None
def pc_report_path():
    if PC_REPORT_PATH is not None: return PC_REPORT_PATH
    if "TRADEBOT_PC_REPORT" in os.environ: return os.environ["TRADEBOT_PC_REPORT"]
    return os.path.join(os.path.dirname(os.path.abspath(DB)),"logs","report_latest.md")
def pc_report_section(path=None):
    p=pc_report_path() if path is None else path
    head='<div class=panel id=pcreport role=region aria-labelledby=pcreport-h style="overflow-wrap:anywhere"><h2 id=pcreport-h>Latest report <span>written by this PC after each settle and evening run</span></h2>'
    try:
        if not p: raise OSError("no report file configured")
        with open(p,encoding="utf-8",errors="replace") as f: txt=f.read(40000)
        mt=datetime.fromtimestamp(os.path.getmtime(p),BOT_TZ)
    except (OSError,ValueError):
        return head+'<p class=note>No PC report yet. The PC writes one after the afternoon settle and the evening run (ops/pc_report.py).</p></div>'
    top,_,facts_=txt.partition("\n## Facts")
    lines=top.splitlines()
    status=next((l for l in lines if l.startswith("Status:")),"Status: unknown")
    wording=next((l for l in lines if l.startswith("Wording:")),"")
    body_=("## Problems"+top.partition("## Problems")[2]).strip() if "## Problems" in top else top.partition("## Summary")[2].strip()
    br=lambda s:"<br>".join(("<b>%s</b>"%e(l[3:]) if l.startswith("## ") else e(l)) for l in s.splitlines() if l.strip())
    return (head+'<p class="note %s"><b>%s</b> &middot; %s &middot; %s</p><p class=note>%s</p>'
            '<details><summary>Facts from the log</summary><p class=note>%s</p></details></div>')%(
            "neg" if "PROBLEMS" in status else "pos",e(status),e(when(mt))+" (UTC-4)",e(wording),br(body_),br(facts_.partition("\n")[2].strip()))
_build_page_core=build_page
def build_page(D,live=False):
    """build_page() with the Latest report panel under the header (the page's only </header>)."""
    page=_build_page_core(D,live); head,sep,body=page.partition("<body")
    return head+sep+body.replace("</header>","</header>"+pc_report_section(),1) if sep else page
def main():
    live="--live" in sys.argv
    out=write_page(build_page(read_db(),live),live)
    if "--no-open" not in sys.argv: webbrowser.open(out.resolve().as_uri())

if __name__=="__main__": main()
