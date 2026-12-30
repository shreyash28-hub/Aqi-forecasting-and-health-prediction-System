import Link from "next/link";
import { Brand } from "./brand";
import { ThemeToggle } from "./theme-toggle";
import { HeaderAccount, HeaderMenu } from "./header-menu";

const LINKS = [
  { href: "#how", label: "How it works" },
  { href: "#features", label: "Features" },
  { href: "#models", label: "Models" },
  { href: "#data", label: "Data" },
  { href: "#faq", label: "FAQ" },
];

export function LandingHeader() {
  return (
    <header className="sticky top-0 z-30 border-b bg-background/90 backdrop-blur">
      <div className="shell flex h-[62px] items-center gap-3 lg:gap-9">
        <Brand />
        <nav aria-label="Sections" className="hidden gap-6 lg:flex">
          {LINKS.map((l) => (
            <a key={l.href} href={l.href} className="text-sm font-medium text-muted-foreground transition-colors hover:text-foreground">
              {l.label}
            </a>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-2 sm:gap-2.5">
          <div className="max-sm:hidden"><ThemeToggle /></div>
          <HeaderAccount />
          <Link href="/dashboard" className="hidden h-9 items-center rounded-[7px] bg-brand px-4 text-sm font-medium text-on-brand hover:brightness-110 sm:flex">
            Open dashboard
          </Link>
          <HeaderMenu links={[{ href: "/dashboard", label: "Open dashboard", phoneOnly: true }, ...LINKS]} />
        </div>
      </div>
    </header>
  );
}
