"""The daily refresh pieces: recent download, merge, bundle, and the API reloading by itself."""
import json
import tarfile
import time

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src import live_bundle, live_data, nowcast, openaq
from src.api import refresher, services
from src.api.main import app


# ------------------------------------------------------------------ recent download

class FakeApi:
    def __init__(self):
        self.calls = []

    def get(self, path, **params):
        self.calls.append((path, params))
        if "/12/" in path:               # an empty answer
            return {"results": []}
        hours = pd.date_range("2026-10-29T00:30:00Z", periods=5, freq="h")
        return {"results": [{"value": 10.0 + i, "parameter": {"units": "ppb"},
                             "period": {"datetimeFrom": {"utc": t.strftime("%Y-%m-%dT%H:%M:%SZ")}}}
                            for i, t in enumerate(hours)]}


def test_fetch_recent_writes_one_file_per_sensor(tmp_path):
    stations = {"Delhi": [{"id": 5, "name": "A", "sensors": {"pm25": {"id": 11, "hours": 1},
                                                              "pm10": {"id": 12, "hours": 1},
                                                              "benzene": {"id": 13, "hours": 1}}},
                          {"id": 6, "name": "B", "closed": True, "sensors": {"pm25": {"id": 14}}}]}
    stale = tmp_path / "recent" / "Delhi" / "9_pm25"
    stale.mkdir(parents=True)
    (stale / "recent.csv").write_text("datetime_utc,value,units\n")
    sp = tmp_path / "stations.json"
    sp.write_text(json.dumps(stations))
    api = FakeApi()
    n = openaq.fetch_recent(days=3, out_dir=tmp_path / "recent", stations_path=sp, api=api)
    assert n == 2 and len(api.calls) == 2                      # benzene is not a kept parameter
    assert not stale.exists()                                  # a file this run did not renew is dropped
    df = pd.read_csv(tmp_path / "recent" / "Delhi" / "5_pm25" / "recent.csv")
    assert list(df.columns) == ["datetime_utc", "value", "units"] and len(df) == 5
    assert (tmp_path / "recent" / "Delhi" / "5_pm10" / "recent.csv").read_text().count("\n") == 1   # header only
    # an empty sensor must not break the daily build
    assert live_data.load_station_hourly(tmp_path / "recent" / "Delhi" / "5_pm10").empty


def test_a_failed_download_keeps_the_previous_readings(tmp_path):
    class Down:
        def get(self, path, **params):
            raise openaq.OpenAQError("down")

    old = tmp_path / "recent" / "Delhi" / "5_pm25"
    old.mkdir(parents=True)
    (old / "recent.csv").write_text("datetime_utc,value,units\n")
    sp = tmp_path / "stations.json"
    sp.write_text(json.dumps({"Delhi": [{"id": 5, "name": "A", "sensors": {"pm25": {"id": 11}}}]}))
    assert openaq.fetch_recent(days=3, out_dir=tmp_path / "recent", stations_path=sp, api=Down()) == 0
    assert (old / "recent.csv").exists()


def test_readings_are_saved_city_by_city_smallest_first(tmp_path, monkeypatch):
    """A round takes 11 minutes, so each city's figure is saved as soon as it is in; one city's
    download must not drop another's files."""
    sp = tmp_path / "stations.json"
    st = lambda i: {"id": i, "name": str(i), "sensors": {"pm25": {"id": i}}}  # noqa: E731
    sp.write_text(json.dumps({"Big": [st(1), st(2)], "Small": [st(3)]}))
    monkeypatch.setattr(openaq, "STATIONS_PATH", sp)
    monkeypatch.setattr(openaq, "load_key", lambda: "key")
    monkeypatch.setattr(openaq, "Client", lambda *a, **k: FakeApi())
    monkeypatch.setattr(nowcast, "RECENT_DIR", tmp_path / "recent")
    monkeypatch.setattr(nowcast, "load_signals", lambda: {})
    real, saves = openaq.fetch_recent, []
    monkeypatch.setattr(openaq, "fetch_recent",
                        lambda **k: real(out_dir=tmp_path / "recent", stations_path=sp, **k))
    monkeypatch.setattr(nowcast, "current_signals", lambda cities, raw: {cities[0]: {"date": "x"}})
    monkeypatch.setattr(nowcast, "save_signals", lambda s: saves.append(list(s)))
    nowcast.refresh_signals()
    assert saves == [["Small"], ["Small", "Big"]]
    assert len(list((tmp_path / "recent").glob("*/*/recent.csv"))) == 3


