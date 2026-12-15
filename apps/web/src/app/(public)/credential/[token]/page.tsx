"use client";

import { useQuery } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { formatDate } from "@/components/khata/dates";
import { ProfileComponents } from "@/components/public/ProfileComponents";
import { Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { credentialValidity } from "@/lib/public/public";
import { useT } from "@/lib/i18n/language";

const BANNER = {
  VALID: "border-green-700 bg-pakka-50 text-green-900",
  INVALID: "border-red-700 bg-red-600 text-white",
  EXPIRED: "border-sona-300 bg-sona-50 text-sona-900",
} as const;

/** A shared Sona Patra as a lender or new jeweller sees it: summary only, no individual jobs. */
export default function CredentialPage() {
  const { t, lang } = useT();
  const { token } = useParams<{ token: string }>();
  const ledger = useLedger();
  const q = useQuery({ queryKey: ["credential", token], queryFn: () => ledger.getCredential(token), retry: false });

  if (q.isLoading) return <Loading />;
  if (q.error || !q.data) return <p role="alert" className="rounded-lg bg-bahi-50 p-4 text-bahi-900">{t("public.notFound")}</p>;
  const c = q.data;
  const validity = credentialValidity(c);
  const dates = { issued: formatDate(c.issued_at, lang), expires: formatDate(c.expires_at, lang) };

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-2xl font-bold">{t("credential.title")}</h1>
      <section role={validity === "VALID" ? "status" : "alert"} className={`rounded-xl border-4 p-4 ${BANNER[validity]}`}>
        <p className="text-2xl font-black">{t(`credential.${validity}` as MessageKey)}</p>
        <p>{t(`credential.${validity}Help` as MessageKey, dates)}</p>
      </section>
      <header>
        <p className="text-xl font-bold">{c.holder_name}</p>
        <p className="text-kasauti-600">{t(`credential.role.${c.role}` as MessageKey)}</p>
      </header>
      {validity !== "INVALID" && <ProfileComponents items={c.components} />}
      <p className="text-sm text-kasauti-600">{t("passport.scheme")}</p>
    </div>
  );
}
