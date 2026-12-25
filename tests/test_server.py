"""The Oracle Cloud server files (2026-12-25): run.sh does the same steps as run.bat, in the same order, for every
command; the cron block holds the four jobs; a smoke run of run.sh in a scratch copy."""
import os, re, shutil, subprocess, sys
WORK, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
bat = open(os.path.join(WORK, "run.bat"), encoding="utf-8").read()
sh = open(os.path.join(WORK, "run.sh"), encoding="utf-8").read()

def bat_steps(label):
    i = bat.index("\n:%s\n" % label) if "\n:%s\n" % label in bat else bat.index("\n:%s\r\n" % label)
    j = bat.find("\n:", i + 2)
    blk = bat[i:j if j > 0 else None]
    return [m.replace("\\", "/").split()[0] for m in re.findall(r'"%PY%" ([^\r\n]+)', blk) if not m.startswith("-c")]

def sh_steps(func):
    i = sh.index("%s() {" % func)
    blk = sh[i:sh.index("\n}\n", i)]
    return [m.split()[0] for m in re.findall(r'"\$PY" ([^\n]+)', blk) if not m.startswith("-c")]

for lab in ("scan", "settle", "hourly"):
    assert bat_steps(lab) == sh_steps(lab), (lab, bat_steps(lab), sh_steps(lab))
# every run.bat command has a run.sh case
cmds = re.findall(r'if /i "%~1"=="(\w+)" goto', bat)
for c in cmds:
    assert re.search(r"^\s+%s\)" % c, sh, re.M), c
# the Linux script keeps the kill-switch-first rule and LF endings
assert sh.index("core.kill_file()") < sh.index("backup.py prescan") < sh.index("main.py scan") < sh.index("live.py mirror")
assert "\r" not in sh and sh.startswith("#!/usr/bin/env bash")

cron = subprocess.run(["bash", os.path.join(WORK, "ops", "server", "install_cron.sh"), "--show"], capture_output=True, text=True).stdout
for line in ("@reboot sleep 120", "evening.cron.lock", "settle.cron.lock", "hourly.cron.lock", "live15.cron.log", "CRON_TZ=America/La_Paz", "55 20 * * *", "jobs.py evening", "51 14 * * *", "jobs.py settle", "20 * * * *",
             "jobs.py hourly", "1,16,31,46 * * * *", "flock -n", "research/live15.py tick"):
    assert line in cron, line
r0 = subprocess.run(["bash", os.path.join(WORK, "ops", "server", "install_cron.sh")], capture_output=True, text=True)
assert r0.returncode == 2 and "--pc-tasks-are-off" in r0.stdout   # never installs without the switch-over flag
setup = open(os.path.join(WORK, "ops", "server", "setup_server.sh"), encoding="utf-8").read()
assert ".kalshi" not in setup.replace("never touches ~/.kalshi", "") and "crontab" not in setup and "ufw" not in setup

# smoke: run.sh in a scratch copy (kill status reads the folder only; unknown command prints usage)
S = os.path.join(OUT, "scratch")
shutil.rmtree(S, ignore_errors=True)
shutil.copytree(WORK, S, ignore=shutil.ignore_patterns(".git", "graphify-out", "paper.db", "live.db", "backups", "logs", "data", "results"))
env = dict(os.environ, TRADEBOT_PY=sys.executable)
r = subprocess.run(["bash", os.path.join(S, "run.sh"), "kill", "status"], capture_output=True, text=True, env=env, timeout=60)
assert r.returncode in (0, 1) and r.stdout.strip(), (r.returncode, r.stdout, r.stderr)
r = subprocess.run(["bash", os.path.join(S, "run.sh"), "nonsense"], capture_output=True, text=True, env=env, timeout=60)
assert r.returncode == 1 and "Usage" in r.stdout
r = subprocess.run(["bash", os.path.join(S, "run.sh"), "kill", "off"], capture_output=True, text=True, env=env, timeout=60)
assert r.returncode == 1 and "yourself" in r.stdout
# the scan's exit-code branches, with a fake Python that answers by script name (kill check, backup, main)
fake = os.path.join(OUT, "fakepy")
def scan_with(kill, backup, main):
    with open(fake, "w") as f:
        f.write('#!/usr/bin/env bash\necho "$1 $2" >> %s\n' % os.path.join(OUT, "calls.txt") +
                'case "$1" in -c) exit %d;; backup.py) [ "$2" = prescan ] && exit %d; exit 0;; main.py) exit %d;; esac\nexit 0\n' % (kill, backup, main))
    os.chmod(fake, 0o755)
    open(os.path.join(S, "paper.db"), "w").close()
    if os.path.exists(os.path.join(OUT, "calls.txt")):
        os.remove(os.path.join(OUT, "calls.txt"))
    r = subprocess.run(["bash", os.path.join(S, "run.sh"), "scan"], capture_output=True, text=True, env=dict(os.environ, TRADEBOT_PY=fake), timeout=60)
    calls = [l.split()[0] for l in open(os.path.join(OUT, "calls.txt")).read().split("\n") if l.strip()]
    return r.returncode, calls
rc, calls = scan_with(2, 0, 0); assert rc == 0 and "main.py" not in calls and "live.py" not in calls, calls      # kill on
rc, calls = scan_with(1, 0, 0); assert rc == 1 and "main.py" not in calls, calls                                  # kill unknown
rc, calls = scan_with(0, 4, 0); assert rc == 1 and "main.py" not in calls, calls                                  # backup failed
rc, calls = scan_with(0, 3, 0); assert rc == 0 and "main.py" in calls and "live.py" not in calls, calls           # live.db backup failed
rc, calls = scan_with(0, 1, 0); assert rc == 1 and "main.py" not in calls, calls
rc, calls = scan_with(0, 0, 1); assert rc == 1 and "live.py" not in calls and calls[-1] == "freshness.py", calls  # scan failed
rc, calls = scan_with(0, 0, 0); assert rc == 0 and calls.count("live.py") == 2 and calls[-1] == "freshness.py", calls
print("test_server: all passed")