def test_stations_are_picked_by_the_city_in_their_name():
    assert openaq.in_city("Sirifort, Delhi - CPCB", "Delhi")
    assert openaq.in_city("IHBAS, Dilshad Garden,New Delhi - CPCB", "Delhi")
    assert openaq.in_city("SAC ISRO Bopal, Ahmedabad - IITM", "Ahmedabad")
    assert not openaq.in_city("Sector - 62, Noida, UP - IMD", "Delhi")
    assert not openaq.in_city("GIFT City, Gandhinagar - IITM", "Ahmedabad")


def test_station_list_leaves_out_other_providers_and_marks_closed_ones():
    def loc(i, name, last, provider="CPCB"):
        return {"id": i, "name": name, "provider": {"name": provider}, "datetimeLast": {"utc": last},
                "sensors": [{"id": i * 10, "parameter": {"name": "pm25"}}, {"id": i * 10 + 1, "parameter": {"name": "humidity"}}]}

    class Api:
        def get(self, path, **params):
            return {"results": [loc(1, "A, Delhi - DPCC", "2099-01-01T00:00:00Z"), loc(2, "B, Delhi - DPCC", "2025-06-01T00:00:00Z"),
                                loc(3, "C, Delhi - DPCC", "2018-01-01T00:00:00Z"), loc(4, "D, Delhi - DPCC", "2099-01-01T00:00:00Z", "AirGradient"),
                                loc(5, "E, Noida - UPPCB", "2099-01-01T00:00:00Z")]}

    got = openaq.list_stations(Api())["Delhi"]
    assert [(s["id"], s["closed"]) for s in got] == [(1, False), (2, True)]
    assert got[0]["sensors"] == {"pm25": {"id": 10}}


# ------------------------------------------------------------------ merge into the daily file

def write_sensor(root, city, station, param, values, start):
    folder = root / city / f"{station}_{param}"
    folder.mkdir(parents=True, exist_ok=True)
    stamps = pd.date_range(start, periods=len(values), freq="h")
    pd.DataFrame({"datetime_utc": stamps.strftime("%Y-%m-%dT%H:%M:%SZ"), "value": values,
                  "units": "ppb"}).to_csv(folder / "recent.csv", index=False)


def test_merge_recent_keeps_old_values_and_replaces_with_new(tmp_path):
    raw, out = tmp_path / "recent", tmp_path / "live.csv"
    rng = np.random.default_rng(1)
    hours = 24 * 5
    for p, base in (("pm25", 40), ("pm10", 90), ("no2", 60), ("co", 0.8)):
        write_sensor(raw, "X", "1", p, base + rng.normal(0, 1, hours), "2025-03-01T00:30:00Z")
    old = pd.DataFrame({"City": "X", "Date": pd.to_datetime(["2025-02-27", "2025-03-03"]), "AQI": [77.0, 999.0],
                        "PM2.5": [1.0, 2.0]})
    old.to_csv(out, index=False)
    merged = live_data.merge_recent(raw, ["X"], out).set_index("Date")
    assert merged.loc["2025-02-27", "AQI"] == 77.0                 # untouched older day
    assert merged.loc["2025-03-03", "AQI"] != 999.0                # replaced by the new value
    assert merged.loc["2025-03-03", "PM2.5"] == pytest.approx(40, abs=2)
    # the first day of the window has no 24 h history, so it is not merged
    assert pd.Timestamp("2025-03-01") not in merged.index or np.isnan(merged.loc["2025-03-01", "AQI"])
    assert pd.read_csv(out).shape[0] == len(merged)


def test_refresh_never_mixes_with_the_four_station_history():
    key = pd.MultiIndex.from_product([["X"], pd.date_range("2026-01-01", periods=3)], names=["City", "Date"])
    history = pd.DataFrame({"AQI": [200.0, 210.0, 220.0], "stations": 40.0}, index=key)
    four = pd.DataFrame({"AQI": [300.0, 310.0, 320.0], "stations": 4.0}, index=key)
    every = pd.DataFrame({"AQI": [201.0, 211.0, 221.0], "stations": 38.0}, index=key)
    assert live_data._usable_history(four, history) is history
    assert live_data._usable_history(every, history) is every
    assert live_data._usable_history(every.iloc[:0], history).empty      # nothing in common


