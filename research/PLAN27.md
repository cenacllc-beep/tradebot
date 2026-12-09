# PLAN27: AI price forecasters (TimesFM, Chronos-2, Kronos) on the 15-minute Bitcoin and Ether markets, follow and fade

Written 2026-12-09, about 10:30 La Paz, after the user's "Let's test all available tools/skills until we get accuracy in
our predictions ... ensure we're use them correctly and to identify patterns where we have to go against the
predictions" and his approval of the forecasters (CLAUDE.md section 3, 2026-12-09 09:20), before any forecast was made
on market data; revised the same morning after its statistics review (section 9), still before any forecast. Research
and paper only: never part of the gate, never connected to live.py, never writes paper.db or
live.db, never calls an order endpoint. Not financial advice.

## 0. The question and the honest prior
- Do open AI forecasters, used as their documentation says, forecast where Bitcoin and Ether will be at the end of a
  Kalshi 15-minute window better than Kalshi's price, and does a rule that **follows** them or **bets against** them
  make money after fees?
- PLAN15-18 found no edge on these markets with a random walk, a learned model, chart rules, volatility models and
  shift detectors (CHANGELOG). Kalshi's 15-minute prices track the spot price closely. These forecasters are trained on
  many series, not on these markets, and are known to forecast short horizons of liquid prices about as well as "no
  change". **Expected result: no edge shown**, for following and for betting against alike (betting against a
  near-useless signal pays the fee and spread twice over).
- Data already seen: these windows were read by PLAN15-18, which reported win rates and profits by rule, minute and
  price band on them (PLAN16-18 result tables); the long-shot pattern itself is known from PLAN20 and the weather bets.
  The forecasters are not fitted on these windows and every rule below is fixed now. Because a "bet against" rule can
  profit from a market-wide favorite/long-shot pattern with no skill at all, every test must also beat random picks at
  the same prices (section 4). If A or AL passes, the most likely cause is a tool whose spread is miscalibrated, not a
  pattern worth betting on.

## 1. Data
- **Windows:** KXBTC15M and KXETH15M windows closing 2026-09-01 to 2026-10-31 UTC, exactly as PLAN15's find-period day
  files hold them (research/results/plan15/days/: reference price S0 from the market record, result, Kalshi one-minute
  yes bid and ask closes per minute, fee multiplier). All 11,568 windows are "greater_or_equal" with S0 from the
  reference field (counted 2026-12-09 from the metadata, no prices read).
- **Context prices:** Coinbase Exchange's public one-minute candles (api.exchange.coinbase.com, approved 2026-11-12/13),
  BTC-USD and ETH-USD, 2026-08-31 00:00 to 2026-10-31 23:59 UTC, downloaded once on GitHub's runner and stored. A
  candle is labelled by the minute it ENDS (PLAN15 section 3).
- **Spot stand-in check (PLAN15):** if Coinbase's "close at minute 15 >= S0" agrees with Kalshi's result in fewer than
  97% of an asset's windows, that asset's tests read "not testable".

