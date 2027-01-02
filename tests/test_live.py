"""live.py against a fake Kalshi exchange: signatures (Ed25519 and RSA-PSS), every lock, the at-risk cap ($10 since 2026-12-02; $50 from 2026-11-11), copying rules,
no double orders (also after a lost ledger), unknown outcomes, partial fills, missing fields, settlement, loss stops,
setup input checks; paper.db never changes. python test_live.py WORK OUT"""
import os, sys, json, time, base64, hashlib, io, contextlib, uuid, math, subprocess, re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlparse
WORK,OUT=sys.argv[1],sys.argv[2]; os.makedirs(OUT,exist_ok=True); os.chdir(OUT)
os.environ.setdefault("PAPER_DB",os.path.join(OUT,"paper.db")); os.environ.setdefault("TRADEBOT_OFFSITE_BACKUPS",os.path.join(OUT,"offsite"))
os.environ["TRADEBOT_KALSHI_DIR"]=os.path.join(OUT,"kalshi"); os.environ.pop("LIVE_DB",None)
os.environ["TRADEBOT_ACCOUNT_JSON"]=os.path.join(OUT,"logs","account.json")
for v in ("KALSHI_ENV","KALSHI_KEY_ID","KALSHI_KEY_FILE"): os.environ.pop(v,None)
assert os.path.isabs(os.environ["PAPER_DB"]) and not os.environ["PAPER_DB"].startswith(WORK), "tests must never use the real paper.db"
sys.path.insert(0,WORK)
try:
    from cryptography.hazmat.primitives import serialization, hashes
    from cryptography.hazmat.primitives.asymmetric import ed25519, rsa, padding
except ImportError:
    print("SKIPPED: the cryptography package is not installed"); sys.exit(0)
import requests, core, live
UA="tradebot-paper-research/1.0"
assert live.LIVE_DB==os.path.join(OUT,"live.db"), live.LIVE_DB
assert live.LIVE_STRATEGY=="favorites"   # the user's decision of 2026-12-08; the copy tests below run in "copy" mode
live.LIVE_STRATEGY="copy"

# ---------- keys ----------
os.makedirs("keys",exist_ok=True)
def write_key(k,name,fmt):
    p=os.path.join(OUT,"keys",name)
    with open(p,"wb") as f: f.write(k.private_bytes(serialization.Encoding.PEM,fmt,serialization.NoEncryption()))
    return p
ed=ed25519.Ed25519PrivateKey.generate(); rs=rsa.generate_private_key(public_exponent=65537,key_size=2048)
ED_FILE=write_key(ed,"demo-key.txt",serialization.PrivateFormat.PKCS8)
RS_FILE=write_key(rs,"prod-key.txt",serialization.PrivateFormat.TraditionalOpenSSL)   # "BEGIN RSA PRIVATE KEY", like Kalshi's RSA keys
ED_TEXT=open(ED_FILE).read()

# ---------- fake exchange ----------
class Resp:
    def __init__(s,code,obj,text=None): s.status_code=code; s._o=obj; s.text=json.dumps(obj) if text is None else text
    def json(s):
        if s._o is None: raise ValueError("not JSON")
        return s._o
def iso(dt): return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
def mk(t,bid=0.40,ask=0.42,hours=30,status="active",result=""):
    m={"ticker":t,"close_time":iso(datetime.now(timezone.utc)+timedelta(hours=hours)),
       "yes_bid_dollars":"%.4f"%bid,"yes_ask_dollars":"%.4f"%ask,"result":result}
    if status is not None: m["status"]=status
    return m
class Fake:
    def __init__(s):
        s.calls=[]; s.markets={}; s.balance=100000; s.pos={}; s.extra=0.0; s.orders=[]; s.otime={}; s.mode=None
        s.fail_get=set(); s.check_ts=True; s.rename=False; s.depth={}; s.hide_orders=False; s.badpos=False
        s.pub={"ed-key-1":ed.public_key(),"rsa-key-1":rs.public_key()}
    def posts(s): return [c for c in s.calls if c[0]=="POST"]
    def total(s): return sum(e for _,e in s.pos.values())+s.extra
    def set_total(s,x): s.extra=0.0 if x is None else x-sum(e for _,e in s.pos.values())
    def request(s,method,url,headers=None,params=None,json=None,timeout=None):
        params=params or {}
        u=urlparse(url); assert u.scheme=="https" and u.netloc in ("external-api.demo.kalshi.co","api.elections.kalshi.com"), url
        assert headers.get("User-Agent")==UA, headers
        assert not any("@" in str(v) for v in headers.values()), "personal data in headers"
        assert timeout, "every request needs a timeout"
        auth="KALSHI-ACCESS-KEY" in headers
        s.calls.append((method,u.path,params,json,auth,u.netloc))
        if auth:
            ts=headers["KALSHI-ACCESS-TIMESTAMP"]; assert ts.isdigit() and len(ts)==13, ts
            if s.check_ts: assert abs(int(ts)-time.time()*1000)<5000, "timestamp must be milliseconds now"
            assert "?" not in u.path
            if headers["KALSHI-ACCESS-KEY"] not in s.pub: return Resp(401,{"error":{"code":"unauthorized"}})
            msg=(ts+method+u.path).encode(); sig=base64.b64decode(headers["KALSHI-ACCESS-SIGNATURE"]); pub=s.pub[headers["KALSHI-ACCESS-KEY"]]
            if isinstance(pub,ed25519.Ed25519PublicKey): pub.verify(sig,msg)
            else: pub.verify(sig,msg,padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=32),hashes.SHA256())   # salt = SHA-256 digest length
        ep=u.path.split("/trade-api/v2",1)[1]
        if method=="GET" and ep in s.fail_get: return Resp(500,{"error":"down"})
        if method=="GET" and ep.startswith("/markets/"):
            m=s.markets.get(ep[len("/markets/"):]); return Resp(200,{"market":m}) if m else Resp(404,{"error":{"code":"not_found"}})
        if method=="GET" and ep=="/markets":
            ms=[m for m in s.markets.values() if not params.get("series_ticker") or m["ticker"].startswith(params["series_ticker"])]
            return Resp(200,{"markets":ms,"cursor":""})
        assert auth, "portfolio calls must be signed: "+ep
        if ep=="/portfolio/balance": return Resp(200,{"balance":s.balance})
        if ep=="/portfolio/positions":
            k="exposure_dollars" if s.rename else "market_exposure_dollars"
            mp=[{"ticker":t,"position_fp":"%.2f"%n,k:"%.4f"%e} for t,(n,e) in s.pos.items()]
            if s.badpos: mp=[{"exposure":1} for _ in mp] or [{"exposure":1}]
            if s.extra: mp.append({"ticker":"OTHER","position_fp":"1.00",k:"%.4f"%s.extra})
            if params.get("ticker"): mp=[m for m in mp if m["ticker"]==params["ticker"]]
            return Resp(200,{"market_positions":mp,"event_positions":[],"cursor":""})
        if ep=="/portfolio/orders" and method=="GET":
            os_=[] if s.hide_orders else [o for o in s.orders if (not params.get("ticker") or o["ticker"]==params["ticker"]) and (not params.get("status") or o["status"]==params["status"])
                 and s.otime.get(o["order_id"],0)>=params.get("min_ts",0)]
            return Resp(200,{"orders":os_,"cursor":""})
        if ep=="/portfolio/orders" and method=="POST": return Resp(410,{"error":{"code":"deprecated_v1_order_endpoint","message":"Please switch to the V2 endpoints"}})
        if ep=="/portfolio/events/orders" and method=="POST":   # Kalshi's V2 create-order shape (docs.kalshi.com, Oct 2026)
            b=json; assert set(b)=={"ticker","side","count","price","time_in_force","self_trade_prevention_type","client_order_id"}, b
            assert b["side"] in ("bid","ask") and b["time_in_force"]=="immediate_or_cancel" and b["self_trade_prevention_type"]=="taker_at_cross"
            assert isinstance(b["count"],str) and re.fullmatch(r"\d+\.00",b["count"]) and float(b["count"])>=1, b["count"]
            assert isinstance(b["price"],str) and re.fullmatch(r"0\.\d{4}",b["price"]) and 0.01<=float(b["price"])<=0.99, b["price"]
            assert b["client_order_id"].startswith("tb-") and len(b["client_order_id"])<=64
            if s.mode=="reject": return Resp(400,None,text="r\u00e9jected \u2013 test")   # non-JSON, non-ASCII error text
            if s.mode=="timeout_before": raise requests.exceptions.ConnectTimeout("x")
            if s.mode=="500": return Resp(503,{})
            m=s.markets[b["ticker"]]; cnt=int(float(b["count"])); px=round(float(b["price"])*100)
            if b["side"]=="bid": fillpx=round(float(m["yes_ask_dollars"])*100); ok=px>=fillpx; side="yes"; paid=fillpx   # buy YES at the ask
            else: fillpx=round(float(m["yes_bid_dollars"])*100); ok=px<=fillpx; side="no"; paid=100-fillpx            # sell YES at the bid = buy NO
            n=min(cnt,s.depth.get(b["ticker"],10**6)) if ok else 0; cost=n*paid; fee=math.ceil(0.07*n*(paid/100)*(1-paid/100)*100) if n else 0
            oid=str(uuid.uuid4())
            listed={"order_id":oid,"client_order_id":b["client_order_id"],"ticker":b["ticker"],"side":side,"action":"buy",   # as GET /portfolio/orders lists it
                    "status":"executed" if n==cnt else "canceled","fill_count_fp":"%.2f"%n,"remaining_count_fp":"0.00"}
            s.orders.append(listed); s.otime[oid]=time.time(); s.balance-=cost+fee
            if n: p=s.pos.get(b["ticker"],(0,0.0)); s.pos[b["ticker"]]=(p[0]+(n if side=="yes" else -n),p[1]+cost/100)
            o={"order_id":oid,"client_order_id":b["client_order_id"],"fill_count":"%.2f"%n,"remaining_count":"0.00","ts_ms":int(time.time()*1000)}
            if n: o["average_fill_price"]="%.4f"%(fillpx/100); o["average_fee_paid"]="%.4f"%(fee/100/n)
            if s.mode=="badavg" and n: o["average_fill_price"]="0.9900"
            if s.mode=="timeout_after": raise requests.exceptions.ReadTimeout("x")
            if s.mode=="noid": return Resp(201,{k:v for k,v in o.items() if k!="order_id"})
            if s.mode=="nofill": return Resp(201,{k:v for k,v in o.items() if k not in ("fill_count","average_fill_price","average_fee_paid")})
            return Resp(201,o)
        raise AssertionError("unexpected call %s %s"%(method,ep))
F=Fake(); live.HTTP=F
def run(f,*a):
    h=ph(); buf=io.StringIO()
    with contextlib.redirect_stdout(buf):
        try: f(*a); code=0
        except SystemExit as e: code=e.code
    assert ph()==h, "live.py changed paper.db"
    return buf.getvalue(),code
def settings(env,mirror_from=0):
    os.makedirs(os.environ["TRADEBOT_KALSHI_DIR"],exist_ok=True)
    keys={"demo":{"key_id":"ed-key-1","key_file":ED_FILE},"prod":{"key_id":"rsa-key-1","key_file":RS_FILE}}
    json.dump({"env":env,"keys":keys,"mirror_from":{"demo":mirror_from,"prod":mirror_from}},open(live.SETTINGS,"w"))
c=core.db()
SAME=object()
def paper(t,side="yes",price=0.42,n=3,version="v3",age=60,status="open",fc=0.30,slices=None,mid=None,decision=True,dec_fc=SAME):
    """A paper trade as the scan writes it: v3's forecast, the YES mid and the 24 hourly chances in obs (first snapshot
    kept), and, once the decision ledger exists, the trade's decision row (p_model = dec_fc, default fc). By default the
    hourly chances agree with the trade's side (the 6-hour filter passes): one 6-hour block 23 points above the YES mid
    for YES or 23 below it for NO, the rest 0% (an edge of about 11 points, inside the 30-point veto)."""
    if mid is None: mid=price if side=="yes" else 1-price
    if slices is None: slices=[0]*12+[max(0,min(100,round((mid+(0.23 if side=="yes" else -0.23))*100)))]+[0]*11
    if fc is not None:   # the scan logs v3's forecast for every market it trades (obs); the no-rain filter reads it
        c.execute("insert or ignore into obs(ticker,version,ts,fc,mid,market_type,slices) values(?,?,?,?,?,?,?)",(t,version,time.time()-age,fc,mid,"rain",json.dumps(slices)))
    cur=c.execute("insert into trades(ts,ticker,side,price,fair,n,cost,fee,version,status,pnl,result) values(?,?,?,?,?,?,?,?,?,?,?,?)",
                  (time.time()-age,t,side,price,0.6,n,n*price,core.fee(price,n),version,status,
                   -n*price-core.fee(price,n) if status=="settled" else None,"no" if status=="settled" else None)); pid=cur.lastrowid
    if decision and c.execute("select 1 from sqlite_master where type='table' and name='decisions'").fetchone():
        c.execute("insert into decisions(decision_id,scan_id,ts,strategy_id,mode,ticker,action,side,reason,mid,price,p_model,inputs,trade_ref) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  ("auto-%d"%pid,"auto-%d"%pid,time.time(),"forecast_alpha.rain.v3","paper",t,"TRADE_"+side.upper(),side,"TRADE",mid,price,
                   fc if dec_fc is SAME else dec_fc,json.dumps({"slices":slices}),"trades:%d"%pid))
    c.commit(); return pid
