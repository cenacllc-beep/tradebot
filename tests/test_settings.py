"""settings.py: the PC settings page that sends the NVIDIA key to GitHub's encrypted secret (fake gh, no network)."""
import os, sys, stat, threading, http.server, urllib.request, urllib.error, tempfile
WORK, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, WORK)
import settings as S
if os.name == "nt":   # the fake gh below is a POSIX script; the cloud test run covers this
    print("settings tests skipped on Windows"); sys.exit(0)

# a fake gh that records its arguments and standard input
bindir = tempfile.mkdtemp(dir=OUT)
log = os.path.join(OUT, "gh.log")
fake = os.path.join(bindir, "gh")
with open(fake, "w") as f:
    f.write("#!/usr/bin/env python3\nimport sys\nopen(%r,'a').write(repr(sys.argv[1:])+' STDIN='+repr(sys.stdin.read() if sys.argv[1:2]==['secret'] else '')+'\\n')\n"
            "sys.exit(0)\n" % log)
os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
os.environ["PATH"] = bindir + os.pathsep + os.environ.get("PATH", "")

KEY = "nvapi-" + "A1b2C3d4" * 6
assert S.valid_key(KEY) == KEY and S.valid_key("  " + KEY + "\n") == KEY
assert S.valid_key("short") is None and S.valid_key("a b" * 20) is None and S.valid_key("x" * 600) is None

ok, msg = S.set_secret(KEY)
assert ok, msg
rows = open(log).read().splitlines()
last = rows[-1]
assert "['secret', 'set', 'NVIDIA_API_KEY', '--repo', 'cenacllc-beep/tradebot']" in last and ("STDIN=" + repr(KEY)) in last, last
assert KEY not in last.split(" STDIN=")[0], "the key must never be on gh's command line"

# a refusing gh: the key never appears in the message shown
class R: returncode = 1; stdout = ""; stderr = "bad " + KEY
ok, msg = S.set_secret(KEY, run=lambda *a, **k: R())
assert not ok and KEY not in msg and "[key]" in msg

# the server: one-time path, localhost Host, Origin check, no logging, stops after a save
tok = "T0k3n"
done = threading.Event()
srv = S.Server(("127.0.0.1", 0), S.make_handler(tok, done))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]

def req(path, data=None, origin=None, host=None):
    r = urllib.request.Request(base + path, data=data, method="POST" if data is not None else "GET")
    if origin: r.add_header("Origin", origin)
    if host: r.add_header("Host", host)
    try:
        with urllib.request.urlopen(r, timeout=10) as resp: return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e: return e.code, e.read().decode()

code, body = req("/wrong/")
assert code == 404
code, body = req("/%s/" % tok)
assert code == 200 and "text-security:disc" in body and "same-origin" not in body and KEY not in body
code, body = req("/%s/key" % tok, b"key=" + KEY.encode(), origin="http://evil.example")
assert code == 403 and not done.is_set()
code, body = req("/%s/key" % tok, b"key=" + KEY.encode(), origin="null")
assert code == 403 and not done.is_set()
code, body = req("/%s/key" % tok, b"key=" + KEY.encode(), host="evil.com:%d" % srv.server_address[1])
assert code == 403 and not done.is_set()
code, body = req("/nottoken/key", b"key=" + KEY.encode())
assert code == 403
code, body = req("/%s/key" % tok, b"key=short")
assert code == 400 and not done.is_set()
n = sum(1 for l in open(log) if l.startswith("['secret'"))
code, body = req("/%s/key" % tok, b"key=" + KEY.encode(), origin=base)
assert code == 200 and "Saved" in body and KEY not in body and done.is_set()
assert sum(1 for l in open(log) if l.startswith("['secret'")) == n + 1   # exactly one save
srv.shutdown()

# the opt-in box (2026-11-27): unticked by default; ticked, the key is also kept on this PC with DPAPI (fake here),
# outside the folder; "Remove the key from this PC" deletes it; the key is never on the page
sys.path.insert(0, os.path.join(WORK, "ops"))
import pc_key as K
class FakeDPAPI(object):
    def protect(self, b): return b"FAKEDPAPI" + bytes(x ^ 0x5A for x in b)
    def unprotect(self, b): return bytes(x ^ 0x5A for x in b[9:])
KP = os.path.join(OUT, "home", ".tradebot", "nvidia.key")
class Store(object):   # pc_key with a fake DPAPI and a key file under OUT
    def supported(self): return True
    def exists(self): return K.exists(KP)
    def store(self, k): return K.store(k, dpapi=FakeDPAPI(), path=KP)
    def remove(self): return K.remove(KP)
