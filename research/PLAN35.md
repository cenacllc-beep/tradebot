# PLAN35: buy the favorites 1-2c cheaper with a resting order (paper)

Written 2026-12-31 at the user's "Implement all your recommendations above", before any result it counts (the Dec 31
evening scan may already hold Jan 1 quotes: prices, not results or fills). Research and paper only: never part of the
gate, never connected to live.py, never places, changes or cancels an order, never writes paper.db or live.db. It reads
Kalshi's public minute candlesticks (the same API domain and call shadow.py already uses) after each market's day has
begun, and stores what it found in research/results/.

## 1. Question
Real money buys each 85-97c rain favorite by paying the ask, immediate-or-cancel. Would a resting buy order 1c or 2c
below the ask, cancelled when the market's day begins, earn more per market day after the bets it misses?
Expected result: no gain shown (a resting order fills most often when the price is falling, which is when the
favorite is more likely to lose).

What it can detect: with about 5 favorites a market day, whether it can pass depends mostly on the fill rate. If nearly
every order fills, the daily difference is close to a steady +1-2c a favorite and passes easily; with fills near 60%,
the smallest gain it could reliably find (about 2.5c a favorite) is more than M1 can earn at all (about 2c). So a pass
mainly reflects the fill rate, and "no gain shown" may mean "could not tell".

## 2. Markets and quote
- Every Kalshi rain market (KXRAIN) with a v3 obs row, market days 2027-01-01 to 2027-05-31.
- The quote: PLAN25's first_rows (the first valid evening-scan quote before the market's day).
- A favorite: exactly one side asking 85-97c at that quote (as real money). Seattle and real money's evening cap of 5
  are NOT applied: every favorite counts, so the test measures the order type, not the selection.

## 3. Arms (one contract each)
- T (what real money does): buy at the ask at the scan time; always filled; Kalshi's taker fee (core.fee).
- M1: a resting bid at the ask minus 1c; M2: at the ask minus 2c. No fee (Kalshi charges makers only on listed markets;
  weather markets are not listed: CLAUDE.md section 5a).
- Our side's prices: for a YES favorite, its bid and ask are the quote's; for a NO favorite, NO bid = 1 - YES ask and
  NO ask = 1 - YES bid.
- An M order is "first in line" when its price is above our side's best bid at the scan, else it only joins or sits
  behind the queue.
- Filled: shadow.fill_time on Kalshi's minute candles from the scan time to the market's day start (a whole minute
  after the order, with a trade or an offer reaching our price when first in line, strictly through it otherwise).
  Like shadow.py's ledger it assumes the whole contract fills and ignores queue size: optimistic on fills.
- Strict fill (reported next to it, decides nothing): only a trade (a candle's trade price, not the offer) strictly
  through our price counts. A pass that exists only under the optimistic rule is shown as such.
- An M order that never fills earns 0 that market.

## 4. Score
- Per market: profit of the arm (win: 1 - price, minus fee for T; loss: -price, minus fee for T; unfilled M: 0).
- Per market day: d_M = sum over that day's favorites of (M profit - T profit), for M1 and M2.
- Counted market days: a market day counts once every favorite of that day has its fill recorded and a final result
  (yes, no, void or scalar), or once the day is more than 7 days old; then its favorites with a fill line and a yes/no
  result count. A void or scalar market is left out; a market whose candles cannot be read is retried for 7 days after
  its market day, then left out.
- One look, when 60 market days are counted (about early March), or on 2027-06-08 with what there is.
- Pass for an arm: the mean daily d is above zero by a one-sided Student-t test on the daily values at p <= the Holm
  line for 2 arms at family-wise 0.025, AND the 95% moving-block bootstrap interval of the mean (block 5 market days,
  50,000 draws, seed 35) is above zero, AND the arm's own total profit is above zero.
- Also reported, descriptive (counts and percentages): fill rates, first in line vs joined; win rate of filled vs
  unfilled favorites (adverse selection); T's own total; the mean daily gain under the strict fill rule; and the mean
  daily gain with T's fee unrounded (0.07 x p x (1-p) a contract, as real money's multi-contract orders roughly pay:
  core.fee rounds one contract up to 1c, which favours the M arms).

## 5. What a pass means
It covers one-contract resting orders only: real money's orders are up to 50 contracts, where queue position and partial
fills matter much more. At most a forward test of resting orders with real money's exact rule, which needs the user's go-ahead and a reviewed
live.py change (live.py's orders never rest today, by the user's rule). No pass: real money keeps paying the ask.

## 6. Files and freeze
research/plan35.py (`auto` in the settle job: records fills for markets whose day has begun, and takes the look when
due; `status`; `freeze`), tests/test_plan35.py. Results: research/results/plan35_fills.jsonl (one line per market,
appended once), plan35_status.json, plan35_result.json/.md. The SHA-256 of this file and plan35.py go in CHANGELOG.md;
`freeze` stores them with the hashes of plan25.py, plan7.py and shadow.py, and the look refuses to run if any differs
or is missing, unless the user approved that file's new hash in plan35_amendments.json. The identity record, the fills
file and the result are also copied off the folder (Documents\tradebot_backups\plan35). A market whose candles come back
empty stays pending like a failed read.
