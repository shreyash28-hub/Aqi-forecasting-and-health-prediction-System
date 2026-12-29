"""API tests. Run: python -m pytest tests -q"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.aqi import city_sub_index, floor_to_pollutants, sub_index
from src.data_loader import CITIES
from src.model_store import forecast_air
from src.nowcast import apply_signals, load_signals, stale_pollutants

FULL_PROFILE = {"age": 67, "gender": "M", "condition": "COPD", "smoker": False, "bmi": 27.5,
                "exercise_hours": 1.0, "outdoor_hours": 3.0, "mask_usage": "No",
                "occupation": "Retired", "area_type": "Industrial", "family_history": True}
MINIMAL_PROFILE = {"age": 30, "gender": "F", "condition": "No Condition", "smoker": False,
                   "occupation": "Indoor Worker", "area_type": "Residential", "mask_usage": "Sometimes",
                   "outdoor_hours": 2.0}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # runs the lifespan, i.e. loads every model once
        yield c


def test_health(client):
    r = client.get("/api/health").json()
    assert r["status"] == "ok"
    assert r["cities"] == 6 and r["forecasters"] == 18
    assert len(r["health_models"]) == 4


def test_cities(client):
    cities = client.get("/api/cities").json()
    assert sorted(c["city"] for c in cities) == sorted(CITIES)
    assert all(set(c["targets"]) == {"AQI", "PM2.5", "NO2"} for c in cities)


@pytest.mark.parametrize("horizon", [7, 30])
def test_forecast_matches_saved_models(client, horizon):
    r = client.get(f"/api/forecast/Delhi?horizon={horizon}")
    assert r.status_code == 200
    body = r.json()
    svc = client.app.state.models
    assert len(body["days"]) == len(svc.air_forecast("Delhi", horizon))
    expected = forecast_air("Delhi", 30, svc.source)
    expected, _ = floor_to_pollutants(expected)   # AQI never below its PM2.5/NO2 sub-index (before nowcast)
    first = pd.Timestamp(body["origin_date"]) + pd.Timedelta(days=1)
    if svc.source == "live":   # today's readings so far nudge the first days (src/nowcast.py)
        signals = load_signals()
        expected, used = apply_signals("Delhi", expected, signals)
        assert (used is not None) == (body["readings_as_of"] is not None)
        if used:   # floored again, leaving out a pollutant with no reading today
            expected, _ = floor_to_pollutants(expected, skip=stale_pollutants(signals["Delhi"]))
        # models a day or two old: the forecast starts today, not on a day already past
        today = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None).normalize()
        upcoming = expected[expected["date"] >= today]
        if len(upcoming):          # nothing left (a checkout with old models): served as stored
            expected = upcoming
            first = max(first, today)
    expected = expected.iloc[:horizon]
    # all of the horizon, or what is left of the stored 30 days when the models are older
    assert len(body["days"]) == len(expected) >= 1
    got = np.array([d["aqi"] for d in body["days"]])
    assert np.allclose(got, expected["aqi"].round(1), atol=0.051)
    assert body["days"][0]["date"] == first.date().isoformat()
    assert {"AQI", "PM2.5", "NO2"} <= set(body["models"])


def test_served_aqi_never_below_pollutant_subindex(client):
    """AQI is the largest sub-index, so no served day may have PM2.5 or NO2 implying more - except
    for a pollutant with no reading today while AQI has one: its forecast is stale and must not
    override the AQI's correction from real station data (src/nowcast.stale_pollutants)."""
    signals = load_signals()
    for city in CITIES:
        body = client.get(f"/api/forecast/{city}?horizon=30").json()
        df = pd.DataFrame(body["days"])
        stale = stale_pollutants(signals[city]) if body.get("readings_as_of") else ()
        for col, pollutant in (("pm25", "PM2.5"), ("no2", "NO2")):
            if col in stale:
                continue
            # aqi and the pollutant are rounded to 0.1 independently, and a breakpoint band's slope
            # can be > 1 (PM2.5 90-120 -> 200-300 is 3.33), so a 0.05 rounding error on the
            # pollutant can read as a larger gap on the AQI scale: 1.0 comfortably covers display
            # rounding while still catching a real inconsistency (tens of points, per the winter test)
            si = city_sub_index(df[col].astype(float), pollutant).to_numpy()
            assert (si <= df["aqi"].to_numpy() + 1.0).all(), (city, col)


