# AQI forecasting: evaluation summary

Generated 2026-12-29T09:34:08+00:00. Models fitted on log1p(AQI), scored on the original scale (observed days only). Horizon 30 days. Multi-window: 10 non-overlapping 30-day test windows per city, stepping back 45 days from the end (expanding training window); window 0 is the final hold-out. The windows ending on 2025-11-30, 2025-12-30, 2026-01-29, 2026-02-28 are added so the comparison includes winter. LSTM metrics are the mean of seeds [42, 43, 44]. Data: live CPCB station readings via OpenAQ (src/live_data.py). Models (not baselines) use the 2015-2020 seasonal prior.

## Multi-window results (primary)

Best model = lowest mean RMSE across windows. Win = lowest RMSE of all candidates (baselines included) in a window.

| City | Best model | Mean RMSE | Win rate | Beats baseline in | Most frequent window winner | Best baseline (mean RMSE) | Beats baseline |
|---|---|---|---|---|---|---|---|
| Ahmedabad | XGBoost | 30.98 | 30% | 50% | Naive (last value) | Naive (last value) (34.63) | yes |
| Bengaluru | ARIMA | 18.38 | 20% | 40% | Seasonal naive (annual) | Seasonal naive (weekly) (21.90) | yes |
| Chennai | XGBoost | 29.54 | 20% | 60% | Prophet | Seasonal naive (weekly) (36.92) | yes |
| Delhi | SARIMA | 58.57 | 30% | 70% | SARIMA | Seasonal naive (weekly) (86.39) | yes |
| Hyderabad | ARIMA | 10.76 | 10% | 50% | Prophet | Naive (last value) (12.14) | yes |
| Lucknow | Prophet | 33.82 | 30% | 70% | Prophet | Seasonal naive (weekly) (54.22) | yes |

### Win rate (share of 10 windows where the model had the lowest RMSE)

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| Naive (last value) | 40% | 20% | 20% | 0% | 10% | 10% |
| Seasonal naive (weekly) | 0% | 0% | 0% | 10% | 0% | 0% |
| Seasonal naive (annual) | 0% | 30% | 10% | 10% | 0% | 10% |
| ARIMA | 20% | 20% | 0% | 20% | 10% | 0% |
| SARIMA | 0% | 0% | 10% | 30% | 20% | 20% |
| Holt-Winters | 0% | 0% | 10% | 10% | 0% | 0% |
| LSTM | 0% | 0% | 0% | 0% | 10% | 0% |
| XGBoost | 30% | 10% | 20% | 10% | 0% | 30% |
| Prophet | 10% | 20% | 30% | 10% | 50% | 30% |

### Beat-baseline rate (share of windows beating that window's best baseline)

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| ARIMA | 40% | 40% | 50% | 70% | 50% | 70% |
| SARIMA | 40% | 40% | 30% | 70% | 50% | 70% |
| Holt-Winters | 0% | 30% | 20% | 20% | 50% | 0% |
| LSTM | 30% | 20% | 40% | 70% | 30% | 70% |
| XGBoost | 50% | 20% | 60% | 40% | 30% | 50% |
| Prophet | 50% | 40% | 30% | 50% | 70% | 70% |

### Mean RMSE across windows

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| Naive (last value) | 34.63 | 22.56 | 39.45 | 86.84 | 12.14 | 56.00 |
| Seasonal naive (weekly) | 38.93 | 21.90 | 36.92 | 86.39 | 13.82 | 54.22 |
| Seasonal naive (annual) | 32.81 | 16.96 | 22.48 | 65.65 | 17.94 | 39.46 |
| ARIMA | 31.39 | 18.38 | 31.28 | 58.70 | 10.76 | 36.19 |
| SARIMA | 31.61 | 18.44 | 31.62 | 58.57 | 10.85 | 35.22 |
| Holt-Winters | 41.43 | 21.51 | 39.92 | 87.95 | 12.18 | 56.58 |
| LSTM | 33.07 | 19.53 | 31.47 | 61.48 | 11.77 | 38.00 |
| XGBoost | 30.98 | 20.11 | 29.54 | 69.48 | 12.44 | 39.34 |
| Prophet | 32.54 | 19.79 | 34.72 | 60.68 | 12.06 | 33.82 |

