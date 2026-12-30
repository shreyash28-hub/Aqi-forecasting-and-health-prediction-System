"use client";

import { useState } from "react";
import Link from "next/link";
import { Loader2 } from "lucide-react";
import { PrimaryButton } from "@/components/forms";
import { Skeleton } from "@/components/ui/skeleton";
import { MIN_PASSWORD, authMessage } from "@/lib/auth";
import { endRecovery, useRecovery } from "@/lib/auth-redirect";
import { supabase } from "@/lib/supabase";
import { useAuth } from "./auth-provider";
import { AuthPage, Notice, PasswordField } from "./auth-ui";

const linkClass = "font-medium text-brand-ink hover:underline";

/** Opened from the emailed reset link, which signs the user in just to choose a new password. */
export function ResetPasswordView() {
  const { session, loading } = useAuth();
  const recovering = useRecovery();
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [done, setDone] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(undefined);
    if (password.length < MIN_PASSWORD) return setError(`Use a password of at least ${MIN_PASSWORD} characters.`);
    setBusy(true);
    try {
      const auth = supabase().auth;
      const { error } = await auth.updateUser({ password });
      if (error) return setError(authMessage(error));
      // Whoever knew the old password shouldn't stay signed in elsewhere.
      await auth.signOut({ scope: "others" });
      setDone(true);
      endRecovery();
    } catch (err) {
      setError(authMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <AuthPage><Skeleton className="h-40" /></AuthPage>;

  if (done) {
    return (
      <AuthPage>
        <h1 className="text-xl font-semibold">Password saved</h1>
        <p className="mt-2 text-sm text-muted-foreground">You&apos;re signed in. Use the new password from now on.</p>
        <p className="mt-5 text-sm"><Link href="/risk" className={linkClass}>Go to my risk</Link></p>
      </AuthPage>
    );
  }

  if (!session || !recovering) {
    return (
      <AuthPage>
        <h1 className="text-xl font-semibold">This link doesn&apos;t work any more</h1>
        <p className="mt-2 text-sm text-muted-foreground">Reset links can be used once and expire after a while. Ask for a new one and open the latest email.</p>
        <p className="mt-5 text-sm">
          {session
            ? <Link href="/account" className={linkClass}>Change your password in Account</Link>
            : <Link href="/sign-in?mode=forgot" className={linkClass}>Send a new link</Link>}
        </p>
      </AuthPage>
    );
  }

  return (
    <AuthPage>
      <h1 className="text-xl font-semibold">Choose a new password</h1>
      <p className="mt-1.5 text-sm text-muted-foreground">For {session.user.email}. Your other devices will be signed out.</p>
      <form onSubmit={submit} noValidate className="mt-6 flex flex-col gap-4">
        <input type="email" autoComplete="username" value={session.user.email ?? ""} readOnly hidden />
        <PasswordField id="new-password" label="New password" value={password} onChange={setPassword} isNew />
        {error && <Notice tone="error">{error}</Notice>}
        <PrimaryButton type="submit" disabled={busy} className="w-full">
          {busy && <Loader2 className="size-4 animate-spin" aria-hidden />}
          Save password
        </PrimaryButton>
      </form>
    </AuthPage>
  );
}
