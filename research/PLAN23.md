# PLAN23: limit-order copies of the paper rain bets (forward paper test)

Written 2026-12-02, before any of its order books, trades or fills were sampled. Revised the same day after its
statistics review (section 9), still before any data. Final re-check 2026-12-02: two definitions completed (the maker
fee in M; the candle fallback's fields and a 30-minute age limit). Frozen 2026-12-02; SHA-256 in CHANGELOG.md; changes
only by an amendment the user approves. Research and
paper only. Not financial advice.

## 0. The question and the honest prior
- live.py copies each new v3 rain paper bet by paying the ask, immediate-or-cancel, plus Kalshi's taker fee. Weather
  series are fee type "quadratic", so a resting (maker) order pays no fee. Question: would posting the same bets as
  resting limit orders, cancelled at the market day's start, have done better after realistic fills?
- Known before this plan (counts and records already in CLAUDE.md, no new outcome data read): the trial copy of the
  paper bot on GitHub (trial/paper.db) opened 45 v3 rain bets on 21 of the 30 scan nights Nov 3 - Dec 2 (about 1.5 a
  night). The PC's paper record to Nov 6 was -$6.91 on $15.98 staked (6 of 29 won). Every taker test so far lost about
  the fee (PLAN2-4, PLAN16-18).
- A limit order saves the half-spread and the fee (a few cents a contract). Against that, it tends to fill when the
  price moves against it (adverse selection) and to miss when the bet would have won.
- If the bets themselves lose, a limit order that rarely fills "beats" the taker copy just by not betting. Section 5
  separates that from a genuine price gain; only the second is limit-order evidence.
- **Expected result, said plainly in advance:** NOT TESTABLE is the most likely outcome under settled scoring, and the
  likely wording of any result is: "Too few or too noisy to tell; this says nothing about whether limit orders help or
  hurt. Fill rate X%, filled orders' later price move Y." No result of this plan is written as "no edge exists".

## 1. How this differs from the shadow maker ledger (shadow.py, section 5a)
The shadow ledger is optimistic and answers a different question:
- It makes its own decisions on its own hypothetical $25 (own cash, cap and stop), so its bets differ from the paper
  bot's.
- It counts a 1c-better order filled when a minute candle merely touches the price, ignores queue size and assumes
  full size fills.
- It is never paired with a taker copy.
PLAN23 takes the paper bot's own bets one by one and prices each as a maker order and as live.py's taker copy, from
the same order-book snapshot. It judges fills from the queue ahead and the traded volume, so it is not a duplicate.
The shadow ledger is unchanged and keeps running.

## 2. Bets, dates and data (Kalshi public GETs only; no new source)
- **Bets:** every v3 KXRAIN paper trade in trial/paper.db (opened read-only), with its ticker, side, paper price,
  count n and open time.
  - These are the paper rule applied to GitHub's own quotes, not the exact bets live.py copies on the PC (the PC's
    paper.db never leaves the PC).
  - The rule's cap and cash are those of the trial ledger. This plan ignores any cap or cash of its own, and live.py's
    cap and cash.
- **Live-matched subgroup (pre-registered):** the bets left after live.py's no-rain filter (a NO bet is removed when
  v3's own forecast for that market, from the trial's decision row or obs, is at or above live.SKIP_NO_FROM; unreadable
  means removed, as in live.py). It is the subset that matches live.py's copies (AGREE_6H is off). Reported beside the
  primary with the same statistics; it cannot pass on its own.
- **Market days:** 2026-12-08 to 2027-02-05 (60 market days; the date in the ticker). Bets on other days are not read.
- **Runner:** research/plan23.py on GitHub (cloud/workflows/plan23.yml).
  - It reads the bets and calls only Kalshi's public market-data GETs, with User-Agent tradebot-paper-research/1.0.
  - It writes only research/data/plan23/. It never imports live.py, never calls an order endpoint and never writes
    paper.db, live.db or trial/paper.db.
  - It never changes v3, shadow.py or any frozen plan's files. It stops on a KILL file in the repository.
