# Starting the forecast from today's readings: NO2 backtest

Rolling one-day-ahead backtest on the live data (2025-12-16 to 2026-12-21, 352 origin days x 6 cities), ARIMA with the 2015-2020 seasonal prior as the base forecaster. Grid search on origins before 2026-06-22 (mean RMSE over days 1-7) preferred `{'w_max': 1.0, 'half': 12.0, 'rho': 0.85}`; the deployed settings are `{'w_max': 1.0, 'half': 6.0, 'rho': 0.7}` (the same for AQI, PM2.5 and NO2; slightly gentler on later days). Scores below are on the later half (the winter smog season is in it), RMSE per forecast day, plain vs nudged with the readings up to the cut-off hour. Day +1 is today: more than half of today's own hours are already known at the cut-off, so that row measures how well they are used; days +2 onwards show how far the correction carries.

### Cut-off 10:00 IST (1017 forecasts)

| Day | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|
| Plain | 2.6 | 3.5 | 3.9 | 4.3 | 4.4 | 4.7 | 4.9 |
| Nudged | 1.7 | 3.2 | 3.8 | 4.2 | 4.4 | 4.6 | 4.8 |
| Change | -34% | -9% | -4% | -1% | -1% | -1% | -1% |

### Cut-off 13:00 IST (1044 forecasts)

| Day | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|
| Plain | 2.6 | 3.5 | 4.0 | 4.3 | 4.5 | 4.7 | 4.9 |
| Nudged | 2.0 | 3.3 | 3.9 | 4.3 | 4.5 | 4.7 | 4.9 |
| Change | -24% | -6% | -3% | -1% | -0% | -1% | -0% |

### Cut-off 18:00 IST (1051 forecasts)

| Day | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|
| Plain | 2.6 | 3.5 | 4.0 | 4.3 | 4.5 | 4.7 | 4.9 |
| Nudged | 2.0 | 3.3 | 3.9 | 4.3 | 4.5 | 4.7 | 4.9 |
| Change | -24% | -7% | -3% | -1% | -0% | -0% | -0% |

### Per city, cut-off 13:00, day +1 and days +1 to +3 (RMSE plain -> nudged)

| City | Day +1 | Days +1 to +3 |
|---|---|---|
| Delhi | 4.0 -> 2.4 | 5.1 -> 4.2 |
| Bengaluru | 1.6 -> 1.2 | 2.0 -> 1.7 |
| Chennai | 0.6 -> 0.3 | 0.8 -> 0.7 |
| Hyderabad | 0.8 -> 0.5 | 1.0 -> 0.8 |
| Lucknow | 1.4 -> 0.6 | 2.0 -> 1.6 |
| Ahmedabad | 4.4 -> 3.9 | 5.7 -> 5.6 |
