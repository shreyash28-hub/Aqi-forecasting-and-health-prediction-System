// Typed client for the FastAPI backend (src/api in the repo root).
// Base URL comes from NEXT_PUBLIC_API_URL (see .env.example); defaults to local dev.

import { loadSnapshot, snapshotForecast, snapshotObserved, type Snapshot } from "@/lib/snapshot";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

export type RiskLevel = "Low" | "Moderate" | "High" | "Severe";

export interface CityInfo {
  city: string;
  origin_date: string;
  targets: Record<string, string>; // forecast target -> deployed model name
}

export interface ForecastDay {
  date: string;
  aqi: number;
  aqi_category: string;
  pm25?: number | null;
  no2?: number | null;
}

export interface ForecastResponse {
  city: string;
  horizon: number;
  origin_date: string;
  /** IST time of the latest station reading used to adjust today's forecast, if any */
  readings_as_of?: string | null;
  models: Record<string, { model: string; config: string; selection?: string | null }>;
  days: ForecastDay[];
}

export interface ObservedDay {
  date: string;
  aqi: number | null;
  pm25: number | null;
  no2: number | null;
}

export interface ObservedResponse {
  city: string;
  /** Complete past days, oldest first (empty when the site serves the 2015-2020 models). */
  days: ObservedDay[];
  /** Average of today's readings so far. */
  today_so_far: { date: string; as_of: string; hours: number; aqi: number | null; pm25: number | null; no2: number | null } | null;
}

export interface Profile {
  age: number;
  gender: "F" | "M";
  condition: "No Condition" | "Asthma" | "COPD" | "HeartDisease" | "Diabetes" | "Hypertension";
  smoker: boolean;
  occupation: "Homemaker" | "Indoor Worker" | "Outdoor Worker" | "Retired" | "Student";
  area_type: "Commercial" | "Industrial" | "Residential";
  mask_usage: "No" | "Sometimes" | "Yes";
  outdoor_hours: number;
  bmi?: number | null;
  exercise_hours?: number | null;
  family_history?: boolean | null;
}

export interface RiskDay extends ForecastDay {
  risk_level: RiskLevel;
  confidence: number;
  probabilities: Record<RiskLevel, number>;
  risk_score: number;
  score_level: RiskLevel;
  borderline: boolean;
  risk_range: string;
  alert_level: RiskLevel;
}

export interface RiskResponse {
  city: string;
  horizon: number;
  origin_date: string;
  feature_set: string;
  health_models: Record<string, string>;
  imputed_fields: string[];
  warnings: string[];
  disclaimer: string;
  summary: {
    highest_alert_level: RiskLevel;
    show_hospitals: boolean;
    borderline_days: number;
    days_by_level: Record<RiskLevel, number>;
  };
  days: RiskDay[];
}

export interface ForecastRankingRow {
  model: string; kind: "model" | "baseline";
  mean_rmse: number; std_rmse: number; mean_mae: number; mean_mape: number;
  mean_rank: number; win_rate: number; beat_baseline_rate: number; n_windows: number;
}

export interface ForecastLeaderboard {
  target: string;
  selection: string;
  n_windows: number;
  horizon_days: number;
  generated_at: string;
  cities: Record<string, {
    deployed_model: string;
    /** Set when the team picked the model over the ranking (the ranking itself is unchanged). */
    manual_choice?: { model: string; reason: string } | null;
    best_model: string;
    best_model_beats_baseline: boolean;
    best_baseline: string;
    windows: Array<{ window: number; test_start: string; test_end: string }>;
    ranking: ForecastRankingRow[];
  }>;
}

export interface HealthRankingRow {
  model: string; kind: string; feature_set: string; selected: boolean;
  cv: Record<string, number | null>; test: Record<string, number | null>;
}

export interface HealthLeaderboard {
  generated_at: string;
  primary_feature_set: string;
  boundary_rule: Record<string, Record<string, number>>;
  tasks: Record<"classification" | "regression", {
    target: string;
    selection_metric: string;
    selected: Record<string, string>;
    ranking: HealthRankingRow[];
  }>;
}

export interface SavedProfile extends Profile {
  city?: string | null;
  updated_at?: string | null;
}

export interface SavedRiskResponse extends RiskResponse {
  forecast_id: string;
  predicted_at: string;
}

