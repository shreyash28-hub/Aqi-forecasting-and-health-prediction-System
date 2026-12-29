import type { Metadata } from "next";
import localFont from "next/font/local";
import { Providers } from "./providers";
import { themeInitScript } from "@/components/theme/theme-provider";
import "./globals.css";

// Stored in the project: builds that fetched them from Google Fonts failed now and then.
const plexSans = localFont({
  variable: "--font-plex-sans",
  src: [{ path: "./fonts/ibm-plex-sans-latin.woff2", weight: "400 600", style: "normal" }], // variable font
});
const plexMono = localFont({
  variable: "--font-plex-mono",
  src: [
    { path: "./fonts/ibm-plex-mono-latin-400.woff2", weight: "400", style: "normal" },
    { path: "./fonts/ibm-plex-mono-latin-500.woff2", weight: "500", style: "normal" },
  ],
});

export const metadata: Metadata = {
  title: { default: "Airware · Air quality forecasts and personal health risk", template: "%s · Airware" },
  description: "7 and 30-day air-quality forecasts for six Indian cities, with a personal day-by-day health-risk estimate.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning className={`${plexSans.variable} ${plexMono.variable}`}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body className="min-h-screen">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
