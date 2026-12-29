# Keeping the live forecasts current

The site forecasts from today because the models are retrained every day on the latest CPCB
station readings (OpenAQ), and today's forecast is nudged with the readings so far
(`src/nowcast.py`). Two things keep this running without you:

| What | How often | Where it runs | What it does |
|---|---|---|---|
| **Daily refresh** | daily at 02:37 IST, again at 04:37 IST as a backup (GitHub often starts scheduled runs hours late) | GitHub Actions (`.github/workflows/refresh-live.yml`) | fetches the last 30 days of readings, merges them into the daily data, retrains the 18 live models, uploads one bundle to Supabase Storage, plus `site_snapshot.json`, the saved copy the site shows while the API is starting |
| **Hourly top-up** | every `LIVE_REFRESH_MINUTES` (e.g. 60) | inside the API | downloads the newest hourly readings (about 540 requests, 11 minutes, each city saved as soon as it is done) for today's figure; checks for a new daily bundle; reloads the forecasts |

Nothing is committed daily (the models are ~25 MB and change every run), and a running API
reloads by itself when its files change, so no redeploy or restart is needed. The copy in the repository is a backup, used only if the bundle
can't be downloaded (last updated 29 Dec 2026). To renew it, run `python -m src.live_bundle sync` with
`LIVE_BUNDLE_URL` set, run the tests, and commit `models/live` and `data/processed/live_*`. Do this
whenever a city's deployed model changes.

## On your own computer

```bash
venv\Scripts\python -m src.refresh_live                 # the daily refresh (about 15 minutes)
venv\Scripts\python -m src.refresh_live --nowcast-only  # just today's readings (about 10 minutes)
```

A running API picks the new files up within about 10 seconds of the next request. To have the
API itself fetch new readings, start it with `LIVE_REFRESH_MINUTES=60` set.

## One-time setup for the deployed site

1. **Supabase Storage:** create a bucket named `live` and make it **public** (Storage > New bucket > Public).
2. **GitHub repository settings > Secrets and variables > Actions**
   - Secrets: `OPENAQ_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` (the service-role key
     stays in GitHub; the API never gets it).
   - Variable: `LIVE_BUNDLE_URL` = `https://<project-ref>.supabase.co/storage/v1/object/public/live/live_bundle.tar.gz`
3. **Run the workflow once by hand** (Actions > Refresh live forecasts > Run workflow) to create the first bundle.
4. **API host (Render or Railway) environment variables:** `LIVE_BUNDLE_URL` (same URL),
   `LIVE_REFRESH_MINUTES=60`, `OPENAQ_API_KEY`. Install from `requirements.lock.txt`: the models are
   pickled files that only load under the library versions they were trained with, and the job and
   the API must use the same ones. If you change a version, change the file and retrain.

At startup the API downloads the latest bundle (falling back to the models in the repository if
that fails), and then checks again every `LIVE_REFRESH_MINUTES`.

## Limits

- Free hosting puts the API to sleep when idle; it loads the bundle again when it wakes. Until then the
  site shows the saved copy from the last daily refresh (forecasts, measurements, leaderboards).
- OpenAQ allows 60 requests a minute and about 2,000 an hour, for the job and the API together. The daily
  refresh and the hourly top-up are about 540 each (one per station and pollutant): at worst about 1,100 in
  an hour. Requests are spaced to 55 a minute; if both run at once, OpenAQ's "slow down" answers are waited out.
- The station list is `data/openaq/stations.json`: every station CPCB counts in each city. Renew it every few
  months with `python -m src.openaq` and commit it (stations open and close). To add their history, run
  `scripts/download_openaq_archive.py` (free archive, no request limit), then `python -m src.live_data`.
- `scripts/compare_cpcb.py` checks the city AQI against CPCB's published figures (`reports/live_aqi_vs_cpcb.md`).
- The daily job rebuilds the last 30 days of the saved daily data, so a few failed nights repair
  themselves. Days OpenAQ never received stay empty (the models interpolate short gaps).
- The model comparison (`--evaluate`) needs the Kaggle file and is run by hand, not by the job.
- The two OpenAQ-dependent steps log a warning and carry on if OpenAQ is down; the API keeps
  serving the last forecasts it has.
