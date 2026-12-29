# Airware

[![Tests](https://github.com/shreyash28-hub/Aqi-forecasting-and-health-prediction-System/actions/workflows/tests.yml/badge.svg)](https://github.com/shreyash28-hub/Aqi-forecasting-and-health-prediction-System/actions/workflows/tests.yml)

Airware forecasts air quality up to 30 days ahead for six Indian cities and turns the forecast
into a day-by-day health-risk estimate for each user.

**[Open the live site](https://aqi-forecasting-and-health-predicti.vercel.app)** ·
[API docs](https://airware-api.onrender.com/docs) (the API sleeps when idle, so its first
response can take up to a minute)

![Airware dashboard showing the 7-day AQI forecast for Delhi](docs/images/dashboard.png)

## What it does

- **Air-quality forecasts:** AQI, PM2.5 and NO2 for Delhi, Bengaluru, Chennai, Hyderabad, Lucknow
  and Ahmedabad, retrained every night and adjusted during the day with the latest station readings.
- **Personal health risk:** a saved health profile and the forecast give a risk level (Low, Moderate,
  High or Severe), a score and a confidence for each day.
- **Hospital map:** nearby hospitals with contact details, shown when the risk is high.
- **Model leaderboards:** every model's error on the site, next to a simple baseline.

Forecasts, leaderboards and the hospital map are public. Only the health profile, risk estimates
and history need an account.

> Risk results are estimates for decision support, not a medical diagnosis.

## How it works

```mermaid
flowchart LR
    A[CPCB station readings<br/>via OpenAQ] --> B[Nightly refresh<br/>GitHub Actions]
    B -->|models and forecasts| C[Supabase Storage]
    C --> D[FastAPI on Render]
    A -->|today's readings| D
    D --> E[Next.js site on Vercel]
    E -->|sign-in| F[Supabase Auth]
    D <-->|profiles and history| G[Supabase Postgres<br/>row-level security]
```

| Part | Built with |
|---|---|
| Site | Next.js, React, TypeScript, Tailwind CSS, shadcn/ui, ECharts, Leaflet |
| API | FastAPI, Python 3.12 |
| Forecasting | statsmodels (ARIMA, SARIMA, Holt-Winters), Prophet, XGBoost, PyTorch (LSTM) |
| Health risk | scikit-learn (Random Forest, MLP), XGBoost |
| Database and sign-in | Supabase (PostgreSQL, Auth, row-level security) |

## Results

### AQI forecasting

Average error (RMSE, in AQI points; lower is better) over six separate 30-day test periods per
city, on 2015-2020 data. The baseline is the best of three simple rules, such as repeating the
last measured value.

| City | Best model | Error | Baseline error | Improvement |
|---|---|---|---|---|
| Delhi | SARIMA | 69.2 | 98.9 | 30% |
| Lucknow | Prophet | 55.9 | 83.2 | 33% |
| Ahmedabad | Holt-Winters | 57.4 | 60.7 | 5% |
| Chennai | ARIMA | 37.4 | 42.9 | 13% |
| Bengaluru | SARIMA | 19.3 | 25.5 | 24% |
| Hyderabad | Prophet | 22.4 | 25.9 | 14% |

The live site uses separate models trained on data since February 2025. Their current scores are
on the [Models page](https://aqi-forecasting-and-health-predicti.vercel.app/models).

### Health risk

Scores on a held-out 20% of the training dataset. The dataset is a constructed one, so they show how
well the models learned it, not how accurate they are for real patients
([details](data/README.md)).

| Model | Risk level: weighted F1 | Risk score: RMSE | Risk score: R² |
|---|---|---|---|
| **MLP (used)** | **0.873** | **0.198** | **0.986** |
| XGBoost | 0.858 | 0.296 | 0.968 |
| Random Forest | 0.845 | 0.403 | 0.940 |

### Known limits

- Winter is harder to forecast: in most cities, errors in the November to February tests were well
  above those for April to October ([winter test](reports/forecasting/live/winter.md)).
- City values use every CPCB station available on OpenAQ (97 of 111). Measured daily AQI differs from
  CPCB's figure by 3.8 points on average ([comparison](reports/live_aqi_vs_cpcb.md)); forecasts differ by more.
- The site uses India's CPCB scale, which gives different numbers from the US scale many apps use.

## Run it locally

You need Python 3.12 and Node.js 22 or later. The commands are for Windows PowerShell.

**1. API**

```powershell
python -m venv venv
venv\Scripts\pip install -r requirements.lock.txt --extra-index-url https://download.pytorch.org/whl/cpu
copy .env.example .env
venv\Scripts\python -m uvicorn src.api.main:app --port 8000
```

The API runs at `http://localhost:8000/docs`. The models in the repository are a backup copy from
28 December 2026; for current forecasts, set `LIVE_BUNDLE_URL` in `.env` to the address in [`render.yaml`](render.yaml).

**2. Site** (in a second terminal)

```powershell
cd frontend
npm install
npm run dev
```

The site runs at `http://localhost:3000`. Accounts need a Supabase project: see
[`supabase/README.md`](supabase/README.md).

**3. Tests**

```powershell
venv\Scripts\python -m pytest tests -q
```

They work with the models in the repository. GitHub runs them on every push against the current live
models, along with the site's lint, type check and build.

## Project layout

| Path | Contents |
|---|---|
| `src/` | Data loading, forecasting, live refresh |
| `src/health/` | Health-risk models |
| `src/api/` | FastAPI backend |
| `frontend/` | Next.js site ([README](frontend/README.md)) |
| `models/` | Saved models |
| `reports/` | Evaluation results and written findings |
| `notebooks/` | Model analysis |
| `supabase/` | Database schema and setup |
| `tests/` | Backend tests |

**More documentation:** [pipelines and API reference](docs/pipelines.md) ·
[live refresh](docs/live_refresh.md) · [deployment](docs/deployment.md) ·
[forecasting findings](reports/forecasting/findings.md) · [datasets](data/README.md)

## Data sources

- Air quality: Central Pollution Control Board (CPCB) stations, through [OpenAQ](https://openaq.org) and the
  [Air Quality Data in India (2015-2020)](https://www.kaggle.com/datasets/rohanrao/air-quality-data-in-india)
  dataset on Kaggle.
- Hospitals and maps: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL).
