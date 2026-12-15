"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import type { BlindEntry, Side } from "@/lib/capture/blindView";
import type { EntryType } from "@/lib/api/types";
import { ApiError } from "@/lib/api/errors";
import type { CaptureBody } from "@/lib/api/ledger";
import { useLedger } from "@/lib/api/useLedger";
import { useSession } from "@/lib/auth/session";
import { captureQueue } from "@/lib/offline/queue";
import { parseCount, parseGramsToMg, parsePurityPpt, type Parsed } from "@/lib/format/parse";
import { formatPurity } from "@/lib/format/units";
import { useT } from "@/lib/i18n/language";
import { EvidenceThumbnail } from "../EvidenceThumbnail";
import { ErrorBox, Field, Loading, useFieldError } from "../ui";

const PURITY_CHOICES = [916, 750, 999] as const;

interface Props {
  jobId: string;
  entryType: EntryType;
  /** Set for a re-weigh round on an existing entry. */
  entryId?: string;
  /** Which side is capturing. The karigar does not pick a scale: he reads the shop's. */
  side: Side;
  onSubmitted: (view: BlindEntry) => void;
}

/**
 * One party's independent reading. It never receives or shows the other side's value:
 * it has no prop for it, and the response goes through the blind filter in ledgerApi.
 */
