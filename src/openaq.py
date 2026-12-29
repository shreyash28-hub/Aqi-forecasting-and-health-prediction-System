"""OpenAQ v3 client and the recent-readings download used by the daily refresh.

``scripts/download_openaq.py`` fetches the full history (months of hourly data); this
module fetches only the last few days for the stations already picked in
``data/openaq/stations.json`` (committed, so a fresh checkout or server can refresh):
one request per sensor, saved as ``data/openaq/recent/<City>/<station>_<param>/recent.csv``
in the same format as the monthly files. The list holds every CPCB station of the six cities
(``python -m src.openaq`` renews it), so a refresh is ~540 requests, nightly or hourly in the API.
OpenAQ allows 60 a minute and about 2,000 an hour: about 11 minutes a run.

The API key is read from ``OPENAQ_API_KEY`` (environment, or the git-ignored ``.env``).
"""
from __future__ import annotations

import csv
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://api.openaq.org/v3"
CITIES = {  # city centre (lat, lon)
    "Delhi": (28.6139, 77.2090), "Bengaluru": (12.9716, 77.5946), "Chennai": (13.0827, 80.2707),
    "Hyderabad": (17.3850, 78.4867), "Lucknow": (26.8467, 80.9462), "Ahmedabad": (23.0225, 72.5714),
}
STATIONS_PATH = ROOT / "data" / "openaq" / "stations.json"
RECENT_DIR = ROOT / "data" / "openaq" / "recent"
# Days fetched by the daily refresh. Long enough to pick up readings OpenAQ publishes late and
# to rebuild recent days after a data fix; still one request per sensor (1,000 hours a page).
REFRESH_DAYS = 30
CLOSED_AFTER_DAYS = 60       # a station silent for longer than this when the list was made is not fetched
AQI_PARAMS = ("pm25", "pm10", "no2", "so2", "co", "o3")      # downloaded for the refresh
REQUEST_INTERVAL = 1.1       # seconds between request starts: 55 a minute
FETCH_THREADS = 4
PARAMS = ["pm25", "pm10", "no2", "nox", "so2", "co", "o3", "nh3"]   # parameters kept from a station


# Station picking (``list_stations``): how far from the centre to look, in degrees; stations silent
# since before HISTORY_START are old registrations; and stations OpenAQ has but CPCB does not count.
SEARCH_BOX = 0.55
HISTORY_START = "2025-03"
NOT_IN_CPCB_CITY = {3409496}          # New Moti Bagh, Delhi (MHUA): absent from CPCB's city reports


class OpenAQError(RuntimeError):
    pass


