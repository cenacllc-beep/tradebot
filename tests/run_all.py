"""Run every automated test:  .\\run test   (or python tests\\run_all.py)
Each test uses fake data in its own temporary folder, never the real paper.db, the backup folders or the network.
Prints PASS/FAIL per test and exits 1 if anything failed."""
import os, sys, subprocess, tempfile, time
HERE=os.path.dirname(os.path.abspath(__file__)); WORK=os.path.dirname(HERE)
TESTS=[("test_fix.py",[],"daily loss stop, migration, clear margin, single-look gate"),
       ("test_started.py",[],"markets whose day has begun are skipped"),
       ("test_rainonly.py",[],"temperature logged but not traded"),
       ("test_end_to_end.py",[],"scan, settle, report and dashboard with fake markets"),
       ("test_shadow.py",[],"shadow tests: limit orders, price moves"),
       ("test_forward.py",[],"forward-test quote window and statistic"),
       ("test_export.py",[],"off-laptop backup export and restore"),
       ("test_fetch.py",[],"past-data collector against a fake Kalshi"),
       ("test_backtest2.py",["edge"],"plan-2 scorer finds a planted edge"),
       ("test_backtest2.py",["null"],"plan-2 scorer finds none when there is none"),
       ("test_plan3.py",["edge"],"PLAN3 tests A and B find planted edges"),
       ("test_plan3.py",["null"],"PLAN3 tests A and B find none when there is none"),
       ("test_plan4.py",["edge"],"PLAN4 copy tests find planted skill"),
       ("test_plan4.py",["null"],"PLAN4 copy tests find none when there is none"),
       ("test_live.py",[],"Kalshi orders against a fake exchange: locks, the at-risk cap"),
       ("test_kill.py",[],"kill switch: KILL or KILL.txt halts every trading step"),
       ("test_structure.py",[],"market-structure scanner: ladders, bucket sums, fees, order-book confirmation"),
       ("test_longshot.py",[],"favorite/longshot calibration finds a planted bias (exploratory)"),
       ("test_lip.py",[],"PLAN5 test L: liquidity-reward quotes, queue-aware fills, adverse selection, single score"),
       ("test_engines.py",[],"fees and incentives, resolution states, research-only enforcement, convergence view, post-mortems, metrics"),
       ("test_discover.py",[],"market discovery: pagination, combos, deduplication, lifecycle, caches, rate limit"),
       ("test_micro.py",[],"order flow: queue-aware join/improve/cross, planted imbalance signal, planted lead-lag (exploratory)"),
       ("test_combo.py",[],"combos: copula against the exact two-leg formula, implied correlation, out-of-sample report"),
       ("test_tbcommon.py",[],"shared helpers: HTTP retries and rate limit, parsing, statistics, crash-safe JSON files"),
       ("test_audit.py",[],"decision audit ledger, strategy registry, calibration, shadow selector"),
       ("test_marks.py",[],"live prices of open paper trades on the account chart (read-only)"),
       ("test_freshness.py",[],"data freshness checks, scheduled-job results, clock skew, one time zone for reports"),
       ("test_ohlc.py",[],"historical candle checks: anomaly codes, the OHLC audit, PLAN5 L's descriptive candle record"),
       ("test_schedule.py",[],"scheduled runs: evening scan window, job lock, battery and missed-run settings in the installer"),
       ("test_settle.py",[],"settle survives network errors: one unreachable market never loses the others' results"),
       ("test_veto.py",[],"no rain trade when forecast and market are 30+ points apart; Detroit and West Palm Beach priced"),
       ("test_gatelook.py",[],"stop date: the gate judged once and stored; v3 keeps paper-trading after it (user, 2026-11-06), the ledger does not"),
       ("test_nov11.py",[],"Nov 11 report (PLAN6): read-only, quotes the stored look, gate's own statistic, cloud days never mixed"),
       ("test_plan7.py",[],"PLAN7: corrected v3 fitted once after the test, forward looks at 60 and 110 days, read-only"),
       ("test_plan8.py",[],"PLAN8: the price with the airport forecast mixed in, fitted once on past data, looks at 60 and 110 days"),
       ("test_plan9.py",[],"PLAN9: v3's hourly chances in 6-hour blocks, vs the price and vs v3, looks at 60 and 110 days"),
       ("test_plan10.py",[],"PLAN10: HRRR features on synthetic grids, fit once, holdout after the model, scored once"),
       ("test_plan11.py",[],"PLAN11: radar and gauge vs the intraday price on fake frames, METAR and candles; delays, rules, scored once"),
       ("test_plan24.py",[],"PLAN24: MRMS radar on fake grids and listings; file selection, Q/S/C, 25% rule, segments, scored once"),
       ("test_plan15.py",[],"PLAN15: 15-minute BTC/ETH markets, random walk and frozen logistic models vs the price, scored once"),
       ("test_plan16.py",[],"PLAN16: four rules for the 15-minute markets on synthetic data, scored once, never an order"),
       ("test_live15.py",[],"PLAN15F: live paper bets on the 15-minute markets, fake Kalshi/Coinbase, never an order"),
       ("test_plan19.py",[],"PLAN19: liquidity-reward quotes on all rewarded markets, weight drift, fills, ladder marks, single score"),
       ("test_plan20.py",[],"PLAN20: cheap sides of every 15-minute series, groups, frozen ridge model, scored once, never an order"),
       ("test_live20.py",[],"PLAN20 forward logger: snapshots, gaps, settle, paper replay, never an order"),
       ("test_plan21.py",[],"PLAN21: walk-forward engine, monthly fit and freeze, screen, e-process, registry, waits, scored once"),
       ("test_probe22.py",[],"PROBE22: Deribit DVOL history, counts and hashes only, never a value, nothing from Nov-Dec 2026"),
       ("test_plan22.py",[],"PLAN22: DVOL model, no look-ahead, Nov-Dec and pre-2027 guards, fit bounds, Holm, placebos, scored once"),
       ("test_plan23.py",[],"PLAN23: maker vs taker copies of the paper rain bets, queue fills, fee per level, mids, D, scored once"),
       ("test_manifest.py",[],"code manifest: the same code on the PC, in the repository and in the working copy"),
       ("test_plan4launch.py",[],"PLAN4 chains started from a flag by the hourly job: once, detached, never while running"),
       ("test_moves.py",[],"renamed temperature series; PLAN5 L sampled on GitHub and the PC, merged once before the score"),
       ("test_learn.py",[],"learning report: pattern screen, read-only"),
       ("test_attribution.py",[],"win/loss attribution: Brier decomposition, luck vs skill vs fees, read-only"),
       ("test_real_view.py",[],"dashboard real-money section: same numbers as live.py, markers, read-only"),
       ("test_account_alerts.py",[],"trades not made by the bot: 7-day net (yes/no/scalar/void, mixed), alert level, PC toast, escaping"),
       ("test_plan27.py",[],"PLAN27: AI forecasters on 15-minute BTC/ETH, follow and bet against; placebo, Holm, scored once"),
       ("test_plan26.py",[],"PLAN26: limit orders on 15-minute markets (model long shots, favorites); past data, scored once"),
       ("test_plan25.py",[],"PLAN25: flip the bot's cheap bets or buy strong favorites, $1 paper bets; looks once, never an order"),
       ("test_plan28.py",[],"PLAN28 scorer: ECMWF forecast per market, rules F/A/AL, Holm with floors, favorites split; offline"),
       ("test_loss_review.py",[],"loss review: losing favorites and flips recorded once with the bot's forecast; read-only"),
       ("test_plan33.py",[],"PLAN33: pure flips of the bot's rain bets under 25c, paper; reuses PLAN25; looks once, no network"),
       ("test_plan34.py",[],"PLAN34: Seattle, the opposite of the favorite vs the favorite, one week, paper; descriptive"),
       ("test_plan35.py",[],"PLAN35: favorites by resting bid 1-2c under the ask vs paying it; fills from candles, ready days, looks once"),
       ("test_loss_model.py",[],"loss model: plain-Python logistic fit of favorite losses; in-sample, descriptive"),
       ("test_plan32.py",[],"PLAN32: same Kalshi temperature favorites on Polymarket; keys, 60-minute match, costs, results, week reading"),
       ("test_plan31.py",[],"PLAN31: Polymarket temperature favorites, paper; window, first quote, fees, results, one-week comparison; GETs only"),
       ("test_nudge.py",[],"watchdog: starts the backup AI or PLAN23 only when GitHub skipped them; never cancels or merges"),
       ("test_account_live.py",[],"real-money headline = Kalshi's account total, account history, run dashboard live (localhost only, snapshot only)"),
       ("test_markets.py",[],"Kalshi vs Polymarket research: retries, fees, prices"),
       ("test_settings.py",[],"settings page: NVIDIA key sent to GitHub's encrypted secret on stdin; localhost, one-time path, never stored"),
       ("test_pc_report.py",[],"PC report when Claude is unavailable: facts from tasks.log, AI wording checked, DPAPI key, toast, never an exit code"),
       ("test_backup_ai.py",[],"backup AI (NVIDIA, GitHub): check, report, rerun; fixes proposed, tested with no secrets, published as a PR only; never orders"),
       ("test_ui.py",[],"every dashboard button and tab (needs Playwright)")]
