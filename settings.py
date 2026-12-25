"""Settings page for the PC: `.\\run settings` (added 2026-11-26 at the user's request, CLAUDE.md section 3).

Opens a page in the browser where the user types the NVIDIA API key for the backup AI. The key goes straight to
GitHub's encrypted repository secret NVIDIA_API_KEY through GitHub's own command-line tool (`gh secret set`, key on
standard input, never on a command line), so the GitHub jobs can use it. The key is never written to a log, the
page, the dashboard or this folder, and it is never shown again; it is written to disk only, encrypted and outside this
folder, when the user ticks the box described below.

Safety: the page is served only on 127.0.0.1 (this PC), on a random port, under a random one-time path; a form post must
carry that path's token and come from the same page (Origin check); the helper stops after a successful save, after 10
minutes, or when the window is closed with Ctrl+C. It never touches live.py, paper.db or live.db, and the Kalshi key
only passes through, as described next.
Standard library only. Needs GitHub's tool installed and signed in once (`gh auth login`); the page says so if not.

Kalshi key for the Oracle server (added 2026-12-25 at the user's request "Add a setting option in the dashboard to add
the api key securely for oracle"): a second form takes the server's address, the SSH key file that opens it (its path
only; the file itself is never read by this page) and the Kalshi private key pasted into a masked box. The key travels
only in memory and only on SSH's standard input to the server, where it is written to ~/.kalshi/kalshi-prod-key.pem
(folder 700, file 600) for live.py there; it is never written on this PC, never logged, never shown again, and Claude
never sees it. An existing key on the server is replaced only when the user ticks the box. live.py setup (Key ID),
`live use prod` and `live unlock` stay commands the user types himself in an SSH terminal: this page never runs live.py.
The server's address, user and SSH key path (not secret) are remembered in %USERPROFILE%\\.tradebot\\server.json.

Optional (added 2026-11-27): a checkbox, unticked by default (KEEP_LABEL below). Ticked, the key is also stored by
ops/pc_key.py with Windows DPAPI (machine scope, so it works in signed-out scheduled runs) in
%USERPROFILE%\\.tradebot\\nvidia.key, outside this folder, with file permissions for the current user only, so
ops/pc_report.py can word the PC's own reports when Claude is unavailable. Unticked, nothing is kept on the PC. "Remove the key from this PC" deletes that file. The key is still never shown, logged or put in this folder.
"""
import html, http.server, json, os, tempfile, secrets, shutil, socket, subprocess, sys, threading, time, webbrowser
from urllib.parse import parse_qs
try:
    from ops import pc_key as PCKEY   # DPAPI key file outside the folder (only when the box is ticked)
except Exception:  # noqa: BLE001
    PCKEY = None

import re   # noqa: E402

REPO = "cenacllc-beep/tradebot"
MAX_PEM = 8192
SERVER_CFG = os.path.join(os.path.expanduser("~"), ".tradebot", "server.json")
SERVER_KEY = "kalshi-prod-key.pem"
REMOTE = ('umask 077 && mkdir -p ~/.kalshi && chmod 700 ~/.kalshi && F=~/.kalshi/%s && '
          'if [ -e "$F" ] && [ "%%s" != 1 ]; then echo EXISTS; exit 3; fi && '
          "trap 'rm -f \"$F.tmp\"' EXIT && "
          'cat > "$F.tmp" && grep -q -- "-----END .*PRIVATE KEY-----" "$F.tmp" && chmod 600 "$F.tmp" && '
          'mv -f "$F.tmp" "$F" && echo SAVED' % SERVER_KEY)
