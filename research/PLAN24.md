# PLAN24: a quality-controlled radar test (NOAA MRMS) against Kalshi's intraday rain price

DRAFT, written 2026-12-02 (evening, La Paz), before any MRMS file was downloaded or listed and before any intraday price
of its market days was read for this purpose. Not frozen, not statistics-reviewed. Research only: never part of the
gate, never connected to live.py, never writes paper.db or live.db, never calls an order endpoint. A pass earns at most
a forward paper test (CLAUDE.md section 11a). **Expected result: no edge shown.**

## 0. Why a new plan, and what it does not reuse
- PLAN11 (scored 2026-12-02) found "no lag shown" for R and P, but its statistics review showed the unfiltered IEM N0Q
  mosaic mostly saw echoes that were not rain (Phoenix 70-89% of dry nights, Denver about 45% of all hours, a 200-pixel
  echo at LAX under a clear sky; R fired on 49% of dry markets). R and P did not really test rain. Under section 11a
  PLAN11 is not re-run; this is a new idea: radar products that NOAA has already cleaned of non-weather echoes.
- **No scored month is reused.** Only market days from 2026-11-11 count (PLAN11 ended at Nov 10). Nothing from Jul 15 to
  Nov 10 (PLAN11's markets, its signals or its review's examples) is scored or used to pick a threshold here.
- **Disclosure.** For Nov 11 to today the paper bot's trades, their results and v3's evening prices have been seen, and
  shadow.py/marks.py read some minute prices (day-start mid, open-trade marks). No MRMS value and no intraday price next
  to a radar or gauge reading has been read for these days. The rules below were chosen after PLAN11's review, from
  NOAA's product definitions, not from any number of these days.
- The one real question: **does a QC'd radar estimate of 0.01 inch at the station come before the gauge reports it, and
  before the price has moved?** PLAN11's G showed the gauge itself is priced in (6 signals; asks mostly already $1.00).

## 1. Data (all public, read-only)
- **Markets, outcomes, days, prices, gauge:** exactly as PLAN11 sections 2-3 (KXRAIN, stations from v3's weather.RAIN,
  one market per station and day, day = close_time - 24 h to close_time, Kalshi minute candles, METAR hourly Pxxxx
  groups only with PLAN11's exclusions). plan24.py imports PLAN11's frozen gauge and candle functions, never changes them.
- **Radar: NOAA MRMS, CONUS, from NOAA's Open Data bucket on AWS** `noaa-mrms-pds` (us-east-1; HTTPS
  noaa-mrms-pds.s3.amazonaws.com; real time on a 2-minute cycle; archived there since October 2020, MRMS v12 since
  2020-10-14). Keys `CONUS/<product>_<level>/YYYYMMDD/MRMS_<product>_<level>_YYYYMMDD-HHMMSS.grib2.gz`. Products:
  - `PrecipRate_00.00`: radar precipitation rate, mm/h, every 2 min; -1 = missing, -3 = no coverage.
  - `PrecipFlag_00.00`: surface precipitation type, every 2 min: 0 none, 1 warm stratiform rain, 3 snow, 6 convection,
    7 hail, 10 cool stratiform rain, 91 tropical stratiform, 96 tropical convective; -1/-3 missing/no coverage.
  - `RadarOnly_QPE_01H_00.00`: radar-only 1-hour accumulation, mm, updated every 2 min (dual-pol, corrected for beam
    blockage, bright band and evaporation).
  - `MergedReflectivityQCComposite_00.50`: QC'd composite reflectivity, dBZ, every 2 min; -99/-999 missing.
  - MRMS QC removes ground clutter, birds, bats, insects, sun spikes, interference and wind-farm echoes before these
    products are made. Grid expected 0.01 degrees (about 1 km), 20-55 N, 130-60 W (7000 x 3500): **to be confirmed by
    the probe (section 6) from the files' own GRIB2 headers**; a different grid stops the plan until an amendment.
  - Not used: `MultiSensor_QPE_01H_Pass1/Pass2` (hourly, 20 and 60 minutes late, and they fold in gauge reports, possibly
    the settlement gauge itself; descriptive at most).
