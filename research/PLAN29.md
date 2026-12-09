# PLAN29: every pandas-ta indicator, in both directions, on the 15-minute Bitcoin and Ether markets (baseline + confirm)

Written 2026-12-09, about 11:30 La Paz, at the user's request ("Test all indicators in both directions across historical
data to establish baseline win rates") and his approval of pandas-ta (CLAUDE.md section 3, 2026-12-09 09:20), before
any indicator was computed on market data. Research and paper only: never part of the gate, never connected to live.py,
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
- **Indicators:** every output column of pandas-ta 0.4.71b0's full study (`df.ta.study("all")`, PROBE27: 151 indicators,
  262 columns; TA-Lib is not installed, so most candlestick patterns are absent), computed per UTC day on the
  one-minute candles from 600 minutes before the day's first window to its last window's minute 5. A column whose value
  at a decision minute is missing or not finite gives no signal there.
- **Decision minute k = 5** of each window (the candle ending 5 minutes after it opens), as PLAN27.
- **Standardised value:** z = (x_k - mean) / SD of the column's own 240 values ending at minute k - 1 (the 4 hours before,
  no look-ahead); no signal when that SD is 0 or fewer than 200 of the 240 values exist.
- **Signal:** "up" when z > 1, "down" when z < -1, none otherwise.
- **Two directions per column:** **follow** buys YES on "up" and NO on "down"; **against** buys the opposite.
- **Fill and fee (PLAN15/PLAN27):** the chosen side's ask at the close of minute k + 1; no trade when that candle is
  missing, its ask is $1.00, or it does not show 0 < bid < ask. One contract; fee = round up(multiplier x 0.07 x P x
  (1 - P)) to the cent. Profit per contract = (1 if the side won else 0) - P - fee.
- A **candidate** is (asset, column, direction): about 2 x 262 x 2 = 1,048 candidates.

## 3. Baseline table (descriptive, every candidate, both periods)
For every candidate and period: trades, days, win rate, average price paid, the price's implied win rate, profit per
contract, and its day-clustered standard error. Published in full (research/results/plan29_baseline.json and .md).
It is a description, not a finding: with about 1,000 candidates, about 25 will show |t| > 2 by chance.

## 4. Choose on September, judge once on October
- **Choice (screen period only):** for each asset, the 5 candidates with the highest day-clustered t of profit per
  contract, among those with at least 300 trades on at least 20 days. Ties: the larger number of trades, then the column
  name. The 10 chosen are written to research/results/plan29_chosen.json, with its SHA-256 recorded, before any October
  outcome is read.
- **Judgement (confirm period, once):** each chosen candidate's mean profit per contract in October, its standard error
  clustered by UTC day, t with days - 1 degrees of freedom, one-sided p. **Holm over the 10** at a family-wise 2.5%. A
  candidate passes only if all of these hold at its Holm level: the t test; a bootstrap of 2-day blocks of consecutive
  UTC days (50,000 draws, seed 29; quantile ceil(a x 50,000)-th smallest) above zero; PLAN20's Poisson-binomial bound
  (break-even P + fee; necessary only); the mean above zero with the best day left out; and the matched-price placebo of
  PLAN27 section 4 (random window-sides of the same 5-cent band, same day when possible, 20,000 draws, seed 129).
  Floors: 200 trades on 15 days in October, else "not testable" (it stays in Holm's count and, ranked first, stops the
  procedure).
- Reported: each chosen candidate's September and October numbers side by side and the 95% interval of its October mean.

## 5. What a result can lead to
- **Pass:** a forward paper test of that indicator rule on new windows, written and frozen first. Real money only after
  that passes, through a new reviewed live.py path and the user's typed go-ahead.
- **No edge shown:** stop. The screen is not re-run with other thresholds, minutes or windows (CLAUDE.md section 11a).

## 6. Power (stated before the data)
About 2,900 windows per asset in October. A candidate firing in a third of them makes about 950 trades; at prices near
50c a contract's SD is about 0.5 dollars, so the October standard error is about 1.6c before day clustering, and the first
Holm step (t about 2.8 at 0.25%) needs about 5c a contract. Only a large October edge can pass. The September choice is
biased upward (winner's curse): expect October to be worse than September even for a real rule.

## 7. Freeze
This text and research/plan29.py are frozen by SHA-256 in CHANGELOG.md before the first indicator is computed; where
they differ, the text wins by an amendment recorded before any number.
