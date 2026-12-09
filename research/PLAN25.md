# PLAN25: flip the bot's cheap bets, or buy the strong favorites (forward paper test, $1 bets)

Written 2026-12-08, about 22:00 La Paz, revised the same evening after its independent statistics review (section 10), at the user's request ("Let's fully implement my strategy and your
recommendations, and monitor the outcome"), before any market day it counts. Research and paper only: never part of the
gate, never connected to live.py, never writes paper.db or live.db, never calls an order endpoint. A pass earns at most a
proposal for a new, reviewed live.py path that the user switches on himself with a typed go-ahead (CLAUDE.md section 5b).
Not financial advice.

## 0. The question and the honest prior
- **B (the user's strategy).** When the paper bot's v3 rain bet costs under 25c, buy the other side instead; otherwise
  keep the bot's bet. About $1 a bet.
- **C (the strong-favorite rule).** In every rain market the evening scan quotes, buy the side whose ask is 85c to 97c,
  one contract, at most 5 a night.
- **A (the bot as it is, $1 a bet)** is the reference, reported only.
- Both B and C were chosen **after** looking at the same bets (section 2), so their past profits are inflated by that
  choice. Expected result: **no edge shown** for B (its day-to-day swings are large for its average: section 9), and
  at best a small edge for C (a known long-shot bias, mostly eaten by Kalshi's fee).

## 1. Where the idea comes from (honest record)
On 2026-12-08 the user saw the paper bot losing and asked to bet the opposite of its low-probability picks. Over the
100 settled v3 rain paper bets of Oct 25 - Dec 7 (prices from the decision ledger, Kalshi's taker fee by core.fee), at
about $1 a bet: A -$22.81; B +$3.85 (won 72 of 100); skipping the bot's bets under 25c +$2.20. Over all 815 rain
markets quoted in that time, buying the favorite gave, per $1 contract after fees: 60-75c -6.1c, 75-95c -0.8c,
80-97c +1.2c, 85-97c +2.7c, 90-98c +1.9c (five ranges were looked at; 85-97c was the best and is the one tested here).
For B, the bot's bets were split by price (under 10c, 10-25c, 25-50c, 50c and up) before the 25c line was chosen; only
the 25c line was computed as a rule (flip, and skip). C's 5-a-night cap was set before its capped result was computed,
and no other cap was tried. With the cap: +$0.105 a market day (SD $0.43, t 1.57 over 42 days); B: +$0.092 a day
(SD $0.99, t 0.60). The bot bet on 40 of the 44 past market days (91%).

## 2. Data (read-only, the PC's paper.db, as the bot already logs it)
- **Decisions:** rows of the `decisions` table with strategy_id `forecast_alpha.rain.v3`, a `KXRAIN` ticker, written by
  an evening scan (scans.kind = 'scan'), at a time before the market's day began (ts < day_start_ts), with a valid quote:
  0 < bid < ask < 1 (bid and ask are the YES leg). The YES ask is `ask`; the NO ask is 1 - `bid`. Only the first such row
  per ticker counts, in the order (ts, rowid), whatever its reason; a later row for the same ticker is ignored.
- **Only markets the bot forecasts:** the ticker must have a v3 `obs` row. The bot records results only for those, so
  markets it could not forecast (reason MODEL_UNAVAILABLE) are never in any arm (about 10% of past markets).
- **Result:** `market_results.result` for the ticker, else the result on its v3 `obs` row. Only `yes` and `no` count. A market that settles `scalar` or
  `void`, or has no result 7 days after its market day, is left out of every arm and listed.
- **Market days:** the date in the ticker, from **2026-12-10** (first scanned on the evening of Dec 9, after this plan
  and its code are frozen) on.

## 3. The arms (fixed now)
Every bet buys k = floor($1.00 / price) whole contracts (at least 1; a price of 0 or 1 is never bought) at the side's
ask at the decision, and pays the fee core.fee(price, k). Profit = k x (1 if that side won, else 0) - k x price - fee.
- **A:** every row whose reason is `TRADE`: the row's side at its ask.
- **B:** every row whose reason is `TRADE`: if the row side's ask is under 0.25, the other side at its ask; else the row's
  side at its ask.
- **C:** every row (any reason) where exactly one side's ask is from 0.85 to 0.97 inclusive: that side, 1 contract (a
  market where both sides qualify, possible only with a spread of 70c or more, is skipped). At most 5 per evening (the La
  Paz date of the row's time minus 12 hours, so a retried scan adds none), taken in order of (market day, ticker). The
  result therefore applies to this capped subset, which leans toward cities early in the alphabet.
- A market day's value for an arm is the sum of its bets' profits whose ticker carries that day (0 when the arm made no
  bet that day). A day counts when at least one row of section 2 with a counted result carries it.

## 4. The statistic
For each of B and C: the mean of its day values over the counted market days, its standard error (sample SD / sqrt(days)),
t = mean / SE, one-sided, df = days - 1. Holm over B and C at a family-wise 2.5%: the smaller p is judged at 1.25%, the
other, only if the first passes, at 2.5% (Student-t p from PLAN7's pinned t_upper). An arm stopped at the futility look
takes p = 1, so the other arm is still judged at 1.25%. Reported next to it, never a verdict:
the 95% block-bootstrap interval of the mean (PLAN7's pinned boot_means and boot_interval: 3-day blocks, 10,000 draws,
seed 23), the win rate, the total, the worst fall from a running high, and the same numbers for A and for B - A; the
3-day block-bootstrap standard error next to the t test's (the report says so in words when it is more than 20% larger:
weather systems last several days); the markets left out per arm; and each arm's total with Kalshi's finer fee rounding
(rounded up to 0.01c instead of the whole cent; descriptive only). Paper fills ignore order-book depth.

## 5. The looks (each stored once, copied off the folder, never recomputed)
- **Futility look at 40 counted market days:** an arm whose mean day value is at or below zero stops: "no edge shown",
  final. No arm can pass here.
- **Final look at 100 counted market days** (about mid-March 2027; backstop: market days after 2027-05-31 never count, and
  from 2027-06-08 the final look runs with what there is). Verdict per arm still running:
  - "edge shown on new markets" when its Holm test passes and at least 60 days had a bet for that arm;
  - "no edge shown" otherwise.
- A look runs once every market day it needs has a result or is past the 7-day mark.

## 6. Monitoring (descriptive only)
After each settle the running numbers of every arm are printed (`PLAN25:` line in logs\tasks.log) and written to
research/results/plan25_status.json: market days counted, bets, won, total, mean per day. They change no rule, no look and
no verdict, and nothing is stopped or switched early because of them. (The user asked to monitor the outcome, so the
running totals are shown, unlike PLAN19.)

## 7. What a result can lead to
- **Edge shown (B or C):** a proposal for a new live.py path for that arm, code-reviewed, that the user switches on
  himself with a typed go-ahead, starting at the current $10 cap. Never automatic.
- **No edge shown:** that arm stops. It is not re-run with another price line (CLAUDE.md section 11a).

## 8. Frozen
This text, research/plan25.py and PLAN7's reused functions are recorded by SHA-256 in
research/results/plan25_identity.json before 2026-12-10 00:50 UTC (the first counted scan) and in CHANGELOG.md; a later
difference stops the looks until the user approves an amendment in research/results/plan25_amendments.json.

## 9. Power (approximate, from the 42 past days of section 1, which overstate the effects)
With Holm (the first arm needs t of about 2.28 at 100 days), the futility look and the 60-day rule: if the past means
held, C has about even odds at best (about 0.56) and B about 0.09; at half the past effects, about 0.14 for C and under
0.05 for B. The futility look stops a true C effect about 6% of the time (22% at half the effect) and B about 28%. B
would need about 460 market days for a fair chance. "No edge shown" for B will most likely mean "too noisy to tell", and
the report will say so in those words.

## 10. Statistics review (2026-12-08, before any counted day)
An independent review (agents/statistician.md) found no blocker. Applied: Holm-adjusted power figures (section 9); a
stopped arm takes p = 1; the full list of variants looked at (section 1); the first row defined by (ts, rowid); C's cap
ordered by market day then ticker; the bootstrap standard error, the left-out counts per arm and the finer-rounding
total reported. After the code review (same evening): C's cap counted per evening rather than per scan, and a market with
both sides in range skipped; the bootstrap computed only with at least 3 days. B's bet days: the bot bet on 91% of past market days, so the 60-day rule is reachable at 100 days.
Kept, by the user's request: running totals shown while the test runs (section 6).
