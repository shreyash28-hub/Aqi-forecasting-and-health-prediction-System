"use client";

import { useState } from "react";
import type { Session } from "@supabase/supabase-js";
import { Loader2 } from "lucide-react";
import { Field, PrimaryButton, SecondaryButton, inputClass } from "@/components/forms";
import { Notice, PasswordField } from "@/components/auth/auth-ui";
import { useAuth } from "@/components/auth/auth-provider";
import { meApi } from "@/lib/api";
import { MIN_PASSWORD, authMessage } from "@/lib/auth";
import { supabase } from "@/lib/supabase";

export function AccountView({ session }: { session: Session }) {
  const providers: string[] = session.user.app_metadata.providers ?? [];
  const hasPassword = providers.includes("email");
  const ways = [hasPassword && "email and password", providers.includes("google") && "Google"].filter(Boolean).join(" or ");
  return (
    <div className="divide-y rounded-[10px] border bg-card">
      <Section title="Signed in as" text={ways && `You sign in with ${ways}.`}>
        <p className="text-sm font-medium break-all">{session.user.email}</p>
      </Section>
      {hasPassword && (
        <Section title="Password" text="Changing it signs out your other devices.">
          <PasswordForm email={session.user.email ?? ""} />
        </Section>
      )}
      <Section title="Sign out everywhere" text="Use this if you left Airware open on a device you don't have with you.">
        <SignOutEverywhere />
      </Section>
      <Section title="Delete account" text="Removes your account, health profile and all saved estimates. This can't be undone.">
        <DeleteAccount token={session.access_token} />
      </Section>
    </div>
  );
}

function Section({ title, text, children }: { title: string; text?: string; children: React.ReactNode }) {
  return (
    <section className="grid gap-x-10 gap-y-4 p-6 md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
      <div>
        <h2 className="text-[15px] font-semibold">{title}</h2>
        {text && <p className="mt-1 text-sm text-muted-foreground">{text}</p>}
      </div>
      <div className="max-w-[420px]">{children}</div>
    </section>
  );
}

function PasswordForm({ email }: { email: string }) {
  const [current, setCurrent] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [saved, setSaved] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(undefined);
    setSaved(false);
    if (!current) return setError("Enter your current password.");
    if (password.length < MIN_PASSWORD) return setError(`Use a new password of at least ${MIN_PASSWORD} characters.`);
    setBusy(true);
    try {
      const auth = supabase().auth;
      const check = await auth.signInWithPassword({ email, password: current });
      if (check.error) return setError(check.error.code === "invalid_credentials" ? "Your current password isn't right." : authMessage(check.error));
      const { error } = await auth.updateUser({ password, current_password: current });
      if (error) return setError(authMessage(error));
      setSaved(true);
      setCurrent("");
      setPassword("");
      const others = await auth.signOut({ scope: "others" });
      if (others.error) setError("Your password was changed, but we couldn't sign out your other devices. Use the button below.");
    } catch (err) {
      setError(authMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-4">
      <input type="email" autoComplete="username" value={email} readOnly hidden />
      <PasswordField id="current-password" label="Current password" value={current} onChange={setCurrent} />
      <PasswordField id="new-password" label="New password" value={password} onChange={setPassword} isNew />
      {error ? <Notice tone="error">{error}</Notice> : saved && !busy && <Notice tone="info">Password changed.</Notice>}
      <PrimaryButton type="submit" disabled={busy} className="self-start">
        {busy && <Loader2 className="size-4 animate-spin" aria-hidden />}
        Change password
      </PrimaryButton>
    </form>
  );
}

function SignOutEverywhere() {
  const { signOut } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  async function run() {
    setBusy(true);
    setError(undefined);
    // The other devices first: if that fails, this one stays signed in and can try again.
    const { error } = await supabase().auth.signOut({ scope: "others" });
    if (error) {
      setError(authMessage(error));
      return setBusy(false);
    }
    await signOut();
    window.location.replace("/sign-in");
  }

  return (
    <div className="flex flex-col items-start gap-3">
      <SecondaryButton onClick={run} disabled={busy}>
        {busy && <Loader2 className="size-4 animate-spin" aria-hidden />}
        Sign out on all devices
      </SecondaryButton>
      {error && <Notice tone="error">{error}</Notice>}
    </div>
  );
}

function DeleteAccount({ token }: { token: string }) {
  const { signOut } = useAuth();
  const [open, setOpen] = useState(false);
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const danger = "border-destructive/50 text-destructive hover:bg-destructive/10";

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (typed !== "DELETE") return;
    setBusy(true);
    setError(undefined);
    try {
      await meApi(token).deleteAccount();
    } catch {
      setError("Your account couldn't be deleted. Please try again in a minute.");
      return setBusy(false);
    }
    await signOut();
    window.location.replace("/sign-in?notice=deleted");
  }

  if (!open) return <SecondaryButton onClick={() => setOpen(true)} className={danger}>Delete my account</SecondaryButton>;
  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <Field label="Type DELETE to confirm" htmlFor="confirm-delete">
        <input id="confirm-delete" value={typed} onChange={(e) => setTyped(e.target.value)} autoComplete="off" autoFocus className={inputClass} />
      </Field>
      {error && <Notice tone="error">{error}</Notice>}
      <div className="flex flex-wrap gap-2">
        <SecondaryButton type="submit" disabled={busy || typed !== "DELETE"} className={danger}>
          {busy && <Loader2 className="size-4 animate-spin" aria-hidden />}
          Delete permanently
        </SecondaryButton>
        <SecondaryButton type="button" disabled={busy} onClick={() => { setOpen(false); setTyped(""); setError(undefined); }}>Keep my account</SecondaryButton>
      </div>
    </form>
  );
}