# ------------------------------------------------------------------ bundle

def make_root(root):
    (root / "models" / "live" / "aqi").mkdir(parents=True)
    (root / "models" / "live" / "aqi" / "registry.json").write_text('{"v": 1}')
    (root / "data" / "processed").mkdir(parents=True)
    (root / "data" / "processed" / "live_city_day.csv").write_text("City,Date\nX,2026-01-01\n")
    (root / "data" / "processed" / "live_nowcast.json").write_text("{}")
    (root / "data" / "processed" / "live_forecasts.json").write_text("{}")
    (root / "models" / "health").mkdir(parents=True)
    (root / "models" / "health" / "secret.txt").write_text("not part of the bundle")


def test_bundle_round_trip_replaces_the_live_folder(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_root(src)
    bundle = live_bundle.pack(tmp_path / "b.tar.gz", src)
    with tarfile.open(bundle) as t:
        assert not any("health" in n for n in t.getnames())     # only the live files travel
    (dst / "models" / "live" / "aqi").mkdir(parents=True)
    (dst / "models" / "live" / "aqi" / "stale.json").write_text("old")
    done = live_bundle.install(bundle, dst)
    assert set(done) == set(live_bundle.CONTENT)
    assert (dst / "models/live/aqi/registry.json").read_text() == '{"v": 1}'
    assert not (dst / "models/live/aqi/stale.json").exists()    # replaced, not merged
    assert (dst / "data/processed/live_city_day.csv").exists()
    assert list(dst.glob("*.old")) == [] and list(dst.glob("tmp*")) == []


def test_bundle_with_unexpected_paths_is_refused(tmp_path):
    evil = tmp_path / "evil.tar.gz"
    (tmp_path / "f.txt").write_text("x")
    with tarfile.open(evil, "w:gz") as t:
        t.add(tmp_path / "f.txt", arcname="../outside.txt")
    with pytest.raises(ValueError):
        live_bundle.install(evil, tmp_path / "dst")
    with tarfile.open(evil, "w:gz") as t:
        t.add(tmp_path / "f.txt", arcname="src/api/main.py")
    with pytest.raises(ValueError):
        live_bundle.install(evil, tmp_path / "dst")


def test_sync_installs_only_when_the_file_changed(tmp_path, monkeypatch):
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_root(src)
    bundle = live_bundle.pack(tmp_path / "b.tar.gz", src)
    payload, etag = bundle.read_bytes(), {"v": '"a"'}

    class Resp:
        def __init__(self, headers, body=b""):
            self.headers, self.body = headers, body

        def raise_for_status(self):
            pass

        def iter_bytes(self):
            yield self.body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(live_bundle.httpx, "head", lambda url, **k: Resp({"etag": etag["v"]}))
    monkeypatch.setattr(live_bundle.httpx, "stream", lambda m, url, **k: Resp({}, payload))
    monkeypatch.setattr(live_bundle, "ETAG_PATH", tmp_path / "etag.json")
    dst.mkdir()
    assert live_bundle.sync("http://x/b.tar.gz", dst) is True
    assert (dst / "models/live/aqi/registry.json").exists()
    assert live_bundle.sync("http://x/b.tar.gz", dst) is False   # same ETag: nothing to do
    etag["v"] = '"b"'
    assert live_bundle.sync("http://x/b.tar.gz", dst) is True
    assert live_bundle.sync(None, dst) is False                   # no URL configured


# ------------------------------------------------------------------ the API reloads by itself

@pytest.fixture
def live_client(tmp_path, monkeypatch):
    path = tmp_path / "live_nowcast.json"
    path.write_text("{}")
    monkeypatch.setattr(nowcast, "NOWCAST_PATH", path)
    monkeypatch.setattr(services, "NOWCAST_PATH", path)
    monkeypatch.setattr(services, "RELOAD_CHECK_SECONDS", 0)
    with TestClient(app) as c:
        if c.app.state.models.source != "live":
            pytest.skip("live models not available")
        yield c, path


def test_new_readings_change_the_forecast_without_a_restart(live_client):
    c, path = live_client
    first = c.get("/api/forecast/Delhi?horizon=7").json()
    assert first["readings_as_of"] is None
    day = first["days"][0]["date"]
    path.write_text(json.dumps({"Delhi": {"date": day, "as_of": f"{day}T13:00:00",
                                          "aqi": {"value": 60.0, "hours": 14}}}))
    for _ in range(50):                      # the reload runs in a background thread
        c.get("/api/health")
        again = c.get("/api/forecast/Delhi?horizon=7").json()
        if again["readings_as_of"]:
            break
        time.sleep(0.2)
    assert again["readings_as_of"] == f"{day}T13:00:00"
    assert again["days"][0]["aqi"] < first["days"][0]["aqi"]
    assert c.get("/api/forecast/Chennai?horizon=7").json()["readings_as_of"] is None


def test_a_broken_readings_file_keeps_the_old_forecast(live_client):
    c, path = live_client
    before = c.get("/api/forecast/Delhi?horizon=7").json()["days"][0]["aqi"]
    path.write_text("{ not json")
    svc = c.app.state.models
    assert svc.reload_air() is False and svc.reload_error
    assert c.get("/api/forecast/Delhi?horizon=7").json()["days"][0]["aqi"] == before


def test_refresher_is_off_by_default_and_never_runs_for_history_models(monkeypatch):
    monkeypatch.delenv("LIVE_REFRESH_MINUTES", raising=False)
    assert refresher.interval_seconds() == 0 and refresher.start(object()) is None

    class Svc:
        source = "history"

    assert refresher.refresh_once(Svc()) == {"bundle": False, "nowcast": False, "reloaded": False}


def test_refresher_tick_runs_each_step_and_survives_failures(monkeypatch):
    calls = []
    monkeypatch.setenv("LIVE_BUNDLE_URL", "http://x")
    monkeypatch.setattr(refresher, "find_key", lambda: "key")
    monkeypatch.setattr(live_bundle, "sync", lambda: calls.append("sync") or True)

    def boom(**k):
        calls.append("nowcast")
        raise RuntimeError("OpenAQ down")

    monkeypatch.setattr(nowcast, "refresh_signals", boom)

    class Svc:
        source = "live"

        def reload_air(self):
            calls.append("reload")
            return True

    assert refresher.refresh_once(Svc()) == {"bundle": True, "nowcast": False, "reloaded": True}
    assert calls == ["sync", "nowcast", "reload"]


# ------------------------------------------------------------------ precomputed forecasts

def test_export_matches_the_models_and_is_ignored_once_they_change(tmp_path, monkeypatch):
    from src import forecast_export
    from src.api.services import _forecasts_from_models
    if not forecast_export._registry("AQI", "live"):
        pytest.skip("live models not available")
    path = tmp_path / "live_forecasts.json"
    forecast_export.export("live", path)
    infos, forecasts = forecast_export.load_export("live", path)
    _, reference = _forecasts_from_models("live")
    assert set(forecasts) == set(reference) and len(infos) == 18
    for city, df in reference.items():
        assert (forecasts[city]["date"] == df["date"]).all()
        for col in ("aqi", "pm25", "no2"):
            assert np.allclose(forecasts[city][col], df[col])
    assert infos[("AQI", "Delhi")].meta["config"]
    # a model retrained after the export: the export must not be used
    data = json.loads(path.read_text())
    data["cities"]["Delhi"]["models"]["AQI"]["last_train_date"] = "2000-01-01"
    path.write_text(json.dumps(data))
    assert forecast_export.load_export("live", path) is None
    path.write_text("{ broken")
    assert forecast_export.load_export("live", path) is None
    assert forecast_export.load_export("live", tmp_path / "missing.json") is None


def test_api_serves_the_export_without_the_model_libraries():
    import subprocess
    import sys
    from src import forecast_export
    if forecast_export.load_export() is None:
        pytest.skip("no up-to-date export")
    code = ("import sys; from src.api.services import ModelService; s = ModelService.load('live'); "
            "print(len(s.forecasts), [m for m in ('torch', 'prophet', 'statsmodels', 'xgboost') if m in sys.modules])")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                         cwd=forecast_export.DATA_DIR.parent).stdout.split("\n")[-2]
    assert out == "6 []"