ph=lambda: hashlib.sha256(open(os.environ["PAPER_DB"],"rb").read()).hexdigest()
def rows(): return live.ldb().execute("select paper_id,ticker,side,count,limit_cents,status,fill_count,cost,fees,result,pnl,client_order_id,env,note from orders order by id").fetchall()
def row(t): return [x for x in rows() if x[1]==t][-1]
def new(t,**kw): F.markets[t]=mk(t,**{k:v for k,v in kw.items() if k in ("bid","ask","hours","status")}); return paper(t,**{k:v for k,v in kw.items() if k not in ("bid","ask","hours","status")})

# 1. signing: both key types, path without the query; key file checks; paths never depend on the current folder
for kf,kid in ((ED_FILE,"ed-key-1"),(RS_FILE,"rsa-key-1")):
    k=live.load_key(kf); cl=live.Client("demo",kid,k); cl.get("/portfolio/positions",{"limit":5})
assert F.calls[-1][1]=="/trade-api/v2/portfolio/positions" and F.calls[-1][2]=={"limit":5}
proj=os.path.join(OUT,"proj"); os.makedirs(proj,exist_ok=True); inside=os.path.join(proj,"k.txt"); open(inside,"wb").write(open(ED_FILE,"rb").read())
old=live.HERE; live.HERE=proj
try: live.load_key(inside); raise AssertionError("key inside the project must be refused")
except live.ExchangeError as e: assert "inside the project" in str(e) and proj not in str(e)
live.HERE=old
bom=os.path.join(OUT,"keys","bom.txt"); open(bom,"wb").write(b"\xef\xbb\xbf"+open(ED_FILE,"rb").read().replace(b"\n",b"\r\n")); live.load_key(bom)
for bad in ("bad.txt","missing.txt"):
    if bad=="bad.txt": open(os.path.join(OUT,"keys",bad),"w").write("hello")
    try: live.load_key(os.path.join(OUT,"keys",bad)); raise AssertionError
    except live.ExchangeError as e: assert OUT not in str(e), "error messages must not show paths"
assert live._abs("paper.db")==os.path.join(live.HERE,"paper.db") and os.path.isabs(live.LIVE_DB)
assert live.cents_for(0.427)==42 and live.cents_for(0.595)==59 and live.cents_for(0.42)==42 and live.cents_for(0.58)==58 and live.cents_for(0.07)==7
assert live.valid_key_id("a952bcbe-ec3b-4b5b-b8f9-11dae589608c") and not live.valid_key_id("-----BEGIN PRIVATE KEY-----") and not live.valid_key_id("")
for line in ED_TEXT.splitlines()+["MC4CAQAwBQYDK2VwBCIEIAbcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQR"]: assert not live.valid_key_id(line), line
for line in ED_TEXT.splitlines(): assert live.looks_like_key_text(line), "key line not caught"
for p in ("",r"C:\Users\u\.kalshi\kalshi-demo-key.txt",r"%USERPROFILE%\.kalshi\kalshi-demo-key.txt","~/k.txt",r"D:\keys\my key (1).txt"): assert not live.looks_like_key_text(p), p
print("signing ok")

# 2. not set up: nothing happens, no network; status before setup leaves the dashboard tile at "Not connected"
F.calls.clear(); out,_=run(live.mirror); assert "no Kalshi account" in out and not F.calls, out
out,_=run(live.status); assert "none yet" in out and not F.calls, out
r=subprocess.run([sys.executable,os.path.join(WORK,"dashboard.py"),"--no-open"],capture_output=True,text=True,env=dict(os.environ,PYTHONPATH=WORK),encoding="utf-8",errors="replace"); assert r.returncode==0, r.stderr
assert "Not connected" in open("dashboard.html",encoding="utf-8").read(), "tile before setup"

# 3. demo copy of a paper rain trade; temperature, old, v2 and settled trades are ignored; never twice
settings("demo")
p1=new("KXRAINNYC-26OCT15-T0"); new("KXHIGHNY-26OCT15-T60"); new("KXRAINCHI-26OCT15-T0",age=13*3600)
new("KXRAINMIA-26OCT15-T0",version="v2"); new("KXRAINSEA-26OCT15-T0",status="settled")
out,_=run(live.mirror); P=F.posts(); assert len(P)==1, out
b=P[0][3]; pts=int(c.execute("select ts from trades where id=?",(p1,)).fetchone()[0])
assert b["ticker"]=="KXRAINNYC-26OCT15-T0" and b["side"]=="bid" and b["count"]=="3.00" and b["price"]=="0.4200" and b["client_order_id"]=="tb-demo-%d-%d"%(p1,pts), b
assert P[0][1]=="/trade-api/v2/portfolio/events/orders", "V2 order endpoint (the old one answers HTTP 410)"
assert P[0][5]=="external-api.demo.kalshi.co"
r=row("KXRAINNYC-26OCT15-T0"); assert r[5]=="executed" and r[6]==3 and abs(r[7]-1.26)<1e-9 and abs(r[8]-0.06)<1e-9, r
out,_=run(live.mirror); assert len(F.posts())==1 and "no new paper rain trades" in out, out
print("copy ok")

# 4. price moved up, NO side, market day begun, not listed, closed market, missing status, sub-cent paper price
t="KXRAINBOS-26OCT15-T0"; new(t,ask=0.45,price=0.42)
t2="KXRAINDEN-26OCT15-T0"; new(t2,bid=0.40,side="no",price=0.60,n=2)
t3="KXRAINLAX-26OCT15-T0"; new(t3,hours=10)
paper("KXRAINPHX-26OCT15-T0")
t5="KXRAINAUS-26OCT15-T0"; new(t5,status="closed")
t6="KXRAINELP-26OCT15-T0"; new(t6,status=None)
t7="KXRAINBUF-26OCT15-T0"; new(t7,ask=0.42,price=0.427)          # paper paid 42.7c: the limit must be 42c, not 43c
out,_=run(live.mirror)
assert row(t)[5]=="skipped" and "price moved" in row(t)[13]
b2=[p for p in F.posts() if p[3]["ticker"]==t2][0][3]   # NO at 60c = sell YES at no less than 40c, opening a NO position
assert row(t2)[5]=="executed" and row(t2)[4]==60 and row(t2)[2]=="no" and b2["side"]=="ask" and b2["price"]=="0.4000", b2
assert abs(row(t2)[7]-1.20)<1e-9 and abs(row(t2)[8]-0.04)<1e-9 and F.pos[t2][0]==-2, (row(t2),F.pos[t2])
assert row(t3)[5]=="skipped" and row("KXRAINPHX-26OCT15-T0")[5]=="skipped" and row(t5)[5]=="skipped" and row(t6)[5]=="skipped", out
assert row(t7)[5]=="executed" and [p for p in F.posts() if p[3]["ticker"]==t7][0][3]["price"]=="0.4200", out
assert len(F.posts())==3, out
print("skips ok")

# 5. the cap uses Kalshi's own exposure (resting buys too); cash; missing fields and exchange errors stop everything
assert live.MAX_AT_RISK==50.0 and live.STAKE==56.0 and abs(live.DAILY_STOP-5.6)<1e-9 and live.FAV_CAP_MODE=="account"   # since 2027-01-02 (his $40 deposit): stops on $56, favorites' cap follows the account
# the checks below were written for the $25 stake and the fixed cap: run them on those values; the new ones are checked at the end
SHIP_SINCE=live.STAKE_SINCE
live.STAKE=25.0; live.DAILY_STOP=live.DAILY_LOSS_LIMIT*25.0; live.FAV_CAP_MODE="fixed"; live.STAKE_SINCE=0.0
F.set_total(live.COPY_MAX_AT_RISK-0.5); t="KXRAINDCA-26OCT15-T0"; new(t,n=5)
out,_=run(live.mirror); assert row(t)[5]=="executed" and row(t)[3]==1, (out,row(t))
F.set_total(live.COPY_MAX_AT_RISK-0.1); t="KXRAINATL-26OCT15-T0"; new(t)
out,_=run(live.mirror); assert row(t)[5]=="skipped" and "no room" in out, out
F.set_total(None); F.balance=30; t="KXRAINHOU-26OCT15-T0"; new(t)   # the fake's balance is in cents: $0.30 of cash
out,_=run(live.mirror); assert row(t)[5]=="skipped" and "cash $0.30" in row(t)[13], (out,row(t))
F.balance=100000
cl,_=live.client(); base=live.at_risk(cl)
F.orders.append({"order_id":"u1","client_order_id":"mine-1","ticker":"KXOTHER","side":"no","action":"buy","status":"resting","remaining_count":2,"no_price":40,"yes_price":60})
assert abs(live.at_risk(cl)-base-0.80)<1e-9, "resting buy orders count toward the cap"
F.orders.pop()
t="KXRAINPHL-26OCT15-T0"; new(t); n0=len(F.posts())
for setup_fail in ("get","rename"):
    if setup_fail=="get": F.fail_get={"/portfolio/positions"}
    else: F.rename=True
    out,_=run(live.mirror); assert len(F.posts())==n0 and "could not read the account" in out and not [x for x in rows() if x[1]==t], out
    F.fail_get=set(); F.rename=False
out,_=run(live.mirror); assert row(t)[5]=="executed", out
t="KXRAINRIC-26OCT15-T0"; new(t,n=4); F.depth[t]=1
out,_=run(live.mirror); assert row(t)[5]=="partial" and row(t)[6]==1 and row(t)[3]==4 and abs(row(t)[7]-0.42)<1e-9, (out,row(t))   # partial fill: 1 of 4
F.mode="badavg"; t="KXRAINMEM-26OCT15-T0"; new(t); out,_=run(live.mirror); F.mode=None   # an average price above the limit is not believed
assert abs(row(t)[7]-1.26)<1e-9 and "did not fit the limit" in row(t)[13], row(t)
print("cap ok")
# Sections 6 to 12's demo orders test other rules and leave many test orders open on the fake account; with the real $10 cap they
# would be skipped for "no room" before reaching the rule under test. They run under a larger TEST-ONLY cap (the old
# $50), restored to live.py's own value in section 12, after its demo test orders (the cap itself is tested above
# with the real value, and again in section 12).
REAL_CAP=live.MAX_AT_RISK; live.MAX_AT_RISK=50.0; assert live.COPY_MAX_AT_RISK==10.0; live.COPY_MAX_AT_RISK=50.0   # copy tests below were written for a $50 room

# 6. rejected, unknown (answer lost after Kalshi placed it), unknown (never arrived), 5xx, incomplete answers, a crash mid-send
F.mode="reject"; t="KXRAINSFO-26OCT15-T0"; new(t); out,_=run(live.mirror)
assert row(t)[5]=="rejected" and "?" in row(t)[13] and all(ord(ch)<128 for ch in out), out   # non-ASCII error text is made printable
F.mode=None; n0=len(F.posts()); run(live.mirror); assert len(F.posts())==n0
F.mode="timeout_after"; t="KXRAINMSP-26OCT15-T0"; new(t); t_b="KXRAINSAT-26OCT15-T0"; new(t_b)
out,_=run(live.mirror); assert row(t)[5]=="unknown" and not [x for x in rows() if x[1]==t_b], out   # stops after an unknown
F.mode=None; out,_=run(live.mirror); assert row(t)[5]=="executed" and row(t_b)[5]=="executed", out
assert sum(1 for o in F.orders if o["ticker"]==t)==1, "an unknown order must never be sent again"
for mode in ("noid","nofill"):
    F.mode=mode; t="KXRAINOMA-26OCT15-T0" if mode=="noid" else "KXRAINBNA-26OCT15-T0"; new(t); out,_=run(live.mirror); F.mode=None
    assert row(t)[5]=="unknown" and "incomplete" in out, out
    out,_=run(live.mirror); assert row(t)[5]=="executed" and row(t)[6]==3, out
