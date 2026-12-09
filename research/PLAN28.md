# PLAN28: ECMWF's open ensemble and AI forecasts on Kalshi's rain markets, follow and fade (forward test)

Written 2026-12-09, about 12:00 La Paz, after the user's "Let's test all available tools/skills until we get accuracy in
our predictions ... identify patterns where we have to go against the predictions" and his approval of ECMWF's open data
(CLAUDE.md section 3, 2026-12-09 09:20), before any ECMWF forecast was collected. Research and paper only: never part of
the gate, never connected to live.py, never writes paper.db or live.db, never calls an order endpoint. Not financial
advice.

## 0. The question and the honest prior
- Do ECMWF's open forecasts, the IFS ensemble (50 members) and the AIFS AI model, say whether it will rain at a Kalshi
  city tomorrow better than Kalshi's evening price, and does following them or betting against them make money?
- The bot's own NWS-based forecast lost to the market (the gate, Nov 11). ECMWF's ensemble is among the best
  medium-range forecasts in the world, but it is free and public, and its 0.25-degree grid (about 25 km) smooths out the
  local showers that decide many of these markets. **Expected result: no edge shown**; the ensemble may be about as
  accurate as the price but not better, and betting against it pays the fee and spread twice.
- PROBE27 (2026-12-09) found that ECMWF's open-data site keeps about 4 days of runs, so this cannot be a past-data test:
  forecasts are collected from now on and scored once at the end.

## 1. Data
- **Stations and markets:** v3's rain stations (weather.RAIN: 35 stations with coordinates) and their KXRAIN markets, one
  market per station and market day (the highest-volume one if Kalshi listed several), day = close_time - 24 h to
  close_time, as PLAN11 sections 2-3. Kalshi's rules: total precipitation (melted snow counts) strictly above 0 inches,
  trace counted as 0 (The Weather Company).
- **ECMWF open data (data.ecmwf.int, CC BY 4.0, read-only):** the **12z** run of the day before each market day:
  - **IFS ensemble** (`ifs/0p25/enfo`, type `ef`): total precipitation `tp` (metres, accumulated from the run's start)
    of the control and 50 perturbed members;
  - **AIFS single** (`aifs-single/0p25/oper`, type `fc`): its deterministic `tp`.
  Values are taken at the grid point nearest each station (eccodes' nearest-point lookup) and stored per run, station and
  step; nothing else is kept. Collected by a GitHub runner once a day; a run missed for up to 3 days is fetched late from
  the site's 4-day store, later than that it is lost and counted.
- **Prices and results (read after each market day, from Kalshi's public API):** the market's one-minute candles and its
  result.

## 2. The forecast (fixed now)
- **Steps:** for a market day [D0, D1] (UTC), the accumulation over [s0, s1] where s0 and s1 are the run's available steps
  (multiples of 3 hours) nearest to D0 and D1 (ties: the earlier step); precipitation = tp(s1) - tp(s0), clipped at 0.
- **Rain in a member:** precipitation at least 0.254 mm (0.01 inch).
- **IFS ensemble chance:** p_ens = members with rain / members available (51 when complete; a run with fewer than 40
  members for a station gives no forecast, counted).
- **AIFS:** a single forecast, not a chance; turned into one by a fixed rule: p_aifs = 0.85 when it rains, 0.15 when it
  does not (written now, never tuned).

## 3. Decision, rules and price (fixed now)
- **Decision time:** 00:50 UTC on the evening before the market day (the paper bot's scan), using the 12z run of the day
  before (published about 18-21 UTC). A market whose day starts before 01:00 UTC on that date is not used.
- **Price:** Kalshi's yes bid and ask at the close of the one-minute candle ending at 00:51 UTC (one minute of delay;
  if that candle is missing, the latest candle ending in 00:46-00:51, never later); 0 < bid < ask < 1 required, else no
  trade (counted).
- **Edge and signal (as PLAN27):** a side's edge is the tool's chance for it minus its ask; the follow side has the larger
  edge; a signal needs that edge at least the fee per contract at that ask plus 2 cents.
- **Rules per tool:** F (follow: buy the follow side), A (against: buy the other side), AL (against only when the follow
  side asks under 25c). One contract; fee = round up(0.07 x P x (1 - P)) to the cent; profit per contract = (1 if the
  side won else 0) - P - fee; held to settlement.

## 4. Period and single score
- **Market days 2026-12-12 to 2027-02-09** (60 days). Scored once, at the first run on or after 2027-02-17 when every
  included market has a yes/no result, and on 2027-02-24 at the latest, leaving out and listing the rest. No interim
  figures: only completeness counts (runs collected, stations, members) are committed before the score.
- **Tests:** 2 tools x 3 rules = **6**, Holm at a family-wise 2.5%. Each: mean profit per contract, standard error
  clustered by market day, t with days - 1 degrees of freedom, one-sided p; it passes only if, at its Holm level, the t
  test, a bootstrap of 2-day blocks of consecutive market days (50,000 draws, seed 28; the ceil(a x 50,000)-th smallest
  mean), PLAN20's Poisson-binomial bound (necessary only), the mean with the best day left out above zero, and PLAN27's
  matched-price placebo (same 5-cent band, same day when possible, 20,000 draws, seed 128) all clear it. Floors: 150
  trades on 25 market days, else "not testable" (p = 1, ranked last, still counted).
- **Accuracy (reported, not a verdict):** each tool's Brier score minus the market mid's at the decision, averaged per
  market day, with a clustered 95% interval; calibration of p_ens by tenth.

## 5. What a result can lead to
- **Pass:** a forward paper test with these exact rules, then, only after that passes, a new reviewed live.py path and the
  user's typed go-ahead.
- **No edge shown:** stop (CLAUDE.md section 11a).

## 6. Power (stated before the data)
About 35 stations x 60 days = 2,100 markets. If a rule trades in a fifth of them (about 420 trades), a contract near 50c
has an SD of about 0.5, so the standard error is about 2.5c before day clustering (cities share weather, so more):
Holm's first step (t about 2.6) needs about 7c a contract. Only a large edge can pass.

## 7. Freeze
This text and research/plan28.py are frozen by SHA-256 in CHANGELOG.md before the first market day is scored;
collection starts as soon as the code is reviewed (forecasts collected before the freeze are stored, never scored apart).