## 2. The forecast (fixed now; each tool as its documentation says)
At decision minute **k = 5** of each window (the candle ending 5 minutes after the window opens), the context is the
512 one-minute closes ending there (fewer at the start of the period: windows without 512 are left out and counted).
The horizon is h = 10 minutes (to the window's end). Each tool gives p = P(close at minute 15 >= S0):
- **TimesFM 2.5** (google/timesfm-2.5-200m-pytorch, timesfm 3.0.2): ForecastConfig(max_context=512, max_horizon=128,
  normalize_inputs=True, use_continuous_quantile_head=True, fix_quantile_crossing=True); the 0.1-0.9 quantiles at step
  10.
- **Chronos-2** (amazon/chronos-2, chronos-forecasting 2.3.2): predict_quantiles at levels 0.01, 0.05, 0.1, ..., 0.9,
  0.95, 0.99 at step 10.
- For both, p is read off the quantiles by linear interpolation of the quantile function. When S0 lies outside the
  outermost quantiles (TimesFM 0.1-0.9, Chronos-2 0.01-0.99), the tool cannot say how far into the tail it is: that
  window gives **no signal** and is counted per tool (its accuracy is still reported with p clipped to the end level).
- **Kronos-small** (NeoQuasar/Kronos-small with Kronos-Tokenizer-base, code at commit 67b630e6): KronosPredictor on the
  512 one-minute open/high/low/close/volume candles, pred_len 10, T 1.0, top_p 0.9, sample_count 10 (the documented
  averaging of sampled paths; the random seed is fixed per window from its ticker, so a rerun gives the same p). Its
  forecast close m (the close at step 10 of the averaged path) is turned into p with PLAN15's random-walk spread:
  p = Phi( ln(m / S0) / (sigma x sqrt(h - 0.5)) ), sigma = the SD of one-minute log returns over the 60 minutes before
  the window opened. (Kronos's averaged path gives a centre, not a spread.)
- Model files are pinned to the revisions PROBE27 recorded (CHANGELOG 2026-12-09), the packages to PROBE27's pip freeze.
- **Gaps:** a window whose 512-minute context has any missing Coinbase minute is left out (no carrying forward) and
  counted. **Incomplete runs:** a tool that has not forecast every window by the score leaves its 6 tests "not
  testable"; they are never scored on part of the data.

## 3. The rules (fixed now; one contract per signal)
At minute k the side asks are a_yes = Kalshi's yes ask and a_no = 1 - yes bid (candle k). The edge of a side is the
tool's chance for that side minus its ask; the **follow side** is the side with the larger edge. A **signal** is a
window where that edge is at least the fee per contract at that ask plus 2 cents.
- **F (follow):** buy the follow side.
- **A (against):** buy the other side.
- **AL (against the long shot):** only signals whose follow side asks under 25c: buy the other side (the pattern of the
  weather test).
- **Fill (PLAN15):** at the chosen side's ask at the close of minute k + 1 (one minute of delay); no trade, counted, when
  that candle is missing, its ask is $1.00 or it does not show 0 < bid < ask.
- **Fee:** round up(multiplier x 0.07 x P x (1 - P)) to the cent, the multiplier from the day file.
- Profit per contract = (1 if the side won else 0) - P - fee.

## 4. The statistic (once)
3 tools x 3 rules x 2 assets = **18 tests, one family**. For each: the mean profit per contract over its trades, its
standard error clustered by UTC day, t with days - 1 degrees of freedom, one-sided p. Holm over the 18 at a family-wise
2.5%. A test passes only if all of these hold at its Holm level: the t test; a bootstrap of 2-day blocks of consecutive
UTC days (overlapping moving blocks, not circular; 50,000 draws, seed 27), its quantile above zero; PLAN20's exact Poisson-binomial bound with
each trade's break-even chance (P + fee; necessary only, since it treats trades as independent within a day); the mean
above zero with the best day left out; and **the matched-price placebo:** each trade is replaced by a random window-side
of the same 5-cent price band (at minute k + 1, same day when that day has one, else any day), 20,000 draws, seed 127;
p = (j + 1) / (N + 1), j = the draws whose mean is at least the test's; it must be at most the Holm level (the tool's picks
must beat random picks at the same prices). The bootstrap uses 50,000 draws and its quantile at level a is the
ceil(a x 50,000)-th smallest mean. Floors: 200 trades on 20 days, else "not testable"; an untestable test takes p = 1,
so it ranks last and still counts in Holm's 18 (conservative).
Reported, never a verdict: each tool's Brier score and log loss against Kalshi's mid at minute k over every window
(a day-mean difference with a clustered 95% interval: does the tool predict better than the price?), calibration by
decile, signals and trades per rule, each test's 95% interval for its mean (so "no edge shown" says what size of edge it
rules out), the windows with S0 outside the quantiles, and two reference rows: PLAN15's random walk, and the rule-only
baseline "buy the side asking over 75c at minute k + 1, no tool".

## 5. What a result can lead to
- **Pass:** a forward paper test of that tool and rule on new windows, written and frozen first. Real money only after
  that passes, through a new reviewed live.py path and the user's typed go-ahead.
- **No edge shown:** stop. Not re-run with other minutes, margins or settings (CLAUDE.md section 11a).

## 6. Power (stated before the data)
About 5,800 windows per asset. At prices near 50c a contract's profit has an SD of about 0.5 dollars. If a rule trades
in a quarter of windows (about 1,450 trades on 61 days), its standard error is about 1.5c, so Holm's first step (t
about 3.1) needs an edge of about 6c a contract and the last step (2.5%) about 4c. Edges below about 4-6c a contract
will read "no edge shown". This ignores the correlation of windows within a day, which lowers power further. AL trades
only when the follow side asks under 25c, perhaps a few hundred times per tool and asset, so it needs a far larger
edge (about 10c a contract) to pass.

## 7. Compute (from PROBE27)
TimesFM about 0.2 s and Chronos-2 about 0.06 s per forecast on the runner's CPU; Kronos about 2.5 s per sampled path
(20 paths in 50 s), so up to about 25 s per window with 10 averaged paths: Kronos runs in saved chunks over several
5-hour runs. Forecasts are stored once per window and tool before any result is read for scoring.

## 8. Freeze
This text and research/plan27.py are frozen by SHA-256 in CHANGELOG.md before the first forecast; where they differ,
the text wins by an amendment recorded before any number.

## 9. Statistics review (2026-12-09 morning, before any forecast)
Two blockers fixed: no signal when S0 is outside the tool's outermost quantiles (clipped tails made false edges); a
matched-price placebo every test must beat (a "bet against" rule could otherwise pass on the market-wide long-shot
pattern alone), with the already-seen tables disclosed. Also: Kronos's seed fixed per window; gaps and incomplete runs
defined; the bootstrap at 50,000 draws; the 95% intervals, AL's expected size and the rule-only baseline reported.