# an answer with fills but no cost or fee fields is stored at limit x fills plus the fee formula, never $0
L=live.ldb(); rid=L.execute("insert into orders(ts,env,ticker,side,count,limit_cents,client_order_id,status) values(?,?,?,?,?,?,?,?)",(time.time(),"demo","KXNOCOST","yes",3,42,"tb-demo-x-2","sending")).lastrowid; L.commit()
live.record(L,rid,{"order_id":"z","status":"executed","fill_count":3})
r=L.execute("select cost,fees from orders where id=?",(rid,)).fetchone(); assert abs(r[0]-1.26)<1e-9 and abs(r[1]-0.06)<1e-9, r
L.execute("update orders set status='not placed',fill_count=0 where id=?",(rid,)); L.commit()
# an order found later through GET: its average price is not trusted (unverified for V2 orders), cost at the limit
rid=L.execute("insert into orders(ts,env,ticker,side,count,limit_cents,client_order_id,status) values(?,?,?,?,?,?,?,?)",(time.time(),"demo","KXNOCOST2","no",3,60,"tb-demo-x-3","sending")).lastrowid; L.commit()
x=live.record(L,rid,{"order_id":"z","fill_count_fp":"3.00","average_fill_price":"0.5800"})
assert abs(L.execute("select cost from orders where id=?",(rid,)).fetchone()[0]-1.80)<1e-9 and abs(x-1.80-live.fee(0.6,3))<1e-9
# a fractional fill from the V2 answer is kept as a fraction and marked partial; a $0 price never lowers the money counted
rid=L.execute("insert into orders(ts,env,ticker,side,count,limit_cents,client_order_id,status) values(?,?,?,?,?,?,?,?)",(time.time(),"demo","KXFRAC","yes",3,50,"tb-demo-x-4","sending")).lastrowid; L.commit()
x=live.record(L,rid,{"order_id":"z","fill_count":"1.37","average_fill_price":"0.0000","average_fee_paid":"0.0000"},v2=True)
r=L.execute("select status,fill_count from orders where id=?",(rid,)).fetchone(); assert r==("partial",1.37) and x>=1.37*0.5, (r,x)
L.execute("update orders set status='not placed',fill_count=0 where id in (select id from orders where ticker in ('KXNOCOST2','KXFRAC'))"); L.commit()
F.mode="timeout_before"; t="KXRAINPDX-26OCT15-T0"; new(t); run(live.mirror); F.mode=None
L=live.ldb(); L.execute("insert into orders(ts,env,ticker,side,count,limit_cents,client_order_id,status) values(?,?,?,?,?,?,?,?)",(time.time(),"demo","KXRAINCRASH","yes",1,50,"tb-demo-x-1","sending")); L.commit()
out,_=run(live.mirror); assert "2 earlier order(s) have an unknown outcome" in out, out
real=live.now; live.now=lambda: real()+1801; F.check_ts=False
out,_=run(live.sync); live.now=real; F.check_ts=True
assert row(t)[5]=="not placed" and row("KXRAINCRASH")[5]=="not placed", out
F.mode="500"; t="KXRAINDTW-26OCT15-T0"; new(t); run(live.mirror); F.mode=None
assert row(t)[5]=="unknown"
out,_=run(live.sync); assert row(t)[5]=="unknown", out   # not on Kalshi yet, under 30 minutes: stays unknown
live.ldb().execute("update orders set status='not placed' where ticker=?",(t,)).connection.commit()
# answer lost, order not listed by Kalshi, but a position exists: recorded from the position, not as "not placed"
F.mode="timeout_after"; t="KXRAINCLT-26OCT15-T0"; new(t); run(live.mirror); F.mode=None; F.hide_orders=True
live.now=lambda: real()+1801; F.check_ts=False; out,_=run(live.sync); live.now=real; F.check_ts=True; F.hide_orders=False
assert row(t)[5]=="filled (from position)" and row(t)[6]==3, (out,row(t))
print("unknown outcomes ok")

# 7. one bot order per market even if live.db loses rows (restored backup), checked on Kalshi; place() re-checks everything
t="KXRAINTUL-26OCT15-T0"; pt=new(t); run(live.mirror); assert row(t)[5]=="executed"; n0=len(F.posts())
live.ldb().execute("delete from orders where ticker=?",(t,)).connection.commit()
out,_=run(live.mirror); assert len(F.posts())==n0 and row(t)[5]=="skipped" and "already has a bot order" in row(t)[13], out
live.ldb().execute("delete from orders where ticker=?",(t,)).connection.commit(); F.hide_orders=True
out,_=run(live.mirror); F.hide_orders=False; assert len(F.posts())==n0 and "already holds" in row(t)[13], out
cl,_=live.client(); L=live.ldb(); t="KXRAINABQ-26OCT15-T0"; pid=new(t,n=2)
for args,why in (((t,"yes",3,42),"more contracts"),((t,"yes",2,43),"higher price"),((t,"no",2,42),"other side"),(("KXRAINNYC-26OCT15-T0","yes",2,42),"other market")):
    try: live.place(cl,L,"demo",pid,*args,note="x"); raise AssertionError(why)
    except live.ExchangeError as e: assert "does not match" in str(e), e
tid=new("KXHIGHDEN-26OCT15-T50")
try: live.place(cl,L,"demo",tid,"KXHIGHDEN-26OCT15-T50","yes",1,42,note="x"); raise AssertionError("temperature")
except live.ExchangeError: pass
try: live.place(cl,L,"demo",None,t,"yes",2,42,note="x"); raise AssertionError("no paper trade")
except live.ExchangeError: pass
assert len(F.posts())==n0
print("duplicates ok")

# 8. settlement and P&L
F.markets["KXRAINNYC-26OCT15-T0"]["result"]="yes"; F.markets["KXRAINDEN-26OCT15-T0"]["result"]="yes"
out,_=run(live.sync)
assert abs(row("KXRAINNYC-26OCT15-T0")[10]-(3-1.26-0.06))<1e-9 and abs(row("KXRAINDEN-26OCT15-T0")[10]-(0-1.2-0.04))<1e-9, out
assert "mismatch" not in out, out   # every open market's Kalshi position agrees with the ledger
# a fill the ledger does not know about (or a manual trade) stops new orders until positions agree again
F.pos["KXRAINDCA-26OCT15-T0"]=(F.pos["KXRAINDCA-26OCT15-T0"][0]+2,F.pos["KXRAINDCA-26OCT15-T0"][1]+0.84)
out,_=run(live.sync); assert "WARNING position mismatch" in out and "KXRAINDCA-26OCT15-T0: Kalshi 3, ledger 1" in out, out
t="KXRAINLIT-26OCT15-T0"; new(t); n0=len(F.posts()); out,_=run(live.mirror); assert "position mismatch" in out and len(F.posts())==n0, out
F.pos["KXRAINDCA-26OCT15-T0"]=(F.pos["KXRAINDCA-26OCT15-T0"][0]-2,F.pos["KXRAINDCA-26OCT15-T0"][1]-0.84)
out,_=run(live.sync); assert "agree with the ledger again" in out, out
out,_=run(live.mirror); assert row(t)[5]=="executed", out
# the position check fails closed when Kalshi's answer lacks the fields (a NO copy is a YES sell)
F.badpos=True
try: live.holding(live.client()[0],"KXRAINDCA-26OCT15-T0"); raise AssertionError("holding() must fail closed")
except live.ExchangeError: pass
F.badpos=False
# Kalshi's scalar and void settlements (2026-11-06): the order closes with Kalshi's value, so its loss reaches the daily
# stop and the drawdown pause and its cost stops counting as at risk; an unreadable value leaves it open, with a warning
t="KXRAINDCA-26OCT15-T0"; r0=row(t); assert r0[6]>0 and r0[9] is None, r0
risk0=live.local_at_risk(L,"demo"); day0=live.day_pnl(L,"demo")
F.markets[t].update(status="finalized",result="scalar")   # no value yet
out,_=run(live.sync); assert row(t)[9] is None and "no usable settlement value; left open" in out, out
F.markets[t]["settlement_value_dollars"]="0.0100"
out,_=run(live.sync); r1=row(t)
side=r1[2]; exp=round(r1[6]*(0.01 if side=="yes" else 0.99)-r1[7]-r1[8],4)
assert r1[9]=="scalar" and abs(r1[10]-exp)<1e-9, (r1, exp, out)
assert abs(live.local_at_risk(L,"demo")-(risk0-r1[7]-r1[8]))<1e-9 and abs(live.day_pnl(L,"demo")-(day0+exp))<1e-9
t2="KXRAINLIT-26OCT15-T0"; r2=row(t2); assert r2[6]>0 and r2[9] is None, r2
F.markets[t2].update(status="finalized",result="void")
out,_=run(live.sync); r2=row(t2); assert r2[9]=="void" and abs(r2[10]+r2[8])<1e-9, (r2, out)
print("settle ok")

# 8b. the user's no-rain filter (2026-11-06): a NO copy is skipped when v3 itself says rain 50%+, or when its forecast
# cannot be read (fail closed); YES copies and NO copies under 50% go ahead; place() blocks it too, so no caller can skip it
cases=(("KXRAINF1-26OCT15-T0","no",0.67,"skipped"),("KXRAINF2-26OCT15-T0","no",0.50,"skipped"),("KXRAINF3-26OCT15-T0","no",None,"skipped"),
       ("KXRAINF4-26OCT15-T0","no",0.49,"executed"),("KXRAINF5-26OCT15-T0","yes",0.90,"executed"))
ids={}
for t,side,fc,_ in cases:
    ids[t]=new(t,side=side,price=0.60 if side=="no" else 0.42,n=1,fc=fc)
out,_=run(live.mirror)
for t,side,fc,want in cases:
    assert row(t)[5]==want, (t,row(t),out)
assert "no-rain filter: v3 itself says rain 67%" in row("KXRAINF1-26OCT15-T0")[13] and "could not be read" in row("KXRAINF3-26OCT15-T0")[13], out
n0=len(F.posts()); out,_=run(live.mirror); assert len(F.posts())==n0, "a skipped copy is never retried"
t="KXRAINF6-26OCT15-T0"; pid=new(t,side="no",price=0.60,n=1,fc=0.80)
try: live.place(live.client()[0],live.ldb(),"demo",pid,t,"no",1,60,note="x"); raise AssertionError("place() must apply the filter")
except live.ExchangeError as e: assert "order blocked: no-rain filter" in str(e), e
assert len(F.posts())==n0
out,_=run(live.status); assert "Filter: 'no rain' paper bets are not copied when v3 itself says rain 50% or more" in out, out
# the trade's own decision row (written with the trade) wins over an older first snapshot in obs
import audit
audit.ensure(c)
for t,fc_obs,fc_dec in (("KXRAINF7-26OCT15-T0",0.30,0.70),("KXRAINF8-26OCT15-T0",0.70,0.30)):
    pid=new(t,side="no",price=0.60,n=1,fc=fc_obs,dec_fc=fc_dec)
    assert abs(live.v3_forecast(t,pid)-fc_dec)<1e-12 and abs(live.v3_forecast(t)-fc_obs)<1e-12
# while the ledger exists, a NO trade without its decision row, or with an empty forecast in it, is not copied (review)
t9="KXRAINF9-26OCT15-T0"; new(t9,side="no",price=0.60,n=1,fc=0.20,decision=False)   # obs says 20%, but no decision row
t10="KXRAINFA-26OCT15-T0"; pid10=new(t10,side="no",price=0.60,n=1,fc=0.20,dec_fc=None)
out,_=run(live.mirror)
assert row("KXRAINF7-26OCT15-T0")[5]=="skipped" and row("KXRAINF8-26OCT15-T0")[5]=="executed", out
assert row(t9)[5]=="skipped" and row(t10)[5]=="skipped" and "could not be read" in row(t9)[13] and "could not be read" in row(t10)[13], out
t="KXRAINFB-26OCT15-T0"; pid=new(t,side="no",price=0.60,n=1,fc=0.20,dec_fc=0.55)
n0=len(F.posts())
try: live.place(live.client()[0],live.ldb(),"demo",pid,t,"no",1,60,note="x"); raise AssertionError("place() must read the decision row")
except live.ExchangeError as e: assert "says rain 55%" in str(e), e
assert len(F.posts())==n0
print("no-rain filter ok")

# 8c. the 6-hour filter (built 2026-11-07, shipped OFF by the user's choice; tested here switched on, then off again): a copy only when v3's hours in 6-hour blocks (PLAN9's v3-6h) give the paper
# bot's own 8-point edge on the same side, against the price paid, from the trade's own decision row; fails closed
assert live.AGREE_6H is False, "shipped off: the user's choice of 2026-11-07 22:11"
live.AGREE_6H=True
import importlib.util
_path=list(sys.path)
spec=importlib.util.spec_from_file_location("plan9_for_test",os.path.join(WORK,"research","plan9.py")); p9=importlib.util.module_from_spec(spec); spec.loader.exec_module(p9)
sys.path[:]=_path
import random
rng=random.Random(7)
for _ in range(2000):   # the same number as PLAN9's frozen definition (read-only import), on random hours
    h=[rng.choice((0,0,5,10,20,30,40,50,60,70,80,90,100,rng.uniform(0,100))) for _ in range(24)]
    assert abs(live.six_hour(h)-p9.v3_6h(p9.chances(json.dumps(h))))<1e-12, h
assert live.six_hour([0]*24)==0.01 and live.six_hour([100]*24)==0.99 and abs(live.six_hour([30]*24)-(1-0.7**4))<1e-12
assert abs(live.six_hour(json.dumps([0]*12+[50]+[0]*11))-0.5)<1e-12
for bad in ([0]*23,[0]*25,[0]*23+[True],[0]*23+[float("nan")],[0]*23+[101],[0]*23+[-1],[0]*23+["5"],[0]*23+[None],"not json",None,{"a":1}):
    assert live.six_hour(bad) is None, bad
def tr(t,**kw):   # a market whose live price still lets the copy fill at the paper price
    p=kw.get("price",0.42)
    F.markets[t]=mk(t,bid=p-0.02,ask=p) if kw.get("side","yes")=="yes" else mk(t,bid=1-p,ask=1-p+0.02)
    return paper(t,n=1,**kw)
cases=(("KXRAING1-26OCT15-T0",dict(side="yes",price=0.31,mid=0.30,slices=[0]*12+[50]+[0]*11),"executed"),   # v3-6h 50%: +9 points
       ("KXRAING2-26OCT15-T0",dict(side="yes",price=0.33,mid=0.30,slices=[0]*12+[50]+[0]*11),"skipped"),    # +7 points: not enough
       ("KXRAING3-26OCT15-T0",dict(side="no",price=0.60,mid=0.40,fc=0.30,slices=[30]*24),"skipped"),        # v3 30%, but v3-6h 76%
       ("KXRAING4-26OCT15-T0",dict(side="no",price=0.60,mid=0.40,fc=0.30,slices=[0]*12+[17]+[0]*11),"executed"),     # v3-6h 17%: +11.5 points
       ("KXRAING5-26OCT15-T0",dict(side="yes",slices=[50]*23),"skipped"),                                  # 23 hours: unreadable
       ("KXRAING6-26OCT15-T0",dict(side="yes",decision=False),"skipped"))                                  # no decision row
