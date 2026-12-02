# PLAN24: a quality-controlled radar test (NOAA MRMS) against Kalshi's intraday rain price

Written 2026-12-02 (evening, La Paz), before any MRMS file was downloaded or listed and before any intraday price
of its market days was read for this purpose. Revised the same evening after the independent statistics review (section
9) and a final re-check (two wording fixes: when the score runs; the first hour's decision times). Frozen 2026-12-02;
SHA-256 in CHANGELOG.md; changes only by an amendment the user approves. Research only: never part of the gate, never connected to live.py, never writes paper.db or live.db,
never calls an order endpoint. A pass earns at most a forward paper test (CLAUDE.md section 11a). **Expected result: no
edge shown.**

## 0. Why a new plan, and what it does not reuse
- PLAN11 (scored 2026-12-02) found "no lag shown" for R and P, but its statistics review showed the unfiltered IEM N0Q
  mosaic mostly saw echoes that were not rain (Phoenix 70-89% of dry nights, Denver about 45% of all hours, a 200-pixel
  echo at LAX under a clear sky; R fired on 49% of dry markets). R and P did not really test rain. Under section 11a
  PLAN11 is not re-run; this is a new idea: radar products that NOAA has already cleaned of non-weather echoes.
- **No scored month is reused.** Only market days from 2026-11-11 count (PLAN11 ended at Nov 10). Nothing from Jul 15 to
  Nov 10 is scored or used to pick a threshold here.
- **Disclosure.** For Nov 11 to the freeze the paper bot's trades, their results and v3's evening prices have been seen,
  and shadow.py/marks.py read some minute prices (day-start mid, open-trade marks). No MRMS value and no intraday price
  next to a radar or gauge reading has been read for these days. The rules come from NOAA's product definitions and
  PLAN11's review, not from any number of these days.
- The one real question: **does a QC'd radar estimate of 0.01 inch at the station come before the gauge reports it, and
  before the price has moved?** PLAN11's G showed the gauge itself is priced in (6 signals; asks mostly already $1.00).

## 1. Data (all public, read-only)
- **Markets, outcomes, days, prices, gauge:** as PLAN11 sections 2-3 (KXRAIN, stations from v3's weather.RAIN, one market
  per station and day, the highest-volume one if Kalshi listed several (duplicates counted per station), day =
  close_time - 24 h to close_time, Kalshi minute candles, METAR hourly Pxxxx groups only, with PLAN11's exclusions).
  plan24.py imports PLAN11's frozen gauge and candle functions and never changes them.
- **Settlement (Kalshi's KXRAIN rules, read 2026-12-02):** rules_primary: "If the total precipitation at CLIDJT in West
  Palm Beach in Dec 3, 2026 is strictly greater than 0 inches, then the market resolves to Yes"; the source is The
  Weather Company (weather.com/kalshi); "Trace amounts (T) and missing daily precipitation values are counted as 0
  inches". The contract terms (RAINGLOBALPERIOD.pdf): "'Total precipitation' means the sum of all liquid-equivalent
  rainfall and melted frozen precipitation (including snow, sleet, and hail)". **Melted snow counts.** Re-quoted at
  the freeze; a change stops the plan until an amendment.
- **Radar: NOAA MRMS, CONUS, from NOAA's Open Data bucket on AWS** `noaa-mrms-pds` (us-east-1; HTTPS
  noaa-mrms-pds.s3.amazonaws.com; real time on a 2-minute cycle; there since October 2020, MRMS v12 since 2020-10-14).
  Keys `CONUS/<product>_<level>/YYYYMMDD/MRMS_<product>_<level>_YYYYMMDD-HHMMSS.grib2.gz`. Products:
  - `RadarOnly_QPE_01H_00.00`: radar-only accumulation over the 60 minutes ending at the file stamp, mm, every 2 min
    (dual-pol, corrected for beam blockage, bright band and evaporation).
  - `PrecipRate_00.00`: radar precipitation rate, mm/h, every 2 min; -1 missing, -3 no coverage.
  - `PrecipFlag_00.00`, every 2 min. **Code table fixed from NSSL's operational GRIB2 table:** 0 none, 1 warm
    stratiform rain, 3 snow, 6 convection, 7 hail, 10 cool stratiform rain, 91 tropical stratiform rain, 96 tropical
    convective rain; -1 missing, -3 no coverage; 2, 4, 5, 8, 9 not in use. Any other code is "unknown": never fires S,
    counted and reported.
  - `MergedReflectivityQCComposite_00.50`: QC'd composite reflectivity, dBZ, every 2 min; -99/-999 missing.
  - MRMS QC removes ground clutter, birds, bats, insects, sun spikes, interference and wind-farm echoes. Grid expected
    0.01 degrees, 20-55 N, 130-60 W (7000 x 3500): **confirmed by the probe from the GRIB2 headers**, with QPE's
    packing precision (scale factors) recorded; a different grid stops the plan until an amendment.
  - Not used: `MultiSensor_QPE_01H_Pass1/Pass2` (hourly, 20 and 60 minutes late, and they fold in gauge reports).
  - **MRMS version per day:** recorded from NWS service change notices and any change in the files' GRIB2 tables.
- **Station cells:** the 3 x 3 cells centred on the cell holding the station (about 3 x 3 km); missing if any of the 9 is
  missing or no-coverage. Stations with no coverage in the probe are listed and left out before any scored data.

## 2. Decision times and what is known (fixed now)
- Every 10 minutes (:00, :10, ... UTC), from 30 minutes after the day starts to 60 minutes before it ends.
- **Radar known at t: the newest file of each product meeting all three:** stamp at least 4 minutes before t; stamp no
  older than t - 12 minutes; S3 LastModified at or before t - 1 minute (read from the bucket listing, stored per file).
  No other file is substituted. Files re-uploaded later (bulk backfill) fail the third condition: those decision times
  are missing and reported by date. **If the probe's median delay (LastModified minus stamp) exceeds 8 minutes, the plan
  stops for an amendment before any scored-day value is read.**
- Gauge known at t: reports observed at or before t - 10 minutes (PLAN11).
- **Price:** the YES ask at the close of the minute candle ending at t + 1 minute; if missing, the candle ending at t
  + 1 minute minus up to 5 minutes, but only if the probe confirms that Kalshi writes a candle when quotes change without
  a trade; otherwise only the candle ending at t. Else no trade, counted. 0 < bid < ask < $1.00 required.
- Each signal buys one YES contract at that ask plus Kalshi's taker fee (0.07 x P x (1-P), rounded up to the cent),
  held to settlement. A market trades at most once per rule, at the rule's first firing time.

## 3. The three rules (fixed now; no other threshold is tried)
All three need PLAN11's G condition not yet met: no counted report that day has its own hourly Pxxxx group of 0.01 inch
or more. **That is all "before the gauge" means:** hourly groups are never summed, so a gauge that has collected 0.01
inch from several smaller groups still counts as "not yet reported".
- **Q (primary):** RadarOnly_QPE_01H, mean of the station's 9 cells, at least 0.254 mm (compared with no rounding), only
  in files stamped at or after day start + 60 minutes (no rain from before the day); ask 90c or less. The centre cell
  alone is reported, descriptive only.
- **S:** in the newest known PrecipRate/PrecipFlag pair and in the pair 2 minutes earlier, at least 3 of the 9 cells
  have a liquid flag (1, 6, 10, 91, 96) and a rate of 1.0 mm/h or more; ask 90c or less. Snow (3), hail (7) and unknown
  codes do not fire S.
- **C:** at least 4 cells of 20 dBZ or more within 10 km in the newest known QC composite; ask 85c or less (PLAN11's R
  threshold on cleaned data).
- **Frozen-precipitation days, named now:** a station-day with any METAR that day carrying SN, PL, FZRA, FZDZ, GS, SG or
  UP, or flag 3 in any station cell at any decision time. Reported separately; never excluded.
- **Heated-gauge caveat:** ASOS gauges melt snow with a delay, so in snow Q may "lead" a slow gauge. The settlement uses
  the same melted total, so such a lead would still be real, but it is not a radar skill; read the frozen days apart.

## 4. Period and single score
- **Scored market days: 2026-11-11 to 2027-02-28** (110 days), one score only: it runs at the first run on or after
  2027-03-08 when every included market has a yes/no result, and on **2027-03-15** at the latest, leaving out and listing
  the markets still without one (scalar, void, pending).
- **Segments:** the boundary is the freeze commit's time, recorded in CHANGELOG.md. Market days starting before it are
  the archive segment, labelled "outcomes partly seen"; later ones are the forward segment.
- No interim figures. Station extracts stay in workflow storage; only completeness counts (files, decision times,
  markets lost) are committed before the score, and nobody reads an extract value before it.

## 5. Scoring (as PLAN11 section 5, with a fixed testing order)
- Per contract: (1 if yes else 0) - ask - fee. Day value = summed profit of the day's signals (0 without one); every
  market day with an included market counts; the day is the unit (cities on one day share weather).
- **"Money shown" for a rule needs all of, on the pooled period:** (1) day-mean t above the one-sided Student-t value for
  days - 1 df, never below 2.0; (2) the lower bound of a 7-day moving-block bootstrap (20,000 draws, seed 24, PLAN7's
  pinned functions) above zero; (3) the exact one-sided (Clopper-Pearson) lower bound of the signal-day win rate (a day
  wins only if all its signals won) above the rule's mean ask plus fee. **And on the forward segment alone:** day-mean t
  of at least 1.0, and its signal-day win rate (point estimate) above its mean ask plus fee.
- **Fixed sequence, family level 2.5% one-sided:** Q at 2.5%; S at 2.5% only if Q passed; C at 2.5% only if S passed.
  The first failure ends the sequence (later rules read "not judged").
- **Floors:** fewer than 30 signals or signals on fewer than 15 market days: "not testable". A market is lost if more
  than 25% of its decision times from day start + 70 minutes on lack a usable Q file (the earlier decision times can
  never have one, since Q needs a file stamped at least 60 minutes after the day start, and do not count), or it loses its gauge or candles (PLAN11); more than 10% of
  markets lost: the whole plan "not testable".
- **Power, from PLAN11's counts:** about 26 markets a day (2,948 on 114 days), 23% settled yes; winter has fewer rain
  hours. Condition 3 judges days: at 90% per signal and about 2.5 signals a signal day, only about 77% of days win, and
  with 40-80 signal days that needs a mean cost plus fee below about 0.62-0.67 (about 0.65). With every day won, 40 days
  give a bound of 0.91. The forward segment alone (about 80 days, fewer with signals) has low power. **The likely
  reading is "not testable" or "no lag shown"**, especially if the market reacts to radar as it did to the gauge.
- **Verdicts:** "lead: justifies a forward paper test", "no lag shown" or "not testable". Nothing here justifies money.
- **Reported in three columns (archive "outcomes partly seen", forward, pooled):** the figures above; signals per
  signal day; each rule's firing rate on yes and no markets (PLAN11 R: 55% vs 49%); signals by local hour; minutes from a
  Q or S signal to the first gauge report; the ask 30 minutes after a signal; frozen days apart; Q on the centre cell;
  missing decision times by outcome, by hour and by date; LastModified delays; unknown flag codes; MRMS version.

## 6. Gates, in order (nothing skips a step)
1. **FIRST GATE: the user's approval, asked in so many words, before any listing or download:** (a) the domain
   noaa-mrms-pds.s3.amazonaws.com (NOAA's MRMS archive on AWS; anonymous HTTPS GETs and bucket listings only, no
   account, no key, User-Agent tradebot-paper-research/1.0, at most 2 requests a second); (b) the packages `eccodes`
   (ECMWF's Python bindings with its bundled ecCodes library, Apache-2.0) and `numpy`, exact versions pinned in the
   workflow, **on GitHub's runner only, never the PC**. The PLAN10/PLAN11 approvals do not cover this plan. No boto3.
   **Approved 2026-12-02 (evening, La Paz), the user's "Yes, approve MRMS"** (CLAUDE.md section 3): for PLAN24 only,
   valid once it is statistics-reviewed and frozen; nothing is listed or downloaded before the freeze.
2. Independent statistics review (done 2026-12-02, section 9), then freeze: SHA-256 and freeze commit time in CHANGELOG.
3. research/plan24.py and tests written to the frozen text, code-reviewed (agents/code-reviewer.md), frozen; where code
   and text differ, the text wins by an amendment before any download.
4. **Probe**, before any scored-day value: three June 2026 days of MRMS (no prices, no outcomes) for grid, codes,
   missing values, packing precision, sizes, LastModified delays (the 8-minute stop) and the no-coverage station list;
   Kalshi's documentation and candle fields of markets before Jul 15, 2026 for the candle question (section 2); a
   listing count of files per product for each scored day (metadata only), gaps reported at once.
5. Season downloads (weekly batch jobs), then the single score from 2027-03-08, stored with a copy off the folder.

## 7. Volume and where it runs
- Per decision slot about 6 files of about 0.5-1.5 MB compressed (NCEP lists PrecipRate at about 0.6 MB): about 0.7 GB
  and 860 files a day, about 75 GB and 95,000 files for 110 days; at 2 requests a second about 13 hours of runner time.
- GitHub Actions in the public repository; each file decoded, station extracts kept, the raw file deleted. Nothing on
  the PC, nothing in paper.db or live.db.

## 8. Freeze and limits
- No tuning, no second run, no rescue (section 11a). A pass leads only to a forward paper plan (a daytime job, the user's
  go-ahead); real money would need a new reviewed live.py path and his typed approval.
- **Own family.** PLAN11 rejected nothing, so it spent no rejections that this plan must share; this plan uses new days
  and new products, and a lead here earns only a fresh forward confirmation, which is the real guard against chance.
- Sources: registry.opendata.aws/noaa-mrms-pds; nssl.noaa.gov/projects/mrms/operational/tables.php (units, codes,
  update rates, Pass1/Pass2 latency); weather.gov/idp/MRMS_v12.2_Supplemental; mrms.ncep.noaa.gov/2D/ (publication
  times); IEM archive/mrms.php (AWS since Oct 2020); NWS "MRMS Deeper Dive" (QC); Kalshi API series/markets KXRAIN and
  assets.kalshi.com/contract_terms/RAINGLOBALPERIOD.pdf.

## 9. Review (2026-12-02)
Independent statistics review of the first draft; every finding applied.
1. Segments: boundary = freeze commit time (CHANGELOG); forward needs t >= 1.0 and win rate above cost; three columns,
   archive labelled "outcomes partly seen" (sections 4, 5).
2. File selection: newest file meeting all three conditions; backfilled days missing and listed by date; probe median
   delay over 8 minutes stops the plan (section 2).
3. Q: rolling 60-minute window ending at the stamp, files from day start + 60 min; no rounding; packing precision
   recorded; "before the gauge" = G not met, groups never summed, said plainly; 9-cell mean primary, centre descriptive.
4. Winter: Kalshi's rule quoted (melted snow counts); PrecipFlag table fixed from NSSL, unknown codes never fire S;
   frozen days pre-named and reported apart, never excluded; heated-gauge caveat (sections 1, 3).
5. Power: all-signals-win day condition stated (about 77% of days, mean cost below about 0.65); forward power low;
   likely "not testable" or "no lag shown"; signals per signal day reported (section 5).
6. Missing data: market lost above 25% missing Q decision times; missing by outcome, hour and date; no-coverage list
   from the probe; MRMS version per day; 2027-03-15 deadline (sections 1, 4, 5).
7. Candle fallback only if the probe confirms quote-only candles; otherwise only the candle ending at t (section 2).
8. Duplicates counted per station; only completeness counts committed, no extract read before the score; own-family
   reasoning stated (sections 1, 4, 8).
