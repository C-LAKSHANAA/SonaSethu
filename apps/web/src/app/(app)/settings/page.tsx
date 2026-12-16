"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useSearchParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { TourTriggerButton } from "@/components/tour/TourTriggerButton";
import { ErrorBox, Loading } from "@/components/ui";
import { ApiError } from "@/lib/api/errors";
import { useSession } from "@/lib/auth/session";
import { normalisePhone } from "@/lib/auth/validate";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";

interface Me {
  party_id: string;
  name: string;
  role: string;
  upi_vpa: string | null;
  shop: { shop_id: string; name: string } | null;
}

const VPA = /^[A-Za-z0-9._-]{2,256}@[A-Za-z]{2,64}$/;

function Settings() {
  const { t } = useT();
  const { api, claims, usingFixtures } = useSession();
  const welcome = useSearchParams().get("welcome") === "1";
  const me = useQuery({ queryKey: ["me"], queryFn: () => api.get<Me>("/me"), enabled: !usingFixtures });

  return (
    <div className="mx-auto flex w-full max-w-xl flex-col gap-6">
      <h1 className="page-title">{t("settings.title")}</h1>
      {welcome && (
        <p className="rounded-2xl border border-sona-300 bg-sona-50 p-4 text-sona-900" role="status">
          {t("settings.welcome")}
        </p>
      )}
      {me.data && (
        <section className="panel">
          <p className="text-xl font-semibold">{me.data.name}</p>
          <p className="text-kasauti-600">{me.data.shop?.name ?? t(`perm.role.${me.data.role}` as MessageKey)}</p>
        </section>
      )}
      <section className="panel flex flex-col gap-3">
        <h2 className="text-xl">{t("lang.label")}</h2>
        <LanguageSwitcher />
      </section>
      <section className="panel flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl">Interactive Walkthrough</h2>
          <p className="text-sm text-kasauti-600">Replay the step-by-step guided tour of your workspace.</p>
        </div>
        <TourTriggerButton variant="button" label="Take a Tour" />
      </section>
      {usingFixtures && <p className="muted">{t("settings.needsServer")}</p>}
      {me.isLoading && <Loading />}
      {me.error ? <ErrorBox error={me.error} onRetry={() => me.refetch()} /> : null}
      {me.data && claims?.role === "karigar" && <UpiForm current={me.data.upi_vpa} />}
      {me.data && claims?.role === "jeweller_owner" && <Team />}
    </div>
  );
}

function UpiForm({ current }: { current: string | null }) {
  const { t } = useT();
  const { api } = useSession();
  const qc = useQueryClient();
  const [vpa, setVpa] = useState(current ?? "");
  const [msg, setMsg] = useState<string | null>(null);
  async function save(e: FormEvent) {
    e.preventDefault();
    if (!VPA.test(vpa.trim())) return setMsg(t("settings.upiInvalid"));
    await api.post("/me", { upi_vpa: vpa.trim() });
    await qc.invalidateQueries({ queryKey: ["me"] });
    setMsg(t("settings.saved"));
  }
  return (
    <form onSubmit={save} className="panel flex flex-col gap-3">
      <h2 className="text-xl">{t("settings.upiTitle")}</h2>
      <p className="muted">{t("settings.upiHint")}</p>
      <label htmlFor="vpa" className="field-label">
        {t("settings.upiLabel")}
      </label>
      <input id="vpa" className="field-input" placeholder="name@bank" value={vpa} onChange={(e) => setVpa(e.target.value)} autoCapitalize="none" />
      {msg && <p role="status">{msg}</p>}
      <button className="btn-primary self-start" type="submit">
        {t("settings.save")}
      </button>
    </form>
  );
}

function Team() {
  const { t } = useT();
  const { api } = useSession();
  const qc = useQueryClient();
  const karigars = useQuery({ queryKey: ["karigars"], queryFn: () => api.get<{ party_id: string; name: string }[]>("/karigars") });
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [role, setRole] = useState<"karigar" | "counter_staff">("karigar");
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  async function invite(e: FormEvent) {
    e.preventDefault();
    const p = normalisePhone(phone);
    if (name.trim().length < 2 || !p) return setMsg({ ok: false, text: t("team.invalid") });
    setBusy(true);
    try {
      await api.post("/team/invite", { name: name.trim(), phone: p, role });
      setMsg({ ok: true, text: t("team.added", { name: name.trim() }) });
      setName("");
      setPhone("");
      await qc.invalidateQueries({ queryKey: ["karigars"] });
    } catch (err) {
      setMsg({ ok: false, text: err instanceof ApiError ? err.message : t("common.unexpected") });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel flex flex-col gap-4">
      <div>
        <h2 className="text-xl">{t("team.title")}</h2>
        <p className="muted">{t("team.hint")}</p>
      </div>
      <ul className="divide-y divide-paper-line rounded-xl border border-paper-line">
        {karigars.data?.length === 0 && <li className="p-3 text-kasauti-600">{t("team.none")}</li>}
        {karigars.data?.map((k) => (
          <li key={k.party_id} className="flex items-center justify-between p-3">
            <span className="font-semibold">{k.name}</span>
            <span className="text-sm text-kasauti-600">{t("perm.role.karigar")}</span>
          </li>
        ))}
      </ul>
      <form onSubmit={invite} className="flex flex-col gap-3">
        <fieldset className="flex gap-2">
          <legend className="field-label">{t("team.role")}</legend>
          {(["karigar", "counter_staff"] as const).map((r) => (
            <label key={r} className={`flex min-h-tap flex-1 cursor-pointer items-center gap-2 rounded-xl border-2 px-3 ${role === r ? "border-sona-500 bg-sona-50" : "border-paper-line"}`}>
              <input type="radio" name="role" checked={role === r} onChange={() => setRole(r)} />
              {t(`perm.role.${r}`)}
            </label>
          ))}
        </fieldset>
        <label htmlFor="tname" className="field-label">
          {t("team.name")}
        </label>
        <input id="tname" className="field-input" value={name} onChange={(e) => setName(e.target.value)} />
        <label htmlFor="tphone" className="field-label">
          {t("login.phoneLabel")}
        </label>
        <input id="tphone" className="field-input" type="tel" inputMode="tel" value={phone} onChange={(e) => setPhone(e.target.value)} />
        {msg && (
          <p role="status" className={msg.ok ? "text-pakka-700" : "text-bahi-700"}>
            {msg.text}
          </p>
        )}
        <button className="btn-primary self-start" type="submit" disabled={busy}>
          {t("team.add")}
        </button>
      </form>
    </section>
  );
}

export default function Page() {
  return (
    <Suspense fallback={<Loading />}>
      <Settings />
    </Suspense>
  );
}