export interface HistoryItem {
  forecast_id: string;
  city: string;
  horizon: number;
  origin_date: string;
  predicted_at: string;
  summary: RiskResponse["summary"];
}

export interface HistoryDetail extends HistoryItem {
  models: { forecast: Record<string, string>; health: Record<string, string> };
  days: RiskDay[];
}

export interface Hospital {
  id: string;
  name: string;
  lat: number;
  lon: number;
  distance_km: number;
  address: string | null;
  phones: string[];
  website: string | null;
  emergency: boolean;
  osm_url: string;
}

export interface HospitalsResponse {
  centre: { lat: number; lon: number };
  radius_km: number;
  source: string;
  hospitals: Hospital[];
}

export type HospitalQuery = { city: string; radiusKm: number } | { lat: number; lon: number; radiusKm: number };

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

// The API runs on a free plan that sleeps after 15 idle minutes and takes up to a minute to
// start again. Requests slower than SLOW_MS are reported to listeners (the "starting" notice),
// and read-only requests that fail while it boots are retried for about two and a half minutes.
const SLOW_MS = 4000;
const RETRY_DELAYS_MS = [2000, 3000, 5000, 8000, 10000, 10000, 10000, 12000, 15000, 15000, 15000, 15000, 15000, 15000];
const slowListeners = new Set<(slow: boolean) => void>();
let slowCount = 0;

/** Subscribe to "some API request is taking long" changes; returns an unsubscribe function. */
export function onApiSlow(listener: (slow: boolean) => void): () => void {
  slowListeners.add(listener);
  return () => { slowListeners.delete(listener); };
}

function changeSlow(delta: number) {
  slowCount = Math.max(0, slowCount + delta);
  slowListeners.forEach((l) => l(slowCount > 0));
}

function sleep(ms: number, signal?: AbortSignal | null) {
  return new Promise<void>((resolve, reject) => {
    const t = setTimeout(resolve, ms);
    signal?.addEventListener("abort", () => { clearTimeout(t); reject(new DOMException("Aborted", "AbortError")); }, { once: true });
  });
}

async function fetchOnce(path: string, init?: RequestInit): Promise<Response> {
  try {
    const res = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
    // 429/502/503/504 come from the hosting platform while the API is starting, not from the API
    if ([429, 502, 503, 504].includes(res.status)) throw new ApiError(res.status, "The forecast service is starting.");
    return res;
  } catch (e) {
    if ((e as Error).name === "AbortError" || e instanceof ApiError) throw e;
    throw new ApiError(0, "Can't reach the forecast service.");
  }
}

