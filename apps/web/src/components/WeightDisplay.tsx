"use client";

import { formatGrams } from "@/lib/format/units";
import { useT } from "@/lib/i18n/language";

interface Props {
  /** Gross or net weight in integer milligrams, as returned by the API. */
  mg: number;
  /** Fine-gold weight in integer milligrams, as returned by the API. Never computed here. */
  fineMg?: number;
  signed?: boolean;
  size?: "md" | "lg";
}

export function WeightDisplay({ mg, fineMg, signed, size = "md" }: Props) {
  const { t } = useT();
  return (
    <span className="inline-flex flex-col leading-tight">
      <span className={`font-mono font-semibold tabular-nums ${size === "lg" ? "text-2xl" : "text-base"}`}>
        {formatGrams(mg, { unit: true, signed })}
      </span>
      {fineMg !== undefined && (
        <span className="font-mono text-sm tabular-nums text-kasauti-600">
          {formatGrams(fineMg, { unit: true, signed })} {t("unit.fine")}
        </span>
      )}
    </span>
  );
}
