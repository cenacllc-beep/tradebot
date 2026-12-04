# Backup AI status

Generated 2026-12-03 23:07 La Paz (2026-12-04T03:07:30Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 5
- live20.yml: no run for 8.6 h (schedule allows 3.0 h)
- plan19.yml: no run for 3.7 h (schedule allows 3.0 h)
- plan23.yml: scheduled but has never run
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47131726794)
- research/data/plan19 last committed 3.7 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | stale | 8.6 | 3.0 |
| plan10.yml | manual-only | 481.4 | - |
| plan11.yml | manual-only | 37.3 | - |
| plan15.yml | manual-only | 361.4 | - |
| plan16.yml | manual-only | 351.8 | - |
| plan17.yml | manual-only | 351.8 | - |
| plan18.yml | manual-only | 332.1 | - |
| plan19.yml | stale | 9.0 | 3.0 |
| plan20.yml | manual-only | 30.0 | - |
| plan21.yml | ok | 2.2 | 30.0 |
| plan22.yml | manual-only | 31.1 | - |
| plan23.yml | no-runs | - | 3.0 |
| plan24.yml | failed | 12.2 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 362.5 | - |
| probe19.yml | manual-only | 193.0 | - |
| probe22.yml | manual-only | 37.3 | - |
| tradebot-scan.yml | ok | 1.1 | 26.5 |
| tradebot-settle.yml | ok | 7.2 | 26.0 |
| trial-scan-backstop.yml | ok | 1.1 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-04T03:07:10Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-03T23:25:20Z | 3.7 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 34.0 | - |
| research/results | info | 2026-12-03T14:59:39Z | 12.1 | - |
| trial | ok | 2026-12-04T01:34:30Z | 1.6 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `live20.yml` — stale (no run for 8.6 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑fire, runner queue delay, or workflow disabled).  
**Next step:** Check the workflow’s “Runs” tab for any recent queued/failed runs; if none, manually trigger once to verify the schedule works.

---

### 2. `plan19.yml` — stale (no run for 3.7 h, schedule allows 3 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduler didn’t start a run.  
**Next step:** Open the workflow run history; if empty, trigger manually once and confirm the next scheduled run appears.

---

### 3. `plan23.yml` — scheduled but never run
**Likely cause:** Workflow file may have a syntax error, wrong cron, or `on:` block that GitHub doesn’t recognize.  
**Next step:** Validate the YAML (GitHub Actions → “Validate workflow” or push a no‑op commit) and ensure the cron schedule is correct.

---

### 4. `plan24.yml` — latest run failed
**Log evidence:**  
- Data download completed (`download finished`).  
- **Artifact upload step failed:** `Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
- Git commit/push succeeded on retry, but the job failed because the upload step errored.

**Likely cause:** The `actions/upload-artifact` `path` input uses a relative path with `..`, which the action now rejects.  
**Next step:** Edit `plan24.yml` (not a frozen file) and change the artifact `path` to an absolute path or a path relative to the repository root (e.g., `${{ github.workspace }}/../plan24_store` → `${{ runner.temp }}/plan24_store` or copy the store into the workspace first).

---

### 5. `research/data/plan19` — data stale (last commit 3.7 h ago, limit 3 h)
**Likely cause:** The workflow that updates this data (`plan19.yml`) hasn’t run (see #2), so no new commit was pushed.  
**Next step:** Fix #2; once `plan19.yml` runs successfully, the data commit will appear and the staleness clears.

---

**Note:** I cannot see your local PC. If any of the above workflows depend on a local runner or a self‑hosted machine, check that machine’s connectivity and runner status.
