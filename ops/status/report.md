**Status Report – GitHub Actions Problems (2026-12-07)**

| Problem | Likely Cause | Suggested Next Step |
|---------|--------------|---------------------|
| **backup-ai.yml** – startup_failure (log not found) | Workflow failed before producing logs (YAML syntax, permission, or runner issue). | Open the run link; if no logs appear, check the workflow file for syntax errors or manually trigger it to capture output. |
| **plan19.yml** – no run for 6.2 h (schedule 3 h) | Scheduled trigger not firing (cron syntax, workflow disabled, or GitHub scheduler delay). | Verify the `on.schedule.cron` expression in the file; manually run the workflow once to confirm it executes. |
| **plan21.yml** – no run for 94 h (schedule 30 h) | Same as plan19 – scheduled trigger not firing. | Same step: check cron syntax and manually trigger. |
| **plan24.yml** – failure (`http.client.IncompleteRead` from IEM) | Network/timeout when fetching METAR data from Iowa Environmental Mesonet; partial response (47 KB read, more expected). | The fix would require retry/timeout logic in `research/plan11.py` (`http_iem`/`get_bytes`), but that file is frozen research code. If a change is needed, it must be reviewed by the code owners. |
| **research/data/plan19** – last commit 6.6 h ago (limit 3 h) | Direct consequence of plan19.yml not running (see above). | Resolve the plan19.yml scheduling issue; the data commit will resume automatically. |

**Note:** I cannot see your local PC; if any workflow depends on local secrets or environment, that could also block runs.