def find_key() -> str | None:
    key = os.getenv("OPENAQ_API_KEY")
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("OPENAQ_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    return key or None


def load_key() -> str:
    key = find_key()
    if not key:
        raise OpenAQError("No OPENAQ_API_KEY found. Add it to .env or the environment.")
    return key


class Client:
    """``interval`` spaces the starts of requests, across threads, to stay under the limit of 60 a minute."""

    def __init__(self, key: str, pause: float = 0.25, interval: float = 0.0):
        self.http = httpx.Client(headers={"X-API-Key": key}, timeout=30)
        self.pause, self.interval = pause, interval
        self._next, self._lock = 0.0, threading.Lock()

    def _wait_turn(self) -> None:
        with self._lock:
            start = max(time.monotonic(), self._next)
            self._next = start + self.interval
        time.sleep(max(0.0, start - time.monotonic()))

    def get(self, path: str, **params):
        for attempt in range(8):
            self._wait_turn()
            try:
                r = self.http.get(f"{BASE}{path}", params=params)
            except (httpx.ConnectError, httpx.ReadTimeout):   # brief network hiccup: retry
                time.sleep(3 * (attempt + 1))
                continue
            if r.status_code == 429:           # rate limited: wait and retry
                time.sleep(float(r.headers.get("x-ratelimit-reset", 5)) + 1)
                continue
            if r.status_code >= 500 or r.status_code == 408:   # OpenAQ hiccup: wait and retry
                time.sleep(5 * (attempt + 1))
                continue
            if r.status_code in (401, 403):
                raise OpenAQError(f"OpenAQ rejected the API key ({r.status_code}). Check OPENAQ_API_KEY.")
            r.raise_for_status()
            time.sleep(self.pause)
            return r.json()
        raise OpenAQError(f"OpenAQ did not answer {path} (rate limit or server errors)")


def in_city(name: str, city: str) -> bool:
    """Whether a station named "Place, City - Agency" belongs to the city, as CPCB counts it:
    Noida or Gandhinagar are other cities, however close."""
    return city.lower() in name.rsplit(" - ", 1)[0].rsplit(",", 1)[-1].lower()


def list_stations(api: Client) -> dict[str, list[dict]]:
    """Every CPCB station of each city, the ones that closed since ``HISTORY_START`` included
    (the history needs them; ``fetch_recent`` skips them)."""
    out = {}
    for city, (lat, lon) in CITIES.items():
        box = ",".join(f"{v:.4f}" for v in (lon - SEARCH_BOX, lat - SEARCH_BOX, lon + SEARCH_BOX, lat + SEARCH_BOX))
        out[city] = []
        for loc in api.get("/locations", bbox=box, limit=1000)["results"]:
            last = ((loc.get("datetimeLast") or {}).get("utc")) or ""
            if ((loc.get("provider") or {}).get("name") != "CPCB" or last < HISTORY_START
                    or not in_city(loc["name"], city) or loc["id"] in NOT_IN_CPCB_CITY):
                continue
            sensors = {s["parameter"]["name"]: {"id": s["id"]} for s in loc["sensors"]
                       if s["parameter"]["name"] in PARAMS}
            closed = last < (datetime.now(timezone.utc) - timedelta(days=CLOSED_AFTER_DAYS)).isoformat()
            out[city].append({"id": loc["id"], "name": loc["name"], "last": last[:10], "closed": closed,
                              "sensors": sensors})
    return out


def fetch_hours(api: Client, sensor_id: int, start: datetime, end: datetime) -> list[tuple[str, float, str]]:
    """Hourly readings of one sensor between two UTC datetimes: (datetime_utc, value, units)."""
    rows, page = [], 1
    while True:
        res = api.get(f"/sensors/{sensor_id}/hours", datetime_from=start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                      datetime_to=end.strftime("%Y-%m-%dT%H:%M:%SZ"), limit=1000, page=page)["results"]
        for r in res:
            stamp = ((r.get("period") or {}).get("datetimeFrom") or {}).get("utc")
            if stamp is not None and r.get("value") is not None:
                rows.append((stamp, r["value"], (r.get("parameter") or {}).get("units", "")))
        if len(res) < 1000:
            return rows
        page += 1


def fetch_recent(days: int = 6, out_dir: Path = RECENT_DIR, stations_path: Path = STATIONS_PATH,
                 api: Client | None = None, progress=None, cities: list[str] | None = None) -> int:
    """Download the last ``days`` days of hourly readings for every open station (of ``cities``).

    Returns the number of sensors saved. A sensor that fails after retries is skipped
    (and reported through ``progress``) rather than stopping the run."""
    api = api or Client(load_key(), pause=0, interval=REQUEST_INTERVAL)
    stations = json.loads(stations_path.read_text(encoding="utf-8"))
    end = datetime.now(timezone.utc) + timedelta(hours=1)
    start = end - timedelta(days=days)
    jobs = [(city, st, param, sensor["id"]) for city, sts in stations.items() if cities is None or city in cities
            for st in sts if not st.get("closed")
            for param, sensor in st["sensors"].items() if param in AQI_PARAMS]

    def fetch(job) -> Path | None:
        city, st, param, sensor_id = job
        try:
            rows = fetch_hours(api, sensor_id, start, end)
        except (OpenAQError, httpx.HTTPError) as exc:
            if progress:
                progress(f"skipped {city} {st['name']} {param}: {exc}")
            return None
        folder = out_dir / city / f"{st['id']}_{param}"
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / "recent.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["datetime_utc", "value", "units"])
            w.writerows(rows)
        return folder

    with ThreadPoolExecutor(FETCH_THREADS) as pool:      # answers take 1-3 s, so a few at a time
        written = {folder for folder in pool.map(fetch, jobs) if folder}
    saved = len(written)
    if saved:       # files this run did not renew (a failed sensor, an old station list) are out of date
        for old in out_dir.glob("*/*/recent.csv"):
            if old.parent not in written and (cities is None or old.parts[-3] in cities):
                old.unlink()
                old.parent.rmdir()
    return saved


def main() -> None:
    """Renew ``data/openaq/stations.json``: worth doing every few months, as stations open and close."""
    stations = list_stations(Client(load_key()))
    STATIONS_PATH.write_text(json.dumps(stations, indent=1) + "\n", encoding="utf-8")
    for city, sts in stations.items():
        print(f"{city:<10} {len(sts)} stations, {sum(s['closed'] for s in sts)} of them closed")


if __name__ == "__main__":
    main()
