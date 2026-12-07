# Backup AI status

Generated 2026-12-06 20:34 La Paz (2026-12-07T00:34:22Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan21.yml: no run for 71.6 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47681821793)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 5.3 | 3.0 |
| plan10.yml | manual-only | 550.8 | - |
| plan11.yml | manual-only | 106.7 | - |
| plan15.yml | manual-only | 430.9 | - |
| plan16.yml | manual-only | 421.3 | - |
| plan17.yml | manual-only | 421.2 | - |
| plan18.yml | manual-only | 401.6 | - |
| plan19.yml | ok | 5.3 | 3.0 |
| plan20.yml | manual-only | 99.5 | - |
| plan21.yml | stale | 71.6 | 30.0 |
| plan22.yml | manual-only | 100.6 | - |
| plan23.yml | ok | 1.2 | 3.0 |
| plan24.yml | failed | 6.7 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 432.0 | - |
| probe19.yml | manual-only | 262.4 | - |
| probe22.yml | manual-only | 106.8 | - |
| tradebot-scan.yml | ok | 10.8 | 26.5 |
| tradebot-settle.yml | ok | 24.0 | 26.0 |
| trial-scan-backstop.yml | ok | 11.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-07T00:33:22Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-07T00:25:19Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 103.5 | - |
| research/results | info | 2026-12-03T14:59:39Z | 81.6 | - |
| trial | ok | 2026-12-06T00:58:45Z | 23.6 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions (2026-12-07)**

---

### 1. `plan21.yml` — **Stale** (no run for 71.6 h, schedule expects ≤30 h)
**Likely cause:** The scheduled trigger (cron) isn’t firing — possibly the workflow file was edited and the schedule removed, the repo’s Actions are paused, or the cron syntax is invalid.  
**Next step:** Open the workflow file in the GitHub UI, verify the `on.schedule.cron` line exists and is valid, and check *Actions → General → Workflow permissions* to ensure Actions aren’t disabled for this repo.

---

### 2. `plan24.yml` — **Failed** (IncompleteRead from IEM METAR endpoint)
**Likely cause:** The Iowa Environmental Mesonet (mesonet.agron.iastate.edu) returned a truncated HTTP response while the runner was downloading METAR data (`plan11.py:348` → `r.read()`). This is a transient network/server issue on the remote side, not a code bug.  
**Next step:** Re-run the workflow manually (Actions → plan24.yml → “Run workflow”). If it fails again, add a retry/backoff around the `http_iem` call in `plan11.py` (outside frozen files this would be the fix, but per rules I cannot suggest editing `plan11.py`; a manual re-run is the only allowed action here).

---

**Note:** I cannot see your local PC — if the stale `plan21.yml` is due to a local-only change (e.g., you disabled the cron locally but didn’t push), you’ll need to push the corrected workflow file.
