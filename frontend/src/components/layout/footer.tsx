import Link from "next/link";
import { Brand } from "./brand";
import { DISCLAIMER } from "@/lib/content";

/** Full footer for the landing page. */
export function SiteFooter() {
  const cols = [
    { title: "Product", links: [["/dashboard", "Dashboard"], ["/risk", "My risk"], ["/history", "History"], ["/hospitals", "Hospitals"], ["/models", "Models"]] },
    { title: "Learn", links: [["/#how", "How it works"], ["/#data", "Data and methodology"], ["/#faq", "FAQ"]] },
    { title: "Account", links: [["/sign-in", "Sign in"], ["/sign-in?mode=sign-up", "Create account"], ["/privacy", "Privacy policy"]] },
  ];
  return (
    <footer className="border-t py-12">
      <div className="shell">
        <div className="grid grid-cols-2 gap-x-6 gap-y-8 md:grid-cols-[2fr_1fr_1fr_1fr] md:gap-10">
          <div className="max-md:col-span-2">
            <Brand />
            <p className="mt-3 max-w-sm text-sm text-muted-foreground">Air-quality forecasts and personal health-risk estimates for Indian cities.</p>
          </div>
          {cols.map((c) => (
            <div key={c.title}>
              <h4 className="mb-3 text-[13px] font-semibold">{c.title}</h4>
              {c.links.map(([href, label]) => (
                <Link key={href} href={href} className="block py-1 text-sm text-muted-foreground hover:text-foreground">{label}</Link>
              ))}
            </div>
          ))}
        </div>
        <div className="mt-10 flex flex-col gap-1.5 border-t pt-5 text-[13px] text-faint sm:flex-row sm:justify-between sm:gap-6">
          <span>© 2026 Airware</span>
          <span>{DISCLAIMER}</span>
        </div>
      </div>
    </footer>
  );
}

/** Slim footer for product pages. */
export function AppFooter() {
  return (
    <footer className="shell flex flex-col gap-1.5 py-8 text-[12.5px] text-faint sm:flex-row sm:justify-between sm:gap-5">
      <span>Airware · Forecasts from CPCB monitoring data · <Link href="/privacy" className="hover:text-foreground hover:underline">Privacy</Link></span>
      <span>{DISCLAIMER}</span>
    </footer>
  );
}
