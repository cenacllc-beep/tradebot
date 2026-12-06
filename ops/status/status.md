# Backup AI status

Generated 2026-12-05 20:30 La Paz (2026-12-06T00:30:42Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan21.yml: no run for 47.5 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47551081509)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.2 | 3.0 |
| plan10.yml | manual-only | 526.7 | - |
| plan11.yml | manual-only | 82.7 | - |
| plan15.yml | manual-only | 406.8 | - |
| plan16.yml | manual-only | 397.2 | - |
| plan17.yml | manual-only | 397.2 | - |
| plan18.yml | manual-only | 377.5 | - |
| plan19.yml | ok | 5.3 | 3.0 |
| plan20.yml | manual-only | 75.4 | - |
| plan21.yml | stale | 47.5 | 30.0 |
| plan22.yml | manual-only | 76.5 | - |
| plan23.yml | ok | 0.5 | 3.0 |
| plan24.yml | failed | 6.5 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 407.9 | - |
| probe19.yml | manual-only | 238.4 | - |
| probe22.yml | manual-only | 82.7 | - |
| tradebot-scan.yml | ok | 11.0 | 26.5 |
| tradebot-settle.yml | ok | 23.1 | 26.0 |
| trial-scan-backstop.yml | ok | 11.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-06T00:19:19Z | 0.2 | 6 |
| research/data/plan19 | ok | 2026-12-06T00:25:21Z | 0.1 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 79.4 | - |
| research/results | info | 2026-12-03T14:59:39Z | 57.5 | - |
| trial | ok | 2026-12-05T01:23:51Z | 23.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan21.yml` — **stale** (no run for 47.5 h, schedule allows 30 h)

**Likely cause**  
The scheduled trigger (likely a `cron` entry) either isn’t firing or the workflow file has a syntax/permission issue that prevents it from being queued. Since it’s been >47 h since the last run, the schedule is effectively broken.

**Suggested next step**  
Open the workflow file (`.github/workflows/plan21.yml`) and verify:
- The `on.schedule.cron` expression is valid and matches the intended 30 h window.
- The workflow isn’t gated by a `if:` condition that evaluates false.
- The repository’s Actions permissions allow scheduled runs (Settings → Actions → General → “Allow GitHub Actions to create and approve pull requests” etc.).
- Manually trigger a run via the Actions UI to confirm the workflow itself executes.

---

### 2. `plan24.yml` — **failed** (latest run error)

**Likely cause**  
Two errors appear in the log, but the **artifact upload failure** is the blocker:

```
##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.
```

The `actions/upload-artifact` step uses a path containing `..`, which GitHub Actions rejects. The subsequent git push initially failed due to a race condition (“fetch first”), but the retry logic handled it and the push succeeded on the second attempt.

**Suggested next step**  
Fix the artifact path in the workflow:
- Change `path: /home/runner/work/tradebot/tradebot/../plan24_store` to an absolute path inside the workspace, e.g. `path: ${{ github.workspace }}/../plan24_store` **or** move/copy the store into `$GITHUB_WORKSPACE/plan24_store` before the upload step.
- Re-run the workflow (or wait for the next schedule) to confirm the upload succeeds.

---

**Note** — I cannot see your local PC; if the schedule for `plan21.yml` depends on a local runner or a machine that was offline, that would also explain the stall. Check the runner status in Settings → Actions → Runners.
