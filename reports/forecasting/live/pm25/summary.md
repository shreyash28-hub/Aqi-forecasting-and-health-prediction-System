# PM2.5 forecasting: evaluation summary

Generated 2026-12-29T09:39:49+00:00. Models fitted on log1p(PM2.5), scored on the original scale (observed days only). Horizon 30 days. Multi-window: 10 non-overlapping 30-day test windows per city, stepping back 45 days from the end (expanding training window); window 0 is the final hold-out. The windows ending on 2025-11-30, 2025-12-30, 2026-01-29, 2026-02-28 are added so the comparison includes winter. LSTM metrics are the mean of seeds [42, 43, 44]. Data: live CPCB station readings via OpenAQ (src/live_data.py). Models (not baselines) use the 2015-2020 seasonal prior.

## Multi-window results (primary)

Best model = lowest mean RMSE across windows. Win = lowest RMSE of all candidates (baselines included) in a window.

| City | Best model | Mean RMSE | Win rate | Beats baseline in | Most frequent window winner | Best baseline (mean RMSE) | Beats baseline |
|---|---|---|---|---|---|---|---|
| Ahmedabad | ARIMA | 14.01 | 30% | 50% | ARIMA | Naive (last value) (18.58) | yes |
| Bengaluru | XGBoost | 8.70 | 30% | 60% | XGBoost | Naive (last value) (12.29) | yes |
| Chennai | LSTM | 15.52 | 20% | 70% | XGBoost | Seasonal naive (weekly) (20.07) | yes |
| Delhi | Prophet | 40.47 | 20% | 80% | SARIMA | Seasonal naive (weekly) (58.75) | yes |
| Hyderabad | XGBoost | 6.00 | 10% | 60% | Prophet | Naive (last value) (6.99) | yes |
| Lucknow | Prophet | 18.17 | 30% | 80% | XGBoost | Seasonal naive (weekly) (24.23) | yes |

### Win rate (share of 10 windows where the model had the lowest RMSE)

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| Naive (last value) | 20% | 10% | 10% | 0% | 10% | 0% |
| Seasonal naive (weekly) | 10% | 0% | 10% | 0% | 0% | 0% |
| Seasonal naive (annual) | 0% | 20% | 0% | 0% | 0% | 0% |
| ARIMA | 30% | 10% | 10% | 0% | 10% | 10% |
| SARIMA | 20% | 10% | 0% | 50% | 0% | 20% |
| Holt-Winters | 0% | 0% | 0% | 0% | 10% | 0% |
| LSTM | 10% | 10% | 20% | 0% | 0% | 10% |
| XGBoost | 10% | 30% | 40% | 30% | 10% | 30% |
| Prophet | 0% | 10% | 10% | 20% | 60% | 30% |

### Beat-baseline rate (share of windows beating that window's best baseline)

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| ARIMA | 50% | 70% | 40% | 70% | 50% | 80% |
| SARIMA | 50% | 70% | 40% | 80% | 50% | 80% |
| Holt-Winters | 20% | 20% | 10% | 40% | 50% | 20% |
| LSTM | 50% | 60% | 70% | 80% | 50% | 80% |
| XGBoost | 10% | 60% | 60% | 50% | 60% | 70% |
| Prophet | 60% | 50% | 50% | 80% | 70% | 80% |

### Mean RMSE across windows

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| Naive (last value) | 18.58 | 12.29 | 23.08 | 58.89 | 6.99 | 26.20 |
| Seasonal naive (weekly) | 19.49 | 12.62 | 20.07 | 58.75 | 7.43 | 24.23 |
| Seasonal naive (annual) | 20.24 | 8.60 | 15.00 | 44.67 | 8.94 | 22.45 |
| ARIMA | 14.01 | 8.90 | 17.37 | 40.67 | 6.14 | 19.37 |
| SARIMA | 14.27 | 8.91 | 17.30 | 40.61 | 6.35 | 19.30 |
| Holt-Winters | 19.47 | 11.95 | 22.43 | 50.16 | 6.42 | 25.49 |
| LSTM | 15.13 | 9.40 | 15.52 | 41.34 | 6.63 | 21.28 |
| XGBoost | 19.75 | 8.70 | 15.83 | 42.79 | 6.00 | 19.02 |
| Prophet | 15.21 | 9.35 | 15.53 | 40.47 | 7.16 | 18.17 |

