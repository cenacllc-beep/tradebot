# Backup AI status

Generated 2026-12-15 08:58 La Paz (2026-12-15T12:58:03Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49481295628)
- tradebot-settle.yml: no run for 28.7 h (schedule allows 26.0 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.3 | 3.0 |
| plan10.yml | manual-only | 755.2 | - |
| plan11.yml | manual-only | 311.1 | - |
| plan15.yml | manual-only | 635.2 | - |
| plan16.yml | manual-only | 625.6 | - |
| plan17.yml | manual-only | 625.6 | - |
| plan18.yml | manual-only | 606.0 | - |
| plan19.yml | running | 0.4 | 3.0 |
| plan20.yml | manual-only | 303.9 | - |
| plan21.yml | ok | 14.0 | 30.0 |
| plan22.yml | manual-only | 305.0 | - |
| plan23.yml | running | 0.0 | 3.0 |
| plan24.yml | failed | 6.3 | 30.0 |
| plan26.yml | manual-only | 138.3 | - |
| plan27.yml | manual-only | 22.3 | - |
| plan28.yml | ok | 22.5 | 28.4 |
| plan29.yml | manual-only | 138.3 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 636.4 | - |
| probe19.yml | manual-only | 466.8 | - |
| probe22.yml | manual-only | 311.2 | - |
| probe27.yml | manual-only | 143.3 | - |
| tradebot-scan.yml | ok | 15.7 | 26.5 |
| tradebot-settle.yml | stale | 28.7 | 26.0 |
| trial-scan-backstop.yml | ok | 16.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-15T12:57:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-15T12:37:33Z | 0.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 307.8 | - |
| research/results | info | 2026-12-14T19:10:08Z | 17.8 | - |
| trial | ok | 2026-12-14T08:16:10Z | 28.7 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report – GitHub Actions Issues**

---

### 1. `plan24.yml` – latest run failed
**Likely cause**  
The workflow uploaded the `plan24-store` artifact successfully (ID 16868829010), but the subsequent `verify-upload` step immediately received **HTTP 404 – artifact no longer available**. This is a known GitHub Actions race condition: the artifact API sometimes returns 404 for a few seconds after the upload completes, even though the artifact exists.

**Suggested next step**  
Add a short retry/backoff (e.g., 10–15 s with 2–3 retries) around the `verify-upload` call in `tools/plan24_persistence.py`, or insert a `sleep 15` step before verification in the workflow YAML. Do not change any limits, locks, or frozen research code.

---

### 2. `tradebot-settle.yml` – stale (no run for 28.7 h, schedule allows 26 h)
**Likely cause**  
The workflow is scheduled to run at least every 26 hours but hasn’t executed in 28.7 h. Common reasons:
- The workflow file was edited and the schedule syntax is now invalid.
- The repository’s Actions quota or runner capacity was exhausted at the scheduled times.
- The workflow was manually disabled or the `on.schedule` block was removed.

**Suggested next step**  
Open the workflow file (`.github/workflows/tradebot-settle.yml`) and verify the `on.schedule` cron expression is present and correct. Then check the **Actions → Workflows → tradebot-settle** page for “Run workflow” button state (should be enabled) and recent run history. If the schedule looks correct, manually trigger a run to confirm it executes.

---

**Note:** I cannot see your local PC; if either workflow depends on a local runner or self-hosted machine, check that machine’s connectivity and runner status.
