# PLAN30: strong favorites on the daily temperature markets (paper, forward)

Written 2026-12-22, before any temperature-favorites result was computed. Research and paper only: never part of the
gate, never connected to live.py, never writes paper.db or live.db, never calls an order endpoint. Not financial advice.

## 1. Question and why
On the rain markets, the cheap side has been overpriced and favorites slightly underpriced (the bot's long shots lost
for months; PLAN25's arm C won 45 of 45 in its first 11 market days: interim, no verdict, and early streaks of
favorites are expected even with no edge). Kalshi's daily
high-temperature markets (KXHIGH*) are priced by the same kind of crowd. **Do strong favorites (85-97c) on the daily
temperature markets beat their price after Kalshi's fee?** This uses what we learned (the long-shot bias) on markets we
have not bet on, so it is a new test, not a re-run.

Expected result: no edge shown. A favorite at 92c must win about 92.5% of the time just to break even after the fee.

## 2. Data (all already recorded by the evening scan; no new source, no new domain)
- paper.db, read-only: the evening scans' decision rows for strategy `forecast_alpha.temp.v3` (scan kind `scan`), with
  their bid and ask; results from `market_results`, else the market's v3 obs row.
- **Markets:** KXHIGH* tickers that have a v3 obs row from any scan before their day (the brackets the scan logs and
  settles: the model could forecast them and the spread was within the scan's limit, so the result applies only to that
  subset). For each ticker, the first valid quote (bid > 0, bid < ask < 1) over all evening-scan decision rows of any
  reason, taken before the market's Kalshi day began.
- **Market days:** from the first market day whose evening scan runs after the freeze commit (CHANGELOG.md records both)
  to 2027-05-31. With the freeze before 2026-12-24 00:50 UTC, the first is 2026-12-24 (plan30.FIRST_DAY); a later
  freeze needs FIRST_DAY moved before freezing.

## 3. The bet (arm T)
- A ticker qualifies when exactly one side asks 85-97c: YES at the YES ask, or NO at 1 - the YES bid. Both sides
  qualifying (a very wide spread) is skipped. Every qualifying ticker is bet; there is no nightly cap.
- One contract on that side at its ask, paying Kalshi's taker fee (whole-cent round-up, core.fee). Profit = 1 - price -
  fee if it wins, -price - fee if it loses. A void or scalar result is left out and listed.
- **Day value** = the mean profit per contract of that market day's bets (cities and brackets on one day share weather,
  so each day counts once).

## 4. The test, judged once
- **Counted days:** a market day counts once all its tickers have a result, or 7 days after it (missing ones left out).
  The looks count market days with any logged ticker; the mean day value, the t test and the bootstrap use only days
  with at least one bet (a day without a bet is skipped, not scored 0, unlike PLAN25).
- **Futility look at 40 counted market days:** if the mean day value is at or below zero, PLAN30 stops: "no edge shown".
- **Final look at 100 counted market days** (or with what there is on 2027-06-08): "edge shown" only if all hold:
  1. at least 60 market days with a bet and at least 200 bets;
  2. one-sided t on the day values (df = days - 1) with p <= 0.025;
  3. the 95% interval (2.5th to 97.5th percentile draw) of PLAN7's moving-block bootstrap of the mean day value
     (plan7.boot_means, the shadow ledger's method; block 3 market days because weather systems last several days, as in
     PLAN25; 50,000 draws, seed 30) is above zero;
  4. the mean day value with the best day left out is above zero.
- Reported beside the verdict, descriptive only: bets, wins, win rate against the average price paid, total profit (also
  with Kalshi's finer fee rounding), the mean profit per bet, the worst fall, the bootstrap standard error beside the t
  test's (said in words when it is more than 20% larger), and the same figures by price band (85-89c, 90-93c, 94-97c)
  and by city. The best-day-out check guards little here (a favorite's best day is small; the risk is a loss).

## 5. What a pass would and would not mean
A pass earns at most a forward paper test of a real-money rule, written separately; real money needs a new reviewed
live.py path and the user's explicit, typed go-ahead. With 100 bet days the smallest edge it can reliably see is about
2-4c a contract (a win rate 2-4 points above the price); realistic favorite-bias edges are 0-2c, so the likely result is
"no edge shown / too noisy to tell". Expected failure: running totals look perfect until the first loss, which costs
90-98c. This is the second pre-registered test of the favorite-bias idea (after PLAN25 C); results are not pooled, a pass
supports only its own market type, and price bands and cities are descriptive, never promoted. It says nothing about
the live rain-favorites sizing now running.

## 6. Freezing (statistics review 2026-12-22, before any data: no blockers; day definition, block length 3, selection
wording, bootstrap SE, finer-fee total, power and failure mode added)
This text, research/plan30.py and its constants are frozen by SHA-256 in CHANGELOG.md before the first counted market
day; the code is changed only through an amendment the user approves, recorded before any number it affects.
