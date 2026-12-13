"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { homeFor } from "@/lib/auth/navigation";
import { useSession } from "@/lib/auth/session";
import { Loading } from "@/components/ui";

export default function Index() {
  const { ready, claims } = useSession();
  const router = useRouter();

  useEffect(() => {
    if (!ready) return;
    router.replace((claims && homeFor(claims.role)) || "/login");
  }, [ready, claims, router]);

  return (
    <div className="p-6">
      <Loading />
    </div>
  );
}
