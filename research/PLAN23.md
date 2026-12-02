# PLAN23: limit-order copies of the paper rain bets (forward paper test)

Written 2026-12-02, before any of its order books, trades or fills were sampled. Draft for its statistics review
(agents/statistician.md); frozen only after that review. Research and paper only. Not financial advice.

## 0. The question and the honest prior
- live.py copies each new v3 rain paper bet by paying the ask, immediate-or-cancel, plus Kalshi's taker fee. Weather
  series are fee type "quadratic", so a resting (maker) order pays no fee. Question: would posting the same bets as
  resting limit orders, cancelled at the market day's start, have done better after realistic fills?
- Known before this plan (counts and records already in CLAUDE.md, no new outcome data read): the trial copy of the
  paper bot on GitHub (trial/paper.db) opened 45 v3 rain bets on 21 of the 30 scan nights Nov 3 - Dec 2 (about 1.5 a
  night). The PC's paper record to Nov 6 was -$6.91 on $15.98 staked (6 of 29 won). Every taker test so far lost about
  the fee (PLAN2-4, PLAN16-18).
- Two forces pull against each other. A limit order saves the half-spread and the fee (a few cents a contract), but it
  tends to fill when the price moves against it (adverse selection) and misses when the bet would have won.
- If the bets themselves lose, a limit order that rarely fills "beats" the taker copy just by not betting. Section 5
  separates that from a genuine price gain; only the second can earn a limit-order proposal.
- **Expected result: no edge shown, or too few fills to tell.** At this size even a real gain is cents a night.

## 1. How this differs from the shadow maker ledger (shadow.py, section 5a)
The shadow ledger is optimistic and answers a different question. It makes its own decisions on its own hypothetical
$25 (own cash, cap and stop, so its bets differ from the paper bot's). It counts a 1c-better order filled when a minute
candle merely touches the price, ignores queue size, assumes full size fills and is never paired with a taker copy.
PLAN23 takes the paper bot's own bets one by one, prices each as a maker order and as live.py's taker copy from the
same order-book snapshot, and judges fills from the queue ahead and the traded volume. It is not a duplicate.
The shadow ledger is unchanged and keeps running.

## 2. Bets, dates and data (Kalshi public GETs only; no new source)
- **Bets:** every v3 KXRAIN paper trade in trial/paper.db, the trial copy (same code and scan window as the PC, opened
  read-only). It is the paper bot's rule on GitHub's own quotes, not the exact bets live.py copies on the PC (the PC's
  paper.db never leaves the PC). Each bet has ticker, side, paper price, count n and open time.
- **Market days:** 2026-12-08 to 2027-02-05 (60 market days; the date in the ticker). Bets on other days are not read.
- **Runner:** research/plan23.py on GitHub (cloud/workflows/plan23.yml). It reads the bets, calls only Kalshi's public
  market-data GETs with User-Agent tradebot-paper-research/1.0, and writes only research/data/plan23/. It never
  imports live.py, never calls an order endpoint, never writes paper.db, live.db or trial/paper.db, and never changes
  v3, shadow.py or any frozen plan's files. It stops on a KILL file in the repository.
- **Order time t0:** the first order-book read (GET /markets/{ticker}/orderbook) for a new bet. The job runs right
  after the trial scan's commit and every 15 minutes from 01:00 to 04:45 UTC. A bet first read more than 30 minutes
  after its paper open time, or after its market day began, is left out ("late") and counted.
- **Later book samples:** every 30 minutes from t0 until the cancel time (close_time - 24h), for the exploratory
  queue checks of section 4.
- **Trades:** Kalshi's public trades for the ticker from t0 to the cancel time (GET /markets/trades, all pages), read
  once the cancel time has passed by 10 minutes. Minute candles from t0 - 1 minute to cancel + 60 minutes (adverse
  selection only). A failed read is retried on the next run, never treated as "no trades".
- **Fee type:** each KXRAIN series' fee_type is read from /series at t0. If a series stops being "quadratic", the maker
  leg pays fees.py's maker estimate (flagged as unverified).

## 3. The two copies of each bet (fixed now)
From the book at t0. For a side, its best bid B and its ask A (YES: A = 1 - best NO bid; NO: A = 1 - best YES bid).
- **Taker copy (as live.py places it):** skipped if A is above the paper price or the side has no ask. Otherwise buy
  up to n contracts by walking the opposite side's levels up to the paper price (immediate-or-cancel: what is not there
  is not bought). Fee = Kalshi's taker formula round-up(0.07 x C x P x (1-P)) per price level (core.fee).
- **Maker copy:** one resting buy of n contracts on the same side, cancelled at the cancel time.
  - If A - B >= 2c: price B + 1c (a new best bid; queue ahead 0).
  - If A - B = 1c: price B (joins the best bid; queue ahead = the size resting at B at t0).
  - If the side has no bid, or the price would be 0c or at least the paper price: no maker order (filled 0, counted).
