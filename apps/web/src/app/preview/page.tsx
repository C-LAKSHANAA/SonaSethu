"use client";

import { EvidenceThumbnail } from "@/components/EvidenceThumbnail";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { PurityChip } from "@/components/PurityChip";
import { SignatureButton } from "@/components/SignatureButton";
import { StatusBadge } from "@/components/StatusBadge";
import { WeightDisplay } from "@/components/WeightDisplay";
import { ENTRY_STATUSES, JOB_STATUSES, SETTLEMENT_STATUSES } from "@/lib/api/types";
import { useSession } from "@/lib/auth/session";
import { formatBp, formatGrams } from "@/lib/format/units";

/**
 * Component gallery using the golden J-1042 numbers exactly as the API would return them
 * (integers). Only available in fixture mode; nothing here is computed.
 */
const J1042 = {
  issued_mg: 100000,
  issued_fine_mg: 91600,
  piece_mg: 95200,
  piece_fine_mg: 87203,
  scrap_mg: 1500,
  scrap_fine_mg: 1374,
  actual_loss_mg: 3023,
  actual_loss_bp: 330,
  allowed_mg: 2748,
  allowed_bp: 300,
  excess_mg: 275,
  purity_ppt: 916,
};

export default function Preview() {
  const { usingFixtures, ready } = useSession();
  if (!ready) return null;
  if (!usingFixtures) return <p className="p-6">Not available.</p>;

  return (
    <main className="mx-auto flex max-w-xl flex-col gap-6 px-4 py-6">
      <h1 className="text-2xl font-bold">Component preview · J-1042</h1>
      <LanguageSwitcher />

      <section className="grid grid-cols-2 gap-4">
        <div>
          <p className="text-sm text-gray-600">Issued</p>
          <WeightDisplay mg={J1042.issued_mg} fineMg={J1042.issued_fine_mg} size="lg" />
        </div>
        <div>
          <p className="text-sm text-gray-600">Piece returned</p>
          <WeightDisplay mg={J1042.piece_mg} fineMg={J1042.piece_fine_mg} size="lg" />
        </div>
        <div>
          <p className="text-sm text-gray-600">Scrap</p>
          <WeightDisplay mg={J1042.scrap_mg} fineMg={J1042.scrap_fine_mg} />
        </div>
        <div>
          <p className="text-sm text-gray-600">Purity</p>
          <PurityChip ppt={J1042.purity_ppt} />
        </div>
      </section>

      <section className="flex flex-wrap gap-2">
        {[...ENTRY_STATUSES, ...SETTLEMENT_STATUSES, ...JOB_STATUSES.filter((s) => s !== "DISPUTED" && s !== "CLOSED")].map(
          (s) => (
            <StatusBadge key={s} status={s} />
          ),
        )}
      </section>

      <section className="flex gap-3">
        <EvidenceThumbnail />
        <EvidenceThumbnail kind="photo" url="javascript:alert(1)" />
      </section>

      <SignatureButton
        summary={[
          { label: "Job", value: "J-1042" },
          { label: "Fine issued", value: formatGrams(J1042.issued_fine_mg, { unit: true }) },
          { label: "Actual loss", value: `${formatGrams(J1042.actual_loss_mg, { unit: true })} (${formatBp(J1042.actual_loss_bp)})` },
          { label: "Allowed", value: `${formatGrams(J1042.allowed_mg, { unit: true })} (${formatBp(J1042.allowed_bp)})` },
          { label: "Excess", value: formatGrams(J1042.excess_mg, { unit: true }) },
        ]}
        onSign={() => new Promise((r) => setTimeout(r, 600))}
      />
    </main>
  );
}
