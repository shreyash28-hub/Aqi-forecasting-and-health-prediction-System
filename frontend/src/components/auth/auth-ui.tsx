"use client";

import { useEffect, useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { Brand } from "@/components/layout/brand";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { Field, inputClass } from "@/components/forms";
import { MIN_PASSWORD, authMessage, resendConfirmation } from "@/lib/auth";
import { cn } from "@/lib/utils";

/** Centred card used by the sign-in and reset-password pages. */
export function AuthPage({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col bg-page">
      <header className="shell flex h-[62px] items-center justify-between">
        <Brand />
        <ThemeToggle />
      </header>
      <main className="grid flex-1 place-items-center px-4 pb-16">
        <div className="w-full max-w-[420px] rounded-[12px] border bg-card p-7 shadow-[0_1px_2px_rgba(0,0,0,.04),0_20px_40px_-24px_rgba(10,30,40,.25)]">
          {children}
        </div>
      </main>
    </div>
  );
}

export function PasswordField({ id, label, value, onChange, isNew = false }: {
  id: string; label: string; value: string; onChange: (v: string) => void; isNew?: boolean;
}) {
  const [shown, setShown] = useState(false);
  const Icon = shown ? EyeOff : Eye;
  return (
    <Field label={label} htmlFor={id} hint={isNew ? `At least ${MIN_PASSWORD} characters.` : undefined}>
      <div className="relative">
        <input id={id} type={shown ? "text" : "password"} autoComplete={isNew ? "new-password" : "current-password"}
          value={value} onChange={(e) => onChange(e.target.value)} className={cn(inputClass, "pr-11")} required />
        <button type="button" onClick={() => setShown(!shown)} aria-label={shown ? "Hide password" : "Show password"}
          className="absolute inset-y-0 right-0 grid w-10 place-items-center rounded-r-[7px] text-faint hover:text-foreground">
          <Icon className="size-4" aria-hidden />
        </button>
      </div>
    </Field>
  );
}

export function Notice({ tone, children }: { tone: "error" | "info"; children: React.ReactNode }) {
  return (
    <div role={tone === "error" ? "alert" : "status"}
      className={cn("rounded-[7px] px-3 py-2 text-[13px]", tone === "error" ? "bg-destructive/10 text-destructive" : "bg-brand-soft text-brand-ink")}>
      {children}
    </div>
  );
}

/** Supabase accepts one email per address per minute, so the button waits that long after each send. */
const RESEND_WAIT = 60;

export function ResendButton({ email, justSent = false }: { email: string; justSent?: boolean }) {
  const [wait, setWait] = useState(justSent ? RESEND_WAIT : 0);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string>();

  useEffect(() => {
    if (wait <= 0) return;
    const t = setTimeout(() => setWait(wait - 1), 1000);
    return () => clearTimeout(t);
  }, [wait]);

  async function send() {
    setError(undefined);
    setSent(false);
    setWait(RESEND_WAIT);
    try {
      await resendConfirmation(email);
      setSent(true);
    } catch (e) {
      setError(authMessage(e));
      setWait(0);
    }
  }

  return (
    <div className="text-[13px]">
      <button type="button" onClick={send} disabled={wait > 0}
        className="font-medium text-brand-ink hover:underline disabled:cursor-not-allowed disabled:text-faint disabled:no-underline">
        {wait > 0 ? `Send the link again in ${wait}s` : "Send the confirmation link again"}
      </button>
      {sent && <p className="mt-1 text-muted-foreground" role="status">Sent. Check your inbox and spam folder.</p>}
      {error && <p className="mt-1 text-destructive" role="alert">{error}</p>}
    </div>
  );
}
