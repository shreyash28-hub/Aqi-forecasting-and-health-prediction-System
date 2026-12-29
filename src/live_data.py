"""Daily city AQI and pollutants from the live OpenAQ station downloads (Feb 2025 onwards).

Input: ``data/openaq/archive/<City>/<station>_<param>/<YYYY-MM>.csv``, written by
``scripts/download_openaq_archive.py``: hourly readings of every station CPCB counts in the
city (``data/openaq/stations.json``).
Output: ``data/processed/live_city_day.csv`` with one row per city and day.

How the daily values are built
------------------------------
* Units: OpenAQ labels the CPCB gas readings "ppb", but they are CPCB's own units
  (ug/m3, and mg/m3 for CO). CO medians are 0.3-1.3, which is impossible in ppb
  (ambient CO is hundreds of ppb) and matches city_day.csv's 0.6-1.2 mg/m3. NO2 and
  SO2 also match city_day.csv levels as ug/m3. So those need no conversion.
  In December 2026 OpenAQ relabelled the sensors (their whole history) to ug/m3 and
  multiplied CO by 1,000; the other values did not change. CO rows labelled ug/m3 are
  therefore divided by 1,000, and a CO file whose typical value is still impossible
  (above ``CO_MAX_MEDIAN``) is ignored: a few leftovers under the cap would otherwise
  set the AQI on their own.
* Cleaning per station: negative readings, values above ``MAX_VALUE`` and runs of
  ``STUCK_HOURS`` or more identical hourly readings (a stuck sensor) are dropped, and
  so are hours where PM2.5 reads above PM10 (physically impossible; 0-7% of hours).
* Cleaning across stations: a station's day is dropped for a pollutant when it reads
  far above the city's other stations (``OUTLIER_RATIO``/``OUTLIER_MARGIN``). This
  catches e.g. Chennai Manali's O3 sensor pinned at 500 ug/m3 in Sep 2026.
* Stamps are converted to Indian time (UTC+5:30), so days run midnight to midnight
  IST as in the CPCB bulletins.
* City AQI = the plain mean of the stations' own AQIs (``src.aqi.station_aqi``), which is how
  CPCB gets a city's figure: its published city value equals the mean of its published station
  values. Averaging concentrations first, over 4 stations, read 35 points too high in Delhi's
  winter. Evidence: ``reports/live_aqi_vs_cpcb.md``.
* Stations opening, closing or dropping out: CPCB averages whatever reports, and a corrected
  average (weighting for which stations are missing) was no closer to its figures, so the plain
  mean is used. Hours when fewer than ``MIN_STATION_SHARE`` of the recently active stations
  report are left empty: a handful of stations is not the city.
* City hourly concentration = mean over the same stations.
* Daily AQI = mean of the hourly AQI, kept only if at least ``MIN_HOURS`` hours have
  an AQI. Daily pollutant values are 24-hour means under the same rule.
* CO is included for every city, Ahmedabad too: its live CO sensors read normally
  (median 0.5-0.7 mg/m3), unlike the faulty 2015-2020 one.

Daily refresh: ``python -m src.live_data --recent`` rebuilds only the last few days from
``data/openaq/recent/`` (``src.openaq.fetch_recent``) and merges them into the saved file,
so a server without the full download can keep it current. The first day of the recent
window has no 24-hour history behind it and today is incomplete, so only the days in
between are merged; a day with no new reading keeps its saved value.

Usage::

    python -m src.live_data           # rebuild data/processed/live_city_day.csv from the full download
    python -m src.live_data --recent  # merge the last few days from data/openaq/recent/
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.aqi import station_aqi
from src.data_loader import CITIES, DATA_DIR, clean_series

RAW_DIR = DATA_DIR / "openaq" / "archive"
RECENT_DIR = DATA_DIR / "openaq" / "recent"
OUT_PATH = DATA_DIR / "processed" / "live_city_day.csv"
# The all-station daily history to 28 Dec 2026, committed so that a refresh can never merge onto the
# older history built from 4 stations per city (see ``_usable_history``).
HISTORY_PATH = DATA_DIR / "openaq" / "history.csv"

# OpenAQ parameter -> city_day.csv column
COLUMNS = {"pm25": "PM2.5", "pm10": "PM10", "no2": "NO2", "so2": "SO2", "co": "CO", "o3": "O3"}
MAX_VALUE = {"PM2.5": 1000, "PM10": 1500, "NO2": 1000, "SO2": 1000, "CO": 50, "O3": 1000}
CO_MAX_MEDIAN = 20             # mg/m3; real medians are 0.3-2, so a higher one means wrong units
STUCK_HOURS = 12
PM_MARGIN = 5                 # ug/m3 of tolerance before PM2.5 > PM10 counts as an error
# A station-day is an outlier above max(ratio x, margin +) the other stations' median.
OUTLIER_RATIO = 4
OUTLIER_MARGIN = {"PM2.5": 60, "PM10": 100, "NO2": 40, "SO2": 40, "CO": 1.5, "O3": 60}
MIN_HOURS = 16
MIN_STATION_SHARE = 1 / 3      # of the stations active in the last ACTIVE_DAYS, else the hour is left empty
ACTIVE_DAYS = 14
IST = pd.Timedelta(hours=5, minutes=30)


def _drop_stuck(s: pd.Series) -> pd.Series:
    """NaN out runs of ``STUCK_HOURS`` or more identical consecutive hourly readings."""
    run_id = (s != s.shift()).cumsum()
    run_len = s.groupby(run_id).transform("size")
    return s.mask(run_len >= STUCK_HOURS)


def _co_in_mg(values: pd.Series, units: pd.Series, folder: Path) -> pd.Series:
    """CO readings in mg/m3 whichever way OpenAQ labels them (see the module docstring)."""
    # the micro sign has two Unicode forms
    micro = units.astype(str).str.replace("\u03bc", "\u00b5").str.startswith("\u00b5g")
    values = values.where(~micro, values / 1000)
    if values.median() > CO_MAX_MEDIAN:
        print(f"WARNING {folder.parent.name}/{folder.name}: CO median {values.median():.0f} is impossible in "
              "mg/m3 (units changed?); CO ignored for this station")
        return values * np.nan
    return values


def load_station_hourly(folder: Path) -> pd.Series:
    """One sensor's cleaned hourly readings, indexed by IST hour."""
    col = COLUMNS[folder.name.split("_", 1)[1]]
    columns = ["datetime_utc", "value", "units"]
    frames = [pd.read_csv(f, usecols=columns) for f in sorted(folder.glob("*.csv"))]
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=columns)
    if df.empty:
        return pd.Series(dtype=float, index=pd.DatetimeIndex([]), name=col)
    stamp = (pd.to_datetime(df["datetime_utc"], utc=True).dt.tz_localize(None) + IST).dt.floor("h")
    values = df["value"].astype(float)
    if col == "CO":
        values = _co_in_mg(values, df["units"], folder)
    s = pd.Series(values.to_numpy(), index=stamp).groupby(level=0).mean()
    s = s.asfreq("h")
    s = s.where((s >= 0) & (s <= MAX_VALUE[col]))
    return _drop_stuck(s).rename(col)


