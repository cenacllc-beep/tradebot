# PLAN26: limit orders on Kalshi's 15-minute markets, the model's long shots and the favorites (past data, scored once)

Written 2026-12-09, about 09:30 La Paz, at the user's request ("Please do", to the test offered in so many words: "the
model's best long-shot picks and the favorite side, both entered with limit orders ... scored once"), before any of its
data was read; revised the same morning after its statistics review (section 7), still before any download. Research and paper only: never part of the gate, never connected to live.py, never writes paper.db or
live.db, never calls an order endpoint. Not financial advice.

## 0. The question and the honest prior
- Every 15-minute test that paid the asking price lost about the fee and spread (PLAN16, PLAN18, PLAN20: CHANGELOG).
  PLAN20's frozen model did pick better long shots than random ones (5.0% won against 3.1% at the same prices, placebo p
  0.0002) but not by enough to beat price plus fee; cheap sides won less than their prices (3.3% against 4.7%).
- Question: entered as a **resting limit order** (a better price than the ask; no fee on these markets' fee type,
  "quadratic", Kalshi fee schedule of July 2026), does (L) the model's long-shot pick or (F) the favorite side make money?
- Against it: a resting order fills mostly when the price moves against it (adverse selection), and many never fill.
- **How the arms were chosen (after looking):** F is the mirror image of PLAN20's measured shortfall (cheap sides won 3.3%
  at asks averaging 4.7%, so favorites won more than their prices on June-October data), and PLAN25's weather favorites
  prompted it; its prior is better than "nothing". L is not PLAN20's rule: its line is q + 1c with no fee, and the idea
  came from PLAN20's placebo result (the model's picks beat random ones). PLAN20's model sees a quote at candle m; it
  does not know that a limit order fills only after the price has come down to q.
- **Expected result:** no edge shown for L; for F, possibly a small edge, but at the likely fill counts the most
  probable outcome is still no edge shown.

