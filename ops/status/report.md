**Status Report**

**tradebot-settle.yml** – stale (no run for 29.3 h, schedule expects one every 26 h)

**Likely cause:** The scheduled trigger didn't fire. Common reasons are a temporary GitHub Actions scheduler delay, a recent edit to the workflow file that hasn't been pushed (so the schedule isn't registered), or the workflow being disabled in the UI.

**Suggested next step:** Open the workflow in the GitHub Actions tab, confirm it's enabled, and use "Run workflow" to trigger it manually. If it runs successfully, the schedule should resume on its own. If it fails, check the run log for errors. (Your PC isn't visible from here, so any local changes to the workflow file would need to be pushed to GitHub first.)