def test_stale_pollutants():
    assert stale_pollutants({"aqi": {}, "pm25": {}, "no2": {}}) == ()
    assert stale_pollutants({"aqi": {}, "no2": {}}) == ("pm25",)        # PM2.5 had no reading today
    assert stale_pollutants({"pm25": {}}) == ()                          # AQI not corrected: nothing stale
    df = pd.DataFrame({"aqi": [100.0], "pm25": [80.0], "no2": [20.0]})
    assert floor_to_pollutants(df, skip=("pm25",))[1] == 0              # stale PM2.5 can't raise the AQI
    assert floor_to_pollutants(df)[1] == 1


def test_floor_to_pollutants():
    df = pd.DataFrame({"aqi": [150.0, 300.0, 80.0, 90.0], "pm25": [80.0, 80.0, np.nan, 20.0],
                       "no2": [20.0, 20.0, 200.0, 20.0]})
    out, raised = floor_to_pollutants(df)
    # PM2.5 80 is about 170 (the table's 60-90 band maps to 100-200); NO2 200 about 215; NaN PM2.5 is ignored
    assert raised == 2
    assert np.allclose(out["aqi"], [167, 300.0, 215, 90.0], atol=10)
    assert df["aqi"].tolist() == [150.0, 300.0, 80.0, 90.0]                # input untouched
    assert floor_to_pollutants(pd.DataFrame({"aqi": [50.0]}))[1] == 0       # nothing to floor against


def test_city_sub_index_flattens_where_the_scale_does():
    """CPCB averages hourly indices, so a polluted day's index is below the table's value for its mean."""
    conc = pd.Series([20.0, 145.0, 5000.0, np.nan])
    si, table = city_sub_index(conc, "PM2.5"), sub_index(conc, "PM2.5")
    assert abs(si[0] - table[0]) < 5 and 285 < si[1] < 310 < table[1]
    assert si[2] <= 500 and np.isnan(si[3])


def test_forecast_city_is_case_insensitive(client):
    assert client.get("/api/forecast/delhi").json()["city"] == "Delhi"


@pytest.mark.parametrize("horizon", [0, 31, -1])
def test_forecast_rejects_bad_horizon(client, horizon):
    assert client.get(f"/api/forecast/Delhi?horizon={horizon}").status_code == 422


def test_forecast_unknown_city(client):
    r = client.get("/api/forecast/Atlantis")
    assert r.status_code == 404 and "Available" in r.json()["detail"]


def test_risk_full_profile(client):
    r = client.post("/api/risk/predict", json={"city": "Delhi", "horizon": 7, "profile": FULL_PROFILE})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["feature_set"] == "aqi_pm25_no2"
    assert body["imputed_fields"] == []
    assert len(body["days"]) == 7
    for d in body["days"]:
        assert abs(sum(d["probabilities"].values()) - 1) < 0.01
        assert d["risk_level"] in ("Low", "Moderate", "High", "Severe")
        assert d["borderline"] == (d["risk_level"] != d["score_level"])
    s = body["summary"]
    assert s["show_hospitals"] == (s["highest_alert_level"] in ("High", "Severe"))
    assert sum(s["days_by_level"].values()) == 7
    assert "not a medical diagnosis" in body["disclaimer"]


def test_risk_minimal_profile_reports_imputed_fields(client):
    body = client.post("/api/risk/predict", json={"city": "Chennai", "profile": MINIMAL_PROFILE}).json()
    assert set(body["imputed_fields"]) == {"bmi", "exercise_hours", "family_history"}
    assert any("typical values" in w for w in body["warnings"])


