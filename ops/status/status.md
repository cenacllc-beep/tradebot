# Backup AI status

Generated 2026-12-04 18:41 La Paz (2026-12-04T22:41:51Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan23.yml: no run for 4.8 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47392879220)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.7 | 3.0 |
| plan10.yml | manual-only | 500.9 | - |
| plan11.yml | manual-only | 56.8 | - |
| plan15.yml | manual-only | 381.0 | - |
| plan16.yml | manual-only | 371.4 | - |
| plan17.yml | manual-only | 371.4 | - |
| plan18.yml | manual-only | 351.7 | - |
| plan19.yml | running | 3.7 | 3.0 |
| plan20.yml | manual-only | 49.6 | - |
| plan21.yml | ok | 21.8 | 30.0 |
| plan22.yml | manual-only | 50.7 | - |
| plan23.yml | stale | 4.8 | 3.0 |
| plan24.yml | failed | 4.7 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 382.1 | - |
| probe19.yml | manual-only | 212.6 | - |
| probe22.yml | manual-only | 56.9 | - |
| tradebot-scan.yml | ok | 9.0 | 26.5 |
| tradebot-settle.yml | ok | 12.3 | 26.0 |
| trial-scan-backstop.yml | ok | 9.0 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-04T22:31:21Z | 0.2 | 6 |
| research/data/plan19 | ok | 2026-12-04T22:25:21Z | 0.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 53.6 | - |
| research/results | info | 2026-12-03T14:59:39Z | 31.7 | - |
| trial | ok | 2026-12-04T10:25:31Z | 12.3 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**GitHub Actions Status Report**

**plan23.yml — stale (no run for 4.8 h, schedule expects 3 h)**  
*Likely cause:* The scheduled trigger (cron) didn’t fire — possibly a syntax error in the cron expression, the workflow file was disabled, or GitHub’s scheduler was delayed.  
*Next step:* Open the workflow file, verify the `on.schedule.cron` line is correct and the workflow is enabled; then check the “Actions” tab for any queued runs or service incidents.

**plan24.yml — failed (artifact upload error)**  
*Likely cause:* The `upload-artifact` step uses a path containing `../plan24_store`, which points outside the runner’s workspace. GitHub Actions forbids `..` in artifact paths.  
*Next step:* Edit the workflow so the artifact path stays inside the workspace (e.g., `plan24_store` or `${{ github.workspace }}/plan24_store`) and re-run.

*Note:* I cannot see your local PC; if either workflow depends on local files or secrets, you’ll need to verify those separately.