SSH_HINTS = (("UNPROTECTED PRIVATE KEY FILE", "Windows' ssh refused the SSH key file because other accounts can read it. "
              "Right-click it > Properties > Security and leave only your own account, then try again."),
             ("Permission denied", "The server refused the SSH key: check the server user (ubuntu) and that this is the key "
              "file Oracle gave you for this server (not your Kalshi key)."),
             ("Host key verification failed", "This PC has not confirmed the server's identity yet. Open a terminal, run "
              "the ssh command below once and answer yes to the fingerprint question, then try again."),
             ("REMOTE HOST IDENTIFICATION HAS CHANGED", "The server's identity changed since you last connected: stop and "
              "check the IP in Oracle's console before sending any key."),
             ("passphrase", "The SSH key file has a passphrase, which this page cannot type. Use a key without one."),
             ("timed out", "The server did not answer: check the IP and that the instance is running."),
             ("Could not resolve", "That server address could not be found."))
SECRET = "NVIDIA_API_KEY"
LIFETIME = 600          # seconds before the helper stops by itself
MAX_KEY = 512


def gh_path():
    return shutil.which("gh")


def gh_status():
    """(ok, text): is GitHub's tool installed and signed in? Text is safe to show (no tokens)."""
    exe = gh_path()
    if not exe:
        return False, ("GitHub's tool (gh) is not installed. Install it once with: winget install --id GitHub.cli "
                       "then open a NEW terminal, run: gh auth login, and run .\\run settings again")
    try:
        r = subprocess.run([exe, "auth", "status", "--hostname", "github.com"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30)
    except Exception as e:  # noqa: BLE001
        return False, "Could not run gh: %s" % type(e).__name__
    if r.returncode != 0:
        return False, "GitHub's tool is installed but not signed in. Run once in a terminal: gh auth login"
    return True, "GitHub's tool is installed and signed in."


def valid_key(k):
    """A pasted key: one line, printable, 20-512 characters. Returns the cleaned key or None."""
    k = (k or "").strip()
    if not (20 <= len(k) <= MAX_KEY) or any(c.isspace() for c in k) or not k.isprintable():
        return None
    return k


def valid_host(h):
    h = (h or "").strip()
    if re.fullmatch(r"(25[0-5]|2[0-4]\d|1?\d?\d)(\.(25[0-5]|2[0-4]\d|1?\d?\d)){3}", h):
        return h
    if re.fullmatch(r"(?=.{1,253}$)[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+", h):
        return h
    return None


def valid_user(u):
    u = (u or "").strip()
    return u if re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}", u) else None


