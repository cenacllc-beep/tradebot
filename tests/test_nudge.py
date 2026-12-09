"""ops/nudge.py: starts a watched workflow only when none is queued or running and its last run is overdue (fake API)."""
import os, sys
WORK, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(WORK, "ops"))
import nudge as N

NOW = 1797000000.0   # 2026-12-11, after PLAN23's start
def iso(t):
    import time
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))

def fake(runs_by_wf):
    calls = []
    def api(method, path, token, body=None):
        calls.append((method, path, body))
        if method == "GET":
            wf = path.split("/workflows/")[1].split("/")[0]
            return {"workflow_runs": runs_by_wf.get(wf, [])}
        return {}
    return api, calls

# overdue backup AI, plan23 running: only the backup AI is started, with its required input, on main
api, calls = fake({"backup-ai.yml": [dict(status="completed", created_at=iso(NOW - 5 * 3600))],
                   "plan23.yml": [dict(status="in_progress", created_at=iso(NOW - 3600))]})
assert N.main([], token="t", api=api, now=NOW) == 0
posts = [c for c in calls if c[0] == "POST"]
assert len(posts) == 1 and posts[0][1].endswith("/backup-ai.yml/dispatches") and posts[0][2] == {"ref": "main", "inputs": {"mode": "all"}}, posts

# recent runs, or one queued: nothing started
api, calls = fake({"backup-ai.yml": [dict(status="completed", created_at=iso(NOW - 3600))],
                   "plan23.yml": [dict(status="completed", created_at=iso(NOW - 7200)), dict(status="queued", created_at=iso(NOW - 60))]})
N.main([], token="t", api=api, now=NOW)
assert not [c for c in calls if c[0] == "POST"]

# no run at all yet: started; dry run never posts; no token: nothing at all
api, calls = fake({})
N.main([], token="t", api=api, now=NOW)
assert len([c for c in calls if c[0] == "POST"]) == 2
api, calls = fake({})
N.main(["--dry"], token="t", api=api, now=NOW)
assert not [c for c in calls if c[0] == "POST"]
api, calls = fake({})
os.environ.pop("GH_TOKEN", None)
N.main([], token="", api=api, now=NOW)
assert calls == []

# an API failure is reported and never raises
def broken(*a, **k):
    raise OSError("down")
assert N.main([], token="t", api=broken, now=NOW) == 0

# PLAN23 before its start, or after its score: left alone (no empty runs)
api, calls = fake({})
N.main([], token="t", api=api, now=N.parse_ts("2026-12-07T23:00:00Z"))
assert [c[1] for c in calls if c[0] == "POST"] == ["/repos/%s/actions/workflows/backup-ai.yml/dispatches" % N.REPO], calls
import tempfile
os.makedirs(OUT, exist_ok=True)
root = tempfile.mkdtemp(dir=OUT)
os.makedirs(os.path.join(root, "research", "results"))
open(os.path.join(root, "research", "results", "plan23_result.json"), "w").close()
old, N.ROOT = N.ROOT, root
api, calls = fake({})
N.main([], token="t", api=api, now=NOW)
assert not [c for c in calls if "plan23.yml" in c[1]], calls
N.ROOT = old

# an HTTP error on dispatch (422, 403) is reported and never raises
import urllib.error
def refuse(method, path, token, body=None):
    if method == "POST":
        raise urllib.error.HTTPError(path, 422, "Unprocessable", {}, None)
    return {"workflow_runs": []}
assert N.main([], token="t", api=refuse, now=NOW) == 0

# workflow: the two copies are identical; actions: write only on the watchdog job, which keeps no git credentials
# and runs nothing but nudge.py; the research job's token stays contents-only
wf = open(os.path.join(WORK, ".github", "workflows", "live20.yml")).read()
assert wf == open(os.path.join(WORK, "cloud", "workflows", "live20.yml")).read()
head, wd = wf.split("\n  watchdog:\n")
research = head.split("\n  # Watchdog")[0]
assert "actions:" not in research and "nudge" not in research and "NUDGE" not in wf
assert "actions: write" in wd and "persist-credentials: false" in wd and "pip" not in wd
assert [l.strip().split(" ||")[0] for l in wd.splitlines() if "python" in l] == ["timeout 60 python3 ops/nudge.py", "timeout 60 python3 ops/nudge.py --chain"]

# --chain queues the next live20 run only when none is waiting (the running one does not count); never without --chain
api, calls = fake({"backup-ai.yml": [dict(status="in_progress", created_at=iso(NOW))], "plan23.yml": [dict(status="in_progress", created_at=iso(NOW))],
                   "live20.yml": [dict(status="in_progress", created_at=iso(NOW - 19000))]})
N.main(["--chain"], token="t", api=api, now=NOW)
assert [c[1] for c in calls if c[0] == "POST"] == ["/repos/%s/actions/workflows/live20.yml/dispatches" % N.REPO], calls
api, calls = fake({"live20.yml": [dict(status="queued", created_at=iso(NOW - 60)), dict(status="in_progress", created_at=iso(NOW - 19000))]})
N.main(["--chain"], token="t", api=api, now=NOW)
assert not [c for c in calls if "live20.yml/dispatches" in c[1]], calls
api, calls = fake({})
N.main([], token="t", api=api, now=NOW)
assert not [c for c in calls if "live20" in c[1]], calls

# only the two named workflows; only dispatch (never cancel, approve, merge or secrets)
src = open(os.path.join(WORK, "ops", "nudge.py")).read()
assert set(N.WATCH) == {"backup-ai.yml", "plan23.yml"}
for bad in ("/cancel", "/approve", "/merges", "secrets", "pulls", "DELETE", "PATCH", "PUT"):
    assert bad not in src, bad
print("nudge tests passed")
