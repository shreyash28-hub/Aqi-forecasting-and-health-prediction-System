# Starting the forecast from today's readings: PM2.5 backtest

Rolling one-day-ahead backtest on the live data (2025-12-16 to 2026-12-21, 352 origin days x 6 cities), ARIMA with the 2015-2020 seasonal prior as the base forecaster. Grid search on origins before 2026-06-22 (mean RMSE over days 1-7) preferred `{'w_max': 1.0, 'half': 6.0, 'rho': 0.7}`; the deployed settings are `{'w_max': 1.0, 'half': 6.0, 'rho': 0.7}` (the same for AQI, PM2.5 and NO2; slightly gentler on later days). Scores below are on the later half (the winter smog season is in it), RMSE per forecast day, plain vs nudged with the readings up to the cut-off hour. Day +1 is today: more than half of today's own hours are already known at the cut-off, so that row measures how well they are used; days +2 onwards show how far the correction carries.

### Cut-off 10:00 IST (1014 forecasts)

| Day | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|
| Plain | 12.9 | 16.6 | 18.0 | 18.5 | 18.2 | 18.7 | 19.7 |
| Nudged | 8.0 | 15.5 | 17.9 | 18.5 | 18.2 | 18.7 | 19.7 |
| Change | -38% | -6% | -1% | +0% | +0% | +0% | +0% |

### Cut-off 13:00 IST (1039 forecasts)

| Day | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|
| Plain | 13.0 | 16.7 | 18.3 | 19.0 | 19.2 | 19.5 | 19.8 |
| Nudged | 6.3 | 15.0 | 17.8 | 18.8 | 19.0 | 19.3 | 19.8 |
| Change | -51% | -10% | -3% | -1% | -1% | -1% | -0% |

### Cut-off 18:00 IST (1046 forecasts)

| Day | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|
| Plain | 13.0 | 16.6 | 18.3 | 18.9 | 19.1 | 19.4 | 19.8 |
| Nudged | 5.1 | 14.5 | 17.4 | 18.6 | 18.8 | 19.1 | 19.7 |
| Change | -61% | -13% | -5% | -2% | -2% | -1% | -1% |

### Per city, cut-off 13:00, day +1 and days +1 to +3 (RMSE plain -> nudged)

| City | Day +1 | Days +1 to +3 |
|---|---|---|
| Delhi | 23.2 -> 11.3 | 27.7 -> 22.8 |
| Bengaluru | 6.0 -> 3.4 | 8.4 -> 7.1 |
| Chennai | 11.1 -> 6.5 | 14.8 -> 12.1 |
| Hyderabad | 3.7 -> 2.7 | 5.0 -> 4.4 |
| Lucknow | 13.4 -> 5.2 | 16.7 -> 13.0 |
| Ahmedabad | 10.6 -> 4.7 | 12.8 -> 10.4 |
