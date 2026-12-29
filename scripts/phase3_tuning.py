"""Hyperparameter tuning of the advanced models (XGBoost, LSTM and GRU).

Uses the benchmark data (2015-2020, six cities, AQI) and the same six rolling 30-day test
windows as the main comparison (``src.run_forecasting``). Tuning never sees the test days:

1. Inside each window, the last 30 days of the training data are held out as a validation
   block. Every grid setting is fitted on the data before it and scored on it (RMSE on
   measured days, AQI scale).
2. For each city and model family, the setting with the lowest mean validation RMSE over
   the six windows is chosen.
3. The chosen setting and the default setting are refitted on the full training data of
   every window and scored on the test window. Neural nets are averaged over seeds 42-44,
   as in the main comparison.

Run:  python scripts/phase3_tuning.py [--jobs 11]
Writes reports/phase3/tuning/ (validation.csv, test.csv, chosen.json, summary.md, figure).
"""
from __future__ import annotations

import argparse
import copy
import itertools
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.data_loader import CITIES  # noqa: E402
from src.evaluation import forecast_metrics  # noqa: E402
from src.preprocessing import N_WINDOWS, TEST_DAYS, WINDOW_STEP, from_model_space, to_model_space  # noqa: E402
from src.run_forecasting import load_data, window_splits  # noqa: E402

OUT = ROOT / "reports" / "phase3" / "tuning"
SEEDS = (42, 43, 44)
XGB_GRID = [dict(max_depth=d, learning_rate=lr, n_estimators=n)
            for d, lr, n in itertools.product((3, 4, 6), (0.03, 0.1), (200, 400))]
XGB_DEFAULT = dict(max_depth=4, learning_rate=0.03, n_estimators=400)
NN_GRID = [dict(cell=c, hidden=h, lookback=lb)
           for c, h, lb in itertools.product(("LSTM", "GRU"), (32, 64), (30, 60, 90))]
NN_DEFAULT = dict(cell="LSTM", hidden=64, lookback=60)


def key(cfg: dict) -> str:
    return ", ".join(f"{k}={v}" for k, v in cfg.items())


# ------------------------------------------------------------------ XGBoost with settings
def xgb_forecast(train: pd.Series, horizon: int, cfg: dict) -> np.ndarray:
    from xgboost import XGBRegressor
    from src.models.ml_models import make_features, predict_xgboost
    X = make_features(train)
    ok = X.notna().all(axis=1)
    model = XGBRegressor(subsample=0.8, colsample_bytree=0.8, min_child_weight=5, random_state=42, n_jobs=1, **cfg)
    model.fit(X[ok], train[ok])
    return predict_xgboost(model, train, horizon)


# ------------------------------------------------------------------ LSTM / GRU with settings
def nn_forecast(train: pd.Series, horizon: int, cfg: dict, seed: int) -> np.ndarray:
    """Same training recipe as src.models.deep_models, with cell type, units and lookback as settings."""
    import torch
    from torch import nn
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    np.random.seed(seed)
    lb = cfg["lookback"]
    mu, sigma = float(train.mean()), float(train.std())
    y = ((train - mu) / sigma).to_numpy(dtype=np.float32)
    doy = train.index.dayofyear.to_numpy()
    feats = np.column_stack([y, np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)]).astype(np.float32)
    X = np.stack([feats[i - lb:i] for i in range(lb, len(y) - horizon + 1)])
    Y = np.stack([y[i:i + horizon] for i in range(lb, len(y) - horizon + 1)]).astype(np.float32)
    n_val = max(1, int(len(X) * 0.1))
    X_tr, Y_tr = torch.from_numpy(X[:-n_val]), torch.from_numpy(Y[:-n_val])
    X_va, Y_va = torch.from_numpy(X[-n_val:]), torch.from_numpy(Y[-n_val:])
    rnn_cls = nn.LSTM if cfg["cell"] == "LSTM" else nn.GRU

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.rnn = rnn_cls(3, cfg["hidden"], batch_first=True)
            self.head = nn.Sequential(nn.Dropout(0.2), nn.Linear(cfg["hidden"], horizon))

        def forward(self, x):
            out, _ = self.rnn(x)
            return self.head(out[:, -1, :])

    model = Net()
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.MSELoss()
    best, best_state, bad = np.inf, None, 0
    for _ in range(150):
        model.train()
        perm = torch.randperm(len(X_tr))
        for i in range(0, len(perm), 64):
            idx = perm[i:i + 64]
            opt.zero_grad()
            loss_fn(model(X_tr[idx]), Y_tr[idx]).backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            val = loss_fn(model(X_va), Y_va).item()
        if val < best - 1e-5:
            best, best_state, bad = val, copy.deepcopy(model.state_dict()), 0
        else:
            bad += 1
            if bad >= 15:
                break
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        pred = model(torch.from_numpy(feats[None, -lb:])).numpy()[0]
    return pred * sigma + mu