line_ok=(live.BLEND*0.5+(1-live.BLEND)*0.30)-0.32>=live.MIN_EDGE   # exactly at the 8-point line: decided as strategy.scan does
cases+=(("KXRAING9-26OCT15-T0",dict(side="yes",price=0.32,mid=0.30,slices=[0]*12+[50]+[0]*11),"executed" if line_ok else "skipped"),
        ("KXRAINGV-26OCT15-T0",dict(side="yes",price=0.10,mid=0.10,slices=[0]*12+[50]+[0]*11),"skipped"),   # +20 points, but 40 from the mid: the veto
        ("KXRAINGW-26OCT15-T0",dict(side="yes",price=0.20,mid=0.20,slices=[0]*12+[50]+[0]*11),"executed" if abs(0.5-0.20)<=live.VETO_MAX_GAP+1e-9 else "skipped"),   # 30 points: at the veto's line, decided as strategy.scan does
        ("KXRAINGX-26OCT15-T0",dict(side="yes",price=0.19,mid=0.19,slices=[0]*12+[50]+[0]*11),"skipped"),   # 31 points: vetoed
        ("KXRAINGH-26OCT15-T0",dict(side="yes",slices=[10**400]+[0]*23),"skipped"))                        # an integer too large for a float
ids={}
for t,kw,_ in cases: ids[t]=tr(t,**kw)
# the decision row wins over an older first snapshot in obs (both ways)
for t,obs_sl,dec_sl in (("KXRAINGO-26OCT15-T0",[30]*24,[0]*12+[17]+[0]*11),("KXRAINGP-26OCT15-T0",[0]*12+[17]+[0]*11,[30]*24)):
    c.execute("insert into obs(ticker,version,ts,fc,mid,market_type,slices) values(?,?,?,?,?,?,?)",(t,"v3",time.time()-999,0.30,0.40,"rain",json.dumps(obs_sl)))
    ids[t]=tr(t,side="no",price=0.60,mid=0.40,fc=0.30,slices=dec_sl)
t7="KXRAING7-26OCT15-T0"; pid7=tr(t7,side="yes",decision=False)   # its decision row names the other side
c.execute("insert into decisions(decision_id,scan_id,ts,strategy_id,mode,ticker,action,side,reason,mid,price,p_model,inputs,trade_ref) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
          ("d-"+t7,"s1",time.time(),"forecast_alpha.rain.v3","paper",t7,"TRADE_NO","no","TRADE",0.42,0.58,0.30,json.dumps({"slices":[50]*24}),"trades:%d"%pid7))
t8="KXRAING8-26OCT15-T0"; pid8=tr(t8,side="yes",decision=False)   # its decision row has no inputs
c.execute("insert into decisions(decision_id,scan_id,ts,strategy_id,mode,ticker,action,side,reason,mid,price,p_model,inputs,trade_ref) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
          ("d-"+t8,"s1",time.time(),"forecast_alpha.rain.v3","paper",t8,"TRADE_YES","yes","TRADE",0.42,0.42,0.30,None,"trades:%d"%pid8)); c.commit()
out,_=run(live.mirror)
for t,_,want in cases: assert row(t)[5]==want, (t,row(t),out)
assert row(t7)[5]=="skipped" and row(t8)[5]=="skipped", out
assert row("KXRAINGO-26OCT15-T0")[5]=="executed" and row("KXRAINGP-26OCT15-T0")[5]=="skipped", out
assert "the bot's veto" in row("KXRAINGV-26OCT15-T0")[13] and "could not be read" in row("KXRAINGH-26OCT15-T0")[13], out
assert "6-hour filter: v3's hours in 6-hour blocks say rain 50%, an edge of +7.0 points on YES at 33c" in row("KXRAING2-26OCT15-T0")[13], row("KXRAING2-26OCT15-T0")
assert "say rain 76%" in row("KXRAING3-26OCT15-T0")[13] and "could not be read" in row("KXRAING5-26OCT15-T0")[13], out
assert "could not be read" in row("KXRAING6-26OCT15-T0")[13] and "could not be read" in row(t7)[13] and "could not be read" in row(t8)[13], out
assert all(r[5]!="skipped" or "6-hour filter" in r[13] for r in rows() if r[1].startswith("KXRAING")), "only the 6-hour filter skipped these"
# place() applies it too, so no caller can skip it; the no-rain filter still comes first
t="KXRAINGA-26OCT15-T0"; pid=tr(t,side="no",price=0.60,mid=0.40,fc=0.30,slices=[30]*24); n0=len(F.posts())
try: live.place(live.client()[0],live.ldb(),"demo",pid,t,"no",1,60,note="x"); raise AssertionError("place() must apply the 6-hour filter")
except live.ExchangeError as e: assert "order blocked: 6-hour filter" in str(e), e
t="KXRAINGB-26OCT15-T0"; pid=tr(t,side="no",price=0.60,mid=0.40,fc=0.55,slices=[30]*24)
try: live.place(live.client()[0],live.ldb(),"demo",pid,t,"no",1,60,note="x"); raise AssertionError("place() must apply the no-rain filter")
except live.ExchangeError as e: assert "order blocked: no-rain filter" in str(e), e
assert len(F.posts())==n0
# without the decision ledger (an old paper.db), the scan's log gives the mid and the hours, and the trade its price
import sqlite3
old=os.path.join(OUT,"old_paper.db"); o=sqlite3.connect(old)
o.execute("create table obs(ticker text,version text,mid real,slices text)"); o.execute("create table trades(id integer primary key,ticker text,side text,price real)")
o.execute("insert into obs values('KXRAINH1-26OCT15-T0','v3',0.30,?)",(json.dumps([0]*12+[50]+[0]*11),)); o.execute("insert into trades values(1,'KXRAINH1-26OCT15-T0','yes',0.31)")
o.execute("insert into trades values(2,'KXRAINH2-26OCT15-T0','yes',0.31)"); o.commit(); o.close()
real_paper=live.PAPER; live.PAPER=old
assert live.trade_inputs("KXRAINH1-26OCT15-T0","yes",1)==(0.30,0.31,json.dumps([0]*12+[50]+[0]*11)) and live.agree_reason("KXRAINH1-26OCT15-T0","yes",1) is None
assert live.trade_inputs("KXRAINH1-26OCT15-T0","no",1) is None and live.trade_inputs("KXRAINH2-26OCT15-T0","yes",2) is None   # wrong side; no log row
assert live.trade_inputs("KXRAINH1-26OCT15-T0","yes",None) is None and "could not be read" in live.agree_reason("KXRAINH1-26OCT15-T0","maybe",1)
live.PAPER=real_paper
# the switch: with AGREE_6H off, the same skipped trade would be copied (only the user can change it)
real_agree=live.agree_reason; live.agree_reason=lambda *a: (_ for _ in ()).throw(RecursionError("deep"))
assert "could not be checked (RecursionError)" in live.filter_reason("KXRAING1-26OCT15-T0","yes",ids["KXRAING1-26OCT15-T0"]); live.agree_reason=real_agree
live.AGREE_6H=False; assert live.filter_reason("KXRAING2-26OCT15-T0","yes",ids["KXRAING2-26OCT15-T0"]) is None; live.AGREE_6H=True
assert live.filter_reason("KXRAING2-26OCT15-T0","yes",ids["KXRAING2-26OCT15-T0"])
out,_=run(live.status); assert "Filter: a paper bet is copied only if v3's hours in 6-hour blocks also give the bot's 8-point edge on the same side, within its 30-point veto" in out and "End rule:" in out, out
live.AGREE_6H=False   # as shipped: the same trade is copied, and status says the check is off
assert live.filter_reason("KXRAING2-26OCT15-T0","yes",ids["KXRAING2-26OCT15-T0"]) is None
out,_=run(live.status); assert "the 6-hour check is off" in out and "6-hour blocks also give" not in out, out
assert "End rule: on real money, a 25% drawdown" in out and "%%" not in out, out   # no unformatted percent signs
t="KXRAINGZ-26OCT15-T0"; tr(t,side="no",price=0.60,mid=0.40,fc=0.30,slices=[30]*24); out,_=run(live.mirror); assert row(t)[5]=="executed", out
print("6-hour filter ok")