export function CaptureForm({ jobId, entryType, entryId, side, onSubmitted }: Props) {
  const isShop = side === "jeweller";
  const { t } = useT();
  const fieldError = useFieldError();
  const ledger = useLedger();
  const { claims } = useSession();
  const [queued, setQueued] = useState(false);
  const scales = useQuery({ queryKey: ["scales"], queryFn: ledger.listScales, enabled: isShop });

  const [scaleId, setScaleId] = useState("");
  const [gross, setGross] = useState("");
  const [purity, setPurity] = useState("916");
  const [stoneCount, setStoneCount] = useState("");
  const [stoneWeight, setStoneWeight] = useState("");
  const [evidence, setEvidence] = useState<{ id: string; url: string } | null>(null);
  const [uploading, setUploading] = useState(false);
  const [touched, setTouched] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<unknown>(null);

  const pGross = parseGramsToMg(gross, { min: 1 });
  const pPurity = parsePurityPpt(purity);
  const pCount = parseCount(stoneCount, { emptyAsZero: true });
  const pStone: Parsed = stoneWeight.trim() === "" ? { ok: true, value: 0 } : parseGramsToMg(stoneWeight);
  const stoneTooHeavy = pGross.ok && pStone.ok && pStone.value > pGross.value; // validation only, no gold maths
  const scale = scales.data?.find((s) => s.scale_id === scaleId);
  const valid = pGross.ok && pPurity.ok && pCount.ok && pStone.ok && !stoneTooHeavy && (!isShop || !!scale);

  async function onPhoto(file: File | undefined) {
    if (!file) return;
    setUploading(true);
    setSubmitError(null);
    try {
      const ev = await ledger.uploadEvidence(file, "SCALE_PHOTO");
      setEvidence({ id: ev.evidence_id, url: ev.url });
    } catch (e) {
      setSubmitError(e);
    } finally {
      setUploading(false);
    }
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    setTouched(true);
    if (!valid || !pGross.ok || !pPurity.ok || !pCount.ok || !pStone.ok) return;
    setSubmitting(true);
    setSubmitError(null);
    const body: CaptureBody = {
        job_id: jobId,
        entry_type: entryType,
        ...(entryId ? { entry_id: entryId } : {}),
        value_mg: pGross.value,
        stone_count: pCount.value,
        stone_mg: pStone.value,
        purity_ppt: pPurity.value,
        source: "TYPED", // the photo is evidence; the person types what the display shows
        scale_id: isShop && scale ? scale.scale_id : null,
        evidence_id: evidence?.id ?? null,
      };
    try {
      const view = await ledger.submitCapture({ ...body, client_request_id: crypto.randomUUID() });
      onSubmitted(view);
    } catch (err) {
      if (err instanceof ApiError && err.code === "NETWORK_ERROR" && claims) {
        // No network: keep the reading on this phone and send it later, in order.
        captureQueue(claims.party_id).enqueue(body);
        setQueued(true);
      } else {
        setSubmitError(err);
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (queued) {
    return (
      <p role="status" className="rounded-xl border border-sona-300 bg-sona-50 p-4 font-semibold text-kasauti-800">
        {t("offline.queued")}
      </p>
    );
  }
  if (isShop && scales.isLoading) return <Loading />;
  if (isShop && scales.error) return <ErrorBox error={scales.error} onRetry={() => scales.refetch()} />;

  const err = (p: Parsed) => (touched && !p.ok ? fieldError(p.reason) : null);

  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-4">
      <p className="rounded-lg bg-paper p-3 text-sm text-kasauti-800">{t(isShop ? "capture.blindNote" : "capture.blindNoteKarigar")}</p>

      {isShop && (
      <Field id="scale" label={t("capture.scale")} error={touched && !scale ? fieldError("EMPTY") : null}>
        <select id="scale" className="field-input" value={scaleId} onChange={(e) => setScaleId(e.target.value)}>
          <option value="">{t("capture.pickScale")}</option>
          {scales.data?.map((s) => (
            <option key={s.scale_id} value={s.scale_id}>
              {s.name}
            </option>
          ))}
        </select>
      </Field>
      )}
      {isShop && scale && !scale.checked_today && (
        <div role="note" className="flex flex-col gap-2 rounded-lg border border-sona-300 bg-sona-50 p-3 text-sona-900">
          <p>{t("capture.scaleNotChecked")}</p>
          <Link href="/scale-check" className="btn-secondary self-start">
            {t("capture.doCheck")}
          </Link>
        </div>
      )}

      <div className="flex items-center gap-3">
        <label className="btn-secondary cursor-pointer">
          {uploading ? t("common.loading") : t("capture.takePhoto")}
          <input
            type="file"
            accept="image/*"
            capture="environment"
            className="sr-only"
            onChange={(e) => onPhoto(e.target.files?.[0])}
          />
        </label>
        {evidence ? <EvidenceThumbnail kind="photo" url={evidence.url} /> : null}
        <span className="text-sm text-kasauti-600">
          {evidence ? t("capture.photoAttached") : `${t("capture.photo")} (${t("common.optional")})`}
        </span>
      </div>

      <Field id="gross" label={t("capture.gross")} error={err(pGross)}>
        <input
          id="gross"
          className="field-input font-mono text-2xl"
          inputMode="decimal"
          autoComplete="off"
          placeholder="0.000"
          value={gross}
          onChange={(e) => setGross(e.target.value)}
        />
      </Field>

      <Field id="purity" label={t("capture.purity")} error={err(pPurity)}>
        <div className="mb-2 flex gap-2">
          {PURITY_CHOICES.map((p) => (
            <button
              key={p}
              type="button"
              aria-pressed={purity === String(p)}
              onClick={() => setPurity(String(p))}
              className={`min-h-tap flex-1 rounded-xl border-2 font-mono font-semibold ${
                purity === String(p) ? "border-sona-500 bg-bahi-700 text-white" : "border-kasauti-800/25 bg-white"
              }`}
            >
              {formatPurity(p)}
            </button>
          ))}
        </div>
        <input id="purity" className="field-input font-mono" inputMode="numeric" value={purity} onChange={(e) => setPurity(e.target.value)} />
      </Field>

      <div className="grid grid-cols-2 gap-3">
        <Field id="stoneCount" label={t("capture.stoneCount")} error={err(pCount)}>
          <input id="stoneCount" className="field-input font-mono" inputMode="numeric" placeholder="0" value={stoneCount} onChange={(e) => setStoneCount(e.target.value)} />
        </Field>
        <Field id="stoneWeight" label={t("capture.stoneWeight")} error={err(pStone) ?? (touched && stoneTooHeavy ? t("capture.stoneHeavier") : null)}>
          <input id="stoneWeight" className="field-input font-mono" inputMode="decimal" placeholder="0.000" value={stoneWeight} onChange={(e) => setStoneWeight(e.target.value)} />
        </Field>
      </div>

      {submitError ? <ErrorBox error={submitError} /> : null}

      <button type="submit" className="btn-primary" disabled={submitting || uploading}>
        {submitting ? t("common.loading") : t("capture.submit")}
      </button>
    </form>
  );
}