## 1. Data (Kalshi's public API only: already approved; read once, on GitHub's runner)
- **Series:** research/results/plan20_series.json (frozen 2026-11-26), groups crypto, metals, energy and fx (42
  series). BTC/ETH (PLAN15's check period) and "other" are never read.
- **Markets:** settled yes/no markets closing **2026-11-01 to 2026-11-25** La Paz (25 days). No test has read these:
  PLAN20 stopped at Oct 31, and from Nov 26 research/live20.py settled markets and wrote paper bets by PLAN20's model
  (shown by attribution.py and the dashboard), so Nov 26 on is left out.
- **Per market:** result, open and close, and the one-minute candles exactly as PLAN20 section 1 and parse_candles
  record them (yes bid and ask closes, highs and lows, last price, volume, open interest), candles m = 1..14.
- Counts and a format check before any result is used (markets per series-day, candle errors, crossed quotes, markets
  closing outside their day or the period, listings skipped); a market outside its day or the period, or without a
  yes/no result, stops the score. Fee types come from PLAN20's frozen series table (Nov 26); series of any fee type
  other than "quadratic" are left out and counted.

## 2. Orders (fixed now)
For a side (YES, or NO priced as 1 minus the YES leg, PLAN20 section 2) in decision candle m (m = 1..13, the candle must
exist, with 0 < bid < ask for that side):
- **Order price q:** bid + 1c when ask - bid is at least 2c (a new best bid), else the bid (joining it).
- **Fill:** the order rests from candle m + 1 through candle 14. It fills in the first of those candles that exists, shows
  volume above zero, and whose side ask low is at most q (improved), or at most q - 1c (joined: the price must trade
  through). The NO side's ask low is 1 minus the YES bid high. A missing candle never fills. Unfilled orders cost
  nothing. Without the volume condition is reported as a sensitivity check, never a verdict.
- **Fee:** none (resting orders on "quadratic" series pay no fee); a series of another fee type is left out.
- **Stake:** $1: C = floor(1.00 / q) contracts. Profit = C x (1 if the side wins else 0) - C x q; the statistic's unit
  is **profit per dollar staked**, r = profit / (C x q) (an F bet stakes about 93c in one contract, an L bet about $1).
- **One order per arm per window per series:** the first decision candle, scanning m in order and, within a minute,
  markets by ticker then YES before NO, that passes the arm's rule. That order stands whether it fills or not.

The arms:
- **L (the model's long shots):** the side's ask is 1-10c and PLAN20's frozen model (research/results/plan20_model.json,
  unchanged, its features at candle m) gives p >= q + 0.01.
- **F (the favorite):** the side's ask is 90-97c inclusive.

## 3. The statistic (once)
For each arm, over **filled** orders: the mean of r, its day-clustered standard error (La Paz day of the close), t with
days - 1 degrees of freedom, one-sided p. Holm over L and F at a family-wise 2.5%, ranked by those p values (the
smaller at 1.25%, the other at 2.5% only if the first passes). An arm passes only if all of these hold:
1. its t test clears its Holm level;
2. a bootstrap of 2-day blocks of consecutive La Paz days (not circular; 10,000 draws, seed 26) has the quantile at its
   Holm level above zero;
3. PLAN20's exact Poisson-binomial bound on the number of wins, each bet's null chance set to break-even (q), at its
   Holm level (necessary only: it treats bets as independent);
4. the mean stays above zero with the best day left out.
Floors: at least 300 fills on at least 20 days, else "not testable". An arm that is not testable stops Holm there: if it
ranks first, the other arm is not passed either (conservative). The bootstrap's blocks run over every calendar day of
the period (a day without fills adds nothing), and its quantile at level a is the ceil(a x 10,000)-th smallest mean.
Reported next to it, never a verdict: profit per placed order (unfilled as 0); the number of windows where L and F
placed, and filled, opposite sides of the same market; fill rate; win rate against average price; by group, by minutes left and by price
band; the same rule bought at the ask of candle m + 1 with the taker fee (PLAN20 section 2), to show what the limit order
changed. Every order is saved (research/results/plan26_orders.json.gz) so the score can be checked.

## 4. What a result can lead to
- **Pass:** a forward paper test on new markets with these exact rules, written and frozen before it starts. Real money
  only after that passes, through a new reviewed live.py path and the user's typed go-ahead.
- **No edge shown or not testable:** stop. Not re-run with other prices, bands or minutes (CLAUDE.md section 11a).

## 5. Power (stated before the data)
In r (per dollar staked): F, a 93c favorite, has an SD of about 0.27; L, a 3c long shot, about 5.7 (one contract's 17c
SD over its 3c stake). 25 days of about 40 series x 96 windows offer up to 96,000 orders per arm. F: +1c a dollar
needs about 7,000 fills at the 1.25% line with 80% power. L: +10% a dollar needs about 32,000 fills, so L will most
likely be "no edge shown" even if a small edge exists. Day clustering and the extra conditions lower power further.
Fill rates are unknown before the data.

## 6. Freeze
This text and research/plan26.py are frozen by SHA-256 in CHANGELOG.md before the first download; where they differ, the
text wins by an amendment recorded before any number.

## 7. Statistics review (2026-12-09 morning, before any download)
An independent review (agents/statistician.md) found one blocker, fixed: markets from Nov 26 on had been seen by
live20's paper bets, so the period ends Nov 25. Also applied: the selection disclosed (section 0); the unit made
profit per dollar staked; the Poisson-binomial and best-day-left-out conditions; the fill rule pinned (NO side, missing
candles, volume above zero, with the no-volume version as a sensitivity check); the t degrees of freedom and the block
bootstrap pinned; profit per placed order and the L/F overlap reported; fee types recorded. After the code review
(same morning, before the freeze): the format check spelled out; fee types from PLAN20's frozen table; blocks over
every period day; the taker comparison at candle m + 1; orders saved; Holm with an untestable arm stated.