# 9. daily loss stop ($2.50) and drawdown pause
L=live.ldb(); L.execute("insert into orders(ts,env,ticker,side,count,limit_cents,status,fill_count,cost,fees,result,pnl,settled_ts) values(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (time.time(),"demo","X1","yes",1,50,"executed",1,3,0,"no",-3.0,time.time())); L.commit()
t="KXRAINJAX-26OCT15-T0"; new(t); n0=len(F.posts()); out,_=run(live.mirror); assert "daily loss stop" in out and len(F.posts())==n0, out
L.execute("update orders set settled_ts=? where ticker='X1'",(time.time()-3*86400,)); L.execute("insert into orders(ts,env,ticker,side,count,limit_cents,status,fill_count,cost,fees,result,pnl,settled_ts) values(?,?,?,?,?,?,?,?,?,?,?,?,?)",
          (time.time(),"demo","X2","yes",1,50,"executed",1,4,0,"no",-4.0,time.time()-2*86400)); L.commit()
v,p,paused=live.value_track(L,"demo"); assert paused and p>=25, (v,p)
out,_=run(live.mirror); assert "drawdown pause" in out and "TRIAL ENDED" not in out and "ends the real-money trial" not in out, out
assert L.execute("select count(*) from events where kind in ('trial_end','lock')").fetchone()[0]==0, "a demo drawdown never locks real money"
live.event(L,"demo","resume"); assert not live.value_track(L,"demo")[2]
out,_=run(live.mirror); assert row(t)[5]=="executed", out
print("stops ok")

# 10. KILL file
t="KXRAINMCI-26OCT15-T0"; new(t); open("KILL","w").close(); n0=len(F.posts())
out,_=run(live.mirror); assert "KILL" in out and len(F.posts())==n0; os.remove("KILL")
# KILL.txt in the tradebot folder stops orders even when started from another folder; place() refuses on its own
home=os.path.join(OUT,"kill_home"); os.makedirs(home,exist_ok=True); real_here=core.HERE; core.HERE=home; os.chdir(os.path.join(OUT,"keys"))
open(os.path.join(home,"KILL.txt"),"w").close()
out,_=run(live.mirror); assert "KILL" in out and len(F.posts())==n0, out
td="KXRAINDSM-26OCT15-T0"; pid=new(td)
try: live.place(live.client()[0],live.ldb(),"demo",pid,td,"yes",1,42,note="x"); raise AssertionError("place() must refuse while the kill switch is on")
except live.ExchangeError as e: assert "KILL" in str(e), e
out,code=run(live.demo_order); assert code and len(F.posts())==n0, (out,code)
os.remove(os.path.join(home,"KILL.txt")); core.HERE=real_here; os.chdir(OUT)
# a kill file created while mirror is running stops the orders after it
t1="KXRAINBUF-26OCT15-T0"; t2="KXRAINALB-26OCT15-T0"; new(t1); new(t2); n0=len(F.posts()); orig=F.request
def hook(method,*a,**kw):
    r=orig(method,*a,**kw)
    if method=="POST": open("KILL","w").close()
    return r
F.request=hook
out,_=run(live.mirror); del F.request; os.remove("KILL")
assert len(F.posts())==n0+1 and "KILL file appeared" in out, out
print("kill ok")

# 11. real money: locked before the stop date, locked without an unlock, unlock needs a person, lock works again,
#     and restoring an old live.db cannot undo a later lock
settings("prod"); real_today=live.today; F.calls.clear()
live.today=lambda: date(2026,11,10); out,_=run(live.mirror); assert "locked until 2026-11-11" in out and not F.calls, out
live.today=lambda: date(2026,11,11); out,_=run(live.mirror); assert "run .\\run live unlock" in out and not F.calls, out
real_inter=live.interactive; live.interactive=lambda: False; out,code=run(live.unlock); assert code and "typed by you" in str(code), code
live.today=lambda: date(2026,11,10); live.interactive=lambda: True; out,code=run(live.unlock); assert code and "locked until" in str(code), code
live.today=lambda: date(2026,11,11)
import builtins; answers=iter(["wrong"]); builtins.input=lambda prompt="": next(answers)
out,code=run(live.unlock); assert code and "Not unlocked" in str(code) and "GATE" in out, (out,code)
answers=iter(["UNLOCK REAL MONEY"]); out,code=run(live.unlock); assert not code and "Unlocked" in out and "did NOT pass" in out, (out,code)
assert json.load(open(live.SETTINGS)).get("prod_unlock")
out,_=run(live.mirror); assert not F.posts() and "no new paper rain trades" in out, out   # trades from before the unlock are not copied
t="KXRAINSLC-26OCT15-T0"; new(t,age=0); out,_=run(live.mirror)
P=F.posts(); assert len(P)==1 and P[0][5]=="api.elections.kalshi.com" and P[0][3]["client_order_id"].split("-")[1]=="prod", out
run(live.lock); t="KXRAINOKC-26OCT15-T0"; new(t,age=0); out,_=run(live.mirror); assert len(F.posts())==1 and "unlock" in out, out
live.ldb().execute("delete from events where kind='lock'").connection.commit()   # as if an old live.db (before the lock) were restored
out,_=run(live.mirror); assert len(F.posts())==1 and "locked" in out, out
try: live.place(live.client()[0],live.ldb(),"prod",None,t,"yes",1,42,note="x"); raise AssertionError("place() must re-check the lock")
except live.ExchangeError as e: assert "locked" in str(e)
live.today=real_today
print("real-money locks ok")

# 11b. the user's end rule (2026-11-07): on real money the 25% drawdown ends the trial: real money locks again (once per
#      pause), restarting needs both typed commands (resume and unlock); a failed lock still leaves the pause in charge
live.today=lambda: date(2026,11,11); L=live.ldb()
F.pos.clear(); F.extra=0.0   # room under the cap: the shared fake holds every earlier section's positions
def ends(): return L.execute("select count(*) from events where env='prod' and kind='trial_end'").fetchone()[0]
answers=iter(["UNLOCK REAL MONEY"]); out,code=run(live.unlock); assert not code and "Unlocked" in out and "trial ENDED" not in out and "a 25% drawdown ends the trial" in out, (out,code)
L.execute("insert into orders(ts,env,ticker,side,count,limit_cents,status,fill_count,cost,fees,result,pnl,settled_ts) values(?,?,?,?,?,?,?,?,?,?,?,?,?)",
          (time.time(),"prod","X3","yes",1,50,"executed",1,7,0,"no",-7.0,time.time()-2*86400)); L.commit()   # value $18 < 75% of $25
assert live.value_track(L,"prod")[2] and live.unlocked(L) and ends()==0
t="KXRAINEND1-26OCT15-T0"; new(t,age=0); n0=len(F.posts())
real_save=live.save_settings; live.save_settings=lambda s: (_ for _ in ()).throw(PermissionError("denied"))
real_event=live.event; live.event=lambda *a,**k: (_ for _ in ()).throw(live.sqlite3.OperationalError("disk I/O error"))
out,_=run(live.mirror); live.event=real_event   # neither lock could be written: the pause still stops it; tried again next run
assert "WARNING: could not lock real money" in out and "drawdown pause" in out and len(F.posts())==n0 and ends()==0, out
out,_=run(live.mirror); live.save_settings=real_save   # only the settings file fails: live.db's lock alone holds (review)
assert "REAL-MONEY TRIAL ENDED" in out and "could not write the settings file (PermissionError)" in out and "run .\\run live lock to clear" in out and len(F.posts())==n0 and ends()==1, out
assert json.load(open(live.SETTINGS)).get("prod_unlock") and not live.unlocked(L)
run(live.lock); assert json.load(open(live.SETTINGS)).get("prod_unlock") is None
out,_=run(live.mirror); assert "TRIAL ENDED" not in out and ends()==1 and len(F.posts())==n0, out   # once per pause
out,_=run(live.status); assert "Real-money trial: ENDED" in out and "ends the real-money trial" in out, out
# unlocking again alone is not enough: the pause stays until resume, and it does not lock a second time
answers=iter(["UNLOCK REAL MONEY"]); out,code=run(live.unlock); assert not code and "trial ENDED at the 25% drawdown" in out, (out,code)
out,_=run(live.mirror); assert "trial ended at the 25% drawdown" in out and "resume" in out and len(F.posts())==n0 and ends()==1 and live.unlocked(L), out
# open bets that settle as wins can lift the pause by itself: real money stays locked until resume (review MUST 1)
L.execute("insert into orders(ts,env,ticker,side,count,limit_cents,status,fill_count,cost,fees,result,pnl,settled_ts) values(?,?,?,?,?,?,?,?,?,?,?,?,?)",
          (time.time(),"prod","X5","yes",1,50,"executed",1,1,0,"yes",2.0,time.time())); L.commit()
assert not live.value_track(L,"prod")[2] and live.unlocked(L)
t="KXRAINEND0-26OCT15-T0"; new(t,age=0,n=1); out,_=run(live.mirror); assert "trial ended" in out and len(F.posts())==n0, out
try: live.place(live.client()[0],live.ldb(),"prod",None,t,"yes",1,42,note="x"); raise AssertionError("place() must refuse after the trial ended")
except live.ExchangeError as e: assert "trial ended" in str(e), e
answers=iter(["RESUME"]); out,code=run(live.resume); assert not code and "Resumed on prod" in out and "still locked" not in out, (out,code)
t="KXRAINEND2-26OCT15-T0"; new(t,age=0,n=1); out,_=run(live.mirror)   # END0 too: it was opened after the unlock
assert len(F.posts())==n0+2 and F.posts()[-1][5]=="api.elections.kalshi.com" and row(t)[12]=="prod" and row("KXRAINEND0-26OCT15-T0")[5]=="executed", out   # both typed: orders again
# a later drawdown found by sync ends it again; resume alone then says real money is still locked
L.execute("insert into orders(ts,env,ticker,side,count,limit_cents,status,fill_count,cost,fees,result,pnl,settled_ts) values(?,?,?,?,?,?,?,?,?,?,?,?,?)",
          (time.time(),"prod","X4","yes",1,50,"executed",1,6,0,"no",-6.0,time.time())); L.commit()
out,_=run(live.sync); assert "REAL-MONEY TRIAL ENDED" in out and ends()==2 and not live.unlocked(L), out
answers=iter(["RESUME"]); out,code=run(live.resume); assert not code and "Real money is still locked" in out, (out,code)
t="KXRAINEND3-26OCT15-T0"; new(t,age=0); out,_=run(live.mirror); assert len(F.posts())==n0+2 and "locked" in out, out
L.execute("update orders set settled_ts=? where env='prod' and ticker in ('X4','X5')",(time.time()-2*86400,)); L.commit()   # out of the daily loss stop's 24 hours
answers=iter(["UNLOCK REAL MONEY"]); out,code=run(live.unlock); assert not code and "trial ENDED" not in out, (out,code)   # resume, then unlock: orders again
F.pos.clear(); F.extra=0.0   # room under the cap (the shared fake holds every earlier section's positions)
t="KXRAINEND4-26OCT15-T0"; new(t,age=0,n=1); out,_=run(live.mirror); assert len(F.posts())==n0+3 and row(t)[12]=="prod", out
# the lock event written but its trial_end record not: locked, said plainly, and the next run records it
L.execute("insert into orders(ts,env,ticker,side,count,limit_cents,status,fill_count,cost,fees,result,pnl,settled_ts) values(?,?,?,?,?,?,?,?,?,?,?,?,?)",
          (time.time(),"prod","X6","yes",1,50,"executed",1,8,0,"no",-8.0,time.time())); L.commit()
def only_trial_end(c_,env_,kind,detail=""):
    if kind=="trial_end": raise live.sqlite3.OperationalError("disk full")
    return real_event(c_,env_,kind,detail)
live.event=only_trial_end; out,_=run(live.mirror); live.event=real_event
assert "TRIAL ENDED" in out and "trial_end record" in out and ends()==2 and not live.unlocked(L) and len(F.posts())==n0+3, out
out,_=run(live.mirror); assert "TRIAL ENDED" in out and ends()==3, out
# resume runs the end rule first: a drawdown whose locks could not be written still ends the trial before the resume
answers=iter(["RESUME"]); out,code=run(live.resume); assert not code and "Real money is still locked" in out, (out,code)
answers=iter(["UNLOCK REAL MONEY"]); run(live.unlock); assert live.unlocked(L)
L.execute("insert into orders(ts,env,ticker,side,count,limit_cents,status,fill_count,cost,fees,result,pnl,settled_ts) values(?,?,?,?,?,?,?,?,?,?,?,?,?)",
          (time.time(),"prod","X7","yes",1,50,"executed",1,9,0,"no",-9.0,time.time())); L.commit()
live.save_settings=lambda s: (_ for _ in ()).throw(PermissionError("denied")); live.event=lambda *a,**k: (_ for _ in ()).throw(live.sqlite3.OperationalError("disk I/O error"))
out,_=run(live.mirror); live.save_settings=real_save; live.event=real_event; assert "WARNING: could not lock" in out and ends()==3, out
answers=iter(["RESUME"]); out,code=run(live.resume)
assert not code and out.index("REAL-MONEY TRIAL ENDED")<out.index("Resumed on prod") and "still locked" in out and ends()==4 and not live.unlocked(L), (out,code)
run(live.lock); live.today=real_today
print("end rule ok")

# 12. demo test order refuses on prod, works on demo; use; setup never echoes a pasted key; status; piped unlock refused
F.pos.clear(); F.extra=0.0   # room under the cap: the earlier sections' fake positions are not this section's subject (review)
out,code=run(live.demo_order); assert code and "only on the demo" in str(code)
out,code=run(live.use,"nope"); assert code
out,code=run(live.use,"demo"); assert not code and json.load(open(live.SETTINGS))["env"]=="demo"
F.calls.clear(); out,code=run(live.demo_order); assert not code and len(F.posts())==1 and F.posts()[0][3]["count"]=="1.00" and F.posts()[0][3]["client_order_id"].startswith("tb-demo-x-") and "as expected" in out, (out,code)
F.markets["KXRAINZZZ-26OCT15-T0"]=mk("KXRAINZZZ-26OCT15-T0",bid=0.30,ask=0.33)
out,code=run(live.demo_order,"KXRAINZZZ-26OCT15-T0","no")   # "no" counts wherever it is typed
assert not code and F.posts()[-1][3]["side"]=="ask" and F.posts()[-1][3]["price"]=="0.3000" and "position -1" in out and "as expected" in out, (out,code)
n0=len(F.posts())   # a named market the account already holds (or the bot copied) is refused: a NO test there would sell YES
for args in (("no","KXRAINZZZ-26OCT15-T0"),("no","KXRAINLIT-26OCT15-T0")):
    out,code=run(live.demo_order,*args); assert code and "No order on" in str(code) and len(F.posts())==n0, (args,code)
# the real $10 cap again from here on: with the earlier sections' test orders still open in live.db (over $10), a demo
# test order is refused before anything is sent
assert REAL_CAP==50.0   # the shipped cap since 2026-12-22 (a backstop for the weather-pool sizing)
live.MAX_AT_RISK=10.0   # the rest of this file was written for a $10 cap: kept as a test value, so the cap checks still bite
live.COPY_MAX_AT_RISK=10.0
out,code=run(live.demo_order); assert code and "more than $10 at risk" in str(code) and len(F.posts())==n0, (out,code)
key_lines=ED_TEXT.strip().splitlines()
# from PowerShell ISE on Windows (not a terminal), setup opens its own console window instead of failing
opened=[]; real_popen=live.subprocess.Popen; live.subprocess.Popen=lambda args,**kw: opened.append((args,kw))
live.windows=lambda: True; live.interactive=lambda: False
out,code=run(live.setup); assert not code and "new black window" in out and opened and opened[0][0][-2:]==["setup","--window"] and opened[0][1]["creationflags"]==0x10, (out,opened)
out,code=run(live.unlock); assert code and len(opened)==1, "unlock must never open a window by itself"
live.subprocess.Popen=real_popen; live.windows=lambda: False; live.interactive=lambda: True
answers=iter(["demo","-----BEGIN PRIVATE KEY-----"]); out,code=run(live.setup); assert code and "not a Key ID" in str(code) and "BEGIN" not in out+str(code), (out,code)
answers=iter(["demo","a952bcbe-ec3b-4b5b-b8f9-11dae589608c"]+key_lines[1:3]+[ED_FILE])
F.pub["a952bcbe-ec3b-4b5b-b8f9-11dae589608c"]=ed.public_key()
out,code=run(live.setup); assert not code and "Connected to Kalshi demo" in out, (out,code)
assert not any(l in out for l in key_lines[1:3]) and "looks like the key itself" in out, out
s=json.load(open(live.SETTINGS)); assert s["keys"]["demo"]["key_id"].startswith("a952") and s["env"]=="demo"
# pressing Enter finds the key even with Windows' hidden double ending, or as the only key file in the folder
kd=live.KDIR; os.makedirs(kd,exist_ok=True); d=os.path.join(kd,"kalshi-demo-key.txt")
open(d+".txt","w").write(ED_TEXT); assert live.find_key_file(d,"demo")==d+".txt"; os.remove(d+".txt")
open(os.path.join(kd,"My Kalshi key.txt"),"w").write(ED_TEXT); open(os.path.join(kd,"kalshi-prod-key.txt"),"w").write("x")
assert live.find_key_file(d,"demo")==os.path.join(kd,"My Kalshi key.txt")
answers=iter(["demo","a952bcbe-ec3b-4b5b-b8f9-11dae589608c","",""]); out,code=run(live.setup)   # Enter, then "yes, that is my key"
assert not code and "Connected to Kalshi demo" in out and json.load(open(live.SETTINGS))["keys"]["demo"]["key_file"].endswith("My Kalshi key.txt"), (out,code)
answers=iter(["demo","a952bcbe-ec3b-4b5b-b8f9-11dae589608c","","n",ED_FILE]); out,code=run(live.setup)   # "no, not that one": drag the right file
assert not code and json.load(open(live.SETTINGS))["keys"]["demo"]["key_file"]==ED_FILE, (out,code)
os.remove(os.path.join(kd,"kalshi-prod-key.txt"))
# a key Kalshi does not accept is never saved
before=open(live.SETTINGS).read()
answers=iter(["demo","b952bcbe-ec3b-4b5b-b8f9-11dae589608c",ED_FILE]); out,code=run(live.setup)
assert code and "did not accept" in str(code) and open(live.SETTINGS).read()==before, (out,code)
# connecting the real account keeps the demo copy running when asked (and orders stay locked)
F.pub["c952bcbe-ec3b-4b5b-b8f9-11dae589608c"]=rs.public_key()
answers=iter(["prod","c952bcbe-ec3b-4b5b-b8f9-11dae589608c",RS_FILE,""]); out,code=run(live.setup)
s=json.load(open(live.SETTINGS)); assert not code and "Connected to Kalshi prod (real money)" in out and s["env"]=="demo" and s["keys"]["prod"]["key_id"].startswith("c952") and "keeps copying to the demo" in out, (out,code)
# the --window wrapper keeps the exit code (a refused unlock is still a failure)
live.interactive=lambda: False; answers=iter([""]); out,code=run(live.main,["unlock","--window"]); assert code==1, (out,code)
live.interactive=lambda: True
live.interactive=real_inter
out,code=run(live.status); assert not code and "Exchange: demo" in out and "Paper gate" in out and "a952..." in out and "a952bcbe-ec3b" not in out, out
out,code=run(live.test_connection); assert not code and "Connected to Kalshi demo" in out, out
nunl=live.ldb().execute("select count(*) from events where kind='unlock'").fetchone()[0]
env=dict(os.environ,PYTHONPATH=WORK,KALSHI_ENV="prod")
r=subprocess.run([sys.executable,os.path.join(WORK,"live.py"),"unlock"],input="UNLOCK REAL MONEY\n",capture_output=True,text=True,env=env)
assert r.returncode!=0 and live.ldb().execute("select count(*) from events where kind='unlock'").fetchone()[0]==nunl, r.stdout+r.stderr
# the same with the date set to Nov 11, so the refusal comes from the piped (non-terminal) input itself
wrap=os.path.join(OUT,"unlock_nov11.py"); open(wrap,"w").write("import sys,datetime\nsys.path.insert(0,%r)\nimport live\nlive.today=lambda: datetime.date(2026,11,11)\nlive.main(['unlock'])\n"%WORK)
r=subprocess.run([sys.executable,wrap],input="UNLOCK REAL MONEY\n",capture_output=True,text=True,env=env)
assert r.returncode!=0 and "typed by you" in r.stderr and live.ldb().execute("select count(*) from events where kind='unlock'").fetchone()[0]==nunl, r.stdout+r.stderr
# lock works from the settings file alone, even when live.db cannot be written
s=json.load(open(live.SETTINGS)); s["prod_unlock"]=123.0; json.dump(s,open(live.SETTINGS,"w"))
real_ldb=live.ldb; live.ldb=lambda: (_ for _ in ()).throw(live.sqlite3.OperationalError("disk I/O error"))
out,code=run(live.lock); live.ldb=real_ldb
assert not code and json.load(open(live.SETTINGS))["prod_unlock"] is None and "could not record" in out, (out,code)
print("commands ok")

# 13. backups include live.db, inside and outside the folder; a live.db problem never stops the paper backup (exit 3);
#     the dashboard shows the account tile
env=dict(os.environ,PYTHONPATH=WORK)
r=subprocess.run([sys.executable,os.path.join(WORK,"backup.py"),"livetest"],capture_output=True,text=True,env=env); assert r.returncode==0, r.stdout+r.stderr
for d in ("backups",os.environ["TRADEBOT_OFFSITE_BACKUPS"]): assert any(f.startswith("live_") and "livetest" in f for f in os.listdir(d)), d
r=subprocess.run([sys.executable,os.path.join(WORK,"backup.py"),"badlive"],capture_output=True,text=True,env=dict(env,LIVE_DB=os.path.join(OUT,"keys")))
assert r.returncode==3 and any("badlive" in f and f.startswith("paper_") for f in os.listdir("backups")), r.stdout+r.stderr
r=subprocess.run([sys.executable,os.path.join(WORK,"dashboard.py"),"--no-open"],capture_output=True,text=True,env=env,encoding="utf-8",errors="replace"); assert r.returncode==0, r.stderr
html=open("dashboard.html",encoding="utf-8").read(); assert "Kalshi account" in html and "Demo:" in html and "Real:" in html, "account tile"
assert "at most what the account holds" in html and "At most $50 at risk" not in html, "the tile names the favorites' cap (the account, since 2027-01-02)"

# ---------- account snapshot (2026-11-18): read-only, Kalshi's own figures for the dashboard ----------
settings("prod")
ACC=os.path.join(OUT,"logs","account.json")
lc=live.ldb(); boid=lc.execute("select order_id from orders where env='prod' and order_id is not null and fill_count>0").fetchone()
bot_oid=boid[0] if boid else "no-bot-order"; bot_t=lc.execute("select ticker from orders where order_id=?",(bot_oid,)).fetchone()
bot_t=bot_t[0] if bot_t else "KXRAIN-X"; lc.close()
orig=F.request; seen=[]
def snap_request(method,url,headers=None,params=None,json=None,timeout=None):
    ep=urlparse(url).path.split("/trade-api/v2",1)[1]
    seen.append((method,ep,dict(params or {})))
    assert method=="GET", "the snapshot only reads"
    if ep=="/portfolio/balance": return Resp(200,{"balance":815,"balance_dollars":"8.1500","portfolio_value":32,"updated_ts":1,
                                                 "balance_breakdown":[{"exchange_index":0,"balance":"0.6500"},{"exchange_index":2,"balance":"7.5000"},{"bad":1},{"exchange_index":3,"balance":"nan"}]})
    if ep=="/portfolio/positions":
        return Resp(200,{"market_positions":[{"ticker":bot_t,"position_fp":"2.00","market_exposure_dollars":"0.3200"},
                                             {"ticker":"KXBTC15M-26NOV18-X","position_fp":"-5.00","market_exposure_dollars":"2.5000"},
                                             {"ticker":"KXOLD","position_fp":"0.00","market_exposure_dollars":"0.0000"}],"cursor":""})
    if ep=="/portfolio/fills":
        assert params.get("min_ts") and params["min_ts"]<time.time()-13*86400
        return Resp(200,{"fills":[{"order_id":bot_oid,"ticker":bot_t,"outcome_side":"yes","action":"buy","count_fp":"2.00","yes_price_dollars":"0.1600","no_price_dollars":"0.8400","fee_cost":"0.0188","is_taker":True,"created_time":"2026-11-18T00:56:17Z"},
                                  {"order_id":"app-1","ticker":"KXBTC15M-26NOV18-X","outcome_side":"no","action":"buy","count_fp":"5.00","yes_price_dollars":"0.5000","no_price_dollars":"0.5000","fee_cost":"0.0875","is_taker":True,"created_time":"2026-11-18T01:00:00Z"}],"cursor":""})
    if ep=="/portfolio/deposits":
        return Resp(200,{"deposits":[{"id":"d1","status":"applied","type":"debit","amount_cents":2500,"fee_cents":50,"created_ts":1},
                                     {"id":"d2","status":"applied","type":"ach","amount_cents":1000,"fee_cents":0,"created_ts":2},
                                     {"id":"d3","status":"failed","type":"ach","amount_cents":9900,"fee_cents":0,"created_ts":3}],"cursor":""})
    if ep=="/portfolio/withdrawals":
        return Resp(200,{"withdrawals":[{"id":"w1","status":"applied","type":"ach","amount_cents":300,"fee_cents":0,"created_ts":4},
                                        {"id":"w2","status":"pending","type":"ach","amount_cents":700,"fee_cents":0,"created_ts":5}],"cursor":""})
    if ep=="/portfolio/credit_history":
        return Resp(200,{"credits":[{"credit_id":"c1","type":"promo","status":"applied","amount_dollars":"25.0000","reason":"welcome","created_time":"2026-11-11T00:00:00Z"}],"cursor":""})
    if ep=="/portfolio/settlements":
        return Resp(200,{"settlements":[{"ticker":"KXETH15M-26NOV14-Y","market_result":"no","yes_count_fp":"10.00","yes_total_cost_dollars":"5.0000","no_count_fp":"0.00","no_total_cost_dollars":"0.0000","revenue":0,"settled_time":"2026-11-14T20:00:00Z","fee_cost":"0.1750"}],"cursor":""})
    return orig(method,url,headers,params,json,timeout)
F.request=snap_request
posts_before=len(F.posts()); h0=ph()
db_before=open(live.LIVE_DB,"rb").read()
out,code=run(live.main,["snapshot"])
assert code in (0,None), out
assert len(F.posts())==posts_before and open(live.LIVE_DB,"rb").read()==db_before, "the snapshot places nothing and writes no ledger"
assert all(m=="GET" for m,_,_ in seen)
A=json.load(open(ACC))
assert A["ok"] and A["env"]=="prod" and abs(A["cash"]-8.15)<1e-9 and abs(A["portfolio_value"]-0.32)<1e-9, A
assert A["funding_error"] is None and A["funding"]==dict(deposits=35.0,deposit_fees=0.5,deposits_n=2,deposits_pending=0,withdrawals=3.0,withdrawal_fees=0.0,withdrawals_n=1,credits=25.0,credits_n=1), A["funding"]
assert "money in and out (Kalshi, all time): deposits $35.00 (2), withdrawals $3.00 (1), credits $25.00 (1)" in out, out
class _BadFunding:
    def get(s,ep,params=None): raise live.ExchangeError("403 forbidden")
assert live.funding(_BadFunding()) is None and "403 forbidden" in live.funding_fields(_BadFunding())["funding_error"] and live.funding_fields(_BadFunding())["funding"] is None
class _OddFunding:
    def get(s,ep,params=None): return {"deposits":[{"status":"applied","amount_cents":"x"}],"withdrawals":[],"credits":[],"cursor":""}
assert live.funding(_OddFunding()) is None
assert A["cash_by_shard"]==[{"exchange_index":"0","cash":0.65},{"exchange_index":"2","cash":7.5}], A["cash_by_shard"] and A["cash_by_shard_check"]=="ok"
assert "cash by exchange shard (an order spends only its market's shard): 0 $0.65, 2 $7.50" in out, out
assert [p_["ticker"] for p_ in A["positions"]]==[bot_t,"KXBTC15M-26NOV18-X"], "flat positions are left out"
assert A["positions"][1]["side"]=="no" and A["positions"][1]["count"]==5.0 and not A["positions"][1]["bot"]
f_={x["ticker"]:x for x in A["fills"]}
assert f_["KXBTC15M-26NOV18-X"]["bot"] is False and abs(f_["KXBTC15M-26NOV18-X"]["price"]-0.50)<1e-9
if boid: assert f_[bot_t]["bot"] is True and abs(f_[bot_t]["price"]-0.16)<1e-9
assert A["settlements"][0]["result"]=="no" and A["settlements"][0]["revenue"]==0.0 and abs(A["settlements"][0]["cost"]-5.0)<1e-9
assert "1 not by the bot" in out.replace("(","").replace(")","") or "not by the bot" in out, out
# a failed read keeps the last good figures and says so
def broken(method,url,headers=None,params=None,json=None,timeout=None): raise requests.exceptions.ConnectionError("x")
F.request=broken
out,code=run(live.main,["snapshot"]); A2=json.load(open(ACC))
assert code in (0,None) and A2["ok"] is False and A2["error"] and abs(A2["cash"]-8.15)<1e-9 and "failed" in out, (out,A2)
F.request=orig
# the dashboard's account block: Kalshi's figures, trades not by the bot flagged, stale snapshots flagged
import real_view as RV
tbl=lambda h,rows,empty,num=(): "<table>%s</table>"%"".join("<tr>%s</tr>"%"".join("<td>%s</td>"%c for c in r) for r in rows)
html=RV.account_block(A,A["ts"]+60,tbl)
assert "$8.15" in html and "Trades not by the bot" in html and "you (not the bot)" in html and "class=neg" in html
assert "over two hours old" in RV.account_block(A,A["ts"]+3*3600,tbl)
assert "The last read failed" in RV.account_block(A2,A2["ts"]+60,tbl)
assert "No account snapshot yet" in RV.account_block(None,time.time(),tbl)
assert "demo exchange" in RV.account_block(dict(A,env="demo"),A["ts"],tbl)
assert "could not be shown" in RV.account_block(dict(A,ts="bad"),time.time(),tbl)   # a damaged file never hides the panel
assert A["positions"][1]["who"]=="you" and A["positions"][0]["who"] in ("bot","mixed","you")
print("account snapshot ok")

# ---------- LIVE_STRATEGY "favorites" (the user's decision of 2026-12-08): PLAN25's C rule on a fresh ledger ----------
import sqlite3 as _sq
live.LIVE_STRATEGY="favorites"
assert live.FAV_TILT is True and live.FAV_TILT_HI==0.93 and live.FAV_TILT_W==2.0   # shipped 2026-12-31 (the user's "Tilt, keep all")
live.FAV_TILT=False   # the checks below are of the plain rule (even split, ticker order); the tilt is checked after them
assert live.FAV_NIGHT_SHARE==0.5; live.FAV_NIGHT_SHARE=1.0   # shipped 2027-01-02 (every night); checked after the tilt
FPAPER=os.path.join(OUT,"fav_paper.db"); FLIVE=os.path.join(OUT,"fav_live.db")
old_paper,old_live=live.PAPER,live.LIVE_DB; live.PAPER,live.LIVE_DB=FPAPER,FLIVE
fp=_sq.connect(FPAPER)
fp.executescript("""create table scans(scan_id text, started_ts real, kind text);
create table decisions(decision_id text, scan_id text, ts real, strategy_id text, ticker text, reason text, side text, day_start_ts real, bid real, ask real);
create table obs(ticker text, version text, result text);""")
NOW=time.time()
def fdec(t,bid,ask,scan="ev1",kind="scan",strategy="forecast_alpha.rain.v3",ts=None,obs=True,started_=False):
    if not fp.execute("select 1 from scans where scan_id=?",(scan,)).fetchone(): fp.execute("insert into scans values(?,?,?)",(scan,NOW-600,kind))
    ts=NOW-300 if ts is None else ts
    fp.execute("insert into decisions values(?,?,?,?,?,?,?,?,?,?)",(t+scan,scan,ts,strategy,t,"INSUFFICIENT_EDGE",None,ts-60 if started_ else ts+8*3600,bid,ask))
    if obs: fp.execute("insert into obs values(?,?,?)",(t,"v3",None))
    F.markets[t]=mk(t,bid=bid,ask=ask)
fdec("KXRAIN-26DEC10-AAA",0.89,0.90)           # YES 90c: a pick
fdec("KXRAIN-26DEC10-BBB",0.06,0.08)           # NO 94c: a pick
fdec("KXRAIN-26DEC10-CCC",0.40,0.42)           # no favorite
fdec("KXRAIN-26DEC10-DDD",0.01,0.02)           # NO 99c: above 97c
fdec("KXRAIN-26DEC10-EEE",0.10,0.90)           # both sides 90c: skipped
fdec("KXRAIN-26DEC10-FFF",0.88,0.90,obs=False) # not forecast by v3: never
fdec("KXRAIN-26DEC10-GGG",0.88,0.90,strategy="maker_spread.rain.v3")
fdec("KXRAIN-26DEC10-HHH",0.88,0.90,kind="shadow_maker",scan="sm")
fdec("KXRAIN-26DEC10-III",0.88,0.90,started_=True)
fdec("KXRAIN-26DEC10-JJJ",0.88,0.90,ts=NOW-30*3600)   # an earlier evening, older than the 12-hour window
for x in ("KKK","LLL","MMM","NNN"): fdec("KXRAIN-26DEC10-"+x,0.89,0.90)   # 6 qualifying in all: only the first 5 by ticker
fp.commit()
picks=[r[2] for r in live.fav_rows(0)]
assert picks==["KXRAIN-26DEC10-AAA","KXRAIN-26DEC10-BBB","KXRAIN-26DEC10-KKK","KXRAIN-26DEC10-LLL","KXRAIN-26DEC10-MMM"], picks
F.markets["KXRAIN-26DEC10-LLL"]=mk("KXRAIN-26DEC10-LLL",bid=0.91,ask=0.93)   # the price moved up: skipped
F.markets["KXRAIN-26DEC10-MMM"]=mk("KXRAIN-26DEC10-MMM",bid=0.86,ask=0.88)   # cheaper now: bought at no more than 90c
settings("demo"); posts0=len(F.posts())
out,_=run(live.mirror)
P=F.posts()[posts0:]
got={b[3]["ticker"]:b[3] for b in P}
assert set(got)=={"KXRAIN-26DEC10-AAA","KXRAIN-26DEC10-BBB","KXRAIN-26DEC10-KKK","KXRAIN-26DEC10-MMM"}, out
assert got["KXRAIN-26DEC10-AAA"]["side"]=="bid" and got["KXRAIN-26DEC10-AAA"]["count"]=="1.00" and got["KXRAIN-26DEC10-AAA"]["price"]=="0.9000"
assert got["KXRAIN-26DEC10-BBB"]["side"]=="ask" and got["KXRAIN-26DEC10-BBB"]["price"]=="0.0600"   # NO at 94c = sell YES at 6c
assert all(re.fullmatch(r"tb-demo-f\d+-\d+",b["client_order_id"]) for b in got.values())
fl=_sq.connect(FLIVE)
st={t:s_ for t,s_ in fl.execute("select ticker,status from orders")}
assert st["KXRAIN-26DEC10-LLL"]=="skipped" and st["KXRAIN-26DEC10-AAA"]=="executed", st
assert all(k<0 for (k,) in fl.execute("select paper_id from orders")), "favorites keys are negative decision rowids"
# never twice: a second run places nothing; a new row for the same ticker in a retried scan adds nothing
fdec("KXRAIN-26DEC10-NNN",0.89,0.90,scan="ev1-retry")
fp.commit(); posts1=len(F.posts()); out,_=run(live.mirror); assert len(F.posts())==posts1, out
# a retried scan that brings a NEW ticker sorting before the bought ones cannot push the evening past 5 orders
fdec("KXRAIN-26DEC10-AA0",0.89,0.90,scan="ev1-retry")   # LLL was skipped, so 4 sent: this one makes 5
fp.commit(); posts2=len(F.posts()); out,_=run(live.mirror)
assert len(F.posts())==posts2+1 and F.posts()[-1][3]["ticker"]=="KXRAIN-26DEC10-AA0", out
fdec("KXRAIN-26DEC10-AA1",0.89,0.90,scan="ev1-retry2")  # a sixth: the cap holds
fp.commit(); posts2=len(F.posts()); out,_=run(live.mirror)
assert len(F.posts())==posts2 and "favorites cap" in out, out
sent=fl.execute("select count(*) from orders where status not in ('skipped','rejected','not placed')").fetchone()[0]
assert sent==5, sent
# a lost live.db: the orders already on Kalshi are seen, nothing is bought twice
os.rename(FLIVE,FLIVE+".lost"); out,_=run(live.mirror)
assert len(F.posts())==posts2 and "favorites cap" in out, out   # Kalshi's own order list keeps the cap
os.remove(FLIVE); os.rename(FLIVE+".lost",FLIVE)
# place() recomputes the rule: a mismatched side, count or price is refused, and copying paper bets is off
c_=live.ldb(); cl_,_=live.client(); key=live.fav_rows(0)[0][0]
for bad in (("KXRAIN-26DEC10-AAA","no",1,90),("KXRAIN-26DEC10-AAA","yes",2,90),("KXRAIN-26DEC10-AAA","yes",1,91),("KXRAIN-26DEC10-AAA","yes",1,80)):
    try: live.place(cl_,c_,"demo",key,bad[0],bad[1],bad[2],bad[3],"t"); raise AssertionError(bad)
    except live.ExchangeError as e_: assert "does not match" in str(e_), e_
try: live.place(cl_,c_,"demo",12345,"KXRAIN-26DEC10-AAA","yes",1,42,"t"); raise AssertionError
except live.ExchangeError as e_: assert "copying paper trades is off" in str(e_)
# a live price that fell under 85c is no longer a favorite: skipped (an IOC at the old limit would fill far cheaper)
fl.execute("delete from orders"); fl.commit(); F.pos.clear(); F.orders.clear()
for x in ("AAA","BBB","AA0","AA1","KKK","LLL","MMM"): F.markets["KXRAIN-26DEC10-"+x]=mk("KXRAIN-26DEC10-"+x,bid=0.50,ask=0.52)
out,_=run(live.mirror); assert "no longer a favorite" in out and len(F.posts())==posts2, out
for x in ("AAA","KKK","LLL","MMM","AA0","AA1"): F.markets["KXRAIN-26DEC10-"+x]=mk("KXRAIN-26DEC10-"+x,bid=0.89,ask=0.90)
F.markets["KXRAIN-26DEC10-BBB"]=mk("KXRAIN-26DEC10-BBB",bid=0.06,ask=0.08)
# real money: locked before the unlock (and so after a trial end), nothing is sent in favorites mode either
fl.execute("delete from orders"); fl.commit()
settings("prod"); out,_=run(live.mirror); assert "no orders" in out and "locked" in out and len(F.posts())==posts2, out
settings("demo")
# the cap and the stops still apply: a $0.50 room leaves every pick skipped
fl.execute("delete from orders"); fl.commit(); F.pos.clear(); F.orders.clear()
F.set_total(9.6); pn=len(F.posts()); out,_=run(live.mirror); F.set_total(None)
assert "no room" in out and len(F.posts())==pn, out
out,_=run(live.status); assert "strong favorites 85-97c" in out, out
# dual-side validation and the drift guard (the user's instruction of 2026-12-09)
d=live.dual_side_check
assert d("yes",0.89,0.90,0.89,0.90) is None
assert "one-sided" in d("yes",0.89,0.90,0.0,0.90) and "one-sided" in d("yes",0.89,0.90,0.91,0.90)
assert "inverse side disagrees" in d("yes",0.89,0.90,0.80,0.84)      # our bid 80c: the other side asks 20c
assert d("no",0.06,0.08,0.07,0.09) is None                           # NO side: our bid = 1 - 0.09 = 91c
assert "inverse side disagrees" in d("no",0.06,0.08,0.17,0.20)   # our bid = 1 - 0.20 = 80c
assert "spread" in d("yes",0.89,0.90,0.85,0.90)
assert "drift" in d("yes",0.89,0.90,0.85,0.87)                       # mid 89.5 -> 86: 3.5c
assert d("yes",0.89,0.90,0.86,0.87) is None                           # exactly 3c of drift passes
assert d("yes",0.89,0.90,0.86,0.90) is None                           # exactly 4c of spread passes (drift 1.5c)
assert "drift" in d("no",0.06,0.08,0.10,0.12)                         # NO side: mid 7 -> 11 (4c)
assert "drift" in d("yes",0.93,0.94,0.89,0.90)                       # mid 93.5 -> 89.5: 4c
assert "no scan quote" in d("yes",None,None,0.89,0.90)
# in mirror(): a live book that drifted is skipped and nothing is sent
fl.execute("delete from orders"); fl.commit(); F.orders.clear(); F.pos.clear()
for x in ("AAA","KKK","LLL","MMM","AA0","AA1"): F.markets["KXRAIN-26DEC10-"+x]=mk("KXRAIN-26DEC10-"+x,bid=0.85,ask=0.86)   # mid 4c below the scan
F.markets["KXRAIN-26DEC10-BBB"]=mk("KXRAIN-26DEC10-BBB",bid=0.06,ask=0.08)
pn=len(F.posts()); out,_=run(live.mirror)
assert "drift" in out and len(F.posts())-pn==1 and F.posts()[-1][3]["ticker"]=="KXRAIN-26DEC10-BBB", out
# weather-pool sizing (the user's choice of 2026-12-22): the cash on shard 0 is split evenly over the picks still to buy
assert live.FAV_SIZING=="pool" and live.WEATHER_SHARD=="0" and live.FAV_MAX_N==50
assert live.fav_count(0.90,2.40)==2 and live.fav_count(0.90,1.82)==2 and live.fav_count(0.90,1.81)==1   # 2 x 90c + 2c fee = $1.82
assert live.fav_count(0.90,0.91)==1 and live.fav_count(0.90,0.90)==0 and live.fav_count(0.90,1000)==50 and live.fav_count(0,5)==0
class _B:
    def __init__(s,j,err=False): s.j,s.err=j,err
    def get(s,ep,params=None):
        if s.err: raise live.ExchangeError("down")
        return s.j
assert live.shard_cash(_B({"balance":900,"balance_breakdown":[{"exchange_index":2,"balance":"4.88"},{"exchange_index":0,"balance":"9.62"}]}))==9.62
assert live.shard_cash(_B({"balance":900})) is None and live.shard_cash(_B({},err=True)) is None
assert live.shard_cash(_B({"balance_breakdown":[{"exchange_index":0,"balance":"nan"}]})) is None
assert live.shard_cash(_B({"balance_breakdown":[{"exchange_index":0,"balance":"-1"}]})) is None
fl.execute("delete from orders"); fl.commit(); F.orders.clear(); F.pos.clear()
for x in ("AAA","KKK","LLL","MMM","AA0","AA1"): F.markets["KXRAIN-26DEC10-"+x]=mk("KXRAIN-26DEC10-"+x,bid=0.89,ask=0.90)
F.markets["KXRAIN-26DEC10-BBB"]=mk("KXRAIN-26DEC10-BBB",bid=0.06,ask=0.08)
real_sc=live.shard_cash; live.shard_cash=lambda cl: 9.62   # 5 picks: $1.92 each, so 2 contracts at 90c ($1.82) or 94c ($1.90)
pn=len(F.posts()); out,_=run(live.mirror)
P=F.posts()[pn:]
assert len(P)==5 and all(b["count"]=="2.00" for b in [x[3] for x in P]), (out,[x[3]["count"] for x in P])
assert "weather pool $9.62 split over the picks" in out and "2 contracts from the weather pool" in fl.execute("select note from orders where status='executed' limit 1").fetchone()[0], out
# a skipped pick leaves its share in the pool for the picks after it: $4.00 over 5 picks is $0.80 (too little for one
# contract) for the first, then $1.00 each for the other 4, which are bought; the whole pool is used, never more
fl.execute("delete from orders"); fl.commit(); F.orders.clear(); F.pos.clear()
live.shard_cash=lambda cl: 4.00
pn=len(F.posts()); out,_=run(live.mirror)
P=[x[3] for x in F.posts()[pn:]]
spent=fl.execute("select coalesce(sum(cost+fees),0) from orders where status='executed'").fetchone()[0]
assert "pool share $0.80" in out and len(P)==4 and all(b["count"]=="1.00" for b in P) and spent<=4.00+1e-9, (out,spent)
live.shard_cash=lambda cl: 0.0   # an empty pool: nothing at all
fl.execute("delete from orders"); fl.commit(); F.orders.clear(); F.pos.clear()
pn=len(F.posts()); out,_=run(live.mirror); assert len(F.posts())==pn and "no room" in out, out
fl.execute("delete from orders"); fl.commit(); F.orders.clear(); F.pos.clear()
live.shard_cash=lambda cl: None   # unreadable: one contract each (fails safe)
pn=len(F.posts()); out,_=run(live.mirror)
assert len(F.posts())-pn==5 and all(x[3]["count"]=="1.00" for x in F.posts()[pn:]) and "weather pool unreadable" in out, out
live.shard_cash=real_sc
# payout tilt (the user's choice of 2026-12-31): cheapest picks first under the evening cap, and 85-93c picks a 2x pool share
assert live.FAV_SKIP_CITIES==("SEA","SFO","LAX")
fdec("KXRAIN-26DEC10-SEA",0.05,0.06,scan="ev1-retry")   # NO 95c in Seattle: never a pick (the user's 2026-12-31 rule)
fp.commit(); assert "KXRAIN-26DEC10-SEA" not in [r[2] for r in live.fav_rows(0)]
fdec("KXRAIN-26DEC10-SFO",0.05,0.06,scan="ev1-retry"); fdec("KXRAIN-26DEC10-NYC",0.05,0.06,scan="ev1-retry"); fp.commit()
live.FAV_CAP=50; assert "KXRAIN-26DEC10-SEA" not in [r[2] for r in live.fav_rows(0)]   # not even with room under the cap
assert "KXRAIN-26DEC10-SFO" not in [r[2] for r in live.fav_rows(0)] and "KXRAIN-26DEC10-NYC" in [r[2] for r in live.fav_rows(0)]   # other cities stay
live.FAV_SKIP_CITIES=(); assert "KXRAIN-26DEC10-SEA" in [r[2] for r in live.fav_rows(0)]; live.FAV_SKIP_CITIES=("SEA","SFO","LAX"); live.FAV_CAP=5
for pid_ in (-5,5):   # place() refuses Seattle, San Francisco and Los Angeles itself, on the favorites path and the copy path
    for city_ in ("SEA","SFO","LAX"):
        try: live.place(cl_,c_,"demo",pid_,"KXRAIN-26DEC10-"+city_,"no",1,95,"t"); raise AssertionError(city_+" placed")
        except live.ExchangeError as e_: assert "no real-money bets on "+city_ in str(e_), e_
try: live.place(cl_,c_,"demo",-5,"KXRAIN-26DEC10-NYC","no",1,95,"t")
except live.ExchangeError as e_: assert "no real-money bets" not in str(e_), e_   # other cities are not refused by this rule
live.FAV_TILT=True
picks_t=live.fav_rows(0)
assert len(picks_t)==5 and "KXRAIN-26DEC10-BBB" not in [r[2] for r in picks_t] and all(r[4]<=0.90+1e-9 for r in picks_t), picks_t   # the 94c NO pick drops for the 90c ones
assert [r[4] for r in picks_t]==sorted(r[4] for r in picks_t)
assert live.fav_weight(0.85)==2.0 and live.fav_weight(0.93)==2.0 and live.fav_weight(0.94)==1.0 and live.fav_weight(0.97)==1.0
live.FAV_TILT=False; assert live.fav_weight(0.85)==1.0; live.FAV_TILT=True
fl.execute("delete from orders"); fl.commit(); F.orders.clear(); F.pos.clear()
for t_,b_,a_ in (("KXRAIN-26DEC10-CHP",0.85,0.86),("KXRAIN-26DEC10-DRR",0.95,0.96)): F.markets[t_]=mk(t_,bid=b_,ask=a_)
tilt_rows=[(-902,NOW-300,"KXRAIN-26DEC10-DRR","yes",0.96,0.95,0.96),(-901,NOW-300,"KXRAIN-26DEC10-CHP","yes",0.86,0.85,0.86)]   # dearer first: the split does not depend on order
real_fr=live.fav_rows; live.fav_rows=lambda since: list(tilt_rows); live.shard_cash=lambda cl: 9.00
pn=len(F.posts()); out,_=run(live.mirror)
got_t={x[3]["ticker"]:x[3]["count"] for x in F.posts()[pn:]}
# $9.00 split 2:1: the 96c pick's share is $3.00 (3 contracts, $2.89), the 86c pick gets the remaining $6.11 (7 contracts,
# $6.08; an even $4.50 split would give it 5); never more than the pool
assert got_t=={"KXRAIN-26DEC10-CHP":"7.00","KXRAIN-26DEC10-DRR":"3.00"}, (out,got_t)
assert fl.execute("select coalesce(sum(cost+fees),0) from orders where status='executed'").fetchone()[0]<=9.00+1e-9
live.fav_rows=real_fr; live.shard_cash=real_sc; live.FAV_TILT=False
fl.execute("delete from orders"); fl.commit(); F.orders.clear(); F.pos.clear()
# every night (2027-01-02): an evening spends at most half of (weather cash + open risk), less what it already spent
live.FAV_NIGHT_SHARE=0.5
assert live.night_budget(17.0,0.0,0.0)==8.5 and live.night_budget(8.5,8.5,0.0)==8.5 and live.night_budget(4.0,20.0,0.0)==4.0   # never above the cash
assert live.night_budget(12.0,5.0,6.0)==2.5 and live.night_budget(10.0,0.0,9.0)==0.0   # a later run the same evening gets only the rest
live.FAV_TILT=True; live.fav_rows=lambda since: list(tilt_rows); live.shard_cash=lambda cl: 9.00
pn=len(F.posts()); out,_=run(live.mirror)
spent_n=fl.execute("select coalesce(sum(cost+fees),0) from orders where status='executed'").fetchone()[0]
assert "tonight's share: $4.50 of the weather money ($9.00 cash" in out and 0<spent_n<=4.50+1e-9, (out,spent_n)
assert abs(live.fav_spent_tonight(fl,"demo",time.time())-spent_n)<1e-6
pn=len(F.posts()); out,_=run(live.mirror); assert len(F.posts())==pn, out   # a second run the same evening: those picks are bought already
# a later run the same evening with a new pick gets only what is left of tonight's half
F.markets["KXRAIN-26DEC10-NEW"]=mk("KXRAIN-26DEC10-NEW",bid=0.88,ask=0.89)
tilt_rows.append((-903,NOW-200,"KXRAIN-26DEC10-NEW","yes",0.89,0.88,0.89))
cash_left=9.00-spent_n; live.shard_cash=lambda cl: cash_left
pn=len(F.posts()); out,_=run(live.mirror)
total_n=fl.execute("select coalesce(sum(cost+fees),0) from orders where status='executed'").fetchone()[0]
assert "tonight's share: $%.2f"%(4.50-spent_n) in out and total_n<=4.50+1e-9, (out,total_n)
# the evening runs noon to noon La Paz: 01:30 belongs to the evening before, 12:30 to the next
import datetime as _dt
_lp=_dt.timezone(_dt.timedelta(hours=-4))
e_=lambda h,d: live.evening(_dt.datetime(2027,1,d,h,30,tzinfo=_lp).timestamp())
assert e_(21,2)==e_(1,3) and e_(12,3)!=e_(21,2)
# trades outside the bot do not enlarge the share: the bot's own open bets are min(ledger, Kalshi)
assert live.night_budget(9.0,min(0.0,10.0),0.0)==4.5
live.FAV_NIGHT_SHARE=1.0; assert live.night_budget(9.0,5.0,0.0)==9.0; live.FAV_NIGHT_SHARE=0.5
live.fav_rows=real_fr; live.shard_cash=real_sc; live.FAV_TILT=False; live.FAV_NIGHT_SHARE=1.0
fl.execute("delete from orders"); fl.commit(); F.orders.clear(); F.pos.clear()
# place(): more than FAV_MAX_N refused; with FAV_SIZING "one", more than 1 refused
fl.execute("delete from orders"); fl.commit(); F.orders.clear(); F.pos.clear()
k0,_,t0,sd0,a0,_,_=live.fav_rows(0)[0]; c0=live.cents_for(a0)
for n_,mode in ((51,"pool"),(2,"one")):
    live.FAV_SIZING=mode
    try: live.place(cl_,c_,"demo",k0,t0,sd0,n_,c0,"t"); raise AssertionError((n_,mode))
    except live.ExchangeError as e_: assert "does not match" in str(e_), e_
live.FAV_SIZING="pool"
try: live.place(cl_,c_,"demo",k0,t0,sd0,15,c0,"t"); raise AssertionError("cap")   # 15 x 90c+ is over the $10 test cap
except live.ExchangeError as e_: assert "over the $10 cap" in str(e_), e_
# the daily loss stop scales with the largest favorites order settled in the last 24 hours (copies keep $2.50)
L2=live.ldb()
L2.execute("insert into orders(ts,env,paper_id,ticker,side,count,limit_cents,status,fill_count,cost,fees,result,pnl,settled_ts) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
           (time.time(),"demo",-7,"KXRAIN-X","yes",2,90,"executed",2,1.8,0.02,"no",-1.82,time.time()))
L2.commit(); assert abs(live.day_stop(L2,"demo")-5.0)<1e-9 and live.stops(L2,"demo") is None   # -1.82 of a $5.00 stop (2 contracts)
L2.execute("update orders set pnl=-5.1 where ticker='KXRAIN-X'"); L2.commit()
assert "daily loss stop" in (live.stops(L2,"demo") or "") and "$5.00" in live.stops(L2,"demo")
L2.execute("update orders set fill_count=13 where ticker='KXRAIN-X'"); L2.commit()
assert abs(live.day_stop(L2,"demo")-6.25)<1e-9   # never above 25% of the $25 stake (review 2026-12-22)
L2.execute("update orders set fill_count=2 where ticker='KXRAIN-X'"); L2.commit()
L2.execute("update orders set settled_ts=? where ticker='KXRAIN-X'",(time.time()-2*86400,)); L2.commit()
assert abs(live.day_stop(L2,"demo")-2.5)<1e-9
L2.execute("delete from orders where ticker='KXRAIN-X'"); L2.commit(); L2.close()
fl.close(); fp.close(); c_.close()
live.PAPER,live.LIVE_DB=old_paper,old_live
# ---- 2027-01-02: stops on $56, favorites' cap = the account (cash + open risk), read at each order; unreadable = no order
live.STAKE=56.0; live.DAILY_STOP=live.DAILY_LOSS_LIMIT*56.0; live.STAKE_SINCE=SHIP_SINCE
assert abs(live.DAILY_STOP-5.6)<1e-9 and abs(live.STAKE*live.DRAWDOWN_PAUSE-14.0)<1e-9
live.FAV_CAP_MODE="account"; L3=live.ldb()
real_bal,real_ar=live.balance,live.at_risk
live.balance=lambda cl: 60.0; live.at_risk=lambda cl: 5.0
assert abs(live.account_cap(None,L3,"demo")-(60.0+max(5.0,live.local_at_risk(L3,"demo"))))<1e-9
def _down(cl): raise live.ExchangeError("down")
live.balance=_down
try: live.account_cap(None,L3,"demo"); raise AssertionError("unreadable account must stop the order")
except live.ExchangeError: pass
live.balance,live.at_risk=real_bal,real_ar
live.FAV_CAP_MODE="fixed"; assert live.account_cap(None,L3,"demo")==live.MAX_AT_RISK; live.FAV_CAP_MODE="account"
# place() in account mode: an order above the account's total is refused, an unreadable account refuses, no row either way
real_fr2=live.fav_rows
live.fav_rows=lambda since: [(-9901,time.time()-300,"KXRAIN-26DEC10-CAP","yes",0.90,0.89,0.90)]
F.markets["KXRAIN-26DEC10-CAP"]=mk("KXRAIN-26DEC10-CAP",bid=0.89,ask=0.90)
cl3,_=live.client()
live.balance=lambda cl: 1.0; live.at_risk=lambda cl: 0.0
try: live.place(cl3,L3,"demo",-9901,"KXRAIN-26DEC10-CAP","yes",5,90,"t"); raise AssertionError("over the account placed")
except live.ExchangeError as e_: assert "over the" in str(e_), e_
live.balance=_down
try: live.place(cl3,L3,"demo",-9901,"KXRAIN-26DEC10-CAP","yes",1,90,"t"); raise AssertionError("unreadable account placed")
except live.ExchangeError as e_: assert "down" in str(e_), e_
assert not L3.execute("select 1 from orders where paper_id=-9901").fetchone()
live.balance,live.at_risk,live.fav_rows=real_bal,real_ar,real_fr2
# the daily stop on $56: $5.60 a contract step, at most $14; the value is re-based at STAKE_SINCE
L3.execute("insert into orders(ts,env,paper_id,ticker,side,count,limit_cents,status,fill_count,cost,fees,result,pnl,settled_ts) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
           (time.time(),"demo",-9902,"KXRAIN-X2","yes",5,90,"executed",5,4.5,0.03,"no",-4.53,time.time()))
L3.commit(); assert abs(live.day_stop(L3,"demo")-14.0)<1e-9
ss_=live.STAKE_SINCE; live.STAKE_SINCE=time.time()+3600
v_,pk_,pz_=live.value_track(L3,"demo"); assert v_==56.0 and pk_==56.0 and not pz_   # nothing settled since the re-base yet
live.STAKE_SINCE=ss_
print("favorites ok")

# run() checked after every command that paper.db did not change; the fake checked every request's headers and signature
assert all(r[12] in ("demo","prod") for r in rows())
print("live.py: all checks passed")
