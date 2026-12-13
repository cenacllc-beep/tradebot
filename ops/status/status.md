# Backup AI status

Generated 2026-12-13 13:13 La Paz (2026-12-13T17:13:11Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- live20.yml: no run for 8.1 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49049749238)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | stale | 8.1 | 3.0 |
| plan10.yml | manual-only | 711.5 | - |
| plan11.yml | manual-only | 267.4 | - |
| plan15.yml | manual-only | 591.5 | - |
| plan16.yml | manual-only | 581.9 | - |
| plan17.yml | manual-only | 581.9 | - |
| plan18.yml | manual-only | 562.2 | - |
| plan19.yml | ok | 8.1 | 3.0 |
| plan20.yml | manual-only | 260.1 | - |
| plan21.yml | ok | 20.3 | 30.0 |
| plan22.yml | manual-only | 261.2 | - |
| plan23.yml | running | 0.0 | 3.0 |
| plan24.yml | failed | 16.0 | 30.0 |
| plan26.yml | manual-only | 94.6 | - |
| plan27.yml | running | 3.6 | - |
| plan28.yml | ok | 3.6 | 28.4 |
| plan29.yml | manual-only | 94.6 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 592.6 | - |
| probe19.yml | manual-only | 423.1 | - |
| probe22.yml | manual-only | 267.4 | - |
| probe27.yml | manual-only | 99.5 | - |
| tradebot-scan.yml | ok | 2.7 | 26.5 |
| tradebot-settle.yml | ok | 9.5 | 26.0 |
| trial-scan-backstop.yml | ok | 2.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-13T17:12:08Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-13T14:25:22Z | 2.8 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 264.1 | - |
| research/results | info | 2026-12-13T12:54:42Z | 4.3 | - |
| trial | ok | 2026-12-13T07:44:12Z | 9.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions**

---

### 1. `live20.yml` — stale (no run for 8.1 h, schedule expects ≤ 3 h)
**Likely cause**  
The scheduled trigger didn’t fire or the workflow was disabled/unscheduled. Common reasons: cron syntax error, workflow file moved/renamed, or the repository’s Actions settings disable scheduled runs.

**Next step**  
Open the workflow file (`.github/workflows/live20.yml`) and verify the `on.schedule.cron` line is present and correct. In the repo’s **Settings → Actions → General**, confirm “Allow GitHub Actions to create and approve pull requests” and scheduled workflows are enabled. If both look fine, manually trigger a run from the Actions tab to unblock the schedule.

---

### 2. `plan24.yml` — latest run failed
**Likely cause**  
The `actions/upload-artifact` step failed because the path uses `..`:
```
Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'.
Relative pathing '.' and '..' is not allowed.
```
The subsequent git commit/push succeeded after a rebase, but the artifact upload error marks the job as failed.

**Next step**  
Edit `.github/workflows/plan24.yml` and change the `path:` input for `actions/upload-artifact` to an absolute path (e.g. `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace). Do not use `..` in the pattern. Re-run the workflow to confirm the artifact uploads and the job passes.

---

**Note** — The user’s local PC is not visible from here; if either workflow depends on a self-hosted runner or local secrets, check that machine separately.