- No other pricing rule is scored. Neither copy is ever re-priced.

## 4. Queue-aware fills (fixed now)
- **Queue ahead (Q):** the contracts resting at our price on our side at t0, which by price-time priority trade before
  us. It is 0 when we improve by 1c. Orders that arrive later at our price queue behind us. Cancellations ahead of us
  are not credited (conservative: Q shrinks only through trades).
- **Fills (research/plan19.py's rule):** a YES bid at b fills from trades whose taker sold YES (taker_side "no").
  Trades at a YES price below b fill us in full up to their size, since they had to pass our level first. Trades at
  exactly b fill us only once their cumulative size since t0 passes Q. The NO side is the same with NO prices.
  Trades are taken in time order from t0 to the cancel time, and fills are capped at n (partial fills allowed).
- **Exploratory only (cannot pass):**
  - optimistic queue: after each book sample, Q is cut to the size then visible at our price (an upper bound on
    cancellations ahead of us);
  - pessimistic: only trades strictly through b count;
  - the shadow ledger's touch rule on the same bets.

## 5. Measure and score (once)
- **Per bet:** M = maker filled contracts x (payout - price), fee 0. T = taker contracts x (payout - price paid) - fee.
  Payouts follow strategy.payout (yes, no, scalar; a void returns the cost and the taker keeps -fee). Unit:
  **D = (M - T) / n**, per contract of the paper count, so every bet weighs the same; a bet with neither copy
  filled has D = 0 and still counts.
- **Primary statistic:** the mean of D over counted bets; standard error clustered by market day (cities on one night
  share weather), t with (days - 1) degrees of freedom.
- **Decomposition** (exact, reported with the verdict):
  - A, the price saved on contracts both copies bought (taker cost and fee minus maker cost; never negative);
  - B, the outcome part on contracts only one copy bought (mostly maker orders that did not fill, where B is minus the
    taker's result).
- **Score date:** once, from 2027-02-12 00:00 La Paz. A bet whose market has no result by then is left out and counted.
- **PASS** only if all hold:
  1. the day-clustered t is above the one-sided 2.5% line;
  2. the 2.5th percentile of a weekly block bootstrap (blocks of 7 consecutive market days, 10,000 draws, seed fixed
     in the code) is above 0;
  3. the floor: at least 60 counted bets, at least 30 with a maker fill, on at least 15 market days.
- If condition 3 fails: **NOT TESTABLE**. If 1-2 fail: **NO EDGE SHOWN** (the test could not tell, not "no edge").
- **Reading a pass:** if B is positive and larger than A, the verdict reads "better only by betting less". That is
  evidence about the bets, not about limit orders, so it earns no limit-order proposal; it goes to the user, and any
  change to which bets are copied needs its own plan.
- **Also reported (exploratory; none can pass):**
  - fill rate (all, improved, joined) and the share of contracts filled;
  - **adverse selection:** taker result per contract on bets whose maker order filled vs did not (day-clustered
    difference), and the mid 5 and 60 minutes after each first fill, in the filled side's favour;
  - section 4's optimistic and pessimistic queues;
  - late and skipped bets by reason;
  - an illustration at $25 (bets a night x mean D x a typical count).
- **No interim figures:** before the score only counts (bets, orders, fills, missed reads); no P&L, D or fill-quality
  number.

## 6. Power (stated before the data)
At 1.5 bets a night (range 1-3), 60 market days give about 90 counted bets (60-180). When both copies fill, D is the
price saved, about 2-6c. When the maker misses, D is minus the taker result, with a spread of about 0.45 a contract.
With a 40% fill rate D's standard deviation is about 0.35, and with a day-clustering inflation of about 1.3 the
standard error is about 4c.
The smallest difference the test reliably sees (2.5% one-sided, 80% power) is then about 12c a contract, far above
the 2-6c a genuine price gain could give. Read plainly: the money verdict will almost surely be "no edge shown" or
"not testable". The useful output is the fill rate and whether the filled orders are the losers.

## 7. What a pass earns (and what it does not)
At most a proposal for a new live.py path: resting buy orders on the copied bets, cancelled at the day start, with
every lock, limit, filter, cap and the kill switch unchanged. It needs an independent code review and the user's
explicit, typed go-ahead (CLAUDE.md sections 3, 3a and 5b). It never counts toward the gate and changes nothing in v3,
shadow.py or live.py by itself. A fail is not re-run with another price rule (section 11a); a new rule needs a new plan.

## 8. Freeze
Frozen after its statistics review; its SHA-256 goes into CHANGELOG.md. research/plan23.py is written after the freeze
(reusing plan19.py's fills() and adverse() where they match this text), code-reviewed and frozen before the first
order time (2026-12-08 00:50 UTC). Where code and text differ, the text wins, by an amendment before any number is
computed.