- **Order time t0:** the first order-book read (GET /markets/{ticker}/orderbook) for a new bet. The job runs right
  after the trial scan's commit and every 15 minutes from 01:00 to 04:45 UTC. A bet first read more than 30 minutes
  after its paper open time, or after its market day began, is left out ("late").
- **Later book samples:** every 30 minutes from t0 to the cancel time (close_time - 24h). There is also one sample at
  the cancel time and one 60 minutes after it.
- **Trades and candles:** Kalshi's public trades for the ticker from t0 to the cancel time (GET /markets/trades, all
  pages), and one-minute candles from t0 - 1 minute to the cancel time + 60 minutes. Both are read once the cancel time
  has passed by 70 minutes. A failed read is retried on later runs and never treated as "no trades".
- **Fee type:** each KXRAIN series' fee_type is read from /series at t0. If a series stops being "quadratic", the maker
  leg pays fees.py's maker estimate (flagged as unverified).

## 3. The two copies of each bet (fixed now)
From the book at t0. For a side, B is its best bid and A its ask (YES: A = 1 - best NO bid; NO: A = 1 - best YES bid).
- **Taker copy (as live.py places it):**
  - Skipped if A is above the paper price or the side has no ask.
  - Otherwise buy up to n contracts by walking the opposite side's levels up to the paper price. It is
    immediate-or-cancel, so what is not there is not bought.
  - Fee = round-up(0.07 x C x P x (1-P)) per price level (core.fee).
- **Maker copy:** one resting buy of n contracts on the same side, cancelled at the cancel time.
  - If A - B >= 2c: price B + 1c (a new best bid; queue ahead 0).
  - If A - B = 1c: price B (joins the best bid; queue ahead = the size resting at B at t0).
  - If the side has no bid, or the price would be 0c or at least the paper price: no maker order (filled 0).
- **Maker-only bucket (pre-named):** bets whose taker copy was skipped because A was above the paper price. The live
  copy would not have bet, so these bets are left out of the primary and reported on their own (count, fill rate,
  mark-to-market and settled results).
- No other pricing rule is scored. Neither copy is ever re-priced.

## 4. Queue-aware fills (fixed now)
- **Queue ahead (Q):** the contracts resting at our price on our side at t0, which by price-time priority trade before
  us. Q is 0 when we improve by 1c, and orders arriving later at our price queue behind us.
