"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { EvidenceThumbnail } from "@/components/EvidenceThumbnail";
import { ErrorBox, Field, Loading, useFieldError } from "@/components/ui";
import { CHECK_WEIGHTS_MG, type ScaleCheckResult } from "@/lib/api/ledger";
import { passRange, toleranceOf } from "@/lib/scale/tolerance";
import { useLedger } from "@/lib/api/useLedger";
import { parseGramsToMg } from "@/lib/format/parse";
import { formatGrams } from "@/lib/format/units";
import { useT } from "@/lib/i18n/language";

/** Daily check weight (design doc 5.1): one photo each morning that answers "was the scale right?". */
export default function ScaleCheckPage() {
  const { t } = useT();
  const fieldError = useFieldError();
  const ledger = useLedger();
  const qc = useQueryClient();
  const scales = useQuery({ queryKey: ["scales"], queryFn: ledger.listScales });

  const [scaleId, setScaleId] = useState("");
  const [referenceMg, setReferenceMg] = useState<number>(50000);
  const [reading, setReading] = useState("");
  const [evidence, setEvidence] = useState<{ id: string; url: string } | null>(null);
  const [touched, setTouched] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [result, setResult] = useState<ScaleCheckResult | null>(null);

  const pReading = parseGramsToMg(reading, { min: 1 });

  async function onPhoto(file: File | undefined) {
    if (!file) return;
    setBusy(true);
    try {
      const ev = await ledger.uploadEvidence(file, "CHECK_WEIGHT_PHOTO");
      setEvidence({ id: ev.evidence_id, url: ev.url });
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    setTouched(true);
    if (!scaleId || !pReading.ok) return;
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const r = await ledger.submitScaleCheck({
        scale_id: scaleId,
        reference_mg: referenceMg,
        reading_mg: pReading.value,
        evidence_id: evidence?.id ?? null,
      });
      setResult(r);
      qc.invalidateQueries({ queryKey: ["scales"] });
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  if (scales.isLoading) return <Loading />;
  if (scales.error) return <ErrorBox error={scales.error} onRetry={() => scales.refetch()} />;

  return (
    <form onSubmit={submit} noValidate data-tour="scale-check-form" className="mx-auto flex w-full max-w-xl flex-col gap-5">
      <div className="border-b border-paper-line pb-4">
        <h1 className="page-title">{t("nav.scaleCheck")}</h1>
        <p className="mt-1 text-kasauti-600">{t("scaleCheck.hint")}</p>
      </div>

      <div className="panel flex flex-col gap-5">
        <fieldset className="flex flex-col gap-2.5">
          <legend className="field-label">{t("capture.scale")}</legend>
          {scales.data?.map((s) => (
            <label
              key={s.scale_id}
              className={`flex min-h-tap cursor-pointer items-center gap-3 rounded-xl border-2 p-3.5 transition-colors ${
                scaleId === s.scale_id ? "border-bahi-700 bg-bahi-50/70" : "border-paper-line bg-paper hover:border-sona-300"
              }`}
            >
              <input type="radio" name="scale" className="h-5 w-5" checked={scaleId === s.scale_id} onChange={() => setScaleId(s.scale_id)} />
              <span className="flex flex-col">
                <span className="font-semibold text-ink">{s.name}</span>
                <span className="text-sm text-kasauti-600">
                  {s.checked_today ? `✓ ${t("scaleCheck.checkedToday")}` : t("scaleCheck.notCheckedToday")}
                  {s.last_verified_on ? ` · ${t("scaleCheck.lastVerified", { date: s.last_verified_on })}` : ""}
                </span>
              </span>
            </label>
          ))}
          {touched && !scaleId && <p className="text-sm font-semibold text-terracotta-700">{fieldError("EMPTY")}</p>}
        </fieldset>

        <fieldset>
          <legend className="field-label">{t("scaleCheck.reference")}</legend>
          <div className="grid grid-cols-4 gap-2">
            {CHECK_WEIGHTS_MG.map((w) => (
              <button
                key={w}
                type="button"
                aria-pressed={referenceMg === w}
                onClick={() => setReferenceMg(w)}
                className={`min-h-tap rounded-xl border-2 font-mono text-sm font-semibold transition-all ${
                  referenceMg === w ? "border-bahi-700 bg-bahi-700 text-paper-card" : "border-paper-sand bg-paper text-ink hover:border-sona-400"
                }`}
              >
                {formatGrams(w)} g
              </button>
            ))}
          </div>
        </fieldset>

        <PassingRange scale={scales.data?.find((s) => s.scale_id === scaleId) ?? null} referenceMg={referenceMg} />

        <Field id="reading" label={t("scaleCheck.reading")} error={touched && !pReading.ok ? fieldError(pReading.reason) : null}>
          <input id="reading" className="field-input font-mono text-2xl" inputMode="decimal" placeholder="0.000" value={reading} onChange={(e) => setReading(e.target.value)} />
        </Field>
      </div>

      <div className="flex items-center gap-3">
        <label className="btn-secondary cursor-pointer">
          {t("capture.takePhoto")}
          <input type="file" accept="image/*" capture="environment" className="sr-only" onChange={(e) => onPhoto(e.target.files?.[0])} />
        </label>
        {evidence && <EvidenceThumbnail kind="photo" url={evidence.url} />}
        <span className="text-sm text-kasauti-600">{evidence ? t("capture.photoAttached") : t("scaleCheck.photo")}</span>
      </div>

      {result && (
        <p
          role="status"
          className={`rounded-xl border-2 p-3 font-semibold ${
            result.within_tolerance ? "border-pakka-600 bg-pakka-50 text-green-900" : "border-bahi-500 bg-bahi-50 text-bahi-900"
          }`}
        >
          {t(result.within_tolerance ? "scaleCheck.ok" : "scaleCheck.bad", {
            dev: formatGrams(result.deviation_mg, { unit: true, signed: true }),
          })}
        </p>
      )}
      {error ? <ErrorBox error={error} /> : null}

      <button type="submit" className="btn-primary" disabled={busy}>
        {busy ? t("common.loading") : t("scaleCheck.submit")}
      </button>
    </form>
  );
}

/** What counts as a pass on the chosen scale, shown before saving. The ledger still decides. */
function PassingRange({ scale, referenceMg }: { scale: { resolution_mg: number; tolerance_mg?: number | null } | null; referenceMg: number }) {
  const { t } = useT();
  if (!scale) return <p className="text-sm text-kasauti-600">{t("scaleCheck.pickScale")}</p>;
  const tol = toleranceOf(scale);
  const r = passRange(referenceMg, tol.mg);
  return (
    <p role="status" aria-label={t("scaleCheck.rangeLabel")} className="rounded-xl border border-paper-line bg-paper p-3 text-sm text-ink">
      <span className="font-semibold">{t("scaleCheck.range", { low: formatGrams(r.low_mg, { unit: true }), high: formatGrams(r.high_mg, { unit: true }), tol: `±${formatGrams(tol.mg, { unit: true })}` })}</span>
      <span className="block text-kasauti-600">
        {tol.source === "scale" ? t("scaleCheck.ruleScale") : t("scaleCheck.ruleStep", { step: formatGrams(scale.resolution_mg, { unit: true }) })}
      </span>
    </p>
  );
}
