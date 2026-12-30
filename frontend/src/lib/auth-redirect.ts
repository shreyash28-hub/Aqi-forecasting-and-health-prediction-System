import { useSyncExternalStore } from "react";

// What an email link or Google sign-in brought back in the URL. Supabase puts either a session or
// an error there and supabase-js removes the session part once it has read it, so this module
// reads the URL when it is first loaded, before the client exists.

const RECOVERY_KEY = "airware-recovery";
const ERROR_KEYS = ["error", "error_code", "error_description"];

let errorCode: string | null = null;
const listeners = new Set<() => void>();

if (typeof window !== "undefined") {
  const hash = new URLSearchParams(window.location.hash.slice(1));
  const query = new URLSearchParams(window.location.search);
  errorCode = hash.get("error_code") ?? query.get("error_code") ?? hash.get("error") ?? query.get("error");
  if (hash.get("access_token") && hash.get("type") === "recovery") {
    try { sessionStorage.setItem(RECOVERY_KEY, "1"); } catch {}   // survives a reload of the reset page
  }
}

const subscribe = (fn: () => void) => { listeners.add(fn); return () => { listeners.delete(fn); }; };

/** Error code from the link that opened this page (e.g. "otp_expired"), or null. */
export const useRedirectError = () => useSyncExternalStore(subscribe, () => errorCode, () => null);

/** Forget the error and take it out of the address bar. */
export function clearRedirectError() {
  if (!errorCode) return;
  errorCode = null;
  const url = new URL(window.location.href);
  ERROR_KEYS.forEach((k) => url.searchParams.delete(k));
  url.hash = "";
  window.history.replaceState(window.history.state, "", url);
  listeners.forEach((fn) => fn());
}

function readRecovery() {
  try { return sessionStorage.getItem(RECOVERY_KEY) === "1"; } catch { return false; }
}

/** True after a password-reset link signed the user in, until a new password is saved. */
export const useRecovery = () => useSyncExternalStore(subscribe, readRecovery, () => false);

export function endRecovery() {
  try { sessionStorage.removeItem(RECOVERY_KEY); } catch {}
  listeners.forEach((fn) => fn());
}
