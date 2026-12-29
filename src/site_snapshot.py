"""A saved copy of the public pages' data, shown by the site while the API is starting.

The API's free hosting plan sleeps when idle and needs a minute or two to wake. The daily
refresh therefore also writes what the public endpoints return (city list, 30-day forecasts,
recent measurements, leaderboards) to one small JSON file and uploads it next to the live
bundle. The site reads it when the API is slow to answer (``frontend/src/lib/snapshot.ts``)
and switches to the live answer once there is one. It holds public data only.

Usage::

    python -m src.site_snapshot            # write data/processed/site_snapshot.json
    python -m src.site_snapshot upload     # write and upload to the Supabase Storage bucket
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from fastapi.encoders import jsonable_encoder

from src.data_loader import DATA_DIR, TARGETS

SNAPSHOT_PATH = DATA_DIR / "processed" / "site_snapshot.json"
OBSERVED_DAYS = 30             # what the forecast page asks for


def build(source: str = "live") -> dict:
    """The same answers the API gives, from the same code."""
    from src.api.services import (MAX_HORIZON, ModelService, forecast_leaderboard, health_leaderboard, load_air)
    svc = ModelService(source=source)
    svc.forecasters, svc.forecasts, svc.readings_as_of = load_air(source)
    return jsonable_encoder({
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "cities": svc.cities(),
        "forecasts": {c: svc.forecast(c, MAX_HORIZON) for c in svc.forecasts},
        "observed": {c: svc.observed(c, OBSERVED_DAYS) for c in svc.forecasts},
        "forecast_leaderboards": {t: forecast_leaderboard(t, source) for t in TARGETS},
        "health_leaderboard": health_leaderboard(),
    })


def write(path: Path = SNAPSHOT_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    # allow_nan=False: browsers can't parse NaN, so fail here rather than on the site
    path.write_text(json.dumps(build(), separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return path


def main() -> None:
    path = write()
    print(f"Wrote {path} ({path.stat().st_size / 1e3:.0f} kB)")
    if "upload" in sys.argv[1:]:
        from src.live_bundle import upload
        print(f"Uploaded to {upload(path, path.name, 'application/json')}")


if __name__ == "__main__":
    main()