def valid_pem(text):
    """A pasted unencrypted PEM private key (what Kalshi gives: PKCS#1 'RSA PRIVATE KEY' or PKCS#8 'PRIVATE KEY'):
    returns (cleaned text, None) or (None, reason). Each line is trimmed; the body must be base64 of a DER sequence."""
    t = "\n".join(l.strip() for l in (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n") if l.strip())
    if not t:
        return None, "Paste the Kalshi private key (the text of the .pem or .txt file Kalshi gave you)."
    if len(t) > MAX_PEM or not all(32 <= ord(c) < 127 or c == "\n" for c in t):
        return None, "That does not look like a Kalshi private key file."
    first, last = t.split("\n")[0], t.split("\n")[-1]
    if "ENCRYPTED" in t.upper():
        return None, "That key is password-protected; live.py needs the plain key Kalshi gave you."
    if not (re.fullmatch(r"-----BEGIN (RSA |EC )?PRIVATE KEY-----", first) and re.fullmatch(r"-----END (RSA |EC )?PRIVATE KEY-----", last)):
        return None, "That does not look like a private key: it must start with -----BEGIN ... PRIVATE KEY----- and end with -----END ... PRIVATE KEY-----."
    body = t.split("\n")[1:-1]
    if not body or not all(re.fullmatch(r"[A-Za-z0-9+/=]{1,76}", l) for l in body):
        return None, "The key's middle lines are not the usual key text; copy the whole file again."
    try:
        import base64
        if base64.b64decode("".join(body), validate=True)[:1] != b"\x30":
            raise ValueError
    except Exception:  # noqa: BLE001
        return None, "The key's middle lines do not decode as a key; copy the whole file again."
    return t + "\n", None


def server_cfg(path=None):
    try:
        with open(path or SERVER_CFG, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_server_cfg(host, user, sshkey, path=None):
    path = path or SERVER_CFG
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dict(host=host, user=user, ssh_key=sshkey), f)
        os.replace(tmp, path)
    except OSError:
        pass


def send_kalshi_key(pem, host, user, sshkey, replace=False, run=subprocess.run, which=shutil.which):
    """Write the key to the server's ~/.kalshi over SSH, the key only on standard input. Returns (ok, message)."""
    exe = which("ssh")
    if not exe:
        return False, "Windows' SSH tool (ssh) was not found. It comes with Windows 10 and 11 (Settings > Optional features > OpenSSH Client)."
    if "%" in sshkey or not os.path.isfile(sshkey):
        return False, "The SSH key file was not found at that path."
    args = [exe, "-F", "none", "-i", sshkey, "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=15",
            "-o", "IdentitiesOnly=yes", "%s@%s" % (user, host), REMOTE % ("1" if replace else "0")]
    try:   # bytes on standard input: no CRLF translation on Windows
        r = run(args, input=pem.encode("ascii"), capture_output=True, timeout=60)
    except Exception as e:  # noqa: BLE001
        return False, "Could not run ssh: %s" % type(e).__name__
    so = (r.stdout or b"").decode("utf-8", "replace") if isinstance(r.stdout, bytes) else (r.stdout or "")
    se = (r.stderr or b"").decode("utf-8", "replace") if isinstance(r.stderr, bytes) else (r.stderr or "")
    body = [l for l in pem.split("\n")[1:-2] if len(l) >= 8]
    se = "\n".join(l for l in se.split("\n") if not any(b in l for b in body))   # never echo a line of the key
    hint = "ssh -i \"%s\" %s@%s" % (sshkey, user, host)
    r.stdout = so
    if r.returncode == 0 and "SAVED" in so:
        return True, ("Saved on the server as ~/.kalshi/%s (only your server account can read it). Next, in a terminal: "
                      "ssh -i \"%s\" %s@%s then: cd ~/tradebot && ./run.sh live setup (type the Key ID; key file: "
                      "~/.kalshi/%s). Real money still needs ./run.sh live use prod and ./run.sh live unlock, typed by you."
                      % (SERVER_KEY, sshkey, user, host, SERVER_KEY))
    if r.returncode == 3 or "EXISTS" in so:
        return False, "The server already has a Kalshi key. Tick \"Replace the key on the server\" to overwrite it."
    for needle, words in SSH_HINTS:
        if needle.lower() in se.lower():
            return False, words + " (" + hint + ")"
    last = [l.strip() for l in se.split("\n") if l.strip() and not set(l.strip()) <= set("@")]
    return False, "The server did not accept it: %s (%s)" % ((last[-1] if last else "no message")[:200], hint)


def set_secret(key, run=subprocess.run):
    """Send the key to GitHub's encrypted secret. The key travels only on standard input. Returns (ok, message)."""
    exe = gh_path()
    if not exe:
        return False, "GitHub's tool (gh) is not installed."
    try:
        r = run([exe, "secret", "set", SECRET, "--repo", REPO], input=key, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=60)
    except Exception as e:  # noqa: BLE001
        return False, "Could not run gh: %s" % type(e).__name__
    if r.returncode == 0:
        return True, "Saved. GitHub now holds the key encrypted as %s; the backup AI uses it from its next run." % SECRET
    err = (r.stderr or r.stdout or "").replace(key, "[key]")
    return False, "GitHub refused: %s" % err.strip()[:300]


PAGE = """<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Tradebot settings</title><style>
:root{--bg:#f6f7f9;--fg:#1b1f24;--card:#fff;--line:#d9dde3;--ok:#1a7f37;--bad:#b42318;--btn:#1f5fbf}
@media (prefers-color-scheme:dark){:root{--bg:#111418;--fg:#e6e8eb;--card:#1a1e24;--line:#30363d;--ok:#3fb950;--bad:#f85149;--btn:#4c8dff}}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,Segoe UI,sans-serif}
main{max-width:640px;margin:32px auto;padding:0 16px}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px}
h1{font-size:22px;margin:0 0 12px}h2{font-size:17px;margin:0 0 8px}p{margin:8px 0}.ok{color:var(--ok)}.bad{color:var(--bad)}
input{width:100%%;box-sizing:border-box;padding:10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg);font:inherit}
button{margin-top:12px;padding:10px 16px;border:0;border-radius:6px;background:var(--btn);color:#fff;font:inherit;cursor:pointer}
small{opacity:.8}</style></head><body><main><h1>Tradebot settings</h1><div class=card>
<h2>Backup AI: NVIDIA API key</h2><p class="%(cls)s">%(status)s</p>%(msg)s
<form method=post action="/%(tok)s/key" autocomplete=off>
<label for=k>Paste the key. It is sent to GitHub's encrypted secrets and not shown again. It is saved on this PC only if you tick the box below; unticked, nothing is saved here.</label>
<input id=k name=key type=text autocomplete=off autocapitalize=off spellcheck=false required minlength=20 maxlength=512 style="-webkit-text-security:disc">
<p><small>If the browser offers to save it as a password, choose Never.</small></p>
<p><label><input type=checkbox name=keep value=1 style="width:auto" %(kdis)s> %(keeplabel)s</label></p>
<button type=submit %(dis)s>Save</button></form>
<form method=post action="/%(tok)s/remove"><input type=hidden name=remove value=1><p><small>%(pcstate)s</small></p>
<button type=submit %(rdis)s>Remove the key from this PC</button></form>
<p><small>This page works only on this PC and stops after a save or after 10 minutes. Close it with Ctrl+C in the window
that opened it. To change the key later, run <code>.\\run settings</code> again.</small></p></div>
<div class=card style="margin-top:16px"><h2>Kalshi key for the Oracle server</h2>%(msg3)s
<p>For the bot on your Oracle Cloud server. The key goes straight to the server over SSH and is saved there for the bot
only; nothing is kept on this PC, and it is never shown again. Use a new key made for the server (a trade-only key if
Kalshi offers one).</p>
<form method=post action="/%(tok)s/kalshi" autocomplete=off>
<label for=h>Server address (public IP)</label><input id=h name=host type=text value="%(host)s" maxlength=253 required>
<label for=u>Server user</label><input id=u name=user type=text value="%(suser)s" maxlength=32 required>
<label for=s>SSH key file on this PC (path only; this page does not open it)</label><input id=s name=sshkey type=text value="%(sshkey)s" maxlength=400 required>
<label for=p>Kalshi private key (not your Oracle SSH key): open the key file Kalshi gave you in Notepad, copy everything, paste here. It is masked in Edge and Chrome.</label>
<textarea id=p name=pem rows=6 autocomplete=off autocapitalize=off spellcheck=false required maxlength=8192
 style="width:100%%;box-sizing:border-box;padding:10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg);font:13px monospace;-webkit-text-security:disc"></textarea>
<p><label><input type=checkbox name=replace value=1 style="width:auto"> Replace the key on the server if one is there</label></p>
<button type=submit>Send to the server</button></form>
<p><small>Before the first send, connect once in a terminal with <code>ssh -i "your SSH key file" ubuntu@IP</code> and answer
yes to the fingerprint question, so this page only ever talks to that server. After it is saved, you type <code>./run.sh live setup</code>, then <code>live use prod</code> and <code>live unlock</code>
yourself in an SSH terminal: no page can turn real money on.</small></p></div>
<div class=card style="margin-top:16px"><h2>Other switches</h2>%(msg2)s
<p><b>Your own trades alert.</b> The PC's report warns you (and shows a Windows pop-up) when trades you placed yourself,
not the bot, lost more than this many dollars in the last 7 days. Now: <b>$%(alert)s</b>.</p>
<form method=post action="/%(tok)s/alert"><input name=alert type=number min=1 max=100 step=1 value="%(alert)s" style="width:8em">
<button type=submit>Save alert level</button></form>
<p style="margin-top:18px"><b>Kill switch.</b> %(killstate)s</p>
<form method=post action="/%(tok)s/kill"><input type=hidden name=kill value=1>
<button type=submit %(killdis)s style="background:var(--bad)">Stop all trading now</button></form>
<p><small>Letting the bot trade again (turning the switch off) stays the typed command <code>.\\run unkill</code>, so no page or script can restart trading.</small></p>
<p style="margin-top:18px"><b>9:25 PM evening report (Claude).</b> It is a Claude scheduled task, so this page cannot switch it:
open Claude, go to your scheduled tasks and turn on "Tradebot evening report". The PC writes its own backup report either way.</p>
<p><small>Not on this page on purpose: the real-money cap and the loss stops, so no click can loosen them.</small></p>
</div></main></body></html>"""


KEEP_LABEL = ("Also keep the key on this PC, encrypted, in a file only my Windows account can open (administrators on this PC "
              "could still decrypt it). When Claude is unavailable, the PC then sends NVIDIA its scheduled job's status "
              "lines (settle and scan counts, problems, the stored gate verdict, the freshness line) to word its report. "
              "It never sends money figures, Kalshi account lines, keys or e-mail addresses.")


HERE = os.path.dirname(os.path.abspath(__file__))
USER_SETTINGS = os.path.join(HERE, "logs", "user_settings.json")


def alert_level(path=None):
    """The current own-trades alert level (account_alerts' reader: 1-100, else $5)."""
    try:
        import account_alerts
        return account_alerts.get_manual_alert_usd(path or USER_SETTINGS)
    except Exception:  # noqa: BLE001
        return 5.0


def set_alert_level(raw, path=None):
    """Save a whole-dollar level from 1 to 100 into logs/user_settings.json, keeping its other keys. Returns (ok, msg)."""
    t = str(raw if raw is not None else "").strip()
    if not t or len(t) > 3 or any(c not in "0123456789" for c in t):
        return False, "The alert level must be a whole number of dollars from 1 to 100."
    v = int(t)
    if not 1 <= v <= 100:
        return False, "The alert level must be a whole number of dollars from 1 to 100."
    p = path or USER_SETTINGS
    data = {}
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:  # noqa: BLE001
            data = None
        if not isinstance(data, dict):   # damaged: refuse rather than drop its other keys
            return False, "logs\\user_settings.json is damaged; fix or delete it, then save again."
    data["manual_alert_usd"] = v
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), suffix=".tmp")   # unique per save (threaded server)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1)
        os.replace(tmp, p)
    except OSError as e:
        return False, "Could not save the alert level: %s" % type(e).__name__
    return True, "Saved: you are warned when your own trades lose more than $%d in 7 days." % v


