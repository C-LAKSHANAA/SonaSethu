"use client";

import QRCode from "qrcode";
import { useEffect, useState } from "react";
import { formatPaise } from "@/lib/format/units";
import { useT } from "@/lib/i18n/language";
import { parseUpiUri, type Payment } from "@/lib/settlement/settlement";

/**
 * Shows the UPI QR and deep link only if the link is upi://pay in INR for exactly the
 * ledger's amount. Otherwise it shows a warning and no way to pay.
 */
export function UpiPayment({ payment }: { payment: Payment }) {
  const { t } = useT();
  const check = parseUpiUri(payment.upi_uri, payment.amount_paise);
  const [qr, setQr] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    if (check.ok) {
      QRCode.toDataURL(check.uri, { errorCorrectionLevel: "M", margin: 2, width: 240 })
        .then((url) => live && setQr(url))
        .catch(() => live && setQr(null));
    }
    return () => {
      live = false;
    };
  }, [check.ok, check.ok ? check.uri : ""]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!check.ok) {
    return (
      <p role="alert" className="rounded-xl border-2 border-bahi-500 bg-bahi-50 p-3 text-bahi-900">
        {t("settle.upiBad")} ({check.reason})
      </p>
    );
  }

  return (
    <section className="flex flex-col items-center gap-3 rounded-xl border-2 border-gold-600 bg-sona-50 p-4 text-center">
      <h2 className="text-xl font-bold">{t("settle.upiTitle", { amount: formatPaise(payment.amount_paise) })}</h2>
      <p className="text-sm">{t("settle.payTo", { name: check.payeeName ?? check.payee, vpa: check.payee })}</p>
      {qr && (
        // eslint-disable-next-line @next/next/no-img-element -- generated data URL
        <img src={qr} alt={t("settle.upiTitle", { amount: formatPaise(payment.amount_paise) })} width={240} height={240} />
      )}
      <p className="text-sm text-kasauti-600">{t("settle.upiScan")}</p>
      <a href={check.uri} className="btn-primary w-full">
        {t("settle.upiOpen")}
      </a>
    </section>
  );
}