def test_risk_rises_with_vulnerability(client):
    healthy = client.post("/api/risk/predict", json={"city": "Delhi", "profile": {
        **FULL_PROFILE, "age": 25, "condition": "No Condition", "family_history": False,
        "mask_usage": "Yes", "area_type": "Residential", "occupation": "Indoor Worker"}}).json()
    copd = client.post("/api/risk/predict", json={"city": "Delhi", "profile": FULL_PROFILE}).json()
    assert np.mean([d["risk_score"] for d in copd["days"]]) > np.mean([d["risk_score"] for d in healthy["days"]])


def test_risk_warns_outside_training_range(client):
    body = client.post("/api/risk/predict", json={"city": "Delhi", "profile": {**FULL_PROFILE, "age": 105}}).json()
    assert any("outside the range" in w for w in body["warnings"])


@pytest.mark.parametrize("bad", [
    {"mask_usage": "Always"}, {"age": 0}, {"gender": "X"}, {"bmi": 5}, {"unexpected": 1},
])
def test_risk_rejects_invalid_profile(client, bad):
    r = client.post("/api/risk/predict", json={"city": "Delhi", "profile": {**FULL_PROFILE, **bad}})
    assert r.status_code == 422


def test_risk_requires_core_fields(client):
    r = client.post("/api/risk/predict", json={"city": "Delhi", "profile": {"age": 40, "gender": "M"}})
    assert r.status_code == 422


@pytest.mark.parametrize("field", ["occupation", "area_type", "mask_usage", "outdoor_hours"])
def test_risk_requires_exposure_fields(client, field):
    profile = {k: v for k, v in FULL_PROFILE.items() if k != field}
    r = client.post("/api/risk/predict", json={"city": "Delhi", "profile": profile})
    assert r.status_code == 422 and field in r.text


def test_profile_schema(client):
    s = client.get("/api/profile/schema").json()
    assert s["required"] == ["age", "gender", "condition", "smoker",
                             "occupation", "area_type", "mask_usage", "outdoor_hours"]
    assert "COPD" in s["choices"]["condition"]
    assert set(s["defaults_when_missing"]) == {"bmi", "exercise_hours", "family_history"}
    assert not set(s["required"]) & set(s["defaults_when_missing"])


@pytest.mark.parametrize("target", ["AQI", "PM2.5", "NO2"])
def test_forecast_leaderboard(client, target):
    b = client.get("/api/leaderboard/forecast", params={"target": target}).json()
    assert len(b["cities"]) == 6
    for c in b["cities"].values():
        assert c["ranking"] and c["deployed_model"]


def test_deployed_model_matches_leaderboard(client):
    cities = {c["city"]: c["targets"] for c in client.get("/api/cities").json()}
    for target in ("AQI", "PM2.5", "NO2"):
        board = client.get("/api/leaderboard/forecast", params={"target": target}).json()
        for city, c in board["cities"].items():
            assert cities[city][target] == c["deployed_model"], (target, city)


def test_health_leaderboard(client):
    b = client.get("/api/leaderboard/health").json()
    assert b["tasks"]["classification"]["selected"]["aqi_pm25_no2"] == "MLP"
    only = client.get("/api/leaderboard/health?task=regression").json()
    assert list(only["tasks"]) == ["regression"]


def test_observed_days_and_today_so_far(client):
    r = client.get("/api/observed/delhi?days=10")
    assert r.status_code == 200
    body = r.json()
    assert body["city"] == "Delhi"
    if client.app.state.models.source != "live":
        assert body["days"] == [] and body["today_so_far"] is None
        return
    days = body["days"]
    assert 1 <= len(days) <= 10 and [d["date"] for d in days] == sorted(d["date"] for d in days)
    assert all(d["aqi"] is None or 0 < d["aqi"] < 1000 for d in days)
    first_forecast = client.get("/api/forecast/Delhi?horizon=1").json()["days"][0]["date"]
    assert days[-1]["date"] < first_forecast          # observed days end before the forecast starts
    t = body["today_so_far"]
    assert t is None or (t["hours"] >= 6 and t["aqi"] > 0)


def test_observed_rejects_unknown_city_and_bad_days(client):
    assert client.get("/api/observed/Atlantis").status_code == 404
    assert client.get("/api/observed/Delhi?days=0").status_code == 422
    assert client.get("/api/observed/Delhi?days=500").status_code == 422
