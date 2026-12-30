"use client";

import { AppHeader } from "@/components/layout/app-header";
import { AppFooter } from "@/components/layout/footer";
import { RequireAuth } from "@/components/auth/require-auth";
import { AccountView } from "@/components/account/account-view";

export default function AccountPage() {
  return (
    <div className="flex min-h-screen flex-col bg-page">
      <AppHeader />
      <main className="shell flex-1 py-8">
        <div className="mx-auto max-w-[980px]">
          <h1 className="text-[26px] font-semibold tracking-tight">Account</h1>
          <p className="mt-1 mb-6 text-sm text-muted-foreground">How you sign in, and what happens to your data.</p>
          <RequireAuth>{(session) => <AccountView session={session} />}</RequireAuth>
        </div>
      </main>
      <AppFooter />
    </div>
  );
}
