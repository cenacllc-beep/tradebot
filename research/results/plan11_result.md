# PLAN11 result (scored once)

Plan: research/PLAN11.md (SHA-256 244f408a6723). Markets listed 2026-11-27T03:52:05.246849+00:00; scored 2026-12-02T13:51:30.411193+00:00.
Research only: nothing here can justify real money (plan section 5).

Markets: 2948 on 114 market days; 1.2% lost data ({"candles": 19, "gauge": 15}).
Markets losing radar: 0 by the applied reading t10; by each reading {"strict": 0, "t10": 0} (strict is descriptive only).

| rule | signals | signal days | wins | mean cost | day mean | t | t cut | bootstrap lower | win-rate lower | Holm level | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| G | 6 | 6 | 6 | 0.9333 | +0.0035 | 2.40 | n/a | n/a | n/a | 2.500% | not testable: 6 signals on 6 market days (needs 30 on 15) |
| R | 1476 | 113 | 371 | 0.3323 | -1.0478 | -7.55 | 2.27 | -1.4309 | 0.0000 | 1.250% | no lag shown |
| P | 1446 | 113 | 313 | 0.2840 | -0.8563 | -5.80 | 2.43 | -1.2841 | 0.0000 | 0.833% | no lag shown |

No-price decision times (conditions held, no usable candle): {"G": 16385, "P": 3791, "R": 6774}.

## Descriptive only (never used to pick anything)

```
{
 "G": {
  "ask_move_30min_mean": 0.019999999999999962,
  "ask_move_30min_n": 4,
  "by_month": {
   "2026-08": {
    "profit": 0.19,
    "signals": 3,
    "wins": 3
   },
   "2026-09": {
    "profit": 0.16,
    "signals": 2,
    "wins": 2
   },
   "2026-11": {
    "profit": 0.05,
    "signals": 1,
    "wins": 1
   }
  },
  "by_price_band": {
   "80-89c": {
    "profit": 0.1,
    "signals": 1,
    "wins": 1
   },
   "90c and up": {
    "profit": 0.3,
    "signals": 5,
    "wins": 5
   }
  },
  "profit_without_first_hour": {
   "profit": 0.4,
   "signals": 6
  },
  "share_of_rain_days_fired": 0.05357142857142857,
  "win_rate": 1.0
 },
 "P": {
  "ask_move_30min_mean": 0.002308956450287592,
  "ask_move_30min_n": 1217,
  "by_month": {
   "2026-07": {
    "profit": -27.07,
    "signals": 139,
    "wins": 22
   },
   "2026-08": {
    "profit": -36.18,
    "signals": 412,
    "wins": 94
   },
   "2026-09": {
    "profit": -27.06,
    "signals": 439,
    "wins": 79
   },
   "2026-10": {
    "profit": 1.81,
    "signals": 326,
    "wins": 93
   },
   "2026-11": {
    "profit": -9.12,
    "signals": 130,
    "wins": 25
   }
  },
  "by_price_band": {
   "50-79c": {
    "profit": -27.11,
    "signals": 292,
    "wins": 171
   },
   "80-89c": {
    "profit": -7.21,
    "signals": 61,
    "wins": 44
   },
   "under 50c": {
    "profit": -63.3,
    "signals": 1093,
    "wins": 98
   }
  },
  "gauge_after_signal": {
   "median_minutes": 533.0,
   "n": 303,
   "never": 1143
  },
  "share_of_rain_days_fired": 0.9910714285714286,
  "win_rate": 0.21645919778699863
 },
 "R": {
  "ask_move_30min_mean": -0.005416012558869703,
  "ask_move_30min_n": 1274,
  "by_month": {
   "2026-07": {
    "profit": -26.65,
    "signals": 119,
    "wins": 24
   },
   "2026-08": {
    "profit": -46.68,
    "signals": 397,
    "wins": 98
   },
   "2026-09": {
    "profit": -28.49,
    "signals": 469,
    "wins": 106
   },
   "2026-10": {
    "profit": -9.66,
    "signals": 376,
    "wins": 114
   },
   "2026-11": {
    "profit": -7.97,
    "signals": 115,
    "wins": 29
   }
  },
  "by_price_band": {
   "50-79c": {
    "profit": -45.8,
    "signals": 311,
    "wins": 168
   },
   "80-89c": {
    "profit": -13.39,
    "signals": 115,
    "wins": 86
   },
   "90c and up": {
    "profit": -0.11,
    "signals": 21,
    "wins": 19
   },
   "under 50c": {
    "profit": -60.15,
    "signals": 1029,
    "wins": 98
   }
  },
  "share_of_rain_days_fired": 0.9910714285714286,
  "win_rate": 0.2513550135501355
 },
 "gauge_agrees_with_result": {
  "agree": 2915,
  "gauge_no_result_yes": 18,
  "gauge_yes_result_no": 0,
  "n": 2933
 },
 "missing_by_outcome": {
  "no": {
   "lost": 23,
   "markets": 2272
  },
  "yes": {
   "lost": 11,
   "markets": 676
  }
 }
}
```

Leads for R and P on the same storms are not independent. Minute candles show the best bid and ask, not the size for sale: one contract is assumed to fill at the ask.
