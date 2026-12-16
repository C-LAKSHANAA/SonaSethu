"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { CapacityBadge } from "@/components/muhurat/CapacityBadge";
import { ErrorBox, Field, Loading, todayLocalIso, useFieldError } from "@/components/ui";
import { PROVISIONAL_CATEGORIES } from "@/lib/api/ledger";
import { useLedger } from "@/lib/api/useLedger";
import { normalisePhone } from "@/lib/auth/validate";
import { parsePercentToBp, parseRupeesToPaise } from "@/lib/format/parse";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";

export default function NewJobPage() {
  const { t } = useT();
  const fieldError = useFieldError();
  const ledger = useLedger();
  const router = useRouter();
  const qc = useQueryClient();
  const karigars = useQuery({ queryKey: ["karigars"], queryFn: ledger.listKarigars });

  const [customerName, setCustomerName] = useState("");
  const [customerPhone, setCustomerPhone] = useState("");
  const [design, setDesign] = useState("");
  const [category, setCategory] = useState("");
  const [occasionDate, setOccasionDate] = useState("");
  const [karigarId, setKarigarId] = useState("");
  // Overload is visible before work is given out (coarse signal only).
  const signal = useQuery({
    queryKey: ["signal", karigarId],
    queryFn: () => ledger.getKarigarSignal(karigarId),
    enabled: !!karigarId,
    retry: false,
  });
  // The usual terms, filled in so the form can be sent as is; the shop changes them per job when they differ.
  const [wastage, setWastage] = useState("3.00");
  const [labour, setLabour] = useState("450.00");
  const [touched, setTouched] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const today = todayLocalIso();
  const pWastage = parsePercentToBp(wastage);
  const pLabour = parseRupeesToPaise(labour);
  const phone = customerPhone.trim() === "" ? null : normalisePhone(customerPhone);
  const errs = {
    customerName: customerName.trim() ? null : fieldError("EMPTY"),
    customerPhone: customerPhone.trim() && !phone ? t("login.phoneInvalid") : null,
    design: design.trim() ? null : fieldError("EMPTY"),
    category: category ? null : fieldError("EMPTY"),
    occasionDate: !occasionDate ? fieldError("EMPTY") : occasionDate < today ? t("field.dateInPast") : null,
    karigar: karigarId ? null : fieldError("EMPTY"),
    wastage: pWastage.ok ? null : fieldError(pWastage.reason),
    labour: pLabour.ok ? null : fieldError(pLabour.reason),
  };
  const valid = Object.values(errs).every((e) => e === null);
  const show = (e: string | null) => (touched ? e : null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setTouched(true);
    if (!valid || !pWastage.ok || !pLabour.ok) {
      // show the first problem: on a phone it is often below the fold
      requestAnimationFrame(() => {
        const first = document.querySelector<HTMLElement>("[id$='-error']");
        if (!first) return;
        first.scrollIntoView({ block: "center", behavior: "smooth" });
        document.getElementById(first.id.replace(/-error$/, ""))?.focus({ preventScroll: true });
      });
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const job = await ledger.createJob({
        customer_name: customerName.trim(),
        ...(phone ? { customer_phone: phone } : {}),
        design: design.trim(),
        category,
        occasion_date: occasionDate,
        karigar_id: karigarId,
        terms: { allowed_wastage_bp: pWastage.value, labour_rate_paise_per_g: pLabour.value },
      });
      qc.invalidateQueries({ queryKey: ["jobs"] });
      router.push(`/jobs/${job.job_id}`);
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  }

  if (karigars.isLoading) return <Loading />;
  if (karigars.error) return <ErrorBox error={karigars.error} onRetry={() => karigars.refetch()} />;

  return (
    <form onSubmit={submit} noValidate data-tour="job-form" className="mx-auto flex w-full max-w-2xl flex-col gap-5">
      <div className="border-b border-paper-line pb-4">
        <h1 className="page-title">{t("nav.newJob")}</h1>
      </div>

      <div className="panel flex flex-col gap-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field id="customerName" label={t("jobForm.customerName")} error={show(errs.customerName)}>
            <input id="customerName" className="field-input" autoComplete="off" value={customerName} onChange={(e) => setCustomerName(e.target.value)} />
          </Field>
          <Field id="customerPhone" label={`${t("jobForm.customerPhone")} (${t("common.optional")})`} error={show(errs.customerPhone)}>
            <input id="customerPhone" className="field-input" type="tel" inputMode="tel" value={customerPhone} onChange={(e) => setCustomerPhone(e.target.value)} />
          </Field>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <Field id="design" label={t("jobForm.design")} error={show(errs.design)}>
            <input id="design" className="field-input" value={design} onChange={(e) => setDesign(e.target.value)} />
          </Field>
          <Field id="category" label={t("jobForm.category")} error={show(errs.category)}>
            <select id="category" className="field-input" value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="">—</option>
              {PROVISIONAL_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {t(`category.${c}` as MessageKey)}
                </option>
              ))}
            </select>
          </Field>
        </div>
      </div>

      <div className="panel grid gap-4 sm:grid-cols-2">
        <Field id="occasionDate" label={t("jobForm.occasionDate")} error={show(errs.occasionDate)}>
          <input id="occasionDate" className="field-input" type="date" min={today} value={occasionDate} onChange={(e) => setOccasionDate(e.target.value)} />
        </Field>
        <Field id="karigar" label={t("jobForm.karigar")} error={show(errs.karigar)}>
          <select id="karigar" className="field-input" value={karigarId} onChange={(e) => setKarigarId(e.target.value)}>
            <option value="">{t("jobForm.pickKarigar")}</option>
            {karigars.data?.map((k) => (
              <option key={k.party_id} value={k.party_id}>
                {k.name}
              </option>
            ))}
          </select>
          {signal.data && (
            <p className="mt-2">
              <CapacityBadge level={signal.data.level} busyUntil={signal.data.busy_until} />
            </p>
          )}
        </Field>
      </div>

      <fieldset className="panel flex flex-col gap-3">
        <legend className="px-1 text-sm font-semibold text-bahi-700">{t("jobForm.termsNote")}</legend>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field id="wastage" label={t("jobForm.allowedWastage")} error={show(errs.wastage)}>
            <input id="wastage" className="field-input font-mono" inputMode="decimal" placeholder="3.00" value={wastage} onChange={(e) => setWastage(e.target.value)} />
          </Field>
          <Field id="labour" label={t("jobForm.labourRate")} error={show(errs.labour)}>
            <input id="labour" className="field-input font-mono" inputMode="decimal" placeholder="450.00" value={labour} onChange={(e) => setLabour(e.target.value)} />
          </Field>
        </div>
      </fieldset>

      {error ? <ErrorBox error={error} /> : null}
      <button type="submit" className="btn-primary" disabled={busy}>
        {busy ? t("common.loading") : t("jobForm.submit")}
      </button>
    </form>
  );
}