# ------------------------------------------------------------------ one (city, window) task
def score(model_space_pred: np.ndarray, actual: pd.DataFrame) -> float:
    yhat = np.clip(from_model_space(np.asarray(model_space_pred, float)), 0, None)
    return forecast_metrics(actual["value"], yhat, mask=~actual["is_interpolated"].to_numpy())


def validation_task(args):
    city, w, train = args
    inner, val = train.iloc[:-TEST_DAYS], train.iloc[-TEST_DAYS:]
    y = to_model_space(inner["value"])
    rows = []
    for cfg in XGB_GRID:
        rows.append({"city": city, "window": w, "family": "XGBoost", "config": key(cfg),
                     "val_rmse": score(xgb_forecast(y, TEST_DAYS, cfg), val)["rmse"]})
    for cfg in NN_GRID:
        rows.append({"city": city, "window": w, "family": "LSTM/GRU", "config": key(cfg),
                     "val_rmse": score(nn_forecast(y, TEST_DAYS, cfg, 42), val)["rmse"]})
    return rows


def test_task(args):
    city, w, train, test, configs = args
    y = to_model_space(train["value"])
    rows = []
    for family, which, cfg in configs:
        if family == "XGBoost":
            m = score(xgb_forecast(y, TEST_DAYS, cfg), test)
        else:   # average the metrics over the three seeds, as in the main comparison
            ms = [score(nn_forecast(y, TEST_DAYS, cfg, s), test) for s in SEEDS]
            m = {k: float(np.mean([x[k] for x in ms])) for k in ms[0]}
        rows.append({"city": city, "window": w, "family": family, "which": which, "config": key(cfg),
                     "test_start": test.index[0].date().isoformat(), **m})
    return rows


def parse(cfg_key: str) -> dict:
    out = {}
    for part in cfg_key.split(", "):
        k, v = part.split("=")
        out[k] = v if k == "cell" else (float(v) if "." in v else int(v))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    jobs = ap.parse_args().jobs
    OUT.mkdir(parents=True, exist_ok=True)
    data = load_data(list(CITIES), "AQI", "history")
    splits = {(c, w): (tr, te) for c, df in data.items()
              for w, tr, te in window_splits(df, TEST_DAYS, N_WINDOWS, WINDOW_STEP)}
    t0 = time.perf_counter()
    with Pool(jobs) as pool:
        val_rows = [r for rows in pool.map(validation_task, [(c, w, tr) for (c, w), (tr, _) in splits.items()]) for r in rows]
    val = pd.DataFrame(val_rows)
    val.to_csv(OUT / "validation.csv", index=False)
    print(f"validation done in {time.perf_counter() - t0:.0f}s", flush=True)

    mean_val = val.groupby(["city", "family", "config"])["val_rmse"].mean().reset_index()
    chosen = {}
    for (city, family), g in mean_val.groupby(["city", "family"]):
        chosen.setdefault(city, {})[family] = g.sort_values("val_rmse").iloc[0]["config"]
    (OUT / "chosen.json").write_text(json.dumps(chosen, indent=2), encoding="utf-8")
    print(json.dumps(chosen, indent=1), flush=True)

    tasks = []
    for (c, w), (tr, te) in splits.items():
        cfgs = [("XGBoost", "default", XGB_DEFAULT), ("XGBoost", "tuned", parse(chosen[c]["XGBoost"])),
                ("LSTM/GRU", "default", NN_DEFAULT), ("LSTM/GRU", "tuned", parse(chosen[c]["LSTM/GRU"]))]
        tasks.append((c, w, tr, te, cfgs))
    with Pool(jobs) as pool:
        test_rows = [r for rows in pool.map(test_task, tasks) for r in rows]
    test = pd.DataFrame(test_rows)
    test.to_csv(OUT / "test.csv", index=False)
    print(f"all done in {time.perf_counter() - t0:.0f}s", flush=True)

    s = test.groupby(["city", "family", "which"])[["rmse", "mae", "mape"]].mean().round(2).reset_index()
    s.to_csv(OUT / "test_summary.csv", index=False)
    print(s.to_string(index=False))


if __name__ == "__main__":
    main()