### Mean rank across windows (1 = best of all candidates)

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| Naive (last value) | 3.4 | 5.3 | 5.3 | 6.1 | 4.1 | 6.5 |
| Seasonal naive (weekly) | 6.3 | 5.8 | 5.8 | 6.6 | 5.6 | 6.7 |
| Seasonal naive (annual) | 8.5 | 4.5 | 5.5 | 5.7 | 8.0 | 5.8 |
| ARIMA | 3.5 | 4.0 | 3.9 | 2.9 | 4.8 | 3.3 |
| SARIMA | 4.0 | 4.0 | 5.0 | 2.7 | 4.4 | 3.5 |
| Holt-Winters | 6.6 | 4.9 | 4.8 | 6.2 | 4.1 | 6.9 |
| LSTM | 4.6 | 5.0 | 4.8 | 3.8 | 5.4 | 3.9 |
| XGBoost | 3.4 | 5.1 | 3.2 | 5.1 | 4.8 | 4.0 |
| Prophet | 4.5 | 4.6 | 5.3 | 4.6 | 3.4 | 3.1 |

### Test windows

| City | Window 0 | Window 1 | Window 2 | Window 3 | Window 4 | Window 5 | Window 6 | Window 7 | Window 8 | Window 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Ahmedabad | w0: 2026-11-29 to 2026-12-28 | w1: 2026-10-15 to 2026-11-13 | w2: 2026-08-31 to 2026-09-29 | w3: 2026-07-17 to 2026-08-15 | w4: 2026-06-02 to 2026-07-01 | w5: 2026-04-18 to 2026-05-17 | w6: 2026-01-30 to 2026-02-28 | w7: 2025-12-31 to 2026-01-29 | w8: 2025-12-01 to 2025-12-30 | w9: 2025-11-01 to 2025-11-30 |
| Bengaluru | w0: 2026-11-29 to 2026-12-28 | w1: 2026-10-15 to 2026-11-13 | w2: 2026-08-31 to 2026-09-29 | w3: 2026-07-17 to 2026-08-15 | w4: 2026-06-02 to 2026-07-01 | w5: 2026-04-18 to 2026-05-17 | w6: 2026-01-30 to 2026-02-28 | w7: 2025-12-31 to 2026-01-29 | w8: 2025-12-01 to 2025-12-30 | w9: 2025-11-01 to 2025-11-30 |
| Chennai | w0: 2026-11-29 to 2026-12-28 | w1: 2026-10-15 to 2026-11-13 | w2: 2026-08-31 to 2026-09-29 | w3: 2026-07-17 to 2026-08-15 | w4: 2026-06-02 to 2026-07-01 | w5: 2026-04-18 to 2026-05-17 | w6: 2026-01-30 to 2026-02-28 | w7: 2025-12-31 to 2026-01-29 | w8: 2025-12-01 to 2025-12-30 | w9: 2025-11-01 to 2025-11-30 |
| Delhi | w0: 2026-11-29 to 2026-12-28 | w1: 2026-10-15 to 2026-11-13 | w2: 2026-08-31 to 2026-09-29 | w3: 2026-07-17 to 2026-08-15 | w4: 2026-06-02 to 2026-07-01 | w5: 2026-04-18 to 2026-05-17 | w6: 2026-01-30 to 2026-02-28 | w7: 2025-12-31 to 2026-01-29 | w8: 2025-12-01 to 2025-12-30 | w9: 2025-11-01 to 2025-11-30 |
| Hyderabad | w0: 2026-11-29 to 2026-12-28 | w1: 2026-10-15 to 2026-11-13 | w2: 2026-08-31 to 2026-09-29 | w3: 2026-07-17 to 2026-08-15 | w4: 2026-06-02 to 2026-07-01 | w5: 2026-04-18 to 2026-05-17 | w6: 2026-01-30 to 2026-02-28 | w7: 2025-12-31 to 2026-01-29 | w8: 2025-12-01 to 2025-12-30 | w9: 2025-11-01 to 2025-11-30 |
| Lucknow | w0: 2026-11-29 to 2026-12-28 | w1: 2026-10-15 to 2026-11-13 | w2: 2026-08-31 to 2026-09-29 | w3: 2026-07-17 to 2026-08-15 | w4: 2026-06-02 to 2026-07-01 | w5: 2026-04-18 to 2026-05-17 | w6: 2026-01-30 to 2026-02-28 | w7: 2025-12-31 to 2026-01-29 | w8: 2025-12-01 to 2025-12-30 | w9: 2025-11-01 to 2025-11-30 |

## Final 30-day hold-out only (window 0, kept for comparison)

