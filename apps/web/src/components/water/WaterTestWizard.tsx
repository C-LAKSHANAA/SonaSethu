"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import type { Job } from "@/lib/api/ledger";
import { useLedger } from "@/lib/api/useLedger";
import { parseGramsToMg } from "@/lib/format/parse";
import { formatGrams } from "@/lib/format/units";
import { useT } from "@/lib/i18n/language";
import {
  assessPiece,
  compareWithIssue,
  DEFAULT_TEMP_C,
  fromMilli,
  toMilli,
  validateReadings,
  type Assessment,
} from "@/lib/waterTest/physics";
import { ErrorBox, Field, useFieldError } from "../ui";

type Step = 0 | 1 | 2 | 3 | 4;
const TOTAL = 4;
const fmt = (n: number, d = 2) => n.toFixed(d);

/** "25" or "25.5" -> tenths of a degree, or null. */
function parseTempDeci(s: string): number | null {
  const m = /^\s*(\d{2})(?:\.(\d))?\s*$/.exec(s);
  if (!m) return null;
  const deci = Number(m[1]) * 10 + Number(m[2] ?? 0);
  return deci >= 150 && deci <= 350 ? deci : null;
}

/**
 * Guided density test (design doc 5.3). Works with no network: nothing is sent until "Save".
 * Readings are integer mg; density and karat are screening estimates only and never change
 * a ledger purity.
 */
