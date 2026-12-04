# Backup AI status

Generated 2026-12-04 11:17 La Paz (2026-12-04T15:17:55Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan23.yml: no run for 6.5 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47131726794)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 5.4 | 3.0 |
| plan10.yml | manual-only | 493.5 | - |
| plan11.yml | manual-only | 49.4 | - |
| plan15.yml | manual-only | 373.6 | - |
| plan16.yml | manual-only | 364.0 | - |
| plan17.yml | manual-only | 364.0 | - |
| plan18.yml | manual-only | 344.3 | - |
| plan19.yml | ok | 5.4 | 3.0 |
| plan20.yml | manual-only | 42.2 | - |
| plan21.yml | ok | 14.3 | 30.0 |
| plan22.yml | manual-only | 43.3 | - |
| plan23.yml | stale | 6.5 | 3.0 |
| plan24.yml | failed | 24.4 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 374.7 | - |
| probe19.yml | manual-only | 205.2 | - |
| probe22.yml | manual-only | 49.5 | - |
| tradebot-scan.yml | ok | 1.6 | 26.5 |
| tradebot-settle.yml | ok | 4.9 | 26.0 |
| trial-scan-backstop.yml | ok | 1.6 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-04T15:05:08Z | 0.2 | 6 |
| research/data/plan19 | ok | 2026-12-04T15:05:38Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 46.2 | - |
| research/results | info | 2026-12-03T14:59:39Z | 24.3 | - |
| trial | ok | 2026-12-04T10:25:31Z | 4.9 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions**

---

### 1. `plan23.yml` — stale (no run for 6.5 h, schedule expects ≤3 h)
**Likely cause**  
The scheduled trigger didn’t fire. Common reasons: cron syntax error, workflow disabled in the UI, or GitHub’s scheduler delayed/skipped the run. If this workflow uses a self-hosted runner on your PC, the machine may have been offline.

**Next step**  
Open the workflow file and verify the `on.schedule.cron` expression. In the Actions tab, check that the workflow isn’t disabled. If it runs on a self-hosted runner, confirm the runner process is active on your PC.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause**  
The `actions/upload-artifact` step received an invalid path:  
`/home/runner/work/tradebot/tradebot/../plan24_store`  
GitHub Actions rejects paths containing `..`. The upload step fails, which marks the job failed even though the later git commit/push succeeds.

**Next step**  
Edit the workflow (or the composite action it calls) so the `path` input for `actions/upload-artifact` uses an absolute path or a path relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` resolved to an absolute path). Do not use `..` in the pattern.

---

**Note** — I cannot see your local machine. If `plan23.yml` relies on a self-hosted runner running on your PC, the staleness may be because that machine was off or the runner service stopped.