def test_export_only_mode_serves_an_older_export(tmp_path):
    from src import forecast_export
    if not forecast_export._registry("AQI", "live"):
        pytest.skip("live models not available")
    path = tmp_path / "live_forecasts.json"
    forecast_export.export("live", path)
    data = json.loads(path.read_text())
    data["cities"]["Delhi"]["models"]["AQI"]["last_train_date"] = "2000-01-01"
    path.write_text(json.dumps(data))
    assert forecast_export.load_export("live", path) is None
    infos, forecasts = forecast_export.load_export("live", path, strict=False)
    assert infos[("AQI", "Delhi")].meta["last_train_date"] == "2000-01-01" and len(forecasts) == 6


def test_install_never_renames_folders(tmp_path, monkeypatch):
    """Render's filesystem refuses to rename a folder that came with the deploy (EXDEV)."""
    import errno
    import os
    src, dst = tmp_path / "src", tmp_path / "dst"
    make_root(src)
    bundle = live_bundle.pack(tmp_path / "b.tar.gz", src)
    make_root(dst)
    (dst / "models/live/aqi/old_model.joblib").write_text("old")
    real_replace = os.replace

    def replace(a, b):
        if os.path.isdir(a):
            raise OSError(errno.EXDEV, "Invalid cross-device link")
        return real_replace(a, b)

    monkeypatch.setattr(live_bundle.os, "replace", replace)
    monkeypatch.setattr(type(dst), "rename", lambda self, t: (_ for _ in ()).throw(OSError(errno.EXDEV, "x")))
    live_bundle.install(bundle, dst)
    assert (dst / "models/live/aqi/registry.json").read_text() == '{"v": 1}'
    assert not (dst / "models/live/aqi/old_model.joblib").exists()
    assert not list(dst.rglob("*.part"))


