# PLAN32: the same bets on both venues: Kalshi's daily-high favorites mirrored on Polymarket (paper, matched pairs)

Written 2026-12-23 (La Paz evening), before any matched pair existed, at the user's request ("Let's bet and compare the
same bets we are placing on kalshi (same value) to determine if its best to bet on PM... Not only more bets but same
bets also to compare intelligently"). Research and paper only: never part of the gate, never connected to live.py,
never writes paper.db or live.db, never calls an order endpoint; no Polymarket account or key. Not financial advice.
Runs beside PLAN31 (Polymarket's own favorites), which is unchanged.

## 1. Question and scope
**For the very same bet, which venue is cheaper after fees, and how do the same bets end up?**
- Real-money bets (PLAN25 arm C) are Kalshi **rain** markets. Polymarket has no daily rain markets (only monthly
  precipitation totals), so they cannot be mirrored; that is reported, not worked around.
- PLAN30's Kalshi temperature bets are all open-ended tail brackets (the bot evaluates only those), which never line up
  with Polymarket's tails. So the Kalshi side here is **every 2-degree daily-high bracket the evening scan quotes** in
  the seven cities with a daily-high market on both venues, under the same 85-97c favorites rule the real money uses.
- **Cities and stations (checked 2026-12-23 from both venues' market rules):** same station on both: Miami (Kalshi
  CLIMIA / Polymarket KMIA), Denver (CLIDEN / KDEN), Los Angeles (CLILAX / KLAX), Seattle (CLISEA / KSEA), Houston
  (CLIHOU / KHOU). Different stations: New York (Central Park / LaGuardia) and Chicago (Midway / O'Hare): those two are
  different questions and stay descriptive. Even at one station the measures differ slightly (Kalshi: the official daily
  maximum via The Weather Company; Polymarket: the highest hourly METAR temperature remark), so a pair can end
  differently.
- **Same bet** = same city, same date, same bracket (Kalshi `-B<x>.5` = x to x+1 F, as its floor and cap strikes
  show; Polymarket "x°F to x+1°F"), same side. The two venues do not always cut brackets at the same numbers; brackets
  without an identical twin are unmatched and counted.

## 2. Data (GETs only; User-Agent tradebot-paper-research/1.0; no new domain)
- **Polymarket snapshot:** run.bat's evening scan runs `plan32.py snap` after `backup.py postscan` (so it can never hold
  up the scan, live.py or shadow.py), with a 90-second limit; it asks gamma for the seven cities' events of the next three
  dates by slug (two tries each), paging through the weather and temperature tags only if none came back. It records every bracket's best bid, best ask, fee settings
  and liquidity for the seven cities' open daily-high events whose local day has not begun. Raw rows:
  research/data/plan32/quotes_<UTC date>.jsonl, append-only, copied off the folder and restored from the copy if lost.
- **Kalshi quote:** per 2-degree bracket of the seven cities, the first valid evening-scan quote (bid > 0, bid < ask < 1)
  before its day began, from paper.db (read-only). Market days 2026-12-25 to 2027-05-31.
- **Pair:** the first valid Polymarket quote of the identical bracket taken from the Kalshi quote's time to 90 minutes
  after it, and before the city's local midnight.
- **Results:** Kalshi from its public market data (GET /markets/<ticker>); Polymarket from gamma after the event closes.
  "yes"/"no" count; anything else, or none 7 days after the date, leaves the pair out and listed.

## 3. Which pairs (three selections, fixed now)
- **N (neutral, primary):** the average of the two venues' YES mids puts one side at 85-97c; that side.
  Picking on one venue's price alone keeps the brackets where that venue's quote happened to be low, so it flatters
  that venue (regression to the mean, statistics review); the average does not favour either.
- **K (Kalshi-picked, the user's literal "same bets"):** exactly one side asks 85-97c on Kalshi; that side.
- **P (Polymarket-picked):** exactly one side asks 85-97c on Polymarket; that side.
K and P lean opposite ways; their gap shows the size of that selection effect. YES costs the best ask, NO 1 - best bid.

## 4. Same value: 5 contracts on each venue
Polymarket's minimum order is 5 shares, so each leg is 5 contracts. Cost per contract c = price + fee/5:
- Kalshi fee on 5 contracts: core.fee(p, 5) (rounded up to the cent, as the bot's ledger does); also the unrounded
  0.07 x 5 x p(1-p), since Kalshi rounds finer than the cent.
- Polymarket fee on 5 shares: 0.05 x 5 x p(1-p) (the docs' Weather coefficient, cautious), rounded up to 0.0001; also
  with the market's own settings r x 5 x (p(1-p))^e.
- **Saving** of a pair = Kalshi c - Polymarket c, in cents per contract (positive: Polymarket cheaper), split into its
  price part (ask difference) and fee part. Polymarket's fee structure alone is expected to favour it by a few tenths of
  a cent; the price part is the venue difference proper.
- Return per dollar = 1/c - 1 if the side wins, -1 if it loses.

## 5. The one-week price reading (market days 2026-12-25 to 2026-12-31), judged once
Taken at the first settle run after 2026-12-31 (it needs no results); stored once in research/results/plan32_week.json
and .md. **Primary: selection N, the five same-station cities, cautious Polymarket fee.**
- "Polymarket was cheaper for the same bets" if, **with both Kalshi fee versions**, the mean saving per pair is above
  +0.5c, the day mean saving is positive on at least 5 market days and negative on at most 1 (at least 5 days with a
  pair needed);
- "Kalshi was cheaper for the same bets" if, with both versions, it is below -0.5c, negative on at least 5 days and
  positive on at most 1;
- otherwise "No clear price difference for the same bets".
This is a one-week description, not a test; a day-level 95% interval of the mean saving is printed beside it.
Descriptive beside it: the same for K and P, by the bracket's place against the event's most likely bracket (below,
at, above; from the same scan's Kalshi mids), for New York and Chicago, by city and side; price and fee parts; the
saving at the markets' own Polymarket fee; pairs under 15 minutes apart; match rate (Kalshi favorites with a buyable
Polymarket twin) by city, side and price band; Polymarket spread and liquidity.

## 6. The one-week results (descriptive), stored once
When every N, K and P pair of the week has both results, or on 2027-01-07: research/results/plan32_week_results.json
and .md: wins on each venue, pairs that ended differently (by same-station and different-station cities), total and
mean return per dollar on each venue for N, K and P. Seven days cannot show which venue makes money: a loss costs a
whole stake on both.

## 7. The paired forward look, judged once
At 60 counted market days with an N pair in the same-station cities (a day counts once every such pair has both
results, or 7 days after it), or with what there is on 2027-06-08: day value = mean over the day's pairs of
(Polymarket return per dollar - Kalshi return per dollar), cautious fees, rounded Kalshi fee. "Polymarket did better
on the same bets" only if the two-sided t on the day values has p <= 0.05, the 95% interval of PLAN7's moving-block
bootstrap (block 3 market days, 50,000 draws, seed 32) is above zero, and at least 100 pairs; "Kalshi did better" if
both are below zero with at least 100 pairs; otherwise "no clear difference". Pairs that ended differently drive this
number; their count is reported apart from the price effect.

## 8. Known limits
Even at one station the venues measure differently (Kalshi's official daily maximum; Polymarket's highest hourly
reading, never above it), so for one bracket they price slightly different events and part of a price gap can be the
measure, not the venue (the below/at/above split shows it: a saving that changes sign across the most likely bracket
points to the measure). The neutral pick still slightly favours the venue with noisier or staler quotes, because the
85-97c band sits next to the many brackets above 97c; the K/P gap shows how large selection effects are.
Polymarket's quote is taken minutes after Kalshi's; gamma's best bid and ask can lag the book; the size available at the
best ask is unknown on both venues; only 2-degree brackets with an identical twin in seven cities pair, so most bets do
not; all real-money rain bets have no pair; a Kalshi bracket first quoted two evenings ahead (before a snapshot existed)
goes unmatched (named in the report).

## 9. Freezing
This text and research/plan32.py are frozen by SHA-256 in CHANGELOG.md after the statistics and code reviews; the
identity record (hashes of this file, plan32.py, plan31.py, plan7.py, core.py; any edit to one of them, even a routine or
approved change made for another plan, stops PLAN32's readings until the user approves an amendment) is stored once by
hand at the deploy with `plan32.py freeze` (nothing else creates it; until it exists the readings wait), before 2026-12-25 00:50 UTC, copied
off the folder and never re-created after (research/results/plan32_amendments.json for amendments).
