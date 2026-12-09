# Backup AI status

Generated 2026-12-09 07:54 La Paz (2026-12-09T11:54:51Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 4
- plan19.yml: no run for 5.8 h (schedule allows 3.0 h)
- plan23.yml: no run for 6.2 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48164655475)
- research/data/plan19 last committed 5.8 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.6 | 3.0 |
| plan10.yml | manual-only | 610.1 | - |
| plan11.yml | manual-only | 166.1 | - |
| plan15.yml | manual-only | 490.2 | - |
| plan16.yml | manual-only | 480.6 | - |
| plan17.yml | manual-only | 480.6 | - |
| plan18.yml | manual-only | 460.9 | - |
| plan19.yml | stale | 11.2 | 3.0 |
| plan20.yml | manual-only | 158.8 | - |
| plan21.yml | ok | 19.0 | 30.0 |
| plan22.yml | manual-only | 159.9 | - |
| plan23.yml | stale | 6.2 | 3.0 |
| plan24.yml | failed | 14.5 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 491.3 | - |
| probe19.yml | manual-only | 321.8 | - |
| probe22.yml | manual-only | 166.1 | - |
| tradebot-scan.yml | ok | 8.0 | 26.5 |
| tradebot-settle.yml | ok | 8.0 | 26.0 |
| trial-scan-backstop.yml | ok | 8.0 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-09T11:48:08Z | 0.1 | 6 |
| research/data/plan19 | stale | 2026-12-09T06:05:21Z | 5.8 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 162.8 | - |
| research/results | info | 2026-12-03T14:59:39Z | 140.9 | - |
| trial | ok | 2026-12-09T03:59:25Z | 7.9 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 5.8 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (GitHub Actions scheduler delay, workflow disabled, or runner queue backlog).  
**Next step:** Open the workflow in the Actions tab, check “Last run” and “Schedule” settings; if it looks correct, manually trigger a run to unblock.

---

### 2. `plan23.yml` — stale (no run for 6.2 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan19 — scheduler didn’t start the job.  
**Next step:** Same as above: verify schedule in the Actions UI and manually dispatch a run.

---

### 3. `plan24.yml` — failed (latest run: https://github.com/cenacllc-beep/tradebot/actions/runs/48164655475)
**Likely cause:** The `actions/upload-artifact` step received an invalid path:  
`/home/runner/work/tradebot/tradebot/../plan24_store` — GitHub Actions rejects relative `..` paths.  
The subsequent git commit/push succeeded after a rebase, but the workflow failed because the artifact upload step errored.  
**Next step:** Edit the workflow file (`plan24.yml`) and change the `path:` input for `actions/upload-artifact` to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace). Do not change any other logic.

---

### 4. `research/data/plan19` — stale (last commit 5.8 h ago, limit 3 h)
**Likely cause:** Direct consequence of problem #1 — the plan19 workflow hasn’t run, so no new data commits were pushed.  
**Next step:** Fix problem #1; the data freshness will recover automatically on the next successful plan19 run.

---

**Note:** I cannot see your local PC. If the scheduled workflows are configured to run on self-hosted runners that are offline, that would also explain the staleness. Check runner status in Settings → Actions → Runners if you use self-hosted.
