# PLAN28: ECMWF's open ensemble and AI forecasts on Kalshi's rain markets, follow and fade (forward test)

Written 2026-12-09, about 12:00 La Paz, after the user's "Let's test all available tools/skills until we get accuracy in
our predictions ... identify patterns where we have to go against the predictions" and his approval of ECMWF's open data
(CLAUDE.md section 3, 2026-12-09 09:20), before any ECMWF forecast was collected; revised the same day after its statistics review (section 8). Research and paper only: never part of
the gate, never connected to live.py, never writes paper.db or live.db, never calls an order endpoint. Not financial
advice.

## 0. The question and the honest prior
- Do ECMWF's open forecasts, the IFS ensemble (50 members, tested) and the AIFS AI model (accuracy only), say whether it will rain at a Kalshi
  city tomorrow better than Kalshi's evening price, and does following them or betting against them make money?
- The bot's own NWS-based forecast lost to the market (the gate, Nov 11). ECMWF's ensemble is among the best
  medium-range forecasts in the world, but it is free and public, and its 0.25-degree grid (about 25 km) smooths out the
  local showers that decide many of these markets. **Expected result: no edge shown**; the ensemble may be about as
  accurate as the price but not better, and betting against it pays the fee and spread twice.
- PROBE27 (2026-12-09, CHANGELOG) found that ECMWF's open-data site keeps about 4 days of runs (Dec 6-9 at the time),
  that IFS ensemble tp exists for the control and 50 members, that AIFS single exists, and that the AIFS ensemble was not
  at the path tried (404). So this cannot be a past-data test: forecasts are collected from now on and scored once.
- **Expected failure mode:** raw member shares are uncalibrated (grid-box drizzle, and many 0/50 or 50/50 shares), so
  the rules will see many false "long shots" and "favorites"; the matched-price placebo is the guard against that.

## 1. Data
- **Stations and markets:** v3's rain stations (weather.RAIN: 35 stations with coordinates) and their KXRAIN markets, one
  market per station and market day (if Kalshi listed several, the first by ticker: a fixed rule, never volume), day = close_time - 24 h to
  close_time, as PLAN11 sections 2-3. Kalshi's rules: total precipitation (melted snow counts) strictly above 0 inches,
  trace counted as 0 (The Weather Company).
