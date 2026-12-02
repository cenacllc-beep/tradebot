# PLAN20 result (scored once)

Plan: research/PLAN20.md (SHA-256 abec08145a3f933f). Markets closing 2026-08-01 to 2026-10-31 La Paz. Scored 2026-12-02T21:09:09.658288+00:00.

**Verdict: no edge shown**

Statistic: mean profit per contract after the whole-cent fee on a $1 bet, one bet per window per series. A group passes at its Holm level only if the day-clustered t reading, the 2-day block bootstrap, the matched placebo and the Poisson-binomial bound all clear it. BTC/ETH are left out of every test.

| Group | Bets | Days | t | p (t) | p (bootstrap) | p (placebo) | p (Poisson-binomial) | Holm level | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| crypto | 1162 | 92 | -1.10 | 0.8631 | 0.8351 | 0.0002 | 0.86040 | 0.00625 | no edge shown |
| metals | 395 | 66 | -1.72 | 0.9553 | 0.9661 | 0.3257 | 0.95896 | 0.00833 | no edge shown |
| energy | 172 | 57 | - | - | - | - | - | 0.01250 | not testable (fewer than 300 bets or fewer than 30 days with a bet) |
| fx | 151 | 26 | - | - | - | - | - | 0.02500 | not testable (fewer than 300 bets or fewer than 30 days with a bet) |

## Bets by group (BTC/ETH and other: descriptive only)

| | Bets | Days | Wins | Win rate | Avg price | Break-even | Profit/contract (SE) | Centicent fee (SE) |
|---|---|---|---|---|---|---|---|---|
| crypto | 1162 | 92 | 58 | 0.0499 | 0.0530 | 0.0567 | -0.0068 (0.0062) | -0.0065 (0.0062) |
| metals | 395 | 66 | 17 | 0.0430 | 0.0578 | 0.0619 | -0.0189 (0.0110) | -0.0185 (0.0110) |
| energy | 172 | 57 | 8 | 0.0465 | 0.0596 | 0.0638 | -0.0173 (0.0157) | -0.0169 (0.0157) |
| fx | 151 | 26 | 14 | 0.0927 | 0.0545 | 0.0584 | +0.0343 (0.0180) | +0.0346 (0.0180) |
| btceth (descriptive) | 483 | 85 | 17 | 0.0352 | 0.0471 | 0.0504 | -0.0152 (0.0088) | -0.0150 (0.0088) |
| other (descriptive) | 38 | 6 | 15 | 0.3947 | 0.0542 | 0.0580 | +0.3367 (0.0795) | +0.3370 (0.0795) |

## Exploratory (tested groups together)

### By ask band

| | Bets | Days | Wins | Win rate | Avg price | Break-even | Profit/contract (SE) | Centicent fee (SE) |
|---|---|---|---|---|---|---|---|---|
| 1-2c | 42 | 29 | 0 | 0.0000 | 0.0206 | 0.0221 | -0.0221 (0.0040) | -0.0220 (0.0040) |
| 3-5c | 58 | 41 | 1 | 0.0172 | 0.0318 | 0.0340 | -0.0168 (0.0169) | -0.0166 (0.0169) |
| 6-10c | 1780 | 91 | 96 | 0.0539 | 0.0563 | 0.0603 | -0.0063 (0.0048) | -0.0060 (0.0048) |

### By minutes left

| | Bets | Days | Wins | Win rate | Avg price | Break-even | Profit/contract (SE) | Centicent fee (SE) |
|---|---|---|---|---|---|---|---|---|
| 1-4 | 751 | 92 | 27 | 0.0360 | 0.0370 | 0.0396 | -0.0037 (0.0064) | -0.0035 (0.0064) |
| 5-9 | 723 | 86 | 38 | 0.0526 | 0.0638 | 0.0683 | -0.0158 (0.0080) | -0.0154 (0.0080) |
| 10-14 | 406 | 71 | 32 | 0.0788 | 0.0713 | 0.0764 | +0.0024 (0.0128) | +0.0029 (0.0128) |

### Calibration of p (deciles, every chance of the tested groups)

| n | Predicted | Actual | Avg ask |
|---|---|---|---|
| 44343 | 0.0101 | 0.0048 | 0.0148 |
| 44343 | 0.0131 | 0.0087 | 0.0226 |
| 44344 | 0.0159 | 0.0111 | 0.0306 |
| 44343 | 0.0192 | 0.0158 | 0.0382 |
| 44344 | 0.0235 | 0.0212 | 0.0466 |
| 44343 | 0.0290 | 0.0282 | 0.0569 |
| 44343 | 0.0359 | 0.0346 | 0.0656 |
| 44344 | 0.0451 | 0.0450 | 0.0737 |
| 44343 | 0.0589 | 0.0597 | 0.0835 |
| 44344 | 0.0886 | 0.0759 | 0.0932 |

## Data

- 131835 windows ({'crypto': 67694, 'btceth': 17450, 'metals': 22233, 'energy': 11717, 'fx': 10792, 'other': 1949}), 2401 with a bet; 492205 chances; the rule passed 3773 times; passes that could not fill (the window went on): {'ask above 10c': 1138, 'no candle at the fill minute': 83, 'candle does not show 0 < bid < ask': 151}.
- Wins per group: {'crypto': 58, 'metals': 17, 'energy': 8, 'fx': 14, 'other': 15, 'btceth': 17}.
- Paper fills are an upper bound: candles show no depth, and a $1 bet at 2-3c is 33-50 contracts.

A pass is a lead on past data, not a working system: it earns only the stage C forward paper test (42 days). Real money would need a new live.py path that only the user can approve. Not financial advice.
