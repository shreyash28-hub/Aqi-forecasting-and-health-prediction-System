# NO2 forecasting: evaluation summary

Generated 2026-12-29T09:46:31+00:00. Models fitted on log1p(NO2), scored on the original scale (observed days only). Horizon 30 days. Multi-window: 10 non-overlapping 30-day test windows per city, stepping back 45 days from the end (expanding training window); window 0 is the final hold-out. The windows ending on 2025-11-30, 2025-12-30, 2026-01-29, 2026-02-28 are added so the comparison includes winter. LSTM metrics are the mean of seeds [42, 43, 44]. Data: live CPCB station readings via OpenAQ (src/live_data.py). Models (not baselines) use the 2015-2020 seasonal prior.

## Multi-window results (primary)

Best model = lowest mean RMSE across windows. Win = lowest RMSE of all candidates (baselines included) in a window.

| City | Best model | Mean RMSE | Win rate | Beats baseline in | Most frequent window winner | Best baseline (mean RMSE) | Beats baseline |
|---|---|---|---|---|---|---|---|
| Ahmedabad | XGBoost | 9.24 | 40% | 70% | XGBoost | Seasonal naive (weekly) (10.81) | yes |
| Bengaluru | Holt-Winters | 3.39 | 10% | 20% | Naive (last value) | Naive (last value) (3.01) | **no** |
| Chennai | Holt-Winters | 1.56 | 10% | 40% | XGBoost | Naive (last value) (1.52) | **no** |
| Delhi | Prophet | 9.13 | 20% | 30% | ARIMA | Seasonal naive (weekly) (11.34) | yes |
| Hyderabad | Holt-Winters | 1.68 | 20% | 40% | Seasonal naive (weekly) | Naive (last value) (1.39) | **no** |
| Lucknow | Holt-Winters | 2.74 | 10% | 30% | Prophet | Naive (last value) (2.54) | **no** |

### Win rate (share of 10 windows where the model had the lowest RMSE)

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| Naive (last value) | 0% | 30% | 10% | 0% | 10% | 20% |
| Seasonal naive (weekly) | 0% | 0% | 10% | 20% | 30% | 10% |
| Seasonal naive (annual) | 10% | 20% | 0% | 0% | 0% | 0% |
| ARIMA | 0% | 10% | 10% | 30% | 20% | 10% |
| SARIMA | 0% | 0% | 20% | 10% | 10% | 0% |
| Holt-Winters | 20% | 10% | 10% | 10% | 20% | 10% |
| LSTM | 20% | 20% | 10% | 0% | 10% | 10% |
| XGBoost | 40% | 0% | 20% | 10% | 0% | 20% |
| Prophet | 10% | 10% | 10% | 20% | 0% | 20% |

### Beat-baseline rate (share of windows beating that window's best baseline)

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| ARIMA | 20% | 30% | 20% | 60% | 40% | 30% |
| SARIMA | 20% | 30% | 50% | 40% | 30% | 30% |
| Holt-Winters | 20% | 20% | 40% | 20% | 40% | 30% |
| LSTM | 50% | 40% | 10% | 30% | 20% | 30% |
| XGBoost | 70% | 20% | 20% | 40% | 30% | 40% |
| Prophet | 10% | 20% | 20% | 30% | 10% | 30% |

### Mean RMSE across windows

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| Naive (last value) | 12.26 | 3.01 | 1.52 | 12.83 | 1.39 | 2.54 |
| Seasonal naive (weekly) | 10.81 | 3.19 | 1.78 | 11.34 | 1.42 | 3.26 |
| Seasonal naive (annual) | 9.04 | 3.31 | 3.53 | 12.50 | 3.65 | 4.72 |
| ARIMA | 11.70 | 3.45 | 1.79 | 9.24 | 1.84 | 3.16 |
| SARIMA | 12.32 | 3.51 | 1.68 | 10.19 | 2.10 | 3.17 |
| Holt-Winters | 12.15 | 3.39 | 1.56 | 13.06 | 1.68 | 2.74 |
| LSTM | 11.87 | 3.43 | 1.93 | 10.13 | 2.59 | 5.64 |
| XGBoost | 9.24 | 3.91 | 2.14 | 10.14 | 1.89 | 3.48 |
| Prophet | 13.87 | 3.80 | 1.85 | 9.13 | 2.00 | 3.73 |

