"use client";

import { AppHeader } from "@/components/layout/app-header";
import { AppFooter } from "@/components/layout/footer";
import { RequireAuth } from "@/components/auth/require-auth";
import { HistoryList } from "@/components/history/history-view";

export default function HistoryPage() {
  return (
    <div className="flex min-h-screen flex-col bg-page">
      <AppHeader />
      <main className="shell flex-1 pb-4">
        <RequireAuth>{(session) => <HistoryList session={session} />}</RequireAuth>
      </main>
      <AppFooter />
    </div>
  );
}
