"use client";

import { usePathname, useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useSession } from "@/lib/auth/session";
import { tourForRoute, type TourConfig, type TourStep } from "./tourSteps";
import { TourOverlay } from "./TourOverlay";

type TourPhase = "idle" | "welcome" | "touring";

interface TourContextValue {
  phase: TourPhase;
  config: TourConfig | null;
  stepIndex: number;
  currentStep: TourStep | null;
  startTour: () => void;
  openWelcome: () => void;
  next: () => void;
  back: () => void;
  skip: () => void;
  finish: () => void;
}

const TourContext = createContext<TourContextValue | null>(null);

const APP_SHELL_PREFIXES = ["/jobs", "/approvals", "/scale-check", "/karigars", "/khata", "/load", "/passport", "/settlements", "/agent", "/settings", "/water-test"];

function isTourEligibleRoute(pathname: string): boolean {
  if (pathname === "/") return true;
  return APP_SHELL_PREFIXES.some((p) => pathname === p || pathname.startsWith(`${p}/`));
}

function readDone(key: string): boolean {
  try {
    return window.localStorage.getItem(key) === "done";
  } catch {
    return false;
  }
}

function writeDone(key: string): void {
  try {
    window.localStorage.setItem(key, "done");
  } catch {
    // ignore storage quota / privacy mode errors
  }
}

export function TourProvider({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { ready, claims } = useSession();

  const [phase, setPhase] = useState<TourPhase>("idle");
  const [stepIndex, setStepIndex] = useState(0);
  const [activeConfig, setActiveConfig] = useState<TourConfig | null>(null);

  const routeConfig = useMemo(() => {
    if (!isTourEligibleRoute(pathname)) return null;
    return tourForRoute(pathname, claims?.role ?? null);
  }, [pathname, claims?.role]);

  // Auto-open welcome modal for first-time visitors (disabled in test runner).
  useEffect(() => {
    if (process.env.NODE_ENV === "test") return;
    if (!ready || !routeConfig) return;
    if (pathname !== "/" && !claims) return;
    if (phase !== "idle") return;
    if (readDone(routeConfig.storageKey)) return;

    const timer = window.setTimeout(() => {
      setActiveConfig(routeConfig);
      setStepIndex(0);
      setPhase("welcome");
    }, 350);
    return () => window.clearTimeout(timer);
  }, [ready, routeConfig, pathname, claims, phase]);

  // If user logs out or navigates away from tour-eligible routes, close tour cleanly.
  useEffect(() => {
    if (phase !== "idle" && !isTourEligibleRoute(pathname)) {
      setPhase("idle");
    }
  }, [pathname, phase]);

  const config = activeConfig ?? routeConfig;
  const currentStep = phase === "touring" && config ? (config.steps[stepIndex] ?? null) : null;

  // Handle cross-page navigation when a step targets another route.
  useEffect(() => {
    if (phase !== "touring" || !currentStep?.route) return;
    if (pathname !== currentStep.route) {
      router.push(currentStep.route);
    }
  }, [phase, currentStep, pathname, router]);

  const markDoneAndClose = useCallback(() => {
    if (config) writeDone(config.storageKey);
    setPhase("idle");
    setStepIndex(0);
    setActiveConfig(null);
  }, [config]);

  const startTour = useCallback(() => {
    const target = routeConfig ?? activeConfig;
    if (!target) return;
    setActiveConfig(target);
    setStepIndex(0);
    setPhase("touring");
  }, [routeConfig, activeConfig]);

  const openWelcome = useCallback(() => {
    const target = routeConfig ?? activeConfig;
    if (!target) return;
    setActiveConfig(target);
    setStepIndex(0);
    setPhase("welcome");
  }, [routeConfig, activeConfig]);

  const next = useCallback(() => {
    if (!config) return;
    if (stepIndex + 1 >= config.steps.length) {
      markDoneAndClose();
    } else {
      setStepIndex((i) => i + 1);
    }
  }, [config, stepIndex, markDoneAndClose]);

  const back = useCallback(() => {
    setStepIndex((i) => Math.max(0, i - 1));
  }, []);

  const value = useMemo<TourContextValue>(
    () => ({
      phase,
      config,
      stepIndex,
      currentStep,
      startTour,
      openWelcome,
      next,
      back,
      skip: markDoneAndClose,
      finish: markDoneAndClose,
    }),
    [phase, config, stepIndex, currentStep, startTour, openWelcome, next, back, markDoneAndClose],
  );

  return (
    <TourContext.Provider value={value}>
      {children}
      <TourOverlay />
    </TourContext.Provider>
  );
}

export function useTour(): TourContextValue {
  const ctx = useContext(TourContext);
  if (!ctx) {
    throw new Error("useTour must be used inside TourProvider");
  }
  return ctx;
}

export function useOptionalTour(): TourContextValue | null {
  return useContext(TourContext);
}
