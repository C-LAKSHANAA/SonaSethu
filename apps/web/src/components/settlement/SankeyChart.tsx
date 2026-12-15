"use client";

import { sankey, sankeyLinkHorizontal, type SankeyLink, type SankeyNode } from "d3-sankey";
import { useMemo } from "react";
import { formatGrams } from "@/lib/format/units";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";
import { buildSankey, type FlowId, type MassBalance } from "@/lib/settlement/settlement";

const COLOUR: Record<FlowId, string> = {
  piece: "#9a6b00",
  scrap: "#c98a00",
  pending: "#2563eb",
  loss: "#b91c1c",
};

type N = { id: "issued" | FlowId };
type L = { source: string; target: string; value: number };

const W = 360;
const H = 220;
const NODE_W = 14;

/**
 * Mass-balance flow (design doc 5.2). d3 only lays out the picture; every number printed
 * comes straight from the ledger's integers via formatGrams. The legend below the chart is
 * the exact, accessible version of the same data, including zero flows.
 */
export function SankeyChart({ mass }: { mass: MassBalance }) {
  const { t } = useT();
  const data = buildSankey(mass);

  const layout = useMemo(() => {
    if (data.links.length === 0) return null;
    const gen = sankey<N, L>()
      .nodeId((n) => n.id)
      .nodeWidth(NODE_W)
      .nodePadding(14)
      .extent([
        [2, 8],
        [W - 2, H - 8],
      ]);
    return gen({
      nodes: [{ id: "issued" }, ...data.links.map((l) => ({ id: l.target }))],
      links: data.links.map((l) => ({ ...l })),
    });
  }, [data.links]);

  const label = (id: FlowId) => t(`settle.flow.${id}` as MessageKey);

  return (
    <figure className="flex flex-col gap-3">
      <figcaption className="sr-only">{t("settle.flowTitle")}</figcaption>
      {layout && (
        <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label={t("settle.flowTitle")}>
          {(layout.links as SankeyLink<N, L>[]).map((l, i) => {
            const target = l.target as SankeyNode<N, L>;
            return (
              <path
                key={i}
                d={sankeyLinkHorizontal()(l) ?? undefined}
                fill="none"
                stroke={COLOUR[target.id as FlowId]}
                strokeOpacity={0.35}
                strokeWidth={Math.max(2, l.width ?? 0)}
              />
            );
          })}
          {(layout.nodes as SankeyNode<N, L>[]).map((n) => (
            <rect
              key={n.id}
              x={n.x0}
              y={n.y0}
              width={(n.x1 ?? 0) - (n.x0 ?? 0)}
              height={Math.max(2, (n.y1 ?? 0) - (n.y0 ?? 0))}
              fill={n.id === "issued" ? "#7a5400" : COLOUR[n.id as FlowId]}
            />
          ))}
        </svg>
      )}
      <dl className="grid grid-cols-1 gap-1">
        <div className="flex justify-between gap-2 border-b border-paper-line pb-1 font-bold">
          <dt>{t("settle.issued")}</dt>
          <dd className="font-mono tabular-nums">{formatGrams(data.issued, { unit: true })}</dd>
        </div>
        {data.legend.map((row) => (
          <div key={row.id} className="flex items-center justify-between gap-2">
            <dt className="flex items-center gap-2">
              <span aria-hidden className="inline-block h-3 w-3 rounded-sm" style={{ background: COLOUR[row.id] }} />
              {label(row.id)}
            </dt>
            <dd className="whitespace-nowrap font-mono tabular-nums">{formatGrams(row.value, { unit: true })}</dd>
          </div>
        ))}
      </dl>
    </figure>
  );
}