### Mean rank across windows (1 = best of all candidates)

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| Naive (last value) | 4.2 | 3.8 | 3.9 | 6.1 | 3.6 | 4.3 |
| Seasonal naive (weekly) | 4.1 | 4.7 | 4.0 | 4.9 | 4.1 | 4.6 |
| Seasonal naive (annual) | 6.0 | 6.3 | 9.0 | 7.8 | 9.0 | 7.3 |
| ARIMA | 5.9 | 4.1 | 4.3 | 3.1 | 4.1 | 4.6 |
| SARIMA | 5.9 | 4.5 | 3.9 | 4.3 | 4.9 | 4.8 |
| Holt-Winters | 4.5 | 4.8 | 4.0 | 5.8 | 3.7 | 4.0 |
| LSTM | 4.1 | 4.4 | 5.3 | 4.4 | 5.9 | 5.7 |
| XGBoost | 2.5 | 5.5 | 5.6 | 4.8 | 4.1 | 4.6 |
| Prophet | 6.6 | 5.8 | 5.0 | 3.3 | 5.6 | 4.4 |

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
| Ahmedabad | 2026-11-29 to 2026-12-28 | XGBoost | 7.82 | 6.31 | 16.6 | Naive (last value) (9.10) | yes |
| Bengaluru | 2026-11-29 to 2026-12-28 | Prophet | 2.62 | 2.01 | 8.0 | Naive (last value) (3.22) | yes |
| Chennai | 2026-11-29 to 2026-12-28 | Prophet | 0.80 | 0.65 | 5.2 | Seasonal naive (weekly) (0.75) | **no** |
| Delhi | 2026-11-29 to 2026-12-28 | Prophet | 7.12 | 6.27 | 13.7 | Seasonal naive (weekly) (9.07) | yes |
| Hyderabad | 2026-11-29 to 2026-12-28 | Holt-Winters | 1.00 | 0.70 | 6.2 | Naive (last value) (1.04) | yes |
| Lucknow | 2026-11-29 to 2026-12-28 | Holt-Winters | 2.16 | 1.87 | 6.9 | Naive (last value) (2.23) | yes |

### RMSE on the final hold-out

| Model | Ahmedabad | Bengaluru | Chennai | Delhi | Hyderabad | Lucknow |
|---|---|---|---|---|---|---|
| Naive (last value) | 9.10 | 3.22 | 1.00 | 13.49 | 1.04 | 2.23 |
| Seasonal naive (weekly) | 11.10 | 3.68 | 0.75 | 9.07 | 1.11 | 9.20 |
| Seasonal naive (annual) | 12.17 | 3.69 | 4.02 | 19.57 | 5.10 | 4.46 |
| ARIMA | 11.43 | 2.67 | 1.06 | 7.36 | 1.65 | 4.60 |
| SARIMA | 15.16 | 2.72 | 0.90 | 10.37 | 1.65 | 3.27 |
| Holt-Winters | 10.55 | 2.70 | 1.20 | 9.91 | 1.00 | 2.16 |
| LSTM | 8.85 | 3.08 | 2.89 | 11.18 | 2.16 | 7.91 |
| XGBoost | 7.82 | 3.63 | 1.98 | 7.44 | 2.31 | 4.93 |
| Prophet | 10.88 | 2.62 | 0.80 | 7.12 | 1.66 | 10.70 |

### LSTM seed spread (std of RMSE across seeds, mean over windows)

| City | Mean seed std of RMSE |
|---|---|
| Ahmedabad | 0.48 |
| Bengaluru | 0.11 |
| Chennai | 0.16 |
| Delhi | 0.24 |
| Hyderabad | 0.15 |
| Lucknow | 0.44 |

## Stationarity (final training series)

| City | Span | Days | Interpolated | ADF p | KPSS p | ADF d | ACF@~7 | ACF@~365 (peak lag) | STL strength m=7 / 365 |
|---|---|---|---|---|---|---|---|---|---|
| Delhi | 2025-02-19 to 2026-12-28 | 678 | 49 | 0.3985 | 0.030 | 1 | 0.83 | nan (-) | 0.10 / nan |
| Bengaluru | 2025-02-19 to 2026-12-28 | 678 | 57 | 0.0279 | 0.096 | 0 | 0.80 | nan (-) | 0.07 / nan |
| Chennai | 2025-02-19 to 2026-12-28 | 678 | 57 | 0.0685 | 0.014 | 1 | 0.71 | nan (-) | 0.08 / nan |
| Hyderabad | 2025-02-19 to 2026-12-28 | 678 | 49 | 0.1117 | 0.010 | 1 | 0.49 | nan (-) | 0.10 / nan |
| Lucknow | 2025-02-19 to 2026-12-28 | 678 | 48 | 0.0011 | 0.010 | 0 | 0.72 | nan (-) | 0.10 / nan |
| Ahmedabad | 2025-02-19 to 2026-12-28 | 678 | 49 | 0.0345 | 0.100 | 0 | 0.79 | nan (-) | 0.08 / nan |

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