| City | Window | Best model | RMSE | MAE | MAPE % | Best baseline (RMSE) | Beats baseline |
|---|---|---|---|---|---|---|---|
| Ahmedabad | 2026-11-29 to 2026-12-28 | XGBoost | 17.89 | 13.61 | 10.1 | Naive (last value) (14.29) | **no** |
| Bengaluru | 2026-11-29 to 2026-12-28 | Prophet | 16.73 | 14.72 | 15.0 | Seasonal naive (annual) (15.04) | **no** |
| Chennai | 2026-11-29 to 2026-12-28 | Prophet | 31.37 | 27.96 | 33.1 | Seasonal naive (annual) (40.67) | yes |
| Delhi | 2026-11-29 to 2026-12-28 | SARIMA | 58.96 | 46.54 | 21.1 | Naive (last value) (61.95) | yes |
| Hyderabad | 2026-11-29 to 2026-12-28 | Prophet | 7.96 | 6.22 | 8.4 | Naive (last value) (8.62) | yes |
| Lucknow | 2026-11-29 to 2026-12-28 | SARIMA | 46.17 | 37.52 | 26.6 | Naive (last value) (48.66) | yes |

### RMSE on the final hold-out

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| Naive (last value) | 14.29 | 31.11 | 46.47 | 61.95 | 8.62 | 48.66 |
| Seasonal naive (weekly) | 19.92 | 35.57 | 58.47 | 73.72 | 10.98 | 71.68 |
| Seasonal naive (annual) | 32.13 | 15.04 | 40.67 | 100.05 | 27.98 | 63.45 |
| ARIMA | 18.81 | 19.39 | 36.98 | 59.04 | 11.20 | 46.52 |
| SARIMA | 18.99 | 18.92 | 39.09 | 58.96 | 12.87 | 46.17 |
| Holt-Winters | 21.46 | 24.90 | 42.27 | 65.70 | 8.17 | 50.39 |
| LSTM | 17.95 | 18.23 | 37.36 | 59.96 | 12.53 | 47.62 |
| XGBoost | 17.89 | 18.66 | 36.82 | 71.49 | 8.93 | 51.28 |
| Prophet | 21.20 | 16.73 | 31.37 | 71.11 | 7.96 | 59.19 |

### LSTM seed spread (std of RMSE across seeds, mean over windows)

| City | Mean seed std of RMSE |
|---|---|
| Ahmedabad | 0.60 |
| Bengaluru | 0.35 |
| Chennai | 1.20 |
| Delhi | 1.76 |
| Hyderabad | 0.76 |
| Lucknow | 0.97 |

## Stationarity (final training series)

| City | Span | Days | Interpolated | ADF p | KPSS p | ADF d | ACF@~7 | ACF@~365 (peak lag) | STL strength m=7 / 365 |
|---|---|---|---|---|---|---|---|---|---|
| Delhi | 2025-02-20 to 2026-12-28 | 677 | 55 | 0.2703 | 0.100 | 1 | 0.87 | nan (-) | 0.04 / nan |
| Bengaluru | 2025-02-20 to 2026-12-28 | 677 | 55 | 0.2779 | 0.084 | 1 | 0.77 | nan (-) | 0.06 / nan |
| Chennai | 2025-02-20 to 2026-12-28 | 677 | 62 | 0.0124 | 0.074 | 0 | 0.66 | nan (-) | 0.00 / nan |
| Hyderabad | 2025-02-20 to 2026-12-28 | 677 | 54 | 0.0435 | 0.010 | 0 | 0.82 | nan (-) | 0.00 / nan |
| Lucknow | 2025-02-20 to 2026-12-28 | 677 | 52 | 0.3808 | 0.100 | 1 | 0.81 | nan (-) | 0.00 / nan |
| Ahmedabad | 2025-02-20 to 2026-12-28 | 677 | 54 | 0.0210 | 0.100 | 0 | 0.78 | nan (-) | 0.08 / nan |

## Issues log

- **Ahmedabad / window 6 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 9 but size of corresponding boolean axis is 30`
- **Ahmedabad / window 7 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Ahmedabad / window 8 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Ahmedabad / window 9 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Bengaluru / window 6 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 9 but size of corresponding boolean axis is 30`
- **Bengaluru / window 7 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Bengaluru / window 8 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Bengaluru / window 9 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Chennai / window 6 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 9 but size of corresponding boolean axis is 30`
- **Chennai / window 7 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Chennai / window 8 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Chennai / window 9 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Delhi / window 6 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 9 but size of corresponding boolean axis is 30`
- **Delhi / window 7 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Delhi / window 8 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Delhi / window 9 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Hyderabad / window 6 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 9 but size of corresponding boolean axis is 30`
- **Hyderabad / window 7 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Hyderabad / window 8 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Hyderabad / window 9 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Lucknow / window 6 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 9 but size of corresponding boolean axis is 30`
- **Lucknow / window 7 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Lucknow / window 8 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Lucknow / window 9 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- Ahmedabad: never beat the baseline in any window: Holt-Winters
- Lucknow: never beat the baseline in any window: Holt-Winters
