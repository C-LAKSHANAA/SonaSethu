"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useEffect, useState, type ReactNode } from "react";
import { SessionProvider } from "@/lib/auth/session";
import { LanguageProvider } from "@/lib/i18n/language";
import { TourProvider } from "@/components/tour/TourProvider";

export function Providers({ children }: { children: ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          // Never silently retry writes; one retry for reads on flaky mobile networks.
          queries: { retry: 1, staleTime: 30_000 },
          mutations: { retry: 0 },
        },
      }),
  );
  useEffect(() => {
    // Production only: a service worker in development would serve stale code.
    if (process.env.NODE_ENV === "production" && "serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => undefined);
    }
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      <LanguageProvider>
        <SessionProvider>
          <TourProvider>{children}</TourProvider>
        </SessionProvider>
      </LanguageProvider>
    </QueryClientProvider>
  );
}
