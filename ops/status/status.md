# Backup AI status

Generated 2026-12-14 09:03 La Paz (2026-12-14T13:03:28Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 7.0 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49188286051)
- research/data/plan19 last committed 7.0 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.5 | 3.0 |
| plan10.yml | manual-only | 731.3 | - |
| plan11.yml | manual-only | 287.2 | - |
| plan15.yml | manual-only | 611.3 | - |
| plan16.yml | manual-only | 601.8 | - |
| plan17.yml | manual-only | 601.7 | - |
| plan18.yml | manual-only | 582.1 | - |
| plan19.yml | stale | 12.2 | 3.0 |
| plan20.yml | manual-only | 279.9 | - |
| plan21.yml | ok | 16.9 | 30.0 |
| plan22.yml | manual-only | 281.1 | - |
| plan23.yml | running | 5.2 | 3.0 |
| plan24.yml | failed | 12.1 | 30.0 |
| plan26.yml | manual-only | 114.5 | - |
| plan27.yml | running | 3.4 | - |
| plan28.yml | ok | 2.8 | 28.4 |
| plan29.yml | manual-only | 114.4 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 612.5 | - |
| probe19.yml | manual-only | 442.9 | - |
| probe22.yml | manual-only | 287.3 | - |
| probe27.yml | manual-only | 119.4 | - |
| tradebot-scan.yml | ok | 17.8 | 26.5 |
| tradebot-settle.yml | ok | 4.8 | 26.0 |
| trial-scan-backstop.yml | ok | 4.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-14T13:03:08Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-14T06:05:17Z | 7.0 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 283.9 | - |
| research/results | info | 2026-12-14T10:22:35Z | 2.7 | - |
| trial | ok | 2026-12-14T08:16:10Z | 4.8 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 7 h, schedule expects ≤3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or GitHub Actions scheduler delay).  
**Next step:** Open the workflow file and verify the `on.schedule.cron` expression; then manually trigger a run from the Actions tab to confirm it executes.

---

### 2. `plan24.yml` — failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step received an invalid path:  
`/home/runner/work/tradebot/tradebot/../plan24_store` — GitHub Actions forbids `..` in artifact paths.  
The subsequent git commit/push retry logic succeeded, but the job fails because the upload step errored.  
**Next step:** Change the `path` input in the upload-artifact step to an absolute path inside the workspace (e.g. `${{ github.workspace }}/../plan24_store` won’t work; copy the store into `$GITHUB_WORKSPACE/plan24_store` first, then upload that).

---

### 3. `research/data/plan19` — stale (last commit 7 h ago, limit 3 h)
**Likely cause:** Direct consequence of Problem 1 — the plan19 workflow that updates this data hasn’t run.  
**Next step:** Fix Problem 1; the data commit will resume automatically once the workflow runs again.

---

**Note:** I cannot see your local PC. If the plan19 schedule works on GitHub but the runner never picks it up, check repository Actions permissions and runner availability.
