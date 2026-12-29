"""CPCB National AQI: pollutant sub-indices and the overall index.

``daily_aqi_from_hourly`` reproduces how ``city_day.csv``'s AQI was built: hourly
sub-indices from 24-hour rolling means (PM2.5, PM10, NOx, SO2, NH3) and 8-hour
rolling maxima (CO, O3), overall hourly AQI = max sub-index, daily AQI = mean of
the hourly values. For single-station cities (Ahmedabad) this matches the
published daily AQI exactly (all 1,334 comparable days within +/-1).

Breakpoints follow the CPCB National Air Quality Index (2014). Above the top
breakpoint the last band is extended linearly, which is the same convention used
to build ``city_day.csv`` (its AQI goes above 500 in several cities).

Rules applied, as in CPCB:
* AQI = max of the available sub-indices.
* At least 3 sub-indices must be available, one of which is PM2.5 or PM10;
  otherwise AQI is undefined (NaN).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# (concentration breakpoints, index breakpoints) per pollutant.
# Units: mg/m3 for CO, ug/m3 for the rest.
_INDEX_BP = [0, 50, 100, 200, 300, 400, 500]
BREAKPOINTS = {
    "PM2.5": [0, 30, 60, 90, 120, 250, 380],
    "PM10": [0, 50, 100, 250, 350, 430, 510],
    "NO2": [0, 40, 80, 180, 280, 400, 520],
    "SO2": [0, 40, 80, 380, 800, 1600, 2400],
    "NH3": [0, 200, 400, 800, 1200, 1800, 2400],
    "CO": [0, 1.0, 2.0, 10, 17, 34, 51],
    "O3": [0, 50, 100, 168, 208, 748, 1288],
}
ROLLING_MEAN_24H = ("PM2.5", "PM10", "NOx", "SO2", "NH3")
ROLLING_MAX_8H = ("CO", "O3")
# city_day.csv derives the NO2 sub-index from the NOx column.
SOURCE_COLUMN = {"NO2": "NOx"}
PM = ("PM2.5", "PM10")


def sub_index(conc: pd.Series, pollutant: str) -> pd.Series:
    """Piecewise-linear sub-index; the top band is extrapolated linearly."""
    x = conc.to_numpy(dtype=float)
    bp = np.array(BREAKPOINTS[pollutant], dtype=float)
    ib = np.array(_INDEX_BP, dtype=float)
    out = np.interp(x, bp, ib)
    top = x > bp[-2]
    slope = (ib[-1] - ib[-2]) / (bp[-1] - bp[-2])
    out[top] = ib[-2] + (x[top] - bp[-2]) * slope
    out[np.isnan(x)] = np.nan
    return pd.Series(out, index=conc.index, name=f"{pollutant}_SI")


def sub_indices(df: pd.DataFrame, exclude: tuple[str, ...] = ()) -> pd.DataFrame:
    return pd.concat([sub_index(df[SOURCE_COLUMN.get(p, p)], p)
                      for p in BREAKPOINTS if p not in exclude], axis=1)


def compute_aqi(df: pd.DataFrame, exclude: tuple[str, ...] = ()) -> pd.Series:
    """Overall AQI from a frame of pollutant columns; ``exclude`` drops pollutants (e.g. CO)."""
    si = sub_indices(df, exclude)
    valid = (si.notna().sum(axis=1) >= 3) & si[[f"{p}_SI" for p in PM]].notna().any(axis=1)
    return si.max(axis=1).where(valid).rename("AQI")


def hourly_aqi(hourly: pd.DataFrame, exclude: tuple[str, ...] = ()) -> pd.Series:
    """Hourly AQI from hourly concentrations (``Datetime`` + pollutant columns)."""
    h = hourly.set_index("Datetime").sort_index().asfreq("h")
    agg = pd.DataFrame(index=h.index)
    for col in ROLLING_MEAN_24H:
        agg[col] = h[col].rolling(24, min_periods=16).mean()
    for col in ROLLING_MAX_8H:
        agg[col] = h[col].rolling(8, min_periods=1).max()
    return compute_aqi(agg, exclude)


def station_aqi(hourly: pd.DataFrame) -> pd.Series:
    """One station's hourly AQI the way CPCB's published figures work out (2025-2026).

    Every hourly reading is turned into a sub-index first, capped at 500, and the sub-indices are
    then averaged: over 24 hours for PM2.5, PM10, NO2 and SO2, over 8 hours for CO and O3. The AQI
    is the largest. The textbook order (average the concentration, then look up its index) reads
    10-30 points higher in polluted weeks, because the index scale flattens above 300. Checked
    against CPCB's own station values: median difference 1.5 points instead of 4.6
    (``reports/live_aqi_vs_cpcb.md``). ``hourly_aqi`` above stays as it is: it reproduces the
    2015-2020 dataset.

    ``hourly`` has hourly rows and any of the pollutant columns; at least 16 of 24 hours (6 of 8),
    three pollutants, and PM2.5 or PM10 are needed, as in CPCB's rules."""
    si = {}
    for p in ("PM2.5", "PM10", "NO2", "SO2", "CO", "O3"):
        if p in hourly:
            window, need = (8, 6) if p in ROLLING_MAX_8H else (24, 16)
            si[p] = sub_index(hourly[p], p).clip(upper=500).rolling(window, min_periods=need).mean()
    si = pd.DataFrame(si, index=hourly.index)
    has_pm = si[[p for p in PM if p in si]].notna().any(axis=1)
    return si.max(axis=1).where(has_pm & (si.notna().sum(axis=1) >= 3)).rename("AQI")


