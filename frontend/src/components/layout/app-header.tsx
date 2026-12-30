"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Brand } from "./brand";
import { ThemeToggle } from "./theme-toggle";
import { CitySelect } from "./city-select";
import { HeaderAccount, HeaderMenu } from "./header-menu";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/dashboard", label: "Overview" },
  { href: "/forecast", label: "Forecast" },
  { href: "/risk", label: "My risk" },
  { href: "/history", label: "History" },
  { href: "/hospitals", label: "Hospitals" },
  { href: "/models", label: "Models" },
];

/** Header for the product pages: nav (a menu below 1024 px), city selector, theme toggle, sign in. */
export function AppHeader({ city, onCityChange }: { city?: string; onCityChange?: (c: string) => void }) {
  const path = usePathname();
  const links = NAV.map((n) => ({ ...n, active: path === n.href || path.startsWith(`${n.href}/`) }));
  const showCity = city && onCityChange;
  return (
    <header className="sticky top-0 z-30 border-b bg-card">
      <div className="shell flex h-[58px] items-center gap-3 lg:gap-9">
        <Brand href="/" iconOnPhones={!!showCity} />
        <nav aria-label="Main" className="hidden h-full gap-1 lg:flex">
          {links.map((n) => (
            <Link
              key={n.href}
              href={n.href}
              aria-current={n.active ? "page" : undefined}
              className={cn(
                "flex items-center border-b-2 px-3 text-sm font-medium transition-colors",
                n.active ? "border-brand text-foreground" : "border-transparent text-muted-foreground hover:text-foreground",
              )}
            >
              {n.label}
            </Link>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-2 sm:gap-2.5">
          {showCity && <CitySelect city={city} onChange={onCityChange} />}
          <div className="max-sm:hidden"><ThemeToggle /></div>
          <HeaderAccount />
          <HeaderMenu links={links} />
        </div>
      </div>
    </header>
  );
}
