"use client";

import { useQuery } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { formatDateTime } from "@/components/khata/dates";
import { Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { verifyVerdict } from "@/lib/public/public";
import { useT } from "@/lib/i18n/language";

const BANNER = {
  VERIFIED: "border-green-700 bg-pakka-50 text-green-900",
  FAILED: "border-red-700 bg-red-600 text-white",
  INCOMPLETE: "border-sona-300 bg-sona-50 text-sona-900",
} as const;
const ICON = { VERIFIED: "✓", FAILED: "✕", INCOMPLETE: "…" } as const;

/** Where receipt QR codes point. Anyone can check an entry's hash chain and signatures. */
export default function VerifyPage() {
  const { t, lang } = useT();
  const { entryId } = useParams<{ entryId: string }>();
  const ledger = useLedger();
  const q = useQuery({ queryKey: ["verify", entryId], queryFn: () => ledger.verifyEntry(entryId), retry: false });

  if (q.isLoading) return <Loading />;
  if (q.error || !q.data) return <p role="alert" className="rounded-lg bg-bahi-50 p-4 text-bahi-900">{t("public.notFound")}</p>;
  const v = q.data;
  const verdict = verifyVerdict(v);
  const side = (s: "jeweller" | "karigar") => t(`settle.side.${s}`);

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-2xl font-bold">{t("verify.title")}</h1>
      <section role={verdict === "FAILED" ? "alert" : "status"} className={`rounded-xl border-4 p-4 ${BANNER[verdict]}`}>
        <p className="text-3xl font-black">
          <span aria-hidden>{ICON[verdict]} </span>
          {t(`verify.${verdict}` as MessageKey)}
        </p>
        <p className="mt-1">{t(`verify.${verdict}Help` as MessageKey, { index: String(v.broken_at_index ?? "?") })}</p>
      </section>
      <dl className="flex flex-col gap-2 rounded-xl border border-paper-line p-3 text-sm">
        <Item label={t("verify.entry")} value={v.entry_id} mono />
        <Item label={t("verify.type")} value={t(`timeline.${v.entry_type}` as MessageKey)} />
        <Item label={t("verify.created")} value={formatDateTime(v.created_at, lang)} />
        <Item label={t("verify.hash")} value={v.entry_hash} mono />
        {v.prev_hash && <Item label={t("verify.prev")} value={v.prev_hash} mono />}
      </dl>
      <ul className="flex flex-col gap-1">
        {(["jeweller", "karigar"] as const).map((s) => {
          const a = v.attestations.find((x) => x.side === s);
          return (
            <li key={s} className={a ? "text-green-900" : "text-sona-900"}>
              {a ? `✓ ${t("verify.signed", { side: side(s), time: formatDateTime(a.signed_at, lang) })}` : `○ ${t("verify.notSigned", { side: side(s) })}`}
            </li>
          );
        })}
      </ul>
      <p className="text-sm">
        {v.anchor ? t("verify.anchor", { date: v.anchor.date }) : t("verify.noAnchor")}{" "}
        {v.anchor?.url && (
          <a href={v.anchor.url} target="_blank" rel="noopener noreferrer" className="font-semibold underline">
            {t("verify.anchorLink")}
          </a>
        )}
      </p>
    </div>
  );
}

function Item({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div>
      <dt className="text-kasauti-600">{label}</dt>
      <dd className={mono ? "break-all font-mono" : "font-semibold"}>{value}</dd>
    </div>
  );
}
