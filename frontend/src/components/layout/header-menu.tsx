"use client";

import Link from "next/link";
import { Check, Menu, Moon, Sun } from "lucide-react";
import { useTheme } from "@/components/theme/theme-provider";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLinkItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { UserMenu } from "./user-menu";
import { cn } from "@/lib/utils";

export type HeaderLink = { href: string; label: string; active?: boolean; phoneOnly?: boolean };

/** The header links as a menu, for screens too narrow to show them in a row. On phones it also holds the theme switch. */
export function HeaderMenu({ links }: { links: HeaderLink[] }) {
  const { theme, toggle } = useTheme();
  const dark = theme === "dark";
  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label="Main menu"
        className="grid size-9 shrink-0 place-items-center rounded-[7px] border border-border-strong bg-card hover:bg-muted lg:hidden"
      >
        <Menu className="size-4" aria-hidden />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="min-w-52 lg:hidden">
        {links.map((l) => (
          <DropdownMenuLinkItem
            key={l.href}
            closeOnClick
            render={<Link href={l.href} />}
            aria-current={l.active ? "page" : undefined}
            className={cn("justify-between px-2.5 py-2", l.active && "font-medium", l.phoneOnly && "sm:hidden")}
          >
            {l.label}
            {l.active && <Check className="size-4 text-brand" aria-hidden />}
          </DropdownMenuLinkItem>
        ))}
        <DropdownMenuSeparator className="sm:hidden" />
        <DropdownMenuItem onClick={toggle} className="px-2.5 py-2 sm:hidden">
          {dark ? <Sun className="size-4" aria-hidden /> : <Moon className="size-4" aria-hidden />}
          {dark ? "Light theme" : "Dark theme"}
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

/** The account menu, reduced to its initial below 1280 px, where a long email address would not fit. */
export function HeaderAccount() {
  return (
    <div className="flex shrink-0 max-xl:[&_[data-slot=dropdown-menu-trigger]]:px-1.5 max-xl:[&_[data-slot=dropdown-menu-trigger]>span:last-child]:hidden">
      <UserMenu />
    </div>
  );
}
