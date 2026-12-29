"""Figures comparing the advanced and classical models (3.5 in wide).

Run after src.run_forecasting (history) and scripts/phase3_tuning.py:
    python scripts/phase3_figures.py
Writes reports/phase3/figures/*.png.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.data_loader import CITIES  # noqa: E402
from src.run_forecasting import load_data  # noqa: E402

OUT = ROOT / "reports" / "phase3" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
REP = ROOT / "reports" / "forecasting"
INK, MUTED, GRID = "#1f1f1e", "#6b6a64", "#e4e3de"
CLASSICAL, ADVANCED, NAIVE = "#2a78d6", "#eb6834", "#a3a29c"
CITY_COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#8b5cf6", "#d4a017", "#c2185b"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 7.5, "axes.titleweight": "bold",
                     "legend.fontsize": 6.3, "legend.frameon": False, "savefig.dpi": 300, "figure.facecolor": "white"})
W = 3.45
CLASS_MODELS, ADV_MODELS = ["ARIMA", "SARIMA", "Holt-Winters"], ["LSTM", "XGBoost", "Prophet"]
BASES = ["Naive (last value)", "Seasonal naive (weekly)", "Seasonal naive (annual)"]


def save(fig, name):
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    print("wrote", name)


def dataset_plot():
    data = load_data(list(CITIES), "AQI", "history")
    fig, ax = plt.subplots(figsize=(W, 1.85))
    for c, col in zip(CITIES, CITY_COLORS):
        s = data[c]["value"].rolling(30, min_periods=15).mean()
        ax.plot(s.index, s.values, lw=0.9, color=col, label=c)
    ax.set_ylabel("AQI, 30-day mean")
    ax.legend(ncol=3, loc="upper right", handlelength=1.2, columnspacing=0.8)
    ax.set_ylim(0, None)
    save(fig, "p3_dataset.png")


def workflow():
    steps = [("CPCB data", "6 cities\n2015-2020"), ("Preprocess", "gap fill, CO fix\nlog(1+x)"),
             ("Diagnose", "ADF, KPSS\nACF, STL"), ("Classical", "ARIMA, SARIMA\nHolt-Winters"),
             ("Advanced", "LSTM/GRU\nXGBoost, Prophet"), ("Tune", "grid on a\nvalidation block"),
             ("Evaluate", "6 test windows\nvs naive"), ("Select", "lowest mean\nRMSE per city")]
    fig, ax = plt.subplots(figsize=(W, 1.75))
    ax.set_xlim(0, 4); ax.set_ylim(0, 2); ax.axis("off")
    pos = [(i, 1) for i in range(4)] + [(3 - i, 0) for i in range(4)]   # snake: left-to-right, then back
    for i, ((t, sub), (cx, cy)) in enumerate(zip(steps, pos)):
        adv = i in (4, 5)
        ax.add_patch(FancyBboxPatch((cx + 0.06, cy + 0.12), 0.88, 0.76, boxstyle="round,pad=0.01,rounding_size=0.05",
                                    fc="#fdeee6" if adv else "#eef3fb", ec=ADVANCED if adv else CLASSICAL, lw=0.8))
        ax.text(cx + 0.5, cy + 0.66, t, ha="center", va="center", fontsize=7, fontweight="bold", color=INK)
        ax.text(cx + 0.5, cy + 0.36, sub, ha="center", va="center", fontsize=5.0, color=MUTED, linespacing=1.1)
    arrow = dict(arrowstyle="-|>", color=MUTED, lw=0.7)
    for i in range(3):
        ax.annotate("", xy=(i + 1.06, 1.5), xytext=(i + 0.94, 1.5), arrowprops=arrow)
        ax.annotate("", xy=(2.94 - i, 0.5), xytext=(3.06 - i, 0.5), arrowprops=arrow)
    ax.annotate("", xy=(3.5, 0.88), xytext=(3.5, 1.12), arrowprops=arrow)
    save(fig, "p3_workflow.png")


def winter_forecast():
    f = pd.read_csv(REP / "forecasts.csv", parse_dates=["date"])
    d = f[(f.city == "Delhi")]
    w = d.groupby("window").date.min().sort_values()
    win = int(w[(w.dt.month.isin([10, 11]))].index[-1])   # the Oct-Nov window
    part = d[d.window == win]
    m = pd.read_csv(REP / "metrics.csv")
    rm = m[(m.city == "Delhi") & (m.window == win)].set_index("model")["rmse"]
    fig, ax = plt.subplots(figsize=(W, 2.0))
    ax.plot(part.date, part.actual, color=INK, lw=1.4, label="Measured")
    styles = [("Naive (last value)", NAIVE, ":"), ("SARIMA", CLASSICAL, "-"), ("ARIMA", "#8fb7e8", "--"),
              ("Prophet", ADVANCED, "-"), ("LSTM", "#f2a07b", "--"), ("XGBoost", "#b2471c", "-.")]
    for name, col, ls in styles:
        ax.plot(part.date, part[name], color=col, ls=ls, lw=1.0, label=f"{name} ({rm[name]:.0f})")
    ax.set_ylabel("AQI")
    ax.legend(ncol=2, loc="upper left", handlelength=1.6, columnspacing=0.8)
    ax.xaxis.set_major_locator(matplotlib.dates.DayLocator(bymonthday=[1, 8, 15, 22]))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
    save(fig, "p3_delhi_winter.png")
    return part.date.min().date().isoformat(), part.date.max().date().isoformat(), {k: round(float(v), 1) for k, v in rm.items()}


def best_bars():
    s = pd.read_csv(REP / "multiwindow_summary.csv")
    rows = []
    for c in CITIES:
        g = s[s.city == c].set_index("model")["mean_rmse"]
        rows.append((c, g[BASES].min(), g[CLASS_MODELS].min(), g[ADV_MODELS].min()))
    x = np.arange(len(rows)); bw = 0.27
    fig, ax = plt.subplots(figsize=(W, 1.95))
    ax.bar(x - bw, [r[1] for r in rows], bw, color=NAIVE, label="Best naive")
    ax.bar(x, [r[2] for r in rows], bw, color=CLASSICAL, label="Best classical")
    ax.bar(x + bw, [r[3] for r in rows], bw, color=ADVANCED, label="Best advanced")
    ax.set_xticks(x, [r[0][:3] if len(r[0]) > 7 else r[0] for r in rows])
    ax.set_ylabel("Mean RMSE (AQI)")
    ax.set_ylim(0, 125)
    ax.legend(ncol=3, loc="upper center")
    save(fig, "p3_best_bars.png")


def tuning_plot():
    path = ROOT / "reports" / "phase3" / "tuning" / "test_summary.csv"
    if not path.exists():
        print("tuning results missing; skipped"); return
    t = pd.read_csv(path)
    fig, axes = plt.subplots(1, 2, figsize=(W, 1.75), sharey=False)
    for ax, fam in zip(axes, ["XGBoost", "LSTM/GRU"]):
        g = t[t.family == fam].pivot(index="city", columns="which", values="rmse").reindex(list(CITIES))
        x = np.arange(len(g)); bw = 0.38
        ax.bar(x - bw / 2, g["default"], bw, color=NAIVE, label="Default")
        ax.bar(x + bw / 2, g["tuned"], bw, color=ADVANCED, label="Tuned")
        ax.set_xticks(x, [c[:3] for c in g.index], fontsize=5.8, rotation=45); ax.set_title(fam)
    axes[0].set_ylabel("Test RMSE (AQI)"); axes[0].legend(loc="upper right")
    save(fig, "p3_tuning.png")


if __name__ == "__main__":
    dataset_plot()
    workflow()
    info = winter_forecast()
    best_bars()
    tuning_plot()
    (OUT / "winter_window.json").write_text(json.dumps(info, indent=1))
    print(info)
