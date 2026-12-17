# PLAN27 result (scored once)

Research and paper only (research/PLAN27.md). BTC and ETH 15-minute windows, Sep 1 - Oct 31, 2026; decision at minute 5, one contract per signal, after Kalshi's fee.

| Test | Verdict | Trades | Won | Profit per contract | SE | t | p | Days |
|---|---|---|---|---|---|---|---|---|
| chronos A BTC | no edge shown | 3258 | 1411 | -0.0236 | 0.0076 | -3.10 | 0.9985 | 61 |
| chronos A ETH | no edge shown | 2980 | 1440 | -0.0297 | 0.0088 | -3.36 | 0.9993 | 61 |
| chronos AL BTC | no edge shown | 335 | 283 | -0.0217 | 0.0196 | -1.11 | 0.8643 | 58 |
| chronos AL ETH | no edge shown | 496 | 425 | -0.0157 | 0.0125 | -1.26 | 0.8931 | 60 |
| chronos F BTC | no edge shown | 3258 | 1847 | -0.0207 | 0.0076 | -2.74 | 0.9959 | 61 |
| chronos F ETH | no edge shown | 2980 | 1540 | -0.0154 | 0.0088 | -1.75 | 0.9572 | 61 |
| kronos A BTC | no edge shown | 4427 | 2385 | -0.0297 | 0.0065 | -4.57 | 1.0000 | 61 |
| kronos A ETH | no edge shown | 4313 | 2435 | -0.0335 | 0.0060 | -5.57 | 1.0000 | 61 |
| kronos AL BTC | no edge shown | 891 | 751 | -0.0099 | 0.0129 | -0.77 | 0.7766 | 61 |
| kronos AL ETH | no edge shown | 1144 | 957 | -0.0218 | 0.0108 | -2.01 | 0.9755 | 61 |
| kronos F BTC | no edge shown | 4427 | 2042 | -0.0143 | 0.0065 | -2.20 | 0.9843 | 61 |
| kronos F ETH | no edge shown | 4313 | 1878 | -0.0110 | 0.0060 | -1.83 | 0.9640 | 61 |
| timesfm A BTC | no edge shown | 3080 | 1690 | -0.0219 | 0.0087 | -2.52 | 0.9928 | 61 |
| timesfm A ETH | no edge shown | 3176 | 1840 | -0.0376 | 0.0076 | -4.97 | 1.0000 | 61 |
| timesfm AL BTC | no edge shown | 648 | 554 | -0.0112 | 0.0150 | -0.74 | 0.7699 | 60 |
| timesfm AL ETH | no edge shown | 947 | 811 | -0.0099 | 0.0085 | -1.16 | 0.8752 | 61 |
| timesfm F BTC | no edge shown | 3080 | 1390 | -0.0230 | 0.0086 | -2.67 | 0.9951 | 61 |
| timesfm F ETH | no edge shown | 3176 | 1336 | -0.0073 | 0.0076 | -0.96 | 0.8291 | 61 |

Accuracy against Kalshi's mid at minute 5 (Brier, tool minus mid; below zero = the tool predicted better):

- chronos BTC: Brier 0.006474 (95% [0.004382, 0.008566]), log loss 0.016985 (95% [0.011536, 0.022434]), 5784 windows, 3258 signals
- chronos ETH: Brier 0.00493 (95% [0.002994, 0.006865]), log loss 0.013205 (95% [0.008117, 0.018292]), 5784 windows, 2980 signals
- kronos BTC: Brier 0.019775 (95% [0.015827, 0.023724]), log loss 0.051183 (95% [0.040596, 0.061769]), 5776 windows, 4427 signals
- kronos ETH: Brier 0.019787 (95% [0.015806, 0.023767]), log loss 0.049736 (95% [0.040261, 0.059211]), 5772 windows, 4313 signals
- timesfm BTC: Brier 0.006741 (95% [0.00464, 0.008843]), log loss 0.017289 (95% [0.011863, 0.022714]), 5784 windows, 3080 signals
- timesfm ETH: Brier 0.005567 (95% [0.003518, 0.007616]), log loss 0.014979 (95% [0.010131, 0.019827]), 5784 windows, 3176 signals
- random walk BTC: Brier 0.002309 (95% [0.000923, 0.003695])
- random walk ETH: Brier 0.002397 (95% [0.001171, 0.003623])
