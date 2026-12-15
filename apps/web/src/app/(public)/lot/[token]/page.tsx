"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { useState } from "react";
import { formatDate } from "@/components/khata/dates";
import { SignatureButton } from "@/components/SignatureButton";
import { Field, Loading, useFieldError } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import { parseGramsToMg, parseRupeesToPaise } from "@/lib/format/parse";
import { formatGrams, formatPaise } from "@/lib/format/units";
import { validateAssay } from "@/lib/public/public";
import { useT } from "@/lib/i18n/language";

/** Refiner's signed-link page: one lot, enter the assay. No jobs or customers are shown. */
export default function LotPage() {
  const { t, lang } = useT();
  const fieldError = useFieldError();
  const { token } = useParams<{ token: string }>();
  const ledger = useLedger();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["lot", token], queryFn: () => ledger.getLot(token), retry: false });
  const [recovered, setRecovered] = useState("");
  const [charges, setCharges] = useState("");
  const [ref, setRef] = useState("");

  if (q.isLoading) return <Loading />;
  if (q.error || !q.data) return <p role="alert" className="rounded-lg bg-bahi-50 p-4 text-bahi-900">{t("public.notFound")}</p>;
  const lot = q.data;

  const pRec = parseGramsToMg(recovered, { min: 1 });
  const pCh = parseRupeesToPaise(charges);
  // check the recovered amount as soon as it is typed, even before charges are entered
  const issues = pRec.ok ? validateAssay({ recovered_fine_mg: pRec.value, charges_paise: pCh.ok ? pCh.value : 0 }, lot.gross_mg) : [];
  const ready = pRec.ok && pCh.ok && ref.trim() !== "" && issues.length === 0;

  return (
    <div className="flex flex-col gap-4">
      <header>
        <h1 className="text-2xl font-bold">{t("lot.title", { lot: lot.lot_ref })}</h1>
        <p className="text-kasauti-600">{t("lot.from", { jeweller: lot.jeweller_name, date: formatDate(lot.created_at, lang) })}</p>
      </header>
      <dl className="rounded-xl border border-paper-line p-3">
        <dt className="text-sm text-kasauti-600">{t("lot.weight")}</dt>
        <dd className="font-mono text-2xl font-bold">{formatGrams(lot.gross_mg, { unit: true })}</dd>
      </dl>
      <p className="text-sm text-kasauti-600">{t("lot.only")}</p>

      {lot.assay ? (
        <section className="rounded-xl border-2 border-pakka-600 bg-pakka-50 p-3 text-green-900">
          <p className="font-semibold">{t("lot.submitted")}</p>
          <p className="font-mono">
            {formatGrams(lot.assay.recovered_fine_mg, { unit: true })} {t("unit.fine")} · {formatPaise(lot.assay.charges_paise)}
          </p>
        </section>
      ) : (
        <section className="flex flex-col gap-3">
          <h2 className="text-lg font-bold">{t("lot.enterAssay")}</h2>
          <Field id="recovered" label={t("lot.recovered")} error={recovered && (!pRec.ok ? fieldError(pRec.reason) : issues.includes("RECOVERED_ABOVE_LOT") ? t("lot.aboveLot") : null)}>
            <input id="recovered" className="field-input font-mono text-2xl" inputMode="decimal" placeholder="0.000" value={recovered} onChange={(e) => setRecovered(e.target.value)} />
          </Field>
          <Field id="charges" label={t("lot.charges")} error={charges && !pCh.ok ? fieldError(pCh.reason) : null}>
            <input id="charges" className="field-input font-mono" inputMode="decimal" placeholder="0.00" value={charges} onChange={(e) => setCharges(e.target.value)} />
          </Field>
          <Field id="assayRef" label={t("lot.assayRef")}>
            <input id="assayRef" className="field-input" maxLength={64} value={ref} onChange={(e) => setRef(e.target.value)} />
          </Field>
          <SignatureButton
            key={ready ? `${recovered}|${charges}|${ref}` : "not-ready"}
            disabled={!ready}
            summary={[
              { label: t("lot.title", { lot: "" }).trim(), value: lot.lot_ref },
              { label: t("lot.weight"), value: formatGrams(lot.gross_mg, { unit: true }) },
              { label: t("lot.recovered"), value: pRec.ok ? formatGrams(pRec.value, { unit: true }) : "—" },
              { label: t("lot.charges"), value: pCh.ok ? formatPaise(pCh.value) : "—" },
              { label: t("lot.assayRef"), value: ref.trim() || "—" },
            ]}
            onSign={async () => {
              if (!pRec.ok || !pCh.ok) return;
              const next = await ledger.submitAssay(token, { recovered_fine_mg: pRec.value, charges_paise: pCh.value, assay_ref: ref.trim() });
              qc.setQueryData(["lot", token], next);
            }}
          />
        </section>
      )}
    </div>
  );
}
