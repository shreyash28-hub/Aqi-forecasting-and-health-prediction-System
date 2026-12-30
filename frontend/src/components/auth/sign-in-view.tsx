"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Loader2, MailCheck } from "lucide-react";
import { Field, PrimaryButton, inputClass } from "@/components/forms";
import { MIN_PASSWORD, authMessage, confirmUrl, safeNext, validEmail } from "@/lib/auth";
import { clearRedirectError, useRedirectError } from "@/lib/auth-redirect";
import { authConfigured, supabase } from "@/lib/supabase";
import { cn } from "@/lib/utils";
import { useAuth } from "./auth-provider";
import { AuthPage, Notice, PasswordField, ResendButton } from "./auth-ui";
import { GoogleButton } from "./google-button";

type Mode = "sign-in" | "sign-up" | "forgot";

const TEXT: Record<Mode, { title: string; intro: string; button: string }> = {
  "sign-in": { title: "Sign in to Airware", intro: "See your personal risk and saved history.", button: "Sign in" },
  "sign-up": { title: "Create your account", intro: "Save your health profile once and keep a history of your estimates.", button: "Create account" },
  forgot: { title: "Reset your password", intro: "Enter your email and we'll send you a link to choose a new one.", button: "Send reset link" },
};

const toMode = (v: string | null): Mode => (v === "sign-up" || v === "forgot" ? v : "sign-in");
const linkClass = "font-medium text-brand-ink hover:underline";