async function request<T>(path: string, init?: RequestInit & { signal?: AbortSignal; safeToRetry?: boolean }): Promise<T> {
  // never repeat a request that saves something; GETs and calculations that store nothing are safe
  const readOnly = init?.safeToRetry ?? (!init?.method || init.method === "GET");
  let slow = false;
  const timer = setTimeout(() => { slow = true; changeSlow(+1); }, SLOW_MS);
  let res: Response;
  try {
    for (let attempt = 0; ; attempt++) {
      try {
        res = await fetchOnce(path, init);
        break;
      } catch (e) {
        const retriable = e instanceof ApiError && readOnly && attempt < RETRY_DELAYS_MS.length;
        if (!retriable) throw e;
        await sleep(RETRY_DELAYS_MS[attempt], init?.signal);
      }
    }
  } finally {
    clearTimeout(timer);
    if (slow) changeSlow(-1);
  }
  if (res.status === 204) return undefined as T;
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {}
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

// While the API starts, public pages show the copy saved by the nightly refresh (snapshot.ts).
const SNAPSHOT_AFTER_MS = 2500;
let apiAnswered = false;
let snapshotShown = false;
const readyListeners = new Set<() => void>();

/** Called once if saved data was shown and the API has started since: time to load the live data. */
export function onApiReady(listener: () => void): () => void {
  readyListeners.add(listener);
  return () => { readyListeners.delete(listener); };
}

/**
 * The live answer, or the saved copy if the API hasn't answered within SNAPSHOT_AFTER_MS or has
 * failed. The live request carries on meanwhile, which is also what wakes the API. Once the API
 * has answered, the saved copy is only used if a request fails.
 */
async function withSnapshot<T>(live: Promise<T>, pick: (s: Snapshot) => T | undefined, signal?: AbortSignal): Promise<T> {
  const answer = live.then((value) => {
    if (!apiAnswered) {
      apiAnswered = true;
      if (snapshotShown) readyListeners.forEach((l) => l());
    }
    return value;
  });
  const early = apiAnswered ? new Promise<never>(() => {}) : sleep(SNAPSHOT_AFTER_MS, signal);
  const first = await Promise.race([
    answer.then((value) => ({ value }), (error: Error) => ({ error })),
    early.then(() => null, () => null),
  ]);
  if (first && "value" in first) return first.value;
  if (signal?.aborted) return answer;
  const snapshot = await loadSnapshot();
  const saved = snapshot && pick(snapshot);
  if (saved === undefined || (apiAnswered && !(first && "error" in first))) return answer;
  snapshotShown = true;
  answer.catch(() => {});   // the page already has data; a late failure is not an error to show
  return saved;
}

export const api = {
  cities: (signal?: AbortSignal) => withSnapshot(request<CityInfo[]>("/api/cities", { signal }), (s) => s.cities, signal),
  forecast: (city: string, horizon: number, signal?: AbortSignal) =>
    withSnapshot(request<ForecastResponse>(`/api/forecast/${encodeURIComponent(city)}?horizon=${horizon}`, { signal }),
      (s) => snapshotForecast(s, city, horizon), signal),
  observed: (city: string, days: number, signal?: AbortSignal) =>
    withSnapshot(request<ObservedResponse>(`/api/observed/${encodeURIComponent(city)}?days=${days}`, { signal }),
      (s) => snapshotObserved(s, city, days), signal),
  predictRisk: (body: { city: string; horizon: number; profile: Profile }, signal?: AbortSignal) =>
    request<RiskResponse>("/api/risk/predict", { method: "POST", body: JSON.stringify(body), signal, safeToRetry: true }),  // stores nothing
  forecastLeaderboard: (target: "AQI" | "PM2.5" | "NO2" = "AQI", signal?: AbortSignal) =>
    withSnapshot(request<ForecastLeaderboard>(`/api/leaderboard/forecast?target=${encodeURIComponent(target)}`, { signal }),
      (s) => s.forecast_leaderboards[target], signal),
  healthLeaderboard: (signal?: AbortSignal) =>
    withSnapshot(request<HealthLeaderboard>("/api/leaderboard/health", { signal }), (s) => s.health_leaderboard, signal),
  hospitals: (q: HospitalQuery, signal?: AbortSignal) => {
    const where = "city" in q ? `city=${encodeURIComponent(q.city)}` : `lat=${q.lat.toFixed(3)}&lon=${q.lon.toFixed(3)}`;
    return request<HospitalsResponse>(`/api/hospitals?${where}&radius_km=${q.radiusKm}`, { signal });
  },
};

/** Signed-in endpoints: the Supabase access token lets the backend apply row-level security. */
export function meApi(token: string) {
  const auth = { Authorization: `Bearer ${token}` };
  return {
    /** Resolves to null when the user hasn't saved a profile yet. */
    profile: async (signal?: AbortSignal) => {
      try {
        return await request<SavedProfile>("/api/me/profile", { headers: auth, signal });
      } catch (e) {
        if (e instanceof ApiError && e.status === 404) return null;
        throw e;
      }
    },
    saveProfile: (profile: SavedProfile) => {
      const { updated_at: _ignored, ...body } = profile;
      void _ignored;
      return request<SavedProfile>("/api/me/profile", { method: "PUT", headers: auth, body: JSON.stringify(body) });
    },
    runRisk: (body: { city?: string; horizon: number }, signal?: AbortSignal) =>
      request<SavedRiskResponse>("/api/me/risk", { method: "POST", headers: auth, body: JSON.stringify(body), signal }),
    history: (limit = 50, signal?: AbortSignal) => request<HistoryItem[]>(`/api/me/history?limit=${limit}`, { headers: auth, signal }),
    historyRun: (id: string, signal?: AbortSignal) => request<HistoryDetail>(`/api/me/history/${encodeURIComponent(id)}`, { headers: auth, signal }),
    deleteRun: (id: string) => request<void>(`/api/me/history/${encodeURIComponent(id)}`, { method: "DELETE", headers: auth }),
    /** Permanently deletes the account with its profile and history. */
    deleteAccount: () => request<void>("/api/me/account", { method: "DELETE", headers: auth }),
  };
}
