# Starting the forecast from today's readings: AQI backtest

Rolling one-day-ahead backtest on the live data (2025-12-17 to 2026-12-21, 343 origin days x 6 cities), ARIMA with the 2015-2020 seasonal prior as the base forecaster. Grid search on origins before 2026-06-20 (mean RMSE over days 1-7) preferred `{'w_max': 1.0, 'half': 3.0, 'rho': 0.85}`; the deployed settings are `{'w_max': 1.0, 'half': 6.0, 'rho': 0.7}` (the same for AQI, PM2.5 and NO2; slightly gentler on later days). Scores below are on the later half (the winter smog season is in it), RMSE per forecast day, plain vs nudged with the readings up to the cut-off hour. Day +1 is today: more than half of today's own hours are already known at the cut-off, so that row measures how well they are used; days +2 onwards show how far the correction carries.

### Cut-off 10:00 IST (1011 forecasts)

| Day | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|
| Plain | 19.1 | 27.9 | 31.8 | 32.7 | 32.2 | 32.2 | 32.4 |
| Nudged | 9.8 | 24.5 | 30.5 | 32.5 | 32.0 | 32.0 | 32.3 |
| Change | -49% | -12% | -4% | -1% | -1% | -1% | -0% |

### Cut-off 13:00 IST (1013 forecasts)

| Day | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|
| Plain | 19.1 | 27.9 | 31.8 | 32.7 | 32.2 | 32.2 | 32.4 |
| Nudged | 8.2 | 23.8 | 30.2 | 32.4 | 32.0 | 31.9 | 32.3 |
| Change | -57% | -15% | -5% | -1% | -1% | -1% | -0% |

### Cut-off 18:00 IST (1028 forecasts)

| Day | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|
| Plain | 19.1 | 28.2 | 31.9 | 32.6 | 32.1 | 32.1 | 32.4 |
| Nudged | 5.8 | 22.9 | 29.8 | 32.2 | 31.8 | 31.7 | 32.3 |
| Change | -70% | -19% | -7% | -1% | -1% | -1% | -0% |

### Per city, cut-off 13:00, day +1 and days +1 to +3 (RMSE plain -> nudged)

| City | Day +1 | Days +1 to +3 |
|---|---|---|
| Delhi | 33.4 -> 14.2 | 45.6 -> 36.3 |
| Bengaluru | 10.6 -> 4.5 | 15.0 -> 11.9 |
| Chennai | 16.5 -> 7.4 | 24.4 -> 19.4 |
| Hyderabad | 5.8 -> 2.2 | 8.4 -> 6.4 |
| Lucknow | 19.9 -> 8.4 | 27.6 -> 21.4 |
| Ahmedabad | 16.1 -> 7.1 | 20.0 -> 15.5 |
