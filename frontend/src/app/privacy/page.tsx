import type { Metadata } from "next";
import Link from "next/link";
import { AppHeader } from "@/components/layout/app-header";
import { AppFooter } from "@/components/layout/footer";
import { CONTACT_EMAIL } from "@/lib/content";

export const metadata: Metadata = {
  title: "Privacy policy",
  description: "What Airware stores about you, why, who can see it and how to delete it.",
};

// Keep this in step with the code: what is stored (supabase/migrations), sent to other
// services (sign-in, hospital map) and kept in the browser (theme, session).
const UPDATED = "30 December 2026";
const linkClass = "font-medium text-brand-ink hover:underline";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="mt-9">
      <h2 className="text-lg font-semibold tracking-tight">{title}</h2>
      <div className="mt-2.5 space-y-3 leading-relaxed text-muted-foreground [&_b]:font-medium [&_b]:text-foreground [&_li]:ml-5 [&_li]:list-disc [&_li]:pl-1 [&_ul]:space-y-2">
        {children}
      </div>
    </section>
  );
}

export default function PrivacyPage() {
  return (
    <div className="flex min-h-screen flex-col bg-page">
      <AppHeader />
      <main className="shell flex-1 py-10">
        <article className="mx-auto max-w-[720px]">
          <h1 className="text-[28px] font-semibold tracking-tight">Privacy policy</h1>
          <p className="mt-1 text-sm text-faint">Last updated {UPDATED}</p>
          <p className="mt-5 leading-relaxed">
            You can use Airware&apos;s forecasts, hospital map and model results without an account. If you create one, we store
            what we need to estimate your risk and show your history. We don&apos;t sell your data, show ads or use tracking cookies.
          </p>

          <Section title="What we store">
            <ul>
              <li><b>Your account:</b> your email address and when you signed up and last signed in. If you use a password, it is stored only in scrambled (hashed) form.</li>
              <li><b>If you use Google sign-in:</b> the name, email address and profile picture link that Google shares. We use them only to sign you in, and we can&apos;t see your Google password or anything else in your Google account.</li>
              <li><b>Your health profile:</b> age, gender, long-term health condition, smoking, occupation, type of area, mask use and hours outdoors, plus your body mass index, exercise, family history and city if you add them.</li>
              <li><b>Your estimates:</b> each risk estimate, the forecast behind it and a copy of the profile answers it used.</li>
            </ul>
          </Section>

          <Section title="What we use it for">
            <p>To sign you in, calculate your risk estimates and show your history. We don&apos;t use your profile or estimates to train our models, or for advertising.</p>
          </Section>

          <Section title="Your location">
            <p>
              We use your location only if you choose &ldquo;Use my location&rdquo; on the hospital map. Your browser rounds it to about 100 metres
              before sending it, and we don&apos;t link it to your account. If you are outside the areas we cover, we pass the rounded location
              to OpenStreetMap&apos;s search service to find hospitals, and keep the result, without your name, for up to a week.
            </p>
          </Section>

          <Section title="What stays in your browser">
            <p>Your browser remembers that you are signed in and whether you chose the light or dark theme. Signing out removes the sign-in.</p>
          </Section>

          <Section title="Who can see your data">
            <ul>
              <li><b>Other users can&apos;t.</b> The database gives each person access only to their own profile and estimates.</li>
              <li><b>The people who run Airware</b> have technical access to the database, and use it only to keep the service working or to help you when you ask.</li>
              <li><b>Companies that run parts of the service for us:</b> Supabase (accounts and database), Render (calculations, in Singapore) and Vercel (this website). Google is involved if you sign in with it. Like most hosting companies, they may log technical details such as your IP address.</li>
              <li><b>OpenStreetMap</b> supplies the map images, so it receives your IP address and the area shown when you open the hospital map.</li>
            </ul>
            <p>We may also have to share data if the law requires it. Your data may be processed outside India.</p>
          </Section>

          <Section title="Keeping and deleting your data">
            <p>We keep your data until you delete it.</p>
            <ul>
              <li>Change your answers at any time in <Link href="/profile" className={linkClass}>your profile</Link>.</li>
              <li>Delete single estimates in <Link href="/history" className={linkClass}>History</Link>.</li>
              <li>Delete everything in <Link href="/account" className={linkClass}>Account</Link>. This removes your account, profile and estimates straight away and can&apos;t be undone. Our hosting companies&apos; logs or backups may keep traces for a limited time.</li>
            </ul>
            <p>If you used Google sign-in, you can also remove Airware from your Google account&apos;s list of connected apps.</p>
          </Section>

          <Section title="Not medical advice">
            <p>Airware&apos;s results are estimates to help you plan, not a diagnosis. Talk to a doctor about your health.</p>
          </Section>

          <Section title="Changes and questions">
            <p>If we change how we handle your data, we&apos;ll update this page and the date at the top.</p>
            <p>Questions, or a request about your data? Write to <a href={`mailto:${CONTACT_EMAIL}`} className={linkClass}>{CONTACT_EMAIL}</a>.</p>
          </Section>
        </article>
      </main>
      <AppFooter />
    </div>
  );
}
