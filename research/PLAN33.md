# PLAN33: pure flips: take the other side of the bot's cheap rain bets, and nothing else (paper, forward)

Written 2026-12-24 (early morning, La Paz), before any market day it counts was scanned, at the user's request ("the
stats are much better with this concept but only if we can identify the reasons we lost those bets when betting the
opposite"; then "Paper-test pure flips"). Research and paper only: never part of the gate, never connected to live.py,
never writes paper.db or live.db, never calls an order endpoint. Real money stays on PLAN25 arm C's favorites rule,
unchanged (the user's choice of the same day). Not financial advice.

## 1. Where the idea comes from (honest record)
PLAN25 arm B flips the paper bot's v3 rain bet when it costs under 25c and otherwise keeps the bot's bet. Its record to
Dec 23 (19 settled bets, -$1.24) was split, after looking, into the 13 flips (13 won, +$0.60) and the 6 bets it kept
(3 won, -$1.84: the three losses, 29-42c bets of the bot's own). That split follows from B's own definition, but it was
seen on the same bets, so it is a lead, not a result. This plan tests the flip half alone on new market days. Expected
result: no edge shown. A flipped side costs 75-99c; at those prices one loss costs a whole stake, and the past 13 wins
are too few to separate a small edge from luck (a 90c favorite wins 13 in a row about a quarter of the time).

## 2. Data (read-only, the PC's paper.db, exactly PLAN25 section 2, reused through PLAN25's frozen code)
The first valid evening-scan quote per KXRAIN ticker with a v3 obs row, before its day began (plan25.first_rows);
results from market_results, else the v3 obs row (plan25.results); only yes and no count; a market without one 7 days
after its market day is left out and listed. **Market days from 2026-12-25 to 2027-05-31.** The identity record is
stored before the evening scan of Dec 24; a Dec 25 market quoted on an earlier evening was quoted before any of its
results existed, so nothing is seen early.

## 3. The arm (F, fixed now)
Every row whose reason is TRADE and whose side's ask is under 25c: the other side at its ask, k = floor($1.00 / price)
whole contracts (plan25._bet), fee core.fee(price, k). Profit = k x (1 if that side won, else 0) - k x price - fee.
Rows the bot does not trade, or trades at 25c or more, are never bet. A market day's value is the sum of its flips'
profits (0 when there was none); a day counts when at least one row of section 2 with a counted result carries it
(plan25.counted), so the day count matches PLAN25's.

## 4. The looks, judged once
- **Futility look at 40 counted market days:** mean day value at or below zero: stop, "no edge shown".
- **Final look at 100 counted market days** (or with what there is on 2027-06-08): "edge shown on new markets" only if
  all hold: at least 60 flips; an exact bet-level test: the chance of at least the observed number of wins if each flip
  won with its break-even chance (price + fee per contract), computed exactly over the flips (Poisson-binomial),
  one-sided, at most 0.025 (statistics review: with rare large losses and many small wins, a run without a loss makes
  the day-level t and bootstrap look strong even with no edge, so they cannot carry the verdict alone); and a one-sided t on the day values with p <= 0.025 (df = days - 1, PLAN7's t_upper); the 95%
  interval of PLAN7's moving-block bootstrap of the mean day value (block 3 market days, 50,000 draws, seed 33) above
  zero; and the mean day value without the best day above zero.
- Reported beside it, descriptive only: losses against the number the break-even prices imply, flips, wins, win rate against the average price, total, by price band (75-84c,
  85-97c, 98-99c), and how many flips were also arm C bets (85-97c, within C's 5 a night): the overlap shows how much of
  F is the favorites rule already used with real money. F is also a strict subset of PLAN25 arm B on the same days, so
  their results are not independent. This is a further test of the same favorite-bias idea as PLAN25
  C, PLAN30 and PLAN31, each at its own 2.5%; one pass among them is weaker evidence than it looks.
- **What it can detect (power, honest):** about 90 flips are expected over 100 market days; at those prices a pass needs
  essentially no losses. A true loss rate of 2% against a 5% break-even passes only about 16% of the time (0.98^90), and
  the futility look stops a real 3-point edge about a third of the time (two losses in 40 flips turn the mean negative).
  Only a large edge can pass; "no edge shown" will most likely mean "too few losses to tell".
- A pass earns at most a forward test of a real-money rule, written separately, and the user's typed go-ahead.

## 5. Freezing
This text and research/plan33.py are frozen by SHA-256 in CHANGELOG.md after the statistics and code reviews; the
identity record (hashes of this file, plan33.py, plan25.py, plan7.py, and the source of core.fee only; any edit to one of
them, even one made for another plan, stops the looks until the user approves an amendment in research/results/plan33_amendments.json) is
stored once by hand at the deploy with `plan33.py freeze`, before 2026-12-25 00:50 UTC, copied off the folder and never
re-created after; nothing else creates it, and until it exists the looks wait.
