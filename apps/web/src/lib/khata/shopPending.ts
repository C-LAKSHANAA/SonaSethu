/** GET /me/account as the shop sees it: only what the shop itself can act on. Parsed through a whitelist. */

export const SHOP_PENDING_KINDS = ["ENTRY_READING", "ENTRY_SIGN", "SETTLEMENT_DRAFT", "SETTLEMENT_SIGN", "PAYMENT_REQUEST", "DISPUTE_OPEN"] as const;
export type ShopPendingKind = (typeof SHOP_PENDING_KINDS)[number];

export interface ShopPendingItem {
  kind: ShopPendingKind;
  id: string;
  job_id: string;
  job_ref: string;
  karigar_name: string;
  design: string;
  settlement_id: string | null;
  note: string;
  created_at: string;
}

export interface ShopPending {
  shop_name: string;
  as_of: string;
  pending: ShopPendingItem[];
}

const str = (v: unknown): string => (typeof v === "string" ? v : "");

export function parseShopPending(raw: unknown): ShopPending {
  const o = (raw && typeof raw === "object" ? raw : {}) as Record<string, unknown>;
  if (!Array.isArray(o.pending)) throw new TypeError("shop pending: no pending list");
  const shop = (o.shop && typeof o.shop === "object" ? o.shop : {}) as Record<string, unknown>;
  const pending: ShopPendingItem[] = [];
  for (const it of o.pending as unknown[]) {
    if (!it || typeof it !== "object") continue;
    const r = it as Record<string, unknown>;
    if (!SHOP_PENDING_KINDS.includes(r.kind as ShopPendingKind) || !str(r.job_id)) continue; // unknown kinds are skipped, never guessed
    pending.push({
      kind: r.kind as ShopPendingKind,
      id: str(r.id),
      job_id: str(r.job_id),
      job_ref: str(r.job_ref),
      karigar_name: str(r.karigar_name),
      design: str(r.design),
      settlement_id: str(r.settlement_id) || null,
      note: str(r.note),
      created_at: str(r.created_at),
    });
  }
  return { shop_name: str(shop.name), as_of: str(o.as_of), pending };
}

/** Where the shop acts on each item. */
export function shopPendingHref(item: ShopPendingItem): string {
  switch (item.kind) {
    case "SETTLEMENT_SIGN":
    case "PAYMENT_REQUEST":
      return `/settlements/${encodeURIComponent(item.id)}`;
    case "DISPUTE_OPEN":
      return item.settlement_id ? `/settlements/${encodeURIComponent(item.settlement_id)}` : `/jobs/${encodeURIComponent(item.job_id)}`;
    default:
      return `/jobs/${encodeURIComponent(item.job_id)}`;
  }
}
