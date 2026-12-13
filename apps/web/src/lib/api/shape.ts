/**
 * Small whitelist validators for API responses. Parsers build NEW objects from these, so
 * fields the UI did not ask for never reach React state. All numbers must be safe integers.
 */

export class ShapeError extends Error {
  constructor(path: string, why: string) {
    super(`Unexpected data at ${path}: ${why}`);
    this.name = "ShapeError";
  }
}

export type Obj = Record<string, unknown>;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export const isObj = (v: unknown): v is Obj => typeof v === "object" && v !== null && !Array.isArray(v);

export function obj(v: unknown, path: string): Obj {
  if (!isObj(v)) throw new ShapeError(path, "not an object");
  return v;
}
export function arr(v: unknown, path: string): unknown[] {
  if (v === undefined || v === null) return [];
  if (!Array.isArray(v)) throw new ShapeError(path, "not an array");
  return v;
}
/** Safe integer, at least `min` (default 0). Use signedInt for balances. */
export function int(v: unknown, path: string, min = 0): number {
  if (typeof v !== "number" || !Number.isSafeInteger(v) || v < min) throw new ShapeError(path, "not a safe integer");
  return v;
}
export function signedInt(v: unknown, path: string): number {
  return int(v, path, -Number.MAX_SAFE_INTEGER);
}
export function optInt(v: unknown, path: string): number | null {
  return v === undefined || v === null ? null : int(v, path);
}
export function optSignedInt(v: unknown, path: string): number | null {
  return v === undefined || v === null ? null : signedInt(v, path);
}
export function uuid(v: unknown, path: string): string {
  if (typeof v !== "string" || !UUID.test(v)) throw new ShapeError(path, "not a UUID");
  return v;
}
export function optUuid(v: unknown, path: string): string | null {
  return v === undefined || v === null ? null : uuid(v, path);
}
export function str(v: unknown, path: string): string {
  if (typeof v !== "string") throw new ShapeError(path, "not a string");
  return v;
}
export function optStr(v: unknown, path: string): string | null {
  return v === undefined || v === null ? null : str(v, path);
}
export function oneOf<T extends string>(v: unknown, allowed: readonly T[], path: string): T {
  if (typeof v !== "string" || !(allowed as readonly string[]).includes(v)) {
    throw new ShapeError(path, `not one of ${allowed.join(",")}`);
  }
  return v as T;
}
export function optOneOf<T extends string>(v: unknown, allowed: readonly T[], path: string): T | null {
  return v === undefined || v === null ? null : oneOf(v, allowed, path);
}
