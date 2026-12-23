# PLAN31: strong favorites on Polymarket's daily temperature markets (paper, forward), and a one-week comparison with Kalshi

Written 2026-12-23, before any Polymarket favorites result was computed, at the user's request ("Fully implement
polymarket for paper trading so we can decide in 1 week if its better to open an account"). Research and paper only:
never part of the gate, never connected to live.py, never writes paper.db or live.db, never calls an order endpoint,
no account, no key. Not financial advice.

## 1. Question and why
Kalshi's favorites (85-97c) have won almost every time since the strategy switch (interim, no verdict). Polymarket lists
about 74 daily temperature events a day (highest and lowest temperature, 51 cities worldwide, about 11 one-degree
brackets each), its own market settings show a taker fee coefficient of 0.01 (Kalshi: 0.07), and its busiest weather
markets trade more. **Do strong favorites on Polymarket's daily temperature markets beat their price after fees, and do
they do better than our Kalshi favorites over the same days?** A new venue for the same idea, so a new test.

Expected result: no edge shown. Prices of the same kind of question differed by 0.3-2 points between the two venues in
our October comparison; a favorite at 92c must still win about 92% of the time to break even.

## 2. Data (read-only; gamma-api.polymarket.com, already approved for research; User-Agent tradebot-paper-research/1.0)
- **Markets:** open events whose slug is `highest-temperature-in-<city>-on-<month>-<day>-<year>` or
  `lowest-temperature-in-...`, for the 51 cities in plan31.TZ (each with its time zone). An event of another city is
  skipped and counted, never added later without an amendment. Each bracket is one yes/no market.
- **Day start** of an event = the earlier of local midnight (city time zone) and UTC midnight of its date, because the
  rules settle on the station's reports "on that date" and do not always say which clock.
- **Quotes:** the hourly job (`run hourly`, Task Scheduler, minute 20) records every bracket's best bid and best ask from
  the gamma API, with its fee settings and liquidity, for events whose window is open: from 6 hours to 1 hour before
  the day start. Raw rows go to data/plan31/quotes_<UTC date>.jsonl, append-only, copied off the folder.
- **First quote:** per bracket, the first valid quote (best bid > 0, bid < ask < 1) inside the window. A bracket counts
  only if its window opened after the identity record was stored (section 7), so nothing seen before the freeze counts.
- **Results:** from the gamma API after the event closes: outcomePrices ["1","0"] = yes, ["0","1"] = no; anything else
  (or no result 7 days after the date) is left out and listed. Stored once per bracket in
  research/results/plan31/results.json (append-only, copied off the folder).

## 3. The bet (arm P)
- A bracket qualifies when exactly one side asks 85-97c: YES at the best ask, or NO at 1 - the best bid. Both sides
  qualifying is skipped. Every qualifying bracket is bet; no nightly cap.
- One share at that ask. Fee per share = r x (p x (1 - p))^e with the market's own fee settings (rate r, exponent e),
  rounded up to 0.0001; zero only when the market says fees are off and its rate is 0; a missing rate uses r = 0.05,
  a missing exponent e = 1.
  Profit = 1 - price - fee if it wins, -price - fee if it loses. Also reported: profit with the docs' Weather
  coefficient (r = 0.05, e = 1) for every bet, as a cautious check.
- **Day value** = mean profit per share of that market day's bets (one date, all cities; days without a bet skipped).

## 4. The one-week comparison (the user's decision point), judged once
- **Days:** market days 2026-12-25 to 2026-12-31. Taken once every counted bracket of those days (and every Kalshi bet
  below) has a result, or on 2027-01-07 with what there is; stored once in research/results/plan31_week.json and .md.
- **Kalshi side, same market days, read-only from paper.db with the frozen plan code:** PLAN30's temperature favorites
  (arm T, every qualifying bracket) and PLAN25's arm C (rain favorites, at most 5 an evening), at Kalshi's fee.