def test_consistency_check_flags_pm25_above_aqi():
    from src.forecast_export import inconsistent_days
    out = {"cities": {"A": {"values": {"aqi": [60.0] * 3, "pm25": [150.0, 20.0, 20.0]}},     # PM2.5 150 -> ~300
                      "B": {"values": {"aqi": [300.0] * 3, "pm25": [100.0] * 3}}}}           # fine: PM10 may lead
    assert inconsistent_days(out) == {"A": 1}


# ------------------------------------------------------------------ models that end on different days

class FakeForecaster:
    def __init__(self, col, last, max_horizon=30):
        self.col, self.last_train_date, self.meta = col, pd.Timestamp(last), {"max_horizon": max_horizon}

    def forecast(self, horizon):
        dates = pd.date_range(self.last_train_date + pd.Timedelta(days=1), periods=horizon)
        return pd.DataFrame({"date": dates, self.col: dates.dayofyear.astype(float)})   # value = its own day


def test_forecasts_from_different_origins_are_matched_by_date():
    """27 Dec 2026 had PM2.5 but no AQI in every city, which stopped the nightly refresh."""
    from src.model_store import combine_forecasts
    out = combine_forecasts([FakeForecaster("aqi", "2026-03-01"), FakeForecaster("pm25", "2026-03-05"),
                             FakeForecaster("no2", "2026-03-05")], 30)
    assert out["date"].iloc[0] == pd.Timestamp("2026-03-06") and len(out) == 26
    assert (out["aqi"] == out["pm25"]).all() and (out["aqi"] == out["no2"]).all()   # same day in every column
    same = combine_forecasts([FakeForecaster("aqi", "2026-03-01"), FakeForecaster("pm25", "2026-03-01")], 7)
    assert len(same) == 7
    far = combine_forecasts([FakeForecaster("aqi", "2026-03-01"), FakeForecaster("pm25", "2026-05-01")], 7)
    assert list(far.columns) == ["date", "aqi"]


# ------------------------------------------------------------------ saved copy for the site

def test_site_snapshot_matches_the_api(tmp_path):
    from src import site_snapshot
    from src.model_store import saved_cities
    if not saved_cities("AQI", "live"):
        pytest.skip("no live models")
    snap = json.loads(site_snapshot.write(tmp_path / "s.json").read_text(encoding="utf-8"))
    with TestClient(app) as client:
        if client.app.state.models.source != "live":
            pytest.skip("API serves the 2015-2020 models")
        assert snap["cities"] == client.get("/api/cities").json()
        for city in ("Delhi", "Hyderabad"):
            assert snap["forecasts"][city] == client.get(f"/api/forecast/{city}?horizon=30").json()
            assert snap["observed"][city] == client.get(f"/api/observed/{city}?days=30").json()
        assert snap["forecast_leaderboards"]["PM2.5"] == client.get("/api/leaderboard/forecast?target=PM2.5").json()
        assert snap["health_leaderboard"] == client.get("/api/leaderboard/health").json()