export function WaterTestWizard({ job }: { job: Job | null }) {
  const { t } = useT();
  const fieldError = useFieldError();
  const ledger = useLedger();
  const qc = useQueryClient();

  const [step, setStep] = useState<Step>(0);
  const [solid, setSolid] = useState(false);
  const [resolutionMg, setResolutionMg] = useState(1);
  const [temp, setTemp] = useState(String(DEFAULT_TEMP_C));
  const [stage, setStage] = useState<"ISSUE" | "RETURN">(job?.issue_density ? "RETURN" : "ISSUE");
  const [stageTouched, setStageTouched] = useState(false);
  const hasIssueReading = !!job?.issue_density;
  // If a fresher copy of the job arrives with an issue reading, default to a return check,
  // unless the person already chose.
  useEffect(() => {
    if (!stageTouched) setStage(hasIssueReading ? "RETURN" : "ISSUE");
  }, [hasIssueReading, stageTouched]);
  const [air, setAir] = useState("");
  const [water, setWater] = useState("");
  const [touched, setTouched] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [saveError, setSaveError] = useState<unknown>(null);

  const tempDeci = parseTempDeci(temp);
  const pAir = parseGramsToMg(air, { min: 1 });
  const pWater = parseGramsToMg(water, { min: 1 });
  const waterNotLess = pAir.ok && pWater.ok && pWater.value >= pAir.value;

  const go = (s: Step) => {
    setTouched(false);
    setStep(s);
  };

  function reset() {
    setAir("");
    setWater("");
    setSaved(false);
    setSaveError(null);
    go(0);
  }

  let result: Assessment | null = null;
  let issues: string[] = [];
  if (step === 4 && pAir.ok && pWater.ok && tempDeci !== null) {
    const readings = { airMg: pAir.value, waterMg: pWater.value, resolutionMg, tempC: tempDeci / 10 };
    issues = validateReadings(readings);
    result = assessPiece(readings);
  }
  const issueRef = job?.issue_density
    ? { density: fromMilli(job.issue_density.density_milli), uncertainty: fromMilli(job.issue_density.uncertainty_milli) }
    : null;
  const comparison = result && stage === "RETURN" && issueRef ? compareWithIssue(issueRef, result) : null;

  async function save() {
    if (!job || !result || !pAir.ok || !pWater.ok || tempDeci === null) return;
    setSaving(true);
    setSaveError(null);
    try {
      await ledger.saveWaterTest({
        job_id: job.job_id,
        stage,
        air_mg: pAir.value,
        water_mg: pWater.value,
        resolution_mg: resolutionMg,
        temp_deci_c: tempDeci,
        density_milli: toMilli(result.density),
        uncertainty_milli: Math.max(1, toMilli(result.uncertainty)),
        karat_estimate_deci: result.kind === "GOLD" ? Math.round(result.karat * 10) : null,
        possible_purity_drop: comparison?.flag ?? false,
      });
      setSaved(true);
      // the job now has a new issue reading (or evidence); never show a stale copy
      qc.invalidateQueries({ queryKey: ["job", job.job_id] });
    } catch (e) {
      setSaveError(e); // result stays on screen; the person can retry when back online
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="flex max-w-xl flex-col gap-4">
      <h1 className="text-2xl font-bold">{t("water.title")}</h1>
      <p role="note" className="rounded-xl border border-sona-300 bg-sona-50 p-3 text-sm font-semibold text-kasauti-800">
        {t("water.notice")}
      </p>
      {!job && <p className="text-sm text-kasauti-600">{t("water.noJob")}</p>}
      {step >= 1 && step <= 4 && <p className="text-sm font-semibold text-kasauti-600">{t("water.step", { n: String(step), total: String(TOTAL) })}</p>}

      {step === 0 && (
        <section className="flex flex-col gap-4">
          <h2 className="text-xl font-bold">{t("water.setup")}</h2>
          <label className="flex min-h-tap cursor-pointer items-start gap-3 rounded-xl border-2 border-paper-line p-3">
            <input type="checkbox" className="mt-1 h-5 w-5 shrink-0" checked={solid} onChange={(e) => setSolid(e.target.checked)} />
            <span className="font-semibold">{t("water.solidConfirm")}</span>
          </label>

          <fieldset>
            <legend className="field-label">{t("water.resolution")}</legend>
            <div className="grid grid-cols-2 gap-2">
              {[1, 10].map((r) => (
                <button
                  key={r}
                  type="button"
                  aria-pressed={resolutionMg === r}
                  onClick={() => setResolutionMg(r)}
                  className={`min-h-tap rounded-xl border-2 font-mono font-semibold ${
                    resolutionMg === r ? "border-sona-500 bg-bahi-700 text-white" : "border-kasauti-800/25"
                  }`}
                >
                  {t("water.mg", { n: String(r) })}
                </button>
              ))}
            </div>
          </fieldset>

          <Field id="temp" label={t("water.temp")} hint={t("water.tempHint")} error={touched && tempDeci === null ? t("water.tempInvalid") : null}>
            <input id="temp" className="field-input font-mono" inputMode="decimal" value={temp} onChange={(e) => setTemp(e.target.value)} />
          </Field>

          {job && (
            <fieldset className="flex flex-col gap-2">
              <legend className="field-label">{t("water.stage")}</legend>
              {(["ISSUE", "RETURN"] as const).map((st) => (
                <label key={st} className={`flex min-h-tap cursor-pointer items-center gap-3 rounded-xl border-2 p-3 ${stage === st ? "border-sona-500 bg-sona-50" : "border-paper-line"}`}>
                  <input type="radio" name="stage" className="h-5 w-5 shrink-0" checked={stage === st} onChange={() => {
                      setStage(st);
                      setStageTouched(true);
                    }} />
                  <span>{t(st === "ISSUE" ? "water.stageIssue" : "water.stageReturn")}</span>
                </label>
              ))}
            </fieldset>
          )}

          <button
            type="button"
            className="btn-primary"
            disabled={!solid}
            onClick={() => {
              setTouched(true);
              if (tempDeci !== null) go(1);
            }}
          >
            {t("water.next")}
          </button>
        </section>
      )}

      {step === 1 && (
        <StepCard title={t("water.airTitle")} hint={t("water.airHint")}>
          <Field id="air" label={t("water.airLabel")} error={touched && !pAir.ok ? fieldError(pAir.reason) : null}>
            <input id="air" className="field-input font-mono text-2xl" inputMode="decimal" placeholder="0.000" autoFocus value={air} onChange={(e) => setAir(e.target.value)} />
          </Field>
          <Nav onBack={() => go(0)} onNext={() => (setTouched(true), pAir.ok && go(2))} />
        </StepCard>
      )}

      {step === 2 && (
        <StepCard title={t("water.tareTitle")} hint={t("water.tareHint")}>
          <Nav onBack={() => go(1)} onNext={() => go(3)} nextLabel={t("water.tareDone")} />
        </StepCard>
      )}

      {step === 3 && (
        <StepCard title={t("water.waterTitle")} hint={t("water.waterHint")}>
          <Field
            id="water"
            label={t("water.waterLabel")}
            error={touched ? (!pWater.ok ? fieldError(pWater.reason) : waterNotLess ? t("water.waterNotLess") : null) : null}
          >
            <input id="water" className="field-input font-mono text-2xl" inputMode="decimal" placeholder="0.000" autoFocus value={water} onChange={(e) => setWater(e.target.value)} />
          </Field>
          <Nav onBack={() => go(2)} onNext={() => (setTouched(true), pWater.ok && !waterNotLess && go(4))} />
        </StepCard>
      )}

      {step === 4 && result && pAir.ok && pWater.ok && (
        <section className="flex flex-col gap-3" aria-live="polite">
          <h2 className="text-xl font-bold">{t("water.resultTitle")}</h2>
          <dl className="rounded-xl border border-paper-line p-3">
            <Row label={t("water.airLabel")} value={formatGrams(pAir.value, { unit: true })} />
            <Row label={t("water.waterLabel")} value={formatGrams(pWater.value, { unit: true })} />
            <Row label={t("water.density")} value={`${fmt(result.density)} ± ${fmt(result.uncertainty)} g/cm³`} strong />
            {result.kind === "GOLD" && (
              <Row
                label={t("water.karat")}
                value={t("water.karatValue", { k: fmt(result.karat, 1), low: fmt(result.karatLow, 1), high: fmt(result.karatHigh, 1) })}
                strong
              />
            )}
          </dl>

          {result.kind === "NOT_GOLD" && <Box tone="red">{t("water.notGold")}</Box>}
          {result.kind === "IMPLAUSIBLE" && <Box tone="red">{t("water.implausible")}</Box>}
          {issues.includes("LOW_PRECISION") && <Box tone="amber">{t("water.lowPrecision")}</Box>}

          {stage === "RETURN" && job && (
            issueRef ? (
              <div className="flex flex-col gap-2">
                <dl className="rounded-xl border border-paper-line p-3">
                  <Row label={t("water.issueRef")} value={`${fmt(issueRef.density)} ± ${fmt(issueRef.uncertainty)} g/cm³`} />
                  <Row label={t("water.returnNow")} value={`${fmt(result.density)} ± ${fmt(result.uncertainty)} g/cm³`} />
                </dl>
                {comparison?.flag ? (
                  <Box tone="red">{t("water.drop", { drop: `${fmt(comparison.drop)} g/cm³`, threshold: `${fmt(comparison.threshold)} g/cm³` })}</Box>
                ) : (
                  <Box tone="green">{t("water.noDrop")}</Box>
                )}
              </div>
            ) : (
              <p className="text-sm text-kasauti-600">{t("water.noIssueRef")}</p>
            )
          )}

          {saveError ? <ErrorBox error={saveError} /> : null}
          {job && result.kind !== "IMPLAUSIBLE" && (
            saved ? (
              <p role="status" className="rounded-lg bg-pakka-50 p-3 font-semibold text-green-900">
                {t("water.saved", { job: job.job_ref })}
              </p>
            ) : (
              <button type="button" className="btn-primary" disabled={saving} onClick={save}>
                {saving ? t("common.loading") : t("water.save", { job: job.job_ref })}
              </button>
            )
          )}
          <button type="button" className="btn-secondary" onClick={reset}>
            {t("water.again")}
          </button>
        </section>
      )}
    </div>
  );
}

function StepCard({ title, hint, children }: { title: string; hint: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-4">
      <h2 className="text-xl font-bold">{title}</h2>
      <p className="text-lg">{hint}</p>
      {children}
    </section>
  );
}

function Nav({ onBack, onNext, nextLabel }: { onBack: () => void; onNext: () => void; nextLabel?: string }) {
  const { t } = useT();
  return (
    <div className="flex flex-col gap-2">
      <button type="button" className="btn-primary" onClick={onNext}>
        {nextLabel ?? t("water.next")}
      </button>
      <button type="button" className="btn-secondary" onClick={onBack}>
        {t("common.back")}
      </button>
    </div>
  );
}

function Row({ label, value, strong }: { label: string; value: string; strong?: boolean }) {
  return (
    <div className={`flex flex-wrap justify-between gap-x-3 py-1 ${strong ? "font-bold" : ""}`}>
      <dt>{label}</dt>
      <dd className="font-mono tabular-nums">{value}</dd>
    </div>
  );
}

function Box({ tone, children }: { tone: "red" | "amber" | "green"; children: React.ReactNode }) {
  const cls = {
    red: "border-bahi-500 bg-bahi-50 text-bahi-900",
    amber: "border-sona-300 bg-sona-50 text-sona-900",
    green: "border-pakka-600 bg-pakka-50 text-green-900",
  }[tone];
  return <p className={`rounded-xl border-2 p-3 font-semibold ${cls}`}>{children}</p>;
}