- **Fills (research/plan19.py's rule):**
  - A YES bid at b fills from trades whose taker sold YES (taker_side "no"). The NO side is the same with NO prices.
  - Trades at a YES price below b fill us in full up to their size. Trades at exactly b fill us only once their
    cumulative size since t0 passes Q.
  - Trades are taken in time order from t0 to the cancel time; fills are capped at n (partial fills allowed).
- **Assumptions of this rule:**
  - Conservative: cancellations ahead of us are not credited, so Q shrinks only through trades.
  - Optimistic:
    1. Our order sits in the book from t0 (no placement delay).
    2. A print below b is assumed to have passed through our level, filling us before the rest of the trade.
    3. Our resting size changes no one else's behaviour (nobody steps ahead of it, and no taker is put off by it).
    4. The trades our fill absorbs are not taken away from anything else we count.
    5. The public feed's taker side, price and size are taken as exact, and no hidden or undisplayed size ranks ahead
       of us.
- **Exploratory only (cannot pass):**
  - optimistic queue: after each book sample, Q is cut to the size then visible at our price;
  - pessimistic: only trades strictly through b count;
  - delayed fill: only trades at least 1 minute after t0 count;
  - the shadow ledger's touch rule on the same bets.

## 5. Measure and score (once)
- **Counted bets:** eligible bets (sections 2-3, excluding the maker-only bucket) with every needed read.
- **Unfilled orders:** an unfilled maker order has M = 0. A bet with neither copy filled has D = 0 and still counts.
- **Primary, mark-to-market D:** every contract either copy holds is valued at the side's mid at the cancel time.
  The mid comes from the book sample at the cancel time, else mid = (close yes_bid + close yes_ask) / 2 of the last
  minute candle ending at or before it, used only if that candle ends within 30 minutes of the cancel time (for a NO
  side, 1 minus that). The fallback is the mid 60 minutes after the cancel time, from the same sources under the same
  30-minute rule; else the bet has "no mid" (missing, counted in the 10% rule).
  - M = maker contracts x (mid - price) - maker fee (0 while the series is fee type "quadratic"; the same for settled M).
  - T = taker contracts x (mid - price paid) - fee.
  - D = (M - T) / n, per contract of the paper count, so every bet weighs the same.
- **Secondary, settled D:** the same with the payout (strategy.payout: yes, no, scalar; a void returns the cost and
  the taker keeps -fee) in place of the mid. Co-reported, cannot pass.
- **Decomposition** (exact, both measures):
  - A, the price saved on contracts both copies bought (taker cost and fee minus maker cost; never negative);
  - B, the part on contracts only one copy bought (mostly maker orders that did not fill, where B is minus the
    taker's result).
- **Pass statistic:** only the mean of the mark-to-market D, with its standard error clustered by market day (cities
  on one night share weather), t with (days - 1) degrees of freedom, one-sided 2.5%. A bootstrap of 3-day blocks of
  consecutive market days (10,000 draws, seed fixed in the code) is reported beside it as secondary and cannot pass or
  fail anything.
- **Limit-order evidence (defined now):** all of:
  1. the mark-to-market primary passes;
  2. its B is not larger than A, since a pass from betting less (B > A) is evidence about the bets, not about limit
     orders (reported to the user; any change to which bets are copied needs its own plan);
  3. the floor holds.
  Only limit-order evidence earns section 7's proposal.
- **Floor:** at least 60 counted bets, at least 30 with a maker fill, on at least 15 market days.
- **Missing data:** if more than 10% of eligible bets are left out for data reasons (late, failed or empty reads, no
  mid), the verdict is NOT TESTABLE.
- **Score date:** once, from 2027-02-12 00:00 La Paz, when every counted bet's market has a result. Backstop
  2027-02-19 00:00 La Paz: bets still without a result are left out of the settled secondary only, and counted.
- **Verdicts:** limit-order evidence; "better only by betting less"; NOT TESTABLE (floor or missing data); otherwise
  "too few or too noisy to tell" (section 0's wording, with the fill rate and later price move filled in).
- **Also reported (exploratory; none can pass):**
  - the fill rate (all, improved, joined) and the share of contracts filled;
  - **adverse selection:** the taker result per contract on bets whose maker order filled vs did not (day-clustered
    difference), and the mid 5 and 60 minutes after each first fill, in the filled side's favour;
  - the live-matched subgroup and the maker-only bucket;
  - section 4's exploratory fill rules;
  - left-out bets by reason;
  - an illustration at $25 (bets a night x mean D x a typical count).
- **No interim figures:** before the score only counts (bets, orders, fills, missed reads); no P&L, D or fill-quality
  number.

## 6. Power (stated before the data)
At 1.5 bets a night (range 1-3), 60 market days give about 90 counted bets (60-180). Assume a 40% maker fill rate and
a day-clustering inflation of about 1.3.
- **Mark-to-market (primary):**
  - When both copies fill, D is the price saved, about 2-6c.
  - When the maker misses, D is minus the taker's mark-to-market result: the overnight mid move from t0 to the
    cancel time, minus half the spread and the fee.
  - Assumption (not measured here; this plan reads no outcome data): that move has a standard deviation of about 10c a
    contract. Then D's standard deviation is about 8c and its standard error about 1c, so the smallest difference the
    test reliably sees (one-sided 2.5%, 80% power) is about 3c a contract.
  - If the true spread is 20c, that becomes about 6c. A gain of 2-6c is therefore at or beyond the edge of what the
    primary can see.
  - Measured before the freeze (2026-12-02, from trial/paper.db's shadow_moves, prices only, no outcome read): over
    1,465 v3 rain markets scanned since 2026-11-03, the mid moved from the scan to the day start with a standard
    deviation of 5.0c (mean absolute move 2.0c). That is all markets, not only bet ones (bets are where the forecast
    disagrees with the price, so their moves may be larger); the 10c assumption above is therefore kept as the
    conservative figure, and about 3c a contract stays the stated detectable difference.
- **Settled (secondary):** a missed bet's D has a spread of about 0.45 a contract, so D's standard deviation is about
  0.35, its standard error about 4c, and the smallest visible difference about 12c, far above any plausible price gain.
- Read plainly: NOT TESTABLE or "too few or too noisy to tell" is the likely result. The useful output is the fill
  rate and whether the filled orders are the losers.

## 7. What a pass earns (and what it does not)
At most a proposal for a new live.py path. It would need:
- Its own reviewed limits: resting orders go against live.py's current immediate-or-cancel design, and live.py counts
  resting buy orders toward its cap (at_risk), so a resting order holds cap room until it fills or is cancelled.
- A reliable cancel at the day start.
- Every lock, filter and the kill switch kept unchanged, within the real-money cap, which is being lowered to $10.
- An independent code review and the user's explicit, typed go-ahead (CLAUDE.md sections 3, 3a and 5b).
It never counts toward the gate and changes nothing in v3, shadow.py or live.py by itself. A fail is not re-run with
another price rule (section 11a); a new rule needs a new plan.

## 8. Freeze
Frozen after its statistics review; its SHA-256 goes into CHANGELOG.md. research/plan23.py is written after the freeze
(reusing plan19.py's fills() and adverse() where they match this text), code-reviewed and frozen before the first
order time (2026-12-08 00:50 UTC). Where code and text differ, the text wins, by an amendment before any number is
computed.

## 9. Review (2026-12-02)
Independent statistics review (agents/statistician.md) of the first draft, before any data. Each finding, and what
changed:
1. **Settled D is too noisy as the primary.** The primary is now mark-to-market D at the cancel time's mid (fallback:
   60 minutes later), with the taker fee subtracted. Settled D and the decomposition are co-reported. Power is
   recomputed with a stated 10c (and 20c) assumption (sections 5-6).
2. **"Limit-order evidence" was not defined in advance.** It is now: the primary passes, B is not larger than A, and
   the floor holds. A pass from betting less earns no proposal. A pre-named maker-only bucket (taker skipped) is
   kept out of the primary (sections 3, 5).
3. **Two pass statistics.** The day-clustered t is the only pass statistic. The bootstrap uses 3-day blocks and is
   secondary (section 5).
4. **The bet list's link to live.py was unclear.** It is stated as the paper rule on GitHub's own quotes, cap and cash
   ignored. The no-rain-filtered subgroup (live.SKIP_NO_FROM) is pre-registered as the live-matched one (section 2).
5. **Queue rule's optimistic assumptions not listed.** They are listed beside the cancellation note. A 1-minute
   delayed-fill check is added, exploratory (section 4).
6. **Zero cases.** Kept explicitly: D = 0 when neither copy fills; maker 0 for unfilled orders (section 5).
7. **Missing data and unresolved results.** More than 10% of eligible bets left out for data reasons reads NOT
   TESTABLE; a 2027-02-19 backstop is added (section 5).
8. **Likely outcome not stated plainly.** "Too noisy to tell" (NOT TESTABLE under settled scoring) is said in advance to be the most likely
   (sections 0, 6).
9. **Wording of the likely result.** The reviewer's wording is used, with the fill rate and later price move, and
   "no edge exists" is never written (sections 0, 5).
10. **Live constraints missing from the payoff.** Section 7 notes the conflict with immediate-or-cancel, that resting
    buys count toward the cap, the need for its own reviewed limits, and the real-money cap being lowered to $10.