- **Station cells:** the 3 x 3 block of grid cells centred on the cell containing the station (about 3 x 3 km); a value
  is missing if any of the 9 cells is missing or no-coverage.

## 2. Decision times and what is known (fixed now)
- Every 10 minutes (:00, :10, ... UTC), from 30 minutes after the day starts to 60 minutes before it ends.
- **Radar known at t:** the newest file of each product whose name stamp is at least 4 minutes before t, whose stamp is
  no older than t - 12 minutes, **and whose S3 LastModified time is at or before t - 1 minute** (publication latency
  measured, not assumed; NCEP's own server shows 2-min products about 2-3 minutes after their stamp). No other file is
  substituted; without it the rule cannot fire at t. LastModified is read from the bucket listing and stored per file.
- Gauge known at t: reports observed at or before t - 10 minutes (PLAN11).
- **Price:** the YES ask at the close of the minute candle ending at t + 1 minute (one minute later); else the last
  candle ending within 5 minutes before that; else no trade, counted. 0 < bid < ask < $1.00 required.
- Each signal buys one YES contract at that ask plus Kalshi's taker fee (0.07 x P x (1-P), rounded up to the cent),
  held to settlement. A market trades at most once per rule, at the rule's first firing time.

## 3. The three rules (fixed now; no other threshold is tried)
All three also need: the gauge has not yet reported 0.01 inch that day (PLAN11's G condition not met).
- **Q (QPE before the gauge; primary):** RadarOnly_QPE_01H, mean of the station's 9 cells, is 0.254 mm (0.01 inch) or
  more, in a file whose 60-minute window starts at or after the day start (no rain from before the day); ask 90c or less.
- **S (surface rate and type):** in both the newest known PrecipRate/PrecipFlag pair and the pair 2 minutes earlier, at
  least 3 of the station's 9 cells have a liquid flag (1, 6, 10, 91 or 96) and a rate of 1.0 mm/h or more; ask 90c or
  less. Snow (3) and hail (7) do not fire S.
- **C (QC'd reflectivity):** at least 4 cells of 20 dBZ or more within 10 km of the station in the newest known
  MergedReflectivityQCComposite file; ask 85c or less. (PLAN11's R threshold on cleaned data; it shows whether QC alone
  changes the picture.)

## 4. Period and single score
- **Scored market days: 2026-11-11 to 2027-02-28** (110 days), one score only, run from 2027-03-08 once every market of
  those days has a result (yes/no; scalar and void left out and counted).
- Two segments, reported separately, judged together: the archive segment (Nov 11 to the day the plan is frozen,
  unseen for this question but with the disclosure in section 0) and the **forward segment** (market days after the
  freeze, about Dec 8 on). If the freeze slips, the forward segment simply starts later; the period does not move.
- No interim figures (signals, wins, profit) before the score. Data may be downloaded during the season; only the
  per-station extracts and the completeness counts are kept and looked at.

## 5. Scoring (as PLAN11 section 5, with a fixed testing order)
- Per contract: (1 if yes else 0) - ask - fee. Day value = summed profit of the day's signals (0 without one); every
  market day with an included market counts; the day is the unit (cities on one day share weather).
- **"Money shown" for a rule needs all of:** (1) day-mean t above the one-sided Student-t value for days - 1 df, never
  below 2.0; (2) the lower bound of a 7-day moving-block bootstrap (20,000 draws, seed 24, PLAN7's pinned functions)
  above zero; (3) the exact (Clopper-Pearson) one-sided lower bound of the signal-day win rate (a day wins only if all its
  signals won) above the rule's mean ask plus fee; (4) the forward segment's day mean above zero (sign only).
- **Fixed sequence, family level 2.5% one-sided:** Q at 2.5%; S at 2.5% only if Q passed; C at 2.5% only if S passed.
  The first failure ends the sequence (later rules read "not judged"). This keeps full power for the real question.
- **Floors:** fewer than 30 signals or signals on fewer than 15 market days: "not testable". More than 10% of markets
  losing their radar files (no usable file at any decision time), gauge or candles: the whole plan "not testable".
- **Power, stated honestly from PLAN11's counts:** about 26 markets a day (2,948 on 114 days), 23% settled yes. Winter
  has fewer rain hours, so Q may fire on only a few hundred markets. Condition 3 dominates: with 40 signal days the
  bound at 2.5% is about 0.91 if every day won, 0.83 at 95% and 0.76 at 90% day wins; with 20 days, 0.83 at best.
  So Q can pass only if it buys at about 75c or less and still wins about 9 signal days in 10. Edges of a few cents a
  contract cannot be seen. If the market already reacts to the radar (as it did to the gauge), Q will mostly find asks
  above 90c and read "not testable" or "no lag shown".
- **Verdicts:** "lead: justifies a forward paper test" or "no lag shown" / "not testable". Nothing here justifies money.
- **Descriptive only:** each rule's firing rate on markets that settled no and yes (PLAN11 R: 49% vs 55%), signals by
  local hour, minutes from a Q or S signal to the first gauge report, the ask 30 minutes after a signal, Q signals with
  flag 3 (snow), LastModified delay distribution, the share of decision times without a usable file, by segment.

## 6. Gates, in order (nothing skips a step)
1. **FIRST GATE: the user's approval, asked in so many words, before any listing or download:** (a) the domain
   noaa-mrms-pds.s3.amazonaws.com (NOAA's MRMS archive on AWS; anonymous HTTPS GETs and bucket listings only, no
   account, no key, User-Agent tradebot-paper-research/1.0, at most 2 requests a second); (b) the packages `eccodes`
   (ECMWF's Python bindings with its bundled ecCodes library, Apache-2.0) and `numpy`, exact versions pinned in the
   workflow, **installed on GitHub's runner only, never the PC**. The PLAN10/PLAN11 approvals (cfgrib/ecCodes, Pillow,
   numpy) were for those plans only and do not cover this one. No boto3: plain standard-library HTTPS.
2. Independent statistics review (agents/statistician.md); fixes applied; frozen, SHA-256 in CHANGELOG.md.
3. research/plan24.py and tests written to the frozen text, code-reviewed (agents/code-reviewer.md), frozen; where code
   and text differ, the text wins by an amendment before any download.
4. Probe, before any scored-day radar value: three days from June 2026 (before every scored period of any plan) with no
   prices or outcomes: grid, palette of codes, missing values, file sizes, LastModified delays; plus, for each scored
   day, a listing count of files per product (metadata only). A gap over 10% of a product's files is reported at once.
5. Season downloads (weekly batch jobs), then the single score from 2027-03-08, stored with a copy off the folder.

## 7. Volume and where it runs
- Per decision slot about 6 files (PrecipRate and PrecipFlag x 2, QPE_01H, composite), about 0.5-1.5 MB each
  compressed (NCEP lists PrecipRate at about 0.6 MB): about 0.7 GB and 860 files per day, about 75 GB and 95,000 files
  for 110 days. At 2 requests a second, about 13 hours of runner time spread over weekly jobs.
- GitHub Actions in the public repository; each file is decoded, the station extracts kept (a few MB in all) and the
  raw file deleted. Only public data is written. Nothing on the PC, nothing in paper.db or live.db.

## 8. Freeze and limits
- No tuning, no second run with other thresholds, no rescue (section 11a). A pass leads only to a forward paper plan
  (a daytime job, the user's go-ahead); real money would need a new reviewed live.py path and his typed approval.
- This plan is its own family (QC'd intraday radar); PLAN11's family is closed and is not corrected against.
- Sources: registry.opendata.aws/noaa-mrms-pds; nssl.noaa.gov/projects/mrms/operational/tables.php (units, codes,
  update rates, Pass1/Pass2 latency); weather.gov/idp/MRMS_v12.2_Supplemental; mrms.ncep.noaa.gov/2D/ (publication
  times); IEM archive/mrms.php (AWS since Oct 2020); NWS "MRMS Deeper Dive" (QC of non-weather echoes).
