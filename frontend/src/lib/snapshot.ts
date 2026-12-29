// The saved copy of the public data that the nightly refresh publishes (src/site_snapshot.py).
// Shown while the API is starting; see withSnapshot in api.ts.
import type { CityInfo, ForecastLeaderboard, ForecastResponse, HealthLeaderboard, ObservedResponse } from "@/lib/api";

const base = process.env.NEXT_PUBLIC_SUPABASE_URL?.replace(/\/$/, "");
const SNAPSHOT_URL = base ? `${base}/storage/v1/object/public/live/site_snapshot.json` : undefined;

export interface Snapshot {
  generated_at: string;
  cities: CityInfo[];
  forecasts: Record<string, ForecastResponse>;
  observed: Record<string, ObservedResponse>;
  forecast_leaderboards: Record<"AQI" | "PM2.5" | "NO2", ForecastLeaderboard>;
  health_leaderboard: HealthLeaderboard;
}

let loading: Promise<Snapshot | undefined> | undefined;

/** The snapshot, downloaded at most once per visit; undefined when there is none. */
export function loadSnapshot(): Promise<Snapshot | undefined> {
  if (!SNAPSHOT_URL) return Promise.resolve(undefined);
  loading ??= fetch(SNAPSHOT_URL)
    .then((r) => (r.ok ? (r.json() as Promise<Snapshot>) : undefined))
    .catch(() => undefined);
  return loading;
}

/** Today's date in India, "2026-12-29". */
const todayIst = () => new Date(Date.now() + 5.5 * 3_600_000).toISOString().slice(0, 10);

/** The saved forecast from today on, or undefined if it has no days left. */
export function snapshotForecast(s: Snapshot, city: string, horizon: number): ForecastResponse | undefined {
  const f = s.forecasts[city];
  const today = todayIst();
  const days = f?.days.filter((d) => d.date >= today).slice(0, horizon);
  if (!f || !days?.length) return undefined;
  // readings used for an earlier day say nothing about today
  const fresh = f.readings_as_of?.slice(0, 10) === today;
  return { ...f, horizon, days, readings_as_of: fresh ? f.readings_as_of : null };
}

export function snapshotObserved(s: Snapshot, city: string, days: number): ObservedResponse | undefined {
  const o = s.observed[city];
  if (!o) return undefined;
  return { ...o, days: o.days.slice(-days), today_so_far: o.today_so_far?.date === todayIst() ? o.today_so_far : null };
}
