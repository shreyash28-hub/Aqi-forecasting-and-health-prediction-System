"""Download the hourly history of every CPCB station from OpenAQ's public file archive.

The archive (https://docs.openaq.org/aws/about, bucket ``openaq-data-archive``) holds the same
readings as the API, one small file per station and day, with no key and no request limit, so
a full history takes minutes instead of the hours the API needs (about 2,000 requests an hour,
shared with the site). It lags about three days behind; the daily refresh fills those from
the API (``src.openaq.fetch_recent``).

Readings are 15-minute values stamped at the END of their interval. They are averaged here to
the hours the API returns (stamped at the start of the hour), which matches the API's own hourly
values to about 0.1 ug/m3, and saved in the same format as ``scripts/download_openaq.py``:
``data/openaq/archive/<City>/<station>_<param>/<YYYY-MM>.csv`` (git-ignored).

The stations come from ``data/openaq/stations.json``. Resumable: a station is skipped when its
newest archive day has not changed since the last run.

Usage::

    venv\\Scripts\\python scripts\\download_openaq_archive.py                 # everything
    venv\\Scripts\\python scripts\\download_openaq_archive.py --shard 0/4     # one part of four
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.openaq import PARAMS, ROOT, STATIONS_PATH  # noqa: E402

BUCKET = "https://openaq-data-archive.s3.amazonaws.com"
OUT = ROOT / "data" / "openaq" / "archive"
START = "20250201"
THREADS = 24


def get(http: httpx.Client, url: str, **params) -> bytes:
    for attempt in range(10):
        try:
            r = http.get(url, params=params or None)
            if r.status_code < 500:
                r.raise_for_status()
                return r.content
        except httpx.TransportError:
            pass
        time.sleep(1 + 2 * attempt)
    raise RuntimeError(f"no answer from {url}")


def day_files(http: httpx.Client, station: int) -> list[str]:
    """The station's daily files from START onwards, oldest first."""
    keys: list[str] = []
    for year in range(int(START[:4]), pd.Timestamp.now().year + 1):
        xml = get(http, f"{BUCKET}/", **{"list-type": "2", "prefix": f"records/csv.gz/locationid={station}/year={year}/"})
        keys += re.findall(r"<Key>([^<]+)</Key>", xml.decode())
    return sorted(k for k in keys if k[-15:-7] >= START)


def to_hourly(df: pd.DataFrame) -> pd.DataFrame:
    """15-minute readings (stamped at the interval's end) to the API's hourly means."""
    df = df[df["parameter"].isin(PARAMS)]
    end = pd.to_datetime(df["datetime"], utc=True, format="ISO8601")
    half = pd.Timedelta(minutes=30)             # Indian hours start at half past in UTC
    hour = (end - pd.Timedelta(minutes=1) - half).dt.floor("h") + half
    return (df.assign(hour=hour).groupby(["parameter", "hour", "units"], as_index=False)
            .agg(value=("value", "mean")))      # by units: OpenAQ relabelled CO in December 2026


def fetch_station(http: httpx.Client, pool: ThreadPoolExecutor, city: str, station: int) -> str:
    keys = day_files(http, station)
    if not keys:
        return "no files"
    mark = OUT / city / f"{station}.last"
    if mark.exists() and mark.read_text() == keys[-1]:
        return "up to date"
    blobs = list(pool.map(lambda k: get(http, f"{BUCKET}/{k}"), keys))
    raw = pd.concat([pd.read_csv(io.BytesIO(gzip.decompress(b)), usecols=["datetime", "parameter", "units", "value"])
                     for b in blobs], ignore_index=True)
    hourly = to_hourly(raw)
    hourly["datetime_utc"] = hourly["hour"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    hourly["value"] = hourly["value"].round(4)
    for (param, month), g in hourly.groupby(["parameter", hourly["datetime_utc"].str[:7]]):
        folder = OUT / city / f"{station}_{param}"
        folder.mkdir(parents=True, exist_ok=True)
        g[["datetime_utc", "value", "units"]].to_csv(folder / f"{month}.csv", index=False)
    mark.write_text(keys[-1])
    return f"{len(keys)} days"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--shard", default="0/1", help="i/n: only every n-th station, starting at i")
    ap.add_argument("--stations", type=Path, default=STATIONS_PATH)
    args = ap.parse_args()
    i, n = map(int, args.shard.split("/"))
    stations = json.loads(args.stations.read_text(encoding="utf-8"))
    jobs = [(city, st) for city, sts in stations.items() for st in sts][i::n]
    limits = httpx.Limits(max_connections=THREADS)
    with httpx.Client(timeout=30, limits=limits) as http, ThreadPoolExecutor(THREADS) as pool:
        for k, (city, st) in enumerate(jobs, 1):
            print(f"[{k}/{len(jobs)}] {city} {st['name']}: {fetch_station(http, pool, city, st['id'])}", flush=True)


if __name__ == "__main__":
    main()
