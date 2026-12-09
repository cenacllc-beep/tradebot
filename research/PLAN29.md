# PLAN29: every pandas-ta indicator, in both directions, on the 15-minute Bitcoin and Ether markets (baseline + confirm)

Written 2026-12-09, about 11:30 La Paz, at the user's request ("Test all indicators in both directions across historical
data to establish baseline win rates") and his approval of pandas-ta (CLAUDE.md section 3, 2026-12-09 09:20), before
any indicator was computed on market data; revised the same day after its statistics review (section 8), still before.
Research and paper only: never part of the gate, never connected to live.py,
never writes paper.db or live.db, never calls an order endpoint. Not financial advice.

## 0. The question and the honest prior
- For every indicator pandas-ta computes on one-minute Bitcoin and Ether prices, what are the win rate and profit of
  **following** it and of **betting against** it on Kalshi's 15-minute windows (the baseline table the user asked for),
  and does any of them hold up on data it was not chosen on?
- PLAN16 already tested trend, volatility and order-flow rules on these markets: all lost after fees. With hundreds of
  candidate rules, many will look good on one month by chance alone; that is why the best ones are chosen on September
  and judged once on October, with a correction for the number confirmed. **Expected result: no edge shown.**
- These windows were read by PLAN15-18 (disclosed in PLAN27 section 0); no indicator was computed on them before.

## 1. Data
- **Windows:** KXBTC15M and KXETH15M windows closing 2026-09-01 to 2026-10-31 UTC, from PLAN15's day files (reference
  price S0, result, Kalshi one-minute yes bid and ask per minute, fee multiplier). **Screen period:** windows closing
  Sep 1-30. **Confirm period:** Oct 1-31.
- **Prices:** Coinbase Exchange's public one-minute candles (open, high, low, close, volume), BTC-USD and ETH-USD, kept
  in memory only (never written; PLAN15 section 2), labelled by the minute they end.

## 2. The indicators and their signals (fixed now)
- **Indicators:** every output column of pandas-ta 0.4.71b0's full study run with `lookahead=False`
  (`df.ta.study("all", lookahead=False)`; TA-Lib is not installed, so most candlestick patterns are absent), with every
  package of PROBE27's run pinned (pandas 3.1.2, numpy 2.2.6, numba 0.61.2, llvmlite 0.44.0, python-dateutil 4.0.0,
  tqdm 4.70.1, tzdata 2026.6); the code refuses other versions of pandas-ta, pandas and numpy. **The column list is frozen from PROBE27's indicators run**
  (research/results/probe27_indicators.json, its SHA-256 recorded at the freeze): a column whose value at minute k
  differs between the full frame and the frame cut at k (it looks ahead, e.g. a shifted chikou or centred DPO) is
  dropped, and so is a column with fewer than 200 values on 2,000 made-up candles. Each kept column has a class from the
  same run: **level** (in price units: median |x / close - 1| under 0.2), **state** (at most 5 distinct values), or
  **continuous**. PROBE27's run (2,000 made-up candles) made 271 columns: 9 look ahead and 3 are too sparse, so **259
  columns are kept** (142 continuous, 81 level, 36 state); ZIGZAG* (a repainting pivot indicator; too sparse there
  anyway) is never kept.
- **Look-ahead check on market data:** on every asset-day, 4 windows (the first, about a third, about two thirds and
  the last with full candles) are re-computed on the frame cut at their decision minute; a column any of whose 241
  values used (minutes k - 240 to k) differs from the full-day frame is recorded in that day's signal file, and a column
  recorded on any day of either month is left out of the choice, the judgement and the baseline. Choosing waits until
  both months' signals are saved, so this list is complete before any choice.
- **Computing:** per UTC day, on the one-minute candles from 840 minutes before the decision minute of the day's first
  window (600 minutes of warm-up before its 240-minute z history) to its last window's minute 5. A day with more than
  5% of its windows short of candles (a Coinbase gap) is not saved and is fetched again on a later run (never filled). **Missing candles are never filled or shifted:** no signal when the candle ending at minute k, or
  any of the 240 before it, is missing. A column whose value at a decision minute is missing or not finite gives no
  signal there.
- **Decision minute k = 5** of each window (the candle ending 5 minutes after it opens), as PLAN27.
- **Signal by class (no look-ahead: only values up to minute k):**
  - **continuous:** z = (x_k - mean) / SD of the column's own 240 values ending at minute k - 1; "up" when z > 1, "down"
    when z < -1; no signal when that SD is 0 or fewer than 200 of the 240 values exist.
  - **level:** the same z rule on d = (close - x) / close (how far the price sits above the level), so a band or average
    is read relative to the price, not as a price.
  - **state:** "up" when x_k > 0 and x_k differs from x at minute k - 1 (a fresh switch to a positive state), "down" when
    x_k < 0 and it differs (fresh switch to a negative state); none otherwise. For 0/1 flags, "up" when it turns 1.
    Both values must exist (a value after a missing one is not a switch).
  - "Follow" therefore means **a high value predicts up**, not the textbook reading (a high RSI is read as "up", and
    betting against covers the overbought reading). Volatility and volume columns have no natural direction; both
    directions are still tested.
