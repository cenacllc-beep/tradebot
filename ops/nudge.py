"""Watchdog for GitHub's unreliable scheduler (2026-12-03): starts a workflow that GitHub's cron forgot.

GitHub starts scheduled runs late or not at all (the backup AI, cron every 3 hours, ran about once a day from Nov 30 to
Dec 3, and PLAN23's hourly sampler had no run in its first three hours). PLAN20's logger (live20.yml) runs almost
continuously, so it calls this script between its sampling chunks. For each watched workflow it starts one run through
GitHub's own API (workflow_dispatch) when no run is queued or in progress and the newest run started longer ago than the
workflow's interval. It only ever starts these named workflows on main; it never cancels, edits, approves or merges
anything, never reads stored credentials, and uses the token of its own job in live20.yml (the "watchdog" job: actions:
write only, no stored git credentials, nothing else runs there; the research job's token stays contents-only). A
workflow is left alone before its start time and once its stop file exists (PLAN23 before 2026-12-08 and after its
score), so no empty runs are started. Standard library only.

  python ops/nudge.py           # check and start what is due
  python ops/nudge.py --chain   # also queue the next live20 run (its last pass), unless one is already waiting
  python ops/nudge.py --dry     # say what it would do
"""
import json, os, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone

REPO = os.environ.get("GITHUB_REPOSITORY", "cenacllc-beep/tradebot")
API = "https://api.github.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# workflow file -> (minutes after which a new run is due, dispatch inputs, not before (UTC), stop file under ROOT)
WATCH = {
    "backup-ai.yml": (200, {"mode": "all"}, None, None),   # cron every 3 hours; due after 3 h 20 min without a run
    "plan23.yml": (75, {}, "2026-12-08T00:00:00Z", "research/results/plan23_result.json"),   # hourly sampler; scored once
}
ACTIVE = ("queued", "in_progress", "waiting", "requested", "pending")
WAITING = ("queued", "waiting", "requested", "pending")
# live20 itself was started only about once a day (Dec 1-3), so the watchdog it hosts would sleep most of the day. At its
# last pass the watchdog queues the next live20 run; GitHub's concurrency group holds it until this run ends and keeps at
# most one waiting, and the chain stops when the workflow is disabled. At most one start per run (about 5.5 hours).
CHAIN = "live20.yml"


def call(method, path, token, body=None, timeout=30):
    req = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                                          "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "tradebot-paper-research/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def parse_ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def due(runs, minutes, now):
    """(start?, reason) from the newest runs of one workflow."""
    if any(r.get("status") in ACTIVE for r in runs):
        return False, "a run is queued or in progress"
    if not runs:
        return True, "no run yet"
    age = (now - parse_ts(runs[0]["created_at"])) / 60
    if age > minutes:
        return True, "last run %.0f minutes ago" % age
    return False, "last run %.0f minutes ago" % age


def main(argv, token=None, api=call, now=None):
    dry = "--dry" in argv
    token = token or os.environ.get("GH_TOKEN") or ""
    if not token and not dry:
        print("nudge: no token; nothing done")
        return 0
    now = now if now is not None else time.time()
    for wf, (minutes, inputs, start, stop) in WATCH.items():
        if start and now < parse_ts(start):
            print("nudge: %s: left alone (starts %s)" % (wf, start)); continue
        if stop and os.path.exists(os.path.join(ROOT, stop)):
            print("nudge: %s: left alone (%s exists)" % (wf, stop)); continue
        try:
            runs = api("GET", "/repos/%s/actions/workflows/%s/runs?per_page=5" % (REPO, wf), token).get("workflow_runs", [])
            go, why = due(runs, minutes, now)
            if go and not dry:
                api("POST", "/repos/%s/actions/workflows/%s/dispatches" % (REPO, wf), token,
                    {"ref": "main", "inputs": inputs})
            print("nudge: %s: %s (%s)" % (wf, ("started" if not dry else "would start") if go else "left alone", why))
        except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
            print("nudge: %s: check failed (%s); next time" % (wf, type(e).__name__))
    if "--chain" in argv:
        try:
            runs = api("GET", "/repos/%s/actions/workflows/%s/runs?per_page=5" % (REPO, CHAIN), token).get("workflow_runs", [])
            go = not any(r.get("status") in WAITING for r in runs)
            if go and not dry:
                api("POST", "/repos/%s/actions/workflows/%s/dispatches" % (REPO, CHAIN), token, {"ref": "main", "inputs": {}})
            print("nudge: %s: %s" % (CHAIN, ("next run queued" if not dry else "would queue the next run") if go else "a run is already waiting"))
        except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
            print("nudge: %s: chain failed (%s); the hourly schedule remains" % (CHAIN, type(e).__name__))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
