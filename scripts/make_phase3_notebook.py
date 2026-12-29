"""Write notebooks/03_advanced_models.ipynb (advanced models demo) and execute it in place.

Run:  python scripts/make_phase3_notebook.py
"""
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks" / "03_advanced_models.ipynb"
md, code = nbformat.v4.new_markdown_cell, nbformat.v4.new_code_cell

cells = [
    md("# Advanced models against the classical ones\n\n"
       "One city end to end with the project's own modules (the same code the full evaluation runs):\n\n"
       "1. Load the cleaned daily AQI series.\n"
       "2. Fit the classical models and the advanced models (LSTM, XGBoost, Prophet) on the final 30-day window.\n"
       "3. Score every model and the naive baselines with RMSE, MAE and MAPE and plot the forecasts.\n"
       "4. Load the six-window comparison and the hyperparameter-tuning results for all cities.\n\n"
       "Change `CITY` in the next cell to demonstrate another city."),
    code("import os, sys, warnings\nfrom pathlib import Path\n\n"
         "ROOT = Path.cwd().parent if Path.cwd().name == \"notebooks\" else Path.cwd()\n"
         "os.chdir(ROOT); sys.path.insert(0, str(ROOT))\nwarnings.filterwarnings(\"ignore\")\n\n"
         "import json\nimport numpy as np\nimport pandas as pd\nimport matplotlib.pyplot as plt\n\n"
         "from src.data_loader import load_all_cities\n"
         "from src.preprocessing import TEST_DAYS, to_model_space, from_model_space\n"
         "from src.models.statistical import arima_forecast, sarima_forecast, holt_winters_forecast\n"
         "from src.models.deep_models import lstm_forecast\n"
         "from src.models.ml_models import xgboost_forecast\n"
         "from src.models.prophet_model import prophet_forecast\n"
         "from src.models.baselines import BASELINES\n"
         "from src.evaluation import forecast_metrics\n\n"
         "warnings.filterwarnings(\"ignore\")\n"
         "plt.rcParams.update({\"figure.dpi\": 110, \"axes.grid\": True, \"grid.alpha\": 0.25})\n"
         "pd.set_option(\"display.precision\", 2)\n\nCITY = \"Delhi\""),
    md("## 1. Data\n\nDaily CPCB AQI on a complete calendar; gaps of up to 21 days interpolated and flagged (never scored). "
       "Models are fitted on log(1 + AQI). The last 30 days are the test window."),
    code("df = load_all_cities([CITY])[CITY]\n"
         "train, test = df.iloc[:-TEST_DAYS], df.iloc[-TEST_DAYS:]\n"
         "y = to_model_space(train[\"value\"])\n"
         "print(f\"{CITY}: {df.index.min().date()} to {df.index.max().date()}, {len(df)} days; \"\n"
         "      f\"test window {test.index[0].date()} to {test.index[-1].date()}\")\n"
         "df[\"value\"].rolling(30).mean().plot(figsize=(9, 2.6), title=f\"{CITY}: daily AQI, 30-day mean\");"),
    md("## 2. Fit every model on the same training data\n\n"
       "Classical: ARIMA, SARIMA with annual Fourier terms, Holt-Winters. "
       "Advanced: LSTM (direct 30-step output, one seed here; the full evaluation averages three), "
       "XGBoost on lag features (recursive), Prophet."),
    code("models = {\n"
         "    \"ARIMA\": lambda: arima_forecast(y, TEST_DAYS),\n"
         "    \"SARIMA\": lambda: sarima_forecast(y, TEST_DAYS),\n"
         "    \"Holt-Winters\": lambda: holt_winters_forecast(y, TEST_DAYS),\n"
         "    \"LSTM\": lambda: lstm_forecast(y, TEST_DAYS),\n"
         "    \"XGBoost\": lambda: xgboost_forecast(y, TEST_DAYS),\n"
         "    \"Prophet\": lambda: prophet_forecast(y, TEST_DAYS),\n"
         "}\n"
         "forecasts, configs = {}, {}\n"
         "for name, run in models.items():\n"
         "    pred, cfg = run()\n"
         "    forecasts[name] = np.clip(from_model_space(np.asarray(pred, float)), 0, None)\n"
         "    configs[name] = cfg\n"
         "for name, fn in BASELINES.items():\n"
         "    forecasts[name] = np.clip(from_model_space(np.asarray(fn(y, TEST_DAYS), float)), 0, None)\n"
         "pd.Series(configs, name=\"configuration\").to_frame()"),
    md("## 3. Score and plot\n\nRMSE (used to pick the winner), MAE and MAPE, on measured days only."),
    code("observed = ~test[\"is_interpolated\"].to_numpy()\n"
         "family = {**{m: \"classical\" for m in [\"ARIMA\", \"SARIMA\", \"Holt-Winters\"]},\n"
         "          **{m: \"advanced\" for m in [\"LSTM\", \"XGBoost\", \"Prophet\"]}, **{b: \"naive\" for b in BASELINES}}\n"
         "scores = pd.DataFrame({n: forecast_metrics(test[\"value\"], f, mask=observed) for n, f in forecasts.items()}).T\n"
         "scores.insert(0, \"family\", pd.Series(family))\n"
         "scores[[\"family\", \"rmse\", \"mae\", \"mape\"]].sort_values(\"rmse\")"),
    code("fig, ax = plt.subplots(figsize=(9, 3.4))\n"
         "ax.plot(df.index[-90:], df[\"value\"].iloc[-90:], color=\"black\", lw=1.6, label=\"Measured\")\n"
         "styles = {\"Naive (last value)\": (\"grey\", \":\"), \"SARIMA\": (\"tab:blue\", \"-\"), \"ARIMA\": (\"tab:blue\", \"--\"),\n"
         "          \"Prophet\": (\"tab:orange\", \"-\"), \"LSTM\": (\"tab:orange\", \"--\"), \"XGBoost\": (\"tab:red\", \"-.\")}\n"
         "for name, (c, ls) in styles.items():\n"
         "    ax.plot(test.index, forecasts[name], color=c, ls=ls, lw=1.2, label=f\"{name} ({scores.loc[name, 'rmse']:.0f})\")\n"
         "ax.set_title(f\"{CITY}: 30-day forecasts on the final window (RMSE in brackets)\"); ax.legend(ncol=3, fontsize=8);"),
    md("## 4. All cities: six rolling windows\n\n"
       "One window can mislead, so the full evaluation (`python -m src.run_forecasting`) scores every model on six 30-day "
       "windows per city. The table below is its saved result: mean RMSE per model and city."),
    code("s = pd.read_csv(\"reports/forecasting/multiwindow_summary.csv\")\n"
         "table = s.pivot(index=\"city\", columns=\"model\", values=\"mean_rmse\")[\n"
         "    [\"ARIMA\", \"SARIMA\", \"Holt-Winters\", \"LSTM\", \"XGBoost\", \"Prophet\", \"Naive (last value)\"]]\n"
         "table[\"winner\"] = table.drop(columns=\"Naive (last value)\").idxmin(axis=1)\n"
         "table.round(1)"),
    md("## 5. Hyperparameter tuning\n\n"
       "`python scripts/phase3_tuning.py` tunes XGBoost (depth, learning rate, trees) and the recurrent model "
       "(LSTM or GRU, units, lookback) on a validation block inside each training period, then scores the default "
       "and tuned settings on the test windows."),
    code("print(json.dumps(json.load(open(\"reports/phase3/tuning/chosen.json\")), indent=1))\n"
         "t = pd.read_csv(\"reports/phase3/tuning/test_summary.csv\")\n"
         "t.pivot_table(index=\"city\", columns=[\"family\", \"which\"], values=\"rmse\").round(1)"),
]
nb = nbformat.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
NotebookClient(nb, timeout=900, kernel_name="python3", resources={"metadata": {"path": str(ROOT / "notebooks")}}).execute()
nbformat.write(nb, OUT)
print("wrote", OUT)