assert not K.supported() and S.PCKEY is not None   # off Windows the real store is not offered
body = S.page("t", status=(True, "ok"))
assert 'type=checkbox name=keep value=1 style="width:auto" disabled' in body and "checked" not in body
assert "Remove the key from this PC" in body and "No key is kept on this PC. (Keeping one here needs Windows.)" in body
done2 = threading.Event()
srv = S.Server(("127.0.0.1", 0), S.make_handler(tok, done2, keystore=Store()))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
code, body = req("/%s/" % tok)
import html as _html
assert code == 200 and _html.escape(S.KEEP_LABEL) in body and "checked" not in body
assert "saved on this PC only if you tick the box" in body and "not saved on this PC" not in body   # the label follows the box
assert "never sends money figures, Kalshi account lines" in S.KEEP_LABEL and "status" in S.KEEP_LABEL
assert 'name=keep value=1 style="width:auto" >' in body and "No key is kept on this PC." in body
n = sum(1 for l in open(log) if l.startswith("['secret'"))
code, body = req("/%s/key" % tok, b"key=" + KEY.encode())   # box unticked: GitHub only, nothing kept here
assert code == 200 and not os.path.exists(KP) and sum(1 for l in open(log) if l.startswith("['secret'")) == n + 1
done2.clear()
code, body = req("/%s/key" % tok, b"key=" + KEY.encode() + b"&keep=1", origin=base)
assert code == 200 and "Saved" in body and "Kept on this PC" in body and KEY not in body and done2.is_set(), body
assert os.path.exists(KP) and KEY.encode() not in open(KP, "rb").read() and K.load(dpapi=FakeDPAPI(), path=KP) == KEY
assert "A key is kept on this PC" in body
code, body = req("/%s/remove" % tok, b"remove=1", origin="http://evil.example")
assert code == 403 and os.path.exists(KP)
code, body = req("/%s/remove" % tok, b"remove=1", origin=base)
assert code == 200 and "Removed the key from this PC" in body and not os.path.exists(KP) and "No key is kept on this PC." in body
srv.shutdown()

# other switches (2026-12-02): the own-trades alert level and the kill switch (on only); no real files touched
S.USER_SETTINGS = os.path.join(OUT, "user_settings.json")
assert S.alert_level() == 5.0
for bad in ("0", "101", "abc", "", "5.5"):
    assert S.set_alert_level(bad)[0] is False and not os.path.exists(S.USER_SETTINGS), bad
open(S.USER_SETTINGS, "w").write("{damaged")
assert S.set_alert_level("12")[0] is False and open(S.USER_SETTINGS).read() == "{damaged"   # never drops a damaged file
assert S.set_alert_level("1_0")[0] is False and S.set_alert_level("１０")[0] is False   # strict ASCII digits
open(S.USER_SETTINGS, "w").write('{"other": 1}')
ok, msg = S.set_alert_level("12")
assert ok and S.alert_level() == 12.0 and __import__("json").load(open(S.USER_SETTINGS)) == {"other": 1, "manual_alert_usd": 12}
calls = []
class RK: returncode = 0
S.kill_on = lambda: bool(calls)
S.turn_kill_on.__defaults__ = (lambda argv, **k: (calls.append(argv), RK())[1],)
tok3 = "Tok3"; done3 = threading.Event()
srv = S.Server(("127.0.0.1", 0), S.make_handler(tok3, done3, status=(True, "ok"), keystore=None))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
code, body = req("/%s/" % tok3)
assert code == 200 and "Other switches" in body and "$12" in body and "Off: the bot trades as usual." in body
assert "Stop all trading now" in body and "unkill" in body and "real-money cap and the loss stops" in body
code, body = req("/%s/alert" % tok3, b"alert=7", origin="http://evil.example")
assert code == 403 and S.alert_level() == 12.0
code, body = req("/%s/alert" % tok3, b"alert=500", origin=base)
assert code == 400 and S.alert_level() == 12.0 and "1 to 100" in body
code, body = req("/%s/alert" % tok3, b"alert=7", origin=base)
assert code == 200 and S.alert_level() == 7.0 and "$7" in body and not done3.is_set()
code, body = req("/%s/kill" % tok3, b"kill=1", origin="null")
assert code == 403 and calls == []
code, body = req("/%s/kill" % tok3, b"kill=1", origin=base)
assert code == 200 and len(calls) == 1 and calls[0][-1] == "on" and calls[0][-2].endswith("killswitch.py"), calls
assert "Kill switch ON" in body and "ON: no step that trades" in body and "disabled style" in body
assert "/off" not in body and "unkill" in body   # the page can never turn trading back on
srv.shutdown()