### Mean rank across windows (1 = best of all candidates)

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| Naive (last value) | 4.5 | 6.2 | 5.2 | 6.5 | 5.2 | 6.7 |
| Seasonal naive (weekly) | 6.0 | 6.7 | 6.0 | 6.9 | 6.4 | 6.2 |
| Seasonal naive (annual) | 8.7 | 4.5 | 7.3 | 7.3 | 7.2 | 7.8 |
| ARIMA | 2.8 | 3.2 | 5.5 | 3.1 | 4.0 | 3.1 |
| SARIMA | 2.5 | 3.4 | 5.3 | 2.7 | 4.4 | 2.9 |
| Holt-Winters | 5.4 | 6.7 | 5.1 | 5.5 | 3.9 | 6.8 |
| LSTM | 4.5 | 3.8 | 3.2 | 3.6 | 5.5 | 4.1 |
| XGBoost | 6.6 | 4.4 | 2.8 | 4.8 | 4.5 | 3.6 |
| Prophet | 3.9 | 4.3 | 3.9 | 3.9 | 3.2 | 3.3 |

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
| Ahmedabad | 2026-11-29 to 2026-12-28 | SARIMA | 9.18 | 7.33 | 14.7 | Naive (last value) (10.18) | yes |
| Bengaluru | 2026-11-29 to 2026-12-28 | ARIMA | 9.76 | 8.62 | 21.7 | Seasonal naive (annual) (8.39) | **no** |
| Chennai | 2026-11-29 to 2026-12-28 | XGBoost | 16.99 | 14.84 | 49.8 | Naive (last value) (19.34) | yes |
| Delhi | 2026-11-29 to 2026-12-28 | SARIMA | 43.18 | 36.27 | 32.1 | Naive (last value) (50.72) | yes |
| Hyderabad | 2026-11-29 to 2026-12-28 | Prophet | 3.98 | 3.05 | 8.9 | Naive (last value) (5.17) | yes |
| Lucknow | 2026-11-29 to 2026-12-28 | XGBoost | 21.90 | 16.89 | 25.9 | Naive (last value) (24.50) | yes |

### RMSE on the final hold-out

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| Naive (last value) | 10.18 | 10.44 | 19.34 | 50.72 | 5.17 | 24.50 |
| Seasonal naive (weekly) | 11.09 | 20.40 | 30.16 | 59.35 | 6.03 | 29.19 |
| Seasonal naive (annual) | 16.67 | 8.39 | 23.44 | 91.79 | 12.19 | 29.72 |
| ARIMA | 9.18 | 9.76 | 21.76 | 43.29 | 5.39 | 22.38 |
| SARIMA | 9.18 | 9.80 | 21.52 | 43.18 | 6.75 | 22.39 |
| Holt-Winters | 10.50 | 10.91 | 18.42 | 43.53 | 4.07 | 23.42 |
| LSTM | 11.11 | 9.91 | 18.91 | 44.71 | 6.45 | 22.72 |
| XGBoost | 10.63 | 10.78 | 16.99 | 55.96 | 10.10 | 21.90 |
| Prophet | 9.75 | 9.82 | 19.19 | 45.30 | 3.98 | 25.03 |

### LSTM seed spread (std of RMSE across seeds, mean over windows)

| City | Mean seed std of RMSE |
|---|---|
| Ahmedabad | 0.71 |
| Bengaluru | 0.15 |
| Chennai | 0.32 |
| Delhi | 0.62 |
| Hyderabad | 0.27 |
| Lucknow | 0.99 |

## Stationarity (final training series)

| City | Span | Days | Interpolated | ADF p | KPSS p | ADF d | ACF@~7 | ACF@~365 (peak lag) | STL strength m=7 / 365 |
|---|---|---|---|---|---|---|---|---|---|
| Delhi | 2025-02-19 to 2026-12-28 | 678 | 49 | 0.3342 | 0.100 | 1 | 0.84 | nan (-) | 0.16 / nan |
| Bengaluru | 2025-02-19 to 2026-12-28 | 678 | 51 | 0.2620 | 0.090 | 1 | 0.77 | nan (-) | 0.00 / nan |
| Chennai | 2025-02-19 to 2026-12-28 | 678 | 62 | 0.0220 | 0.095 | 0 | 0.67 | nan (-) | 0.01 / nan |
| Hyderabad | 2025-02-19 to 2026-12-28 | 678 | 49 | 0.0284 | 0.012 | 0 | 0.78 | nan (-) | 0.06 / nan |
| Lucknow | 2025-02-19 to 2026-12-28 | 678 | 48 | 0.2552 | 0.100 | 1 | 0.76 | nan (-) | 0.03 / nan |
| Ahmedabad | 2025-02-19 to 2026-12-28 | 678 | 50 | 0.0070 | 0.100 | 0 | 0.73 | nan (-) | 0.06 / nan |

## Issues log

- **Ahmedabad / window 6 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 10 but size of corresponding boolean axis is 30`
- **Ahmedabad / window 7 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Ahmedabad / window 8 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Ahmedabad / window 9 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Bengaluru / window 6 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 10 but size of corresponding boolean axis is 30`
- **Bengaluru / window 7 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Bengaluru / window 8 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Bengaluru / window 9 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Chennai / window 6 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 10 but size of corresponding boolean axis is 30`
- **Chennai / window 7 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Chennai / window 8 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Chennai / window 9 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Delhi / window 6 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 10 but size of corresponding boolean axis is 30`
- **Delhi / window 7 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Delhi / window 8 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Delhi / window 9 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Hyderabad / window 6 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 10 but size of corresponding boolean axis is 30`
- **Hyderabad / window 7 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Hyderabad / window 8 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Hyderabad / window 9 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Lucknow / window 6 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 10 but size of corresponding boolean axis is 30`
- **Lucknow / window 7 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Lucknow / window 8 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
- **Lucknow / window 9 / Seasonal naive (annual)** failed: `IndexError: boolean index did not match indexed array along axis 0; size of axis is 0 but size of corresponding boolean axis is 30`
