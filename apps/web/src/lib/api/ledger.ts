import type { Client } from "./client";
import { parseShopPending, type ShopPending } from "@/lib/khata/shopPending";
import type { CaptureSource, EntryType, JobStatus } from "./types";
import { toBlindView, type BlindEntry, type Side } from "@/lib/capture/blindView";
import { parseAccount, type Account } from "@/lib/khata/account";
import {
  attestBody,
  parseAttestResult,
  parseBenchmark,
  parseSettlement,
  type Benchmark,
  type Known,
  type Settlement,
  type Viewer,
} from "@/lib/settlement/settlement";
import type { SettlementOption } from "./types";
import { ApiError } from "./errors";
import {
  isLinkToken,
  parseCredential,
  parseLot,
  parseProfile,
  parseShare,
  parseTrack,
  parseVerify,
  type Credential,
  type LotView,
  type Profile,
  type ShareResult,
  type TrackView,
  type VerifyView,
} from "@/lib/public/public";

/** A malformed link token is answered locally as "not found" and never sent to the API. */
function token(t: string): string {
  if (!isLinkToken(t)) throw new ApiError(404, "NOT_FOUND", "Link not found");
  return encodeURIComponent(t);
}
import { parseJewellerSignal, parseKarigarLoad, parseRisk, type JewellerSignal, type KarigarLoad, type Risk } from "@/lib/muhurat/capacity";

/**
 * Typed calls to the ledger service used by the web app.
 *
 * Endpoints marked CONTRACT exist in plan section 3.5; their bodies are still guesses until
 * openapi.yaml lands. Endpoints marked ASSUMED are NOT in section 3.5 and have been raised
 * with the team as gaps. When the contract PR merges, reconcile this file first.
 */

// ---------- Jobs (CONTRACT: POST /jobs, GET /jobs, GET /jobs/{id}) ----------

export interface JobTerms {
  allowed_wastage_bp: number;
  labour_rate_paise_per_g: number;
}

export interface Job {
  job_id: string;
  job_ref: string; // human reference such as "J-1042" (ASSUMED field)
  customer_name: string;
  design: string;
  category: string;
  occasion_date: string; // YYYY-MM-DD
  karigar_id: string;
  karigar_name: string;
  job_status: JobStatus;
  terms: JobTerms;
  issue_entry_id: string | null; // ASSUMED: the ISSUE entry for this job, once started
  /** The RETURN_PIECE and RETURN_SCRAP entries, once the shop starts weighing them. */
  /** Which weighing is next, from the ledger: ISSUE, RETURN_PIECE, RETURN_SCRAP, SETTLE or DONE. */
  stage?: "ISSUE" | "RETURN_PIECE" | "RETURN_SCRAP" | "SETTLE" | "DONE";
  return_entry_id?: string | null;
  scrap_entry_id?: string | null;
  huid?: string | null;
  settlement_id?: string | null; // ASSUMED: the settlement for this job, once drafted
  /** ASSUMED: density measured by Paani Pariksha at issue, as integers (g/cm³ × 1000). */
  issue_density?: { density_milli: number; uncertainty_milli: number } | null;
  /** ASSUMED: token for the customer's status link (/track/{token}). */
  track_token?: string | null;
}

/** ASSUMED evidence payload for a water test. Integers only; the ledger may recompute. */
export interface WaterTestRecord {
  job_id: string;
  stage: "ISSUE" | "RETURN";
  air_mg: number;
  water_mg: number;
  resolution_mg: number;
  temp_deci_c: number; // 25.0 °C -> 250
  density_milli: number;
  uncertainty_milli: number;
  karat_estimate_deci: number | null; // 22.0K -> 220; null when not consistent with gold
  possible_purity_drop: boolean;
}

export interface CreateJobBody {
  customer_name: string;
  customer_phone?: string;
  design: string;
  category: string;
  occasion_date: string;
  karigar_id: string;
  terms: JobTerms;
}

/** ASSUMED: design categories are not enumerated in section 3.2. D's benchmark keys on them. */
export const PROVISIONAL_CATEGORIES = ["necklace", "chain", "bangle", "ring", "earrings", "pendant", "other"] as const;

// ---------- Parties (ASSUMED: GET /karigars, the karigars this jeweller works with) ----------

export interface KarigarSummary {
  party_id: string;
  name: string;
}

// ---------- Scales (ASSUMED: GET /scales; CONTRACT: POST /scale-checks) ----------

export interface Scale {
  scale_id: string;
  name: string;
  resolution_mg: number;
  last_verified_on: string | null; // legal-metrology verification date
  checked_today: boolean;
  /** ASSUMED (C-002): allowed difference for a check on this scale, set by the shop. Absent: 2 x resolution. */
  tolerance_mg?: number | null;
}

export interface ScaleCheckBody {
  scale_id: string;
  reference_mg: number; // certified test weight
  reading_mg: number;
  evidence_id: string | null;
}

export interface ScaleCheckResult {
  scale_check_id: string;
  deviation_mg: number; // computed by the ledger, signed
  within_tolerance: boolean;
}