# ---- Kalshi key for the Oracle server (2026-12-25) ----
PEM = "-----BEGIN RSA PRIVATE KEY-----\nMIIEpAIBAAKCAQEAZq9MARKq7Zq9MARK\nabcdEFGH1234\n-----END RSA PRIVATE KEY-----"
assert S.valid_pem(PEM)[0] == PEM + "\n" and S.valid_pem(PEM.replace("\n", "\r\n"))[0] == PEM + "\n"
assert S.valid_pem("hello")[0] is None and S.valid_pem("")[0] is None
assert "password" in S.valid_pem(PEM.replace("RSA PRIVATE KEY-----\nMII", "RSA PRIVATE KEY-----\nProc-Type: 4,ENCRYPTED\nMII"))[1]
assert S.valid_pem(PEM + "\nextra")[0] is None
assert S.valid_pem(PEM.replace("-----\n", "-----   \n").replace("\nabcd", "  \n  abcd"))[0] == PEM + "\n"   # stray spaces trimmed
P8 = PEM.replace("RSA PRIVATE", "PRIVATE")
assert S.valid_pem(P8)[0] == P8 + "\n"                                                  # PKCS#8 too
assert S.valid_pem(PEM.replace("abcdEFGH1234", "not base64!!"))[0] is None
assert S.valid_pem(PEM.replace("MIIEpAIB", "AAAApAIB"))[0] is None                      # not a DER sequence
assert S.REMOTE % "0" == ('umask 077 && mkdir -p ~/.kalshi && chmod 700 ~/.kalshi && F=~/.kalshi/kalshi-prod-key.pem && '
                          'if [ -e "$F" ] && [ "0" != 1 ]; then echo EXISTS; exit 3; fi && trap \'rm -f "$F.tmp"\' EXIT && '
                          'cat > "$F.tmp" && grep -q -- "-----END .*PRIVATE KEY-----" "$F.tmp" && chmod 600 "$F.tmp" && '
                          'mv -f "$F.tmp" "$F" && echo SAVED')
assert S.valid_host("129.153.10.20") == "129.153.10.20" and S.valid_host("x.example.com") == "x.example.com"
assert S.valid_host("1.2.3.4; rm -rf /") is None and S.valid_host("a b") is None and S.valid_host("-oProxyCommand=x") is None
assert S.valid_user("ubuntu") == "ubuntu" and S.valid_user("root;x") is None and S.valid_user("-o") is None
sshkey = os.path.join(OUT, "oracle_test.key"); open(sshkey, "w").write("not a real key")
seen = []
class R:
    def __init__(self, rc, out, err=""): self.returncode, self.stdout, self.stderr = rc, out, err
def fake_ssh(args, input=None, **kw):
    seen.append((args, input)); return R(0, "SAVED\n")
ok, msg = S.send_kalshi_key(PEM + "\n", "129.153.10.20", "ubuntu", sshkey, run=fake_ssh, which=lambda n: "/usr/bin/ssh")
args, inp = seen[-1]
assert ok and "Zq9MARK" not in msg and "live unlock" in msg and inp == (PEM + "\n").encode("ascii")   # bytes: no CRLF on Windows
assert args[:5] == ["/usr/bin/ssh", "-F", "none", "-i", sshkey] and "BatchMode=yes" in args and "ubuntu@129.153.10.20" in args
assert "StrictHostKeyChecking=yes" in args and "StrictHostKeyChecking=accept-new" not in args
assert all("Zq9MARK" not in a for a in args) and '[ "0" != 1 ]' in args[-1] and "chmod 600" in args[-1] and "umask 077" in args[-1]
S.send_kalshi_key(PEM + "\n", "129.153.10.20", "ubuntu", sshkey, replace=True, run=fake_ssh, which=lambda n: "/usr/bin/ssh")
assert '[ "1" != 1 ]' in seen[-1][0][-1]
ok, msg = S.send_kalshi_key(PEM + "\n", "h.example.com", "ubuntu", sshkey, run=lambda a, input=None, **k: R(3, "EXISTS\n"), which=lambda n: "/usr/bin/ssh")
assert not ok and "Replace" in msg
ok, msg = S.send_kalshi_key(PEM + "\n", "h.example.com", "ubuntu", sshkey, run=lambda a, input=None, **k: R(255, "", "denied " + PEM), which=lambda n: "/usr/bin/ssh")
assert not ok and "Zq9MARK" not in msg
for err, word in (("@@@@@@@@\n@ WARNING: UNPROTECTED PRIVATE KEY FILE! @\n@@@@@@@@", "other accounts"),
                  ("ubuntu@h: Permission denied (publickey).", "refused the SSH key"),
                  ("Host key verification failed.", "fingerprint"), ("ssh: connect to host h port 22: Connection timed out", "did not answer")):
    ok, msg = S.send_kalshi_key(PEM + "\n", "h.example.com", "ubuntu", sshkey, run=lambda a, input=None, **k: R(255, "", err), which=lambda n: "/usr/bin/ssh")
    assert not ok and word in msg and "ssh -i" in msg, (err, msg)