def main():
    sys.path.insert(0,WORK)
    import core
    if core.kill_file():   # the tests that scan would stop (correctly) and report false failures
        print("The kill switch is ON (%s), so the tests would stop. Run them after .\\run unkill."%core.kill_file().encode("ascii","replace").decode("ascii")); sys.exit(2)
    root=tempfile.mkdtemp(prefix="tradebot_tests_"); fails=0
    for i,(f,extra,what) in enumerate(TESTS):
        out=os.path.join(root,"t%02d"%i)
        env=dict(os.environ,PAPER_DB=os.path.join(out,"paper.db"),TRADEBOT_OFFSITE_BACKUPS=os.path.join(out,"offsite"),PYTHONIOENCODING="utf-8")
        t=time.time(); r=subprocess.run([sys.executable,os.path.join(HERE,f),WORK,out]+extra,capture_output=True,text=True,encoding="utf-8",errors="replace",env=env)
        skipped="SKIPPED" in r.stdout
        st="SKIP" if skipped and r.returncode==0 else ("PASS" if r.returncode==0 else "FAIL")
        print("%s  %-22s %-50s %4.1fs"%(st,f+(" "+extra[0] if extra else ""),what,time.time()-t))
        if st=="FAIL": fails+=1; print("      "+(r.stdout[-800:]+r.stderr[-1500:]).replace("\n","\n      "))
    print("%d of %d tests failed. Temporary files: %s"%(fails,len(TESTS),root) if fails else "All tests passed (temporary files: %s)."%root)
    sys.exit(1 if fails else 0)
if __name__=="__main__": main()
