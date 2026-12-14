import { CAPACITY_LEVELS, type CapacityLevel } from "@/lib/api/types";
import { arr, int, obj, oneOf, optStr, ShapeError, str, uuid } from "@/lib/api/shape";

/**
 * Muhurat capacity radar (design doc 5.6), served by D's analytics endpoints.
 * Shapes ASSUMED until openapi.yaml.
 *
 * Privacy rule: a karigar sees his whole load across all jewellers; a jeweller sees only a
 * coarse signal (AVAILABLE / BUSY / FULL until a date) and never another jeweller's jobs or names.
 * The two parsers below enforce that in the browser as well as the server.
 */

export interface WeekJob {
  job_id: string;
  job_ref: string;
  jeweller_name: string;
  hours: number;
  due_date: string | null;
}

export interface Week {
  week_start: string;
  demand_hours: number;
  utilisation_pct: number;
  level: CapacityLevel;
  jobs: WeekJob[];
}

export interface Signal {
  level: CapacityLevel;
  busy_until: string | null;
}

export interface KarigarLoad {
  karigar_id: string;
  capacity_hours_per_week: number;
  signal: Signal;
  weeks: Week[];
}

function signal(v: unknown, p: string): Signal {
  const o = obj(v, p);
  return { level: oneOf(o.level, CAPACITY_LEVELS, `${p}.level`), busy_until: optStr(o.busy_until, `${p}.busy_until`) };
}

/** For the karigar himself: everything about his own load. */
export function parseKarigarLoad(raw: unknown): KarigarLoad {
  const o = obj(raw, "capacity");
  return {
    karigar_id: uuid(o.karigar_id, "karigar_id"),
    capacity_hours_per_week: int(o.capacity_hours_per_week, "capacity_hours_per_week", 1),
    signal: signal(o.signal, "signal"),
    weeks: arr(o.weeks, "weeks").map((w, i) => {
      const wo = obj(w, `weeks[${i}]`);
      return {
        week_start: str(wo.week_start, `weeks[${i}].week_start`),
        demand_hours: int(wo.demand_hours, `weeks[${i}].demand_hours`),
        utilisation_pct: int(wo.utilisation_pct, `weeks[${i}].utilisation_pct`),
        level: oneOf(wo.level, CAPACITY_LEVELS, `weeks[${i}].level`),
        jobs: arr(wo.jobs, `weeks[${i}].jobs`).map((j, n) => {
          const jo = obj(j, `weeks[${i}].jobs[${n}]`);
          return {
            job_id: uuid(jo.job_id, `weeks[${i}].jobs[${n}].job_id`),
            job_ref: str(jo.job_ref, `weeks[${i}].jobs[${n}].job_ref`),
            jeweller_name: str(jo.jeweller_name, `weeks[${i}].jobs[${n}].jeweller_name`),
            hours: int(jo.hours, `weeks[${i}].jobs[${n}].hours`),
            due_date: optStr(jo.due_date, `weeks[${i}].jobs[${n}].due_date`),
          };
        }),
      };
    }),
  };
}

export interface JewellerSignal {
  karigar_id: string;
  level: CapacityLevel;
  busy_until: string | null;
}

/** For a jeweller: ONLY the coarse signal. Anything else in the response is discarded here. */
export function parseJewellerSignal(raw: unknown): JewellerSignal {
  const o = obj(raw, "capacity");
  const s = signal(o.signal, "signal");
  return { karigar_id: uuid(o.karigar_id, "karigar_id"), level: s.level, busy_until: s.busy_until };
}

export interface Risk {
  job_id: string;
  p_late: number; // probability 0..1 from D's Monte Carlo; not a gold or money figure
  expected_finish: string;
  due_date: string | null;
  drivers: string[];
}

export function parseRisk(raw: unknown): Risk {
  const o = obj(raw, "risk");
  const p = o.p_late;
  if (typeof p !== "number" || !Number.isFinite(p) || p < 0 || p > 1) throw new ShapeError("p_late", "not a probability 0..1");
  return {
    job_id: uuid(o.job_id, "job_id"),
    p_late: p,
    expected_finish: str(o.expected_finish, "expected_finish"),
    due_date: optStr(o.due_date, "due_date"),
    drivers: arr(o.drivers, "drivers").map((d, i) => str(d, `drivers[${i}]`)),
  };
}

export type RiskLevel = "LOW" | "AMBER" | "RED";

/** D's thresholds (plan 9.6): amber above 0.30, red above 0.60. */
export function riskLevel(pLate: number): RiskLevel {
  if (pLate > 0.6) return "RED";
  if (pLate > 0.3) return "AMBER";
  return "LOW";
}