def load_station(city: str, station: str, raw: Path | None = None) -> pd.DataFrame:
    """One station's cleaned hourly pollutants. Hours with PM2.5 above PM10 are dropped
    for both: PM2.5 is part of PM10, so one of the two sensors is wrong."""
    cols = [load_station_hourly(f) for f in sorted(((raw or RAW_DIR) / city).glob(f"{station}_*"))
            if f.name.split("_", 1)[1] in COLUMNS]
    df = pd.concat(cols, axis=1, sort=True)
    if {"PM2.5", "PM10"} <= set(df):
        bad = df["PM2.5"] > df["PM10"] + PM_MARGIN
        df.loc[bad, ["PM2.5", "PM10"]] = np.nan
    return df


def _drop_outlier_days(stations: dict[str, pd.Series], col: str) -> dict[str, pd.Series]:
    """Drop a station's day when it reads far above the other stations in the city
    (a saturated or drifting sensor, e.g. an O3 sensor pinned at 500)."""
    daily = pd.DataFrame({k: s.resample("D").mean() for k, s in stations.items()})
    out = {}
    for k, s in stations.items():
        others = daily.drop(columns=k).median(axis=1)
        limit = np.maximum(others * OUTLIER_RATIO, others + OUTLIER_MARGIN[col])
        bad_days = daily.index[daily[k] > limit]
        out[k] = s.mask(s.index.normalize().isin(bad_days))
    return out


def city_stations(city: str, raw: Path | None = None) -> dict[str, pd.DataFrame]:
    """Every station's cleaned hourly pollutants, outlier days dropped, on one shared hourly index."""
    raw = raw or RAW_DIR
    ids = sorted({f.name.split("_", 1)[0] for f in (raw / city).iterdir() if f.is_dir()})
    stations = {sid: df for sid in ids if not (df := load_station(city, sid, raw)).empty}
    if not stations:
        return {}
    hours = pd.date_range(min(d.index[0] for d in stations.values()), max(d.index[-1] for d in stations.values()), freq="h")
    stations = {sid: df.reindex(hours) for sid, df in stations.items()}
    for col in COLUMNS.values():
        kept = _drop_outlier_days({sid: df[col] for sid, df in stations.items() if col in df}, col)
        for sid, s in kept.items():
            stations[sid][col] = s
    return stations


def _city_mean(per_station: pd.DataFrame) -> pd.Series:
    """Mean over stations (columns), empty where too few of the recently active ones report."""
    n = per_station.notna().sum(axis=1)
    active = per_station.notna().rolling(24 * ACTIVE_DAYS, min_periods=1).max().sum(axis=1)
    return per_station.mean(axis=1).where(n >= MIN_STATION_SHARE * active)