/** Certified test weights a shop typically keeps. */
export const CHECK_WEIGHTS_MG = [10000, 20000, 50000, 100000] as const;

// ---------- Evidence (ASSUMED: POST /evidence, multipart, returns id) ----------

export interface Evidence {
  evidence_id: string;
  url: string;
}

// ---------- Captures and attestations (CONTRACT: POST /captures, GET /entries/{id}, POST /attestations) ----------

export interface CaptureBody {
  job_id: string;
  entry_type: EntryType;
  entry_id?: string; // present for a re-weigh round on an existing entry
  value_mg: number; // gross reading
  stone_count: number; // ASSUMED field
  stone_mg: number; // ASSUMED field
  purity_ppt: number; // ASSUMED field
  source: CaptureSource;
  scale_id: string | null; // null from the karigar side (ASSUMED: ledger uses the shop's scale for this entry)
  evidence_id: string | null;
  /** ASSUMED: idempotency key so a reading retried after a network failure is recorded once. */
  client_request_id?: string;
  /** ASSUMED: when a queued reading was actually taken on the phone. */
  captured_offline_at?: string;
}

/** POST /settlements/draft: the jeweller states the day's rate and where it came from. */
export interface DraftSettlementBody {
  job_id: string;
  gold_rate_paise_per_g: number;
  gold_rate_source: string;
}

