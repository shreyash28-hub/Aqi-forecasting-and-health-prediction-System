import { supabase } from "@/lib/supabase";

/** For new passwords only: older accounts may have shorter ones. */
export const MIN_PASSWORD = 8;

export const validEmail = (email: string) => /^\S+@\S+\.\S+$/.test(email);

const MESSAGES: Record<string, string> = {
  invalid_credentials: "That email and password don't match. Check them and try again.",
  email_not_confirmed: "Confirm your email first. Open the link we sent you, then sign in.",
  user_already_exists: "An account with this email already exists. Sign in instead.",
  email_exists: "An account with this email already exists. Sign in instead.",
  weak_password: "That password is too easy to guess. Try a longer one.",
  same_password: "That's already your password. Choose a different one.",
  over_email_send_rate_limit: "We can't send more emails right now. Try again later.",
  over_request_rate_limit: "Too many attempts. Wait a few minutes and try again.",
  email_address_not_authorized: "We can't send email to this address yet. Please try again another day.",
  email_address_invalid: "We can't send email to this address. Check it, or use another one.",
  signup_disabled: "New accounts are closed at the moment.",
  user_banned: "This account has been suspended.",
  session_expired: "Your sign-in has expired. Sign in again.",
  session_not_found: "Your sign-in has expired. Sign in again.",
};

/** Turns Supabase auth errors into plain sentences. */
export function authMessage(error: unknown): string {
  const { code, message = "", name } = (error ?? {}) as { code?: string; message?: string; name?: string };
  if (code && MESSAGES[code]) return MESSAGES[code];
  if (name === "AuthSessionMissingError") return MESSAGES.session_expired;
  if (name === "AuthRetryableFetchError" || /fetch|network/i.test(message)) {
    return "Can't reach the sign-in service. Check your connection and try again.";
  }
  return "Something went wrong. Please try again.";
}

/** Only allow redirects within this site ("/\evil.com" and "//evil.com" leave it). */
export function safeNext(next: string | null, fallback = "/risk"): string {
  if (!next?.startsWith("/")) return fallback;
  try {
    const base = "http://site.invalid";
    const url = new URL(next, base);
    return url.origin === base ? url.pathname + url.search + url.hash : fallback;
  } catch {
    return fallback;
  }
}

const CONFIRM_PATH = `/sign-in?next=${encodeURIComponent("/profile")}`;
/** Where the link in a sign-up email leads. */
export const confirmUrl = () => `${window.location.origin}${CONFIRM_PATH}`;

export async function resendConfirmation(email: string) {
  const { error } = await supabase().auth.resend({ type: "signup", email, options: { emailRedirectTo: confirmUrl() } });
  if (error) throw error;
}

let google: Promise<boolean> | null = null;

/** Whether Google sign-in is switched on in Supabase (a button for a disabled provider leads to an error page). */
export function googleEnabled(): Promise<boolean> {
  google ??= fetch(`${process.env.NEXT_PUBLIC_SUPABASE_URL}/auth/v1/settings`, {
    headers: { apikey: process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? "" },
  })
    .then(async (r) => r.ok && Boolean((await r.json()).external?.google))
    .catch(() => { google = null; return false; });
  return google;
}