assert not S.send_kalshi_key(PEM + "\n", "h.example.com", "ubuntu", os.path.join(OUT, "a%d.key"), run=fake_ssh, which=lambda n: "/x")[0]
assert not S.send_kalshi_key(PEM + "\n", "h.example.com", "ubuntu", os.path.join(OUT, "missing.key"), run=fake_ssh, which=lambda n: "/x")[0]
assert not S.send_kalshi_key(PEM + "\n", "h.example.com", "ubuntu", sshkey, run=fake_ssh, which=lambda n: None)[0]
# through the page: Origin check, validation, the key never echoed, the config remembered (not the key)
S.SERVER_CFG = os.path.join(OUT, "server.json")
real_send = S.send_kalshi_key
S.send_kalshi_key = lambda pem, h, u, k, replace=False: (seen.append(("page", pem, h, u, k, replace)) or (True, "Saved on the server"))
done4 = threading.Event(); tok4 = "K4"
srv = S.Server(("127.0.0.1", 0), S.make_handler(tok4, done4, status=(True, "ok"), keystore=None))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
from urllib.parse import urlencode
form = urlencode(dict(host="129.153.10.20", user="ubuntu", sshkey=sshkey, pem=PEM)).encode()
code, body = req("/%s/kalshi" % tok4, form, origin="http://evil.example")
assert code == 403 and not done4.is_set()
code, body = req("/%s/kalshi" % tok4, form, origin="null")
assert code == 403 and not done4.is_set()
code, body = req("/%s/kalshi" % tok4, b"x" * 40000, origin=base)
assert code == 400 and not done4.is_set()
code, body = req("/%s/kalshi" % tok4, urlencode(dict(host="bad host", user="ubuntu", sshkey=sshkey, pem=PEM)).encode(), origin=base)
assert code == 400 and "Zq9MARK" not in body and not done4.is_set()
code, body = req("/%s/kalshi" % tok4, urlencode(dict(host="129.153.10.20", user="ubuntu", sshkey=sshkey, pem="nope")).encode(), origin=base)
assert code == 400 and "does not look like" in body
code, body = req("/%s/kalshi" % tok4, form, origin=base)
assert code == 200 and "Saved on the server" in body and "Zq9MARK" not in body and done4.is_set()
assert seen[-1][1] == PEM + "\n" and seen[-1][2:] == ("129.153.10.20", "ubuntu", sshkey, False)
cfg = open(S.SERVER_CFG).read()
assert "129.153.10.20" in cfg and "Zq9MARK" not in cfg and "PRIVATE" not in cfg
code, body = req("/%s/" % tok4)   # the page remembers the address, never the key
srv.shutdown()
S.send_kalshi_key = real_send

# no key file anywhere in the work tree, and the module never touches the trading files
src = open(os.path.join(WORK, "settings.py")).read()
srv_part = src[src.index("def valid_host"):src.index("def set_secret")]   # the server-key section, checked above
doc_part = src[src.index("Kalshi key for the Oracle server (added"):src.index("Optional (added 2026-11-27)")]
page_part = src[src.index("<h2>Kalshi key for the Oracle server</h2>"):src.index("<h2>Other switches</h2>")]
const_part = src[src.index("MAX_PEM = 8192"):src.index("LIFETIME = ")]   # the server-key constants (remote command)
core_src = src.replace(srv_part, "").replace(doc_part, "").replace(page_part, "").replace(const_part, "")
assert "cat > \"$F.tmp\"" in const_part and "chmod 600" in const_part
for bad in ("live.py", "paper.db", "live.db", "/portfolio", "import live", ".kalshi"):
    assert bad not in core_src.replace("It never touches live.py, paper.db or live.db", ""), bad
assert "open(" not in srv_part.replace("with open(path or SERVER_CFG", "").replace("with open(tmp,", "") and "pem" not in srv_part[srv_part.index("def save_server_cfg"):srv_part.index("def send_kalshi_key")]
assert "input=pem" in srv_part and "import live" not in src and "live.py setup" in doc_part
src = core_src
alert_src = src[src.index("def set_alert_level"):src.index("def kill_on")]   # the one place that writes a file: the alert level
rest = src.replace(alert_src, "")
assert "log_message" in src and "127.0.0.1" in src and " open(" not in rest.replace("webbrowser.open(", "") and "write(" not in rest.replace("self.wfile.write(", "")
assert "user_settings.json" in src and "key" not in alert_src.lower().replace("keeping its other keys", "").replace("drop its other keys", "")   # the key never goes there
print("settings tests passed")