export function ledgerApi(api: Client) {
  return {
    listJobs: () => api.get<Job[]>("/jobs"),
    getJob: (id: string) => api.get<Job>(`/jobs/${encodeURIComponent(id)}`),
    createJob: (body: CreateJobBody) => api.post<Job>("/jobs", body),

    listKarigars: () => api.get<KarigarSummary[]>("/karigars"),

    listScales: () => api.get<Scale[]>("/scales"),
    submitScaleCheck: (body: ScaleCheckBody) => api.post<ScaleCheckResult>("/scale-checks", body),

    uploadEvidence: (file: Blob, kind: "SCALE_PHOTO" | "CHECK_WEIGHT_PHOTO") => {
      const form = new FormData();
      form.set("kind", kind);
      form.set("file", file);
      return api.postForm<Evidence>("/evidence", form);
    },
    /** ASSUMED: water-test result stored as evidence (kind WATER_TEST) on the job. */
    saveWaterTest: (record: WaterTestRecord) => {
      for (const [k, v] of Object.entries(record)) {
        if (typeof v === "number" && !Number.isSafeInteger(v)) throw new TypeError(`${k} must be an integer`);
      }
      const form = new FormData();
      form.set("kind", "WATER_TEST");
      form.set("job_id", record.job_id);
      form.set("file", new Blob([JSON.stringify(record)], { type: "application/json" }), "water-test.json");
      return api.postForm<Evidence>("/evidence", form);
    },

    /** Every entry response goes through the blind filter before the UI sees it. */
    getEntry: async (id: string): Promise<BlindEntry> =>
      toBlindView(await api.get<unknown>(`/entries/${encodeURIComponent(id)}`)),
    submitCapture: async (body: CaptureBody): Promise<BlindEntry> => toBlindView(await api.post<unknown>("/captures", body)),
    /** CONTRACT: GET /me/account (karigar only). Parsed through a whitelist. */
    /**
     * CONTRACT: GET /me/account. The team's task list names /khata/{id}; neither is on A's ledger yet.
     * Use the contract path, and only if the server does not have it, try /khata/{my own id}.
     */
    getMyAccount: async (partyId?: string): Promise<Account> => {
      try {
        return parseAccount(await api.get<unknown>("/me/account"));
      } catch (e) {
        if (!partyId || !(e instanceof ApiError) || e.code !== "NOT_ON_SERVER") throw e;
        return parseAccount(await api.get<unknown>(`/khata/${encodeURIComponent(partyId)}`));
      }
    },
    /** GET /me/account as the shop: what is waiting for the shop to act on. */
    getShopPending: async (): Promise<ShopPending> => parseShopPending(await api.get<unknown>("/me/account")),
    /** CONTRACT: GET /me/export, a PDF of everything (D renders it). */
    exportMyAccount: () => api.getBlob("/me/export", "application/pdf"),
    /** CONTRACT: POST /milestones/{id}/confirm, the karigar confirms a drafted milestone. */
    confirmMilestone: (id: string) => api.post<unknown>(`/milestones/${encodeURIComponent(id)}/confirm`, {}),

    // ---------- Settlement (Hisaab) ----------
    /**
     * CONTRACT: POST /settlements/draft {job_id, gold_rate_paise_per_g}. The ledger computes the mass
     * balance and proposes. gold_rate_source is sent too: every conversion states its source (C-001
     * asks A to accept it; the ledger ignores it until then).
     */
    draftSettlement: async (body: DraftSettlementBody, ctx: Viewer & Known): Promise<Settlement> => {
      if (!Number.isInteger(body.gold_rate_paise_per_g) || body.gold_rate_paise_per_g < 1) {
        throw new Error("gold_rate_paise_per_g must be a whole number of paise, at least 1");
      }
      const source = body.gold_rate_source.trim();
      if (!source) throw new Error("gold_rate_source is required: every rate states where it came from");
      const raw = await api.post<unknown>("/settlements/draft", { job_id: body.job_id, gold_rate_paise_per_g: body.gold_rate_paise_per_g, gold_rate_source: source });
      return parseSettlement(raw, ctx, ctx);
    },
    /** ASSUMED: GET /settlements/{id} (not in the contract yet; requested in C-001). */
    getSettlement: async (id: string, ctx: Viewer & Known): Promise<Settlement> =>
      parseSettlement(await api.get<unknown>(`/settlements/${encodeURIComponent(id)}`), ctx, ctx),
    /** CONTRACT: POST /settlements/{id}/attest. Returns the new status; the signer is this login. */
    attestSettlement: async (id: string, option: SettlementOption | null, mySide: Side) =>
      parseAttestResult(await api.post<unknown>(`/settlements/${encodeURIComponent(id)}/attest`, attestBody(option, mySide))),
    /** CONTRACT (owner D): GET /analytics/benchmark?job_id= */
    getBenchmark: async (jobId: string): Promise<Benchmark> =>
      parseBenchmark(await api.get<unknown>(`/analytics/benchmark?job_id=${encodeURIComponent(jobId)}`)),
    /** CONTRACT: POST /payments/upi-request (only after both signed; the ledger sets the amount). */
    requestUpi: (settlementId: string) => api.post<unknown>("/payments/upi-request", { settlement_id: settlementId }),
    /** CONTRACT: POST /payments/{id}/confirm, the karigar confirms he received the money. */
    confirmPayment: (paymentId: string) => api.post<unknown>(`/payments/${encodeURIComponent(paymentId)}/confirm`, {}),
    /** CONTRACT: POST /disputes. Body ASSUMED. */
    raiseDispute: (body: { subject_type: "SETTLEMENT" | "ENTRY"; subject_id: string; job_id: string; note: string }) =>
      api.post<{ dispute_id: string }>("/disputes", body),

    // ---------- Muhurat (owner D) ----------
    /** CONTRACT: GET /analytics/capacity/{karigar_id}, as the karigar himself: his full load. */
    getMyLoad: async (karigarId: string): Promise<KarigarLoad> =>
      parseKarigarLoad(await api.get<unknown>(`/analytics/capacity/${encodeURIComponent(karigarId)}`)),
    /** Same endpoint as a jeweller: only the coarse signal is kept, whatever else is sent. */
    getKarigarSignal: async (karigarId: string): Promise<JewellerSignal> =>
      parseJewellerSignal(await api.get<unknown>(`/analytics/capacity/${encodeURIComponent(karigarId)}`)),
    /** CONTRACT: GET /analytics/risk?job_id= */
    getRisk: async (jobId: string): Promise<Risk> =>
      parseRisk(await api.get<unknown>(`/analytics/risk?job_id=${encodeURIComponent(jobId)}`)),

    // ---------- Public pages (no login) ----------
    /** CONTRACT: GET /public/track/{token}. Customer view; gold data stripped in parseTrack. */
    getTrack: async (t: string): Promise<TrackView> => parseTrack(await api.get<unknown>(`/public/track/${token(t)}`)),
    /** ASSUMED: GET /public/lots/{token} (contract has GET /lots/{id}, which needs a login). */
    getLot: async (t: string): Promise<LotView> => parseLot(await api.get<unknown>(`/public/lots/${token(t)}`)),
    /** ASSUMED: POST /public/lots/{token}/assay (contract: POST /lots/{id}/assay). */
    submitAssay: async (t: string, body: { recovered_fine_mg: number; charges_paise: number; assay_ref: string }): Promise<LotView> =>
      parseLot(await api.post<unknown>(`/public/lots/${token(t)}/assay`, body)),
    /** CONTRACT: GET /entries/{id}/verify (public). */
    verifyEntry: async (id: string): Promise<VerifyView> =>
      parseVerify(await api.get<unknown>(`/entries/${encodeURIComponent(id)}/verify`)),
    /** CONTRACT: GET /profiles/{party_id}. */
    getProfile: async (partyId: string): Promise<Profile> => parseProfile(await api.get<unknown>(`/profiles/${encodeURIComponent(partyId)}`)),
    /** CONTRACT: POST /profiles/share. Body ASSUMED. */
    shareProfile: async (expiresInDays: number): Promise<ShareResult> =>
      parseShare(await api.post<unknown>("/profiles/share", { expires_in_days: expiresInDays })),
    /** ASSUMED: GET /public/credentials/{token}, the verifier's view of a shared Sona Patra. */
    getCredential: async (t: string): Promise<Credential> => parseCredential(await api.get<unknown>(`/public/credentials/${token(t)}`)),

    attestEntry: async (entryId: string): Promise<BlindEntry> =>
      toBlindView(await api.post<unknown>("/attestations", { subject_type: "ENTRY", subject_id: entryId })),
  };
}

export type LedgerApi = ReturnType<typeof ledgerApi>;