def city_hourly_aqi(city: str, raw: Path | None = None) -> tuple[pd.Series, pd.DataFrame, pd.DataFrame]:
    """Hourly AQI, hourly concentrations and station counts for one city (IST hours)."""
    stations = city_stations(city, raw)
    aqi = _city_mean(pd.DataFrame({sid: station_aqi(df) for sid, df in stations.items()})).rename("AQI")
    conc, counts = {}, {}
    for col in COLUMNS.values():
        per_station = pd.DataFrame({sid: df[col] for sid, df in stations.items() if col in df}, index=aqi.index)
        if per_station.shape[1]:
            conc[col], counts[col] = _city_mean(per_station), per_station.notna().sum(axis=1)
    return aqi, pd.DataFrame(conc, index=aqi.index), pd.DataFrame(counts, index=aqi.index)


def city_daily(city: str, raw: Path | None = None) -> pd.DataFrame:
    """Daily AQI and 24-hour mean pollutants for one city."""
    aqi_h, conc, counts = city_hourly_aqi(city, raw)

    daily = pd.DataFrame(index=aqi_h.resample("D").mean().index)
    daily["AQI"] = aqi_h.resample("D").mean().round().where(aqi_h.resample("D").count() >= MIN_HOURS)
    for col in COLUMNS.values():
        if col in conc:
            daily[col] = conc[col].resample("D").mean().where(conc[col].resample("D").count() >= MIN_HOURS)
    daily["stations"] = counts.get("PM2.5", pd.Series(0, index=counts.index)).resample("D").mean().round(1)
    daily = daily.round({c: 2 for c in COLUMNS.values()})
    daily.insert(0, "City", city)
    return daily.rename_axis("Date").reset_index()


def _today_ist() -> pd.Timestamp:
    return (pd.Timestamp.now(tz="UTC").tz_localize(None) + IST).normalize()


def build(cities: list[str] | None = None) -> pd.DataFrame:
    out = pd.concat([city_daily(c) for c in cities or CITIES], ignore_index=True)
    # The current day is still in progress: keep only complete days.
    return out[out["Date"] < _today_ist()]


def _usable_history(saved: pd.DataFrame, history: pd.DataFrame) -> pd.DataFrame:
    """The saved daily rows, or ``history`` when the saved ones came from far fewer stations (a
    bundle from before the switch to every CPCB station): the two must not mix in one series."""
    common = saved.index.intersection(history.index)
    if len(common) == 0 or saved.loc[common, "stations"].sum() >= history.loc[common, "stations"].sum() / 2:
        return saved
    print("The saved daily data was built from far fewer stations: starting from data/openaq/history.csv")
    return history


def merge_recent(raw: Path | None = None, cities: list[str] | None = None, path: Path | None = None,
                 history: Path | None = None) -> pd.DataFrame:
    """Merge the complete days of the recent download into the saved daily file.

    The window's first day is dropped (its rolling 24-hour values lack history) and so is
    today (incomplete). Cells with a new value replace the saved ones; cells the new data
    lacks keep what was saved."""
    history = history or (HISTORY_PATH if path is None else None)
    path = path or OUT_PATH
    key = ["City", "Date"]
    parts = []
    for city in cities or CITIES:
        d = city_daily(city, raw or RECENT_DIR)
        first = d["Date"].min()
        parts.append(d[(d["Date"] > first) & (d["Date"] < _today_ist())])
    new = pd.concat(parts, ignore_index=True).set_index(key)
    old = pd.read_csv(path, parse_dates=["Date"]).set_index(key) if path.exists() else new.iloc[:0]
    if history is not None and history.exists():
        old = _usable_history(old, pd.read_csv(history, parse_dates=["Date"]).set_index(key))
    merged = new.combine_first(old).reset_index().sort_values(key)
    merged.to_csv(path, index=False)
    return merged


def load_live(city: str) -> pd.DataFrame:
    """The saved daily rows for one city (run ``python -m src.live_data`` first)."""
    df = pd.read_csv(OUT_PATH, parse_dates=["Date"])
    return df[df["City"] == city].set_index("Date").drop(columns="City")


def load_live_cities(cities: list[str] | None = None, target: str = "AQI") -> dict[str, pd.DataFrame]:
    """``{city: frame}`` like ``data_loader.load_all_cities`` (``value``, ``is_interpolated``),
    from the live daily data: short gaps interpolated the same way."""
    df = pd.read_csv(OUT_PATH, parse_dates=["Date"])
    out = {}
    for city in cities or CITIES:
        s = df[df["City"] == city].set_index("Date")[target]
        frame = clean_series(s)
        frame.index.name = "date"
        out[city] = frame
    return out


def main() -> None:
    import sys
    if "--recent" in sys.argv:
        df = merge_recent()
        last = df.groupby("City")["Date"].max().dt.date.astype(str).to_dict()
        print(f"Merged the recent readings into {OUT_PATH}; latest day per city: {last}")
        return
    df = build()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_PATH, index=False)
    print(f"Saved {len(df)} rows to {OUT_PATH}")
    summary = df.groupby("City").agg(first=("Date", "min"), last=("Date", "max"), days=("Date", "size"),
                                     aqi_days=("AQI", "count"), aqi_median=("AQI", "median"),
                                     aqi_max=("AQI", "max"), pm25_median=("PM2.5", "median"))
    print(summary.to_string())


if __name__ == "__main__":
    main()
