"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { Landing } from "@/components/landing/Landing";
import { homeFor } from "@/lib/auth/navigation";
import { useSession } from "@/lib/auth/session";

/** Public front page. Someone already logged in goes straight to their home screen. */
export default function Index() {
  const { ready, claims } = useSession();
  const router = useRouter();

  useEffect(() => {
    if (!ready || !claims) return;
    const home = homeFor(claims.role);
    if (home) router.replace(home);
  }, [ready, claims, router]);

  return <Landing />;
}
