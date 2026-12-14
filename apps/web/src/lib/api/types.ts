/**
 * PROVISIONAL hand-typed types from Implementation Plan section 3 (Contract v1).
 * Replace with the client generated from contracts/openapi.yaml (openapi-typescript)
 * once A's "contract" PR is merged. Do not add fields that the contract does not define;
 * anything marked ASSUMED below must be checked against openapi.yaml.
 *
 * Units (section 3.1): *_mg integer milligrams, *_ppt integer parts per thousand,
 * *_bp integer basis points, *_paise integer paise. Never floats.
 */

export const ROLES = [
  "jeweller_owner",
  "counter_staff",
  "karigar",
  "karigar_helper",
  "refiner",
  "customer",
  "agent",
] as const;
export type Role = (typeof ROLES)[number];

export const ENTRY_TYPES = [
  "ISSUE",
  "RETURN_PIECE",
  "RETURN_SCRAP",
  "SCRAP_TO_LOT",
  "REFINER_CREDIT",
  "CORRECTION",
  "SETTLEMENT",
  "PAYMENT",
] as const;
export type EntryType = (typeof ENTRY_TYPES)[number];

export const ENTRY_STATUSES = ["DRAFT", "AWAITING_COUNTERPARTY", "MISMATCH", "LOCKED"] as const;
export type EntryStatus = (typeof ENTRY_STATUSES)[number];

export const SETTLEMENT_STATUSES = [
  "PROPOSED",
  "SIGNED_ONE",
  "SIGNED_BOTH",
  "DISPUTED",
  "CLOSED",
] as const;
export type SettlementStatus = (typeof SETTLEMENT_STATUSES)[number];

export const SETTLEMENT_OPTIONS = [
  "KARIGAR_RETURNS_METAL",
  "DEDUCT_AT_RATE",
  "HOLD_FOR_REFINER",
  "CARRY_FORWARD",
] as const;
export type SettlementOption = (typeof SETTLEMENT_OPTIONS)[number];

export const LOSS_BANDS = ["NORMAL", "BORDERLINE", "NEEDS_REVIEW"] as const;
export type LossBand = (typeof LOSS_BANDS)[number];

export const CAPACITY_LEVELS = ["AVAILABLE", "BUSY", "FULL"] as const;
export type CapacityLevel = (typeof CAPACITY_LEVELS)[number];

export const CAPTURE_SOURCES = ["PHOTO_OCR", "VOICE", "TYPED", "SCALE_DEVICE"] as const;
export type CaptureSource = (typeof CAPTURE_SOURCES)[number];

export const JOB_STATUSES = [
  "OPEN",
  "ISSUED",
  "IN_PROGRESS",
  "RETURNED",
  "SETTLING",
  "CLOSED",
  "DISPUTED",
] as const;
export type JobStatus = (typeof JOB_STATUSES)[number];

/** BCP-47 language codes the web UI ships (section 3.1; UI subset from 9.5). */
export const UI_LANGUAGES = ["en-IN", "hi-IN", "kn-IN"] as const;
export type UiLanguage = (typeof UI_LANGUAGES)[number];

/** Section 3.4 error body. */
export interface ApiErrorBody {
  error: {
    code: string; // UPPER_SNAKE, e.g. READINGS_MISMATCH, FORBIDDEN_ROLE
    message: string;
    details: Record<string, unknown>;
  };
}

/** Section 3.3: JWT carries party_id and role. Other claims are optional. */
export interface TokenClaims {
  party_id: string; // UUID v4
  role: Role;
  exp?: number; // seconds since epoch (standard JWT claim)
}

/** ASSUMED request/response shapes for /auth (not specified in section 3.5). */
export interface RequestCodeBody {
  phone: string; // E.164, e.g. +919876543210
}
export interface VerifyBody {
  phone: string;
  code: string; // six digits
}
export interface VerifyResponse {
  token: string; // JWT
}
