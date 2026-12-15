import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import "@fontsource/hind/400.css";
import "@fontsource/hind/500.css";
import "@fontsource/hind/600.css";
import "@fontsource/hind/700.css";
import "@fontsource/hind-mysuru/400.css";
import "@fontsource/hind-mysuru/600.css";
import "@fontsource/tiro-devanagari-hindi/400.css";
import "@fontsource/tiro-kannada/400.css";
import "./globals.css";
import { Providers } from "./providers";

export const metadata: Metadata = {
  title: "SonaSetu",
  description: "The gold job-work ledger that the jeweller and the karigar write together: weighed by both, signed by both, settled the same day.",
  manifest: "/manifest.webmanifest",
  icons: { icon: "/icons/icon-192.png", apple: "/icons/apple-touch-icon.png" },
  appleWebApp: { capable: true, title: "SonaSetu", statusBarStyle: "default" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#634832",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en-IN">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