- **ECMWF open data (data.ecmwf.int, CC BY 4.0, read-only):** the **12z** run of the day before each market day:
  - **IFS ensemble** (`ifs/0p25/enfo`, type `ef`): total precipitation `tp` (metres, accumulated from the run's start)
    of the 50 perturbed members (the open-data ensemble files carry no control tp: seen 2026-12-09 on the first
    collector run, before any market price was read);
  - **AIFS single** (`aifs-single/0p25/oper`, type `fc`): its deterministic `tp`.
  Values are taken, per station, at the nearest of the four grid points around it whose land-sea mask (`lsm` of the same
  run, fraction of land) is at least 0.5; if none of the four is land, or the run has no `lsm` field, the nearest point,
  with the station listed. The point used is fixed from the first collected run and recorded. Each file's Last-Modified
  time is stored. Values are stored per run, station and step; nothing else is kept. Collected by a GitHub runner once a day; a run missed for up to 3 days is fetched late from
  the site's 4-day store, later than that it is lost and counted.
- **Prices and results (read after each market day, from Kalshi's public API):** the market's one-minute candles and its
  result.

## 2. The forecast (fixed now)
- **Steps:** for a market day [D0, D1] (UTC), the accumulated tp is interpolated linearly in time between the run's
  available steps on either side of D0 and of D1; precipitation = tp(D1) - tp(D0), clipped at 0.
- **Rain in a member:** precipitation at least 0.254 mm (0.01 inch).
- **IFS ensemble chance:** p_ens = members with rain / members available (50 when complete; a run with fewer than 40
  members for a station gives no forecast, counted).
- **AIFS single:** a single forecast, not a chance, so it is **not traded**: only its accuracy is reported (rain or not
  against the result; hit rate, and the Peirce skill score against the market mid read as rain when at or above 0.5).

## 3. Decision, rules and price (fixed now)
- **Decision time:** 00:50 UTC on the evening before the market day (the paper bot's scan), using the 12z run of the day
  before (published about 18-21 UTC); the 18z run is never used. A run whose files' Last-Modified time is after 00:50 UTC
  on the decision date is not used for that market day (counted). A market whose day starts before 01:00 UTC on that date
  is not used.
- **Price:** Kalshi's yes bid and ask at the close of the one-minute candle ending at 00:51 UTC (one minute of delay;
  if that candle is missing, the latest candle ending in 00:46-00:51, never later); 0 < bid < ask < 1 required, else no
  trade (counted).
- **Edge and signal (as PLAN27):** a side's edge is the tool's chance for it minus its ask; the follow side has the larger
  edge; a signal needs that edge at least the fee per contract at that ask plus 2 cents.
- **Rules (IFS ensemble only):** F (follow: buy the follow side), A (against: buy the other side), AL (against only when
  the follow side asks under 25c). One contract; fee = round up(0.07 x P x (1 - P)) to the cent; profit per contract = (1 if the
  side won else 0) - P - fee; held to settlement.

## 4. Period and single score
- **Market days:** the 60 market days starting with the first one whose decision time (00:50 UTC) comes after the freeze
  commit (CHANGELOG.md records both). Scored once, at the first run 8 or more days after the last of them when every
  included market has a yes/no result, and 15 days after it at the latest, leaving out and listing the rest. No interim
  figures: only completeness counts (runs collected, stations, members) are committed before the score.
- **Tests:** the IFS ensemble's 3 rules, Holm at a family-wise 2.5%. Each: mean profit per contract, standard error
  clustered by market day, t with days - 1 degrees of freedom, one-sided p; it passes only if, at its Holm level, the t
  test, a bootstrap of 2-day blocks of consecutive market days (50,000 draws, seed 28; the ceil(a x 50,000)-th smallest
  mean), PLAN20's Poisson-binomial bound (necessary only), the mean with the best day left out above zero, and PLAN27's
  matched-price placebo (same 5-cent band; from the same day, else the days one either side, else any day; 20,000 draws,
  seed 128; the pool sizes reported) all clear it. Floors: 150 trades on 25 market days, else "not testable" (p = 1, ranked last, still counted).
- **Accuracy (reported, not a verdict):** each tool's Brier score minus the market mid's at the decision, averaged per
  market day, with a clustered 95% interval; calibration of p_ens by tenth.

## 4a. Favorites and ECMWF (added 2026-12-24 with the scorer, before any counted price or result was read; descriptive)
At the user's request ("pair with this strategy for a better winning edge"): among the counted markets where exactly
one side asks 85-97c at the decision (the favorites rule the real money uses, without its nightly cap), report bets,
losses, average price and profit per contract, split by whether the ensemble's chance for the favorite's side is below
50% ("ECMWF disagrees") or not, and likewise by AIFS's rain/no-rain call. A lead only: favorites lose rarely, so one
winter holds few losses, and any filter built on it needs its own pre-registered forward test before it touches money.

## 4b. Dates and how it is scored (fixed with the scorer)
Counted market days: 2026-12-25 (the first decided at 00:50 UTC after the freeze commit of this text and plan28.py)
to 2027-02-22 (60 days). Scored by `plan28.py score` on GitHub's runner from 2027-03-02 when every included market has a
yes/no result, and on 2027-03-09 at the latest with what there is; stored once in research/results/plan28_result.json and
.md. Markets come from Kalshi's public API (settled and historical KXRAIN listings; the station named in each market's
rules mapped to v3's rain table, PLAN11's reader and West Palm Beach alias); the price from Kalshi's one-minute candles.
The scorer reuses frozen helpers: PLAN11 (Kalshi client, station reader), PLAN20 (day-clustered standard error,
Poisson-binomial bound), PLAN7 (Student-t tail and quantile).
A market still unsettled, or settled scalar or void, holds the score until 2027-03-09 and is then left out and listed
(markets still open or closed are listed too, so none goes missing). A run whose publish time (Last-Modified) is missing
or unreadable is not used (counted), as is a market whose candles cannot be read after the client's retries (listed).
The first ticker per station and day is the market; its exclusions apply to it (a later ticker never replaces it).
AIFS is scored for accuracy by hit rate and Peirce skill score only (section 2); the Brier comparison is the ensemble's.
The result stores the SHA-256 of this text and plan28.py, to check against the freeze.

## 5. What a result can lead to
- **Pass:** a forward paper test with these exact rules, then, only after that passes, a new reviewed live.py path and the
  user's typed go-ahead.
- **No edge shown:** stop (CLAUDE.md section 11a).

## 6. Power (stated before the data)
About 35 stations x 60 days = 2,100 markets. If a rule trades in a fifth of them (about 420 trades), a contract near 50c
has an SD of about 0.5, so the standard error is about 2.5c before day clustering (cities share weather, so more):
Holm's first step (t about 2.4 with 3 tests) needs about 7c a contract. This is one winter: "no edge shown" rules out
only large edges, not small ones.

## 7. Freeze
This text and research/plan28.py (collector and scorer) are frozen by SHA-256 in CHANGELOG.md (2026-12-24, before
Dec 25 00:50 UTC); the counted market days
start after the freeze (section 4). The collector may start earlier, once reviewed: forecasts for days before the
counted period are stored and never scored.

## 8. Statistics review (2026-12-09, before any forecast was collected)
One blocker fixed: the counted period starts after the freeze of the text and the code. Also: AIFS single is accuracy
only (no arbitrary mapping); accumulations interpolated to the exact day; files published after the decision are not
used and the 18z run never is; PROBE27's ECMWF findings recorded; land grid points by the land-sea mask; markets chosen
by a fixed ticker rule; the placebo's fallback order and pool sizes; the expected failure mode and the limits of power
stated.
