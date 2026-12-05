# Backup AI status

Generated 2026-12-05 07:56 La Paz (2026-12-05T11:56:45Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan21.yml: no run for 35.0 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47392879220)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.3 | 3.0 |
| plan10.yml | manual-only | 514.2 | - |
| plan11.yml | manual-only | 70.1 | - |
| plan15.yml | manual-only | 394.2 | - |
| plan16.yml | manual-only | 384.6 | - |
| plan17.yml | manual-only | 384.6 | - |
| plan18.yml | manual-only | 364.9 | - |
| plan19.yml | running | 1.4 | 3.0 |
| plan20.yml | manual-only | 62.8 | - |
| plan21.yml | stale | 35.0 | 30.0 |
| plan22.yml | manual-only | 64.0 | - |
| plan23.yml | ok | 3.0 | 3.0 |
| plan24.yml | failed | 17.9 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 395.4 | - |
| probe19.yml | manual-only | 225.8 | - |
| probe22.yml | manual-only | 70.2 | - |
| tradebot-scan.yml | ok | 2.7 | 26.5 |
| tradebot-settle.yml | ok | 10.6 | 26.0 |
| trial-scan-backstop.yml | ok | 3.0 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-05T11:56:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-05T11:45:20Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 66.8 | - |
| research/results | info | 2026-12-03T14:59:39Z | 45.0 | - |
| trial | ok | 2026-12-05T01:23:51Z | 10.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions**

---

### 1. `plan21.yml` — **stale** (no run for 35 h, schedule expects ≤ 30 h)
**Likely cause**  
The scheduled trigger didn’t fire. Common reasons: cron syntax error in the workflow, GitHub Actions scheduler delay, or the workflow file was changed and not re-registered.

**Suggested next step**  
Open the workflow file (`.github/workflows/plan21.yml`) and verify the `on.schedule.cron` line. Then manually trigger a run from the Actions tab to confirm it executes. If it runs manually, the cron expression or GitHub’s scheduler is the issue.

---

### 2. `plan24.yml` — **failed** (latest run error)
**Likely cause**  
The `actions/upload-artifact` step fails with:  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The artifact path uses `..`, which GitHub Actions rejects. The subsequent git commit/push succeeds after a rebase, but the job fails because the upload step errored.

**Suggested next step**  
Edit the workflow (`.github/workflows/plan24.yml`) and change the `path:` input for `actions/upload-artifact` to an absolute path or a path relative to the repository root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` resolved via `run: echo "STORE_PATH=$(realpath ../plan24_store)" >> $GITHUB_ENV`). Do not use `..` directly in the `path:` field.

---

**Note** — I cannot see your local PC; if either workflow depends on local files or secrets not present in the runner, that would also need checking.
