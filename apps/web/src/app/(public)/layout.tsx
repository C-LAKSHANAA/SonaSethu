import type { Metadata } from "next";
import type { ReactNode } from "react";
import { PublicHeader } from "@/components/public/PublicHeader";

/**
 * Pages opened from a link, with no login. Tokens live in the URL, so these pages are kept out
 * of search engines and never send the URL to other sites as a referrer.
 */
export const metadata: Metadata = {
  robots: { index: false, follow: false, nocache: true },
  referrer: "no-referrer",
};

export default function PublicLayout({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col">
      <PublicHeader />
      <main className="mx-auto w-full max-w-xl flex-1 px-3 py-4">{children}</main>
    </div>
  );
}