- **Reading, fixed now:** "Polymarket's favorites made money this week at both fees and offered enough bets" only if
  both hold: (1) Polymarket's total profit is above zero both at the markets' own fee and at r = 0.05; (2) it offered
  at least 5 qualifying bets per market day on average. Otherwise "... did not make money this week at both fees with
  enough bets". When more than 2% of bets have no clean result, the reading says so (results near a bracket edge are
  where favorites lose, so left-out bets are listed with side and price).
- **Not part of the reading (statistics review):** the per-bet comparison with Kalshi. Kalshi's week holds few bets, so
  its mean mostly says whether it had a loss; it is reported, like for like against PLAN30's temperature favorites
  (T), as "not comparable" when Kalshi has none. Also descriptive: bets, wins, win rate against the average price,
  losses against the number the prices imply (the sum of 1 - price), totals and mean per bet for each venue and arm, by
  price band (85-89c, 90-93c, 94-97c), by side (YES/NO), for bets with a spread of 4c or less, by city, bets per day,
  the share of bets whose market liquidity is under 5 shares' cost, and the median liquidity. No t test or bootstrap on
  seven days.
- **What it can and cannot say:** seven days cannot show an edge (a single loss costs 85-97c and wipes out 10-30 wins;
  one week usually holds a handful of losses at most, so either venue can look perfect or bad by chance). It answers
  practical questions: how many favorites Polymarket offers, at what prices and fees, and whether they lost money in a
  week Kalshi's did not. Opening an account is the user's own decision; any real money there would need a new reviewed
  order path (live.py places orders on Kalshi only), his explicit typed go-ahead, and his country's eligibility.
  Polymarket's minimum order is 5 shares (about $4.25-$4.85 a bet at these prices), and the paper test assumes a fill at
  the best ask, ignoring the size available there. Polymarket US, the US-regulated venue, has its own fee schedule,
  which may be higher than polymarket.com's.

## 5. The forward test, judged once (as PLAN30)
- **Counted days:** market days from 2026-12-25 to 2027-05-31; a day counts once all its counted brackets have a
  result, or 7 days after it.
- **Futility look at 40 counted market days:** mean day value at or below zero: stop, "no edge shown".
- **Final look at 100 counted market days** (or with what there is on 2027-06-08): "edge shown" only if all hold:
  at least 60 market days with a bet and at least 200 bets; one-sided t on the day values with p <= 0.025; the 95%
  interval of PLAN7's moving-block bootstrap of the mean day value (block 3 market days, 50,000 draws, seed 31) above
  zero; and the mean day value without the best day above zero.
- A pass earns at most a forward paper test of a real-money rule, written separately. Results are not pooled with
  PLAN25 or PLAN30; bands and cities stay descriptive. This is the third test of the favorite-bias idea at 2.5% each,
  so one pass among three is weaker evidence than it looks. With hundreds of bets a day, the 200-bet minimum is easy;
  60 bet days is the binding one.

## 6. Known limits
The gamma API's best bid and ask can lag the order book by seconds to minutes; the size at the best ask is unknown
(liquidity is reported); brackets on one date are correlated (the same city's brackets settle together); results
on Polymarket are proposed and can be disputed (a disputed result counts as given once resolved); the hourly job needs
the PC online (a missed hour leaves four more chances inside the window). Quote files lost here are restored from the
off-folder copy; the week is never stored with a week day missing before 2027-01-07. A failed results read stops that
run (the rest waits for the next); brackets more than 14 days old are no longer asked about.

## 7. Freezing (statistics and code reviews 2026-12-23, fresh agents; findings and fixes in CHANGELOG.md)
This text, research/plan31.py and its constants are frozen by SHA-256 in CHANGELOG.md after the statistics and code
reviews and before the identity record is stored; the identity record (hashes of this file, plan31.py, plan25.py,
plan30.py, plan7.py, core.py) is stored once before 2026-12-24 05:00 UTC (when the first Dec 25 window opens, Wellington), by the first hourly
run after the deploy, copied off the folder and never re-created
after; a later first store, or any code difference, stops the looks until the user approves an amendment
(research/results/plan31_amendments.json).