- **Two directions per column:** **follow** buys YES on "up" and NO on "down"; **against** buys the opposite.
- **Fill and fee (PLAN15/PLAN27):** the chosen side's ask at the close of minute k + 1; no trade when that candle is
  missing, its ask is $1.00, or it does not show 0 < bid < ask. One contract; fee = round up(multiplier x 0.07 x P x
  (1 - P)) to the cent. Profit per contract = (1 if the side won else 0) - P - fee.
- A **candidate** is (asset, column, direction): 1,036 candidates. Follow and against are mirror images (their
  profits sum to minus the spread and two fees), so each column is in effect one two-sided choice.

## 3. Baseline table (descriptive, every candidate, both periods)
For every column, asset and period, one row with both directions: trades, days, win rate, average price paid, the
price's implied win rate, profit per contract, its day-clustered standard error, and the matched-price placebo mean
(random window-sides at the same prices) as each row's baseline. Published in full (research/results/plan29_baseline_september.json and
.md at the choice, plan29_baseline_october.json and .md at the judgement), each row also giving the break-even (price +
fee). It is a description, not a finding: with about 1,000 candidates, about 46 will show |t| > 2 by chance alone
(the table says so); September figures of the chosen candidates are biased upward (winner's curse); October figures of
candidates not chosen are descriptive only and can never seed a new plan on these windows.

## 4. Choose on September, judge once on October
- **Choice (screen period only):** for each asset, the 5 candidates with the highest day-clustered t of profit per
  contract, among those with at least 300 trades on at least 20 days. Ties: the larger number of trades, then the column
  name; a candidate whose September trades agree on the side bought in more than 90% of the windows both traded with
  one already chosen for that asset is skipped (no near-copies such as EMA_10 and SMA_10). The 10 chosen are written to research/results/plan29_chosen.json, committed in its own run, with
  its SHA-256 recorded in CHANGELOG.md, before any October outcome is read; the judgement refuses otherwise.
- **Judgement (confirm period, once):** each chosen candidate's mean profit per contract in October, its standard error
  clustered by UTC day, t with days - 1 degrees of freedom, one-sided p. **Holm over the 10** at a family-wise 2.5% (an asset with fewer than 5
  eligible candidates fills the gap with "not testable" entries, p = 1, so the family stays 10). A
  candidate passes only if all of these hold at its Holm level: the t test; a bootstrap of 2-day blocks of consecutive
  UTC days (50,000 draws, seed 29; quantile ceil(a x 50,000)-th smallest) above zero; PLAN20's Poisson-binomial bound
  (break-even P + fee; necessary only); the mean above zero with the best day left out; and the matched-price placebo of
  PLAN27 section 4 (random window-sides of the same 5-cent band, same day when possible, 20,000 draws, seed 129).
  Floors: 200 trades on 20 days in October, else "not testable" (p = 1, ranked last, still counted).
- Reported: each chosen candidate's September and October numbers side by side and the 95% interval of its October mean.

## 5. What a result can lead to
- **Pass:** a forward paper test of that indicator rule on new windows, written and frozen first. Real money only after
  that passes, through a new reviewed live.py path and the user's typed go-ahead.
- **No edge shown:** stop. The screen is not re-run with other thresholds, minutes or windows (CLAUDE.md section 11a).

## 6. Power (stated before the data)
About 2,900 windows per asset in October. A candidate firing in a third of them makes about 950 trades; at prices near
50c a contract's SD is about 0.5 dollars, so the October standard error is about 1.6c before day clustering. With day clustering
(about 30 degrees of freedom) Holm's first step needs t of about 3.0: 5c a contract gives only about even odds, 80% power
needs about 6c. Realistic edges below about 1c a contract cannot be detected at all. The September choice is
biased upward (winner's curse): expect October to be worse than September even for a real rule.

## 7. Freeze
This text and research/plan29.py are frozen by SHA-256 in CHANGELOG.md before the first indicator is computed; where
they differ, the text wins by an amendment recorded before any number.

## 8. Reviews (2026-12-09, before any indicator on market data)
Code review: a look-ahead check on market data (section 2), the warm-up stated as the code computes it, baseline files
named, short days fetched again, the choice's SHA-256 checked against CHANGELOG.md, the Holm family fixed at 10, every
package pinned.

Statistics review:
One blocker fixed: look-ahead inside pandas-ta (lookahead=False, a truncation test, look-ahead columns dropped and the
column list frozen from PROBE27). Also: signals by column class (level, state, continuous) with "follow" defined as
"high predicts up"; near-copy picks skipped; both directions in one baseline row with a placebo baseline and stronger
caveats; missing candles never filled; the October floor raised to 20 days; power restated with day clustering.