# How much hourly readings vary around a city's daily mean, over the day and between stations
# (standard deviation of the log). 0.4-0.5 fits all the cities measured (Delhi, Hyderabad, Bengaluru, Chennai).
HOURLY_SPREAD = 0.45


def city_sub_index(conc: pd.Series, pollutant: str) -> pd.Series:
    """The city sub-index a daily mean concentration usually goes with, under CPCB's averaging.

    CPCB averages the index of each hourly reading (``station_aqi``), and the index flattens at
    high concentrations, so a day with a mean of 145 ug/m3 of PM2.5 comes out near 300, not at the
    319 of the breakpoint table. This averages the table over the usual spread of hourly readings.
    On measured Delhi days above 80 ug/m3 the table reads 23 points too high; this, about 0."""
    z, w = np.polynomial.hermite_e.hermegauss(21)
    x = conc.to_numpy(dtype=float)
    out = sum(wi * np.minimum(sub_index(pd.Series(x * np.exp(HOURLY_SPREAD * zi - HOURLY_SPREAD ** 2 / 2)),
                                        pollutant).to_numpy(), 500) for zi, wi in zip(z, w / w.sum()))
    return pd.Series(out, index=conc.index, name=f"{pollutant}_SI")


def floor_to_pollutants(forecast: pd.DataFrame, skip: tuple[str, ...] = ()) -> tuple[pd.DataFrame, int]:
    """Raise each day's forecast AQI to at least the sub-index its PM2.5 and NO2 forecasts imply
    (``city_sub_index``).

    AQI is the largest pollutant sub-index, so it can never be below them. The AQI, PM2.5 and
    NO2 forecasts come from separate models, though, and can disagree: in the winter test
    Delhi's PM2.5 forecast implied a higher AQI than the AQI forecast on 101 of 120 days. The
    other pollutants are not forecast, so the AQI forecast still carries them. ``forecast``
    has an ``aqi`` column and optionally ``pm25`` / ``no2``. Returns the adjusted copy and
    how many days were raised.

    ``skip`` leaves out pollutant columns (``"pm25"``, ``"no2"``). ``src.api.services.load_air``
    floors the raw model forecast, applies today's readings (``src.nowcast.apply_signals``), then
    floors again skipping any pollutant that had no reading today while AQI did: that
    pollutant's forecast is stale, and must not override an AQI correction made from real
    station data. When both were corrected from readings, the floor holds as usual.
    """
    floor = pd.Series(np.nan, index=forecast.index)
    for col, pollutant in (("pm25", "PM2.5"), ("no2", "NO2")):
        if col in forecast and col not in skip:
            floor = np.fmax(floor, city_sub_index(forecast[col].astype(float), pollutant))
    raised = floor > forecast["aqi"]
    out = forecast.copy()
    out.loc[raised, "aqi"] = floor[raised]
    return out, int(raised.sum())


def daily_aqi_from_hourly(hourly: pd.DataFrame, exclude: tuple[str, ...] = ()) -> pd.Series:
    """Daily AQI for one city from its ``city_hour.csv`` rows (``Datetime`` + pollutant columns)."""
    return hourly_aqi(hourly, exclude).resample("D").mean().round()
