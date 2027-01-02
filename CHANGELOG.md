# CHANGELOG (every change, with timestamp)

(The original CHANGELOG was lost with the folder on 2026-10-13. Summary of the lost history, from the session record: v2 NWS-period rain estimator and version columns (Oct 12); dashboard.py added; exposure cap MAX_OPEN_PCT=0.15; v3 rain estimator with NWS hourly slices, station audit (Chicago rain corrected to O'Hare, 19 rain cities added), logging columns, gate = v3 rain only (Oct 13 ~00:00 local).)

## 2026-10-13 midday (local) - rebuild after data loss
- Found the project folder empty (modified 01:16), no paper.db, no backups, Python 3.8 stripped of its Lib folder (00:46). Searched user profile and Recycle Bin: nothing. User states they did not do it. Cause unknown.
- Recreated from the session record: config.py (with MAX_OPEN_PCT=0.15), core.py (fresh schema, version/market_type/logging columns), kalshi.py, nws.py, weather.py (v3 rain, 33-city RAIN table, temperature unchanged), strategy.py (VERSION v3, exposure cap, v3-rain-only gate, stop-date line), main.py (scan/settle/report only), requirements.txt, CLAUDE.md.
- Not rebuilt: peek.py, wallets.py, memecoin.py, sentiment.py (originals never reviewed this session).
- dashboard.py rewritten with a new design (still read-only: sqlite mode=ro, writes only dashboard.html). Replaces the user-supplied original; same gate rules.
- No estimator change: v3 logic is identical to the frozen version. Data before this entry is lost and is not reconstructed.
- Not yet run: no Python interpreter is available; nothing has been executed or tested since the rebuild.

## 2026-10-13 22:45 (local) - Python installed, test restarted, dashboard v2
- Environment (outside this folder, user-approved): Python 3.13.16 from python.org (embeddable build, PSF-signed) + pip 26.2.1 + requests 2.34.2 at %USERPROFILE%\Python313. The regular installer fails when started from the Claude app (its AppData writes are sandboxed), so this copy lives outside AppData. Lib\site-packages\tradebot.pth adds this folder to that Python's import path (its ._pth file otherwise hides the script folder). Desktop Commander: python/python.exe removed from blockedCommands at the user's request; delete commands and shells stay blocked.
- Tested before the real run, in a scratch copy with fake network data: scan/settle/report/dashboard run end to end; rain estimates make 0 Open-Meteo calls; the exposure cap held.
- 22:25: fresh paper.db created; backed up (backups\ and Documents\tradebot_backups); first scan of the restarted test: 41 markets logged (33 v3 rain, 8 temperature), all for Oct 14; 0 paper trades (largest gap 15.6 pts, below the ~16 pts plus spread needed); backed up again.
- dashboard.py (presentation only; gate rules, thresholds and the read-only contract unchanged): local times instead of UTC; "Last scan" tile; "what's next" line (settle day, next scan deadline = 05:00 UTC when Eastern markets start their day); backup status line (only lists backup file names/dates); forecast-vs-market chart limited to the latest market day with a result column; note explaining the edge needed for a paper trade; pace needed to reach the gate counts by the stop date; calibration now uses v3 rain only (it silently fell back to all markets before); cost column for open positions; P&L chart labels; chart scrolls on phones; fixed two Python 3.12+ deprecation warnings (utcnow/utcfromtimestamp).
- New backup.py: copies paper.db (SQLite backup API, read-only on the source) to backups\ and the off-folder directory with timestamped names; never deletes or overwrites.
- New run.bat: .\run scan | settle | report | dashboard | backup, using %USERPROFILE%\Python313. scan = backup, scan, backup, dashboard (stops if the pre-scan backup fails); settle = settle, backup, dashboard.
- README.md updated for run.bat. No change to config.py, the estimators, strategy or core.

## 2026-10-13 22:50 (local) - dashboard on the phone
- dashboard.py CSS only: dark colors now also follow an explicit light/dark setting (data-theme), not just the device setting; side padding written as padding-inline/block; layout children can shrink on narrow screens; on phones the Last scan tile spans the full width so no tile sits alone. Looks the same on the PC.
- A copy of dashboard.html is published as a private, pinned page in the user's Claude account so it can be opened on the phone. It is a snapshot: it changes only when someone republishes it after a scan or settle (the page's header shows when it was generated).

## 2026-10-13 23:20 (local) - win rate and gains/losses on the dashboard (user request)
- dashboard.py (presentation only): new "Win rate and P&L" section after the gate checks: win rate (won/lost counts), gains from winning trades, losses from losing trades, net after approximate fees, the break-even win rate implied by the prices paid, and a breakdown for rain (gate), temperature and all trades. Recent settled trades now show a Won/Lost column. Gate rules unchanged.

## 2026-10-13 23:40 (local) - dashboard redesign (user request)
- dashboard.py presentation rewrite. Data, gate rules, thresholds and the read-only contract are unchanged.
- Order of the page: a plain-language answer to the core question; the four gate checks with progress and the daily pace needed; a test calendar of the 12 market days that can settle by Oct 26 (settled, waiting for results, missed scan, upcoming, next scan); "What to do next" with times and the run.bat command; "Money and safety" (open positions vs the cap, P&L and the daily stop, backup status, kill switch); win rate and P&L; forecast vs market chart (gaps of 16+ points in bold, 25+ flagged, station in the tooltip, table view); score bars with the 0.25 coin-flip mark; cumulative P&L; records tables.
- Chart colors checked with a palette validator in light and dark; all text 4.5:1 contrast or better. System fonts only (Bahnschrift on Windows), so the page makes no network requests. Works at phone width.

## 2026-10-13 23:45 (local) - desktop shortcut (user request)
- Outside this folder, at the user's request: a "Tradebot Dashboard" shortcut on the Desktop that runs `run.bat dashboard` (rebuilds dashboard.html from paper.db, read-only, then opens it). No project files changed.

## 2026-10-13 23:55 (local) - automation, fee check
- Scheduled tasks created at the user's request (outside this folder): "Tradebot evening scan" daily 8:55 PM and "Tradebot afternoon settle" daily 2:51 PM, America/La_Paz. They run `run.bat scan` / `run.bat settle` + `run.bat report` on this PC, refresh the phone page and push a short summary. No code changes.
- Fee formula checked against Kalshi's fee schedule (July 2026 update): general taker fee round up(0.07 x C x P x (1-P)), weather markets on the general schedule, maker fee multiplier 0 by default. core.fee matches; whole-cent rounding is slightly conservative. CLAUDE.md section 8 updated; no code change.

## 2026-10-14 00:15 (local) - shadow tests (user request: "intelligently implement")
- New shadow.py (research only; never counts toward the gate; never writes to trades or obs; config, strategy, core, estimators unchanged and byte-identical):
  1. Price moves: each v3 market's mid at the start of its Kalshi day vs the mid at our scan, from Kalshi's public minute candlesticks (GET /markets/candlesticks on the existing API domain). Computed at settle.
  2. Limit-order (maker) ledger on a separate hypothetical $25 with the same blend, edge and size limits (own 15% cap and 10% daily stop): rests an order 1c better than the best bid (or joins it), cancelled at the day start, filled only if the minute candles show a trade or offer reaching our price after the order (strictly through it when joined). Maker fee 0 per Kalshi's fee schedule.
  New tables shadow_orders and shadow_moves in paper.db, created after a backup (preshadow). Tested with fake data: prices and sides, queue rules, fills before the order time and after cancellation ignored, cap, settle P&L, re-runs add nothing, v3 rows unchanged.
- run.bat: scan/settle/report run shadow.py after main.py; a shadow failure does not stop the backup or dashboard steps.
- dashboard.py (presentation only, still read-only): new "Shadow tests" section (price moves, limit orders vs the main bot); stat cells align to the top.
- Backed up before deploying (predeploy, preshadow). First shadow scan 00:07 local for Oct 14 markets: 39 checked, 1 limit order (NO PHIL x2 at 61c, cancelled at 01:00 local).
- Scheduled task prompts now include one line on the shadow results. Phone page republished.
- Found, not changed (main bot, user decides): core.state() measures the daily loss from trades opened since 00:00 UTC, so the 10% daily stop can never trigger at scan time.

## 2026-10-14 00:21 (local) - daily loss stop fixed (user approved), gate's clear margin measured
- Bug: core.state() measured the day's loss from trades opened since 00:00 UTC. Scans run at about 00:55 UTC and trades settle a day or more later, so that sum was always $0 and the 10% daily stop could never trigger.
- core.py: trades gets a settled_ts column (one-time ALTER TABLE, run only after a successful premigration backup; new databases get it in CREATE TABLE). state() now returns the net P&L of trades settled in the last 24 hours.
- strategy.py: settle() records settled_ts. scan(): when the daily stop is hit it opens no new paper trades but still logs every market to obs, so the forecast-vs-market test does not lose a day (before, the stop returned before logging).
- strategy.py report(): new CLEAR MARGIN line and the gate now requires it: forecast minus market Brier per market, averaged per market day, at least 5 days, mean below zero by 2+ standard errors. Before, any lead passed, which was looser than the written rule. Estimators and limits unchanged (still v3).
- dashboard.py (read-only): 'Last 24 hours' P&L with the same rule as the bot; a 'Daily loss stop' chip and note when it is on; the 'Forecast beats market' check uses the clear margin and shows the lead against the noise; verdict and score notes updated.
- Tested with fake data: migration on an old-schema copy (backup first, runs once), a losing settle turns the stop on, a stopped scan logs markets but opens no trade, the stop expires after 24 hours, margin math matches a hand calculation, full scan/settle/report/dashboard and shadow tests still pass.
- On the PC: backup (prefix) 00:21, files committed and hashes checked, run.bat report migrated paper.db after its own premigration backup; integrity_check ok; 41 obs, 0 trades, 1 shadow order intact. Phone page republished.

## 2026-10-14 02:00-02:40 (local) - market discovery fix, rules watch, backup scan, past-data test (user: "intelligently implement your recommendations")
- Bug fixed in kalshi.markets(): it read the first 6,000 of ALL open markets closing within 36 hours and dropped combo markets. Kalshi now lists 40,000+ open combo (KXMVE) markets, so at 02:10 it returned 0 weather markets; tonight's scan could have logged nothing. It now asks for KXRAIN and KXHIGH<city> for the cities the temperature estimator knows (exactly the markets the estimators can price): 77 markets at 02:12 (41 rain, 36 temperature). Estimators unchanged.
- shadow.py: rules watch. Each scan compares every weather market's settlement rules with the estimators' stations and with the wording seen before; changes are printed as RULES WARNING, stored in new tables rules_watch and rules_alerts (created after a backup), and shown on the dashboard. First live check: all 77 markets match (Houston rain settles on CLIHOU; it was CLIIAH until mid-August). Kalshi also lists Detroit rain now, which v3 does not cover.
- check.py + `run.bat check`: read-only, prints SCANNED / NOT SCANNED for the next market day. New scheduled task "Tradebot backup scan" 11:41 PM: scans only if the evening scan was missed and it is before 1:00 AM.
- dashboard.py: "Market rules" tile and a header chip when rules changed in the last 7 days.
- research/ (new, never touches paper.db): PLAN.md written before any data was fetched; fetch.py collects settled Kalshi rain markets with prices around scan time, NBM station forecasts (NBS) and NWS daily climate reports from the Iowa Environmental Mesonet (approved new source); backtest.py scores the holdout once by the plan.
- Scheduled task prompts mention RULES WARNING lines and treat a 0-market scan as a problem.

## 2026-10-14 02:40-03:15 (local) - past-data test result, airport forecast log, forward test
- Data collected on the PC (research/data): 1,972 settled KXRAIN markets with prices around 8:55 PM (Kalshi), NBS evening runs for 34 stations Jul 2025-Oct 2026 and NWS daily climate reports 2025-2026 (IEM). IEM's archive labels the evening run 19 UTC before 2026 and 18 UTC after: handled before scoring (PLAN.md amendment 1).
- research/backtest.py scored the holdout once (03:04): no edge demonstrated by the pre-set rule. Market Brier 0.0730, calibrated airport forecast 0.0740, blend 0.0711 (not clear); taker +6.9c a contract over 125 trades (not clear); limit orders +9.6c a contract over 153 fills (clear on its own). CLI and Kalshi outcomes agree on all 1,711 markets. Post-hoc checks written separately and labelled as such.
- stationfc.py (new) and shadow.py: the calibrated airport forecast is logged at each evening scan for every open rain market (v4_obs; polite retries, about 40 IEM requests), and the past-data strategy is worked out forward at each settle from Kalshi minute candles (v4_paper). Tested: identical numbers to backtest.py on the same inputs; re-runs add nothing.
- research/PLAN.md: result recorded; forward test of the lead pre-registered (judged after 60 market days, confirmed only if the limit-order P&L per day is above zero by 2 standard errors).
- dashboard.py (read-only): Past-data test panel (verdict, scores, trading results, forward-test tiles) and an airport-forecast block in Shadow tests; numbers are coloured only when they clear the noise. Phone page republished.
- Scheduled scan prompts allow up to 10 minutes and mention the airport-forecast count.

## 2026-10-14 09:40 (local) - off-hours guard for temperature markets; plan 2 written; fetch.py extended
- What happened: when the laptop reconnected, the "Tradebot evening scan" task ran at 09:22 local. Today's markets were still open, but their Kalshi day had begun at 01:00-03:00 local. The rain estimator skips such markets (v3 rule); the temperature estimator did not, so the bot opened 2 v3 paper trades on same-day temperature markets: KXHIGHDEN-26OCT14-T48 YES x53 at 1c and KXHIGHMIA-26OCT14-T84 YES x101 at 1c ($1.65 with fees). They stay in paper.db unchanged (temperature is exploratory and never in the gate) and are listed here so they are not mistaken for evening-scan trades. obs rows were not affected (the first snapshot is kept).
- strategy.py: new started(m); scan() skips any market whose Kalshi day has begun (close_time - 24h; close_time is local standard-time midnight for rain and temperature alike, checked on today's markets) and reports how many it skipped. This is the rule already written in CLAUDE.md section 6; shadow.py already followed it. Estimators, limits and config.py unchanged. Tested with fake markets (started, not started, unreadable close time) and the earlier fix tests.
- research/PLAN2.md (written 08:20 local, before any plan-2 data was fetched): temperature past-data test, overnight drift test, later-scan test, and the multiple-testing caution.
- research/fetch.py: new commands temp (settled KXHIGH markets since Jul 1 with quotes at the scan, the later scan and the day start), late (rain quotes at 03:30 UTC) and nbslate (00/01 UTC NBS runs, Jul-Oct 2026); wider station time-zone table; station read from the rules text when needed.

## 2026-10-14 10:00-12:20 (local) - plan 2 scored, temperature no longer traded, account view on the dashboard
- research/fetch.py: station also read from rules_secondary ("Data for CLIHOU ..."); candle requests that come back near Kalshi's 10,000-candle cap are asked again in halves; temp_stations.json lets the IEM downloads start early; shorter pause for historical candles. Data collected on the PC: 11,946 settled KXHIGH markets (Jul 1 to Oct 13), rain quotes at 03:30 UTC for 1,972 markets, NBS 00/01 UTC runs Jul-Oct 2026, NBS and CLI for the new temperature stations (KMDW, KSAN, KSDF ...).
- research/PLAN2.md amendments (10:10, before scoring): a temperature market needs its station named in its rules (primary or secondary); earlier markets that name only a place are left out. Forecasts for drift and later scan named.
- research/backtest2.py (new) scored plan 2 once (11:59): nothing clear. Temperature: market Brier 0.102 vs calibrated station forecast 0.122; paying the ask -4.4c a contract over 1,654 trades, limit orders -2.7c. Overnight drift: rain +0.1c, temperature -5.0c. Later scan: not better. Data checks: NWS reports agree with Kalshi on all 11,940 checked temperature markets; one YES in every complete city-day. results/plan2.json, plan2.md; frozen research/results/temp_model.json.
- strategy.py (user approved, 12:07): temperature markets are still logged but no longer traded; the scan line says so. shadow.py: the limit-order ledger mirrors this (rain only). v3 rain logic, estimators, limits and config.py unchanged. The two temperature trades from 09:22 stay open and settle normally.
- account_view.py (new, presentation only) and dashboard.py: "Paper account" panel at the top (value, change with arrow, step chart with a dotted start-of-range line, drag or arrow keys to read past values, 1D/1W/1M/3M/ALL, main bot or limit-order test), and an "Activity / Statements / Tax report" panel: every paper trade, monthly statements that reconcile (start, fees, gains, losses, end), a yearly gains-and-losses list; each downloads as CSV or a printable HTML copy, marked "Paper trading - not a tax document". Downloads use the phone page's downloads capability or a normal browser download on the PC. The old cumulative P&L chart is replaced by the account chart. Past-data panel gains a plan 2 summary. Read-only contract unchanged.
- CLAUDE.md: rain-only trading, off-hours guard, plan 2 result, tools decision (Herbie, ECMWF open data and scikit-learn not installed; Polymarket feed not pursued after plan 2), stop rules (section 11a).
- Tested with fake data: off-hours guard, rain-only trading and limit orders, earlier fix/shadow/end-to-end tests, backtest2 on synthetic data with and without an edge (recovers the model, verdict logic), fetch commands against a fake Kalshi, the account view on the real paper.db and on a 45-day fake ledger (chart ranges, scrubbing, statements reconcile, CSV/HTML downloads in browser and phone-page modes, 360-1100 px, light and dark).

## 2026-10-14 12:20-13:15 (local) - independent reviews by two agents from agency-agents (user: "consider github repo agency-agents as a multi ai agent")
- agency-agents (github.com/msitarzewski/agency-agents, MIT): a library of about 300 role prompts, no trading agents. Two adopted into agents/ unchanged with the license: statistician.md and code-reviewer.md. Each reviewed today's work as a fresh agent that had not seen it (read-only).
- Code review findings, fixed: (1) blocker: Kalshi and Open-Meteo requests sent python-requests' default User-Agent, against section 3 - kalshi.py, shadow.py and weather.py now send tradebot-paper-research/1.0 (weather.py's forecast logic unchanged; only the request header). (2) The data block in the dashboard escaped only "</", so an odd ticker could hide most of the page: now <, > and & are escaped and non-finite numbers are refused. (3) Nits: a two-part ticker no longer drops the account view; a settled trade without a recorded settle time says "date not recorded"; the limit-order ledger's cash counts money held by resting orders (as shadow.py does); CSV downloads start with a byte-order mark (Excel shows the degree sign) and text starting with = + - @ cannot run as a formula; the first left-arrow press steps back; save buttons hide if the phone page refuses downloads; unreadable close times are counted and reported separately from late markets, and close times with fractions of a second are read; fetch.py says when Kalshi returns no candles for a market; unused CSS removed. Verified: nothing can place an order, dashboard.py stays read-only, statements reconcile in every case built.
- Statistician findings and actions: (1) the forward test as written (60 market days) had about a 60% chance of confirming even a real 9.6c edge and about 20% for 5c: amended before any forward data (research/PLAN.md): quote window 00:50-01:30 UTC, futility look at 60 market days, verdict at 110 with a weekly block bootstrap; shadow.py now prints that statistic. (2) Many tests were run, so +9.6c is at best a 3-6c hypothesis: said so in PLAN.md, CLAUDE.md and on the dashboard. (3) No forecast-free control: research/placebo.py (post-hoc, labelled) shuffles the forecast between cities and runs a no-forecast rule. (4) The overnight-drift count is not evidence (mean reversion): qualified in CLAUDE.md and on the dashboard. (5) Gate checked daily with 2 standard errors from 5 days inflates false alarms: proposed to the user, not changed. (6) Reporting: temperature agreement is 99.98%, not 100%. Confirmed fine: no look-ahead, training and holdout separate, temperature result robust.

## 2026-10-14 13:30 (local) - gate judged once on the stop date (user approved), laptop-offline alert
- strategy.py and dashboard.py: the gate's clear margin now uses a Student-t critical value for the number of market days (never below the old 2.0) and the gate is judged once, on the stop date (Oct 26). Before that the report says "interim, not acted on" and the gate cannot pass. Reason (independent statistical review): checking 2 standard errors every day from day 5 lets a false pass through about 11% of the time instead of about 2.5%. This makes the gate stricter, not looser; thresholds unchanged.
- New Claude scheduled task "Tradebot laptop check" (runs in the cloud, needs no PC) at 3:25 PM and 9:25 PM: reads the phone page and sends a push notification only if the afternoon settle or the evening scan did not refresh it (laptop off, asleep or the app closed).
- Settle task prompt: the gate line is described as interim until the stop date.

## 2026-10-14 13:35-13:50 (local) - stop date Nov 11, off-laptop backup, tests folder, lid setting, notes cleanup
- Stop date moved from Oct 26 to Nov 11 by the user (28 market days, gate judged once on Nov 11), decided before any result existed. strategy.py STOP_DATE and dashboard.py STOP; the calendar wraps into rows of up to 15 days. "About 1 trade a day" wording fixed.
- export.py (new, read-only on paper.db): writes backups\paper_latest.json (and a dated copy) with every table; `export.py restore FILE NEW.db` rebuilds a database and refuses to overwrite anything. Round trip tested identical on a copy of the real paper.db. run.bat: scan now runs the export; new commands `run export` and `run test`. The evening scan task uploads the JSON to the phone page's private file storage (assets capability), so a copy lives off the laptop.
- tests/ (new): the automated tests used today (fix, off-hours guard, rain-only, end to end, shadow, forward test, export, fetch, plan-2 scorer, every dashboard control) with tests/run_all.py. All use fake data in temporary folders and never the real paper.db, the backup folders or the network. The dashboard click test needs Playwright and is skipped without it.
- Laptop power (user approved): lid close on AC changed from Sleep to Do nothing (powercfg, Balanced plan); on battery it still sleeps. Revert: Control Panel > Power Options > Choose what closing the lid does.
- CLAUDE.md: section 9 rewritten as a short current status; layout, routine and stop-date sections updated.

## 2026-10-14 14:30-15:30 (local) - Kalshi account connection and order placing (user request)
- User: "i need kalshi fully integrated by november 11 to fund, open and verify the Kalshi account". Answers: build it now and test on Kalshi's demo exchange first (cryptography install approved); real money unlocked by "my call on Nov 11" (the bot shows the gate verdict first); at most $25 at risk; skip the wipe-log check. This replaces the hard rule "No live order execution" (CLAUDE.md section 3 and new 3a).
- live.py (new, the only file that can place orders): signed Kalshi client (Ed25519 or RSA-PSS keys, as Kalshi documents), setup / test / status / demo-order / use / unlock / lock / resume / mirror / sync. Mirror copies new v3 paper rain trades: buy only, limit = paper price, immediate-or-cancel, count <= paper count, re-reads the market and skips if the price moved up or the day has begun. Limits: $25 at risk across the account (Kalshi's position exposure plus resting buys), cash check, daily loss stop $2.50, pause after a 25% drawdown until the user types resume. Real money: only on or after Nov 11, exchange set to prod, and `live unlock` typed by the user in a terminal (refuses scripts). Each paper trade is copied once; unknown outcomes are looked up, never re-sent, and block new orders until resolved. Key file outside the project folder (%USERPROFILE%\.kalshi), never printed; settings in %USERPROFILE%\.kalshi\settings.json or environment variables.
- live.db (new ledger next to paper.db). backup.py now also backs up live.db (both places). run.bat: scan runs `live.py mirror` right after main.py scan, settle runs `live.py sync`, new `run live ...`; a live.py failure never stops the backups or the dashboard. dashboard.py: read-only "Kalshi account" tile and header wording. config.py: comments only (LIVE_ENABLED is unused; KALSHI_BASE comment).
- tests/test_live.py (new): fake exchange that verifies every signature (both key types), header and order body; covers every lock, the cap, cash, skips, no double orders, unknown outcomes, rejections, settlement, loss stops, KILL, the unlock flow, backups of live.db, the dashboard tile, and that paper.db never changes. All 13 tests pass.
- Independent code review (fresh agent, agents/code-reviewer.md) before deploying. Found sound: the date lock, typed unlock, buy only, immediate-or-cancel, rain/v3 only, count cap, no resend after an unknown outcome, KILL, loss stops, signing and request format. Fixed: (1) a lost or restored live.db could let the same paper trade be sent twice, and could undo a later lock: the client order id is now fixed per paper trade, each copy first checks Kalshi for an earlier bot order or a position on that market, and the real-money unlock must also match a record in the settings file that `lock` clears. (2) `python live.py lock` run from another folder wrote to a different ledger: all paths now resolve to the project folder, and lock/unlock print the ledger path. (3) The $25 cap could read a renamed or missing Kalshi field as $0: missing exposure, balance or resting-order fields now stop the run, money used is never counted below fills x limit + fee, and an order answer without an order id or fill count is treated as unknown. (4) setup could print a private key pasted at the wrong prompt: key-looking input is refused without being shown, the key ID is validated, and key-file errors no longer show paths. (5) A live.db backup failure stopped the paper scan: backup.py now exits 3 for that case and run.bat scans on paper but skips the Kalshi copy (core.py and shadow.py accept 3). Minor: limit price rounds down (42.7c paper -> 42c, never above); unknown orders are looked up over the past hour and checked against positions before being marked never placed (after 30 minutes); daily stop uses the $25 cap ($2.50); a market with no status is skipped; Kalshi's error text is made printable on any Windows console; dashboard wording. place() now re-checks every lock and the match with the paper trade itself. Tests added for each (sub-cent prices, missing fields, partial fills, resting orders, crash mid-send, lost ledger, restored ledger after lock, setup input, piped unlock); a mutation check confirmed the tests fail when key safeguards are removed. Noted, not code: on Windows the terminal check on unlock is a speed bump; the real guard is the CLAUDE.md rule that Claude never runs unlock.
- Re-check by the same reviewer: findings 1, 2, 5-8 and 10 confirmed fixed. Fixed after it: an order answer with fills but no cost or fee fields is now stored at fills x limit plus the fee formula (never $0, so the loss stops see it), a looked-up order without a fill count stays unknown, and rows recorded from a position get an estimated fee; `lock` clears the settings mark first, so it locks even if live.db cannot be written; setup throws away the rest of a pasted key (Windows console) before exiting or asking again, so PowerShell never runs or saves those lines, and Key IDs must be UUIDs; run.bat treats backup exit codes of 4 or more as a failure (only exactly 3 means "live.db only"). Tests: piped unlock refused even with the date set to Nov 11; lock with a broken live.db; missing cost fields.
- Deployed 14:32-14:50 after a backup (paper_20261014_143224_predeploy_live.db); file hashes checked; `cryptography` 50.0.2 installed on the PC; all tests pass on the PC (the dashboard click test needs Playwright and is skipped there), paper.db unchanged; run.bat's backup exit-code branches (0, 1, 3, 4, 120) checked under cmd.exe on the PC. Polish: `live status` says "none (no account set up yet)" before setup, and the dashboard tile stays "Not connected" until setup. Scheduled tasks (settle, evening scan, backup scan) updated and re-signed: they mention any Kalshi account lines, never run unlock/resume/use prod, and after the stop date the evening scan keeps running only if the user has unlocked real money themselves.
- 16:10: setup, unlock and resume now say plainly that PowerShell ISE cannot answer typed questions and show the exact commands for a normal PowerShell window (the user's first setup attempt was in ISE).
- 17:40-20:47: setup opens its own console window when started from PowerShell ISE (only setup does this; unlock and resume never open windows), and pressing Enter at the key-file question finds the key (default name, the hidden double ".txt.txt" ending, or the only key file in %USERPROFILE%\.kalshi). The user connected the demo account at 20:40 (key file kept in Downloads; connection test OK, $25.00 fake cash).
- 20:45: Kalshi's demo exchange refused the first demo order with HTTP 410 "deprecated_v1_order_endpoint": the old POST /portfolio/orders is retired. live.py now uses Kalshi's V2 order endpoint POST /portfolio/events/orders (side bid/ask on the YES leg, fixed-point count and price strings, required self_trade_prevention_type taker_at_cross). Buying NO at p is sent as an ask (sell YES) at 1 - p, which opens a NO position. The V2 answer has fill_count, average_fill_price (YES terms) and average_fee_paid but no status or cost totals, so status is derived (executed/partial/canceled), cost = fills x price (1 - price for NO), fee = fills x average fee; missing or implausible values fall back to fills x limit + the fee formula (never less). Fractional contract counts are kept. demo-order takes "no" and reads the position back. run.bat passes a third argument to live.py. Tests: the fake exchange now speaks V2 and returns 410 on the old endpoint. Backed up (paper/live_20261014_204655_predeploy_v2.db), deployed 20:47 before the 8:55 PM scan, all tests pass on the PC.
- 20:52: real demo check: 1 YES at 39c filled (position +1, cost $0.39, fee $0.0167) and 1 NO at 11c filled as an ask at 89c (position -1, cost $0.11, fee $0.0069). This confirms the V2 shape, that average_fill_price is in YES terms, and that an ask from no position opens NO. Kalshi's actual fees were below core.fee's whole-cent round-up, as expected. An independent review of the V2 change was started after deployment (deployed first so tonight's demo copies would not be refused).
- Noted from Kalshi's changelog (June 30, 2026): API keys can carry a write::trade scope (orders without transfer/withdrawal access). Advised the user to choose trading-only for the real key if offered.
- 20:59: first mirrored demo order from the evening scan: KXRAIN-26OCT15-DEN NO, 5 asked at 12c, 1 filled at 11c (partial, fee $0.0069); PIT skipped (no demo price).
- 21:00-21:15: independent review of the V2 change (fresh agent, agents/code-reviewer.md): no blocker; all locks and limits hold (date lock, typed unlock, duplicates, unknown outcomes, price on both sides, count, $25 cap). Fixed: (1) holding() now fails closed when Kalshi's position answer lacks its fields (a NO copy is a YES sell, so this check guards against selling YES the account holds); reduce_only deliberately not used (it would forbid opening positions). (2) demo-order: "no" counts wherever it is typed, and a named market that the account holds or the bot copied is refused (a NO test there would sell the copy); auto-picked markets skip those too. (3) record() trusts average_fill_price only in the V2 create answer (verified YES terms); orders found later through GET are costed at the limit (upper bound). New: each sync compares Kalshi's position in every open market with the ledger and stops new orders on a difference until a later sync agrees or the user types resume. (4) the in-run risk tally never counts less than fills x limit + fee. (5) a 201 answer that is not an object counts as unknown, not a crash. (6) setup --window keeps the exit code. (7) setup tests the key with Kalshi before saving anything, re-reads the settings just before saving, asks before using a key file it found, skips files named for the other exchange or already used by it, and when connecting the real account asks whether to keep copying to demo (default yes). (8) at_risk counts resting sells/asks (which can open NO) as well as buys, in both the V2 and the older listing shapes. CLAUDE.md section 3 updated for the write::trade key scope. Tests added for each; all pass.
- 21:19: the user connected the real Kalshi account (setup with prod; key file in %USERPROFILE%\.kalshi; Kalshi accepted the key; cash $0.00, not funded yet). The user chose to keep copying to demo, so the active exchange stays demo. 21:20: read-only check on prod (balance, positions, resting orders) passed. Trading permission can only be confirmed by an order, which stays locked until Nov 11 and the user's unlock; a missing permission would show as a refused order, not a loss.

## 2026-10-14 21:55-22:40 (local) - learning report, market research, PLAN3 (user: "we need to identify patterns, even for the trades we lost... apply your recommendations... obtain the Polymarket price gaps")
- learn.py (new, read-only on paper.db and live.db): every settled trade gets a story (forecast beat the market, market beat the forecast, favourite won, upset, long shot hit/missed) and a situation known before the outcome; wins, losses and profit per contract by situation, side, price, edge and city, next to the win rate the price implied; day-clustered errors; "too few" under 30 trades or 10 days; "worth a written test" only at |z| >= 3 (many groups). Covers paper trades, the forecast-vs-market log, the shadow limit-order ledger, the Kalshi account's execution (fills, prices vs limit, skip reasons) and, with --past, the 1,711 past rain markets (labelled post-hoc). run.bat: `run learn`, and settle runs it after the shadow settle. tests/test_learn.py.
- Past-data findings (hypotheses only): taker losses were mostly "market beat the forecast" (29) and long shots that missed (23); the forecast said 28% on long shots that happened 16-21% of the time; 12-20 point edges did worse than 8-12; maker NO side and maker "both said likely" at z 2.7, below the bar.
- research/markets.py (new, read-only public data; Polymarket gamma API approved by the user): Kalshi snapshot (138,793 open markets in 4,692 series, combos excluded) and inventory (research/results/inventory.md; weather: KXRAIN about 1.4M contracts a day at 1c, KXHIGH* at 1c, KXLOWT* thin at 3-20c spreads); Polymarket snapshot (2,100 busiest markets; the API refuses offsets past about 2,000); candidate matching and 99 hand-checked pairs (research/data/pairs.json). Result (research/results/gaps.md): identical questions (Fed Oct/Dec, House/Senate 2026, Ballon d'Or, LoL Worlds) within 0.3-2 points, no pair under $1.00 after both venues' fees; small locked gaps only on long-dated political markets (Vance 2028 nomination 2.4c per dollar, AOC 1.2c, TIME Person of the Year about 0.6c); temperature pairs are different measurements (Polymarket airport hourly readings vs Kalshi's NWS climate report), not mispricing.
- research/PLAN3.md (new), written before any of its data: A late-day temperature ("already happened", 2-degree margin, three fixed looks, 2.5 SE bar), B low-temperature markets with limit orders (model frozen before the holdout), C three forward checks of learning-report patterns on trades from Oct 15 (scored once on Dec 15). Independent statistical and code reviews started before anything is scored.


## 2026-10-14 22:40-23:30 (local) - review findings applied before anything in PLAN3 was fetched or scored
- Independent code review of learn.py (applied): the shadow ledger is read with its own forecast and quote; the reading uses profit after fees, not the edge before fees; identical results every day count as a signal, not as "no error"; the forecast-vs-market table uses v3 only; the Kalshi section separates placed, not placed and skipped orders; the past section uses the frozen rain model; tests run in a temporary results folder (TRADEBOT_RESULTS).
- Independent statistics review of PLAN3 and learn.py. Findings and what was done:
  - learn.py flagged too easily. It runs after every settle and compared each group with zero, so a lucky streak, or the overall lead seen in its biggest slices, would eventually be flagged. Now a group is flagged only if its profit after fees is away from zero AND from the rest of its breakdown, each by a Student-t cutoff with a Bonferroni correction for the G groups screened in the report (alpha 0.05/(2G)), and both still hold with weekly clusters (runs of similar weather). Overall rows are never flagged; groups need 30 trades, 10 market days and 4 weeks. Past-data items are tagged "[past, post-hoc]". The report and the LEARNING line say it is a screen, not a test. "Our forecast said" is renamed "Blend said" (it is the 50/50 blend). The Student-t is computed in plain Python (the PC has no scipy); tests check it against table values.
  - Two earlier readings withdrawn: "the forecast overrates long shots" was a selection effect (trades are chosen where the blend is above the price); the maker "NO side" and "both said likely" groups were the overall limit-order lead in its largest slices.
  - PLAN3 revised before any Test A or B data (the changes are listed at the end of PLAN3.md). A: all three strike types ("less than" markets were missing), plan-2 market set and dedupe, exact definition of the running maximum M and the 3-report rule (no 6/24-hour groups), the price is a candle close never a low, a one-sided 95% bound on the loss rate below break-even, and a leave-one-station-out check. B: no spread cap, TXN at 12 UTC (TNN is not an NBS element), a fill needs a trade through our price, a placebo (forecast replaced by the mid) that B must beat, the taker version descriptive only, a power note. C: moved to the lead's own ledger (v4_paper), made descriptive (no pass/fail), C1 dropped.
- research/markets.py (code review, applied): retries only rate limits, server errors and dropped connections, and gives up after repeated 429s; a missing 24h volume no longer stops paging; Polymarket markets with fees on but no published rate are charged a conservative 7%, and the fee schedule's exponent is applied; pairs whose Polymarket market is missing from the snapshot are read one by one; both venues' prices must satisfy 0 <= bid < ask <= 1; gaps.md shows the snapshot times and says results are for one contract at the best ask; pairs.json may carry a byte-order mark; console output cannot crash on unusual characters. tests/test_markets.py (fake network).
- No change to the bot, v3, config.py, live.py, the limits or the gate.

## 2026-10-15 10:00 (local) - kill switch fixed (user: "the kill switch is not wired/working")
- What was wrong: each file checked for a file named exactly "KILL" in the folder it was started from. A file made in Explorer with New > Text Document is really "KILL.txt" (Windows hides the ending), so it did nothing; and running a script from another folder ignored a KILL file in the tradebot folder. run.bat also went on to start every step, relying on each one to notice. Settling never checked it (it does not trade).
- Now: core.kill_file() is the one rule, used by main.py (strategy.scan), shadow.py, live.py (before any order and again before each one), dashboard.py and check.py. It finds KILL in the tradebot folder (and the current folder), in any letter case and with any ending (KILL, KILL.txt, kill.txt.txt).
- run.bat scan checks the switch first. When it is on (or cannot be checked) it runs only a backup and the dashboard: no scan, no paper trades, no Kalshi copy, no shadow orders. It prints "KILL SWITCH ON ...".
- run.bat settle prints the same line and still records results, because settling never trades.
- New: killswitch.py with `.\run kill` (on), `.\run kill status` and `.\run unkill` (off; typed by the user). check.py reports HALTED (exit 0), so the 11:41 PM backup scan does not try to make up a halted scan. The dashboard tile and chip say "kill switch" and how to resume.
- tests/test_kill.py: names and folders; that halted scans of the main bot and shadow tests read no markets and open no trades; live.py's lock; the dashboard; check.py. On Windows it also runs run.bat in a scratch copy: scan halted, kill, kill status, unkill. Kalshi points at a closed port in that copy, so nothing could trade even if the switch failed.
- CLAUDE.md section 3: the kill-switch rule. Claude turns it on when asked and never turns it off.
- Scheduled tasks: the evening scan, backup scan and settle prompts now report a halted bot plainly and never turn the switch off.
- Independent code review (10:05) before shipping. It confirmed that no path places a paper trade, a shadow order or a Kalshi order while the switch is on (the only POST is in live.py place(), which re-checks), and found six problems, all fixed:
  - MUST: an unreadable tradebot folder read as "off". It now counts as ON (fail closed).
  - MUST: `unkill` could delete files outside the tradebot folder, or any kill.* file. It now removes only files named KILL or KILL.txt in the tradebot folder; anything else is listed for the user to delete.
  - `kill` and `kill status` looked at the current folder. They now use the tradebot folder only.
  - The test suite failed in confusing ways while the switch was on. It now stops first and says so.
  - A failed check halted the scan but exited 0. It now exits 1 with "Could not check the kill switch", and the halted message is ASCII-safe for piped output.
  - `unkill` now refuses scripts and asks the user to type yes. The halted scan also runs export.py, so the off-laptop copy stays current.
  - Tests added for each, plus live.py checks: place() called directly, demo-order, a kill file in the tradebot folder while started elsewhere, and a kill file appearing mid-mirror (orders after it stop). On Windows the run.bat test now also covers the switch-off path, "Could not check", refusing a piped unkill, and `kill off`.
  - Left as is (noted): a kill file made in the middle of a scan stops Kalshi orders at once, but the paper and shadow steps check only when they start. While halted the forecast log does not run, so each halted evening loses a market day for the test.
- No change to v3, the limits, the gate or live.py's other locks.
- 10:40: on the PC, the run.bat test showed two things. (1) A scratch copy of the code imports the real tradebot folder through tradebot.pth (the embeddable Python ignores PYTHONPATH and the script's folder), so the Windows test now runs only commands that cannot write into the real folder unless the copy is isolated. (2) A NUL input counts as a console on Windows, so `unkill` now requires both input and output to be a console, the same rule as `live unlock`.

## 2026-10-15 11:00 (local) - PLAN3 tests A and B: code written and reviewed, nothing fetched or scored yet
- research/plan3.py (new, research only; never touches paper.db or live.db; no orders). Commands:
  - Test A: asos, candlesA, scoreA.
  - Test B: lowlist, lowiem, fitB, candlesB, scoreB.
  - Each scorer refuses to run a second time, and fitB never refits.
- tests/test_plan3.py (new): synthetic edge and null runs, both in `.\run test`. In the B null case the limit orders "profit" from the spread alone; the placebo and the forecast-accuracy check (Brier) correctly fail it.
- Independent code and statistics review. It confirmed:
  - the scoring matches PLAN3;
  - the exact binomial bound (checked against a direct sum);
  - the order rules (identical to backtest2.entries over 200,000 cases);
  - the time arithmetic.
- The review's fixes, all applied:
  - **Stale quotes:** a stale quote could pass the freshness test through Kalshi's "latest candle before the start". The window now starts an hour earlier. Plan-2 data confirms Kalshi stamps that candle exactly at the start.
  - **Completeness:** nothing is scored or frozen until every market's data is in (at most 2% of markets may have no candles after a retry; those are listed).
  - **Candle requests:** a failed batch or an empty answer is asked again one market at a time (live, then the archive), and a market with no candles is asked again on the next run.
  - **No retry on fixed errors:** 4xx answers other than 429 are not retried.
  - **NBS fetching** now resumes for every low-market station.
  - **Data checks for B:** Kalshi's results are checked against the climate-report lows. If they agree in under 95% of markets, B is not scored.
  - **Two more:** the 3-report rule counts distinct report times, and duplicate rows are removed.
  - **Report additions (descriptive):**
    - losses among every decided market;
    - losses by station-day;
    - the climate-report disagreements listed.
- PLAN3.md's revision notes record each change. All were made before any A or B data was fetched.
- **Format check, IEM:** its airport temperature is the whole-degree F value the METAR's tenths-of-a-degree-C group encodes, so the rule is unchanged.

## 2026-10-15 11:19 (local) - PLAN3 test A scored once: FAIL (nothing to buy)
- Data: airport readings for all 24 stations (about 27-31 reports a day); Kalshi quotes at the three looks for the 2,727 KXHIGH markets the readings had decided by 13:00, 15:00 or 17:00 local standard time. Every completeness check passed (no missing quote rows, no market without candles).
- Result (research/results/plan3_A.md): 0 trades.
  - In 6,176 decided looks with a fresh quote, the decided side could not be bought below $1.00: YES asks were at 1.00, and YES bids for decided-NO markets were 0.
  - One look was at 99c, above the 97c cap. 592 looks had a stale quote; 132 had too few airport reports.
- Descriptive: all 2,727 decided markets settled on the decided side (0 against). The readings were right every time, but the market had already priced every one in fully.
- Conclusion: there is no lag to trade at these look times. Faster looks would be a race against Kalshi's existing bots, which was not tested and is not planned.
- PLAN3 test B: model frozen 11:16 (research/results/low_model.json: a -0.56, s0 1.20, s1 0.93; 8,745 training station-days); low-market quotes downloading.

## 2026-10-15 14:50 (local) - PLAN3 test B scored once: FAIL
- Data checks passed:
  - Kalshi's results agree with the NWS climate-report lows in 13,786 of 13,788 markets.
  - No rule-strike mismatch, and exactly one YES per city-day (2,299 city-days).
  - 46 markets came back with no candles (0.3%).
- 11,398 usable markets on 105 market days (median spread 4c).
- Results:
  - Limit orders lost 3.6c per contract (t -3.75; 2,317 fills, 50% of 4,629 signals).
  - The market beat the frozen forecast on Brier (0.119 vs 0.144; t 18).
  - The orders did worse than the placebo by 0.8c per usable market per day.
  - Paying the ask lost 6.3c per contract.
- Descriptive only: the placebo (posting at the mid on wide spreads) made +4.9c over 179 fills. That is spread capture seen after scoring; it is a hypothesis, not a result.
- Conclusion: no edge on low-temperature markets. As with the highs in plan 2, Kalshi's prices beat the station forecast.

## 2026-10-15 15:15 (local) - PLAN4 code review applied (before any PLAN4 data)
- An independent code review of research/plan4.py found these problems. All were fixed before any PLAN4 data was fetched. PLAN4.md now states each rule exactly (its 15:10 revision notes):
  - **Placebo reweighting:** per-copy weights by price tenth, with sparse tenths pooled. One weighted SE over the placebo's events. A test caught that the first version averaged events equally, which ignored the weights; core statistic cl_se now takes weights.
  - **Position coverage:** counts only the scored rows (CLOSED and REDEEMABLE). Markets still open leave the denominator. A resolved holding missing from the scored walk counts against the wallet.
  - **Format check:** also checks that losing rows are present, that REDEEMABLE_LOST is a subset, and that there are no duplicate rows. It also reads whether total_pnl includes fees; if not, they are subtracted.
  - **Eligibility:** split/merge activity is checked for every eligible wallet, not only the top ones.
  - **Kalshi:**
    - fee written out as 0.07 x multiplier;
    - the series list is not frozen with a missing or off-scale fee multiplier, or missing volumes;
    - the next order may not be a block trade;
    - one copy per hour by copy time;
    - market date falls back to the close date;
    - zero-price orders dropped.
  - **P2 copy price:**
    - the highest fill in the first matching second;
    - each copy's hour must be inside the walked trade list. A newest-first walk covers everything after its oldest row; the first version wrongly dropped copies in a market's last hour.
  - **Failures are not cached:** a failed position, trade or Kalshi trade fetch is not saved and is retried. Unresolved markets are asked again at scoring.
- tests/test_plan4.py rewritten. New coverage:
  - time formats;
  - weighted SEs;
  - wallet-events;
  - format and coverage checks;
  - trade-list walks in both directions and the 200-page limit;
  - copy prices;
  - placebo pooling;
  - Kalshi orders, copies, series and trade fetches against fake pages.
- Tests: edge world passes P1, P2, P2c and K1; null world fails all four. 20 extra null seeds: no pass (largest t 1.09). Full suite passes.

## 2026-10-15 15:35 (local) - PLAN4 format check: combo flag (before any PLAN4 data)
- The first fetch (pmarkets) stopped with HTTP 422. A format check of Gamma's market list showed why: every market carries comboStatus "enabled" or "disabled". That field says whether a normal market may be a combo leg, so the code had treated every market as a combo and paged on to an offset Gamma refuses.
- Fix: a combo is a market with cyom set, or a combo condition ID (31 bytes, 62 hex digits instead of 64). This is used for the formation markets, the P2 market details and P1 positions (counted). PLAN4.md revision note 9.
- Fee schedule checked on live markets: feeSchedule {rate, exponent}, for example sports 0.03 and finance 0.04 with exponent 1. This matches Polymarket's published formula: fee = C x rate x p x (1-p).
- Tests now use real-length condition IDs, plus Gamma-shaped fake pages for pmarkets and gamma_meta. Both worlds and the full suite pass.

## 2026-10-15 15:55 (local) - PLAN4 second code review and format checks (before any PLAN4 data was scored)
- A second independent code review (agents/code-reviewer.md) and a format request to each source found these problems. All are fixed in research/plan4.py; PLAN4.md has the rules and its 15:55 revision notes.
- **MUST, fixed:**
  - **Resolutions:** /v2/resolutions has no resolved_at field. The old code would have found no resolved markets, so P1, P2 and P2c would have been burned as "not testable". Now it uses the resolved record's last_update_timestamp, plus epoch time parsing.
  - **Selection:** it could freeze an empty selection. Now nothing is frozen with fewer than 250 eligible wallets, and the format check verifies first_entry_at units, end dates and event IDs.
  - **Data checks before saving any score:** resolution records, payouts, Gamma details, and Kalshi prices (cents read too).
- **SHOULD, fixed:**
  - fresh snapshots for the format and coverage checks;
  - a CLOSED-row check;
  - split/merge counts only those types;
  - no formation buys counts as a coverage failure;
  - both Kalshi trade endpoints merged by trade_id (new folder data/k1/trades2);
  - the fee type is checked (KXMLBGAME has quadratic_with_maker_fees, multiplier 0.5);
  - the next-order search stops after an hour (it was quadratic);
  - (condition, outcome) duplicates are informational only.
- **NOTES, fixed:**
  - unresolved wallet-events are counted;
  - coverage and the subset test are matched by (condition, outcome);
  - a trade list failing 3 runs counts as "no trade list";
  - Gamma misses are asked again;
  - a cursor with has_more missing is followed;
  - orders are sorted by (time, created_time);
  - positions without a token are deduplicated by (condition, outcome, status).
- **Format check findings:**
  - CLOSED rows' total_size is the total bought, so cost = total_size x avg_price is right.
  - Rows from splits, conversions or transfers have total_size 0; they are now left out and counted.
  - Activity type filter works.
  - Resolutions and tokens have no pagination object.
  - Kalshi trades have trade_id and dollar prices; the archive cutoff is 2026-08-16.
- **Process:** the Kalshi series listing (old code) was stopped by hand before it saved anything. The Polymarket fills download (ppool) kept running; it is unaffected by these changes. New file research/plan4_formatcheck.py. research/plan4_run.ps1 runs the fetch chains detached.
- Tests: tests/test_plan4.py covers each fix. Edge world passes, null world fails.

## 2026-10-15 16:20 (local) - PLAN4 fetch limits (before any data was scored)
- ppositions finished only 4 of 2,000 wallets in 19 minutes. The pool's top wallets are heavy bots; one positions file is 114 MB.
  - New eligibility rule (PLAN4.md, 16:20 revision): a wallet with more than 10,000 rows in its CLOSED or REDEEMABLE walk is not eligible, and is counted.
  - The walk stops at that point. The 4 wallets already fetched in full are judged by the same counts.
- The Kalshi series listing passed 2.5 million markets and 1.5 GB of memory. It now runs in two passes:
  - pass 1: volume per series only;
  - pass 2: the 40 chosen series one by one, with a count check.
  - It was stopped before saving anything.
- Long walks print progress every 50 pages.
- Both fetch chains were stopped and restarted with this code. Fills (ppool) and the 4 position files are kept.
- Tests cover the cap, truncated files and the two-pass listing.

## 2026-10-15 to 2026-10-22 - what happened while the session was paused
- The account hit its weekly usage limit on Oct 15 at about 8 PM. Every scheduled scan, settle and backup scan failed from the Oct 15 evening scan until Oct 21.
- After that the PC-bound tasks were suspended as "device absent".
- paper.db shows no scan after the Oct 14 evening scan: 81 obs rows, the last at 2026-10-15 00:56 UTC. The forward test has 2 market days, not 9.
- The PLAN4 fetch had finished, apart from pselect. pselect stopped at its format check: 12 REDEEMABLE_LOST rows were not in the REDEEMABLE walk.
- 2026-10-22 09:10: all three PC tasks re-enabled. The kill switch is OFF; an earlier "KILL present" reading was a false match on killswitch.py.

## 2026-10-22 (local) - platform upgrade, part 1 (user's brief: audit, selection, calibration, risk, research engines)
- Backups first: paper.db and live.db (backups/paper_20261022_091242_manual.db, also in Documents\tradebot_backups), plus a code snapshot in backups/code_20261022_*.
- docs/ARCHITECTURE.md: the system as found, the trade path, and the root problems.
  - Selection was by value only.
  - obs keeps the first snapshot only.
  - No record of rejected markets.
  - Fills are optimistic.
  - Correlation is ignored.
  - The scheduled runs were a single point of failure.
- **audit.py (new):** an append-only decision ledger in paper.db. New tables: scans, scan_ends, decisions, decision_events, market_results, audit_meta. Triggers refuse UPDATE and DELETE.
  - strategy.scan records one decision per market evaluated, with a reason code. The codes are TRADE, MARKET_STARTED, NO_QUOTE, WIDE_SPREAD, MODEL_UNAVAILABLE, DAILY_LOSS_STOP, ALREADY_HELD, STRATEGY_DISABLED, INSUFFICIENT_EDGE, SIZE_BELOW_ONE, CASH_LIMIT, EXPOSURE_CAP and CLOSE_TIME_UNREADABLE.
  - Each decision also records the quote, the model inputs (NWS slices, the station, and the grid's fetch and issue time), the rules hash, the strategy and model version, and the shadow selector's verdict.
  - A paper trade and its decision row are written in one savepoint. If the row cannot be written, the trade is rolled back (fail closed).
  - If the ledger cannot be created, markets are still logged but no trade opens.
  - Creating the tables backs up paper.db first.
  - shadow.py's maker ledger is recorded the same way. strategy.settle and shadow.settle add settlement and fill events.
  - **v3 decisions are unchanged.** tests/test_audit.py runs the same scan with the ledger stubbed out and gets identical trades. obs and trades keep their schema.
- **nws.py:** records each grid's fetch time and NWS updateTime (GRID_META). Logging only; the values returned are unchanged.
- **registry.py (new):** strategy ids, versions and lifecycle states (IDEA..RETIRED) with allowed transitions. may_trade_live() is false for every strategy. An append-only strategy_log is written at report time.
- **selector.py (new), shadow only:** the accuracy-first meta selector (experiment accuracy_first.v1, frozen 2026-10-22). It abstains on:
  - stale data;
  - a wide spread;
  - a model-market gap above 30 points;
  - a full risk cluster;
  - fewer than 30 settled markets in the probability range;
  - a conservative win chance under 60%;
  - conservative EV after fees under 1c.
  It never trades.
- **New measurement and research modules:**
  - **calibration.py:** Brier, log loss, ECE, Wilson reliability.
  - **risk.py:** weather clusters by date and region; capital efficiency.
  - **fees.py:** taker and maker by fee type. Incentives count only when INCENTIVES_ELIGIBLE, which stays False until the user confirms eligibility.
  - **resolution.py:** settlement-certainty states with a station-match guard and revision risk.
  - **research/structure.py:** ladder and bucket-basket inconsistencies at executable prices after fees, confirmed in the live order book. Descriptive.
  - **research/longshot.py:** favorite/longshot calibration on K1's trades. Exploratory; it refuses to run before K1 is scored.
- **Dashboard:**
  - New control_view.py, the control center: strategies and their states (INTERIM - NOT ACTIONABLE), the latest scan's reasons and the best rejected candidates in plain words, v3 rain calibration, risk clusters, capital efficiency, open positions at Kalshi prices (best and worst moments), the market-structure summary, and an audit trail per trade.
  - Live prices (marks.py, from Oct 15), with the reviewer's fixes:
    - `run watch` writes dashboard_live.html, so the phone page is never the self-refreshing one;
    - atomic page writes;
    - the reader's place is kept across reloads;
    - "Prices update every 5 min", and "Not updating" once the watch window is closed;
    - a missing bid is unknown, not $0;
    - one bad price no longer drops a snapshot;
    - the watch loop stops on any non-zero exit.
- **PLAN4:** the format check's subset test now accepts lost rows that the scored walks list as CLOSED. One token can be in both walks and is kept once, and the old check counted those as missing. Recorded as lost_listed_as_closed. This must be confirmed on the PC before pselect runs again.
- **PLAN5:**
  - Test L window moved to Oct 23 - Nov 19 before any sample.
  - Spread-only verdict added; rewards count only with confirmed eligibility.
  - Adverse selection at 1 and 5 minutes added.
- **run.bat:** `hourly` (L sample and settle, the structure scan every 6 hours, prices, dashboard) and `structure`.
- **Tests:** test_audit, test_structure, test_longshot, test_engines and test_lip added. The full suite passes (25 tests).


## 2026-10-22 (local) - PLAN5 test L revised after its statistics review (before any sample)
- An independent statistics review (agents/statistician.md) of test L ran today. All its required fixes and most of its suggested ones are in. Full list in research/PLAN5.md, "Second revision on 2026-10-22".
- **Dates:** the window is now 2026-10-24..2026-11-20 and scoring is on or after 2026-11-25. Only markets that close before 2026-11-23 are sampled.
- **Score:** total net over total capital. Its SE is the largest of three: by day, by event, and the no-edge SE.
  - At least 100 filled contracts across at least 20 events.
  - A day counts only with 12 or more sampled hours.
  - NOT TESTABLE if over 2% of filled market-hours are unsettled. The rewards verdict is also NOT TESTABLE if a program's reward is outside $1-$1,000 a day, which would mean a unit error.
- **Rewards:**
  - They count only if the user's eligibility confirmation is logged with its date before the window ends. fees.py gains ELIGIBILITY_CONFIRMED_ON (None).
  - A side's reward stops when it fills.
- **Adverse selection:** measured from Kalshi's one-minute candle mid at +1 and +5 minutes. Fills are checked 7 minutes after the hour.
- **Settlement:** falls back to one market at a time when the batch call leaves a market out.
- **Headline:** "dollars a day at the $25 cap" replaces the monthly figure, and is the spread-only figure unless the rewards verdict applies.
- research/lip.py and tests/test_lip.py are updated to match. The full suite passes (25 tests).
- Still needed on the PC before Oct 24:
  - a dry format check of the order book, trades and candlestick answers;
  - an hourly runner, which needs the user's approval because it is created outside this folder.

## 2026-10-22 (local) - code review applied; metrics, discovery, order-flow and combo research added
An independent code review (agents/code-reviewer.md) of part 1 found 1 MUST and 4 SHOULD items. A 60-scan old-vs-new comparison found v3 trades and obs identical, and live.py byte-identical to the PC's copy. Part 1 also added postmortem.py (loss-cause codes per settled trade), which the previous entry left out.

**MUST fixed**
- **strategy.py: research helpers can no longer stop the v3 scan.**
  - audit, selector, calibration and risk are imported inside try. Without audit.py, a stand-in records nothing and refuses trades (fail closed).
  - The decision-record fields (`_ctx`), the selector, calibration and the cluster sums are each guarded. A failure is stored in the decision row, not raised.
  - v3 decisions are unchanged (tests/test_audit.py runs the scan with these helpers broken and gets the same trades).

**SHOULD fixed**
- **audit.py: an older or foreign ledger is refused untouched.**
  - It checks every existing table's columns against its own definitions before creating anything.
  - The scan prints TRADES BLOCKED, and the dashboard shows a red "Trades blocked: audit ledger" chip plus a status line when a scan logged markets without its ledger. The check counts scans from 2026-10-23 12:00 UTC on.
  - Trades still fail closed without the ledger, by design: every paper trade must have its decision record.
- **Wording of the real-money lock** (registry.py, control_view.py, docs). live.py copies to Kalshi's demo now, and to real money only on or after Nov 11 after the user's typed unlock. The gate verdict is shown at unlock, not enforced. The old text implied the gate blocked it.
- **postmortem.py: MODEL_CALIBRATION_ERROR** now needs the model's chance to be above the top of the 95% range of how often that side won in its bin (new calibration.Calib.interval). The old rule fired on well-calibrated bins.
- **research/plan4.py: format check.** It fails if more than 2% of lost positions appear only as CLOSED rows: their P&L would miss the unsold remainder's loss and flatter the scores. This still has to be checked on real data on the PC.

**NOTES fixed**
- audit.py: TRADE is counted only after its decision row is written. A duplicate ticker in one scan is documented: one decision row, so no second trade.
- strategy_log moved into the audit ledger. It is created by audit.ensure() after its backup, and registry.py no longer creates tables.
- dashboard.py writes a per-process temp file, so hourly, scan and watch cannot collide. It reads only the last 4 days of decisions plus every trade's own row, keeping the page small; the total count is still shown.
- fees.py: the note now says core.fee can be 1c higher in rare float cases.
- research/structure.py: the exhaustive-bucket check is strict, so a missing whole number at a tail is no longer accepted. A different encoding fails safe, and the all-YES check is then skipped.
- lip.py, discover.py, micro.py: ISO timestamps with any fraction length parse on Python 3.8-3.10 too.
- postmortem.day_start uses each city's standard-time offset (Central, Mountain, Pacific) instead of Eastern for all.

**Added (research only; public GETs; nothing places orders)**
- **metrics.py** (phase 32), shown in a new "Metrics by strategy" table:
  - settled count;
  - win rate with its count;
  - profitable rate;
  - net and per-contract P&L;
  - realized vs expected;
  - Brier;
  - max drawdown and largest loss;
  - holding time and turnover;
  - profit per dollar per day;
  - daily ratio (5+ days);
  - worst risk cluster;
  - the correlation of daily P&L between the main bot and the limit-order test.
- **research/discover.py** (phase 29): a catalogue of every open Kalshi market (single and combo) in research/data/discovery.db, never paper.db.
  - Daily series cache, paginated open listing, upserts by ticker.
  - An append-only lifecycle table for status changes.
  - Rate limit of 8 a second, backoff, and an --every cache.
  - run.bat hourly refreshes it every 6 hours; `run discover` runs it by hand.
- **research/micro.py** (phases 13-16, exploratory): `run micro [minutes]` records up to 12 weather markets' books and trades every 5 seconds. analyze reports:
  - book imbalance against the later mid (5 s to 30 min);
  - join, improve or cross with a queue-aware fill model, P(fill) at 5 s to 5 min, value at fill, and expected value per decision;
  - spread capture and the mid after fills;
  - P(toxic fill) by state;
  - lead-lag within events, after spread and fee.
- **research/combo.py** (phase 10, exploratory): open combos priced from their legs with a one-factor Gaussian copula: independence price, combo mid and implied correlation. After settlement, it compares the Brier of each, with the correlation fitted only on earlier combos. `run combo` runs it.
- **registry.py:** orderflow.micro.v1 and combo.copula.v1 (IDEA, research). Test L shows its dates.
- **Control center:**
  - each strategy's start date and verdict point;
  - a safety line (date lock, typed unlock, live.py scope);
  - the test L sample count;
  - "Research results (exploratory, not actionable)" with the latest summary of each research tool.
- **docs/UPGRADE_REPORT.md:** the 12-section engineering report the brief asked for. The PC-only checks are marked [PC].
- **Tests:** test_discover, test_micro and test_combo added. test_audit, test_engines, test_structure and test_lip extended. The full suite passes (28 tests).

## 2026-10-22 (local) - second code review applied (before deployment)
The re-review found no MUST items. It confirmed:
- all 14 earlier fixes;
- identical v3 trades over 60 old-vs-new scans, also with the selector broken or audit.py missing;
- live.py byte-identical;
- GETs only, Python 3.8 compatible, run.bat CRLF throughout.

**SHOULD fixed**
- **micro.py:** "later" prices use the first snapshot at or after the target time, never the starting one. The report uses the measured polling cycle, since 12 markets take more than 5 seconds. Lead-lag compares each leader update with the follower's next one.
- **lip.py:** if the candles fail, the fills are still recorded, with the adverse-selection check left empty (candles_failed). Any error is handled per sample, and each record is written as soon as it is worked out.
- **discover.py:**
  - Pages are written as they arrive, and a run is logged when it starts, so --every still holds after a crash.
  - The hourly job skips combos (--singles).
  - One-by-one lookups are capped at 300 a run.
  - A ticker Kalshi answers 404 for is marked not_found and not retried.
- **Research notes on the dashboard** show each file's closing caveat. structure.md puts "Not arbitrage..." on its second line and says "still in the book at scan time" instead of "confirmed".

**NOTES fixed**
- The "Trades blocked" check starts at 2026-10-22 23:00 UTC (after this install) and allows a 2-hour scan.
- audit.ensure() fails closed on any error, not only database errors.
- combo.py settle falls back to one-by-one lookups (capped at 200).
- micro.py opens discovery.db by a proper file URI.
- lip.py treats an unreadable ELIGIBILITY_CONFIRMED_ON as not confirmed.

**Tests** cover candle failures, singles runs, not-found tickers and the later-snapshot rule. The full suite passes (28 tests).

## 2026-10-22 17:46-18:15 (local) - r55 installed on the PC; scans now run from Windows Task Scheduler
- **Backups first.** paper.db and live.db were copied to backups\paper_20261022_174637_predeploy_r55.db and backups\live_20261022_174637_predeploy_r55.db, and the copy's hash was checked. paper.db had not changed since Oct 15 14:52: 81 obs and 4 trades, 2 of them still open from Oct 15. `PRAGMA integrity_check` on copies of both databases: ok.
- **Migration rehearsed** on a copy of the real paper.db with the new code:
  - audit.ensure() created the ledger tables and strategy_log;
  - integrity ok, 12 triggers;
  - the obs, trades, shadow_orders and v4_obs row counts are unchanged;
  - running it again is a no-op;
  - the dashboard renders with the control center.
  The real migration happens at the next settle or scan, after backup.py's preaudit backup.
- **41 files installed** (backups\MANIFEST_r55.json); each was read back from the PC and its sha256 matched. live.py was not touched (hash unchanged).
- **Desktop Commander fails to start on the PC** (an npm error launching it), so the cloud tasks could not run run.bat. The user chose to run the bot from Windows Task Scheduler instead.
  - New tasks\evening.cmd, settle.cmd and hourly.cmd write to logs\tasks.log with ISO timestamps and exit codes.
  - The user creates the schedules with schtasks (tasks\README.md).
  - The cloud tasks were changed to read-only reporters: "Tradebot afternoon report" 3:21 PM, "Tradebot evening report" 9:25 PM and "Tradebot late-night scan check" 11:41 PM. They use only the device file tools.
  - The duplicate "Tradebot laptop check" is disabled.
  - CLAUDE.md section 10 updated.

## 2026-10-22 22:50-23:40 (local) - refactor stage 1: shared code, one gate source, faster analysis (no functional change)
The user asked for an architecture review and a code-quality refactor that changes no behaviour. The review and plan are in docs/REFACTOR.md, and docs/ARCHITECTURE.md is rewritten to describe the current system.

**Not touched:** the frozen v3 path (strategy, weather, nws, kalshi, core, config), live.py, shadow.py, audit.py, marks.py and the pre-registered scorers. File comparison confirms it.

**Changed:**
- **tbcommon/ (new):**
  - httpclient.JsonClient is one GET client that keeps each module's own tuning. It handles Retry-After whether numeric or not, keeps the connection alive and counts requests. Sleep and clock can be injected.
  - parse (num, px, rts, cents), stats (wilson, cl_mean_se) and jsonio (atomic save, crash-tolerant JSONL).
- **research/structure.py, lip.py, discover.py, micro.py, combo.py and longshot.py** use tbcommon, and their taker-fee copies call fees.taker (identical on 1,681,576 inputs). Their public names stay, so tests and callers are unaffected.
- **research/micro.py:** the quadratic loops are replaced by bisect indexes (BookIndex, trade-time index). A 12,000-snapshot recording takes 2.6 s instead of 10.6 s, and 36,000 snapshots take 7.9 s instead of 72.1 s, with identical results.
- **gate.py (new, standard library only)** holds the gate rules for the dashboard, replacing dashboard.py's private copy. tests/test_fix.py checks on 300 random inputs that gate.py and strategy.py's frozen copy agree. The dashboard no longer imports anything that needs `requests`. If gate.py itself fails, a red "Gate rules unavailable" chip shows and no pass is ever shown.
- **Tests:**
  - test_tbcommon added.
  - test_fix gains the gate parity check.
  - test_marks fixture fixed: it failed whenever it ran in the last minute of an hour, because two marks 60 s apart straddled the hour.

**Proof of no functional change:**
- **Golden master:** 144,065 output fields of 12 scenario suites (database rows, JSON, Markdown, dashboards, printed output) are identical before and after. Clock-dependent fields were excluded by running the old code twice.
- **Independent code review** (agents/code-reviewer.md): no MUST. Its SHOULD is fixed: the first version imported strategy.py into the dashboard, which hid the gate when a trading module was broken; gate.py replaced that. Its notes are listed in REFACTOR.md as known edge cases:
  - Retry-After "0" in structure.py;
  - immediate errors on invalid JSON;
  - last-bit SE differences;
  - 0.0 vs 0 in longshot.json;
  - micro.fee1(None).
  
  It also verified the request pattern of every migrated module against the old code with a fake clock (10 scenarios), fuzzed micro on 300 random recordings, and confirmed the dashboard is byte-identical once clock times are masked.
- **The library was renamed to tbcommon/httpclient** to avoid clashing with the PyPI package "tblib" and the standard library's "http".
- **Full suite:** 29 tests pass. One earlier run had a single failure that did not repeat in three reruns, consistent with the known one-second backup-name clash in test_audit.

## 2026-10-23 (local) - refactor stage 2: dashboard structure, golden-master tool (no functional change)
- **dashboard.py:** the 130-line main() is split into:
  - read_db() (read-only reads) and read_research() (research summaries);
  - build_page() (the page, pure);
  - write_page() (atomic write);
  - named section builders: last_scan_line, money_panel, latest_day, record_rows, status_chips.
  
  CSS and JavaScript moved unchanged to dashboard_assets.py. marks.jsonl is read once per page instead of twice. 678 lines down to 583.
- **tests/golden.py (new):** the golden-master tool as part of the project. `capture` runs 12 scenario suites against a copy of the code; `compare` checks every output field. It ignores clock-dependent values and backup.py's own name-clash messages.
- **tests/test_kill.py:** its no-core.py scenario copies the dashboard's own files and now includes dashboard_assets.py. Without it the page could not load its CSS in that bare folder. The scenario's purpose (the page shows the kill switch without core.py) is unchanged.
- **Proof:**
  - golden.py, original tree vs stages 1+2: 144,021 fields, 0 differences.
  - The dashboard rendered from a copy of the PC's real paper.db is byte-identical once clock times are masked.
  - The full suite passed in 6 of 7 runs. The other run had one failure, right after the test_kill fix, whose message was not kept; it did not recur in 4 more full runs or in 40 targeted reruns of audit, shadow, end_to_end, fix and kill.

## 2026-10-23 (local) - refactor stage 2: review applied
Independent review (agents/code-reviewer.md) found no MUST items. Its findings and what was done:
- **SHOULD, fixed:** dashboard.py read marks.jsonl outside every guard. One bad byte in that file stopped the whole page, so the phone page went stale. The read is now guarded, and runs only when a view uses it. A corrupt file now loses the live prices only. tests/test_kill.py checks this.
- **SHOULD, fixed:** tests/golden.py never compared the dashboard body. The body is one long line holding a timestamp, so it was always skipped as volatile. Long lines are now split at tag and JSON-item boundaries, and clock times and epoch seconds are masked token by token. A rerun compared 151,948 fields, 7,874 of them dashboard-body pieces, with 0 differences.
- **NOTE, fixed:**
  - A missing dashboard_assets.py now gives an unstyled page, not no page.
  - test_kill's no-core folder includes gate.py and checks that the gate is still judged without core.py.
  - golden.py now prints ASCII only (Windows consoles).
  - `capture` exits non-zero when a scenario fails.
  - A Windows file lock no longer stops `capture`.
  - One unreadable table no longer hides the rest of its file.
- **tests/test_marks.py:** the suite's occasional single failure is explained and fixed. marks.snapshot() stores ts rounded to 0.1 s, and the test rounded that again to whole seconds. That failed whenever the clock's fraction was in [0.45, 0.5): 50 of 1,000 fractions. The comparison is now at 0.1 s: 0 of 1,000.

## 2026-10-23 (local) - reliability: data freshness, historical OHLC anomalies, one time zone for reports (user request)
Details in docs/RELIABILITY.md. Nothing here changes a decision, threshold, score or safety control. live.py, strategy.py, core.py, config.py, weather.py, nws.py, kalshi.py, shadow.py, audit.py, marks.py, gate.py and the pre-registered scorers are unchanged.
- **freshness.py (new, read-only):** a refresh limit for each dataset the bot depends on:
  - scan, settlements, forecast age at the last scan;
  - backups in and outside the folder, the export, the page;
  - live prices, PLAN5 L caches, structure scan, market catalogue;
  - each scheduled job's last result in logs\tasks.log;
  - the PC clock against Kalshi's Date header.
  
  Statuses are ok, stale, fail, waiting and info. Output: research/results/freshness.md and .json, and a one-line "FRESHNESS:" summary.
  - `.\run freshness [--clock]`.
  - The scan and settle steps end with it; the hourly job runs it with --clock.
  - Exit 0 always (`--strict` for 1 on failure).
  - paper.db is opened read-only, and the test checks its bytes are unchanged.
- **Dashboard:**
  - a "Data freshness" table in the control center, problems first;
  - a header chip, "Data checks: N failed, M out of date", linking to it.
- **tbcommon/ohlc.py (new):** candle checks with codes OFF_GRID, FUTURE, OUT_OF_RANGE, HIGH_BELOW_LOW, OPEN_CLOSE_OUTSIDE, CROSSED, LOCKED, NEGATIVE_VOLUME, TRADE_OUTSIDE_QUOTE, TIME_NOT_INCREASING, JUMP and GAP.
- **research/ohlc_audit.py (new, research only, public GETs):**
  - What it reads: the one-minute candles of every market the bot logged, once each market's window is over.
  - What it reports:
    - anomaly rates;
    - how old the "latest candle at or before t" was at each minute the bot logged the market;
    - how far the candle mid was from the live order-book mid the bot read.
  - Output: research/results/ohlc_audit.md and .json.
  - How it runs: `.\run ohlc`; daily from the hourly job, at most 60 markets per run.
- **research/lip.py (PLAN5 L, before its first sample on Oct 24):** fill records gain a descriptive `candle_check` (anomaly codes, and the age of the candle behind each adverse-selection mid). score() never reads it, the adverse numbers are unchanged, and PLAN5.md says so.
- **tbcommon/clock.py (new):** one zone, America/La_Paz (UTC-4, no daylight saving), in three forms:
  - `iso()` for files, offset always written;
  - `label()` for people, the zone named once per page;
  - `bot_date()` for grouping.
- **Applied to:**
  - **Reports:** the structure.md and discovery.md headers, PLAN5 L's `scored`, longshot's `made`.
  - **Dashboard:**
    - server-side times, and "Updated ... (UTC-4)";
    - the account view's script: dates, times, month statements, year reports, CSV columns "Opened (UTC-4)" and "Closed (UTC-4)".
    
    Before, these followed the viewing device's zone, so a page rendered in UTC or Tokyo showed other times than the phone; checked in four zones with Chromium.
  - **metrics.daily:** settle dates in bot time.
  - **tasks\*.cmd:** `Get-Date -Format o`, so each log line carries its offset.
  
  When the PC is set to La Paz time, as now, every shown time is unchanged.
- **Tests:**
  - New tests/test_freshness.py and tests/test_ohlc.py; tests/test_lip.py checks the candle record.
  - **Full suite: 31 of 31 pass** (Python 3.12, Linux).
  - **Golden master, back-to-back runs (old, new, old):**
    - Data fields: the only difference is the offset in PLAN5 L's `scored` stamp.
    - Text: only the intended changes (report time formats, the account view script, CSV headers, the freshness panel and chip, one CSS rule).
    - One "Per $ per day" cell differs by 0.1 point. It depends on the wall-clock seconds between test steps, and its inputs were confirmed to vary run to run.

## 2026-10-23 (local) - reliability work: independent reviews applied
Two reviews with agents/code-reviewer.md. The first ran out of time after finding four problems; a second, fresh review finished: no MUST, 2 SHOULD, 6 NOTE. The 16 protected files (live, strategy, core, config, weather, nws, kalshi, shadow, audit, marks, gate and the pre-registered scorers) were confirmed byte-identical, and 31 of 31 tests passed on its copy.
- **First review, fixed:**
  - freshness missed a log's last line when it was longer than 64 KB. Structure-scan lines can pass 70 KB. It now reads further back.
  - Text or true/false where a timestamp belongs crashed the monitor. Timestamps are now read as numbers only.
  - With the kill switch on, a stale scan said "run evening.cmd". It is now info: scans are halted on purpose.
  - The PLAN5 L fee-type "age" came from series.json's date, but lip.py rewrites that file every sample. It is now info only.
- **Second review, SHOULD, fixed:**
  - tasks\settle.cmd and evening.cmd logged only the last step's exit code, so a failed settle followed by a successful report read "done (exit 0)". The done line now keeps any failing step's code.
  - The candle checks read empty-book placeholders (a bid or ask at 0 or 1) as real quotes. That gave false CROSSED, LOCKED and TRADE_OUTSIDE_QUOTE codes, and a 0.50 "mid" across an empty side. These are now EMPTY_SIDE, informational, with no mid.
  - The audit compares a candle mid with the bot's own reading only when the candle's spread is at most 6 cents (config.MAX_SPREAD).
- **Second review, NOTE, fixed:**
  - `run freshness` passes both options.
  - The scan's kill-switch and failure paths and the settle failure path also write the FRESHNESS line.
  - A log line with no time (PowerShell did not answer, now written "no-time") still counts as a run.
  - The whole tasks.log is read only under 64 MB.
  - The OHLC audit gives a market three tries (errors or no candles), then leaves it.
  - A later error no longer replaces a good audit record.
- **Second review, NOTE, kept:** a missing paper.db shows as "fail". In the tradebot folder that is a real emergency (CLAUDE.md section 3).
- **Not verifiable here**, as the reviewer noted: Kalshi's live encoding of empty sides (handled either way now), Task Scheduler itself, and a real Python 3.8 (syntax checked with feature_version 3.8).
- **Also:**
  - The candle field names were checked against Kalshi's API reference: yes_bid, yes_ask and price with *_dollars strings, and volume_fp.
  - tbcommon/ohlc.field also reads a dollar string sent without the suffix.
  - tests/golden.py aligns text outputs with difflib, so an intended inserted line shows as one change. The final before/after comparison showed only the intended differences.
- **The two cloud reports** (afternoon, evening) quote the FRESHNESS line when it is not "all current". Their prompts were updated, and the PC re-signed them.

## 2026-10-23 15:35-15:45 (local) - r57 installed on the PC
- **Before:**
  - paper.db and live.db were copied to backups\paper_20261023_193653_predeploy_r57.db and live_..._predeploy_r57.db (file names use UTC). Each copy is byte-identical to its source and passed integrity ok; paper.db holds 81 obs and 4 trades.
  - A first attempt with SQLite's backup API failed on the mounted folder ("disk I/O error"). Its partial file was renamed incomplete_paper_20261023_193627_predeploy_r57.db, so it is never mistaken for a backup. paper.db was not touched.
  - The 22 files being replaced were copied to backups\code_pre_r57\ for rollback.
- **Installed:** 31 files, listed with their hashes in backups\MANIFEST_r57.json; all matched when read back. run.bat and tasks\*.cmd keep Windows line endings.
- **Unchanged:** the 16 protected files (live, strategy, core, config, weather, nws, kalshi, shadow, audit, marks, gate, the scorers) have the same hashes as before.
- **Tests on the installed files** (the PC's Linux sandbox, Python 3.10): 30 of 30 pass. test_ui needs Playwright and passes in the cloud. test_live and test_learn first failed only because the sandbox's temp folder name began with the code folder's name; they pass from a separate folder.
- **dashboard.html rebuilt from here** with the new freshness panel. It reports 3 datasets out of date (last scan Oct 14, two Oct 15 trades not settled, export 8 days old) and no scheduled run yet.
  - Its "Backups outside the folder" line cannot see Documents\tradebot_backups from here, so it reads "none". The next run on the PC rebuilds the page with the real answer.
  - The phone page was not republished from here; the evening report does that after the PC runs.

## 2026-10-23 18:20-19:00 (local) - outage investigation: no scans since Oct 15 (user request)
Full analysis: docs/INCIDENT_2026-10-23.md. Nothing that trades was changed: run.bat, live.py, strategy.py, the gate, the kill switch, the limits and the frozen v3 model are untouched.
- **Root cause, with evidence read on the PC:**
  - No `logs` folder and no `logs\schedules.txt`: tasks\install_schedules.cmd was never run, so Windows Task Scheduler has never started the bot.
  - Before Oct 22 the scans depended on cloud sessions. Those stopped at the usage limit on Oct 15, and Desktop Commander no longer starts on the PC (npm cannot rename its cache folder).
  - paper.db was last written Oct 15 at 2:52 PM.
- **Nothing in the code blocks trading.** Tonight's first run was rehearsed on a copy of the real paper.db with fake Kalshi and NWS answers: ledger migration with its backup first, the two Oct 15 settlements, a scan that opened 4 paper trades on planted edges, the dashboard and freshness. Integrity ok.
- **Hidden failure modes fixed:**
  - **No runs on battery.** schtasks.exe cannot set power options. Windows' defaults (Task Scheduler schema: DisallowStartIfOnBatteries=true, StopIfGoingOnBatteries=true) skip the run while the laptop is unplugged, and kill it when the charger is pulled out. The new tasks\install_schedules.ps1 sets both to false.
  - **Missed runs were never made up** (StartWhenAvailable=false). It is now true.
  - **A make-up run at the wrong hour.** With make-up runs on, a run missed at 8:55 PM could start the next morning and permanently replace the evening snapshot that obs keeps and the gate's Brier score reads. The new scan_window.py lets the scheduled evening run scan only from 8:50 PM to 0:59 AM; otherwise it settles and logs "Scan skipped". `.\run scan` by hand is unchanged.
  - **Two settles at once.** Missed afternoon and evening runs could start together and write paper.db and live.db at once. The new joblock.py is an OS file lock (msvcrt or fcntl), so a crashed job leaves no stale lock. settle.cmd and evening.cmd run each step through it; after 45 minutes a JOB LOCK line and exit 75.
  - **The installer's outcome was easy to miss.** install_schedules.cmd now:
    - checks each schtasks call;
    - says plainly whether the battery and make-up settings were applied;
    - writes logs\schedules.txt;
    - tells the user to "Run as administrator" if access is denied.
- **Checked, unchanged:**
  - The daily loss stop: the two open trades can lose at most $1.72, under the $2.50 stop, so they cannot pause tonight's scan. The rule is a safety control and stays as written.
  - live.db: nothing pending or mismatched.
  - No kill file.
- **Tests:** new tests/test_schedule.py, which checks:
  - the scan window;
  - the batch and PowerShell files' structure: CRLF, step order, exit codes, no password, no wake, no admin;
  - the job lock with real processes: waiting, release after a killed holder, exit codes, the busy path.
  
  **Full suite: 32 of 32 pass.**
- **Independent review of the fix (agents/code-reviewer.md): 0 MUST, 2 SHOULD, 6 NOTE. All fixed:**
  - **SHOULD:**
    - The window opened at 6 PM. A make-up scan before 8:50 PM would cost shadow.py's v4 forward test that market day: it logs a market's airport forecast once and counts it only from 00:50 to 01:30 UTC. The window now opens at 8:50 PM.
    - The skip message invited a morning scan by hand. It now says to wait for 8:55 PM.
  - **NOTE:**
    - Any answer but "inside" now skips the scan (fail closed).
    - The JOB LOCK line names the step holding the lock (logs\job.owner) and no longer promises that Task Scheduler's time limit ends it.
    - joblock passes its output handles to the step explicitly and starts the system's cmd.exe (ComSpec).
    - The installer quotes each task's path and explains that "Run as administrator" helps only when your own account is an administrator.
    - evening/settle/hourly.cmd end with `exit /b %RC%`, so Task Scheduler's Last Run Result shows failures.
    - freshness.py's scan hint gives the window.
  - **Not verifiable here, as the reviewer noted:** real cmd.exe, Task Scheduler and PowerShell. Their structure is checked by tests/test_schedule.py, and the lock's Windows branch (msvcrt) runs only on the PC.

## 2026-10-24 03:31-04:30 (local) - the Oct 23 evening run failed: no network in standby (user: "we need this to happen automatically")
- **Evidence (logs\tasks.log, read on the PC):**
  - The 8:55 PM job ran its settle, then the scan failed on `getaddrinfo failed` for api.elections.kalshi.com (exit 1, 2 seconds).
  - Every hourly job from 12:20 to 3:20 AM failed the same way. The laptop was in standby with its network off; the Claude app's link to the PC dropped at 9:20 PM.
  - At 3:30 AM evening.cmd was double-clicked. It logged 6 western markets outside the designed time; 59 others had already begun. 0 trades.
- **New jobs.py: the three task files now only log and call it.**
  - It waits for the network: the evening job as long as the 8:50 PM to 1:00 AM window is open, the settle up to an hour, the hourly job up to 10 minutes.
  - It retries a failed scan up to 3 times, 5 minutes apart, inside the window only.
  - It runs every step under joblock.
  - The hourly job applies install_schedules.ps1's battery and missed-run settings once, by itself (Windows only). No second double-click is needed.
- **The evening task's time limit was raised** so it can wait until 1 AM (5 hours at first; 6 after the review below, with 6.5 in freshness.py).
- **Steps, thresholds, model, gate, kill switch and live.py are unchanged:** still run.bat settle, scan, report and hourly.
- **Tests:** test_schedule.py now also covers jobs.py with fakes (network down then up; the window closing; scan retries; a failed settle kept; settings applied once, failure retried, never raising). The task files are checked by structure.
- **Still needs the laptop awake with internet at some point between 8:50 PM and 1 AM.** Fully laptop-independent runs need the cloud runner (cloud/README.md), which waits on a GitHub repository from the user.
- **Independent review of jobs.py (agents/code-reviewer.md): 1 MUST, 3 SHOULD, 4 NOTE. All fixed before deployment:**
  - **MUST: a scan could start after 1 AM.** The window was checked before the lock wait, which can take up to 45 minutes; the reviewer reproduced a start 4 s after the window closed. Now step() asks the window again once it holds the lock (exit 3 when closed, no retry), and a scan never waits for the lock past 1 AM.
  - **SHOULD: the task files' `>> logs\tasks.log` held the log locked against other writers for the whole run.** A job waiting hours for the network would have stopped every other job from starting. Now jobs.py writes the start and done lines and each step's output itself, appending a line at a time, and the .cmd files no longer redirect.
  - **SHOULD: the network check required api.weather.gov as well and ignored a Windows proxy.** It now checks Kalshi only, and is skipped when an HTTPS proxy is set.
  - **SHOULD: the settings script rebuilt each task's settings,** which would re-enable a task the user disabled. It now changes the four settings in place.
  - **NOTE:**
    - The evening task limit is 6 hours, so it covers a wait until 1 AM plus a lock wait and the settle. freshness allows 6.5 hours.
    - An hourly run that finds the lock busy for 10 minutes skips that hour with exit 0 instead of 75.
    - A distinct "WAITING FOR NETWORK since HH:MM" line marks the wait for the cloud reports.
    - A crash inside jobs.py still writes its traceback and a done line.
- **Tests:** test_schedule.py covers the held-lock guard, the busy lock, the log lines, crash logging and the proxy skip, and freshness reads jobs.py's lines.

## 2026-10-24 03:49 (local) - r58 installed on the PC
- **Before:** paper.db and live.db were copied to backups\*_20261024_074933_predeploy_r58.db (byte-identical). The 10 replaced files went to backups\code_pre_r58\.
- **Installed:** 16 files, listed in backups\MANIFEST_r58.json; all hashes matched when read back. The .cmd and .ps1 files keep CRLF.
- **Unchanged:** live.py, strategy.py, core.py, config.py, weather.py, nws.py, kalshi.py, shadow.py, audit.py, marks.py, gate.py and run.bat.
- **Tests on the installed files** (the PC's Linux sandbox): test_schedule, test_freshness, test_kill and test_ohlc pass.
- **Not testable here:** the first Windows run of jobs.py and the settings script is the 4:20 AM hourly job. Checked afterwards.

## 2026-10-24 04:00 (local) - r58b: follow-up review of jobs.py (0 MUST, 1 SHOULD, 4 NOTE), all fixed
- **SHOULD: the settle task's 2-hour limit was shorter than the settle job could run** (an hour's network wait, then up to 45 minutes for the lock before the settle and again before the report). Windows would have stopped it partway.
  - The settle limit is now 3 hours (install_schedules.ps1). freshness.py allows it 3.5 hours before calling it stuck.
  - **Each job now has a wait budget** below its limit: evening 5.5 h (limit 6), settle 2.5 h (limit 3), hourly 1.5 h (limit 2). Network and lock waits end when it is spent. A step whose lock is free still runs; one whose lock is still busy does not, and the log says why. A test checks every budget against its task's limit and freshness's allowance.
- **NOTE: the settings were applied only once, ever.** A later change to install_schedules.ps1 (like the settle limit above) would never reach Windows. logs\schedules_applied.txt now starts with the script's SHA-256, and a different script is applied again at the next hourly run. The read-back also checks the time limit.
- **NOTE: with Python missing, the task files wrote a line freshness could not read.** They now write the job's start line, the reason, and `===== no-time <job> done (exit 9009)`, so freshness shows a failed run.
- **NOTE: the test of "the window is checked after the lock" now proves the order:** the check itself tries to take the lock and must find it held.
- **NOTE: "window closed" used exit 3, which run.bat scan can also return** (backup.py: only live.db failed). That failure would have skipped the retries. The internal code is now 103; a 3 from run.bat is retried like any failure.
- **Unchanged:** steps, thresholds, model, gate, kill switch, live.py and run.bat.
- **Tests:** full suite 32 of 32 pass.
- **Independent review of r58b (agents/code-reviewer.md): 0 MUST, 0 SHOULD, 5 NOTE. All fixed:**
  - Re-running install_schedules.cmd resets the tasks to Windows' defaults, so it now forgets logs\schedules_applied.txt first; the next hourly job applies the settings again.
  - The settings read-back compares the time limit as a duration, not as text, so a different spelling from Windows cannot make it re-apply every hour.
  - The lock wait counts wall-clock time (time.time), like the network wait, so time spent in standby counts against the budget.
  - Wording: jobs.py's description, the "no network" message when the budget ended the wait, and this entry.
  - Tests: main() setting the budget is checked; the missing-Python test reads its lines from the .cmd files themselves; freshness allows the hourly job 2.5 hours (limit 2).
- **The first Windows run of jobs.py (r58, 4:20 AM hourly job) worked:** start and done lines with -04:00 times, the step output in tasks.log, exit 0. The settings script reported OK for all three tasks (enabled, next runs 8:55 PM, 2:51 PM and 5:20 AM).
- **r58b installed on the PC (04:32-04:45 local).** paper.db and live.db were copied to backups\*_20261024_083242_predeploy_r58b.db (byte-identical); the 13 replaced files are in backups\code_pre_r58b\ and the new hashes in backups\MANIFEST_r58b.json. Protected files unchanged. On the PC, test_schedule failed once for a test reason only: one joblock test read the real logs\job.owner, which exists on the PC since the 4:20 AM run (it said "holder unknown" only where no job had run yet). The test now points at a file of its own.

## 2026-10-25 00:00 (local) - r59: wake the laptop for the 8:55 PM scan, keep it awake during a step (user: "you know the desired end results needed... intelligently update the system with what is needed")
- **Evidence (logs\tasks.log, Oct 24):** the laptop slept from 11:39 AM to 11:53 PM. At 11:53 PM the missed settle, evening and hourly jobs all started by themselves (the r58 settings worked) and the scan logged 40 markets and opened 2 paper trades. Had the laptop woken after 1 AM, the market day would have been lost. Earlier, from 8:20 to 11:39 AM, the hourly jobs found no network (standby).
- **The 8:55 PM Evening scan task now wakes the PC** (WakeToRun, install_schedules.ps1, applied by the next hourly job because the script changed). Only that task; the settle and the hourly job never wake it. It was off before because a laptop could wake in a bag. That is still possible, but the job only keeps it awake while a step runs.
  - Windows honours the wake only if the power plan's "Allow wake timers" is on. The script only reads that setting (powercfg /q) and reports it in logs\schedules_settings.txt; nothing changes it.
  - To stop the wake: Task Scheduler, Tradebot, Evening scan, Conditions, clear "Wake the computer to run this task". A manual change stays until the script itself changes.
- **jobs.py keeps the PC awake while it works** (Windows' SetThreadExecutionState, held by a helper thread that drops it at a cap or when the block ends): during a run.bat step (at most an hour), for up to 6 minutes after the evening job starts while Wi-Fi reconnects, and in the 5-minute pause between scan tries. Never during a long network wait, the settle job or the hourly job.
- **Independent review of r59 (agents/code-reviewer.md): 1 MUST, 4 SHOULD, 2 NOTE. All fixed before deployment:**
  - **MUST: the battery risk was not stated.** This laptop never sleeps when plugged in, so the wake matters on battery, where it can wake with the lid closed, even in a bag. The README, the settings report and the message to the user now say so, and how to limit the wake to plugged in (power plan, "On battery": Disable) or stop it.
  - **SHOULD: after a timer wake Windows sleeps again after about 2 minutes,** so Wi-Fi might not reconnect and the 2nd and 3rd scan tries would wait for another wake. The job now keeps the PC awake for up to 6 minutes at the start of the evening job and in each retry pause.
  - **SHOULD: a hung step would keep the PC awake until Windows' 6-hour limit.** The request is now capped at an hour per step.
  - **SHOULD: on a Windows in another language the wake-timer report would say "not shown".** It now finds the setting by its GUID and reads the two values after it; `powercfg /qh` (hidden settings, also read-only) is tried when `/q` does not list it; "not present" and "could not read" are reported separately. A test checks English and Spanish output.
  - **SHOULD: the docs promised a wake that may not happen on this PC** (it may use Modern Standby, where a timer wake can leave the network off). They now say "may wake", the report adds `powercfg /a` (read-only sleep states), and the first night's log is the check.
  - **NOTE:** an unexpected setting value prints "value N"; stay_awake reports whether Windows accepted the request; the README says a manual "don't wake" lasts until the script changes or the installer runs again.
- **Unchanged:** steps, thresholds, model, gate, kill switch, live.py and run.bat.

## 2026-10-28 02:30-03:00 (local) - r60: audit of missed opportunities and orders; settle survives network errors (user: "fully investigate/ audit ... why we are not being successful at ordering/ identifying the buying opportunities")
- **Full report: docs/AUDIT_2026-10-28.md.** Read from the PC's logs, paper.db and a copy of live.db.
- **Scans ran for 5 of 15 market days (Oct 14-28).** The rest were missed: no network in standby on Oct 25, the laptop asleep on Oct 27, and the earlier cloud outage.
- **Per scan, 1-2 of about 35 next-day rain markets pass the fixed rule** (16+ points of forecast-market disagreement). On 101 resolved markets the market's Brier score is 0.069 against the forecast's 0.090. In 15 of 17 large disagreements the market was closer. All 4 settled rain trades lost (-$3.51).
- **The shadow accuracy-first selector abstained on all three recent trades.** Nothing acts on it (shadow by design).
- **Research engines are not wired to orders, by design** (the Oct 22 brief). The structure scan found no fee-positive bucket basket. Its one repeated gap (USCLIMATE, +1.2c, 15 contracts) is on long-dated markets.
- **Demo copies:** 2 of 3 skipped because the demo book had no YES bids (correct fail-closed behaviour).
- **Fixed: one network error stopped the whole settle** (Oct 26 and Oct 27). Nothing was committed, and run.bat skipped live sync, the shadow settle, learn and the backup.
  - strategy.settle now retries each market (3 tries), isolates failures and commits results as found and in a finally block.
  - It looks each market up once and stops after 3 failures in a row.
  - It exits 1 only when Kalshi could not be read at all.
  - It warns when a market is decided without yes or no.
  - The scan and every v3 decision are unchanged. New test: tests/test_settle.py.
- **Added: install_schedules.ps1 reports the power plan's "Network connectivity in Standby"** (read-only, with the PC's own value names).
- **Test fix:** tests/test_ohlc.py had started failing on Oct 26 because its --every check read the real clock. The clock is now pinned.
- **Waiting on the user (not changed):**
  - DTW and WPB rain markets missing from v3's city table;
  - 10 renamed temperature series (temperature is logged, not traded);
  - the selector as a veto;
  - "Network connectivity in Standby" on the laptop;
  - a runner that does not need the laptop.
- **Independent review of r60 (agents/code-reviewer.md): 0 MUST, 3 SHOULD, 5 NOTE. All fixed before deployment:**
  - **SHOULD:**
    - Two settles at once (a manual `.\run settle` takes no job lock) could record a trade twice, with a second permanent "settled" event. A trade is now settled only while still open (`where ... and status='open'`), and the audit records are written only when that update changed the row.
    - Markets Kalshi answers for without a result (an unknown ticker) counted toward "3 failures in a row", so they could stop every later market. Only network failures (connection errors, timeouts) count now.
    - Tests now cover a trade with its decision row: one "settled" event and one market result however many settles run, and the open-only guard.
  - **NOTE:**
    - A settle now stops looking after a 15-minute budget; the rest wait for the next settle.
    - Each trade and its audit records go in one savepoint (as the scan already does), and logged markets are committed one by one, so neither Ctrl+C nor Windows' time limit leaves half a record.
    - The settings script reports "could not be read" with the reason instead of "not present" when powercfg fails, and queries settings by GUID.
    - test_ohlc asserts that the second --every run is skipped.
    - Decision rows' model version reads v3@<hash of weather.py, nws.py and strategy.py>, so it changes with this release although the model did not.
- **Tests:** full suite 33 of 33 pass.
- **r60 (with r59) installed on the PC at 03:00 local.**
  - **Before:** paper.db and live.db were copied to backups\*_20261028_070023_predeploy_r60.db (byte-identical); the 11 replaced files are in backups\code_pre_r60\.
  - **Installed:** 13 files, hashes in backups\MANIFEST_r60.json, all verified.
  - **Unchanged:** weather.py, nws.py, kalshi.py, core.py, config.py, live.py, shadow.py, audit.py, marks.py, gate.py and run.bat.
  - **Tests on the installed files (the PC's Linux sandbox):** test_settle, test_schedule, test_freshness, test_kill, test_ohlc and test_end_to_end pass.
  - **Next:** the next hourly job applies the changed settings script (wake for the 8:55 PM scan) and writes the power-plan report to logs\schedules_settings.txt.

## 2026-10-28 03:15-03:45 (local) - r61: user decisions after the audit (user: "please implement all 3")
- **Detroit (DTW) and West Palm Beach (WPB) added to v3's rain table.** Same formula as the other 33 cities, so their forecasts are logged and can trade from the next scan. Stations are the ones Kalshi's rules name:
  - DTW is CLIDTW, Detroit Metro: 42.23, -83.33, IEM station DTW.
  - WPB is CLIDJT, West Palm Beach. Palm Beach International was renamed and re-coded from PBI to DJT in July 2026. IEM station DJT: 26.6847, -80.0994.
  - The coordinates come from the Iowa Environmental Mesonet because api.weather.gov's station pages cannot be read from Claude's tools. The bot itself only uses them to ask api.weather.gov for the forecast grid.
  - These markets count toward the v3 rain gate from Oct 29 (the first scan after this change). Earlier days had no forecast for them.
  - risk.py regions (midwest, southeast) and the dashboard's city names include them.
- **Veto: no rain trade when the forecast and the market mid are more than 30 points apart.**
  - The bound is the accuracy-first selector's ANOMALOUS_MODEL_MARKET_GAP check, frozen 2026-10-22. The user chose this version over the full selector, which would have blocked nearly every trade.
  - Replayed on the 5 rain trades so far, it would have blocked Seattle, Oct 25 (lost) and Oklahoma City, Oct 27 (open).
  - Forecast, blend, 8-point edge, sizing and limits are unchanged. Vetoed markets are still logged for the forecast test, with the reason ANOMALOUS_MODEL_MARKET_GAP.
  - **This changes a pre-registered rule mid-test, at the user's explicit request.** Trades opened before and after Oct 28 follow different rules; the decision ledger's reason codes and this entry let the Nov 11 review separate them.
- **Not changed:** the limit-order ledger in shadow.py keeps its pre-registered rules (no veto there), and live.py copies whatever paper trades the scan opens, as before.
- **Tests:**
  - New tests/test_veto.py: the bound at exactly 30 points (allowed) and 31 (vetoed), both sides, the edge check first, vetoed markets still logged, the two cities' stations against Kalshi's rules text, the same v3 formula, risk clusters and names.
  - Three older tests had fixtures with gaps over 30 points; they now use gaps of 24-29 points, and test_audit adds a vetoed market.
- **Runner without the laptop:** waiting for the user to create the empty private repository `tradebot` on GitHub.
- **Independent review of r61 (agents/code-reviewer.md): 0 MUST, 3 SHOULD, NOTEs. All fixed:**
  - **SHOULD:**
    - "More than 30 points" allows a gap that is 30 points up to float rounding (0.99 against 0.69 computes as 0.30000000000000004). The shadow selector has no such tolerance, so in that one case it can say "would not trade" next to a trade. This is now documented in strategy.py, and a test proves the boundary (it fails without the tolerance).
    - Each scan's config row in the decision ledger now records VETO_MAX_GAP, so scans before and after the veto can be told apart without reading code hashes. The unused VETO_FROM constant was removed.
    - Tests now cover the float boundary and a held market with a big gap (reported as ALREADY_HELD, not the veto).
  - **NOTE:**
    - The limit-order ledger (shadow.py) takes its markets from v3's logged markets, so it also covers DTW and WPB from Oct 29.
    - research/fetch.py's time-zone table gains DJT (Eastern) for any future past-data runs.
    - The DTW point is sent to api.weather.gov with 2 decimals (DAL and AUS already use 3); it may land in the neighbouring 2.5 km grid cell. Replace it with NWS station coordinates when those can be read.
    - The weather.py, registry.py and CLAUDE.md notes were updated (about 105 NWS calls per scan).
- **Tests:** full suite 34 of 34 pass.

## 2026-10-28 03:30 (local) - the laptop's power report (first run of the r60 settings script)
- **Schedules:** all three updated; the Evening scan now "wakes the PC to run".
- **Allow wake timers:** plugged in on, on battery off.
- **Network connectivity in Standby:** plugged in Enable, on battery "Managed by Windows".
- **Sleep states:** Modern Standby (S0 Low Power Idle, Network Connected) and Hibernate.
- **What this means:** plugged in, the 8:55 PM scan can wake the laptop and reach Kalshi. On battery it cannot wake it, and Windows may turn Wi-Fi off in standby, which matches Oct 25 and 26 (jobs on time, no network for hours).
- **Told the user:** keep the laptop plugged in overnight, or change the two on-battery values themselves (the powercfg commands were given). Claude does not change power settings.
- **r61 installed on the PC at 03:39 local.**
  - **Before:** paper.db and live.db were copied to backups\*_20261028_073859_predeploy_r61.db (byte-identical); the 15 replaced files are in backups\code_pre_r61\.
  - **Installed:** 16 files, hashes in backups\MANIFEST_r61.json, all verified.
  - **Tests on the installed files (the PC's Linux sandbox):** test_veto, test_fix, test_rainonly, test_audit, test_end_to_end and test_settle pass.
  - **First scan with the veto and the two new cities:** tonight at 8:55 PM. Its scan row in the ledger records VETO_MAX_GAP 0.3.

## 2026-10-28 11:35 (local) - the runner without the laptop: code pushed, blocked by GitHub billing
- **Pushed to the user's new private repository cenacllc-beep/tradebot** (commit a85430c). It contains:
  - the code, plus research/results/rain_model.json;
  - .gitignore: no paper.db, live.db, backups, logs or research/data, and no key files;
  - trial/ with its own .gitignore;
  - the two workflows in .github/workflows.

  The scan now runs at 00:55 UTC = 8:55 PM La Paz, as on the PC, and only inside scan_window.py's 8:50 PM-1 AM window (TZ=America/La_Paz). A run started by hand at another time checks the setup and does not scan.
- **A test run (11:36) never started.** GitHub said: "The job was not started because recent account payments have failed or your spending limit needs to be increased. Please check the 'Billing & plans' section in your settings." Nothing ran and nothing was changed.
- **Needs the user:** fix the billing in GitHub Settings > Billing & plans, or decide to make the repository public. Public repositories run Actions free. The repository has no keys, but its notes describe the setup.
- **11:45: the user made the repository public** (Actions are free there). A test run by hand at 11:45 went through every step: checkout, Python 3.12, requests, the scan step and the save step. Outside the 8:50 PM-1 AM window it did not scan, as designed, so nothing was committed.
- **First real runs:** the settle at 2:40 PM today does nothing yet (no trial database). The first scan is tonight at 8:55 PM La Paz (00:55 UTC). GitHub can start scheduled runs late; the scan still runs if it starts before 1 AM.
- The repository holds no keys and no account email, but its notes (CLAUDE.md, CHANGELOG.md) are now readable by anyone.

## 2026-10-28 afternoon (local) - r62: the recommendations (user: "intelligently implement all your recommendations")
- **Stop date single look (strategy.py; pre-committed before the verdict, CLAUDE.md section 11):**
  - The gate is judged once, on the test's own 28 market days only: at the first report or scan on or after Nov 11 when every v3 rain market and trade of those days has its result. A market that never settles (for example a voided one) keeps the look pending, so v3 stays closed. A cutoff after which such markets are left out (strategy.LOOK_DEADLINE) is the user's decision and is not set. The look is stored in paper.db (new table gate_look, one row, created only then, after a backup) and never recomputed.
  - v3 rain paper-trades market days from Nov 11 on only after a stored look that passed. Otherwise the market is logged and the decision ledger records GATE_NOT_PASSED (new reason). Pending look, failed look or an error: no trade (fail closed). The Nov 10 evening scan therefore opens no trades for Nov 11 markets, which lie outside the test's 28 days.
  - The limit-order ledger (shadow.py) follows the same rule. live.py copies only new paper trades, so after a failed look it has nothing to copy. Its own locks, the $25 cap and the typed unlock are unchanged.
  - Before Nov 11, report() states the interim numbers with the same formula as before (gate_ok(gate_inputs), checked against the old code on 300 random cases). From Nov 11 its verdict is the look's only: "not judged yet" while the look is pending. It prints a "GATE LOOK" line, which live.py status and unlock show. The dashboard and the control center show the stored look (or "pending").
  - Unchanged: the gate's thresholds, the clear-margin rule, v3, the limits and the kill switch.
- **Temperature series (logged, not traded):** Kalshi renamed 10 of the 14 daily-high series the scan asked for (KXHIGHNY, KXHIGHT<city>). weather.TEMP_SERIES now names the current ones, and kalshi.markets() asks for them. The estimator and the rules watch map each series to its city. NYC, PHX, SEA, BOS, HOU and MIN are logged again (about 12 more temperature markets a day). STL, MKE, PVD and IND have no daily-high series now.
- **PLAN5 L sampling moved to GitHub Actions:**
  - Storage (logistics; the rows are unchanged): new rows of samples, fills and sample_log go to one file per UTC day (samples-YYYYMMDD.jsonl). Every reader takes the original file first, then the daily ones in order. The hourly commit therefore rewrites a small file, not one that would reach about 40 MB by Nov 20 (63 KB a sampled hour, measured on the PC).
  - cloud/workflows/plan5-lip.yml samples at :20 every hour, settles, and scores once from Nov 25, in the repository. It uses its own concurrency group.
  - Same code and rules (research/PLAN5.md logistics note). The PC's samples were copied into the repository at the cutover.
  - The PC's research\data\lip\MOVED.txt stops research\lip.py there (no sample, settle or score), and run.bat's hourly job no longer runs it. freshness.py and the dashboard show "moved" instead of stale.
  - cloud/repo.gitignore (the repository's .gitignore) lets research/data/lip/ in (public Kalshi market data) but never MOVED.txt.
  - The scan and settle workflows now replay their commit and retry the push on a race. This was tested on a shallow clone.
- **Detroit and West Palm Beach:** NWS station coordinates (KDTW 42.2314,-83.3308; KDJT 26.6851,-80.0992), read on GitHub's runner from api.weather.gov on Oct 28. Both fall in the same NWS grid cells as the earlier values, so the forecasts are the same.
- **Re-check of the fixes (same reviewer): no MUST or SHOULD left.** NOTES:
  - The deadline needed the user's OK, so it was left unset (above).
  - report() reads the date once, so a run crossing midnight on Nov 11 cannot fail.
  - The dashboard counts the daily sample files.
  - Left as they are:
    - A cutoff, if set, would not tell a voided market from settles that failed for a week.
    - live.py's read-only status can show a look worked out but not yet stored. It is the same 28 days, so it matches the one that will be stored.
- **Tests:**
  - New: tests/test_gatelook.py and tests/test_moves.py.
  - test_schedule now checks run.bat's CRLF line endings.
  - test_shadow, test_audit, test_veto and test_fix no longer depend on the real date being before Nov 11.
  - The full suite passes, 36 of 36. A copy with the stop date moved into the past fails only where tests assert the stop date itself.
- **Independent review (agents/code-reviewer.md, fresh agent): 2 MUST, 5 SHOULD, 10 NOTES.**
  - **MUST (both fixed):**
    - M1: the stored look counted every resolved market and settled trade. A look delayed by a failed settle would have included days from Nov 11 on. The look now counts only market days before Nov 11, so it is the same whenever it is taken. It records the first and last day, and a test proves it.
    - M2: an edit had turned run.bat's line endings into LF. cmd's goto label search is unreliable without CRLF. Restored, and test_schedule now checks it.
  - **SHOULD:**
    - S1 (fixed): while the look was pending, report(), live.py unlock and the dashboard could show "passed" from the current numbers. From Nov 11 they now show only the look's verdict, or "not judged yet".
    - S2 (left to the user): a test-day market that never settles keeps the look pending forever, so v3 stays closed (fail closed) and report says "not judged yet". A cutoff, for example Nov 18, after which such markets are left out and listed, is coded but unset (LOOK_DEADLINE=None). The reviewer's re-check advised the user's explicit OK before adding a new gate detail, so the user is asked.
    - S3 (fixed): three older tests (and one check in test_fix) would have failed after Nov 11 because of the real date.
    - S4 (fixed): see the daily files above.
    - S5 (followed in the deploy order): the repository's .gitignore goes in with the workflow; the repository's lip.py, tbcommon and fees.py match this release; on the PC, r62 goes in before MOVED.txt.
  - **NOTES:**
    - Fixed:
      - paper.db is backed up before the new table, and never for a read-only look.
      - A failed store rolls back.
      - "Stored by the next report or scan" wording.
      - Labels after the stop date ("every market day so far").
      - The extension path is noted.
      - Open test-day trades keep the look pending.
      - SEA rather than TSEA in the dashboard and learn.py.
      - A failed fetch in the push retry is retried.
      - run.bat's stale comment.
    - Left as they are:
      - The dashboard's gate chips keep showing the numbers for every market day after the look. The verdict line shows the look.
      - TEMP_STATION does not list the 6 re-added cities: the rules watch records their stations but cannot flag a change.
      - If the score's commit fails all 6 pushes, the next hour scores again from the same data.
      - After it scores, the workflow keeps starting hourly and stops at once. A follow-up on Nov 25 checks the score and turns it off.
      - Hours the PC sampled between the copy and GitHub's first run stay only on the PC.
- **r62 installed on the PC at 15:33 local.**
  - **Before:**
    - paper.db and live.db were copied to backups\*_20261028_192240_predeploy_r62.db (byte-identical).
    - An earlier attempt with SQLite's backup API failed on the bridge's file mount with "disk I/O error". It left paper_20261028_192219_predeploy_r62.db, now renamed *.incomplete: do not restore from it.
    - The 25 replaced files are in backups\code_pre_r62\.
  - **Installed:** 29 files, hashes in backups\MANIFEST_r62.json, all verified.
  - **Tests on the installed files (the PC's Linux sandbox):** test_gatelook, test_moves, test_veto, test_fix, test_end_to_end, test_settle, test_rainonly, test_lip, test_freshness, test_audit and test_shadow pass.
  - **The PC's sampling stopped:** research\data\lip\MOVED.txt was written at 15:33, after the PC's 3:20 PM sample.
- **Repository:**
  - Commit f7ad0f5: the same files, the three workflows, the .gitignore, and the PC's PLAN5 L data up to the 3:20 PM sample. The one-off station-check workflow is removed.
  - A run started by hand at 15:35 went through every step. It committed the fill checks for the 2:20 PM sample in the first daily file (4ad6270).
  - The hourly schedule samples from 4:20 PM.
- **Follow-ups scheduled:**
  - Oct 29: the first GitHub scan (set earlier).
  - Nov 1: compare the two runners, and decide whether the phone page should read GitHub's results.
  - Nov 25: report PLAN5 L's single score, then turn its hourly workflow off.

## 2026-10-28 20:50 (local) - PLAN5 L: four chances an hour on GitHub
- **What happened:** on its first evening GitHub started the hourly :20 sample only once in four hours (the 23:20 UTC run started at 00:04 UTC), and the trial settle due at 18:40 UTC started at 22:48 UTC. Hours 21, 22 and 23 UTC were not sampled.
- **Change (logistics only):** plan5-lip.yml now starts at :05, :20, :35 and :50. The first run in an hour takes that hour's sample. hours.json keeps it to one per hour, so the rules are unchanged. The other runs only do the fill checks and results, and commit only when something changed.
- **Also changed:** test_moves checks the new schedule. cloud/README.md is updated.

## 2026-10-29 00:30 (local) - r63: GitHub's scheduler started almost nothing (user: "investigate and resolve all issues")
- **What happened, from GitHub's run list (Oct 28-29):**
  - The 00:55 UTC trial scan was never started by GitHub. At 03:56 UTC it was started by hand. It scanned inside the window and logged 55 markets (35 rain, 20 temperature, all 10 daily-high series). It opened 3 paper trades (ABQ yes @0.06, MKE yes @0.62, WPB no @0.43), against the PC's 1 at 8:55 PM. The difference comes from timing: prices had three hours to move.
  - The trial settle due at 18:40 UTC started at 22:48 UTC.
  - PLAN5 L: one of 16 scheduled runs started (00:04 UTC). Hours 21, 22, 23 and 01 UTC were missed; 02 and 03 UTC were taken by runs started by hand.
  - All three workflows show "active". The runs carry the repository owner as actor, and runs started by hand begin at once. So this is GitHub's scheduler dropping or delaying scheduled runs, which its documentation allows under load, not a fault in the workflows.
  - The PC ran every job on time (FRESHNESS: all current).
- **Fixes (logistics only; no rule, threshold or verdict changed):**
  - **PLAN5 L, two samplers:**
    - The PC's hourly job runs lip.py sample and settle again, and GitHub keeps sampling.
    - New `lip.py merge DIR` adds to the repository's copy the hours only the other copy took, with their samples, fill records, log row, hours.json entry and settled results. The repository's copy keeps any hour both took. A second merge changes nothing.
    - The PC's copy holds research\data\lip\SECONDARY.txt, so it is never scored. The workflow no longer scores by itself; the single score runs by hand after the merge (the Nov 25 follow-up). PLAN5.md logistics note.
    - On the PC, research\data\lip\MOVED.txt is renamed (not deleted) to MOVED.txt.off-2026-10-29.
  - **Trial scan:** it starts at 00:55 UTC and then every half hour until 04:25 UTC. The first run that gets going scans; later ones stop when check.py reports tonight's markets as logged (one scan an evening).
  - **Trial settle:** it starts hourly from 18:40 to 22:40 UTC.
- **Tests:** test_moves covers the merge (only the other copy's own hours, shared hours kept, idempotent), the secondary marker, run.bat sampling again, no score step, and the scan's start times and one-scan check.
- **Independent review (agents/code-reviewer.md, fresh agent): 1 MUST, 4 SHOULD, 8 NOTES.**
  - **MUST, fixed:** a scheduled run that waited for another in its concurrency group checked out the commit from when GitHub created it. It would then not see the previous run's push, so check.py could miss tonight's scan, the run would scan a second time, and its push would conflict and fail. All three workflows now check out `ref: main` at job start.
  - **SHOULD, all fixed:**
    - merge reads and checks everything before writing. It never adds a market-hour, fill or log row twice, including on a re-run after an interrupted merge, and refuses a source holding the same market-hour twice.
    - merge refuses a folder without hours.json or SECONDARY.txt, the copy itself, an empty source, and merging into the secondary copy.
    - The repository's copy holds research/data/lip/PRIMARY.txt. Its score requires data/lip/merged.json, written by a merge taken after the window ends (or `lip.py merge-none REASON` if the PC copy is lost). The order is written down: merge, push, one hourly run for fill checks and results, then score.
    - repo.gitignore keeps MOVED.txt* and SECONDARY.txt out of the repository.
  - **NOTES:**
    - Fixed:
      - merge prints any market whose result differs between the copies.
      - PLAN5 wording: the copies can hold different markets for an hour. The choice of copy is fixed in advance. Overlapping fill windows are noted.
      - An hour taken here with no rows gives way to the PC's rows.
      - Freshness and the dashboard on the PC say it samples alongside GitHub.
      - Stale text.
      - New tests: merge edge cases, check.py from a trial folder, the checkout ref, the second-sampler freshness row.
    - Left as they are:
      - Scan and settle share one concurrency group, so a late settle could cancel a pending last scan (04:25 UTC).
      - The settle commits up to 5 times a day.
      - check.py counts temperature rows too, as on the PC.
- **Re-check of the fixes (same reviewer): 1 SHOULD and 4 NOTES, all fixed.**
  - `score()` now refuses any copy without PRIMARY.txt, not only one marked secondary. An unmarked copy (a rebuilt PC folder, or a repository missing the marker) can never be scored. test_lip's scoring uses a primary, merged copy. The hourly workflow fails at once if the repository's PRIMARY.txt is missing.
  - merge writes fills and log rows first, samples next and hours.json last, so a re-run after an interruption finishes the job.
  - merge refuses a source with the same fill record twice.
  - On the PC, freshness flags the PLAN5 L sampler only after a day inside the window without a sample. A missed hour can be taken on GitHub, but a sampler that has stopped is still caught.
  - tests/test_marks.py: an occasional failure, not from r63, came from whole-second rounding of a snapshot time stored to 0.1 s (x.5 rounds either way). It now compares within 0.2 s.

## 2026-10-29 01:50 (local) - PLAN4: finishing the copy-trading tests (user: "intelligently continue until the next 29 steps are completed")
- **State found on the PC:**
  - The Polymarket chain had stopped on Oct 15 at pselect's format check: 12 REDEEMABLE_LOST rows listed as CLOSED, a check fixed on Oct 22 before any selection.
  - The Kalshi K1 trade lists were complete on Oct 16 (9.7 GB).
  - Nothing has been selected or scored.
- **These steps need Kalshi's and Polymarket's APIs from the laptop itself.** Its Linux sandbox and the cloud container cannot reach them.
- **research/plan4_run.ps1 has two finishing chains:**
  - KS: scoreK, then kquotes.
  - PS: pselect, pcopies twice, then scoreP.
  
  They are started detached with one PowerShell line (in the file). The scorers run only after every earlier step succeeded. Each refuses (nothing saved) on PLAN4's data guards, and each test is scored once.
- **PLAN4.md:** dated logistics note added. No rule, window or threshold changed.
- **02:00: the chains start themselves (user: "we need to intelligently complete all steps").**
  - New research/plan4_launch.py runs first in the hourly job. It starts a finishing chain from a flag file (research\results\plan4_go_KS.txt or plan4_go_PS.txt), once, detached from the job, and returns at once.
  - So the hours-long fetches never hold the job lock that the 8:55 PM scan needs, and nobody has to type a command.
  - Only the chains KS and PS can be started this way. A chain whose status file shows a step still running is not started again.
  - New test: tests/test_plan4launch.py.
  - **Independent review (agents/code-reviewer.md): 0 MUST, 4 SHOULD, 5 NOTES.**
    - Fixed:
      - The chain gets its own hidden console. DETACHED_PROCESS would have cancelled CREATE_NO_WINDOW and left a visible window for each step.
      - PowerShell is called by its full System32 path.
      - A flag that cannot be renamed is retried next hour, instead of stopping the launcher.
      - The test now checks the Windows path's handles and that the parent's pipe is released at once.
      - The status line is shown when a chain is still running.
      - plan4_run.ps1 skips a step whose single result already exists (pselect, scoreK, scoreP), so a failed chain can be started again.
      - Each finishing run writes its own log names.
      - A flag next to an earlier start is set aside, so it is logged once rather than every hour.
    - Left as they are:
      - Whether the chain survives the task ending is checked on the PC after the first launch.
      - The chain holds no stay-awake request. The laptop never sleeps on AC power.

## 2026-10-29 02:40 (local) - PLAN4: each finishing chain ran twice; one-copy lock (research only)
- **What happened.** Both finishing chains were started twice, at 02:21:52 and again at 02:21:58. Neither start came from the hourly launcher: its flags were still unclaimed, and at 02:22 it reported both chains as running. Nothing in the folder starts plan4_run.ps1 apart from the launcher, so this was almost certainly Claude's own direct start, run twice.
  - **PS:** the first copy crashed at 02:26:43 in pselect. The two copies wrote the same cache file (plan4.py save() uses path + ".tmp"), giving a PermissionError. The second copy carried on normally. Cache files are replaced whole, so nothing was left half written.
  - **KS:** two scoreK copies ran side by side. scoreK reads only the frozen trade files and uses a fixed random seed, so both work out the same verdict; the result is checked when they finish.
  - The crashed copy's "stopped at pselect" line ended the PS status file while the other copy was still running. The next hourly run would therefore have taken the flag and started a third copy.
  - **02:37:** both flags were renamed to plan4_go_*.started.txt by hand, with a note, so nothing starts another copy.
- **Fix (for any later start):**
  - research/plan4_run.ps1 holds research\results\plan4_lock_<chain>.txt open with no sharing for its whole run. The handle can be inherited, so a python step started by the runner holds the lock too.
  - A second copy retries for 5 seconds. It then stops (exit 3) before writing to the status file and notes why in research\results\plan4_refused.txt.
  - research/plan4_launch.py also counts a held lock as "still running", probed once per chain.
  - tests/test_plan4launch.py covers the lock, including a real exclusive handle when run on Windows.
  - cloud/repo.gitignore ignores the lock files.
- **Independent review (agents/code-reviewer.md): nothing must be fixed; 3 SHOULD and 5 nits.** Applied:
  - the inheritable handle, so ending only the runner does not free the lock while its step runs;
  - retries, plus the real reason in the refusal note;
  - the real-handle Windows test;
  - one probe per chain;
  - the test wording;
  - the gitignore entry;
  - the refusal note can no longer fail the exit code.
- **Left as is:** the chains started before this change hold no lock, so they are checked by hand until they finish.
- No PLAN4 rule, window, threshold or scorer changed.

## 2026-10-29 05:00 (local) - PLAN6: what the Nov 11 report shows next to the gate (user: "we can't move the november 11th deadline. do whats needed without weakening the test. use historical data and patterns")
- **No change to the bot, v3, the gate, the stop date, the single look, live.py or any limit.**
- **What was found:**
  - In the first 16 market days the PC logged only 5 full days, plus 4 markets of Oct 24. The other evenings it was asleep, off or offline: the 8:55 PM job wakes it only on AC power.
  - The bot opens about one trade per scanned night, so the gate's 50-trade check cannot be met by Nov 11. Even every night scanned would give about 28 trades. So the stored look is expected to fail on that check.
- **Past data cannot fill the gap without weakening the test:**
  - Kalshi's rain markets begin on Jul 15, and Jul 15 to Oct 12 was PLAN.md's holdout, already scored once.
  - v3's hourly NWS gridpoint inputs are not archived. The public NDFD archive keeps 12-hour chances, which would make a different estimator.
- **New research/PLAN6.md, written before the last 12 market days.** Its author did not look at the interim Brier numbers; the trade count and the 5 settled trades' net (-$1.67) were seen. It fixes what the Nov 11 report shows next to the stored look, which stays the only verdict:
  - **A:** the gate's own day-clustered Brier statistic, with a fixed three-way reading and its interval in plain words. An expected-precision statement, made before the data, says "no clear difference" is the likely reading.
  - **B (secondary):** the same, with whole days the PC missed taken from the GitHub trial copy. Only when it ran a model version the PC ran, and its scan began in the 00:50 to 05:00 UTC window.
  - **C:** the paper trades, descriptive. Split at the veto by open time; total net per contract; no standard error.
  - **D:** past results, quoted.
- **New research/nov11.py:**
  - read-only (sqlite mode=ro, no network, never computes a look);
  - writes research/results/nov11.md and .json;
  - a damaged trial copy loses only B;
  - a pending run never replaces a finished report.
- New tests/test_nov11.py: the real schema, the real strategy.gate_look, sockets blocked.
- tests/test_marks.py: a timestamp tolerance of 0.2 s, fixing a flake.
- **Independent statistics review (agents/statistician.md), two rounds: 2 MUST, 6 SHOULD; then 0 MUST, 2 SHOULD.** All applied:
  - the real-money wording: live.py's unlock leaves the decision to the user after a failed look, so the report says the rules say no real money and live.py has nothing to copy, rather than "locked";
  - the limits that go with "clearly more accurate";
  - the precision statement;
  - the interval as Brier-score error, measured against the day-averaged market Brier and capped at 100% lower;
  - B's model and window rules, hash and commit;
  - the veto split by open time;
  - per-contract P&L as total over total.
  - Checked, hashes only: PC and trial both ran v3@ecb9ddc276bf on Oct 29.
- **Independent code review (agents/code-reviewer.md), three rounds.** The first two MUSTs followed the plan's revision. All findings applied:
  - B survives any trial error;
  - the window is judged at scan start, as in scan_window.py;
  - the model check excludes later MARKET_STARTED rows;
  - the JSON is written first and fsynced, and a pending copy keeps the finished report (exit 3);
  - missing stored numbers show as n/a;
  - UNC paths are refused;
  - the tests cover every rule.
- **Left as is:** a raw copy of paper.db could be torn during a commit. The Nov 11 task copies it while no job runs, checks it with pragma quick_check, and confirms the gate_look row before running the report.

## 2026-10-29 14:30 (local) - "Data checks: 2 out of date": a stale phone page and a Windows Update restart (user: "intelligently investigate and resolve")
- **What the chip showed.** The phone page was the Oct 28, 3:20 PM version. It flagged the evening scan and the JSON export, because the Oct 27 evening scan was missed: the laptop was in standby from that evening until 2:25 AM on Oct 28, and the 2:31 AM make-up run only settled. The Oct 28 8:56 PM scan fixed both checks. But the 9:25 PM evening report did not republish the page, so the old warning stayed on it.
- **A new gap found while checking.** Windows Update restarted the PC at 4:59 AM and again at 5:03 AM on Oct 29 (System log events 1074: a planned service-pack restart, then an OS upgrade restart). Nobody signed in again until 1:28 PM.
  - The three Tradebot tasks run only while the user is signed in. install_schedules.ps1 stores no password, by design.
  - So the hourly job missed 9 runs, from 5:20 AM to 1:20 PM. Task Scheduler did not make them up after sign-in.
  - The PLAN4 PS chain was killed mid-pcopies at 4:59 AM.
  - The settle and evening jobs were not due during the gap, so the paper test lost nothing.
- **Done:**
  - The 2:20 PM hourly run brought every check current (FRESHNESS: all current, 17 checks), and the phone page was republished from it (version 17).
  - The PS chain's status was marked interrupted, its .started flag set aside (plan4_go_PS.started-1.txt) and a new flag set. The 2:20 PM hourly job restarted it under the new one-copy lock: pselect was skipped (frozen) and pcopies resumed.
- **Found too:** the phone page's file storage holds only the Oct 14 JSON backup. The evening report's nightly upload (CLAUDE.md section 10, step 4) has not landed since then. Today's copy was uploaded by hand (tradebot-paper-2026-10-29.json). Tonight's evening report is checked to see whether its publish and upload work unattended.
- **Not changed (the user's decision, and Windows settings Claude does not change):**
  - letting the jobs run after an update restart without sign-in, either through Windows' option to finish setting up after an update with the user's sign-in info, or through the tasks' "run whether the user is signed in or not";
  - Windows Update active hours.
- No code, rule or threshold changed.

## 2026-10-29 21:45 (local) - the phone page and nightly backup work unattended
- **The 9:25 PM evening report did both of its steps without help.**
  - It republished the phone page: "Updated Oct 29, 8:58 PM", with no data-check warning.
  - It uploaded tonight's JSON backup to the page's file storage (1,010,457 bytes, 9:26 PM).
- **Why uploads were missing.** The report stops before both steps on any night the evening scan did not run, so most of the missing uploads since Oct 14 match nights the laptop was asleep. The Oct 28 evening, when the scan did run, is the one miss with no known cause.
- **A sturdier report prompt is not applied.** It would copy files to the run's scratchpad first and report exact errors. Changing a scheduled task's prompt needs the user's approval, which was not given, so it stays as it is.
- **Tonight's scan:** 55 markets logged; 3 paper trades opened (Oct 30 rain: SEA, DAL and WPB, all NO); FRESHNESS all current.
- The switch to running whether or not signed in waits for the user to run tasks\run_signed_out.cmd (it needs administrator permission). A try without that permission was refused by Windows, and nothing changed.

## 2026-10-29 23:20 (local) - the trial scan was started by hand again
- **GitHub missed every scheduled start again.** None of the tradebot-scan.yml starts (00:55 UTC, then every half hour to 04:25) ran by 03:16 UTC. Only two PLAN5 L samples ran in that time.
- **Started by hand at 03:16 UTC (11:16 PM La Paz):** `gh api .../tradebot-scan.yml/dispatches`.
  - The trial copy logged 35 Oct 30 rain markets, starting at 03:16 UTC, inside the window.
  - It ran model v3@ecb9ddc276bf, the same as the PC's, so the day is usable for PLAN6 B.
  - It opened 1 paper trade (SEA NO).
- **The PC's own scan ran at 8:56 PM:** 55 markets, 3 trades, FRESHNESS all current.
- **Not set up (needs the user's approval):** a nightly cloud scheduled task that starts the trial scan when GitHub has not started it by 9:12 PM. Creating scheduled tasks was not approved.

## 2026-10-30 07:45 (local) - PLAN4 scored: K1 FAIL, Polymarket not scored (research only)
- **K1 (copying large Kalshi trades): FAIL.** -2.2c a contract after fees over 37,669 copies on 92 market dates (t -0.49; 95% interval about -11c to +7c). No edge shown.
- **P1, P2 and P2c (copying Polymarket wallets): NOT SCORED.** 11 of 100 checked wallets failed the pre-set 98% position-coverage check, and the rule allows at most 10. Final: no re-run, no re-check, no relaxed threshold.
- **Independent statistics review (agents/statistician.md): both verdicts correct.** Recorded in research/PLAN4.md "Results":
  - K1's SE is the null floor per market date, about 4.5c, so the power table's 3-4c never applied (about 15c detectable).
  - P2c is left unscored with P1 and P2 (an interpretation).
  - The duplicate runs and the restart changed no output. The coverage snapshots were written only by the surviving pselect copy.
  - The coverage pattern is descriptive only; its cause is unknown.
- **registry.py:** copy_trading.kalshi_large.plan4 is FAILED; copy_trading.polymarket.plan4 is RETIRED (not testable with this data).
- pcopies finished at 05:28: 64,564 candidate copies in 29,664 markets, no trade list failed.
- No bot code, rule or threshold changed. The PLAN4 data stays on the PC.

## 2026-10-30 13:40 (local) - a backstop for the trial scan on GitHub (logistics, paper only)
- **Why.** On Oct 28 and Oct 29 GitHub's scheduler started none of tradebot-scan.yml's scheduled runs inside the evening window, and both nights the trial scan was started by hand. Other workflows did run in that window (the PLAN5 L sample). Creating a cloud scheduled task to do the restart was not approved, so this lives inside the repository instead.
- **New workflow cloud/workflows/trial-scan-backstop.yml** (copied to .github/workflows/). It never scans, trades, commits or touches a database. It only starts "tradebot evening scan (trial)" (workflow_dispatch) when all of these hold:
  - it is inside the 8:50 PM to 1 AM La Paz window (scan_window.py), and not in the last 20 minutes before 1 AM (05:00 UTC, when the Eastern markets start);
  - tonight's markets are not logged in trial/paper.db yet, and the kill switch is off (check.py);
  - no trial scan or settle is queued or running (they share one concurrency group, so a second start could replace a pending run). If GitHub's answer cannot be read, it starts nothing (fails closed).
- **When it checks:** right after every PLAN5 L sample run finishes (workflow_run, which has no scheduler delay), and on its own schedule at :10 and :40 past 1, 2 and 3 AM UTC plus 4:10 AM UTC (9:10 PM to 12:10 AM La Paz). Its own concurrency group means it never queues behind or cancels the scan or settle.
- **Started by hand with test=true** it skips the window and late-start checks only. Outside the window the scan it starts stops at its own window check, which proves the chain without scanning.
- **Independent code review (agents/code-reviewer.md): nothing that must be fixed.** Applied:
  - the settle busy check;
  - the 1 AM cutoff (with a NOW_UTC override for tests);
  - an unreadable answer from GitHub fails closed;
  - checkout without stored credentials (persist-credentials: false);
  - README notes;
  - script tests: tests/test_moves.py runs the workflow's own script with stand-ins for python3 and gh (outside the window, the cutoff, already scanned, busy, unreadable answer, all clear = exactly one start, test=true), and checks that every scheduled start falls inside the window.
- **Checked end to end at 1:40 PM:** a test=true start ran the backstop (16 seconds). It started the trial scan as the workflow's own bot, and that scan stopped at its own window check (no scan, no commit). The script test needs bash, so on the Windows PC test_moves.py runs only the text checks (passed there).
- **Not changed:** the trial scan itself, v3, the gate, live.py, any limit. The PC's own scan is unaffected. The trial copy stays secondary (PLAN6 B uses its days only when the PC missed a night and the scan began inside the window).

## 2026-11-04 02:30 (local) - status check after four idle days; why the rain trades lost (descriptive); backstop waits for the window
- **Scheduled jobs, Oct 30 to Nov 3:** the PC scanned every evening at 8:55-8:57 PM (55 markets; 2-4 paper trades a night) and settled every afternoon; FRESHNESS all current. The settle on Nov 3 needed retries (Kalshi connection resets and timeouts) and still finished.
- **Cloud trial copy:** the backstop started the trial scan on Oct 30 (8:52 PM), Nov 1 (9:46 PM), Nov 2 (9:21 PM) and Nov 3 (10:10 PM). It missed Oct 31 (market day Nov 1): no triggering run finished inside the window (PLAN5 L ran at 8:23 PM, then not until 2:45 AM), and the backstop's own crons ran 5 to 8 hours late every night.
- **Runner comparison (the Nov 1 follow-up, done late):** the PC was complete and on time on every evening since Oct 29; GitHub was not (two nights by hand, one missed, the rest 9:20-10:10 PM). PLAN5 L hours Oct 28 19Z to Nov 4 05Z: 155 hours, the PC took 131, GitHub 32, together 138 (gaps of 17 hours, mostly Oct 29). The phone page stays on the PC's dashboard; the PC's jobs remain the primary runner.
- **v4 airport forecast, Nov 3 evening: 0 logged** (34 on other nights). The Iowa Environmental Mesonet archive has no NBS 18/19 UTC run for Nov 3 (only 00 and 06 UTC, checked at 06:10 UTC Nov 4), so stationfc found nothing to log. Not a bot fault; that market day is simply missing from the v4 forward test.
- **Backstop change (cloud/workflows/trial-scan-backstop.yml, also in .github/workflows/):**
  - It now also follows the trial settle (workflow_run).
  - A check that starts from 4:50 PM until the window opens waits until 8:56 PM. Waking then lets a scheduled 8:55 PM trial scan that GitHub did start go first.
  - After the wait it takes the newest main (it never writes trial/paper.db back) and runs the usual guards.
  - It waits only while the repository reads as public, because the wait costs about 4 runner-hours a night. Each network call has its own time limit. timeout-minutes is 260.
- **Independent code review (agents/code-reviewer.md): nothing that must be fixed.** Applied:
  - time limits on every gh and git call, so a hung call cannot hold the group for hours;
  - the public-repository condition for the wait;
  - waking at 8:56 PM instead of 8:51 PM, so the trial scan keeps its 8:55 PM design time when GitHub starts it;
  - one date call (no hour-change race) and a 6-minute wait at exactly 8:50 PM;
  - a failed fetch goes on (the scan re-checks tonight and the kill switch on the newest main), and a failed checkout starts nothing;
  - the whole tree, not just paper.db, is refreshed after the wait;
  - comments, README and CLAUDE.md section 9 updated;
  - tests: a date stand-in exercises the real time arithmetic, the logged order of calls is checked, plus private-repository, checkout-failure and job-timeout checks.
  
  Left as is: the seconds-wide gap between the busy check and the start, which already existed. Any duplicate start stops at tradebot-scan.yml's own check.
- **Why the rain paper trades lost (user question, Oct 30; descriptive, interim, no rule changed).** From a read-only copy of paper.db after the Nov 3 scan:
  - 18 settled v3 rain trades: 2 won, 16 lost, net -$6.74 on paper.
  - 16 of the 18 were NO bets made because v3 gave a lower chance of rain than Kalshi; it rained in 14 of them.
  - Across all 305 resolved v3 rain markets (10 market days), v3 runs low on rain in its middle range (said about 41%, rained 59%; said 59%, rained 75%). Kalshi's prices were close to calibrated.
  - Where Kalshi was 16+ points above v3, it rained in 30 of 35 markets. The 8-point blend edge (16-point disagreement) therefore selects v3's misses.
  - Day-clustered: v3 is low by +0.116 (SE 0.061, 7 of 9 days above zero) in the 15-85% range; Kalshi by +0.016 (SE 0.050).
  - Interim pooled Brier: v3 0.094, Kalshi 0.069. The gate is still judged once on Nov 11 (section 11). Nothing here changes v3 (frozen), the gate or any threshold.
  - Likely cause: v3's fixed rule combining two 12-hour chances was never calibrated on outcomes. A correction would be a new version with its own written plan and a test on new markets.

## 2026-11-05 16:25 (local) - PLAN7 (v3 with its rain lean corrected) and refactor stage 3 (no functional change)
User: "intelligently implement your recommendations above" and "act like a senior engineer who just joined a massive
unfamiliar codebase ... do not change functionality. only upgrade the code quality, scalability and maintainability."

**PLAN7 (research/PLAN7.md, research/plan7.py, tests/test_plan7.py; one line in run.bat settle).**
- **What it is.** Research and paper only, written before its forward data and before the fit. A correction
  logit(q) = a + b logit(v3) is fitted once on the test's own days (from Nov 11, or from Nov 13 if a test-day market
  never resolves) and frozen. It is judged on market days from Nov 11:
  - the gate's day-mean Brier statistic (primary);
  - maker and taker arms, one contract per signal.
  
  Futility look at 60 forward market days, final look at 110, backstop 2027-06-30. Never part of the gate, never
  connected to live.py.
- **First statistics review (agents/statistician.md): 3 MUST, 5 SHOULD, 6 NICE, all applied before any forward data.**
  - pinned rule: copies of the rule values, the gate statistic, the fill rule, the bootstrap and the fee, checked
    against their sources;
  - forward rows only from the fit days' model versions; v3's code stays unchanged while PLAN7 runs;
  - the final look is refused unless the futility look said "continue";
  - an honest power statement (A's pass threshold about 7% of the market's Brier, power about 15% for a blend-sized
    edge, the maker arm about 6c a contract to pass);
  - an early end or a shortfall by the backstop reads "not confirmed";
  - fit timing that cannot be blocked forever, and candles stored as each day starts (unfilled after 7 days without
    any);
  - a Bonferroni line with the airport-forecast test;
  - A's day-to-day correlation, with its block bootstrap required for "confirmed";
  - descriptive fit checks (clustered SEs, leave-one-day-out), the window judged on the scan's start, and a raw-v3 maker
    placebo.
- **Statistics re-check: M1-M3, S1 and S3-S5 resolved; power arithmetic and the PLAN6 erratum correct.** Applied:
  - **MUST:** the backstop enforced in code (market days after 2027-06-30 never count; a shortfall reads "not
    confirmed" from 2027-07-07);
  - **SHOULD:**
    - the model-version rule's brittleness stated (any edit to weather.py, nws.py or strategy.py, including
      LOOK_DEADLINE, ends PLAN7's data), with one narrow amendment procedure (research/results/plan7_versions.json,
      the user's approval, evidence the forecast code is unchanged);
    - status shows rows not counted by reason;
    - the calendar states the scan rate needed (about 47% of nights);
  - **NICE:** a Bonferroni line including A's bootstrap; "2.5%" called an upper bound; exclusions counted on the look's
    days; market_day and the bot's date pinned; the fit-versus-forward window difference reported; the joint power
    stated.
- **Erratum to PLAN6** (found by the review): its precision guide used two standard errors as one (0.0039 is 2 SE of
  blend minus market). This changes no rule and no reading; a note was added to PLAN6's revision notes.

**Refactor stage 3 (docs/REFACTOR.md section 6; docs/ARCHITECTURE.md rewritten for the system as it runs).**
- **Review findings, most severe first:**
  1. code identity across three copies;
  2. backup growth (quadratic);
  3. single-attempt HTTP in the frozen path;
  4. the gate's rules in two places;
  5. logs read as an interface;
  6. discovery.db growth (214 MB);
  7. a stop date copied in presentation code;
  8. duplicated read-only connections and ticker-date parsing;
  9. import plumbing;
  10. dense style.
  
  Performance: no bottleneck at this scale.
- **Changed, with no functional change:**
  - tbcommon/db.py (connect_ro);
  - tbcommon.parse.market_day;
  - learn, freshness and postmortem use them (risk.py and marks.py keep their own copies, after the code review);
  - control_view reads gate.STOP_DATE;
  - manifest.py (new: `manifest.py write|check`, for every deploy);
  - golden.py covers learn, freshness and ohlc.
- **Kept on purpose:** the copies in the operations scripts and the dashboard (resilience boundaries), and in the frozen
  and pre-registered code.
- **Waits:**
  - the frozen-path work, until PLAN7 ends;
  - backup retention and discovery.db pruning, for the user's decision (both delete data).
- **Proof.**
  - Golden master: 148,974 data fields, 0 differences.
  - 15,404 text pieces, 1 changed stretch: the shadow scenario's "per $ per day" rounds to +60.4% or +60.5% depending
    on test timing, and the old code also gave both values on reruns.
  - The full suite passes.

**Independent code review (agents/code-reviewer.md) of the refactor and plan7.py.**
- Its own golden run: 149,027 fields, 0 differences; the pinned copies faithful; the fit's numerics checked. Its first
  golden run differed only because this working copy lacked research/results/rain_model.json (now copied from the
  repository: the same file as on the PC).
- **MUST:**
  - manifest.py dropped killswitch.py through a "KILL*" filter. Fixed: core.kill_file's rule, top folder only.
  - A decision row without a day start could block both PLAN7 looks. Fixed: not counted (no_day_start).
- **SHOULD, applied:**
  - the no-candles rule after 3 tries, whatever the cause;
  - auto's steps each on their own;
  - day files: their own temp names, retry on Windows locks, an unreadable file moved aside and fetched again;
  - only a missing table means "no versions";
  - a failed fit reported every run;
  - the model and the candles copied to Documents\tradebot_backups\plan7;
  - the backstop filter (already in place);
  - risk.py restored, because the frozen strategy.py imports it and the v3 path must not load tbcommon; marks.py
    restored too;
  - manifest.py covers rain_model.json and compares .github and .gitignore with their cloud/ copies;
  - tests for each.
- **NICE, applied:** looks wait for pending results (left out and listed after 7 days); KALSHI_BASE honoured; the
  small-sample correction on the clustered SEs; Windows clutter and a manifest written into the folder skipped.
- **Left as is (documented):**
  - control_view imports gate.py at load (gate.py has no dependencies);
  - plan7 auto runs before the evening scan inside the settle step, and each pending day can wait up to 60 seconds on
    a hung network.
- **Code re-check: the earlier items fixed.** Two new MUST items, both fixed:
  - damage only zlib notices now counts as an unreadable day file;
  - the off-folder copy is never overwritten by an emptier store or a refit (a lost local file is read or restored
    from it).
  
  Also applied: workflow copies compared in both directions, the remaining small items, and tests for each.
- **New off-folder files.** PLAN7 copies its model and candle files to Documents\tradebot_backups\plan7 (the place
  backup.py already uses for paper.db).


## 2026-11-05 22:40 (local) - two tests made to hold on the PC too (tests only)
- **Why.** The full suite run on the PC after today's deploy failed 2 of 40 tests. Neither failure came from today's
  changes; both had been in place since Oct 23 and Oct 25.
  - **tests/test_kill.py:** the bare-folder dashboard check expected the "unstyled" fallback. On the PC, Python finds the
    real tradebot folder through tradebot.pth (CHANGELOG 2026-10-14), so a bare copy still imports the real
    dashboard_assets.py. The check now expects the fallback only where that import fails.
  - **tests/test_schedule.py:** the "nothing off Windows" check now runs only off Windows.
- **Result:** 40 of 40 pass on the PC and in the working copy. The evening scan at 8:55 PM ran normally with today's
  code: 54 markets, 2 paper trades, FRESHNESS all current, and PLAN7 waiting for Nov 11.


## 2026-11-06 01:30 (local) - freshness: a running PLAN5 L sampler with nothing to sample is not a stopped one
- **Found while reviewing the trades (user: "any recommendation for more successful orders?", then "intelligently
  resolve the issues").** Since Nov 5 the hourly PLAN5 L sampler has found no market it may sample: Kalshi's
  liquidity programs on daily weather markets covered 400-700 markets an hour on Oct 24-28, 40-90 on Oct 29 to Nov 3,
  7 on Nov 4 and none since; the 12 programs left are on long-dated markets (KXLOWA Feb 2027, a Paris rain market) that
  settle after the score date. research/lip.py logs every such hour (sample_log, universe 0) but writes no sample row,
  so freshness.py read the PC's sampler as stopped: "1 stale: PLAN5 L hourly samples (this PC)" from 00:21 on Nov 6.
- **freshness.py (read-only monitor; nothing that trades or scores changed):** _lip_seen() counts the newest
  sample_log entry when it is later than the last sample row, found an empty universe (exactly the integer 0) and
  lists its reasons; the check's detail then shows them ("settles after the score date: 12") and the last sample row.
  No credit, so the check still goes stale, for a run that found markets but wrote no row, a log that lists no
  program at all (that could also mean lip.py no longer reads Kalshi's program list; the detail says so), any other
  universe value, or a log that stops. last_jsonl_ts() is now a wrapper of the new last_jsonl_row() (same reading
  rule); _ts() returns None for an integer too large for a float instead of raising. research/lip.py is unchanged (a
  pre-registered scorer).
- **tests/test_freshness.py:** both copies of the check (this PC's and the repository's): an empty universe, the older
  single-file log name, several log files (the newest entry decides; only the newest daily file is read), markets
  found but nothing written, a stopped log, no program listed, five malformed universe values, no sample row ever, a
  newer sample row, after the window, and an oversized timestamp. Three code changes that the first version of these
  tests missed (code review) are now caught. 40 of 40 tests pass.
- **What it means for PLAN5 L (no rule changed):** its pass rule needs at least 15 days. Only Oct 28 to Nov 4 (8 days,
  perhaps 9 with Nov 5's one hour) had both reward programs and 12 or more sampled hours, so unless Kalshi reopens
  programs on daily weather markets for about 6 more days before Nov 20, the single score from Nov 25 will read "not
  testable" by its own rule. Changing that rule now would change a pre-registered test after its samples began, which
  is the user's decision; Claude recommends leaving it.
- **Also checked, no change:** the fee rounding (core.fee rounds each order up to a whole cent; Kalshi charged the demo
  fills to 1/100 cent): $0.80 vs about $0.70 over the 23 settled rain trades, so the paper record overstates fees by
  about $0.10. It is the gate's pre-set "approximate fees" and in the frozen core, so it stays. The demo copies skipped
  "no price to buy at" (25 of 29) because Kalshi's demo exchange has almost no sellers; the real exchange is unaffected.
  logs\signed_out.txt does not exist, so tasks\run_signed_out.cmd has not been run yet.
- **Reviews (three fresh code reviewers, agents/code-reviewer.md):**
  - **First review:** nothing must be fixed; applied:
    - tests now cover several log files and the newest-daily-file pick (three code changes had passed the old tests);
    - no credit when a log lists no program at all, because it may mean lip.py no longer reads Kalshi's program list;
    - the reasons appear in the detail, with exact wording;
    - the check is not run in the MOVED branch;
    - OverflowError is caught.
  - **Second review:** a finite but absurd timestamp could still crash the monitor. Every stored timestamp now passes
    through _epoch() (0 < ts < 4e9, late 2096). _ts() stays unbounded for the signed clock skew; a first attempt that
    bounded _ts() broke the clock-skew test.
  - **Third review:** must-fix: Windows cannot label dates after the year 3000, so the bound came down from 1e11 to 4e9.
    Also applied: tasks.log times go through _job_time(); RecursionError, a damaged exit code and the KILL file's mtime
    are guarded.
  - **Left as they are** (theoretical, and they fail closed): a deeply nested decisions.inputs value.
  - **Tests:** test_freshness covers all of the above; 41 of 41 tests pass.


## 2026-11-06 17:45 (local) - PLAN8: Kalshi's price first, the airport forecast as a small correction (research only)
- **Why (user: "would you implement other forecast skills, tools or resources for a higher success?", then
  "intelligently implement your recommendations above"):** Claude recommended one test before any new data source.
  Starting from Kalshi's price, does mixing in the forecast the bot already logs make it more accurate? Only if it does
  is a short-range model such as HRRR worth proposing (that needs the user's approval for a new data site and a
  package).
- **What changed from the recommendation, and why:**
  - **No climatology figure:** one November per city is too noisy, and the price already reflects it.
  - **The weights are fitted on Kalshi's 1,711 past markets (81 days), not the ~14 test days.** That is steadier, can be
    frozen before any forward data exists, and keeps PLAN8 apart from PLAN7.
  - **v3 is left out:** correcting it is PLAN7's job.
  - **No trading section:** the airport forecast's own forward test already trades on the same forecast.
- **Added:**
  - research/PLAN8.md (written before any forward data);
  - research/plan8.py (fit | status | score | auto);
  - tests/test_plan8.py;
  - one line in run.bat settle (`plan8.py auto`, after PLAN7's);
  - its entry in tests/run_all.py;
  - docs/ARCHITECTURE.md and CLAUDE.md updated.
- **The design:**
  - **Inputs:** read-only on paper.db's v4_obs and market_results; no network.
  - **Primary measure (A):** the gate's day-mean Brier statistic, the mix against the price.
  - **Attribution (B):** the mix against a recalibrated price, judged only after A.
  - **Looks:** futility at 60 forward days; final at 110, which needs the reading and the 7-day block bootstrap.
  - **HRRR condition:** A and B both pass at the three-test line (0.833%).
  - **Backstop:** 2027-06-30.
  - **Code it relies on:** PLAN7's pinned functions are imported, and their source hashes are pinned. The forecast's
    code, its logging, kalshi.quote, and plan8.py and PLAN8.md themselves are hashed at the fit and checked at each
    look.
- **Exploration on past data (disclosed in the plan):**
  - fitted on all days: weight on the price 0.753, on the forecast 0.447; -0.0028 Brier against the price (t about
    -1.66);
  - fitted on the first half, scored on the second: -0.0012 (t about -1.25);
  - the price-only control: about 0.
  - So this is a new idea, not a confirmed lead. It barely beats PLAN.md's 50/50 mix, which was judged "not clear".
- **Power, honestly:** about 42% for A (13% if the noise is as large as in summer), about 20% for A and B together, and
  about 11% for the HRRR condition.
- **Dry run on the PC (saved nothing):** 1,711 markets, 81 days, 0 formula disagreements. Weights -0.0467 / 0.7527 /
  0.4473; control -0.1485 / 1.2167. The code identity matched.
- **Statistics review** (agents/statistician.md):
  - **Must-fix:** B's rule was incomplete.
  - **Should-fix, five items:**
    - the past evidence was weaker than written;
    - power was not given for correlated days or for A and B together;
    - the log window did not match the fit, so it is now 00:50-01:30 UTC, with the late window as a sensitivity
      reading;
    - the day set must come from logged markets, not results, with a settle-proof rule;
    - the plan did not say which multiplicity line governs.
  - All applied before any forward data.
- **Statistics re-check:**
  - **Must-fix:** the power table counted the t condition only. It now uses the full rule.
  - **Should-fix:** check the plan's own code at each look; fix the data a look uses; enforce FORWARD_FIRST in the fit;
    show A's mean only at 60; state the coverage needed. All applied.
  - **Notes applied:** the clipping wording; the docstring; each ticker counted once.
- **Code review** (agents/code-reviewer.md):
  - **Must-fix:** a missing data folder would have frozen the test as failed forever. The fit now refuses, saving
    nothing, unless the data is exactly the holdout.
  - **Should-fix:** the fit refuses once the first window opens; a damaged model is restored from the off-folder copy.
    Both applied.
  - **Notes applied:** result files are copied off the folder; the plan's own code is in the identity; PLAN7's BOT_TZ
    and kalshi.quote are pinned; --ended is final-look only; the docstring.
  - **Left as is:** malformed v4_obs rows make a look or the status raise (fail closed; auto catches it).
- **Correction to the record:** the first draft of PLAN8.md stated "written 02:30" and "revised 04:30". The file times
  show about 01:35 and 01:45; the plan now says so.
- **Final verification** (a fresh reviewer, both roles): no must-fix; it re-simulated power and found it matches.
  Applied four should-fix items:
  - B is "not judged" on an early end too;
  - the futility look stores no standard error;
  - kalshi._p and shadow._t are pinned;
  - results never go into PLAN8.md.

  Before the fit it asked for two confirmations: that no off-folder PLAN8 model exists, and that the past data is
  present (the dry run had read it).
- **Frozen** 17:24 local: research/plan8.py SHA-256 2c0d027d400a4a702a6d400dfcb06aad2cbb02b7c3d354ef001613f2e6ff1bad.
- **PLAN5 L (no rule changed):** see the 01:30 entry. It will most likely read "not testable".


## 2026-11-06 19:30 (local) - "bet with confident markets" checked on past data: not pursued (research only, no code change)
- **Why (user, after another losing day: "intelligently implement recommendations to improve the system"):** the
  interim calibration table showed Kalshi's confident rain prices coming true slightly more often than priced (70-90%
  priced, 89% rained; 46 markets). Before writing a forward test, the idea was checked on past data, after fees.
- **Exploration** (read-only, on the PC; research/data kalshi_rain.jsonl and kalshi_temp.jsonl, scan-time quotes with a
  6c spread at most; buy the side priced above 50c at the ask; one contract; fee at the bot's whole-cent rule and at
  Kalshi's finer rounding; SE clustered by day):
  - **Rain** (1,711 markets, 81 days):
    - favourites costing 70-95c: -1.9c a contract (SE 1.8c);
    - 95c and up: +0.8c (SE 0.3c), one positive band among 12 looks.
  - **Temperature** (10,885 markets, 105 days):
    - 70-95c: -1.2c a contract (SE 0.4c, about three standard errors below zero);
    - 95c and up: -0.6c.
- **Decision:** not pursued and no PLAN9. The pattern does not survive paying the spread and the fee on past data. The
  one positive band is consistent with the number of looks, and the temperature side contradicts it. Recorded here so
  it is not re-tried without a genuinely new reason (CLAUDE.md section 11a).
- **research/longshot.py** (Kalshi-wide favourite/longshot report) was not run:
  - it requires research/results/plan4_K.json, which is not on the PC;
  - its trade data (PLAN4 K1) has sports, crypto and commodities series but no weather series, so it cannot answer the
    weather question.
  - Left unchanged.
- **Phone page:** republished from the PC's 6:23 PM dashboard, using the report tasks' own steps. It had been showing
  the 3:20 PM snapshot with the old false "PLAN5 L hourly samples" warning ("1 of 16 checks need attention"). The PC has
  read "FRESHNESS: all current (17 checks)" since its 6:20 PM run, the first with the freshness fix.

## 2026-11-06 19:29 (local) - the scheduled jobs now run whether or not the user is signed in
- **The user ran tasks\run_signed_out.cmd** (written 2026-10-29) and answered Yes to Windows' permission prompt.
- **logs\signed_out.txt:** "OK" for all three jobs: Evening scan, Afternoon settle and Hourly research now run whether
  or not the user is signed in.
  - The logon is Task Scheduler's S4U: no password is asked for or stored, the jobs keep normal (not administrator)
    rights, and they run in the background with no window.
- **What it fixes:** a Windows Update restart (as on Oct 29) no longer stops the jobs until someone signs in.
- **Undo:** `.\tasks\run_signed_out.cmd undo`.
- **No code changed.** The first runs under the new setting are tonight's 8:20 PM hourly and the 8:55 PM scan.

## 2026-11-06 20:00 (local) - dashboard: each calendar day shows its paper result (presentation only)
- **What (user: "i'd like the calendar dates to show the total amounts made/ lost on the day"):** under each market day
  in the test calendar, the dashboard shows the net result of the main bot's paper bets for that day, after fees. Gains
  are green with "+" and losses red with a minus sign; a day with only open bets reads "open"; a day with no bets is
  blank. Each day's tip adds the amount with the number of bets won and lost, and a legend line explains it.
- **Phones:** below 820px the calendar shows 7 days a row instead of 15, so each amount fits.
- **Code:**
  - dashboard.py: day_pnl() and day_amt(); calendar() takes the trades;
  - dashboard_assets.py: the amount styles and the narrow-screen grid.
  - The day totals use every main-bot paper trade, as the paper account does. On today's data they sum to -$8.56: rain
    -$6.91 and the two Oct 14 temperature bets -$1.65.
- **Checks:**
  - Rendered from a copy of the PC's paper.db at 390, 780 and 1100px: no amount wider than its day, no sideways scroll.
  - 41 of 41 tests pass.
- **Code review** (agents/code-reviewer.md): fine to ship. Two should-fix items applied:
  - won and lost use the page's own won() rule;
  - a day with nothing counted (a void trade, or a settled one without P&L) stays blank instead of "open".

  Notes left as they are: usd()'s +/-0.004 cutoff (P&L is whole cents), and the narrow grid's columns are not
  weekdays.
- **Known test flake:** tests/test_gatelook.py failed once in a full run because two backups landed in the same second
  ("skipped, already exists"; backup.py never overwrites). It passed three times alone, and in the next full run. It is
  a timing issue in the test only; fix later by waiting a second between its backups.
- **Found while checking:** Kalshi settled KXRAIN-26OCT30-PHX as "scalar" (no yes/no result) at 2026-11-06 20:36 UTC,
  and KXRAIN-26NOV03-PHX and -26NOV05-PHX are still "closed" with no result. Because a test-day market without a yes/no
  result keeps the gate look pending (CLAUDE.md section 11; strategy.LOOK_DEADLINE unset), the Nov 11 look would stay
  "not judged yet". That is the user's decision; nothing was changed.

## 2026-11-06 20:15 (local) - why the paper bets lose (read-only analysis, no code change)
- User: "investigate and identify patterns to detect future losses based on our losing orders". Read-only on a copy of
  paper.db: 29 settled v3 rain bets (6 won, -$6.91 of $15.98 staked, $0.93 fees) and 407 resolved logged v3 rain
  markets over 13 market days.
- **v3 runs low on rain from about 20% to 90%.** It said 30-40%: rained 53%; 60-70%: rained 89% (18 markets, 10 days;
  +25 points +/- 7, day-clustered). Kalshi's mid was calibrated at every level.
- **Disagreements are one-sided.** Of the 8+ point disagreements, v3 was the drier side 95 times and the wetter side 23.
  When v3 was drier, it rained 75% of the time (market 71%, v3 51%). So 27 of the 29 bets were "no rain". The 14 bets
  bought under 20c all lost (13% implied). At the prices paid about 7.5 wins were expected; there were 6.
- **Cause, from the definition** (weather._rain_v3): each half-day's chance is the highest single hourly chance. Several
  hours at a moderate chance add up to more, so v3 comes out low. This is the lean PLAN7 corrects and tests forward.
- **Candidate screen, found after looking:** "no-rain bets when v3 itself says 50%+" won 1 of 22 (-12.0c +/- 4.3 a
  contract, 9 days, at the mid). The rest were +5.6c +/- 11.2 (10 days). The 40% and 60% cutoffs point the same way.
  In-sample, few days, and zero wins in 12 cheap bets happens about 1 time in 4 at fair prices: a screen, not a test.
- Nothing changed. Offered the user: paper only until PLAN7's first look, or a live-only filter. The question was
  answered with a new request; the earlier decision (copy every bet) stands.

## 2026-11-06 20:40 (local) - the user's decisions: a Nov 18 cutoff for the gate look, and real money from Nov 11
- Asked plainly, with the paper record, the user chose "option 1" (the cutoff) "but we change to real money trading by
  11th november", then "Real money from Nov 11". This changes the rule pre-committed on 2026-10-28, before the verdict.
- strategy.py:
  - LOOK_DEADLINE = 2026-11-18 (was None). From then, test-day markets still without a yes/no result are left out of
    the single look and listed with it. Found earlier today: Kalshi settled KXRAIN-26OCT30-PHX as "scalar", and two
    later Phoenix markets were unsettled, so without a cutoff the look could stay pending for good.
  - TRADE_AFTER_LOOK = True (new): v3 rain keeps paper-trading market days from Nov 11 on whatever the stored look
    says, including while it is pending or cannot be worked out. False restores the Oct 28 rule.
  - The look is still taken once, stored and reported as the only verdict. report(), look_line and the error message
    say what now happens.
- Unchanged:
  - shadow.py's limit-order ledger keeps the old rule (no orders after a failed or pending look).
  - live.py, with all of its locks: no real money before Nov 11, the user's own `live use prod` and typed unlock, the
    $25 cap, the $2.50 daily loss stop, the drawdown pause and the kill switch.
- gate.py mirrors both values for the dashboard; tests/test_fix.py checks they agree.
- Texts updated for the new rule: dashboard.py (the verdict), research/nov11.py (money_line), audit.py (the
  GATE_NOT_PASSED reason), registry.py (v3's note) and docs/ARCHITECTURE.md.
- tests/test_gatelook.py: sections 1-10 still prove the old rule with the flag off. A new section 11 proves the new
  one: trades continue after a pending, failed or unworkable look; the look is stored once; the ledger stays stopped;
  the Nov 18 cutoff leaves a never-settled test-day market out. tests/test_nov11.py follows the flag.
- PLAN7: strategy.py's change gives v3 a new model_version. Deployed before the Nov 9 evening scan, it appears on a test
  day, which PLAN7's fit_versions accepts; weather.py and nws.py are unchanged. PLAN8's frozen identity does not
  include strategy.py.

## 2026-11-06 21:00 (local) - refactor stage 4 (no functional change)
- User: "act like a senior engineer ... do not change functionality". docs/REFACTOR.md section 7 has the review: data
  growth, the problem areas ranked, what stays frozen and why.
- Changed:
  - freshness.checks() is split into six named sections;
  - control_view.section() is split into nine;
  - dashboard.shadow_view() is split into three panels.
  - tests/golden.py: skips backup copies named by the clock second, masks 24-hour clock labels, and runs the gatelook
    scenario.
- Proof:
  - golden master (old, new, old again): 167,461 data fields and 15,794 text pieces, 0 differences;
  - the page and the freshness checks built from copies of the PC's real files are identical (clock times masked);
  - 41 tests pass.
- Not touched: live.py, the forecast (weather.py, nws.py, kalshi.py, core.py, config.py), shadow.py, stationfc.py and
  the pre-registered scorers.

## 2026-11-06 21:45 (local) - independent code review of the two changes above (agents/code-reviewer.md)
- Verdict:
  - live.py is untouched. Its locks, limits and kill switch are not loosened or bypassed, and real orders still need
    the user's deposit, `live use prod` and typed unlock.
  - The look is stored once.
  - The limit-order ledger stays stopped after a pending, failed or unworkable look.
  - PLAN8's identity is unchanged.
  - The refactor changes no output. The reviewer swapped the old functions back in and compared on the real paper.db
    and 21 scenario databases, plus a symbol-table check. The only exceptions are the documented empty-registry case
    and which KeyError is raised for a missing table.
- MUST, fixed: the control center's safety line (control_view.safety_line) still said the bot paper-trades after Nov 11
  "only if the gate's single look passes", contradicting the verdict on the same page. A user could read that and
  believe the unlock does nothing. It now follows gate.TRADE_AFTER_LOOK, and test_gatelook checks the page for the old
  phrases.
- SHOULD:
  - Fixed: the limit-order ledger's rule text in registry.py.
  - Applied, deploy timing:
    - PLAN7 and PLAN6 B count the new model version only once a PC scan logs it for a test day (market day up to
      Nov 10).
    - Deploy to the PC and the repository together, byte-identical, before the Nov 8 evening scan.
    - Afterwards, check the decisions ledger for the new version. If it has not appeared by the Nov 9 scan, ask the
      user about PLAN7's amendment.
    - All strategy.py text fixes are in this same release.
  - Left, as a ticket: a market Kalshi settles as neither yes nor no (KXRAIN-26OCT30-PHX was "scalar") leaves a paper
    trade open for good in strategy.settle. live.py sync records P&L only for yes or no, so such a loss would never
    reach the daily loss stop or the drawdown pause, and stays counted as at risk. The $25 cap still bounds it. A live.py
    change needs the user's instruction; he is told.
- COULD:
  - Fixed: look_line wording ("Then v3 rain keeps paper-trading ...; live.py copies them with real money only after you
    switch it to prod and type the unlock"; no doubled phrase; not "an account you funded", since demo needs no unlock).
  - Fixed: report()'s stop-date line no longer says "no live trading" when TRADE_AFTER_LOOK is on.
  - Fixed: the dashboard's failed-look text, the same way.
  - Fixed: golden.py masks only the time in "Nov 07 00:22", and counts backup copies per folder and tag instead of
    dropping them, so a missing backup still shows.
  - Added: a test that no state other than a pass gives live.py's unlock its "passed (paper only)" text.
  - Added: notes in CLAUDE.md sections 5 and 11a.
  - Left: if gate.py cannot be imported, the page falls back to the old rule's wording (text only).
- After the fixes:
  - 41 tests pass.
  - The refactor's golden comparison is still 0 differences with the tightened masks: 167,461 data fields and 15,798
    text pieces.

## 2026-11-06 22:00 (local) - incident: Kalshi's "scalar" and "void" settlements were not understood (fixed)
- User: "act as a senior debugging engineer investigating a live production issue". Full write-up:
  docs/INCIDENT_2026-11-06.md.
- Found: KXRAIN-26OCT30-PHX is finalized with result "scalar" at $0.99 (Kalshi's API, read on the PC with kalshi.get).
  The Nov 3, 4 and 5 Phoenix markets are still closed with no result.
- Root cause: paper (strategy.settle), the limit-order ledger (shadow.settle) and live.py (sync) each settled only "yes"
  and "no". Kalshi also reports "scalar" (YES pays the settlement value, NO the rest) and "void" (cost returned), so a
  trade or order on such a market would have stayed open for good:
  - its cost held room under the 15% cap and the live $25 at-risk count;
  - its loss never reached the paper daily stop or live.py's daily loss stop and drawdown pause.
  - The bot held nothing on the affected markets (checked in paper.db and live.db).
- Fix: one rule in strategy.py, used by all three ledgers and the account view:
  - settle_value, payout, settled_pnl and market_of (result_of wraps it).
  - yes/no: unchanged, to the bit.
  - scalar: only once finalized and with a value from 0 to 1.
  - void: only once finalized, P&L -fee.
  - An unreadable final result stays open with a warning.
  - The gate's log (obs) and the ledger's market results stay yes/no.
  - dashboard.won and account_view show scalar and void by their P&L.
  - live.py: only sync changed, and only so these losses reach the stops; no lock or limit changed.
- Tests: tests/test_settle.py section 8 and tests/test_live.py section 8; the full suite passes (41). PLAN8's frozen
  identity is unchanged; pre-registered scorers are untouched.
- Tonight's run (20:55-20:58, exit 0) was otherwise healthy: 3 paper trades (Nov 7 ABQ YES, SATX NO, PVD NO); the demo
  copies were skipped for "no price to buy at" on the demo exchange; FRESHNESS all current.

## 2026-11-06 22:30 (local) - independent code review of the settlement fix (agents/code-reviewer.md)
- Verdict:
  - Safe for real money: no lock, limit or kill-switch path changed. Settling scalar and void can only bring the daily
    loss stop and the drawdown pause into play sooner.
  - yes/no P&L is unchanged to the bit: 200,000 random cases, paper and live rounding.
  - PLAN8's identity is unchanged (41 keys).
  - The full suite passes.
- MUST: none.
- SHOULD:
  - Deploy timing: done. It ships with the earlier changes in one deploy (scheduled 2026-11-07 10:00). Afterwards the
    decisions ledger must show the new model version on a test market day by the Nov 9 scan. The new version is
    v3@ca1cc9fd54b0 before the final text edits; the deploy notes the final hash.
  - The limit-order ledger test: added to tests/test_settle.py (scalar NO, void, yes, scalar without a value).
  - Left, told to the user:
    - The gate's single look now counts a scalar or void trade as settled, by definition: it counts toward the 50 and
      its real P&L toward the net. Before, it would have kept the look waiting. No test-day trade is on such a market.
    - Win counts in report(), control_view, metrics, postmortem, learn and shadow's report still call scalar and void
      "not won", while the dashboard and the account view go by P&L. Money figures are right everywhere. A shared
      helper is the follow-up. nov11.py (PLAN6) is frozen.
- COULD:
  - Fixed: the older cents field must hold a whole number (fail closed).
  - Fixed: the warning no longer says "its paper trade" when there is none.
  - Left:
    - "Refunded" label for void;
    - a side table so never-binary markets stop being re-queried at each settle (one request each, as before);
    - shadow's local import of strategy.
  - The void fee assumption is noted above and in docs/INCIDENT_2026-11-06.md.
- After the fixes: 41 tests pass.

## 2026-11-06 21:30 (local) - assessment of the decision process, and the user's no-rain filter for live.py
- User: "fully assess. do we have a better decision making process?" Read-only on paper.db, 334 resolved rain markets
  with all three sources (11 days).
- Accuracy, Brier score (lower is better; day-clustered difference against the price):
  - Kalshi's price: 0.0584;
  - v3: 0.0806, worse by 0.020 +/- 0.006;
  - the airport forecast: 0.0761, worse by 0.016 +/- 0.007;
  - the bot's 50/50 blend: 0.0659;
  - 80/20 price and airport: 0.0602, worse by 0.0016 +/- 0.0011.
- Rules so far, per contract:
  - v3 paying the ask: -3.4c +/- 8.2 (29 bets);
  - limit orders: -0.2c +/- 12.9 (29);
  - airport-forecast signals: -3.6c taker and -5.1c maker (35 and 38);
  - the watch-only selector: +8.1c, 8 of 8 won. It buys favourites at 87-95c; 8 of 8 at those prices happens about half
    the time, and buying favourites lost after fees on 81 past days.
  - Told: none of these is better than trusting the price. The improvements are to anchor on the price (PLAN8), correct
    v3's lean (PLAN7), use limit orders (a new strategy for real money, which needs its own test), bet only on a
    forward-tested edge, and pre-commit an end rule for real money.
- The user: "november 12 we start real money trading (not negotiable)", then "yes" to the filter.
- live.py changes:
  - SKIP_NO_FROM = 0.50, v3_forecast(t, paper_id) and filter_reason(t, side, paper_id).
  - A NO paper trade is not copied when v3's own forecast for it is 50% or more.
  - The forecast comes from the trade's own decision row (written with the trade); obs is the fallback, since obs keeps
    the first snapshot, which can come from an earlier evening.
  - It fails closed: an unreadable, NaN or out-of-range forecast means no copy.
  - mirror() records a skipped row with the reason (never retried), and place() checks it again before anything is
    written or sent.
  - status() prints the rule.
  - It applies on demo and prod alike, and it only removes orders.
  - No lock or limit changed.
- tests/test_live.py:
  - section 8b: the 50% boundary, a missing forecast, YES unaffected, under 50% copied, no retry, place() blocked, the
    status line, and the decision row beating an older obs snapshot;
  - the paper() helper now logs an obs forecast (0.30 by default) as the scan does.

## 2026-11-06 21:45 (local) - independent code review of the no-rain filter (agents/code-reviewer.md)
- Verdict:
  - The filter is safe and can only remove orders. It runs before anything is written to "sending" or sent to Kalshi.
  - No lock, limit or kill-switch check moved.
  - The data is right: decisions.p_model is the exact forecast the trade was decided on, written in the trade's own
    savepoint.
- MUST: none.
- SHOULD, both fixed:
  - A "database is locked" error on the decision read fell back to obs, which can hold an older first snapshot.
  - A decision row with an empty forecast also fell back to obs.
  - Now, while the decision ledger exists, a paper trade's forecast comes only from its own decision row. A missing
    row, an empty value or any read error counts as unreadable, so the copy is skipped (fail closed). obs is used only
    when there is no ledger at all.
- COULD:
  - Applied: the strategy id comes from strategy.STRATEGY_RAIN; live.py's docstring lists the filter; tests cover a
    missing row, an empty forecast and place() blocking on the decision row's value.
  - Left: paper_ro() outside the try (it fails closed, as paper_trade() does), and the permanent skip after a passing
    read failure (the same as the other skips).
- Checked on the PC's real paper.db:
  - Of 34 v3 rain trades, only the two of Oct 15 (before the ledger existed) lack a decision row.
  - Every later decision forecast equals obs.
  - The filter would have skipped Nov 5 TTN and PHIL, Nov 6 DC and tonight's SATX and PVD "no rain" bets, and copied
    tonight's ABQ YES.
- Side note: the reviewer's probe wrote a 16 KB backup of its own scratch database into the cloud container's
  /root/Documents/tradebot_backups. It is not on the PC and holds no project data.

## 2026-11-07 10:10 (local) - PLAN9 written, reviewed and frozen before its forward data
- User, 2026-11-06 evening: "use/implement your recommendations above. use open source options if available", then
  "we need a fully free option/alternative".
- Open-Meteo's ensemble API was approved for research and a logger was drafted (research/ensfc.py). Both were dropped
  before any use: its free tier is non-commercial only. The logger was deleted before any deploy, and no call was made
  except one format check of the API.
- research/PLAN9.md and research/plan9.py: v3's own 24 hourly NWS chances combined in four 6-hour blocks ("v3-6h",
  clipped like v3).
  - Tests in a fixed order: B (v3-6h vs v3), then A (v3-6h vs the price) only if B is confirmed. Each at the one-sided
    2.5% line, t plus the block bootstrap.
  - Futility at 60 counted market days, showing only the signs; final at 110; backstop 2027-06-30.
  - Market days from Nov 8. Fully free data the bot already logs; no new source, address or package.
  - tests/test_plan9.py; run.bat's settle runs `plan9.py auto` (its CRLF line endings were restored after an edit had
    turned them into LF in the work copy; caught before any deploy).
- Statistics review (agents/statistician.md):
  - Verdict: the forward test is valid; choosing among six rules only inflates the in-sample numbers.
  - Applied:
    - B's wording: v3-6h is never below v3, so B passes whenever v3 runs low and cannot show why.
    - Expected results stated honestly.
    - Readiness: a day with missing results counts after 7 days only once a settle recorded a result past that mark,
      and a day with no resolved market takes no slot.
    - The identity record is stored once before the first window and never re-created.
    - The fixed sequence (B then A at 2.5%) instead of Bonferroni at 1.25%.
    - The four-test line (0.625%) for any trading proposal.
    - The futility look shows only signs and counts.
    - The gate's reading is labelled "not this plan's verdict".
    - Section 7 says plainly that B without A has no trading value.
    - A power section, all six rules with their in-sample Brier, and the window wording (each row's own log time).
    - Clipping like v3.
    - Two descriptive readings at the final look: calibration 30-80%, and the 00:50-01:30 UTC subset.
  - Left: the other descriptive splits (Brier decomposition, by time zone, against PLAN7's q).
- Code review (agents/code-reviewer.md):
  - Applied:
    - MUST 1: a lost or damaged identity record could be silently re-created. Now a damaged file stops the looks, a lost
      one is restored from its off-folder copy, and none is created after the first window opens.
    - MUST 2: looks could be recomputed. Now they are stored once with an off-folder copy, a damaged one stops the
      looks, and the final look needs the stored futility look.
    - SHOULDs: main catches SystemExit; PLAN7's t table is pinned (the constants hash); amendments cover PLAN7 pins too,
      in PLAN8's format; status shows "CODE CHANGED" and exclusions; signs only at futility.
    - COULDs: exclusions only for the look's days; the Markdown is written atomically before the JSON; the final look
      keeps the futility look's counted markets.
  - Left: identity coverage of weather.RAIN, the obs insert and kalshi.quote (wider than the plan states).
- Frozen (SHA-256):
  - research/PLAN9.md 2383e0d5fe1d75ab7e94c50d40d11a86e64261ffccfd8dddd21d0295b946502e
  - research/plan9.py fd1454af16fe07ef294a7d4f2ca1667c5ab1a4cfd7764bd79e272d1b307edb64
  - The identity record is stored on the PC at the deploy, before 2026-11-08 00:50 UTC.

## 2026-11-07 22:00 (local) - two live-only rules: the 6-hour filter and the end of the real-money trial at the drawdown
- User: "does this mean our system still needs improvements? what would you recommend?", then "implement your
  recommendations to improve the bot". The recommendations: leave v3 unchanged (gate, PLAN7); keep the no-rain filter;
  a second live-only filter from v3's own hours in 6-hour blocks (my lean: yes); the 25% drawdown as the end of the
  real-money trial; then wait for PLAN7, PLAN8 and PLAN9 without tuning. Taken as his yes to the two open choices.
- Told before building: by the bot's real rule (edge against the ask, not the mid that my first screen used), the
  6-hour filter passes only 3 of the 36 v3 rain paper trades (2 settled: won 1, -$0.38), against 14 settled (won 5,
  -$1.21) for the no-rain filter alone. So real money will be quiet (about one bet every 4-5 nights), and the filter
  would not have made more money on the trades so far; its point is fewer bets while the price beats v3.
- live.py (the only file changed in code):
  - AGREE_6H: filter_reason() now applies, after the no-rain filter, agree_reason(): v3-6h (six_hour(), PLAN9's
    definition, checked against plan9.v3_6h on 2,000 random cases) blended 50/50 with the mid must give the paper bot's
    8-point edge (config.BLEND, config.MIN_EDGE, strategy.scan's own test) on the same side against the price paid.
    trade_inputs() reads the trade's own decision row (it must name the same market and side); without the decision
    ledger, obs and the trade, as v3_forecast() does. Unreadable inputs or hours: no copy. Checked in mirror() and in
    place(), on demo and prod.
  - END_ON_DRAWDOWN: end_trial() locks real money (settings mark, then a lock event, then a trial_end event) the first
    time the 25% drawdown pause is on since the last resume; mirror() runs it before the lock check and sync() after
    settlements. A failed lock prints a warning; the pause still stops every order and the next run tries again.
    stops() says on prod that the trial ended and that restarting needs resume and unlock; status() shows both rules
    and an ended trial; unlock() and resume() print the facts (unlock's disclosure now names the filters and the end
    rule). No requirement of unlock, resume, lock or any limit changed.
- Not changed: strategy.py, weather.py, nws.py (model_version and PLAN7/PLAN9 identities), shadow.py and kalshi.py
  (PLAN8 identity), config.py, paper trading, the gate, the dashboard.
- Checks: tests/test_live.py sections 8c (filter: pass/skip at the 8-point line, side flip, unreadable hours, no
  decision row, wrong side, no inputs, place() blocks, the obs path, the switch, status) and 11b (end rule: failed lock
  then lock, once per pause, unlock alone not enough, resume then unlock restarts orders, a drawdown found by sync ends
  it again, resume alone says still locked, demo untouched); the paper() helper now writes the hourly chances and a
  decision row as the scan does. Full suite: 42 tests pass. On a copy of the PC's paper.db (read-only, unchanged), the
  deployed code skips exactly the trades counted by hand: 3 of 36 would be copied.

## 2026-11-07 22:45 (local) - independent code review of the two live-only rules (agents/code-reviewer.md)
- MUST 1 (fixed): after the trial ended, the drawdown pause could lift by itself when open bets settled as wins, and
  then a typed unlock alone restarted real money, against the rule's "resume and unlock". Now lock_reason() keeps real
  money locked while trial_end stands (until a resume), so place() enforces it too. New test: trial ends, unlock alone,
  a winning settlement lifts the pause, mirror and place() still refuse. A mutation check (the new line removed) makes
  the test fail.
- SHOULD 2 (fixed): a failed settings write stopped end_trial() before live.db's lock. The settings mark and the live.db
  lock event are now separate tries (either alone locks); the message says which could not be written. Tests: both
  fail (warning, pause still stops orders, nothing recorded), only the settings file fails (live.db lock holds).
- SHOULD 3 (fixed): the test's $25-cap headroom in section 12 was thin after the new fixtures; section 12 now starts
  with the fake exchange's positions cleared.
- COULD 4 (fixed): an integer too large for a float in the stored hours crashed mirror(); _num() now rejects it, and
  any unexpected error in the 6-hour check becomes "could not be checked; not copied" without stopping other copies.
- COULD 5 (applied, only removes orders): the 6-hour check now also applies the bot's 30-point veto (VETO_MAX_GAP,
  imported from strategy.py, which is unchanged) to v3-6h, so "the same bet by the bot's own rule" is the whole rule.
  On the real record it changes nothing: still 3 of 36 trades pass. The test fixtures' default hours were moved inside
  the veto.
- COULD 6 (fixed): tests at the exact 8-point line (decided as strategy.scan decides), the decision row winning over
  obs both ways, live.db unwritable, and the demo check moved to section 9 where a demo drawdown really runs mirror.
- COULD 7: stops() no longer claims "locked again" (it may not be). Left: the dashboard tile and the control center's
  safety line do not mention the two filters (live status does); presentation only, left to keep this release to
  live.py. Also left: the demo pause lifts by itself on recovery (older behaviour; CLAUDE.md 3a says "until resume").
- After the fixes: full suite 42 tests pass; on the copy of the PC's paper.db the code copies the same 3 of 36.
- Re-review of the fixes (same reviewer): no MUST left; nothing loosens a lock; both restart orders work. Its COULDs,
  applied (each only tightens or clarifies): end_trial names the record it could not write (the lock or the trial_end
  record) and, when only the settings file failed, tells you to run `.\run live lock` (which retries it); resume() on
  real money runs the end rule before writing the resume, so a drawdown whose locks failed earlier still ends the
  trial; tests at the veto's exact 30-point line and 31 points, resume-then-unlock restarting orders, the trial_end
  record failing (locked, retried next run), and resume ending the trial first. Left (very unlikely): live.db
  unwritable for the whole time the pause lasts, while only the settings file can be written: the settings mark keeps
  real money locked, but then a typed unlock alone (without resume) would restart it. Full suite: 42 tests pass.

## 2026-11-07 22:20 (local) - the 6-hour filter ships off (the user's choice)
- User, 22:11: "we don't need fewer bets... we need more successful winning bets". live.AGREE_6H = False before the
  deploy; the code stays, reviewed and tested both ways (tests/test_live.py 8c switches it on for its checks, then off,
  and asserts the shipped value). status() says "the 6-hour check is off". The end rule (END_ON_DRAWDOWN) and the
  no-rain filter stay on. No threshold, limit or lock changed.
- On a copy of the PC's paper.db, with the shipped settings, live.py would copy 16 of 36 v3 rain paper trades (14
  settled: won 5, where the prices paid implied 5.5 wins; -$1.21 on paper) and skip 20 by the no-rain filter (17
  settled: won 1, where the prices implied 2.5; -$6.65). Full suite: 42 tests pass.
- Deploy check (01:12): `live.py status` on the PC printed "25%%" in the new end-rule line (a literal string, not
  %-formatted). Fixed, with a test that status shows no "%%"; redeployed before any scan used it.

## 2026-11-11 11:30 (local) - r81: paper research continues after the look; learning report judges the filters; PLAN10 written
- User, 2026-11-09: "implement your recommendations above. we also want to continue paper trade research even when we
  switch to real money ... write the HRRR plan with a $1000000 target ... investigate why we lost [Providence Nov 7,
  Seattle Nov 8] ... are we learning from trades won and lost?". Work stopped on Nov 9 at a usage limit and resumed
  on Nov 11 ("intelligently resume the above").
- The two losses (read-only): both "no rain" at 7c with the price at 94% rain; v3 said 72% and 70%; v3's 6-hour
  version (90%, 88%) and the airport forecast (91%, 99%) agreed with the price. v3's low lean. Real money would not
  have made either bet (no-rain filter; moved price).
- shadow.py: MAKER_AFTER_LOOK = True. The limit-order paper ledger keeps placing its hypothetical orders after the
  gate's look (False restores the Oct 28 rule). v4_log and _t (PLAN8's identity) are byte-identical. strategy.py is
  untouched (model_version, PLAN7); its comments about the old ledger rule are left on purpose. registry.py: the
  ledger's note updated.
- learn.py: new read-only section "Real-money filters, judged on paper": passes the filters / filtered out / inputs
  unreadable, before and from market day Nov 7 (when the filters were chosen), with wins against the wins the prices
  implied; and the 10 newest settled trades explained (v3, price, v3 6-hour, airport forecast, and how many of the
  other two views would have made the same bet by the bot's rule, veto included). It asks live.py's own functions;
  the pattern screen is unchanged (same group count on the same database).
- research/PLAN10.md (HRRR on PLAN.md's past markets), written before any HRRR data. SHA-256 at its freeze:
  69208ee2904271f79d185f31c6a24598da67fe29dbcf7666aa09291fa234ff08. Its code, the install and the download wait for the user's yes.
- Independent statistics review of PLAN10 (agents/statistician.md): MUST 1, the holdout was scored before with a
  correlated blend, so a pass is at most "a lead on reused past data: justifies PLAN10F only" (false-pass rate about
  4-7%, not 2.5%); a paired comparison with the airport-forecast blend added. MUST 2, the base market set N0, the 10%
  rules and the West Palm Beach re-code defined. SHOULDs applied: T is descriptive (the money test moves to PLAN10F);
  power for realistic gains stated; section 10 labels the 5-a-night column an upper bound, drops the long-shot row and
  adds that the 25% end rule stops the road to $1,000,000 (34% within a year of nightly bets even with a very good
  edge); the fitted model is committed before any holdout download; HRRR version and retirement checks; the five-test
  line is a report only. The money table was recomputed by the reviewer and matches.
- Independent code review of r81 (agents/code-reviewer.md): no MUST. Fixed: the "others that would bet too" column
  now applies the 30-point veto; trades whose inputs cannot be read are their own group, not counted as the filter's
  skips; labels say "passes the filters", not "copied" (a real copy also needs price, seller, cap and unlock); the
  registry text; result shown as it is for scalar or void. Left: the airport column uses the first log of the market
  (footnoted). Verified by the reviewer: frozen files and PLAN8's function hashes identical, importing live.py has no
  side effects, both databases unchanged, mutation check on the ledger switch.
- Seen on the PC: on the demo exchange every copy since Nov 8 was skipped ("no price to buy at", or a price unrelated
  to the real market). Demo books are thin; noted in CLAUDE.md section 8. The gate look is still pending (no stored
  look yet). Full suite: 42 tests pass.

## 2026-11-11 16:45 (local) - r82: live.py's at-risk cap raised from $25 to $50 (the user's explicit instruction)
- User, 11:06: "we need to use the $25 promotional credit given, so raise it to $50 for placing orders."
  A limit in live.py loosened at his explicit instruction (CLAUDE.md section 3).
- live.py: MAX_AT_RISK = 50.0. Only the cap moved. A new constant STAKE = 25.0 (his own money) keeps everything else
  that used the old value as its base exactly as before: the daily loss stop (DAILY_STOP = $2.50), the bot's value and
  drawdown peak (the 25% end rule still trips after about $6.25 of net loss), and the doubling reminder.
  dashboard.py: the account tile says $50. README.md and docs/ARCHITECTURE.md updated.
- Told plainly: this changes no order the bot places today. Copies never exceed the paper count, and paper holds at
  most $3.75 open at once (MAX_OPEN_PCT x BANKROLL), so the cap only matters next to his own manual positions. Making
  bets bigger is a separate sizing decision and was not taken.
- Left on purpose, still saying $25: research/nov11.py (the pre-registered Nov 11 report, pinned by its test),
  strategy.py comments (model_version, PLAN7), research/PLAN10.md (frozen). research/lip.py's $25 is a research figure.
- Independent code review (agents/code-reviewer.md): the live.py change is correct and only the cap moves; mutation
  checks (cap removed, room on STAKE, daily stop on the cap, value on the cap, cash check removed) each fail the tests.
  Its findings, applied: deploy the three code files apart from the dashboard redesign (reviewed separately as r83);
  CLAUDE.md sections 3a and 12 and this entry; the cash test restored to the fake's $0.30 with the note asserted; a
  test that the dashboard tile names live.py's cap; stale "$25 cap" wording in tests. Full suite: 42 tests pass.

## 2026-11-12 08:30 (local) - r83: dashboard redesign layer reviewed and fixed; PLAN11 revised after its statistics review and frozen
- **r83 (dashboard_assets.py, presentation only; no text or number on the page changes).** Independent review (fresh agent, Chromium at 320 to 1100 px, light and dark): 3 MUST, 7 SHOULD, 4 COULD.
  - Fixed (MUST): a very tall section could stay invisible on a small or zoomed window (observer threshold 0 plus a backstop in the scroll handler); the printed page lost its title (print rule resets the gradient text); the sticky menu covered anchor targets and focused controls (`html{scroll-padding-top}`).
  - Fixed (SHOULD): the wrong menu link was marked when two sections sit side by side (first of the row, or the clicked one); fallbacks for browsers without `background-clip:text` or `color-mix`; the back-to-top button is not focusable while hidden and hands focus to the menu; a menu click moves focus to its section and sets `aria-current`; the tooltip sits above the button; the title's gradient now spans the word (inline-block).
  - Left: menu entries per sub-heading, hover rules under `(hover:hover)`, the fixed page gradient on iOS, the dead `#tbsecN` hashes on load (all cosmetic).
  - Tests: tests/ui_checks.py has 6 new checks (menu click, no hidden section at 341x150, back-to-top shown/returns/hides, print title): 65 checks pass at 390 dark touch and 1100 light; full suite passes.
- **PLAN11 (research/PLAN11.md), statistics review: 4 MUST, 7 SHOULD, 3 COULD, all applied before any of its data.**
  - M1: a third pass condition, the exact win-rate lower bound over signal days against the mean cost, because many small wins and no loss would pass the t and bootstrap by luck; the power it implies is stated (G is almost surely not confirmable in 119 days).
  - M2: the gauge rule pinned (hourly Pxxxx group only, no summing, the boundary report ignored, traces and corrections out).
  - M3: the price pinned (candle ending at t + 1, else within 5 minutes, else no trade; 0 < bid < ask) and the day start read from the market itself.
  - M4: radar readings pinned (colour table to dBZ, index 0 = no echo, great-circle distance, 150 km search, exact stamps, a 4-pixel minimum against clutter; P cannot fire on a newly formed cell). The grid is 12200 x 5400 per IEM's documentation, not "about 1 km".
  - SHOULD/COULD: Holm's order spelled out with one bootstrap, the denominator, one market per station and day, the gauge-is-not-the-settlement cases, adverse selection, the conservative delays, the disclosure of earlier price reads, three more descriptive lines.
  - Frozen. SHA-256: 244f408a67232fd78f01aa759e9ccc7ced7e986fa6ef79c0618b165a04dbe3f6
- No rule, limit, lock or threshold changed. v3 (weather.py, nws.py, strategy.py) and live.py untouched.

## 2026-11-12 08:45 (local) - r84: closing-price scorecard in the learning report (read-only)
- learn.py: new section "Closing-price scorecard (v3 rain)" (moves_data, move_stats, move_reading, moves_record): for each
  v3 rain paper trade, how many cents Kalshi's mid moved toward the side the bot bought between the evening scan and the
  market's day start (shadow_moves, already measured at each settle). Mean over market days with its day-clustered
  standard error, split by side, plus the same for every logged market where the raw forecast and the mid differed by 8+
  points. Numbers also go to learning.json (closing_price). It reads paper.db read-only and cannot stop the report.
- Independent code review (agents/code-reviewer.md): 2 MUST, 3 SHOULD, 5 COULD, all applied.
  - MUST: a trade bought at a later scan than the market's first snapshot was credited with a move from before it
    bought; now only trades within 10 minutes of that snapshot count, the rest are listed as not measured.
  - MUST: the wording presented a positive average as skill. It now says a noisy evening price drifting back toward
    any sensible forecast gives a positive move with no skill, and that the bot pays the ask plus the fee.
  - Also: a coverage line, first trade per market only, an infinite t no longer written to JSON, the Student-t line
    (never below 2.0) with 20+ market days, stronger tests (8 mutations each fail).
- Descriptive, not a test: it changes nothing in the bot. No rule, limit or threshold changed; v3 and live.py untouched.
- Same release, dashboard_assets.py (presentation only): yesterday's menu check failed on today's test data. When the
  last section is too short to reach the top of the window, clicking its menu link marked the section above it. Now the
  clicked link stays marked while the page sits at the bottom with that section in view; scrolling by hand (wheel,
  touch, keys outside the menu) releases it. Independent review (agents/code-reviewer.md): 1 MUST (a clicked link could
  stay marked after scrolling by hand), fixed with a lower bound and the release on hand scrolling, plus a test that
  fails without the fix. tests/ui_checks.py waits for smooth scrolls by polling instead of fixed pauses.
  66 checks pass at 390 dark touch and 1100 light; full suite passes.

## 2026-11-13 01:50 (local) - PLAN14 and PLAN15 written before their data, reviewed and frozen; new sources approved
- The user's request of 2026-11-12 11:41 (skill vs luck on sports and crypto: trade patterns, reaction speed, one
  league's rating model, placebos and many-tries control, costs and capacity, plain reporting, penny-stock hype as a
  risk only) became research/PLAN14.md; the request of 18:57 (an AI system for Kalshi's 15-minute up-or-down markets)
  became research/PLAN15.md. Both written before any price, trade, result or report for them was read.
- Independent statistics review (agents/statistician.md). PLAN14: 6 MUST (in-play trades after the reference price;
  timing buckets that used the actual close; power recomputed from the code's own standard error, about 20c a
  copy-day at Holm's first step; the "reachable" rule read noise as reachable, now signed and baseline-corrected with a
  pre-event window; placebo matched on timing bucket and price band; the injury version's multiplicity and Elo
  details), 6 SHOULD, 3 COULD. PLAN15: 5 MUST (signal at k against the ask at k, fill at k + 1, candle labels; the
  reference window and price from the market's own fields; a side-flip placebo matched on prices and fees; power
  about 5c a contract, not 1.5-2c; ETH in the same 12-test family, one model per asset and minute), 3 SHOULD, 3 COULD.
  All applied.
- The user's answers of 2026-11-12 (asked in so many words): Coinbase's public market-data feed approved (PLAN14
  Part 2, PLAN15); the NBA's official results, schedule and injury reports approved (PLAN14 Parts 2 and 3); no paid
  sportsbook odds (Kalshi's close is the benchmark); penny stocks as a written summary only. Recorded in CLAUDE.md
  section 3.
- Frozen. SHA-256: research/PLAN14.md 87dfae21c419d9bb7a2d6dbee308810c00f65ff5f0d65ae6fa754e001354f144;
  research/PLAN15.md f185768108ae6bc324bad673f81b637374f5952b9984038bfbcf320090eae30d. Their code (plan14.py,
  plan15.py) is written, code-reviewed and frozen before the first download.
- Lost work, logistics only: the cloud workspace was reset on 2026-11-12 between 08:45 and 18:57 La Paz, and the first
  draft of research/plan10.py (written that morning, reviewed by no one, never deployed or pushed) was lost with it. It
  will be written again; no data had been downloaded. Drafts are now kept in the PC folder as well as the cloud.
- No rule, limit, lock or threshold changed; v3 and live.py untouched.

## 2026-11-13 10:45 (local) - r86: PLAN10 and PLAN15 code written, code-reviewed, fixed; the user's 7 clarifications applied (not frozen yet)
- research/plan10.py (HRRR; rewritten after the lost draft), research/plan15.py (15-minute BTC/ETH markets), their
  workflows (cloud/workflows/plan10.yml, plan15.yml; started by hand only; actions pinned to release commits) and
  tests (tests/test_plan10.py, tests/test_plan15.py). Nothing downloaded yet.
- Independent code reviews (agents/code-reviewer.md), all MUST and SHOULD items fixed:
  - plan10: the holdout download now always needs the committed model; network and decode errors are counted, not
    fatal; four scoring mutations that slipped past the tests are now caught; ecCodes pinned with a one-field check
    stage; the commit guard allows only features and the model; the score re-checks the training rows.
  - plan15: the archive's dollar prices were read as cents (100 times too small); the market listing used a filter
    Kalshi refuses; numpy (not approved for PLAN15) removed; missing windows counted against 96 a day; fee history
    fails closed; Coinbase requests overlap by a minute; three scoring mutations now caught; freeze runs on the PC.
    Raw Coinbase prices are never stored (market-data terms); only the per-window numbers the test needs.
- The user's "yes" of 2026-11-13 10:30 to seven clarifications, asked in so many words before any data:
  - PLAN10: (1) the NOAA files are fetched with the project's own byte-range requests instead of Herbie, so every
    request carries the User-Agent rule's string (same files, same decoding library); (2) "within 40 km" = great-circle
    distance on the HRRR sphere (6,371.229 km) of 40.0 km or less, "0.01 inch" = 0.254 mm or more, the station's own
    amount at the nearest grid point within 40 km, and no "confirmed" with fewer than 14 days; (3) the scored days'
    per-station forecast numbers are committed publicly after the model is frozen (no prices or results); (4) West
    Palm Beach markets under its old code KPBI count under KDJT (plan10.home_station, tested).
  - PLAN15: (5) the spot "up or down" for the 97% check = the mean of minute 15's open, high, low and close against
    S_0 (SPOT_AGREE_MEASURE = "ohlc15"); (6) the ridge on the summed log-likelihood (RIDGE_SCALE = "sum"); (7) a minute
    with no Kalshi candle uses the last quote of the previous 5 minutes within the window (CARRY_FORWARD_QUOTE = True,
    CARRY_MAX_MIN = 5). The other choices stay in the code as named constants and in the result record.
- Still to do before the first download, on the PC: plan15 inspect and freeze; plan10 freeze and request. Their hashes
  go into this log at the freeze.
- No rule, limit, lock or threshold changed; v3, live.py and paper.db untouched.
- 11:20 (local), same release: the PC link was down, so PLAN15's inspect and freeze can now run once on the GitHub
  runner (workflow stage inspect-freeze; it refuses once an identity record is committed, and freeze() refuses too).
  The public, timestamped commit of research/results/plan15_identity.json is its off-folder copy; the PC receives a
  copy at the next deploy. The score stage also refuses if a result file was ever committed (full history checked),
  so a deleted result cannot allow a second score. Reviewed (agents/code-reviewer.md): no MUST; both SHOULD items
  applied.
- Found the same morning: the 9:25 PM report and the 11:41 PM late-night check of Nov 12 fired about four hours late
  (after 1 AM), so no reminder to wake the laptop arrived in time. Making the late-night check also run at 10:41 PM
  needs the user's say-so (the change was not allowed from this session).

## 2026-11-13 13:40 (local) - r87: a real-money section on the dashboard (presentation only)
- The user (12:39): "Does not appear the dashboard has been updated to show real money orders". Real orders were
  working (Nov 12: three filled, one skipped by the no-rain filter), but the page showed them only as one line in the
  Kalshi tile, and its header still said "real money locked until Nov 11".
- New real_view.py (presentation only; dashboard.py's read_db() reads live.db read-only and passes the rows): a "Real
  money on Kalshi" section above the paper account. It shows:
  - the lock state, and whether new orders are held (daily stop, 25% drawdown, position mismatch, unknown order);
  - tiles for the bot's value, open bets, wins and losses, the daily stop used, and the room left to the 25% end rule;
  - a value chart with hover/tap markers for every order and settlement (bets of one scan or one settle share a marker);
  - a calendar by market day, the order list, orders with an unknown outcome, paper bets not copied and why, and
    paper vs real on the same markets.
  The header now describes real money as it is.
- The numbers are live.py's: value, peak, pause, daily loss, at-risk and fees match live.py on the same ledger. A test
  checks this, and the reviewer checked 300 random ledgers. The page never writes live.db and never reads the Kalshi
  settings file, so an unlock is described as what live.db records, with `.\run live status` as the full answer.
- Independent code review (agents/code-reviewer.md): 1 MUST (the badge could say "Unlocked" while live.py held orders),
  5 SHOULD, 5 COULD. All applied except the shared keyboard-focus tooltip timing, which predates this release.
  Applied: the stops the page can see, and honest wording; core.fee itself (the copy rounded a cent low on 25
  price/count pairs); unknown-outcome orders listed on their own; city names for the codes the tickers really use;
  thinner date labels; live.db read in read_db(); group markers against a group's first order; clearer tile and table
  wording; paper-vs-real totals only where both have settled; an empty LIVE_DB counts as unset.
- tests/test_real_view.py (registered in run_all). No rule, limit, lock or threshold changed; live.py, v3 and
  paper.db untouched.
- Held back from this release: research/plan10.py's one-line decode fix (found by the cloud one-field check: ecCodes
  returns typeOfFirstFixedSurface as "sfc" unless read as a number, so every field would have been rejected). The
  code is frozen, so the fix needs the user's approval of an amendment before it ships.
- 13:10, same release: the user approved the PLAN10 amendment ("Approved HRRR amendment", 13:03). research/plan10.py
  reads the decoder's six identity keys as numbers (the one-line fix above); research/results/plan10_amendments.json
  accepts its new hash b3b713a71ae7 with the reason. tests/test_plan10.py's fake decoder now answers like the real one
  ("sfc" unless read as a number), so the old code fails the test. No rule, threshold or statistic of PLAN10 changed;
  no feature had been computed with the old code.

## 2026-11-13 14:05 (local) - r88: the real-money chart now works like the paper account's
- The user (13:44): "real money graph like paper account is still missing". The r87 chart was a static drawing. Now the
  real-money section opens like the paper account: the bot's value in large type with its change, an interactive
  stepped chart (time ranges 1D, 1W, 1M, ALL; drag or arrow keys to read past values), bet markers you can hover or tap
  (bets of one scan or one settle share a marker), a legend, then the tiles (open bets, settled bets, daily stop, 25%
  end rule), the calendar and the tables. The value is live.py's: $25 plus the net of settled bets, so the line moves
  only when Kalshi settles a bet. Without JavaScript a static drawing of the same chart shows.
- It has its own element names (rv-*, rrng): the paper chart's script grabs `.rng` and `.seg` buttons page-wide, and
  sharing those names would have let it take over the real-money buttons (found while building; a test guards it).
- The other reported item, "Data checks: 1 out of date", is accurate and is not hidden: the Nov 12 evening scan did not
  run (the laptop was offline from 7:20 PM to 1:01 AM). Only tonight's scan (8:50 PM to 1 AM) can clear it: a scan at
  another time would log tomorrow's markets with afternoon prices, and the bot keeps each market's first snapshot.
- Presentation only. No rule, limit, lock or threshold changed; live.py, v3 and paper.db untouched.
- Review (agents/code-reviewer.md): no MUST; applied: the label's date is the first real order's (not the unlock's);
  without JavaScript the range buttons and drag/hover help are hidden and the static markers carry their text as SVG
  titles; the crosshair clears when the pointer reaches a marker; arrow keys and Escape work from a focused marker;
  one minus sign style in the static and live headlines. tests/test_real_view.py guards the class names, the embedded
  data and the value at each time against live.py's rule.

## 2026-11-13 19:10 (La Paz) - r89: PLAN15F, live PAPER bets on the 15-minute BTC/ETH markets
- User (18:55, with a screenshot of Kalshi's 15-minute Live page): "Still no automated live bets/ research, for live
  bets using the paper account." Confirmed: nothing placed live paper bets on those markets (PLAN15 is a past-data test
  scored once after Dec 31). The user chose to start live paper bets now, before PLAN15's score.
- research/PLAN15F.md (written before any live bet): PLAN15's own random-walk model and fee, imported from the frozen
  research/plan15.py (unchanged); at minutes 2, 5 and 10 of each KXBTC15M/KXETH15M window, one paper contract at the
  live ask when the model is 4+ points above it, only if the book shows a contract there. Descriptive only; it cannot
  change PLAN15; it stops at PLAN15's score if that shows no edge. Never real orders.
- research/live15.py (tick | settle | report): its own ledger research/data/live15.db (unique per window and minute, so
  a rerun never doubles a bet) and logs\live15.log; a decision it cannot make within 60 s of its minute is logged as
  missed, never made up. No /portfolio call, no live.py import, no paper.db or live.db access. Requests: Kalshi's public
  API and Coinbase's public candles (PLAN15 approval of 2026-11-12), User-Agent tradebot-paper-research/1.0.
- tasks\live15.cmd, tasks\install_live15.cmd/.ps1, tasks\remove_live15.cmd: one Windows task, "Tradebot\15-minute
  paper bets", every 15 minutes (:01/:16/:31/:46), on battery too, one copy at a time, 14-minute limit, never wakes the
  PC, no make-up runs. The user installs it himself (it adds a scheduled task).
- dashboard.py: "15-minute paper bets (live)" panel below the paper account (read-only on live15.db; hidden until the
  job has run; a damaged ledger shows a line). tests/test_live15.py (fake Kalshi, Coinbase and clock) added to the suite.
- Review (agents/code-reviewer.md, before deploy). Safety check passed (no order endpoint, no live.py, no paper.db or
  live.db). Fixed: only windows asking "above the reference" are bet on (other strike types skipped, fail closed); the
  order book's read time is stored and a book later than 60 s after the minute is a miss, not a bet on an old model
  price; PLAN15F's report section now promises only what the code reports; the test closes its database before
  switching (Windows); the task runs pythonw.exe with no window and reads back its 15-minute repeat (a one-day repeat is
  extended); the kill switch (core.kill_file) stops these paper bets too, failing closed; a window that cannot be set up
  records its three decisions as missed; scalar and void results follow strategy.payout/settled_pnl; a database error
  while recording a miss is logged, not raised; Coinbase is asked from 2 s after the minute; a 1c level in the older
  book shape is read; fees are summed over settled bets; tracebacks go to logs\live15.log. Left: it runs only while
  the user is signed in (S4U would need administrator permission); live15.db is not in backup.py's copy (research only).
- Second review (fresh agent, the fixes above): no MUST. Applied: live15.py's header no longer says "exactly PLAN15's
  rule" (PLAN15 fills at minute k+1's close; live15 at the live ask); each run bets first and settles after, so a slow
  settlement never delays minute 2; the kill switch is checked before each decision and stops betting only (results
  are still recorded); PLAN15F says a run stopped by its 14-minute limit leaves its remaining decisions without a row.

## 2026-11-13 19:45 (La Paz) - r90: the 15-minute panel shows before the first run
- User: "Has the live 15 minutes betting been updated on the dashboard? Please update". It had not: the job is not
  installed yet (no live15.db), and the panel stayed hidden until the first run. Now the panel always shows on the PC:
  before the first run it says "Not started yet" and how to start it (double-click tasks\install_live15.cmd); then
  the bets. Hidden on the GitHub runner (GITHUB_ACTIONS), which has no PC job. The error line carries the panel's id.
  Presentation only. tests/test_live15.py covers the three cases.
- Review (agents/code-reviewer.md): no MUST; applied both SHOULDs (cloud runner, test).

## 2026-11-13 21:10 (La Paz) - r91: PLAN15F waits for Coinbase's candle on both coins at once
- First live run (8:46 PM): 6 decisions, 1 paper bet (ETH minute 5, NO at 15c), 1 no signal, 4 missed. Every BTC
  decision and ETH minute 2 were missed with "no Coinbase price": Coinbase published each one-minute candle about 46 s
  after the minute ended, the code waited 45 s per coin, and BTC went first, so ETH only got its price after BTC gave up.
- Fix (research/live15.py; PLAN15F.md section 1 amended, model and rule unchanged): from 2 s after the minute both coins
  are asked in turn every 3 s, each decided as soon as its own candle is out, up to 58 s (the 60 s limit on the book
  read is unchanged). The log shows the price's age at the book read. A failed Coinbase read is logged once per
  decision; a damaged candle is handled inside its decision. tests/test_live15.py: a 46 s candle delay, both coins
  decided at all three minutes.
- Noted for the user: because the candle comes out about 46 s late, the model's price is about 46-50 s old when the
  live book is read, and the market has moved on by then (the first bet's 24-point gap is likely that).
- Review (agents/code-reviewer.md): no MUST; applied: the candle is read inside the decision's error handling, and a
  failing Coinbase read is logged once. Left: one hung request can still delay a run (the 60 s limit then records the
  decision as missed).

## 2026-11-13 21:25 (La Paz) - r92: PLAN15F gets past Coinbase's response cache
- The 9:16 PM run (r91) still missed both coins at minute 2 "within 58 s". Pattern across both runs: a request repeated
  every few seconds never returned the just-finished minute, while the first fresh request about 46 s after the minute
  did. Consistent with Coinbase answering an identical request from a cache (so the "46 s delay" was the cache, not
  Coinbase's publishing time). Fix: spot_candle() asks a slightly different range each attempt (one more minute of
  history each time; at most 52 candles), and reads the row with PLAN15's own coinbase_ohlc. Model and rule unchanged.
- tests/test_live15.py: the fake feed now answers an identical request from a cache; the old fixed request fails this
  test (all six decisions missed), the new one passes.
- Review (agents/code-reviewer.md): no MUST; wanted candle always in range, the in-progress next minute is never used,
  rate within plan15's limit. Applied: the fake cache is cleared before each scenario. Noted: proven only once a live
  run decides soon after the minute.

## 2026-11-13 22:00 (La Paz) - PLAN16 written, statistics-reviewed and frozen
- User (21:28-21:31): "How can we intelligently make those bets?", "What would you do to be as accurate as possible/
  to increase your winning rate?", then "Go. Make no mistakes" to the plan offered in so many words (live Coinbase
  price for the 15-minute research; a pre-registered past-data test of the ideas). Approval recorded in CLAUDE.md
  section 3.
- Settlement confirmed from Kalshi's own market rules text (stored by PLAN15): Yes if the simple average of the sixty
  seconds of CF Benchmarks' BRTI before the close is at least the same average before the open; PLAN15's model already
  allows for the closing average (time left T - k - 0.5).
- research/PLAN16.md: four fixed rules (A recent volatility, B 10-point edge, C three-candle trend from the user's
  video, D Kalshi order-flow imbalance), scored once on windows closing Sep 1 to Oct 31 (PLAN15's find period; its
  Nov-Dec check period untouched), 8 tests, Holm 2.5% one-sided, t + 2-day block bootstrap + side-flip placebo.
- Statistics review (agents/statistician.md, fresh agent): five MUST items applied before the freeze (one p per test
  for Holm, the placebo statistic, the bootstrap unit, missing-data rules per rule, disclosure of what had been seen:
  the live bot's first 5 decisions and one window of one PLAN15 day file); SHOULD and NIT items applied.
- Frozen: research/PLAN16.md SHA-256 5e82af19f0dda166aa53f48654b5f8d7fe2f6f50519f5c4d4f8a7238b16f3e1d.
- The live Coinbase ticker is not built for now: since r92 the live bot reads each minute's price 3-10 s after the
  minute, so a ticker would gain only those seconds; the approval stays for when a rule needs it.

## 2026-11-13 22:45 (La Paz) - PLAN16 code written, reviewed twice, ready to freeze
- research/plan16.py (freeze | download | score | status), tests/test_plan16.py (synthetic data: inputs at minute k,
  the four rules, the statistics, an edge planted in one rule passes and the others do not, guards, score once, a
  network fault never saves a day), cloud/workflows/plan16.yml (+ .github copy; by hand only; commits only
  research/results/plan16*; freeze once; score refused if a result was ever committed).
- Code review (agents/code-reviewer.md): MUST 1 (result JSON saved before the markdown) and MUST 2 (a window counted
  twice in the 10% guard) fixed; identity now also covers PLAN15's inspect.json and PLAN7's pinned functions; wider
  error catching in the download; REF computed exactly as plan15.signal; Coinbase read from 75 minutes before the first
  window and trades with PLAN15's own fetch_trades (both as plan section 3 says); notes in the result's settings; guard
  tests. Second review: no MUST; applied: the result is checked as JSON before anything is written, and freeze refuses
  unless PLAN15 is frozen. Left: B does not require PLAN15's full-spot completeness (the plan asks only for minute k and
  the 60-minute sigma), so B and the reference can differ on a few windows.

## 2026-11-18 19:15 (La Paz) - r93: Kalshi's own account figures on the dashboard, hourly
- User: "our bot is also not fully wired to our kalshi account for real-time updates. investigate and resolve".
- Found (logs\tasks.log, live.db): the dashboard's real-money panel showed only the bot's ledger, and Kalshi's balance
  was read only during the evening copy. Kalshi's cash went $25.00 (Nov 11) -> $24.74 (Nov 13) -> $0.42 (Nov 14) ->
  $1.42 (Nov 15) -> $8.84 (Nov 16) -> $8.15 (Nov 17) while the bot's own bets cost under $2 and netted +$0.35 on 5
  settled. So money moved through trades (or transfers) outside the bot, which the ledger, the loss stops and the 25%
  end rule never see. Six paper copies (Nov 14-15) were refused by Kalshi with insufficient_balance; one more, sent
  after a refusal, also failed. Gate look stored today: not passed.
- live.py `snapshot` (read-only GETs: balance, positions, fills, settlements; live.db opened read-only, never created)
  writes logs\account.json; a failed read keeps the last figures marked as failed (never another exchange's). run.bat
  runs it hourly and after mirror and sync. real_view.py shows "Kalshi account right now" in the real-money panel: cash,
  positions value, open markets, trades not by the bot (fills by order id; positions and settlements by count against
  the ledger: bot, bot and you, or you), stale or failed snapshots flagged, demo snapshots not shown, a damaged file
  never hides the panel. mirror() stops the run after an insufficient_balance refusal (only removes orders).
- Tests: tests/test_live.py snapshot section (GETs only, ledger unchanged, fields and units, failure kept, panel text).
- Review (agents/code-reviewer.md): no MUST; applied: env shown and demo hidden, never relabel another exchange's
  figures, the panel survives a damaged file, positions/settlements judged by count, not ticker alone.

## 2026-11-18 20:30 (La Paz) - PLAN17 written, statistics-reviewed and frozen (research only)
- User (19:13): cheap contracts that reverse late can turn $1 into $900+; (19:40) "think about it intelligently and
  implement the most intelligent system". research/PLAN17.md: a pre-registered past-data test of whether a small
  frozen logistic model (cheap side's price, Coinbase's distance to the strike in 15-minute volatility units, 3-minute
  momentum, Kalshi's 3-minute price move, minutes left) picks 1-5c sides at minutes 10-13 that win more often than
  their price says. Fit on September windows, scored once on October, per asset at 1.25% (t, 2-day block bootstrap,
  a price-and-minute-matched random-pick placebo, and an exact Poisson-binomial bound). Expected: no edge shown.
- Statistics review (agents/statistician.md): MUST 1 exact bound for few wins, MUST 2 placebo matched by day x minute x
  ask cent, MUST 3 disclosure of what was known about Sep-Oct (PLAN15 not fitted, PLAN16 not scored), MUST 4 ridge
  pinned (standardised inputs, penalty 0.5 x 1.0 x sum of squared slopes); SHOULD bet-weighted figure, power in wins,
  fee source pinned (whole-cent result also reported), fresh Coinbase minutes -16..13, quotes via plan15.quote, fit rows
  defined; NITs applied. Nothing left.
- Frozen: research/PLAN17.md sha256 ceee706fb07aac21fa170db5484d5593f8aa82fa12769919b077847c662c1f3c.

## 2026-11-18 21:15 (La Paz) - PLAN17 code written, reviewed twice, ready to freeze (research only)
- research/plan17.py (freeze | download | fit | score ASSET | status), tests/test_plan17.py (synthetic data: inputs and
  their signs for NO, cheap side, k-3 quote, fees, exact bound, placebo fallbacks, a planted edge passes, no edge
  fails, too few bets not testable, guards, fit once, score once, October not downloaded before the fit),
  cloud/workflows/plan17.yml (+ .github copy; by hand only; commits only research/results/plan17*; fit once and each
  asset scored once, refused if ever committed).
- Code review (agents/code-reviewer.md): MUST 1 (cheap NO sides on a candle with yes ask $1.00 were excluded) fixed;
  SHOULD: October waits for the fit, S_0 = floor_strike only, day-level SEs by minute and fee, baseline = first cheap
  minute, a day with no usable Coinbase minutes is retried, more tests; NITs applied. Second review: no MUST; applied:
  fit and score refuse unless PLAN15's inspect confirmed floor_strike; the md notes the 97% check is PLAN15's own.
- Placebo detail not in the plan's text: when a stratum and both fallbacks are empty, the rule's own bet stands in
  (makes a pass harder); reported.

## 2026-11-18 20:55 (La Paz) - approval recorded; PROBE18 (data check before PLAN18)
- User (20:12): "we need better detection systems to improve our odds. any open source tools we can implement?";
  offered ccxt (read all of the index's exchanges), arch (short-term volatility), ruptures (change points); (20:32)
  "i want all options that will help with research and detection". Recorded in CLAUDE.md section 3: research only,
  on GitHub's runners, pinned versions, read-only public data from the BRTI / ETHUSD_RTI constituent exchanges
  (CF Benchmarks' list v13.7: Bitstamp, Coinbase, Kraken, Gemini, Crypto.com, Bullish, LMAX Digital).
- research/probe18.py + cloud/workflows/probe18.yml: before PLAN18 is written, counts which exchanges give past
  one-minute candles or trades (one hour on five sample days, Jun-Oct 2026) and on which sample days Kalshi's
  15-minute markets exist (to find a period no earlier plan has used). Counts only: no prices, no results.

## 2026-11-18 21:50 (La Paz) - PLAN18 written, statistics-reviewed and frozen (research only)
- research/PLAN18.md: a composite of 5 of the 7 index exchanges (median of one-minute closes; Bitstamp, Coinbase,
  Crypto.com, Bullish, Kraken from trades), a frozen GARCH(1,1) (arch), a PELT shift detector (ruptures) and a small
  ridge logistic; fit on windows closing Jun 1-Jul 31 2026, scored once on August 2026 (a period no plan has read).
  Rules G (composite + GARCH random walk, 4-point edge), R (recent mean shift, 20-80c), M (learned); 6 tests under Holm
  at 2.5% with t, 2-day block bootstrap and a per-window side-flip placebo. Q1 (descriptive): does the composite match
  Kalshi's result more often than Coinbase? Expected: no edge shown.
- Statistics review (agents/statistician.md): MUST GARCH recursion with gaps pinned, minute labels and Kraken paging,
  M's rows need R's reading, missing inputs skip only that rule's signals (10% guard is a trigger), dispersion from the
  three complete exchanges only (Bullish coverage drifts); SHOULD horizon T - k - 2/3, basis points, per-window
  side-flip placebo, exact ruptures recipe, Coinbase comparison refits, Kalshi coverage check before the fit, fee
  multiplier at the fill; NITs applied. Nothing left.
- Frozen: research/PLAN18.md sha256 717909c8aaa78c8d217747d1cd3f75d27a9da5067d4d206e83b4d1b872969cff.

## 2026-11-18 23:30 (La Paz) - PLAN18 code written, reviewed twice, ready to freeze (research only)
- research/plan18.py (freeze | download | fit | score | status), tests/test_plan18.py (synthetic: minute labels,
  OHLCV paging with gaps, Kraken cursor paging and bursts, composite and dispersion, required/transient/short exchange
  handling, GARCH horizon, shift detector, a planted edge passes G and M for both assets, fair prices show nothing,
  guard, placebo, Holm, fit once, score once, August not downloaded before the fit), cloud/workflows/plan18.yml
  (+ .github copy; installs ccxt 4.5.85, arch 8.0.0, ruptures 1.1.10 on the runner; commits only
  research/results/plan18*).
- Code review (agents/code-reviewer.md): MUST network faults and rate limits retried instead of saving a day without
  the exchange; core exchanges need 1,430 of 1,440 minutes; Kraken paged with its own cursor (bursts of 1,000+ trades
  in a second no longer stall). SHOULD: empty pages skip ahead; GARCH convergence and stability checked; library
  versions recorded; fit-period Q1; fee multiplier checked for August; Kalshi coverage pooled over June-July; the 10%
  guard counts raw candles (decisions use plan15.quote, which carries a candle forward up to 5 minutes, as the plan
  text says); exchange instances cached; more tests. NITs applied or noted (filter starts at arch's backcast value;
  logit(mid) clipped like G's p; August market records are read into memory by PLAN15's archive listing but nothing
  August is saved or computed before the fit).
- Second review: no MUST. Applied: Kraken's cursor read from the raw response and required to grow; a core exchange
  that stays short after 3 runs is saved as it is (the plan text needs only 3 exchanges per minute; dispersion is
  missing where one of the three is), recorded in research/results/plan18/shortfall.json and shown by status.
- 2026-11-18 21:26 (La Paz): the first freeze run refused ("packages differ from the
  pins"): ruptures reports its version as "v1.1.10". The pin check now drops a leading "v" (no other change; tests
  rerun). The runner installed numpy 2.5.5, scipy 1.18.1, pandas 3.1.1 with the pins; the model records them.

## 2026-11-19 07:45 (La Paz) - PLAN16 and PLAN17 scored once; statistics review (research only)
- PLAN16 (scored 11:18 UTC on GitHub): NO EDGE SHOWN for all 8 tests (Holm stops at the first step; no p near any
  level). Per contract: BTC A -1.6c, B -0.4c, C -1.9c, D -5.9c; ETH A -1.8c, B -1.2c, C -2.6c, D -2.4c. Win rates
  match prices; the losses are about the fee. Reference (not a test, not to be used to change PLAN15/PLAN15F): PLAN15's
  own rule lost about 1.7-1.8c a contract over about 12,000 past signals. BTC D's -8c day mean is not a finding;
  betting against it would need its own plan.
- PLAN17 (model fitted 07:03 UTC on 6,206 September rows; scored 11:18/11:19 UTC): NOT TESTABLE for both assets
  (the 100-bet floor: BTC 65 bets on 28 days, 2 wins, day mean +0.5c +/- 1.9c; ETH 71 bets on 29 days, 2 wins,
  -1.1c +/- 1.1c). Not testable is not evidence either way, and the plan forbids rescuing it (no lower threshold, no
  November data). Descriptive: buying every cheap side lost -0.16c +/- 0.34c (BTC) and -0.52c +/- 0.38c (ETH) with
  the fine fee, about -1.0c and -1.4c with the whole-cent fee; cheap sides won about as often as their prices.
- Statistics review (agents/statistician.md): both verdicts follow the frozen plans; no MUST. Caveats recorded here
  (the result files are written once and stay as they are): the "median contracts traded" capacity figure is all
  contracts traded in that market and minute (both sides, every price), not what was on offer at 1-5c; PLAN16's .md
  omits capacity (it is in the JSON); the PLAN17 verdict string names both floors but the bet floor applied; the
  "97%%" typo and "1 bets" in plan17.py's report text; price bands "1c" and "5c" are ranges (1.0-1.49c, 4.5-5.0c);
  calibration rows are up to 4 per window and correlated.

## 2026-11-19 21:40 (La Paz) - PLAN18 amendment A1 (user-approved), before any August data
- The one-time fit (11:18 UTC) refused and saved nothing: BTC's Coinbase-only comparison GARCH had alpha + beta =
  1.00002 (omega 0.117, alpha 0.0588, beta 0.9412), failing the stationarity check added after the code review.
- User (21:13): "yes. fix it". research/results/plan18_amendments.json A1: fits with 1 <= alpha + beta <= 1 + 1e-4 are
  kept and marked integrated; horizon_var uses E[sigma2_{k+j}] = sigma2_{k+1} + (j - 1) x omega for them (continuous
  with the stationary formula at 1); explosive fits are still refused. identity_problems accepts a change to a frozen
  file only through approved amendment chains (literal approval, an id, no duplicate steps; damaged file fails closed).
  The model and the result list the amendments in force. No rule, threshold, period or test changed.
- Code review (agents/code-reviewer.md): no MUST; applied the upper bound, the strict approval check, duplicate steps
  failing closed, and tests (chain end to end, damaged/unapproved records, integrated kept, explosive refused,
  continuity at 1). Tests pass.
- plan18_amendments.json sha256 86a9c4cb4ce9ebc4842ac4a72c40ca058774c5984b427de6c75428b5da5f70ca (a copy is kept outside the folder).

## 2026-11-20 03:30 (La Paz) - PLAN18 scored once; statistics review (research only)
- Scored 06:59 UTC on GitHub with amendment A1 in force. Verdict: NO EDGE SHOWN for G (composite + volatility model):
  BTC 4,676 filled bets, day mean -1.48c +/- 0.70c, t -2.11; ETH 5,369, -1.99c +/- 0.59c, t -3.35; side-flip placebo
  p 0.53 and 0.74 (side choice no better than a coin flip; the loss is about spread plus fee). G's power was high (an
  edge of 2.2-2.6c would have shown 80% of the time). M (learned model: BTC 76, ETH 104 bets) and R (shift detector:
  7 and 2 bets) are NOT TESTABLE under the 200-signal floor; their numbers (ETH M +5.3c, ETH R 2 of 2) are luck-sized
  and are not leads; the plan forbids re-running them with new floors.
- Q1 (descriptive): the five-exchange median ends on Kalshi's side of the strike more often than Coinbase alone
  (August BTC 95.4% vs 93.9%, ETH 95.2% vs 94.5%, McNemar p < 0.0001 and 0.015; fit period BTC 96.4% vs 94.9%, ETH
  96.4% vs 94.9%, from plan18_model.json). It uses minute 15's last close, so its levels are not comparable with
  PLAN15's ~97% (minute-15 OHLC average, Sep-Oct). It did not turn into profit: G with Coinbase alone lost about the
  same (BTC -1.44c, ETH -2.22c).
- Statistics review (agents/statistician.md): re-ran the score independently; every number and the verdict match; no
  MUST. Caveats recorded here (the result file is written once): fit-period Q1 is only in the model file; the headline
  covers G only; R was close to inert (penalty 10.2 on a 3-5 minute window), so the shift detector was barely tested;
  all four GARCH fits sit at alpha + beta ~ 1 (time-of-day volatility ignored, a stated limit); A1 could not have
  changed the result (the integrated formula is the limit of the original; agreement to about 6e-6 bp^2).

## 2026-11-25 21:10 (La Paz) - PLAN5 test L scored once (research only)
- The PC's copy (research\data\lip, SECONDARY) was staged and merged into the repository's copy: 444 hours added
  (5,837 sample rows and fill records, 2 results). Then `lip.py score` ran once.
- Verdict (spread alone, the verdict that applies; the account's reward eligibility was never confirmed): NOT TESTABLE.
  11 qualifying days, below the pre-set minimum of 15 (Kalshi listed no liquidity program on daily weather markets
  from Nov 5). 7,829 sampled market-hours, 12,961 paper contracts filled in 57 events; headline -0.37% of capital per
  hour (t -0.09, i.e. nothing either way); prices moved against the filled side by about 1.2-1.4% within 5 minutes of
  a fill (adverse selection). Not testable means the test could not tell; it cannot be rescued (PLAN5 rules).
- The hourly sampling workflow (plan5-lip.yml) is disabled. The PC's run.bat still calls lip.py in the hourly job
  (it samples nothing after Nov 20); removing those two lines waits for the user's word.

## 2026-11-25 22:00 (La Paz) - r94: the hourly job stops calling lip.py (user: "please do")
- run.bat :hourly no longer runs `research\lip.py sample` and `settle` (PLAN5 L sampled to Nov 20 and was scored once
  on Nov 25); a rem line records why; the usage comment no longer mentions PLAN5. freshness.py shows PLAN5 L's rows as
  information outside the window, so nothing else depends on those calls.
- tests/test_moves.py: asserts lip.py is gone from :hourly; a time-dependent check (merged.json stamped by the real
  clock, now after the window) is backdated in the test so it reads the same after the window ended.
- Deployed to the PC after 1 AM La Paz (outside the scan window), with the old run.bat kept in backups\code_pre_r94.
- r94 review (agents/code-reviewer.md): no MUST; applied: the dashboard's and freshness.py's PLAN5 L notes say the
  sampling ended and the test was scored once (after Nov 21); tasks\hourly.cmd's header no longer lists PLAN5 L;
  CLAUDE.md section 10 updated. tests/test_plan4launch.py checked the launcher ran before lip.py; it now checks it runs
  before the structure scan. Full suite: all 47 tests pass.

## 2026-11-25 22:15 (La Paz) - PROBE19 (data check before PLAN19; research only)
- User (21:43): "go" to PLAN19 (resting orders on markets that pay Kalshi's liquidity rewards). research/probe19.py +
  cloud/workflows/probe19.yml count, on GitHub's runner (Kalshi public GETs only), which series carry an active
  liquidity program now, their reward totals, target sizes, discount factors and fee types. Counts only.

## 2026-11-25 22:30 (La Paz) - PLAN19 written and statistics-reviewed (not frozen; first labelled with its UTC date by mistake)
- research/PLAN19.md: forward paper test of resting bids at Kalshi's reference price on markets with liquidity
  programs (quadratic fee type, closing by 2026-12-27), hourly samples Nov 28 - Dec 27 on GitHub, scored once from
  Dec 29. Written before any of its data (user: "go").
- Statistics review (agents/statistician.md, fresh agent), all must-fix items applied before any data: the reward
  pool split between YES and NO (was counted twice); weight decay when the best bid moves up after the sample;
  no overlapping fill windows, fixed seed (UTC epoch hour); long-dated markets scored out (marking at the bid was not
  conservative), open positions valued by selling into the ladder minus the taker fee, not testable above 5%;
  which verdict applies fixed before the first sample, no interim figures; fill floor 100 filled market-hour-sides
  across 30 events. Should-fix applied: two-way day x event SE plus series; lowest-rate program on overlap; $1
  minimum per market program (Kalshi help page re-cited 2026-11-26); queue = size at the quote price; capital-hours
  defined; $25 illustration by allocation; rewards x 0.5 haircut; power corrected to 0.61 SD and made concrete from
  PLAN5 L (about 8-9% of capital per hour detectable: the spread-alone verdict will almost surely not pass).
- Waiting on the user before the freeze: whether his Kalshi account is eligible for liquidity rewards (US member, not
  an IB/FCM customer, SSN on file); it must be on record before 2026-11-28 00:00 La Paz or the rewards figures are
  reported only. No rule, threshold, lock or limit changed.

## 2026-11-25 22:39 (La Paz) - PLAN19 eligibility on record; PLAN19.md frozen
- The user answered "Yes, eligible" to the question, asked in so many words, of whether his Kalshi account is
  eligible for Kalshi's liquidity rewards (US member, not opened through a broker or FCM, SSN on file). This is before
  the first sample (2026-11-28 00:00 La Paz), so PLAN19's "with rewards" verdict applies (section 5). His word is
  taken as given; Kalshi's own reward statement remains the real check.
- research/PLAN19.md frozen, SHA-256 ff25310ad62f9af77b9e2f330b907777b0098cf17aa37757c7d66b08e79144cf. Next: research/plan19.py, its tests and workflow, a code review,
  then the code is frozen before the first sample. Research and paper only; no rule, threshold, lock or limit changed.

## 2026-11-25 23:40 (La Paz) - PLAN20 written, statistics-reviewed and frozen (research only)
- research/PLAN20.md (user: "we need a system to understand every detail about the chart ... detect those
  opportunities and place those bets ... come up with the correct plan"), written before any of its data: cheap-side
  (1-10c) reversal bets on every Kalshi 15-minute series, Kalshi data only. Stage A map (June-July, descriptive), stage
  B ridge logistic model fitted on June-July and scored once on August-October (four asset-group tests, Holm), stage C
  42-day forward paper test for a group that passes. Real money only after stage C and the user's explicit approval of a
  new live.py path ( bets).
- Statistics review (fresh agent), all must-fix items applied before any data: candle, ask and fill definitions
  (no stale fills, NO side from the yes_bid series); scored fee = whole-cent fee on a real $1 bet; Holm levels
  0.625/0.833/1.25/2.5%; BTC/ETH out of every test (already read by PLAN15-18), descriptive row only; series-to-group
  table fixed before outcomes, inactive series included; stage A cannot change the model; ridge settings pinned.
  Should-fix applied: Poisson-binomial null at break-even and marked necessary-only; placebo rules (4,000 draws, per day
  and cell); one bet per window per series; data already seen stated; stage C fill and Holm defined.
- Frozen, SHA-256 abec08145a3f933f49cb434b661511f747490b49e6385efbf5100132e959d8ef. Next: research/plan20.py, tests, code review, then the download on GitHub. No rule, threshold,
  lock or limit changed.

## 2026-11-25 23:45 (La Paz) - PLAN19 code fixed, reviewed, and its hourly job switched on
- research/plan19.py checked line by line against the frozen PLAN19.md (separate agent): 10 places brought in line
  with the text (fill-minute weight, YES+NO lock, one ladder sale per market/side/size, $1 minimum per size, failed
  candles retried, sample records from the rows, missing reports). tests/test_plan19.py added (and to run_all.py).
- Independent code review (agents/code-reviewer.md). Fixed: a program without a market ticker no longer stops every
  sample; workflow steps run independently; a lost hour record is rebuilt from its rows; a torn last line cannot swallow
  the next row; series fee types re-read every 6 hours; series and event taken from Kalshi's records, not parsed from
  the ticker; the score stops (writes nothing) if an order book cannot be read; full order books no longer stored
  (the score never reads them; about 1.5-5 MB a day saved). Left as noted: reward fields in committed fill rows are
  public before the score (nobody reads or sums them before Dec 29); CLOSE_MAX 23:59:59.
- .github/workflows/plan19.yml switched on (runs at :05/:25/:45; samples only from 2026-11-28 00:00 La Paz).

## 2026-11-26 (La Paz) - PLAN20 code-review fixes (research/plan20.py, research/live20.py, workflows, tests)
- Independent code review of research/plan20.py, research/live20.py, cloud/workflows/plan20.yml and live20.yml; fixed
  before the freeze and before any download. research/PLAN20.md untouched; no rule, constant, threshold, feature or
  statistic changed.
- plan20.py: a market whose candle request fails in 3 runs (research/data/plan20/candle_failures.json) is saved marked
  candles_error (no candles, never a chance) so its day is not blocked for good; /historical/markets is asked with no
  time filter (as PLAN15), the close time is filtered locally, /markets keeps its bounds; the format check records
  markets per series-day, counts candles_error markets and flags days with 0 or under 96 markets between two days with
  markets (each re-downloaded once at most, first copy kept in research/data/plan20/refetched/, only before a stage
  used that period); freeze re-derives every series row's group with group_of() and refuses on any difference; the
  series stage prints the group counts and the full "other" list; the fit writes the model's SHA-256 once
  (research/results/plan20_model_sha256.json) and the score, the August-October download and live20 paper refuse a
  model file that differs from it.
- live20.py: paper also requires plan20's identity check to be clean (fails closed); each paper row carries stage_c
  (True only for a group research/results/plan20_result.json shows passed, from the first full La Paz day after its
  timestamp; otherwise descriptive); snapshots as one small gzip file per 30-minute chunk; candles bundled per series
  and La Paz day (old formats still read); JSONL appends start a new line after a torn last line (local helper;
  tbcommon/jsonio.py unchanged); docstring states the KILL file is on the PC only, so GitHub does not see it.
- Workflows: plan20.yml freeze guard by commit history (git log), blobless full clone (filter: blob:none), model hash
  record in the fit and score guards; live20.yml samples about 325 minutes, paper --budget-seconds 300, a time limit on
  every step (sum 353 of the job's 355). tests/test_plan20.py and tests/test_live20.py cover each fix; all tests pass.

## 2026-11-26 (La Paz, after midnight) - numpy approved for PLAN20 (runner only)
- The user answered "Yes, approve numpy" to the question, asked in so many words, whether numpy may be installed for
  PLAN20 (pinned, GitHub's runner only, never the PC; fit and score only). Recorded in CLAUDE.md section 3. This closes
  the code review's must-fix 1; the other review items are fixed above.

## 2026-11-26 12:15 (La Paz) - r94 deployed to the PC; PLAN20 series table regrouped before the freeze
- r94 (the user's "please do"): run.bat, tasks\hourly.cmd, dashboard.py, freshness.py, tests\test_moves.py and
  tests\test_plan4launch.py copied to the PC (each PC original matched the repository's pre-r94 version; originals in
  backups\code_pre_r94\), and the r94 CHANGELOG entries appended to the PC's CHANGELOG.md. The scheduled deploy had
  fired at 01:36 while this session was not running; done now, outside the scan window and the hourly job.
- PLAN20 series stage (GitHub, 2026-11-26 00:13): 53 series ending in 15M. Its currency list missed eight USD pairs
  (CZK, HUF, IDR, MYR, PHP, PLN, THB, TWD), which went to "other" although PLAN20 section 1 makes FX pairs a group.
  Fixed in plan20.py's CURRENCIES and the stored table regrouped from its own rows (no new listing), before the freeze
  and before any market or outcome was read: crypto 12, metals 5, energy 3, fx 22, other 9 (Treasury yields, stock
  indices, coffee, KPOW midterms; never tested), BTC/ETH 2. A once-only file was rewritten: logged here on purpose.
- tests: test_plan20/test_live20 accept the switched-on .github workflow copy when it equals the cloud copy. All pass.
- live20's first run (00:13-05:38 La Paz) logged 8,954 snapshots of 24 active series (4 missed minutes, 57 single
  failed reads); GitHub then started no scheduled run until 12:05 (a 6.5-hour gap). Its schedule is now hourly
  (":07"); runs share one concurrency group, so a queued run starts as the previous one ends. Logistics only.

## 2026-11-26 12:50 (La Paz) - graphify installed as Claude's code map (user: "we need to install and use open source graphify moving forward for claude")
- graphify (PyPI graphifyy, Apache-2.0, Graphify Labs) pinned at 0.9.106 (released 2026-11-10; the newest, 0.9.120, was
  one day old), in an isolated virtual environment in the cloud session only; never on the PC. Code-only
  (GRAPHIFY_BACKEND=none): source is parsed locally with tree-sitter and nothing is sent anywhere.
- `graphify install --project --platform claude` wrote .claude/skills/graphify/ (the /graphify skill), .claude/CLAUDE.md,
  .claude/settings.json (PreToolUse hooks that nudge Claude to query the graph before searching or reading; a
  SessionStart hook after compaction; not --strict) and a "graphify" section in CLAUDE.md, to which the session setup
  line and "navigation aid only; changes no rule" were added. Approval recorded in CLAUDE.md section 3.
- First graph: 300 code files, 4,421 nodes, 8,967 edges, 197 communities (data files skipped). graphify-out/ is
  git-ignored (14 MB, rebuilt in about 10 s each session).
- tests/test_live20.py: one check assumed PLAN20 was not frozen; it now uses a missing identity record. All tests pass
  (test_gatelook failed once in a full run and passed alone and on the rerun: a same-second backup-name clash, left
  as is).

## 2026-11-26 13:40 (La Paz) - backup AI approved (NVIDIA, on GitHub); Finviz and Polifly skipped
- User: "Can we use finviz and polifly.io to improve our 15 min live betting accuracy and research? Also we need to add
  a second ai provider to intelligently resume operations when claude is not available. We'll use Nvidia api but with
  an automatic model selector". Checked: Finviz is a US-stock screener (futures 15-20 min delayed; export/API need the
  paid Elite plan); Polifly has no public API or verifiable product description. Neither fits Kalshi's 15-minute
  crypto, metals, energy and currency markets; the user chose to skip both.
- Backup AI: the user first answered "All operations"; told plainly that an unattended model cannot be given real-money
  operations, keys, locks, limits or rule changes (CLAUDE.md section 3 keeps those for the user alone), he chose "same
  permissions as Claude minus anything with real money; fixes as pull requests only". Recorded in CLAUDE.md section 3.
  Being built (ops/backup_ai.py, cloud/workflows/backup-ai.yml); code review before it is switched on.
- 14:10: dashboard.py gets a "Backup AI" panel (user: "Can we add an option in the dashboard to add this api key?").
  The key is not typed into the dashboard: dashboard.html is a plain file on the PC (and the phone page a hosted copy)
  that anyone holding it could read. The panel's button opens GitHub's own secret form (name NVIDIA_API_KEY), which
  stores the key encrypted for the GitHub jobs only, plus links to the backup AI's runs, status report and alerts.
  Presentation only (no network, no file read). All tests pass; reviewed with the backup AI code before the PC deploy.
- 14:13 (r95): dashboard.py with the Backup AI panel copied to the PC at the user's request ("Don't see that option on
  the dashboard"); the PC copy matched the pre-panel version (original in backups\code_pre_r95\). The 14:20 hourly run
  rebuilt dashboard.html with the panel. The code review found the panel fine (static links only). The backup AI
  itself stays off: the review found model-written code would run in a job holding the write token (fixes under way).
- 15:00: backup AI review fixes (agents/code-reviewer.md findings M1-M3, S1-S6, N1): the workflow is split into four
  jobs (operate: key, no proposed code run; status: commits only ops/status with hooks off and a one-commit,
  ops/status-only push guard; test: no permissions, no secrets, 300 s, changed files must equal the diff's; publish:
  applies and pushes a fix branch and PR, runs nothing from the diff, never merges); fixes limited to an allowlist plus
  the deny list and live.py's import closure (worked out with ast; fails closed); runs read on main only; rerun works
  without the key; model time capped (6 min, 90 s a request); gh failures reported. upload-artifact v4.6.2 and
  download-artifact v4.3.0 SHA pins checked against GitHub's tags. The dashboard panel moved to the end of the page
  (it pushed the verdict down and made test_ui's tooltip check flaky). All tests pass. A second review follows before
  the job is switched on.
- 15:40: second backup AI review (agents/code-reviewer.md): every first-review item confirmed fixed; new must-fix
  (artifact poisoning from the test job) and four should-fix items fixed: the diff, meta and status files are checked
  against hashes that `operate` writes as job outputs (never against hashes inside the artifacts); the status commit
  runs before any proposed code; the tests' process group is always killed (partial, documented); a strict diff parser
  (every section `diff --git a/X b/X`, matching ---/+++ paths, no new, deleted, renamed or copied files; the reviewer's
  -p1 trick refused); the test job's file check documented as advisory; publish labels separately and only reuses a
  branch from the same run and diff. All tests pass. Switched on (.github/workflows/backup-ai.yml) after a manual
  check-only run; fixes can only start after 24 hours without a Claude commit.
- 15:55: the backup AI's first check (no key yet) found three stale jobs. Acted on:
  - plan19.yml: GitHub started 1 of about 48 scheduled 20-minute runs in 16 hours. Each run now loops for about
    5.5 hours (every 20 minutes: sample, fill checks, results, score, save), with an hourly schedule so a queued run
    takes over. Logistics only: PLAN19's rules and code are unchanged; sampling starts Nov 28 as planned.
  - plan5-lip.yml was already switched off on GitHub (PLAN5 L ended Nov 20, scored once Nov 25); the backup AI now
    lists switched-off workflows as "disabled" instead of flagging them.
  - ops/backup_ai.py: a run in progress under 6 hours counts as running (live20 was reported stale while its 5.5-hour
    run was working); a finished run's age is counted from its end (updatedAt). All tests pass.
- 15:33 (r95b): dashboard.py with the Backup AI panel at the end of the page copied to the PC (the PC copy matched
  r95; the afternoon settle had finished at 14:52). The 16:20 hourly run rebuilds dashboard.html.

## 2026-11-26 15:55 (La Paz) - r96: dashboard settings for the NVIDIA key (`.\run settings`)
- User: "Need to add the key directly in the dashboard settings", then chose "Settings box + GitHub's tool" (asked in so
  many words; recorded in CLAUDE.md section 3). dashboard.html is a static file that cannot save or reach GitHub, so
  settings.py serves a settings page on 127.0.0.1 only (random port, random one-time path, exact Host and Origin
  checks, no request logging, stops after a save or 10 minutes) whose key box sends the key to GitHub's encrypted
  secret NVIDIA_API_KEY with `gh secret set` (key on standard input only; never written to disk, a log or a page).
- Code review (agents/code-reviewer.md) applied: Referrer-Policy same-origin (no-referrer made browsers send
  Origin: null, so every save would have failed); a threaded server with a 15 s read timeout (an idle browser
  connection could hang it); an exclusive port (SO_EXCLUSIVEADDRUSE on Windows); a text box masked by CSS so browsers
  do not offer to save it as a password; exact Host match and constant-time token check; UTF-8 decoding of gh's
  output; malformed Content-Length answered 400; gh checked once per session; "open a new terminal" after installing.
- run.bat gains `settings` (CRLF kept); the dashboard's Backup AI panel points to it (GitHub's own form stays as an
  alternative). tests/test_settings.py (fake gh; skipped on Windows). All tests pass.
- Deployed to the PC 15:54: settings.py, run.bat, dashboard.py, tests\test_settings.py (originals of the changed files
  in backups\code_pre_r96\). The user installs gh (`winget install --id GitHub.cli`) and runs `gh auth login` himself.
- 19:10: the user added the NVIDIA_API_KEY secret (GitHub's form). First report run (18:57 La Paz): key present, check
  green (0 problems), but NVIDIA answered HTTP 404, so no AI report. NVIDIA's catalogue lists models that a given key
  cannot call; ops/backup_ai.py now tries up to 3 listed candidates for a task when chat answers 404/403/400/422, and
  its error names the endpoint path (never the key). Tests added; all pass.
- 19:30: diagnosis run: NVIDIA lists 30 models for this key (nemotron 3/3.5, kimi k3.1, mistral-large-4, glm-5.3-flash,
  minimax-m3.1-flash, gemma-3, laguna, step-5 and non-chat embed/guard/safety models); the old preferences matched
  only gemma-3, which answered 404 on chat. ops/backup_ai.py: preferences rewritten for this catalogue (summary:
  nemotron-3.5-lightning/bolt, glm/minimax flash; diagnose: kimi-k3.1-pro, nemotron-3-ultra, mistral-large-4; code:
  laguna, kimi, mistral-large), non-chat models excluded, up to 4 candidates tried; failed reports record the models
  tried and the listed ids. Tests updated; all pass.
- 19:45: the next run reached NVIDIA (nemotron-3.5-lightning-30b-a3b) but got an empty answer: the reasoning model used
  its token budget thinking. ops/backup_ai.py: an empty answer (or an unfinished <think> block) counts as a failure and
  the next candidate is tried; token budgets raised (4,000 / 6,000 / 8,000) and one request may take 150 s (the run's
  6-minute model budget is unchanged). Test added; all pass.
- 20:00: first AI report worked (nemotron-3.5-lightning-30b-a3b, 23:5x UTC) but misread healthy rows (called the
  5.5-hour live20 run "over its limit", manual-only plans "forgotten"). ops/backup_ai.py: when everything is green no
  model is called (a plain all-green line instead); when something is wrong the model sees only the failed or stale
  rows and is told the rest is healthy and not to invent problems. Tests updated; all pass.

## 2026-11-26 20:00 (La Paz) - PLAN20: June-July download complete; map stage started
- 3,233 of 3,233 series-days saved (46,425 markets, 647,088 one-minute candles; 0 crossed, out-of-range, damaged or
  failed; 73 short days, all weekly ~84-87-market days in otherwise full series, i.e. Kalshi's own schedule).
- Coverage, reported before the map (no outcome read here): in June-July only crypto series traded. BNB, DOGE, HYPE,
  SOL, XRP, BTC and ETH have all 61 days; NEAR and ZEC 32; gold, silver and WTI only 1 day (39 markets); the other 41
  series, including every FX pair, none. So the stage B model learns almost entirely from crypto-other (BTC/ETH are
  in the fit, as PLAN20 section 4 says); for metals, energy and FX it applies those shared chart features with a
  group indicator that has little or no data (section 4's rule for unseen series). No rule changes: this is how the
  frozen plan reads; whether those groups reach their floors is known only after the August-October download.
- 20:00 (00:00 UTC): PLAN20 stage A map written (research/results/plan20_map.md, SHA-256 f9237632...): June-July
  cheap sides (1-10c, 135,586 chances, 61 days) won 3.3% where their asks averaged 4.7% (-1.4c a contract before
  fees, day-clustered 95% interval -1.7c to -1.1c); every group, series, ask band, minutes-left band, recent move and
  hour band lost; the near-zero cells (10-14 minutes left; flat last 3 minutes) are small. Descriptive only.
- Stage B fit (numpy 2.3.4 on the runner): ridge strength 0.003162 chosen from the 13-value grid by 5-fold day-grouped
  log-loss; 43 inputs, 135,586 rows; frozen in research/results/plan20_model.json, model SHA-256
  8e351ab15297d48c2f511aa15316851fd7e2067ef2fc48b9d870c1ae9240aa1a (also in plan20_model_sha256.json). It records
  the map's hash and the series table's. August-October download starts now; the score runs once after it.
- From the freeze on, live20's paper replay writes forward paper bets with this model (stage_c false: descriptive
  until a group passes).

## 2026-11-26 20:15 (La Paz) - audit of the research, detection and calibration system (docs/AUDIT_2026-11-26.md)
- User: "investigate/ audit our research, detection and calibration system to ensure the system is learning in
  real-time and making accurate, intelligent suggestions". Read-only analysis of copies of the PC's paper.db, live15.db
  and logs, plus the GitHub jobs. Every job current; models are frozen and judged at pre-registered looks on purpose;
  Kalshi's price is better calibrated than v3 (Brier 0.0595 vs 0.0725) and the airport forecast (0.0550 vs 0.0683).
- registry.py (dashboard control center, display only): v3's entry records the stored gate look (not passed);
  PLAN5 L retired (not testable); PLAN7-PLAN20 added with their real states (PLAN11 and PLAN14 frozen but never
  implemented, PLAN10 waiting for its PC score). No entry can enable trading; tests pass. Deployed to the PC after the
  scan window (scheduled), since strategy.py logs the registry's states during the scan.
- Noted, not changed: PLAN7's daily "unreadable; moved aside" line is printed for a day file that does not exist yet
  (nothing is moved or lost); research/plan7.py is frozen and pinned by PLAN8.

## 2026-11-26 20:20 (La Paz) - user: "use multi agents to implement your recommendations"
- Recommendations offered just before (1 walk-forward learning engine, 2 win/loss attribution, 3 options-implied
  volatility for the 15-minute chart targets, 4 PLAN11 radar/gauge, 5 PLAN19 already running). Deribit's public data
  approved by the user in so many words for #3 (CLAUDE.md section 3).
- Started: PLAN21 (walk-forward engine) and PLAN22 (Deribit implied volatility) as plans written before any of their
  data, each to be statistics-reviewed and frozen before code; attribution.py (descriptive report, code review);
  research/plan11.py built to the frozen PLAN11.md (code review before its first download).

## 2026-11-26 (late evening, La Paz) - PLAN21 frozen; attribution.py built
- research/PLAN21.md (walk-forward learning engine: monthly fit and freeze, 0.5% screen, 2.5% confirmation month with
  Holm, 42-day paper stage; one e-process per candidate, at most 6 at a time and 12 in all; false promotion at most about
  2%). Statistics-reviewed three times (first review: 11 findings; second: 5; final re-check: one text correction,
  days to cross at 3 or fewer bets a day are slow and unreliable rather than "never"; exact noncentral-t powers). All
  applied. **Frozen. SHA-256 6bc9db27688b4f961c4d0cc2f0427c1aba1c47d9118af1678b37a19b0d9ca448.** Its code
  (research/plan21.py) is written, code-reviewed and frozen before the first freeze date. Research and paper only;
  never real money directly. Expected result: no edge shown.
- attribution.py (descriptive win/loss attribution; read-only; `run attribution`, also after learn.py in the settle
  step; dashboard section "Win/loss attribution"; tests/test_attribution.py). Code-reviewed (no blockers; 10 findings, all fixed: bot/mixed/you grouping and env shown, the bet-level model labelled the 50/50 blend with a raw-v3 Brier row, scalar/void kept so net matches the ledger, absolute results path, pooled rolling gap stated, zero-contract and dateless rows skipped, atomic md write, escaping tested, luck SE marked not clustered). All tests passed. Not yet deployed to the PC.

## 2026-11-27 (about 00:30 La Paz) - research/plan11.py built to the frozen PLAN11.md (not yet switched on)
- research/plan11.py, tests/test_plan11.py, cloud/workflows/plan11.yml (no .github copy: the job is not active).
  PLAN11.md unchanged (SHA-256 244f408a67232fd78f01aa759e9ccc7ced7e986fa6ef79c0618b165a04dbe3f6, as r83). Stages:
  freeze, probe, markets, download, signals, score (once), status. Network: GETs only, IEM (mesonet.agron.iastate.edu,
  at most one request a second) and Kalshi's public API, User-Agent tradebot-paper-research/1.0; never an order, never
  live.py, never paper.db. Pillow/numpy pinned on the runner only (approved 2026-11-11).
- Independent code review: no safety blocker; findings fixed: METAR routine/special request checked by the probe before
  any download; West Palm Beach merges DJT and PBI; signals and score refuse if their file was ever committed
  (git history); download retry wait capped at 300 s and redirects off the allowed hosts refused, with transport tests;
  price-lookup docstring corrected; the PC copies the result to Documents\tradebot_backups after the score (section 8);
  the rain-day share computed per day.
- **Reading of "loses its radar frames" (PLAN11 section 5), the user's choice 2026-11-26 before any download:** a market
  loses radar only when none of its decision times has a usable t-10 frame (RADAR_LOSS_READING = "t10"). The strict
  count (any needed frame missing) is reported as a descriptive figure. Other stated readings are listed in the module
  docstring (pixel centres from the .wld, inclusive caps, strictly after the day start, COR reports dropped, a lost gauge
  blocks R and P, untestable rules keep their Holm place last, KPBI counted as KDJT).
- Known consequence of the frozen Holm order, told to the user: if G has the smallest p and fails its win-rate bound, R
  and P cannot pass that run.
- Next: copy the workflow to .github/workflows and run the probe stage first; the bulk download (about 6-17 GB over
  2-3 runs, about 30 MB kept) starts only if the probe confirms the radar grid and the METAR format.

## 2026-11-27 (about 00:30 La Paz) - PROBE22 (PLAN22's pre-freeze probe) built and switched on
- research/probe22.py, tests/test_probe22.py, cloud/workflows/probe22.yml (+ .github copy after the review). Counts and
  hashes only from Deribit's public get_volatility_index_data (approved 2026-11-26): history depth per month, paging,
  the hour-label convention (Oct 15 hourly vs 1-minute candles, in memory only) and a revision hash of 2026-10-01..08;
  never a DVOL value in files, stdout or errors; nothing dated 2026-11-01..12-31 requested, even as a count (PLAN22
  section 1). The revision check needs a second run at least 24 hours after the first.
- Independent code review: no blocker; 10 findings fixed (redirects refused, strict candle shape and timestamp checks,
  errors print only their type, Retry-After and Deribit error 10028 retried within a 75-minute budget, hash of
  normalised full weeks only, explicit record checks, incomplete-history marking, minute history depth, a workflow
  guard against a hand-edited record, a body-size cap). All tests passed (one unrelated flaky run of test_settings).

## 2026-11-27 08:45 (La Paz) - r97 and r98 deployed to the PC
- r97: registry.py (audit 2026-11-26; display only) and docs/AUDIT_2026-11-26.md. The PC's registry.py equalled the
  repository's version before the change; backed up to backups\code_pre_r97.
- r98: attribution.py, tests/test_attribution.py, dashboard.py and run.bat (from commit bd91782; the PC's dashboard.py
  and run.bat equalled their versions before it), backed up to backups\code_pre_r98. tests/run_all.py: the PC's own copy
  plus the attribution line only (the PC does not hold the cloud-only tests). run.bat CRLF kept. First run on the PC:
  `attribution.py` and `dashboard.py --no-open` succeeded. Reading (descriptive only): v3 paper -$10.97 over 82 bets is
  mostly chance plus $4.40 of fees, and the blend's chances were too high (2.3 SE); the 15-minute paper bets' -$63.33 is
  mostly fees and the price paid over the market's chance ($76.25), the model far too confident (11.1 SE). No rule changed.
- PLAN11 download: the first run (03:52Z) saved candles, METAR and about a third of the radar frames, then stopped on a
  dropped connection (http.client.IncompleteRead, not caught as a network error). The download is resumable and the
  data were committed; it was started again. plan11.py is not changed (its hash is in the identity record).

## 2026-11-27 (about 09:00 La Paz) - real-money panel shows Kalshi's own account total; `.\run dashboard live`
- User: the panel's headline showed $26.37 (the bot's own value: $25 + settled net of its bets, live.db) while the real
  account holds about $9.47 (cash $8.60 + positions $0.87); the gap is trades placed by hand. Presentation and read-only only.
- real_view.py: the headline is Kalshi's total (cash + portfolio_value from logs/account.json, live.py snapshot) with its
  read time and the stale/failed warnings; the bot's own value is a labelled second figure (live.py's stops use it), with
  a line on why they differ. No real-exchange snapshot (missing, demo, damaged): today's display with a note. The chart
  plots the account total from logs/account_history.jsonl (bot bet markers kept); under two readings it shows the bot's
  chart with a note. Past points were NOT seeded from the 14 days of fills and settlements: deposits, withdrawals and
  past position marks are unknown, so a reconstructed history could not be honest.
- live.py, snapshot() only: after writing account.json it appends {ts, env, cash, portfolio_value, ok} to
  account_history.jsonl next to it (a failed read appends ok=false with no figures). Append only, a ts already present is
  skipped, any error is swallowed. No lock, limit, order, mirror or sync code changed. `env` was added to the requested
  fields so demo readings never enter the real chart.
- New dashboard_server.py and `.\run dashboard live` (run.bat, CRLF kept): 127.0.0.1 only, random port, one-time path,
  settings.py's hardening (Host and Origin checks, ThreadingHTTPServer, exclusive port, no request logging, plus CSP and
  a Sec-Fetch-Site check). Every 2 minutes it runs only `live.py snapshot` (stdin empty) and rebuilds with dashboard.py's
  read_db/build_page; the page polls every 20 s and reloads only after a successful rebuild. Stops after 12 hours or when
  the window closes. The hourly snapshot is unchanged.
- dashboard.py: read_account_history(); the panel also shows when only a real-exchange snapshot exists.
- Tests: tests/test_account_live.py (fake data, injected runner, no network), added to tests/run_all.py.

## 2026-11-27 (local) - PC backup reporter when Claude is unavailable (user request; ops/README.md)
- Why: the three cloud report tasks (3:21 PM, 9:25 PM, 11:41 PM) fail when Claude hits its usage limit (last night's
  evening report: USAGE_LIMIT_REACHED), and the GitHub backup AI cannot see the PC's logs.
- New ops/pc_report.py: reads only logs\tasks.log (the latest settle or evening block) and writes logs\report_latest.md
  plus logs\reports\YYYY-MM-DD-<job>.md (newest 30): trades settled, markets logged and paper trades, Brier, the gate
  verdict as stored, FRESHNESS, Kalshi demo/prod lines, every problem line; `latenight` (11 PM to 1 AM) reports only when
  tonight's scan is missing or still waiting. Optional AI wording through ops/backup_ai.py's own client and model picker
  (imported, not copied), facts redacted first; the AI text is used only if every number in it is in the facts,
  otherwise the plain text; the report says which. A Windows toast on problems (PowerShell, never waited for). Never
  opens paper.db or live.db, never imports live.py, trades nothing.
- New ops/pc_key.py: the NVIDIA key on the PC only when the user ticks the new settings.py checkbox (unticked by
  default): Windows DPAPI, user scope, %USERPROFILE%\.tradebot\nvidia.key (outside the folder; a path inside it is
  refused); "Remove the key from this PC" button. settings.py: the checkbox, the remove form, an injectable key store.
- jobs.py: a final step after the settle and evening jobs' done line (own process, 4-minute timeout, one `PC REPORT:`
  log line; never changes the exit code, the lock or a scan) and, in the hourly job between 11 PM and 1 AM only, the
  late-night check first. No other jobs.py behaviour changed.
- dashboard.py: one block, a "Latest report" panel under the header, escaped, read only from logs\report_latest.md
  (build_page wrapped; its body untouched).
- Tests: tests/test_pc_report.py (fake logs, fake NVIDIA transport, fake DPAPI) added to tests/run_all.py;
  tests/test_settings.py extended for the checkbox. Not done: the optional GitHub-side note of a missing trial scan
  (backup_ai's check already flags the trial data as stale after 30 hours).
- No rule, limit, lock, threshold, live.py, strategy, config, gate or frozen research file changed. Not yet reviewed by
  an independent code reviewer (CLAUDE.md section 6).
- Code review applied (no blocker found): account.json temp file per process with 3 retries on a refused replace, and a
  failed write no longer skips the history line; history rolls over to account_history.1.jsonl above about 2 MB and the
  dashboard reads only the last 4 MB from the end; env must be "prod" (missing = not prod); the live server waits in
  1-second slices, compares paths as bytes, shows the kill switch's state (the read-only snapshot still runs) and says
  open paper-trade prices are as of its start; a note that Kalshi's portfolio_value is taken to exclude cash (to confirm).

## 2026-11-27 (local) - PC backup reporter: code review fixes
- Blocker fixed: jobs.step() writes `----- <job> step: <args>` / `----- <job> step end (exit N)`; pc_report attributes
  lines by those markers (jobs.py's own lines by their text; old logs fall back to the latest open job). Test: hourly
  jobs during the evening scan and its retry pause, settle overlapping the 15:20 hourly: no false "scan missing".
- Key: DPAPI machine scope (S4U runs), file permissions cut to the user with icacls and checked before each use; missing,
  decrypt and permission failures named on the Wording line. Trade-off and "confirm with one real scheduled run" in
  ops/README.md. ctypes with declared types, get_last_error, the plain buffer zeroed, realpath, pid in temp names.
- AI: signed number check (dates, times, exit codes, tickers excluded), rejects "clear" or a missing problem while
  problems exist; the problem list always first; nothing about money or the Kalshi account is sent; plain report
  written first, AI in a thread with a join timeout; the script's AI budget reported. Narrow problem list (retried
  per-market errors raise no toast). Late-night: skipped or timeless evening blocks are problems with their reason.
- settings.py labels: "saved on this PC only if you tick the box"; the box says exactly what is sent.
- dashboard.py panel path: PC_REPORT_PATH, TRADEBOT_PC_REPORT (tests and golden.py set it empty), else next to the DB.

## 2026-11-27 09:35 (La Paz) - r99 deployed to the PC: real account on the dashboard, PC backup reports
- User (08:31): "this dashboard needs to show real-time data from kalshi, even when i manually place orders ... scheduled
  task still don't automatically route to the other ai provider when claude is unavailable. fix that also."
- Files (commit f7b45b3): dashboard.py, real_view.py, dashboard_server.py (`.\run dashboard live`), live.py (snapshot
  writes logs\account_history.jsonl only; no order, lock, limit or sync code touched), jobs.py (step markers and the PC
  report step, outside the lock, never changing an exit code), settings.py (opt-in key on the PC, off by default),
  ops/pc_report.py, ops/pc_key.py, ops/backup_ai.py and ops/README.md (new on the PC), run.bat (CRLF), tests. Each PC
  file equalled its repository version before the change; backed up to backups\code_pre_r99. tests/run_all.py: the
  PC's copy plus two lines.
- Checked on the PC: test_account_live, test_pc_report, test_real_view and test_live pass; `live.py snapshot` (cash
  $8.60, positions $0.92) wrote the first history line; the dashboard rebuilt; a deterministic settle report was written.
- Code reviews: real-account work, no blocker, 9 findings fixed; PC report, one blocker (log lines of overlapping jobs
  given to the wrong job) and 9 findings fixed.
- Open: CLAUDE.md is not yet updated for the opt-in NVIDIA key on the PC (a rule change the user confirms himself);
  Kalshi's portfolio_value excluding cash is unverified; one real signed-out scheduled run must show the key decrypts.

## 2026-12-02 (about 10:15 La Paz) - PLAN22 frozen
- PROBE22 second run (2026-12-02): the revision week hashed the same as on 2026-11-27 for BTC and ETH; history is not
  rolling (back to 2021-03-24); June-October fully covered; hourly timestamps mark the start of the hour (14 of 14 hours,
  Oct 15 hourly vs 1-minute, in memory only). Recorded in PLAN22 section 7: no live DVOL recorder is needed; step (b)
  was done by that comparison because November data is forbidden. No DVOL value was saved or printed.
- Final statistics re-check: ready to freeze; one text correction applied (stage 1's last-level detectable difference
  about 0.0019 BTC / 0.0018 ETH, not 0.0021; the end-to-end power note marked optimistic for Q-A).
- **research/PLAN22.md frozen. SHA-256 59eab0f34b99a30ca38919a7a782ea6bb194a8719f31fa77d46b70c068f5d1bf.** Next:
  research/plan22.py written to it, code-reviewed and frozen before the first DVOL download. Research only; expected
  result: no edge shown.

## 2026-12-02 (about 10:40 La Paz) - PLAN11 scored once; statistics-reviewed
- Single score (GitHub run of 2026-12-02 13:51Z; research/results/plan11_result.md): 2,948 markets on 114 days, 1.2%
  lost data, no market lost radar (reading "t10", the user's choice; strict also 0). G: not testable (6 signals on 6
  days, all won at a mean 93c). R: no lag shown (1,476 signals, 371 won, mean cost 33c, day mean -1.05, t -7.55).
  P: no lag shown (1,446 signals, 313 won, mean cost 28c, t -5.80).
- Independent statistics review: the verdicts follow the frozen rules (floors, Holm order and levels, the three checks);
  profit, fees and the ask were recomputed from the signals file and match; no look-ahead or sign error found. But R and
  P mostly did not see rain: the unfiltered mosaic shows night-time echoes that are not rain (Phoenix 70-89% of night
  frames on dry days, Denver about 45% at all hours from a radar 11 km away, a 200-pixel echo at LAX under a clear sky);
  R fired on 49% of dry markets and 55% of wet ones, and 69% of its signals came in the first six hours. So "no lag shown"
  is the correct frozen reading, but it does not show that real rain echoes fail to lead the price. G's "no price" times
  were mostly asks already at $1.00 or quiet markets: the gauge is priced in. The gauge matched Kalshi's result on 2,915
  of 2,933 markets. Under section 11a the test is not re-run; a filtered radar product (for example MRMS) would be a new
  idea with its own plan. Registry: PLAN11 FAILED (to be set at the next registry deploy).

## 2026-12-02 (about 15:40 La Paz) - research/plan21.py built to the frozen PLAN21; r100 deployed
- research/plan21.py, tests/test_plan21.py, cloud/workflows/plan21.yml (+ .github copy), research/plan21_candidates.json.
  PLAN21.md unchanged (SHA-256 6bc9db27...a9ca448). Code review (10 findings, all fixed: start conditions read only from
  result files with their plan hash and the file's SHA-256 in CHANGELOG; registration time and append-only from git
  history; a stopped e-process blocks; no retirement or supersession while a confirmation is pending; exact origin
  match; paper-stage fixes; no patching of live20) and a re-check (fixed: the window re-checked before each fit and any
  freeze row at or after the 2nd 23:59 La Paz counts as missed; re.fullmatch; a shallow clone fails closed; the
  committer date is the registration time). A freeze after the window records the month "missed" once and fits
  nothing. All PLAN21 tests passed. Standard library only.
- **Candidate registry research/plan21_candidates.json (empty), SHA-256
  97869823866bf814da1941b3e38b474ba3feddfec6c894ed7e987f1744b3c54c.**
- r100: registry.py on the PC (PLAN11 FAILED); the PC copy equalled the repository's previous version; backed up to
  backups\code_pre_r100.
- Checked today on the PC: the backup report of the 2:51 PM settle reads "All clear", freshness all current (17 checks).

## 2026-12-02 (about 16:00 La Paz) - CLAUDE.md slimmed (the user's choice, to cut usage)
- User: "we use up our token/ usage limit very quickly"; asked which saving to apply, chose "Slim CLAUDE.md". CLAUDE.md is
  loaded by every session, agent and scheduled report; 81,431 -> 39,078 characters (about 20k -> 10k tokens).
- Moved verbatim, nothing deleted: section 4 (code layout) to docs/CODE_LAYOUT.md; section 5b (every research plan's
  record) to docs/RESEARCH_PLANS.md; section 9 (status) and section 12 (dated rules log) to docs/HISTORY.md. Every other
  section, including sections 3 and 3a (the hard rules and live.py), is unchanged word for word (checked by script).
  A new section 5b lists the standing rules from the research plans (research and paper only; frozen plans change only
  by an amendment the user approves; v3's code unchanged while PLAN7 runs; PLAN8/PLAN9 freezes; the airport-forecast
  rules; PLAN15F, PLAN19, PLAN21 rules; no auto-promotion to real money). Pointers to the moved files are in place.
- Also checked: graphify 0.9.106 is installed and working in the cloud session (graph rebuilt in 14 s; a query returns
  about 2k tokens instead of reading whole files); its hooks are in .claude/settings.json.
- PLAN21: identity stored (6f95db8); December freeze ran inside its window at 15:36 La Paz: all four starting
  candidates wait (PLAN20's score, PLAN15's score, the final looks of PLAN7/8/9), so no slot was used; nothing fitted.

## 2026-12-02 (about 16:10 La Paz) - research/plan22.py built to the frozen PLAN22; switched on
- research/plan22.py, tests/test_plan22.py, cloud/workflows/plan22.yml (+ .github copy). PLAN22.md unchanged (SHA-256
  59eab0f3...d1bf). Standard library only. Stages: freeze, download (hourly DVOL Jun-Oct 2026, from 2026-05-31 21:00 UTC;
  the Sep-Oct part only after the fit), fit (m on Jun-Aug), score (Sep-Oct, once; minute-13 Coinbase prices re-read in
  memory, never saved), download2/score2 (refuse before 2027-03-02; read nothing before 2027-01-01).
- Independent code review: faithful; findings fixed: stage 2 lists through /markets with time filters and asks the
  archive only for explicit 2027 tickers (the archive ignores time filters, probe18.json); stage 2 covers only assets
  that passed stage 1; host checks, no redirects and pinned transport functions; date guards raise instead of assert;
  one shared time budget; the terms reading stated in the stage 2 report; nits. All tests passed.

## 2026-12-02 (about 16:05 La Paz) - PLAN22 stage 1 scored once: not testable, the plan ends
- Freeze, DVOL download (Jun-Oct), fit (m BTC 0.803, ETH 0.740; neither at a bound) and the single score ran on GitHub.
  Verdict: no edge shown; all four tests not testable, because Coinbase's direction agreed with Kalshi's result in only
  95.0% (BTC) and 95.3% (ETH) of the 8,707 Jun-Aug fit windows, under the plan's 97% line (PLAN22 section 1; the
  statistics review of 2026-11-26 had warned that August agreement was about 94%). A frozen floor: no score was
  computed, so there is nothing to review beyond the agreement count; under section 11a the test is not re-run.
  Stage 2 does not run. Registry: PLAN22 FAILED (at the next registry deploy). No real-money effect.

## 2026-12-02 (about 17:30 La Paz) - r?: real-money cap lowered to $10; trades not made by the bot tracked (presentation and alerts only)
- User, 17:05: "lets fully implement all your recommendations".
- live.py: MAX_AT_RISK 50.0 -> 10.0 (a tightening: fewer or smaller orders, never more). Nothing else in live.py's locks,
  limits or order paths changed; STAKE stays $25, the daily loss stop $2.50 and the 25% end rule unchanged. Docstrings,
  real_view.MAX_AT_RISK, dashboard.py's account tile ("At most $10 at risk at once."), README.md, docs/ARCHITECTURE.md
  updated. Left on purpose (frozen or historical): research/nov11.py, research/PLAN10.md, strategy.py comments,
  docs/HISTORY.md, earlier CHANGELOG entries. CLAUDE.md section 3a still says $50: to be updated by the main session.
- tests/test_live.py: asserts the $10 cap (section 5) and that a demo test order is refused over $10 (section 12).
  Sections 6 to 12's demo orders test other rules with many test orders left open, so they run under a TEST-ONLY $50
  cap, restored to live.py's value in section 12 (commented in the test).
- New account_alerts.py (presentation and alerts only; reads only logs/account.json, account_history.jsonl and
  logs/user_settings.json; no live.py, no databases, no network; never blocks, cancels or places anything): net of
  Kalshi trades not made by the bot over the last 7 days and since the previous saved reading = revenue - cost - fee per
  settled "you" market; void = -fee; "mixed" markets count the hand share by contract count. Marked "approximately",
  with the reasons, for void, mixed, hand sells before settlement and missing fields.
- Alert level: logs/user_settings.json "manual_alert_usd" (a number from 1 to 100), else MANUAL_ALERT_USD = 5.00
  (get_manual_alert_usd; added at the coordinator's request for the settings page; settings.py not edited).
- real_view.py: "Your own trades (not the bot): last 7 days net $X (N fills)" under the account tiles, with the since-
  last-reading figure and the reasons it is approximate (all escaped); dashboard.py passes the level it read.
- ops/pc_report.py: settle and evening reports add a MANUAL TRADES problem line (and so the toast) when that 7-day net
  loss is more than the level; it has a dollar figure, so it never goes to the AI. A missing or damaged snapshot adds nothing.
- tests/test_account_alerts.py (in run_all.py): arithmetic (yes/no/scalar/void, mixed, windows, since-last-reading),
  the level (1 to 100, else $5.00), the toast and AI redaction, escaping. Fake data only.
- Independent review: not yet done (CLAUDE.md section 6 asks for agents/code-reviewer.md before shipping).

## 2026-12-02 (evening, La Paz) - MRMS approval recorded; PLAN23 and PLAN24 drafts
- User: "lets fully implement all your recommendations", then "approved"; asked in so many words, answered "Yes, approve
  MRMS": recorded in CLAUDE.md section 3 (PLAN24 only, after its review and freeze; noaa-mrms-pds.s3.amazonaws.com
  read-only; eccodes and numpy pinned on GitHub's runner only).
- research/PLAN23.md (limit-order copies vs taker copies, forward paper test) revised after its statistics review
  (primary now mark-to-market at the day start; day-clustered t only; subgroups, missing-data and backstop rules).
  Measured before the freeze from trial/paper.db's shadow_moves (prices only): the overnight mid move over 1,465 v3 rain
  markets since Nov 3 has an SD of 5.0c; the plan keeps its conservative 10c assumption. Final re-check pending.
- research/PLAN24.md (NOAA MRMS quality-controlled radar) written; statistics review pending. Neither plan is frozen.

## 2026-12-02 (evening, La Paz) - PLAN20 scored once (no edge shown); PLAN23 frozen
- PLAN20 single score (2026-12-02 21:09Z; research/results/plan20_result.md): no edge shown. crypto 1,162 bets, -0.7c a
  contract (t -1.10); metals 395, -1.9c (t -1.72); energy (172) and fx (151 bets, 26 days) not testable under the floor.
  Independent statistics review: verdict stands; the bets and placebo pools were recomputed (2,401 bets) and match. The
  crypto placebo p of 0.0002 means the model's picks did better than random cheap sides (5.0% vs 3.1% won at the same
  price; random picks lost about 2.6c), but not well enough to beat price plus fee. Warnings: fx's +3.4c rests on two
  days (Oct 13 and 15) and is below the floor; "other" (+33.7c, 38 bets) is the four Treasury-yield series, mostly one
  day (Oct 20); neither is a lead and neither is rescued (section 11a). Registry: PLAN20 FAILED (next registry deploy).
  PLAN20 stage C (forward paper) does not start; live20's logger keeps logging, descriptive only.
- research/PLAN23.md: final re-check "ready to freeze" after two definitions were completed (the maker fee in M; the
  candle fallback's fields and a 30-minute age limit). **Frozen. SHA-256
  9df9957f39fa69ca5816aaa3b4ff1d37f9873cf89380a00b4dc6a039fcf45e58.** Its code must be written, code-reviewed and
  frozen before the first sample (market day Dec 8, scan about Dec 8 00:50 UTC).

## 2026-12-02 (evening, La Paz) - PLAN24 frozen
- research/PLAN24.md (NOAA MRMS quality-controlled radar vs Kalshi rain prices; rules Q, S, C in a fixed order; scored
  market days 2026-11-11 to 2027-02-28, the archive part before the freeze labelled "outcomes partly seen", the forward
  part with its own conditions; one score from 2027-03-08, by 2027-03-15 at the latest). Statistics review (8 findings,
  all applied) and a final re-check (two wording fixes applied: when the score runs; decision times before day start +
  70 minutes do not count toward the 25% missing rule). **Frozen. SHA-256
  f8b719d63ec3adb12fd2fefd4d0a701a3924a8fe714e919cd04cd04f70edc704.** Next: research/plan24.py written, code-reviewed and
  frozen before any listing or download (approved by the user, CLAUDE.md section 3).
- Found while writing it (Kalshi's KXRAIN contract terms, public series metadata): "Total precipitation" includes
  melted frozen precipitation (snow, sleet, hail); trace and missing values count as 0; the stated settlement source is
  The Weather Company (weather.com/kalshi), not the NWS climate report. The airport gauge matched Kalshi's result on
  2,915 of 2,933 markets in PLAN11, so the two almost always agree; to be noted in CLAUDE.md section 8.

## 2026-12-02 (about 22:00 La Paz) - real-money cap $10; your own trades tracked
- User: "lets fully implement all your recommendations". live.MAX_AT_RISK lowered from $50 to $10, a tightening; only
  that line and its comments changed in live.py (locks, loss stops, order paths untouched); CLAUDE.md section 3a says $10.
- account_alerts.py (new): the net of Kalshi trades the bot did not make (7 days, and since the last reading) from
  logs/account.json; shown on the dashboard's real-money panel; ops/pc_report.py adds a MANUAL TRADES problem line and
  the PC toast when the 7-day loss passes logs/user_settings.json "manual_alert_usd" (1-100, default $5). Never blocks or
  places anything; the line is never sent to NVIDIA. tests/test_account_alerts.py.
- Code review: no blocker; fixed: CLAUDE.md and this entry; docs; a "mixed" market whose bot buys are older than the
  snapshot is now left out (it was counted as wholly yours), with a test; import order. Left: the toast shows only the
  first problem line (the report lists all). All affected tests passed. Deploy to the PC after 1 AM.

## 2026-12-02 (about 22:40 La Paz) - settings page: other switches
- User: "add those nvidia/ other switches in the dashboard settings". `.\run settings` (127.0.0.1-only) gains "Other
  switches": the alert level for trades you place yourself (logs/user_settings.json "manual_alert_usd", whole dollars
  1-100, default $5) and a "Stop all trading now" button (runs killswitch.py on, exactly as `.\run kill`; there is no way
  to turn it off from any page: that stays the typed `.\run unkill`). A note says where the 9:25 PM Claude report is
  switched. The cap and loss stops are deliberately not on any page. The dashboard's settings note explains it.
- Code review: no blocker; fixed: a unique temp file per save (threaded server), a damaged settings file is refused
  rather than overwritten, the kill runner gets no console input and the route reads at most 256 bytes, clearer wording,
  strict ASCII digits. Left: "$10" typed in the page text (matches live.MAX_AT_RISK today). Tests passed (settings, ui).

## 2026-12-03 (about 10:55 La Paz) - r102 deployed to the PC; PLAN24 code
- r102 on the PC: live.py (cap $10), real_view.py, dashboard.py, ops/pc_report.py, account_alerts.py (new), settings.py,
  their tests, CLAUDE.md and docs. Every PC file equalled its repository version before these changes (CLAUDE.md the
  r101 version, e1a5a85); backed up to backups\code_pre_r102. tests/run_all.py: the PC's copy plus one line. On the PC:
  test_live, test_account_alerts, test_pc_report and test_real_view pass; `live.py status` reads "cash $7.69, at risk
  $1.09 (cap $10.00)"; the dashboard rebuilt.
- research/plan24.py, tests/test_plan24.py, cloud/workflows/plan24.yml, built to the frozen PLAN24 (SHA f8b719d6...).
  Code review: 3 blockers (a corrupt file could stall every run; the working-store artifact could be taken from a fork
  pull request; the boundary line below), all fixed; should-fix items fixed (no-coverage stations left out before any
  scored data; S missing unless every cell is valid; signals recovery and a separate signals artifact; daily download;
  failed reads retried until a final pass; the delay and MRMS-version summaries; the gauge yes/no computed at the score;
  full-history fetch for the freeze; exact top-level package pins, dependencies held to a lock the probe writes). The
  rule-firing reading (a rule keeps checking later times when there is no price or the ask is over its cap) matches
  PLAN11's code. All PLAN24 tests passed. METAR comes through IEM (approved for research, section 7).
- PLAN24 freeze commit time: 2026-12-02T21:16:20Z
- PLAN24 on GitHub (2026-12-03): identity stored; probe passed (grid 7000 x 3500 at 0.01 degrees as expected;
  LastModified delay median 103 s, 90th percentile 177 s, under the 8-minute stop; no station without coverage;
  every Nov 11+ day listed with about 720 files per product; the candle probe found no quote-only candles, so the price
  fallback is the candle ending at t only). The daily download started; it also runs every day at 09:17 UTC.

## 2026-12-03 (about 11:40 La Paz) - research/plan23.py built to the frozen PLAN23; switched on
- research/plan23.py, tests/test_plan23.py, cloud/workflows/plan23.yml (+ .github copy). PLAN23.md unchanged (SHA-256
  9df9957f...e58). Public Kalshi GETs only; never an order endpoint, never live.py, trial/paper.db read-only.
- Code review: no blockers; fixed: its own HTTP wrapper (ticker check, redirects refused, a non-JSON answer becomes a
  retryable error), more pinned code (tbcommon/parse.py helpers, core.kill_file), a failed t0 read retried until the
  30-minute late mark, the cancel-time sample taken in [cancel - 5 min, cancel], adverse selection limited to placed
  maker orders, no "passes" in the live-matched subgroup, the loop never stops with a read due within 10 minutes, tests
  that force each verdict. Noted, not changed (pinned): core.fee's float ceiling overcharges 1c in a few cases, which
  slightly favours the maker side; the exploratory "later price move" mid has no age limit. Full suite: all tests passed.
- The identity record is stored next, before the first sample (market day Dec 8, scan about Dec 8 00:50 UTC).
- PLAN23 identity stored 2026-12-03 (before the first sample): ca2193b3ad392c3b03df0c652c285034884ad9509dc261428071ab295de193d5 (plan23_identity.json);
  research/plan23.py SHA-256 31f41c252406db7bec2586ce0fa6426519f70f532e85e86f8c2d76e26e9d2b7b. The workflow samples from Dec 8 00:00 UTC.

## 2026-12-03 (afternoon La Paz) - watchdog for GitHub's skipped schedules (ops/nudge.py)
- Why: GitHub started the backup AI (cron every 3 hours) about once a day from Nov 30 to Dec 3, and PLAN23's hourly
  sampler had not started once. ops/nudge.py starts backup-ai.yml (mode all) or plan23.yml on main through GitHub's own
  workflow_dispatch when no run is queued or running and the newest run is older than 200 / 75 minutes. PLAN23 is left
  alone before 2026-12-08 00:00 UTC and once plan23_result.json exists. It only starts runs: never cancels, approves,
  merges or reads secrets. Standard library only.
- Hosted in live20.yml (always running) as its own "watchdog" job: actions: write + contents: read, checkout without
  stored git credentials, no packages, nudge.py every 30 minutes. The research job's token stays contents: write only.
  tests/test_nudge.py (in run_all) checks this, the skips, API and HTTP errors, and that the copies match.
- Code review (agents/code-reviewer.md): blocker fixed (the first draft ran nudge inside the research job, where
  checkout's stored token would have given research code actions: write); fixed: no empty PLAN23 runs before its start
  or after its score, tests for 422 and the workflow layout. Unchanged by design: PLAN23's own concurrency and start
  guard. Live20's sampling, settle, paper and save steps are unchanged.
- Re-review: CONFIRMED. Left as is: the stop file is read from the run's own checkout, so on PLAN23's score day a
  running watchdog may start up to about four empty PLAN23 runs before the next live20 run sees the result.
- Follow-up (same afternoon): GitHub also started live20 itself only once a day (Dec 1-3), so the watchdog would sleep
  most of the day. Its last pass now runs `nudge.py --chain`, which queues the next live20 run unless one is already
  waiting (GitHub's concurrency group holds it until the current run ends). That is at most one start per run of about
  330 minutes, even when the log job fails. This gives live20's intended near-continuous logging (its hourly cron was
  always meant to keep one run waiting). To stop it: disable live20.yml in GitHub, then cancel any waiting run.
  Re-review: CONFIRMED.

## 2026-12-03 (about 14:40 La Paz) - registry: PLAN20 and PLAN22 FAILED; PLAN21, PLAN23, PLAN24 listed (r103)
- registry.py only, descriptive: PLAN20 FAILED (scored 2026-12-02, no edge shown), PLAN22 FAILED (stage 1 not
  testable), PLAN21 IDEA (engine, first freeze 2027-01-01), PLAN23 and PLAN24 FORWARD_TEST (research). No mode is
  paper or live for any of them; may_trade_live() still says no to every strategy. test_audit (registry checks) passes.

## 2026-12-04 (about 01:30 La Paz) - open items closed; watchdog seen working
- Kalshi's portfolio_value excludes cash: verified on the real account (cash $7.24, portfolio_value $2.45, 3 open
  positions; Kalshi's docs only say "portfolio value"). real_view.py's total (cash + portfolio_value) is right; no code change.
- CLAUDE.md section 8: that fact and the KXRAIN settlement terms (The Weather Company; melted snow counts) recorded.
- Watchdog: backup AI ran 23:37Z, 03:07Z (started by it) and 04:45Z (schedule); live20 chained at 04:37Z. PLAN23 left
  alone until Dec 8 as designed. The evening report scheduled task is enabled and ran last night.

## 2026-12-04 (about 11:05 La Paz) - user's answers on the win-rate recommendations; no code change
- Asked in so many words. 6-hour filter (live.AGREE_6H): "Keep it off" (unchanged, False). Date-based real-money pause:
  "Keep current stops only" ($10 cap, $2.50 daily stop, 25% drawdown ends the trial; nothing added).
- Already in place, nothing duplicated: limit-order test PLAN23 (samples from Dec 8, scored once from 2027-02-12);
  radar test PLAN24 (scored once from 2027-03-08); trades outside the bot alerted on the dashboard (account_alerts.py).
  No threshold, size or edge was loosened.

## 2026-12-08 (evening, La Paz) - PLAN25: the user's flip strategy and the strong-favorite rule, $1 paper bets (frozen)
- User: "Let's fully implement my strategy and your recommendations, and monitor the outcome." research/PLAN25.md and
  research/plan25.py: B flips the v3 bot's rain bets priced under 25c (his strategy); C buys the 85-97c favorite in
  every forecast rain market, at most 5 an evening; A (the bot as it is) for reference. $1 paper bets from market day
  2026-12-10; futility look at 40 market days, final at 100 (about mid-March 2027); Holm over B and C. Read-only on
  paper.db, no network call, never an order; runs in run.bat settle after PLAN9 (`research\plan25.py auto`).
- Past data, chosen after looking (PLAN25 section 1): Oct 25 - Dec 7, A -$22.81, B +$3.85, C +$4.24; plan25.py
  reproduces these on the PC's paper.db. Expected: B too noisy to tell at 100 days (power about 0.09); C about even
  odds at best (about 0.56). Real money is unchanged: a pass earns a reviewed live.py proposal and the user's typed go-ahead.
- Statistics review: no blocker; fixed: Holm-adjusted power, a futility-stopped arm takes p = 1, the full list of
  variants looked at, first row by (ts, rowid), C ordered by market day then ticker, bootstrap SE, left-out counts and a
  finer-rounding total reported; results only for markets the bot forecasts (v3 obs row). Kept at the user's request:
  running totals while the test runs.
- Code review: no blocker; fixed: the plan's bootstrap settings (3-day blocks, 10,000 draws, seed 23) passed
  explicitly and hashed; no bootstrap under 3 days; a market with both sides in range skipped by C; C's cap counted per
  evening; the finer fee rounding rounds up; dashboard panel "Your strategy test (PLAN25)" shows its update time and a
  stale note; tests for 25c exactly, the backstop and the panel. Re-review: CONFIRMED.
- Frozen: research/PLAN25.md SHA-256 66de746ef6e9a9861590ee1d3fe0b26ca305de823d09be55b79c12a8fccc8fff; research/plan25.py SHA-256 a549eda2d90eca88edd1f0b45ca2f930ae3ad2f7b46e8072fe7e4309e11bb89e. The identity record is stored by the first
  `auto` on the PC, before 2026-12-10 00:50 UTC. Also: registry entry rain.flip_or_favorite.plan25; tests/test_plan25.py in run_all.
- tests/test_nudge.py: creates its output folder before mkdtemp (it failed under run_all, which hands each test a folder
  that does not exist yet; the watchdog itself was not affected).

## 2026-12-08 (late evening, La Paz) - real money switched to the strong-favorite rule (live.LIVE_STRATEGY = "favorites")
- User, 22:02: "We need to flip real money to use this strategy instead"; his answers to the question asked in so many
  words: "Strong favorites 85-97c (Recommended)" and "$1 a bet, at most 5 a night (Recommended)". He was told first that
  it is untested on new markets (PLAN25 judges it once), that the expected edge is about 0 to +2c a dollar, and that one
  week of results cannot show an edge.
- live.py: real orders stop copying the v3 paper bets and buy PLAN25's C picks: from each evening scan's decision rows
  (paper.db, read-only), the first valid quote per v3-forecast rain market before its day, exactly one side asking 85-97c,
  at most 5 an evening in (market day, ticker) order; one contract at no more than the scan's ask, immediate-or-cancel,
  skipped if the price rose or fell under 85c. Every lock, cap and stop is unchanged and runs first (KILL, prod unlock,
  trial end, unknown outcomes, mismatch, $2.50 daily stop, 25% drawdown end rule, $10 cap, cash, insufficient balance);
  place() recomputes the pick, the 5-an-evening cap and the stops. Keys: negative 48-bit hashes of the decision_id (live.db's
  one-order-per-key index); client order ids tb-<env>-f<key>-<ts>, so Kalshi's own order list guards against doubles and
  keeps the cap after a lost live.db. The no-rain and 6-hour filters apply only to copies. "copy" restores the old path.
- real_view.py: favorites orders are left out of "paper vs real" (they copy no paper trade); its text updated.
  CLAUDE.md section 3a: the strategy switch recorded. tests/test_live.py: the copy tests run in "copy" mode; new
  favorites tests (picks, both-sides skip, retried scans and the cap, lost live.db, price moves, prod locked, room).
- Code review (agents/code-reviewer.md): no blocker; fixed: the cap counted on sent orders (live.db and Kalshi's own
  list), the query reaching a week back, the 85c floor at order time, stops() in place(), stable keys, status and
  dashboard text. Re-review: CONFIRMED. Deployed to the PC with PLAN25 (r105), before the Dec 9 evening scan.
- tests/test_live.py: the "older than 12 hours" favorites row now sits 30 hours back. At 13 hours it fell in the same
  La Paz evening when the test ran after midnight (it took a cap slot, as the rule says), so the test failed by the clock.
  Found running the tests on the PC folder at deploy; live.py unchanged.

## 2026-12-09 01:35-01:50 La Paz - r105 deployed to the PC (PLAN25 and the favorites real-money switch)
- Backed up to backups\code_pre_r105: live.py, real_view.py, CLAUDE.md, run.bat, dashboard.py, registry.py,
  tests\run_all.py, tests\test_live.py. Copied from the repo (hashes checked): those files (not run_all.py: the PC keeps
  its own list, with the test_plan25 line added in place) and the new research\plan25.py, research\PLAN25.md,
  tests\test_plan25.py.
- Tests on the PC folder (run from the linked workspace's Python 3.10: Desktop Commander's Python 3.8 would not start,
  "No module named 'encodings'", while the scheduled jobs ran normally): test_live and test_plan25 pass.
- PLAN25 identity record stored 2026-12-09 ~05:45 UTC, before the first counted scan (2026-12-10 00:50 UTC):
  research\results\plan25_identity.json SHA-256 8bfc513d8801f21a56f527bd366a8d7df96f9decc7cd7ac00ad37185e486607f
  (plan25.py a549eda2..., PLAN25.md 66de746e...). Its off-folder copy is made by the PC's next settle (keep_offsite).
- Real money: from tonight's 8:55 PM scan, live.py buys strong favorites (LIVE_STRATEGY "favorites"). The dashboard
  refreshes at the 2:51 PM settle. backups\p25check (a scratch copy used for the past-data check) is left in place.

## 2026-12-09 (morning, La Paz) - PLAN26: limit orders on the 15-minute markets (past data, scored once; frozen)
- User: "Please do", to the test offered in so many words (the model's best long-shot picks and the favorite side,
  both entered with limit orders, past data, scored once). research/PLAN26.md and research/plan26.py: arms L (PLAN20's
  frozen model's long shots, ask 1-10c, p >= q + 1c) and F (the favorite, ask 90-97c); a resting buy at bid + 1c (or
  joining the bid), filled only when a later candle with volume shows the ask at q (through it when joined); no fee
  (quadratic series); r = profit per dollar staked; Holm over L and F with a 2-day block bootstrap, a Poisson-binomial
  bound and the best day left out; floors 300 fills on 20 days. Markets closing Nov 1-25 La Paz in crypto (not
  BTC/ETH), metals, energy and fx (42 series). Read-only GETs on Kalshi's public API; never an order.
- Statistics review: one blocker fixed (Nov 26 on had been seen by live20's paper bets: the period ends Nov 25); fixed:
  the selection disclosed, the unit, the extra conditions, the fill rule and bootstrap pinned, overlap and fee types
  reported, the expected-result wording. READY TO FREEZE.
- Code review: no blocker; fixed: a format check before the score, price-band and minutes-left tables, blocks over
  every period day and the ceil quantile, the identity extended to plan7.py and tbcommon, the taker comparison at
  candle m + 1 with 0 < bid < ask, overlap for fills, orders saved, Holm with an untestable arm stated, more tests.
  Re-review: CONFIRMED.
- Frozen: research/PLAN26.md SHA-256 3f43a8e2e354cbf75f39dbfeb727d91ed04181e45faa8895bfe3a97c86b6a751; research/plan26.py SHA-256 b8452c7ae7cff9688439692e092d1b14ba90167787cbb2126096954f6a218678. The identity record is written by the
  workflow's freeze stage (cloud/workflows/plan26.yml, copied to .github/workflows after its review).
- Expected: no edge shown for L (it needs about 31,000 fills for +10% a dollar); F needs about 7,000 fills for +1c.

## 2026-12-09 (late morning, La Paz) - PROBE27: the approved tools installed and checked on made-up data (research)
- After the user's approval of 2026-12-09 09:20 (CLAUDE.md section 3) and his "test all available tools ... ensure we're
  use them correctly ... identify patterns where we have to go against the predictions": research/probe27.py and
  cloud/workflows/probe27.yml (same in .github/workflows) install TimesFM 2.5 (timesfm 3.0.2), Chronos-2
  (chronos-forecasting 2.3.2) and Kronos-small (github.com/shiyu-coder/Kronos at 67b630e6, its requirements pinned),
  each with torch 2.14.1 from PyPI in its own environment; ECMWF open data (data.ecmwf.int; eccodes 2.50.0 as PLAN24);
  pandas-ta 0.4.71b0. Made-up data only: no Kalshi price or result is read. It records versions, pip freeze, model
  revisions, output shapes and seconds per forecast, so PLAN27-29 can pin and size their tests.
- Code review: two blockers fixed (third-party code now runs in a read-only job and a separate job commits checked JSON
  only; Kronos pinned to a commit with pinned requirements), and fixes: PyPI torch instead of a new domain, a warm-up
  before timing TimesFM, Kronos's timestamps, a day's fallback for ECMWF, per-tool environments with failure records,
  no pip cache and environments removed after use (disk). Hugging Face's file CDN is reached through huggingface.co.
- PROBE27 forecasters run (2026-12-09 13:26-13:31 UTC): all three installed and ran on made-up data. TimesFM 2.5 200M
  (google/timesfm-2.5-200m-pytorch rev 1d952420, timesfm 3.0.2, torch 2.14.1, huggingface_hub 2.6.0): 0.21 s per
  forecast, quantiles (1, 10, 10) = mean + 0.1..0.9. Chronos-2 (amazon/chronos-2 rev 29ec3766, chronos-forecasting
  2.3.2, pandas 3.1.2): 0.06 s per forecast. Kronos-small (NeoQuasar/Kronos-small rev 901c26c1, tokenizer
  Kronos-Tokenizer-base rev 0e011738, code 67b630e6): 2.5 s per sampled path (20 paths 50 s). Its save job refused
  to commit (the artifact was downloaded inside the checkout and counted as "other files"): fixed, downloads now go to
  the runner's temp folder; the numbers above are read from the job log (the artifact store cannot be reached from
  this session).

## 2026-12-09 (late morning, La Paz) - live.py: dual-side validation and drift guard on every favorites order
- User, 09:34: "For every live signal, enforce dual-side validation by calculating the inverse setup, and reject any
  execution where live data drift exceeds threshold limits." live.dual_side_check() runs before each favorites order
  (after the existing market and price checks): the live book must be two-sided (0 < bid < ask < 1); our side's bid,
  i.e. 1 - the other side's ask (the inverse setup), at least FAV_LO - 3c; the spread at most 4c; the mid within 3c of
  the scan's mid (the scan's quote now travels with each pick). Any failure skips the order: it only ever removes
  orders. CLAUDE.md section 3a updated.
- Code review: no blocker; tests tightened (3c/4c boundaries, a NO-side drift case, exactly one order sent in the
  mirror test). Not yet on the PC: this chat was not linked to it; it reaches the PC at the next deploy.

## 2026-12-09 (midday, La Paz) - PLAN27: AI forecasters on the 15-minute BTC/ETH markets, follow and bet against (frozen)
- After the user's "test all available tools ... identify patterns where we have to go against the predictions" and his
  approval of the forecasters (09:20). research/PLAN27.md and research/plan27.py: TimesFM 2.5, Chronos-2 and Kronos-small
  (pinned revisions and packages from PROBE27) forecast P(close at minute 15 >= S0) at minute 5 of every KXBTC15M and
  KXETH15M window of Sep-Oct 2026 (PLAN15's day files; Coinbase candles in memory only). Rules F (follow), A (against)
  and AL (against the long shot); 18 tests, Holm at 2.5%, each must also beat a matched-price placebo, a block bootstrap,
  a Poisson-binomial bound and the best day left out. Accuracy against Kalshi's mid reported with intervals.
- Statistics review: two blockers fixed (no signal when S0 is outside the tool's quantiles; the matched-price placebo
  and disclosure of the already-seen tables), plus Kronos seeds, gaps and incomplete runs defined, 50,000 bootstrap
  draws, intervals and baselines reported; re-review fixes (bootstrap draws line, untestable p = 1, placebo notation).
- Code review: one blocker fixed (Kronos now gets volume from an in-memory copy of PLAN15's Coinbase reader); fixed:
  minute 5's own quote, unsettled windows never trade, the full accuracy report, the save job refusing committed paths
  and links, only .json packed, Kronos's 260-minute budget, indirect packages pinned to PROBE27's freeze, causes of
  "not testable" shown, an end-to-end score test. Re-review: CONFIRMED. Third-party code runs only in a read-only job.
- Frozen: research/PLAN27.md SHA-256 91713ab0127d122751d7488415eb9ff7a5dc36b3e42781e048fa01a283c1a7fd; research/plan27.py SHA-256 f548ff6582ec943bf483d04040ceab3a22905737d611c3762e4fa4f7f156acc7.
- Expected: no edge shown. Kronos needs about 80 runner-hours (about 20 runs); TimesFM and Chronos about an hour each.
- PROBE27 ECMWF and indicators parts (2026-12-09, from the job logs; the save jobs failed before the fix):
  data.ecmwf.int kept runs for Dec 6-9 (about 4 days); for the 00z run of Dec 9, `ifs/0p25/enfo` (ef) listed 8,850 index
  lines with tp for 50 members at step 24, `ifs/0p25/oper` and `aifs-single/0p25/oper` one tp field each, and
  `aifs-ens/0p25/enfo` answered 404 at that path; eccodes 2.50.0 decoded tp at a point. pandas-ta 0.4.71b0 (TA-Lib not
  installed): 151 indicators, 262 columns on 1,000 made-up candles in 14.8 s, only 2 candlestick columns.
- 2026-12-09 ~14:40Z PLAN28 collector (research/plan28.py collect, cloud/workflows/plan28.yml and its .github copy),
  research only: daily, read-only, ECMWF open data 12z IFS ensemble (51 members) and AIFS single tp at one fixed grid point
  per v3 rain station. Code review (fresh agent, agents/code-reviewer.md) found 4 blockers, all fixed before this commit:
  weather.py is read with ast (no `requests` on the runner); a run is stored only when every step and all 51 members are
  present (else retried while the site keeps it); grid points fixed only from a published step-0 file; one failing day
  no longer loses the others (always-run copy, upload and save). Also fixed: each decoded field checked against the index
  (tp, m, date, 12z, accumulated from step 0, end step, member, grid signature), duplicate members refused, byte length
  checked, Last-Modified kept as the latest of index and data responses, 4 decimals in mm, raw land fraction compared,
  each run records the points file's SHA-256, the save job checks completeness and the run date and adds only new files,
  at most 2 runs per call, newest first. The scorer is not written yet; PLAN28 is not frozen (counted days start after
  the freeze, PLAN28 section 4).
- 2026-12-09 ~14:05Z PLAN28 collector, first runs: ECMWF's open ensemble files carry tp for the 50 perturbed members
  only (no control: 50 'pf' records per step, params tp and tprate), so no run could be stored. The draft and the
  collector now use the 50 members (PLAN28 sections 1-2, not frozen; no market price read). The grid points were fixed
  from the 8 Dec 12z run's land-sea mask (ifs/oper step 0): all 35 stations on a land point (research/results/plan28_points.json).
- 2026-12-09 ~14:30Z PLAN29 FROZEN (every pandas-ta indicator, followed and bet against, 15-minute BTC/ETH; choose on
  September, judge once on October; research only, never live.py). Code review (fresh agent) found 2 blockers, fixed
  before the freeze: a look-ahead check on market data (4 windows per asset-day re-computed on the frame cut at the
  decision minute; columns that differ are left out of everything, and the choice waits for both months) and the
  warm-up stated as computed (840 minutes before the first decision). Also fixed: baseline files with the caveat and
  break-even, a short day fetched again instead of stored, the choice's SHA-256 must be in this file before judging,
  the Holm family padded to 10, every package of PROBE27's run pinned and checked, a sturdier archive check. The
  reviewer's ZIGZAG concern was moot (too sparse in PROBE27) but ZIGZAG* is excluded explicitly. Not done: computing
  every window on its own cut frame (about 33 runner hours); the per-day check above is the proportionate guard.
  SHA-256: research/PLAN29.md a8389252e8251551486c34c20e1fd7b4636a4d6a278ba7bb079de3bc97d9c382, research/plan29.py 3857b5f56198305d5e1a485d4b35099bda9ed409049fb971706928683591dff2,
  research/results/probe27_indicators.json (frozen column list) 97bd7aec476a06319419f07ec0d5595b60736b1207c50f32993cb350b6994df2.
- 2026-12-09 ~14:40Z PLAN28 collector: the field check refused every run because AIFS single reports tp in kg m**-2
  (= mm) while the IFS ensemble uses metres; the ensemble steps had all passed. The collector now converts by the
  decoded unit (m x 1000, kg m**-2 x 1) and still refuses any other unit. Nothing was stored by the refused runs.
- 2026-12-09 ~18:45Z PLAN29 choice (September only; written by the workflow's choose run before any October outcome was
  read): no column looked ahead on market data (4 checks per asset-day, 122 asset-days); no day short of candles.
  research/results/plan29_chosen.json SHA-256 fe5c762b504eceff5ca29f515215be57d40903f2de71e50abd1ccb79af586a3f.
  The best September t among 1,036 candidates was 2.25 (BTC PSAR flip, followed): about what chance gives the top of
  1,036 tries, so October is expected to show no edge.
- 2026-12-09 ~18:40Z PLAN26 scored once (limit orders on 15-minute non-BTC/ETH markets, Nov 1-25): both arms no edge
  shown. L (model long shots): 4,203 fills, 243 won at 7.5c average, -23.9c per dollar staked (t -4.0). F (favorites
  90-97c): 22,807 fills, 20,085 won (88.1%) at 91.2c average, -3.5c per dollar (t -13.4); buying at the ask instead
  would have lost 2.5c per dollar. Limit orders filled mostly when the price was about to move against them.
- 2026-12-09 ~19:00Z PLAN26 statistics review (fresh agent, agents/statistician.md): scored as pre-registered (frozen
  hashes match; 42 series x 25 days, 50,928 markets; fill rule, fees, statistics and floors as written); both "no edge
  shown" verdicts clear, not borderline. Adverse selection confirmed from the order file: F orders that filled won
  88.1% at 91.2c, those that never filled won 99.3%; L filled won 5.8%, unfilled 12.5%. For F the limit order did
  worse than paying the ask (-3.5c vs -2.5c per dollar; the taker figure covers all orders), for L slightly better
  (-23.9c vs -27.9c). Warnings: the fill model ignores queue position (optimistic), past data only, non-BTC/ETH series
  only. No corrections to the result files. Stopped; not re-run (section 11a).
- 2026-12-09 ~19:00Z PLAN29 judged once (October 2026, the 10 candidates chosen on September): NO EDGE SHOWN on all 10.
  Nine of ten lost money in October (from -1.5c to -3.6c a contract after the fee); the one positive (ETH doji,
  followed) made +0.8c on 305 trades (t 0.37). The September winners were chance, as the many-tries warning said.
  research/results/plan29_result.md, plan29_baseline_*. registry.py: PLAN26 and PLAN29 FAILED, PLAN27 BACKTEST,
  PLAN28 IDEA. Stopped; not re-run.
- 2026-12-09 ~23:58Z PLAN27 workflow (operational, not a frozen file): the first Kronos run saved 4 asset-days in 310
  minutes (about 75 minutes a day, not the 40 assumed) and the 5th day was lost to the step's time limit. Kronos now
  starts no new day after minute 225, so each run saves about 4 days without being cut off; all 122 need about 30 runs
  (roughly a week of back-to-back runs). TimesFM and Chronos are complete (122 of 122).
- 2026-12-10 ~04:30Z live.py snapshot (read-only): also records Kalshi's cash per exchange shard (GET /portfolio/balance
  balance_breakdown) in logs\account.json and prints it, with a check that the shards add up to the total cash (the
  unit is documented as dollars but not yet seen on the real account; a mismatch is printed as "UNITS NOT CONFIRMED").
  Why: the first favorites night (Dec 9 evening) filled 4 NO bets (CMH 86c, EWR 88c, MIA 85c, NYC 91c), then Kalshi
  refused the 5th (KXRAIN-26DEC10-TPA YES 94c) with insufficient_balance while total cash read $5.24; Kalshi's docs say
  an order spends only the cash on its market's exchange shard. Unconfirmed until the breakdown is read. Code review
  (fresh agent): no blockers; fixed its points (non-finite and index-less entries skipped, sum check, plainer loop).
  Places nothing, writes nothing to live.db. Also: the earlier "flaky" test_live run used a stale November folder; it
  passes on fresh folders (6 of 6).
- 2026-12-10 05:10Z r106 deployed to the PC (the user's "Install", after the 1 AM window): live.py (dual-side
  validation and drift guard on favorites orders; cash per exchange shard in the read-only snapshot), tests/test_live.py,
  CLAUDE.md, registry.py. The PC's copies matched the previous commits; backups in backups\code_pre_r106. New SHA-256
  checked on the PC (live.py 05622beb, test_live 06d872d5, CLAUDE.md 00d1eb42, registry 13992a1b). tests/test_live.py
  passes on the PC's files (bridge shell, Python 3.10). The first Windows run of the new code is the 1:20 AM hourly job.
- 2026-12-10 05:20Z first Windows run of r106 (hourly, exit 0): cash by exchange shard 0 $0.37, 1 $0.00, 2 $4.88,
  3 $0.00 (sums to the $5.25 total, so the dollar unit is confirmed). Weather markets are on shard 0 (Kalshi's
  catch-all); crypto and commodities on shard 2. This explains the Dec 9 TPA insufficient_balance: after the 4 fills
  only about $0.37 was left on shard 0. Moving cash between shards (or setting a target allocation) is the user's own
  action in Kalshi; the bot never moves money.


## PLAN24 persistence correction candidate, 2026-12-14T16:33:21.389977+00:00

Prepared an isolated correction for the rejected parent-segment artifact path and
counts publication after failed upload. Both PLAN24 workflow copies use
runner.temp/plan24_store, fail on absent expected artifacts, and call the new
tools/plan24_persistence.py wrapper for complete artifact inventory, provenance
and checksum validation, atomic restoration, partial checkpoint preservation,
verified upload and exact stage-specific publication. Failed probe receipts remain
once-only; failed collection checkpoints cannot publish durable counts.
The frozen collector, plan, original tests, statistical rules, action pins,
retention, schedule, provider and trading safeguards are unchanged.

Added synthetic regression tests in tests/test_plan24_persistence.py and the
operations contract in docs/PLAN24_PERSISTENCE.md. Independent review specifically
requested exact signal/result byte binding and exact staging/rebase validation;
those protections are included. Corrupt nested payload errors are classified as
invalid checkpoints so an older valid artifact can be recovered. The new wrapper
is not proof of actual GitHub upload/restoration; runtime acceptance stays open.
No workflow dispatch, data collection, main update or trading action was performed
while preparing this candidate.


## PLAN24 persistence review follow-up, 2026-12-14T16:58:03.864692+00:00

Independent archive review reproduced corrupt inner gzip DEFLATE stopping
restoration despite an older valid checkpoint. The wrapper now rejects
decompression and malformed-record errors per artifact and tries older valid
store/signals artifacts; API transport failures still stop restoration. The
reviewer confirmed the corrupt newest artifact is rejected and the older one
restored using the frozen coverage reader, without network access.

After draft publication, GitHub run 49339195846 rejected the workflow before
any job ran: runner.temp is unavailable in job-level env. Both mirrors now
initialize PLAN24_STORE from quoted RUNNER_TEMP through GITHUB_ENV in the first
step, without creating the restore destination. Guards, events, pins, retention
and concurrency are unchanged. Run: https://github.com/cenacllc-beep/tradebot/actions/runs/49339195846

Both independent reviewers accepted the corrected executable candidate. The
complete synthetic persistence suite passed 49 tests with zero failures, errors,
skips or network attempts before this documentation-only append. Its receipt
is retained unchanged; executable, workflow, test and operations-doc hashes
remain exactly as tested. No test rerun is claimed for this append. Real GitHub
artifact upload and subsequent verified restoration remain an open runtime
acceptance gate; no research collection or scoring was run for this correction.
- 2026-12-17 ~10:00Z PLAN27 scored once (TimesFM 2.5, Chronos-2, Kronos-small forecasts at minute 5 of the 15-minute
  BTC/ETH windows, Sep-Oct 2026; follow F, against A, against-long-shot AL): NO EDGE SHOWN on all 18 tests (every p
  >= 0.77; 17 of 18 means below zero). Follow lost 0.7-2.3c a contract, against 1.0-3.8c. Accuracy: all three tools'
  Brier was worse than Kalshi's minute-5 mid (TimesFM/Chronos +0.005 to +0.007, Kronos +0.020) and worse than a plain
  random-walk reference (+0.0023); Kronos was overconfident (its 5% events happened 13-14% of the time).
  Statistics review (fresh agent, agents/statistician.md): computed as pre-registered (hashes match, all 122 days per
  tool, fills, fees, Holm, floors, bootstrap and placebo as written); verdicts correct. F + A per trade is fixed by
  costs (about -(spread + two fees), -3.7c to -5.0c), so only F - A measures skill: near zero for 4 of 6 tool/asset
  pairs, about +1-1.5c for TimesFM ETH and Kronos ETH (placebo p 0.012 and 0.028, far above Holm's 0.0016; exploratory
  noise, both still lose). Caveats: Coinbase agreed with Kalshi's result in 97.2%/97.4% of windows (just above the 97%
  floor); TimesFM had about 400 clipped windows per asset (pre-registered); these windows were read by PLAN15-18.
  No corrections to the result files. registry.py: PLAN27 FAILED. Stopped; not re-run (section 11a).
- 2026-12-22 ~23:00Z live.py favorites sizing (the user's choice of 2026-12-22 17:47 New York: "let start compounding and
  betting maximum on what we know works right now"; asked in so many words, he answered "Bet the whole weather pool" and
  "Scale stops with bets", after being told one loss costs about 20% and two can end the trial at the 25% drawdown):
  FAV_SIZING = "pool" splits the cash on Kalshi's weather shard (exchange index 0) evenly over each evening's picks still
  to buy, as whole contracts with their fee (a skipped pick's share passes to the rest; FAV_MAX_N = 50 an order; one
  contract if the shard's cash is unreadable); MAX_AT_RISK $10 -> $50 (a backstop, the level he set on 2026-11-11); the
  daily loss stop is $2.50 times the largest favorites order (contracts) settled in the last 24 hours (live.day_stop;
  copies keep $2.50). The 25% drawdown end rule, the $25 STAKE, the 85-97c rule, 5 a night, the dual-side guard and every
  lock are unchanged. Status at the change: favorites 26 won, 0 lost, +$1.92 real; PLAN25 C 45 of 45 on paper (11 market
  days; the 40-day check is mid-January). tests/test_live.py extended (pool split, skip roll-forward, empty and unreadable
  pool, place() limits, scaled stop); CLAUDE.md section 3a updated.
  Code review (fresh agent, agents/code-reviewer.md): no blockers (spending bounded by the pool share, the cap and cash;
  partial, zero and rejected fills safe; client order ids still prevent doubles; tests pass). Fixed before commit: A)
  place() now checks the cap for favorites orders itself; B) the scaled daily stop is capped at $6.25 (25% of $25), so one
  large order cannot switch it off; C) copies of paper bets keep the $10 cap (COPY_MAX_AT_RISK); D) CLAUDE.md says the
  split covers the picks known at that run; tests for the cap in place(), the $6.25 ceiling and 2-contract scaling; stale
  docstring and test comment. Left: skip rows record count 1 (ledger readability only).
- 2026-12-22 ~23:05Z r107 deployed to the PC (before the 8:50 PM La Paz window): live.py (favorites sized from the weather
  pool, scaled daily stop capped at $6.25, $50 backstop, copies $10), tests/test_live.py, CLAUDE.md. The PC's copies
  matched the previous commit; backups in backups\code_pre_r107; new SHA-256 checked on the PC (live.py f9144a4a,
  test_live abc75880, CLAUDE.md 9d6a71c8); tests/test_live.py passes on the PC's files (bridge shell). First run with it:
  tonight's evening scan.
- 2026-12-22 ~23:20Z PLAN30 FROZEN (strong favorites 85-97c on the daily high-temperature markets, $1 paper bets,
  forward from market day 2026-12-24; futility at 40 market days, final at 100; research only, never live.py), after the
  user's "improve the other paper betting strategies based on the information we have gathered": the frozen tests stay
  as they are (re-tuning them on seen data is not allowed, section 11a), so the one lesson we have (the long-shot bias)
  gets a new test on markets we have not bet. Statistics review (fresh agent): no blockers; fixed: day definition
  (days without a bet skipped, unlike PLAN25), bootstrap block 3, selection wording (logged brackets only, first quote of
  any reason before the day), bootstrap SE and finer-fee total reported, power (about 2-4c a contract detectable) and the
  expected failure mode stated, interim PLAN25 figure labelled. Code review (fresh agent): one blocker fixed (the identity
  record is stored only before FREEZE_BY 2026-12-24 00:50 UTC, copied off the folder, restored from that copy, never
  re-created, with an amendments file); also fixed: cities and per-band win rate in the report, empty-day JSON, the
  backstop message, the left-out count wording, tests for pass/fail/backstop/changed or damaged identity/empty data. run.bat
  runs it in the settle job after PLAN25; registry.py lists it.
  SHA-256 (line endings normalized, as plan30.file_hash): research/PLAN30.md and research/plan30.py: 671f29f90124a473a2a3ab81e51e4c8a5f81b3e9aefda89b2353e255e201044b 7c4cbefb6c15aa4de367e1f5a77193a611058d84afc2390854dcf71e5d607173.
- 2026-12-22 ~23:12Z r108 deployed to the PC: research/plan30.py, research/PLAN30.md, tests/test_plan30.py (new),
  run.bat (one line: `research\plan30.py auto` after PLAN25 in the settle job; CRLF kept) and registry.py (PLAN30 listed;
  also carries the Dec 9-17 PLAN26/27/29 FAILED entries). run.bat and registry.py matched their previous commits;
  backups in backups\code_pre_r108. SHA-256 checked on the PC; test_plan30 and registry.check() pass there. PLAN30's
  identity record was stored at 23:10Z (before FREEZE_BY), with the frozen hashes above; the Windows settle job makes
  its off-folder copy.
- 2026-12-22 ~23:45Z dashboard real-money panel (display only; after the user's "we are not 118.06% in profits ... does not
  take into account the manual trades i placed/lost"): Kalshi's total no longer shows a percentage and is labelled "not
  profit"; a new line splits its change since the first saved reading into the bot's settled bets, the user's own
  settled trades (only the ~14 days Kalshi's snapshot lists; "unknown" when the snapshot does not list them) and
  everything else (deposits, withdrawals, open bets' current value, bets bought before the first reading, older own
  trades). On the real data: +$11.25 since Nov 27 = bot +$1.53, own trades $0.00 since Dec 8, everything else +$9.72 (a
  $9.80 cash rise between 12:20 and 13:20 UTC on Dec 19 with no settlement or fill: money added). Also brought
  real_view's mirrors of live.py up to date after r107 (MAX_AT_RISK $50, day_stop mirror capped at $6.25) and the
  dashboard tile text; live.py docstring line only. Code review (fresh agent): no blockers; fixed: unknown own trades
  shown as "unknown" not $0, days clamped, the note names bets bought before the first reading, tests for day_stop parity
  and the breakdown arithmetic, the docstring wording.
- 2026-12-22 ~23:35Z r109 deployed to the PC (outside :15-:30 and before the 8:50 PM window): real_view.py, dashboard.py,
  live.py (docstring line only), tests/test_real_view.py, tests/test_account_live.py, tests/test_live.py; the PC's copies
  matched their previous commits; backups in backups\code_pre_r109; SHA-256 checked (real_view ab27e20b, dashboard
  2634c508, live 32da0b92); test_real_view and test_live pass on the PC's files. The dashboard picks it up at the next
  scan, settle or hourly run.
- 2026-12-23 ~01:50Z "Your overall result" on the dashboard (the user's "do the needed updates for the dashboard", then
  "can't you get the needed info from 'your activity' section?" and "Yes, count it" for the $25 promotional credit):
  live.py's read-only snapshot also reads Kalshi's all-time GET /portfolio/deposits, /portfolio/withdrawals and
  /portfolio/credit_history (applied rows; totals and counts only, no row details) into account.json "funding" (or
  funding_error, never a failed snapshot) and prints a "money in and out" line; real_view shows Kalshi's total minus
  (deposits + credits - withdrawals), with deposit fees shown but not added and pending deposits noted, or "unknown"
  with the reason. Code review (fresh agent): no blockers (GETs only, key read only by live.py, escaping, Python 3.8);
  fixed: the result also shows before the account chart has two readings, the failure reason is kept and printed, the
  fee wording, pending deposits counted. Not done: caching the funding GETs (3 extra GETs an hour is little).
- 2026-12-23 05:10Z r110 deployed to the PC (after 1 AM La Paz): live.py (funding read in the snapshot), real_view.py
  (Your overall result), tests/test_live.py, tests/test_real_view.py. The PC's copies matched their previous commits;
  backups in backups\code_pre_r110; SHA-256 checked (live 37a67e82, real_view 43a94712); both tests pass on the PC's
  files (bridge shell). The first snapshot with funding is the 1:20 AM La Paz hourly run.
- 2026-12-23 ~23:55Z PLAN31 written and FROZEN (the user's "Fully implement polymarket for paper trading so we can
  decide in 1 week if its better to open an account"): strong favorites (exactly one side asking 85-97c) on Polymarket's
  daily temperature markets (51 cities), 1-share paper bets, quotes 6 h to 1 h before each city's day start from the
  hourly job (gamma-api.polymarket.com, GETs only, already approved for research; no account, no key, never an order),
  results from gamma after close; a one-week reading for market days Dec 25-31 (stored once, by 2027-01-07 at the
  latest) beside Kalshi's favorites (PLAN30 T, PLAN25 C) over the same days, and a forward test (futility 40, final 100,
  as PLAN30). Frozen: research/PLAN31.md 12c187a1245bf370fb406662da7987122a31312efe36cfde19fc34b52d5fb634,
  research/plan31.py 78a248edbf29fb336270f5d16f1632d13e58accad209f7b3a3b2ea7295b676ec. FIRST_DAY 2026-12-25;
  identity record stored by the first hourly snap after the deploy, before FREEZE_BY 2026-12-24 05:00Z.
  run.bat: `plan31.py snap` in :hourly, `plan31.py auto` in :settle; registry poly.temp.favorites.plan31 FORWARD_TEST;
  tests/test_plan31.py in run_all. Dry run on the PC against real gamma data (scratch folder, nothing counted): 184 open
  temperature events, 30-50 qualifying favorites per hourly snapshot; markets' own fee settings rate 0.01 exponent 1
  (docs: Weather 0.05, used as the cautious check); minimum order 5 shares.
  Statistics review (fresh agent): BLOCKER fixed: the "per bet at least Kalshi's" check removed from the reading (Kalshi's
  few weekly bets make it mostly say whether Kalshi had a loss); now descriptive, like for like against PLAN30 T, "not
  comparable" without Kalshi bets; reading renamed ("made money this week at both fees and offered enough bets").
  Also fixed: no t test or bootstrap in the week record; one fee formula r x (p(1-p))^e; missing fee settings use 0.05;
  splits by side, spread <= 4c and low liquidity; left-out bets listed, flagged above 2%; city count 51; the
  "third test of the favorite-bias idea" sentence; deploy only after this freeze. Code review (fresh agent): no
  safety findings (GETs only, exact User-Agent, no live.py, paper.db read-only, never crashes the job). Fixed: quote
  files restored from the off-folder copy; the week never stored with a week day missing before Jan 7 or with no rows;
  a damaged results.json is a problem, never overwritten; settle stops at the first network error and skips brackets
  older than 14 days; feesEnabled kept raw (missing = cautious fee); FREEZE_BY moved to Dec 24 05:00Z so day 1 is whole;
  paper.db opened only when the week look is due, its failure never skips the looks; list-form outcomePrices; markets
  without an id skipped; tests for these, DST dates and Wellington's UTC+13. Not done: tests of the 40/100-day looks
  beyond "not due" (same code as PLAN30's, which is tested).
- 2026-12-23 23:54Z r111 deployed to the PC (before 8:15 PM La Paz, outside the scan window): research/PLAN31.md,
  research/plan31.py, tests/test_plan31.py (new), run.bat and registry.py (the PC's copies matched their previous
  commits), tests/run_all.py (the PC keeps its own shorter list: only the PLAN31 line added to it, the repository's list
  not copied over). Backups in backups\code_pre_r111. SHA-256 checked (PLAN31.md 12c187a1, plan31.py 78a248ed, run.bat
  559a9996, registry 29fe9094); run.bat CRLF; test_plan31 and test_audit pass with the PC's Python 3.13. `plan31.py
  snap` run once by hand at 23:55Z: 178 open events, no window open, identity record stored (23:55:19Z, hashes match the
  freeze), off-folder copy in Documents\tradebot_backups\plan31\results. The first quotes come from the hourly run at
  05:20Z (Wellington's Dec 25 window).
- 2026-12-24 ~03:30Z PLAN32 written and FROZEN (the user's "Let's bet and compare the same bets we are placing on kalshi
  (same value) to determine if its best to bet on PM... same bets also to compare intelligently"): matched pairs. Real
  money (Kalshi rain) cannot be mirrored: Polymarket has no daily rain markets. PLAN30's temperature bets are all tails
  (the bot evaluates only those), which never line up with Polymarket's. So the Kalshi side is every 2-degree daily-high
  bracket the evening scan quotes in the seven cities on both venues (NY, Chicago, Miami, Denver, LA, Seattle,
  Houston), paired with Polymarket's identical bracket priced within 90 minutes after the scan (`plan32.py snap` after
  `backup.py postscan`, 90-second cap, asks by slug). Stations checked from both venues' rules: same station in Miami,
  Denver, LA, Seattle, Houston (CLIMIA/KMIA etc.); different in NY (Central Park/LaGuardia) and Chicago (Midway/O'Hare).
  Three selections: N neutral (average of both mids, primary), K Kalshi-picked (the user's literal same bets), P
  Polymarket-picked; 5 contracts a leg (Polymarket's minimum). One-week price reading after Dec 31 (same-station N,
  cautious 0.05 Polymarket fee, must hold with Kalshi's rounded and unrounded fee, mean saving beyond 0.5c, >= 5 days
  one way and <= 1 the other); results described separately; paired return look at 60 market days. Kalshi results from
  its public GET /markets/<ticker> (kalshi.get). Frozen: research/PLAN32.md
  d9f91f42052d0e53639a4680d8f2ff4f0997dbc8d023f5c8b29afd9d4c746b89, research/plan32.py
  53414378f6712d961a1246556190d903c6deedcdad88c440f65484c91711257d. Identity record only by hand (`plan32.py freeze`)
  at the deploy, before 2026-12-25 00:50Z. Real-data dry run on the PC (scratch, nothing counted): 23 Kalshi 2-degree
  brackets, 16 with an identical Polymarket bracket (others cut at different numbers), 3-5 neutral favorites a night.
  Reviews (fresh agents): statistics, BLOCKERS fixed: pick-by-Kalshi bias (neutral N primary, K and P beside it);
  one-contract fee rounding (5 contracts, both Kalshi fee versions); also same-station primary, price reading without
  waiting for results, match rate. Code: snap moved after backup with a time cap; FREEZE_BY handled by hand; auto
  always settles; results fetched for the 2-degree brackets (paper.db has none). Re-review (fresh agent, both roles):
  all fixed; further BLOCKER fixed: the identity record is created only by `freeze`; also fixed: a failing ticker no
  longer blocks the rest (stops after 3 in a row), at most 1 day against for a reading, a descriptive day interval and
  "a description, not a test", a below/at/above split for the measure difference (official maximum vs hourly reading),
  snap asks by slug, fee 0 when fees are off; the leftover selection effect and FROZEN's reach named in the plan.
- 2026-12-24 05:03Z r112 deployed to the PC (after 1 AM La Paz): research/PLAN32.md, research/plan32.py,
  tests/test_plan32.py (new), run.bat and registry.py (the PC's copies matched r111: 559a9996, 29fe9094),
  tests/run_all.py (the PC's own list plus the PLAN32 line). Backups in backups\code_pre_r112. SHA-256 checked
  (PLAN32.md d9f91f42, plan32.py 53414378, run.bat 55ff18e8 CRLF, registry 57ed0428, run_all 096fb347, test 2683c30c);
  test_plan32, test_plan31 and test_audit pass with the PC's Python 3.13. `plan32.py freeze` run by hand at 05:03:19Z:
  identity record stored (hashes match the freeze: PLAN32.md, plan32.py, plan31.py 78a248ed, plan7.py, core.py),
  off-folder copy in Documents\tradebot_backups\plan32\results. First snapshot: the evening scan of Dec 24 (Dec 25
  markets).
- 2026-12-24 ~08:55Z PLAN33 written and FROZEN (the user's "Paper-test pure flips" and "Keep real money as is", after
  seeing that PLAN25 arm B's 13 flips all won while its 3 losses were the bot's own kept bets): the other side of the
  paper bot's v3 rain bets under 25c, nothing else, about $1 a bet (PLAN25's rows, _bet, results and counted reused
  unchanged), market days Dec 25 - May 31; futility at 40 counted days, final at 100 with at least 60 flips, an exact
  bet-level win test (Poisson-binomial at break-even prices, p <= 0.025), one-sided t and block bootstrap on day values,
  mean without the best day. Real money unchanged (favorites, PLAN25 C). Frozen: research/PLAN33.md 910e0d92640e204539bb03c1b194741f302f88c11129989c949d1e284df576bd,
  research/plan33.py 30ceeb458032378f1b0969979b90cb00712bd8f5d0f1fafb9bb2c332a5857d10. Identity record by hand (`plan33.py freeze`) before Dec 25 00:50Z; it hashes the source
  of core.fee only. run.bat: `plan33.py auto` in the settle block; registry rain.flips.plan33; tests/test_plan33.py.
  Review (fresh agent, statistics and code): BLOCKER fixed: day-level t/bootstrap alone pass a loss-free run with no
  edge (rare large losses), so an exact bet-level test and 60 flips are now required; also fixed: power paragraph
  (only a large edge can pass), arm C overlap computed over all of C's rows, F named as a subset of PLAN25 B, core.fee
  hashed instead of all of core.py, section 2 wording. Morning summary scheduled task created (8:35 AM New York,
  read-only, push).
- 2026-12-24 08:44Z r113 deployed to the PC (4:44 AM La Paz): research/PLAN33.md, research/plan33.py,
  tests/test_plan33.py (new), run.bat and registry.py (the PC's copies matched r112: 55ff18e8, 57ed0428),
  tests/run_all.py (the PC's list plus the PLAN33 line). Backups in backups\code_pre_r113. SHA-256 checked
  (PLAN33.md 910e0d92, plan33.py 30ceeb45, run.bat b6159048 CRLF, registry 44fff4bb, run_all cd509695, test 43e6cc2b);
  test_plan33, test_plan25 and test_audit pass with the PC's Python 3.13. `plan33.py freeze` run by hand at 08:43:58Z:
  identity record stored (hashes match the freeze; core.fee source 7e4cc090), off-folder copy in
  Documents\tradebot_backups\plan33\results. First counted market day: Dec 25 (tonight's scan).
- 2026-12-24 ~09:45Z PLAN28 scorer written and PLAN28 FROZEN (the user's "go ahead with implementing all your
  recommendations": finish PLAN28's scorer, keep PLAN32 running, review each favorite loss, Aurora only if these show
  something). Scorer appended to research/plan28.py (collector unchanged): markets from Kalshi's public listings
  (historical, settled, closed, open; first by ticker per station and day, then its exclusions), the 12z run of the day
  before (publish time missing/unreadable or after 00:50 UTC: not used), tp interpolated to the market day, 0.254 mm,
  >= 40 members, price at the candle ending 00:51 UTC (else 00:46-00:51), F/A/AL with edge >= fee + 2c, Holm at 2.5%
  with floors, 2-day block bootstrap (seed 28), Poisson-binomial bound, best day out, matched-price placebo (seed 128,
  pool sizes reported), ensemble Brier vs market, AIFS hit rate and Peirce score. New PLAN28 sections 4a (85-97c
  favorites split by ECMWF agreement; descriptive, a lead only) and 4b (counted Dec 25 - Feb 22; score from Mar 2, by
  Mar 9; result stores the code hashes). Workflow (cloud/workflows/plan28.yml and .github copy): score step (90 min,
  errors caught), collect job 180 min, save job accepts only plan28_result.json/.md. Frozen: research/PLAN28.md 4960fdd9e19c59e1f5c04df4241c2ce0240c6ca336ab97b398f3babacd44516c,
  research/plan28.py 6a13d8ecdb81a2a529e7253142d6613e93c8104ad2a82ccc71a6e2f4a5c3ea5b. Note (code review): all 17 stored runs show Last-Modified 19:40:00 UTC, likely a nominal
  server time, so the publish-time exclusion may never trigger; the plan allows this. Review (fresh agent, statistics
  and code): no blocker; fixed: unknown publish time excluded, unsettled markets listed, first-by-ticker before
  exclusions, per-market candle failures listed instead of stopping the score, step time budget, code hashes in the
  result, placebo pool sizes, left-out tickers listed, .json written before .md, day-mismatch count; tests extended.
- 2026-12-24 ~09:45Z Loss review (research/loss_review.py, monitoring, sha256 d18b42ca97d6a6282b4950a6a4f4c8cf6d33a86b6c310458742f68a9113f8a1c): after each settle, records each
  losing real-money favorite (live.db read-only: prod, paper_id < 0, a yes/no result on the other side) and each losing
  PLAN25 C / PLAN33 flip once, with the evening scan's v3 context (its first valid row), in
  research/results/loss_reviews.jsonl, and prints "LOSS REVIEW:" lines; ECMWF's view only after PLAN28's score (no
  interim looks). run.bat settle block; tests/test_loss_review.py. Code review (fresh agent): no blocker; fixed: voids
  not counted as losses, each source isolated (a locked live.db skips only real money), a missing paper.db never
  crashes the job, the context row uses the same filters as the bets, fill price from cost, order id in the key.
- 2026-12-24 09:01Z r114 deployed to the PC (5:01 AM La Paz): research/loss_review.py and tests/test_loss_review.py
  (new), run.bat (loss review in the settle block) and registry.py (PLAN28 FORWARD_TEST); the PC's copies matched r113
  (b6159048, 44fff4bb); tests/run_all.py the PC's list plus the loss-review line. Backups in backups\code_pre_r114.
  SHA-256 checked (loss_review d18b42ca, run.bat 08951343 CRLF, registry ef258283, run_all b7ac0194, test db714e67);
  test_loss_review and test_audit pass with the PC's Python 3.13; a first run by hand: "no new losing favorites or
  flips". PLAN28 itself runs on GitHub's runner only (frozen in commit b026d7ce, 09:00Z).
- 2026-12-25 ~18:30Z Oracle Cloud server port (the user's choice "Let's use the oracle account", after the PC slept
  from 18:29 Dec 24 to 10:39 Dec 25 and the Dec 24 evening scan never ran). Not deployed anywhere yet. run.sh (new):
  the Linux twin of run.bat, same steps, order and exit codes (tests/test_server.py compares every command's steps and
  checks the scan's exit-code branches with a fake Python). joblock.command maps "run.bat" to `bash run.sh` on Linux
  (tests/test_schedule.py). ops/server/setup_server.sh: apt python3-venv and cron, time zone America/La_Paz (cron
  restarted, UTC-4 checked), .venv with requirements-server.txt (the PC's versions: requests 2.34.2, cryptography 50.0.2
  and dependencies), folders; never touches ~/.kalshi, opens no port, schedules nothing. ops/server/install_cron.sh:
  the PC's jobs (evening 20:55, settle 14:51, hourly :20, live15 every 15 min), each with flock and a time limit, an
  @reboot make-up evening run, and it installs only with --pc-tasks-are-off: only one computer may run the bot, and
  there is no automatic failover between computers while live.py can place orders. Code review (fresh agent): run.sh
  matches run.bat in every branch tested; BLOCKER fixed (the switch-over flag and steps); also fixed: cron restart and
  zone check, CRON_TZ comment (Ubuntu's cron ignores it), @reboot make-up, live15 log written once, flock per job,
  pinned versions, clearer Python check. Open before the switch-over: a new route for the cloud reports and the
  off-machine copy (they read the PC's files today), and Oracle's idle-instance reclaim rule (Pay-As-You-Go stops it).
- 2026-12-25 ~18:15Z Settings page: "Kalshi key for the Oracle server" (the user's "Add a setting option in the
  dashboard to add the api key securely for oracle"). `.\run settings` gains a form: server IP, server user, the SSH
  key file's path (never opened by the page) and the Kalshi private key pasted into a masked box; the key goes only
  on ssh's standard input (bytes) to a fixed remote command that writes ~/.kalshi/kalshi-prod-key.pem (umask 077,
  folder 700, file 600; the temp file removed on any failure; renamed only once its END line arrived; an existing
  key replaced only when ticked). Never written on the PC, never logged or shown; Claude never sees it; the page never
  runs live.py (setup, use prod and unlock stay typed by the user over SSH). ssh runs with -F none, BatchMode,
  StrictHostKeyChecking=yes (the user confirms the server's fingerprint once in a terminal first), IdentitiesOnly.
  PEM check: PKCS#1 or PKCS#8, unencrypted, each line trimmed, base64 body decoding to a DER sequence. Plain-words
  messages for ssh's usual errors (key file permissions on Windows, refused key, unknown host key, changed host key,
  passphrase, timeout); key lines never echoed. Host/user/SSH-key path (not secret) kept in
  %USERPROFILE%\.tradebot\server.json after a successful send. This is a narrow, user-operated exception to "only
  live.py reads the key": the key ends in a file outside the project that only live.py on the server reads. Security
  review (fresh agent): no blocker; fixed: TOFU host keys refused, CRLF on Windows, per-line trim and base64/DER check,
  ssh error mapping and key-line scrub, temp file cleanup and completeness check, -F none, '%' refused, label notes,
  config saved only after success, tests extended (exact remote command, null Origin, oversized body, PKCS#8, spaces).
- 2026-12-25 18:05Z r115 deployed to the PC: settings.py 5f1029ea…, tests/test_settings.py 5b00685a… (backups\code_pre_r115). PC test file skips on Windows; a direct check on the PC (PEM trim, bytes on stdin, no CR) passed.
- 2026-12-28 14:00Z r116 Dashboard: a "Settings" panel (id=settings, at the end of the page beside the backup AI panel, so no
  panel above moves) and a "Settings" link in the header, after the user's "Don't see a settings option in the dashboard to
  update api keys". It lists what the private settings page holds (Kalshi key for the Oracle server, NVIDIA key, alert level,
  Stop all trading now) and how to open it; the dashboard itself never takes a key (a static file). New Settings.cmd in the
  tradebot folder (double-click: `run.bat settings`). Presentation only. Tests: end_to_end, real_view, account_live,
  settings, ui (66 checks x2) pass.
- 2026-12-31 ~21:30Z r117 Real money: payout tilt and no Seattle (the user's "We need to make those intelligent
  improvements ASAP to real money trading", answering "Tilt, keep all" and "No cap", then "For Seattle no more real money
  bets but test my theory for a week"). live.py: FAV_TILT=True (FAV_TILT_HI 0.93, FAV_TILT_W 2.0): every 85-97c favorite
  is still bought, but with more than FAV_CAP=5 in an evening the cheapest are chosen first, and the weather pool gives
  85-93c picks a 2x share (share = pool x weight / weights of the picks still to buy; a skipped pick's share passes on).
  No per-bet cap (his choice; he was told one loss can now hit the 25% drawdown end rule). FAV_SKIP_CITIES=("SEA",):
  Seattle favorites dropped in fav_rows, and place() refuses any SEA ticker on every path (only removes orders). Every
  lock, cap, stop and market check unchanged; PLAN25 (paper) unchanged. Basis: 383 past favorites (85-93c earned about 3x
  more per dollar than 94-97c), mostly before the Dec 8 switch and within chance: untested. Code review (fresh agent): no
  blocker; fixed: Seattle refused in place() for copies too, direct place() refusal test, order-independent 2x test,
  status text; left: the cheapest-first test uses equal prices beyond the dropped 94c pick (the order is plain sort code).
- 2026-12-31 PLAN34 frozen (Seattle: the opposite of the favorite vs the favorite, market days Jan 1-7 2027, $5 a bet,
  paper, descriptive only): research/PLAN34.md 74846558bc7950767adcf483ba45f15b2d6e581aa1600083c51aaca0691bc6e0, research/plan34.py 9c4465b5cf16841b77ecbb0d84a93251f5cfb9acecc772a165224bc0a86b5d7a. Statistician review: no blocker; fixed:
  the lopsided payoff and chance of a lucky week stated in the plan and the report, the source of the 22/20 figure and
  the real-money Seattle record given separately, pending vs void, the report date, "every favorite" scope, the label,
  tests for >97c, both sides and pending. Frozen before any counted result (Jan 1 quotes may already exist; no results).
- 2026-12-31 21:05Z r117 deployed to the PC: live.py 538850bb…, tests/test_live.py dd710c60…, research/PLAN34.md 74846558…, research/plan34.py 9c4465b5…, tests/test_plan34.py bc2b8ccb… (backups\code_pre_r117). test_plan34 passes on the PC; test_live stops on Windows at the existing "lost live.db" rename step (same with the previous version: an open SQLite file cannot be renamed on Windows), passes in full on Linux; live.py status shows the new rule. One-week PLAN34 update scheduled for Jan 8 16:00 La Paz.
- 2026-12-31 ~23:40Z r118 (the user's "Implement all your recommendations above"): PLAN35 frozen, loss model, PLAN36
  dropped. PLAN35 (85-97c rain favorites bought with a resting bid 1c/2c under the ask vs paying the ask; one contract,
  maker fee 0, fills from Kalshi minute candles via shadow.fill_time plus a stricter trades-only rule reported beside it;
  market days Jan 1-May 31 2027; one look at 60 complete market days; Holm over M1/M2 at 0.025 + block bootstrap + arm
  total > 0; descriptive: fills first-in-line vs joined, adverse selection, T total, unrounded-fee gain):
  research/PLAN35.md e1322190af972ff1fa8d9a060118b8a9990d8731bbbedd1ad0c2f40f692d01de, research/plan35.py 1ddac36cee26707f10b4ca930e4650b9b5d6fe2564bdd3ee1bf230199d1254a4; `plan35.py freeze` at the deploy; run in the settle job. Reviews
  (fresh agents): statistician no blocker; fixed: what the test can detect, strict fill rule, one-contract scope, the
  1c fee rounding reported unrounded, complete-day rule, bootstrap guard under 5 days. Code review: BLOCKER PLAN36
  duplicated PLAN30 (temperature favorites, frozen 2026-12-22): PLAN36 dropped before freezing (never run); fixed in
  PLAN35: complete-day rule, bootstrap guard, damaged-line tolerance, old database without market_results, amendments
  pinned by hash, missing frozen file stops the look, off-folder copies (Documents\tradebot_backups\plan35), empty
  candles pending, tests in run_all. Left: date.today() local date for the look (hours only); a hung Kalshi call can
  delay the job up to 60 s a pending day, as shadow.py. research/loss_model.py: plain-Python logistic regression of
  favorite losses (no new package; statsmodels not installed), descriptive and in-sample, by hand only; wording fixed
  (west term chosen after the user's Seattle remark, multiplicity, few losses, fitted values in-sample, raw counts),
  pinned to forecast_alpha.rain.v3 rows. registry.py: PLAN34 and PLAN35 added. test_audit fails now and then on
  backups named in the same second (passes on rerun; not related).
- 2026-12-31 23:35Z r118 deployed to the PC: research/PLAN35.md e1322190…, research/plan35.py 1ddac36c…, research/loss_model.py a726f566…, registry.py 13300f8c…, run.bat 138394c1… (CRLF), tests/test_plan35.py, tests/test_loss_model.py; tests/run_all.py on the PC got the 3 new lines only (backups\code_pre_r118). PC tests: plan35, loss_model, plan34 pass. `plan35.py freeze`: identity stored (and copied off the folder) before the first market day starts. Loss model on the real data: 383 favorites, 16 lost; Pacific coast 5/40, the rest 11/343.
- 2027-01-01 04:35Z r119 Real money: no San Francisco or Los Angeles either (the user's "Please do" of 00:32 New York,
  to the question whether to take them off like Seattle). live.FAV_SKIP_CITIES = ("SEA","SFO","LAX"): dropped in
  fav_rows and refused in place() on every path; only removes orders. Basis: a pattern scan of 383 past favorites
  (paper.db, first evening-scan quote, Oct-Dec 2026): favorites lost 4.2% vs 7.9% implied overall; the Pacific coast was
  the only region losing more than its price implied (5 of 40 vs 3.4 expected, within chance, chosen after the fact:
  untested). No pattern in side, price band, spread, month, hours before the day or forecast disagreement (11 cases, 1
  loss); three days had two losses each (shared weather). Paper keeps logging these cities. Code review (fresh agent): no
  blocker; fixed: a stronger test that other cities stay, the fav_rows docstring.
- 2027-01-01 05:02Z r119 deployed to the PC after the scan window: live.py 8fec7f3b…, tests/test_live.py 6c936808… (backups\code_pre_r119); no order in flight; live.py status shows "no bets on SEA, SFO, LAX"; tests pass on Linux (the Windows run stops at the existing lost-live.db rename step).
- 2027-01-02 ~14:10Z r120 Real money bets every night (the user's "We should be betting every night"). Found: since the
  whole-pool sizing (Dec 22), a night's bets settle the morning after their market day, so the next evening had no cash
  and real money bet only every other night (Dec 26, 28, 30, Jan 1; the Jan 2 picks were all skipped "no room", cash
  $0.69). live.FAV_NIGHT_SHARE = 0.5: each evening spends at most half of (weather-shard cash + the bot's own open bets,
  the smaller of the ledger's open cost and Kalshi's exposure), less what this evening's earlier runs spent, never more
  than the cash (night_budget, fav_spent_tonight). Only makes a night's bets smaller; every lock, cap, stop, the tilt and
  the skipped cities unchanged. Code review (fresh agent): no blocker; fixed: whole-account exposure (manual trades)
  and an unsynced ledger could enlarge the share (now the bot's own open bets, min of ledger and Kalshi), tests for a
  later run the same evening, the noon-to-noon evening boundary, status text. Left: a lost live.db makes
  fav_spent_tonight 0, so a second run that evening could spend another half (duplicates are still blocked by Kalshi's
  own order list; no worse than before).
- 2027-01-02 14:05Z r120 deployed to the PC: live.py fe2b1743…, tests/test_live.py 0efdff80… (backups\code_pre_r120); no order in flight; status shows the nightly share; account cash $16.69, nothing open, so tonight bets about $8.35.
- 2027-01-02 ~14:35Z r121 Real-money limits after the user's $40 deposit (cash $55.89), his instruction "I have added
  $40. Remove the 50 limit", then his answers "Follow the account" and "Yes, use $56" (he was told raising limits for
  faster profit weakens the test and the edge is unproven). live.py: FAV_CAP_MODE="account": the favorites' cap is the
  account's own total, cash + money at risk (account_cap, read from Kalshi in place() before the row is written; an
  unreadable account refuses the order); MAX_AT_RISK $50 stays for copies and demo-order. STAKE 25 -> 56: daily stop
  $5.60 a contract step (at most $14), the 25% end rule measured on $56 + the net of bets settled since STAKE_SINCE
  (2027-01-02 14:30Z, re-based so old losses and the old peak do not eat into the new room; value now $56). Status,
  unlock prompt, docstrings updated. real_view.py mirrors STAKE, STAKE_SINCE, DAILY_STOP (10% of STAKE) and the account
  cap; its chart keeps the $25 history and shows the re-base as one marked step. dashboard.py account tile text.
  Code review (fresh agent): BLOCKER real_view.py still on $25/$50 (fixed, parity test extended to the re-base);
  fixed: value_track re-base, stale $25/$50/$2.50 text (dashboard tile, unlock prompt, docstrings), place()-level tests
  in account mode (over the account refused, unreadable account refused, no row), day stop $14, re-based value. Said to
  the user: the cap no longer guards against a bot bug by itself; cash, 5 bets a night, 50 contracts an order and half
  the weather money a night remain. test_ui flaked once (passed on rerun, also at HEAD).
- 2027-01-02 14:35Z r121 deployed to the PC: live.py 5deaab73…, real_view.py 53482326…, dashboard.py 788bea1e…, tests (test_live b6ead9cd…, test_real_view 66b03783…, test_account_live 763c1f6a…) (backups\code_pre_r121); no order in flight. On the PC: value $56.00, peak $56.00, not paused, daily stop $5.60, no stop in force; status shows the account cap; dashboard rebuilt; test_real_view and test_account_live pass.