def kill_on():
    """Is the kill switch on? Uses core.kill_file (any KILL file; an unreadable folder counts as on)."""
    try:
        import core
        return bool(core.kill_file())
    except Exception:  # noqa: BLE001  (fail closed: shown as on)
        return True


def turn_kill_on(run=subprocess.run):
    """Turn the kill switch ON exactly as `.\\run kill` does (killswitch.py on). It can never turn it off."""
    try:
        r = run([sys.executable, os.path.join(HERE, "killswitch.py"), "on"], capture_output=True, text=True, timeout=30,
                stdin=subprocess.DEVNULL)
    except Exception as e:  # noqa: BLE001
        return False, "Could not run the kill switch: %s" % type(e).__name__
    if r.returncode == 0 and kill_on():
        return True, "Kill switch ON. Nothing that trades will run until you type .\\run unkill in PowerShell."
    return False, "The kill switch did not turn on; use .\\run kill in PowerShell."


def page(tok, msg="", ok=None, status=None, keystore=None, msg2="", msg3="", ok3=None):
    gok, gtext = status or gh_status()
    ks = keystore if keystore is not None else PCKEY
    local = bool(ks is not None and ks.supported())
    kept = bool(ks is not None and ks.exists())
    m = ""
    if msg:
        m = '<p class="%s"><b>%s</b></p>' % ("ok" if ok else "bad", html.escape(msg))
    pcstate = ("A key is kept on this PC, encrypted for your Windows account only." if kept else
               "No key is kept on this PC." + ("" if local else " (Keeping one here needs Windows.)"))
    m2 = ""
    if msg2:
        m2 = '<p class="%s"><b>%s</b></p>' % ("ok" if ok else "bad", html.escape(msg2))
    m3 = ""
    if msg3:
        m3 = '<p class="%s"><b>%s</b></p>' % ("ok" if ok3 else "bad", html.escape(msg3))
    cfg = server_cfg()
    killed = kill_on()
    killstate = ("ON: no step that trades will run until you type .\\run unkill." if killed else
                 "Off: the bot trades as usual.")
    return PAGE % dict(cls="ok" if gok else "bad", status=html.escape(gtext), msg=m, tok=tok, msg3=m3,
                       host=html.escape(str(cfg.get("host") or "")), suser=html.escape(str(cfg.get("user") or "ubuntu")),
                       sshkey=html.escape(str(cfg.get("ssh_key") or os.path.join(os.path.expanduser("~"), ".ssh", "oracle_tradebot.key"))),
                       msg2=m2, alert=html.escape("%g" % alert_level()), killstate=html.escape(killstate),
                       killdis="disabled" if killed else "",
                       dis="" if (gok or local) else "disabled", kdis="" if local else "disabled",
                       pcstate=html.escape(pcstate), rdis="" if kept else "disabled", keeplabel=html.escape(KEEP_LABEL))


