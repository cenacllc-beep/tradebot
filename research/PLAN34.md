# PLAN34: Seattle, bet the opposite of the favorite (one week, paper)

Written 2026-12-31 before any result it counts (the Dec 31 evening scan may already hold Jan 1 quotes: prices, not results), at the user's request: "For Seattle no more real money bets but test my
theory for a week and provide an update in a week. Then we can calibrate." His theory: Seattle rain markets go against
the bot's picks, so betting the opposite side would win. Real money stopped buying Seattle the same day
(live.FAV_SKIP_CITIES). Research and paper only: never part of the gate, never connected to live.py, no orders, no
network, read-only on paper.db.

## 1. What is counted
- Market days 2027-01-01 to 2027-01-07, Seattle rain markets (KXRAIN-*-SEA) only.
- The same quote real money uses: the first valid evening-scan quote before the market's day (PLAN25's first_rows).
- A "favorite" is the one side asking 85-97c (exactly one side; none, or both, means no bet that night).
- The opposite bet buys the other side at its own ask from that quote (for a YES favorite, NO at 1 - bid; for a NO
  favorite, YES at the ask), so the spread is paid, as it would be for real.
- Every Seattle favorite counts, whatever real money would have done: real money also has a 5-a-night cap, cheapest-
  first order and order-time spread/drift checks, which are not applied here.
- Stake: a fixed $5.00 a bet for comparison, in whole contracts including Kalshi's fee (core.fee, whole-cent round-up,
  slightly conservative). The favorite is scored the same way next to it.
- Result: Kalshi's yes/no from paper.db (market_results, else the v3 obs row). A void or scalar result is left out and
  listed; a market not yet settled is listed as pending, outside the totals.

## 2. What is reported (once every counted market has a result, expected Jan 8 or 9)
For both sides: bets, wins, money staked, profit, and each night's line (price, side, result). Descriptive only.

## 3. How to read it (fixed now)
One week gives at most 7 Seattle markets and usually 3-5 favorites. That is far too few to show an edge either way, and
the payoffs are lopsided: at about 10c, $5 buys 35-45 contracts, so one opposite win shows about +$30-40 for the week,
while a favorite win pays $0.15-0.75. With 4 bets priced near 8%, at least one opposite win happens about 1 week in 4
by chance alone, even if Kalshi's prices are exactly right. So a winning week does not support the theory, and a losing
week does not refute it. The opposite also pays the same 1-2c spread on a ~10c price (about 10% of the stake, against
about 1% on the favorite), so it starts at a cost disadvantage. The report says what happened and does not call the
theory proven or disproven.

Before the week (paper.db, the first evening-scan quote before each market's day, market days Oct 24-Dec 30, 2026, the
same favorite rule; an ad-hoc query on 2026-12-31): 22 Seattle favorites, 20 won; the opposite would have won 2 and lost
money. Real money in Seattle, a different set of bets: 4 copies of the bot's own forecast bets (Nov 19-Dec 4), 0 won,
-$1.45; 3 favorites (Dec 22-30), 2 won, -$3.79 (the Dec 30 loss was $4.39). Turning real money back on for Seattle, or betting the opposite with real money, stays the user's own decision.
Extending the test is allowed only as written before more data is scored.

## 4. Files
research/plan34.py (`report`), tests/test_plan34.py; result in research/results/plan34_report.json/.md.
