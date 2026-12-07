# Backup AI status

Generated 2026-12-07 18:58 La Paz (2026-12-07T22:58:42Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 5
- backup-ai.yml: latest finished run startup_failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47900804613)
- plan19.yml: no run for 6.2 h (schedule allows 3.0 h)
- plan21.yml: no run for 94.0 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47681821793)
- research/data/plan19 last committed 6.6 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | failed | 0.0 | 6.0 |
| live20.yml | running | 3.0 | 3.0 |
| plan10.yml | manual-only | 573.2 | - |
| plan11.yml | manual-only | 129.1 | - |
| plan15.yml | manual-only | 453.2 | - |
| plan16.yml | manual-only | 443.7 | - |
| plan17.yml | manual-only | 443.6 | - |
| plan18.yml | manual-only | 424.0 | - |
| plan19.yml | stale | 11.6 | 3.0 |
| plan20.yml | manual-only | 121.8 | - |
| plan21.yml | stale | 94.0 | 30.0 |
| plan22.yml | manual-only | 123.0 | - |
| plan23.yml | ok | 1.1 | 3.0 |
| plan24.yml | failed | 0.1 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 454.4 | - |
| probe19.yml | manual-only | 284.9 | - |
| probe22.yml | manual-only | 129.2 | - |
| tradebot-scan.yml | ok | 7.2 | 26.5 |
| tradebot-settle.yml | ok | 22.4 | 26.0 |
| trial-scan-backstop.yml | ok | 7.9 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-07T22:58:08Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-07T16:25:23Z | 6.6 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 125.9 | - |
| research/results | info | 2026-12-03T14:59:39Z | 104.0 | - |
| trial | ok | 2026-12-07T00:58:50Z | 22.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report – GitHub Actions Problems (2026-12-07)**

| Problem | Likely Cause | Suggested Next Step |
|---------|--------------|---------------------|
| **backup-ai.yml** – startup_failure (log not found) | Workflow failed before producing logs (YAML syntax, permission, or runner issue). | Open the run link; if no logs appear, check the workflow file for syntax errors or manually trigger it to capture output. |
| **plan19.yml** – no run for 6.2 h (schedule 3 h) | Scheduled trigger not firing (cron syntax, workflow disabled, or GitHub scheduler delay). | Verify the `on.schedule.cron` expression in the file; manually run the workflow once to confirm it executes. |
| **plan21.yml** – no run for 94 h (schedule 30 h) | Same as plan19 – scheduled trigger not firing. | Same step: check cron syntax and manually trigger. |
| **plan24.yml** – failure (`http.client.IncompleteRead` from IEM) | Network/timeout when fetching METAR data from Iowa Environmental Mesonet; partial response (47 KB read, more expected). | The fix would require retry/timeout logic in `research/plan11.py` (`http_iem`/`get_bytes`), but that file is frozen research code. If a change is needed, it must be reviewed by the code owners. |
| **research/data/plan19** – last commit 6.6 h ago (limit 3 h) | Direct consequence of plan19.yml not running (see above). | Resolve the plan19.yml scheduling issue; the data commit will resume automatically. |

**Note:** I cannot see your local PC; if any workflow depends on local secrets or environment, that could also block runs.