class Server(http.server.ThreadingHTTPServer):
    """Threads (an idle browser connection cannot block the page or the shutdown) and an exclusive port: on Windows
    SO_EXCLUSIVEADDRUSE, elsewhere no SO_REUSEADDR, so no other process can bind the same 127.0.0.1 port."""
    allow_reuse_address = False
    daemon_threads = True

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        http.server.HTTPServer.server_bind(self)


def make_handler(tok, done, status=None, keystore=None):
    st = {"v": status}
    ks = keystore if keystore is not None else PCKEY

    def pg(msg="", ok=None, msg2="", msg3="", ok3=None):
        return page(tok, msg, ok, gh_state(), ks, msg2, msg3, ok3)

    def gh_state():
        if st["v"] is None:
            st["v"] = gh_status()
        return st["v"]

    class H(http.server.BaseHTTPRequestHandler):
        server_version = "tradebot-settings"
        timeout = 15

        def log_message(self, *a):   # never log requests (a form body could hold the key)
            pass

        def _send(self, code, body):
            b = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "same-origin")   # no-referrer would make the form post Origin: null
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if not secrets.compare_digest(self.path, "/%s/" % tok) or not self._host_ok():
                return self._send(404, "Not found")
            self._send(200, pg())

        def _host_ok(self):
            return self.headers.get("Host", "") == "127.0.0.1:%d" % self.server.server_address[1]

        def do_POST(self):
            here = "127.0.0.1:%d" % self.server.server_address[1]
            origin = self.headers.get("Origin")
            is_key = secrets.compare_digest(self.path, "/%s/key" % tok)
            is_rm = secrets.compare_digest(self.path, "/%s/remove" % tok)
            is_alert = secrets.compare_digest(self.path, "/%s/alert" % tok)
            is_kill = secrets.compare_digest(self.path, "/%s/kill" % tok)
            is_kalshi = secrets.compare_digest(self.path, "/%s/kalshi" % tok)
            if (not (is_key or is_rm or is_alert or is_kill or is_kalshi) or not self._host_ok()
                    or (origin is not None and origin != "http://" + here)):   # "null" and other sites refused
                return self._send(403, "Refused")
            if is_kalshi:
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    n = 0
                if n <= 0 or n > 4 * MAX_PEM:
                    return self._send(400, pg(ok3=False, msg3="Nothing usable was sent."))
                form = parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
                host = valid_host((form.get("host") or [""])[0])
                user = valid_user((form.get("user") or [""])[0])
                sshkey = (form.get("sshkey") or [""])[0].strip()
                replace = (form.get("replace") or [""])[0] == "1"
                pem, why = valid_pem((form.get("pem") or [""])[0])
                form = None
                if not host or not user or not sshkey or len(sshkey) > 400:
                    pem = None
                    return self._send(400, pg(ok3=False, msg3="Check the server address, user and SSH key path."))
                if pem is None:
                    return self._send(400, pg(ok3=False, msg3=why))
                ok, msg = send_kalshi_key(pem, host, user, sshkey, replace)
                pem = None
                if ok:
                    save_server_cfg(host, user, sshkey)
                self._send(200 if ok else 502, pg(ok3=ok, msg3=msg))
                if ok:
                    done.set()
                return None
            if is_kill:
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    n = 0
                if n > 256:
                    return self._send(400, pg(ok=False, msg2="Nothing usable was sent."))
                if n > 0:
                    self.rfile.read(n)
                ok, msg = turn_kill_on()
                return self._send(200 if ok else 500, pg(ok=ok, msg2=msg))
            if is_alert:
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    n = 0
                if n <= 0 or n > 256:
                    return self._send(400, pg(ok=False, msg2="Nothing usable was sent."))
                form = parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
                ok, msg = set_alert_level((form.get("alert") or [""])[0])
                return self._send(200 if ok else 400, pg(ok=ok, msg2=msg))
            if is_rm:
                if ks is None:
                    return self._send(400, pg("Keeping a key on this PC is not available here.", False))
                ok, msg = ks.remove()
                return self._send(200 if ok else 500, pg(msg, ok))
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = 0
            if n <= 0 or n > 4096:
                return self._send(400, pg("Nothing usable was sent.", False))
            form = parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
            key = valid_key((form.get("key") or [""])[0])
            keep = (form.get("keep") or [""])[0] == "1"
            form = None
            if not key:
                return self._send(400, pg("That does not look like a key (one line, 20-512 characters).", False))
            gok, gtext = gh_state()
            results = []
            if gok or not keep:   # GitHub as before; skipped only when the user asked for this PC and gh is not ready
                results.append(set_secret(key))
            else:
                results.append((None, "GitHub was not updated: " + gtext))
            if keep:
                results.append(ks.store(key) if ks is not None else (False, "Keeping the key on this PC is not available here."))
            key = None
            tried = [r for r in results if r[0] is not None]
            ok = bool(tried) and all(r[0] for r in tried)
            self._send(200 if any(r[0] for r in tried) else 502, pg(" ".join(r[1] for r in results), ok))
            if ok:
                done.set()
    return H


def main(open_browser=True):
    tok = secrets.token_urlsafe(24)
    done = threading.Event()
    srv = Server(("127.0.0.1", 0), make_handler(tok, done))
    url = "http://127.0.0.1:%d/%s/" % (srv.server_address[1], tok)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print("Tradebot settings: %s" % url)
    print("This window must stay open while you use the page; it stops after a save or after 10 minutes.")
    if open_browser:
        webbrowser.open(url)
    end = time.time() + LIFETIME
    try:
        while not done.is_set() and time.time() < end:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    try:
        time.sleep(1)   # let the last page finish loading
    except KeyboardInterrupt:
        pass
    srv.shutdown()
    print("Settings closed." + (" The key was saved." if done.is_set() else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