export function SignInView() {
  const params = useSearchParams();
  const router = useRouter();
  const { session, loading } = useAuth();
  const linkError = useRedirectError();
  const next = safeNext(params.get("next"));
  const [mode, setMode] = useState<Mode>(toMode(params.get("mode")));
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  /** Address whose account still needs its email confirmed: offers to send the link again. */
  const [unconfirmed, setUnconfirmed] = useState<string>();
  const [sent, setSent] = useState<{ to: string; kind: "confirm" | "reset" }>();

  // Already signed in (or just back from an email link or Google): continue.
  useEffect(() => {
    if (!loading && session) router.replace(next);
  }, [loading, session, next, router]);

  function show(m: Mode) {
    setMode(m);
    setSent(undefined);
    reset();
  }

  function reset() {
    setError(undefined);
    setUnconfirmed(undefined);
    clearRedirectError();
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    reset();
    const address = email.trim();
    if (!validEmail(address)) return setError("Enter a valid email address.");
    if (mode === "sign-in" && !password) return setError("Enter your password.");
    if (mode === "sign-up" && password.length < MIN_PASSWORD) return setError(`Use a password of at least ${MIN_PASSWORD} characters.`);
    setBusy(true);
    try {
      const auth = supabase().auth;
      if (mode === "sign-in") {
        const { error } = await auth.signInWithPassword({ email: address, password });
        if (error) {
          if (error.code === "email_not_confirmed") setUnconfirmed(address);
          return setError(authMessage(error));
        }
        router.replace(next);
      } else if (mode === "sign-up") {
        const { data, error } = await auth.signUp({ email: address, password, options: { emailRedirectTo: confirmUrl() } });
        if (error) return setError(authMessage(error));
        if (data.session) return router.replace("/profile");   // email confirmation turned off
        // For an address that already has an account Supabase sends nothing and returns a user without identities.
        if (data.user?.identities?.length === 0) return setError(authMessage({ code: "user_already_exists" }));
        setSent({ to: address, kind: "confirm" });
      } else {
        const { error } = await auth.resetPasswordForEmail(address, { redirectTo: `${window.location.origin}/reset-password` });
        if (error) return setError(authMessage(error));
        setSent({ to: address, kind: "reset" });
      }
    } catch (err) {
      setError(authMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (sent) {
    return (
      <AuthPage>
        <div className="text-center">
          <span className="mx-auto grid size-11 place-items-center rounded-full bg-brand-soft text-brand-ink"><MailCheck className="size-5" aria-hidden /></span>
          <h1 className="mt-4 text-xl font-semibold">Check your email</h1>
          <p className="mt-2 mb-5 text-sm text-muted-foreground">
            {sent.kind === "confirm" ? (
              <>We sent a confirmation link to <b className="font-medium text-foreground">{sent.to}</b>. Open it to finish creating your account, then you&apos;ll set up your profile.</>
            ) : (
              <>If <b className="font-medium text-foreground">{sent.to}</b> has an account, a link to choose a new password is on its way. It can take a few minutes; check your spam folder too.</>
            )}
          </p>
          {sent.kind === "confirm" && <ResendButton email={sent.to} justSent />}
          <button className={cn("mt-5 text-sm", linkClass)} onClick={() => show("sign-in")}>Back to sign in</button>
        </div>
      </AuthPage>
    );
  }

  return (
    <AuthPage>
      <h1 className="text-xl font-semibold">{TEXT[mode].title}</h1>
      <p className="mt-1.5 text-sm text-muted-foreground">{TEXT[mode].intro}</p>
      {params.get("notice") === "deleted" && !error && (
        <div className="mt-5"><Notice tone="info">Your account and everything saved in it have been deleted.</Notice></div>
      )}
      {linkError && (
        <div className="mt-5">
          <Notice tone="error">
            {linkError === "otp_expired"
              ? "That link has expired or was already used. If your email is confirmed, just sign in. Otherwise sign in and we'll offer you a new link."
              : "Sign-in wasn't completed. Please try again."}
          </Notice>
        </div>
      )}
      {mode !== "forgot" && (
        <div role="tablist" aria-label="Sign in or create account" className="mt-6 grid grid-cols-2 rounded-[8px] bg-muted p-1">
          {(["sign-in", "sign-up"] as const).map((m) => (
            <button key={m} role="tab" type="button" aria-selected={mode === m} onClick={() => show(m)}
              className={cn("rounded-[6px] py-1.5 text-sm font-medium", mode === m ? "bg-card shadow-sm" : "text-muted-foreground hover:text-foreground")}>
              {m === "sign-in" ? "Sign in" : "Create account"}
            </button>
          ))}
        </div>
      )}
      {!authConfigured ? (
        <p className="mt-6 rounded-[8px] border border-dashed p-4 text-sm text-muted-foreground">
          Sign-in isn&apos;t configured on this server. Add NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY to frontend/.env.local.
        </p>
      ) : (
        <>
          {mode !== "forgot" && (
            <GoogleButton next={next} onError={setError}
              note={mode === "sign-in" ? "New to Airware? This also creates your account." : undefined} />
          )}
          <form onSubmit={submit} noValidate className="mt-6 flex flex-col gap-4">
            <Field label="Email" htmlFor="email">
              <input id="email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)}
                placeholder="name@example.com" className={inputClass} required />
            </Field>
            {mode !== "forgot" && <PasswordField key={mode} id="password" label="Password" value={password} onChange={setPassword} isNew={mode === "sign-up"} />}
            {mode === "sign-in" && (
              <button type="button" onClick={() => show("forgot")} className={cn("-mt-1.5 self-start text-[13px]", linkClass)}>Forgot password?</button>
            )}
            {error && <Notice tone="error">{error}</Notice>}
            {unconfirmed && <ResendButton key={unconfirmed} email={unconfirmed} />}
            <PrimaryButton type="submit" disabled={busy} className="mt-1 w-full">
              {busy && <Loader2 className="size-4 animate-spin" aria-hidden />}
              {TEXT[mode].button}
            </PrimaryButton>
          </form>
        </>
      )}
      <p className="mt-6 text-center text-[13px] text-faint">
        {mode === "forgot" ? (
          <button type="button" onClick={() => show("sign-in")} className={linkClass}>Back to sign in</button>
        ) : mode === "sign-up" ? (
          <>We store your profile only to make your estimates. <Link href="/privacy" className={linkClass}>Privacy policy</Link></>
        ) : (
          <>Forecasts are free without an account. <Link href="/dashboard" className={linkClass}>Open the dashboard</Link></>
        )}
      </p>
    </AuthPage>
  );
}
