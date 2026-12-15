"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Icon, Mark } from "@/components/Icon";
import { useTour } from "./TourProvider";

interface Rect {
  top: number;
  left: number;
  width: number;
  height: number;
}

const PAD = 8;
const VIEWPORT_MARGIN = 16;

function findVisibleTarget(selector?: string): HTMLElement | null {
  if (!selector || typeof document === "undefined") return null;
  const candidates = selector.split(",").map((s) => s.trim()).filter(Boolean);
  for (const sel of candidates) {
    const nodes = document.querySelectorAll<HTMLElement>(sel);
    for (const el of nodes) {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) return el;
    }
  }
  return null;
}

export function TourOverlay() {
  const { phase, config, stepIndex, currentStep, startTour, next, back, skip, finish } = useTour();
  const [targetRect, setTargetRect] = useState<Rect | null>(null);
  const [tooltipSize, setTooltipSize] = useState<{ width: number; height: number }>({ width: 340, height: 240 });
  const tooltipRef = useRef<HTMLDivElement>(null);

  // Keyboard navigation (Escape to skip, Left/Right arrows for Back/Next)
  useEffect(() => {
    if (phase === "idle") return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        skip();
      } else if (phase === "touring" && e.key === "ArrowRight") {
        e.preventDefault();
        next();
      } else if (phase === "touring" && e.key === "ArrowLeft" && stepIndex > 0) {
        e.preventDefault();
        back();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [phase, stepIndex, next, back, skip]);

  // Measure target element, scroll into view, and track scroll/resize
  useEffect(() => {
    if (phase !== "touring" || !currentStep) {
      setTargetRect(null);
      return;
    }

    let cancelled = false;
    let pollId: number | undefined;
    let scrolled = false;

    const measure = () => {
      if (cancelled) return;
      const el = findVisibleTarget(currentStep.selector);
      if (!el) {
        setTargetRect(null);
        return;
      }
      if (!scrolled) {
        scrolled = true;
        el.scrollIntoView?.({ behavior: "smooth", block: "center", inline: "nearest" });
      }
      const r = el.getBoundingClientRect();
      setTargetRect({
        top: Math.max(0, r.top - PAD),
        left: Math.max(0, r.left - PAD),
        width: r.width + PAD * 2,
        height: r.height + PAD * 2,
      });
    };

    // Wait briefly if navigating between routes so the new page mounts
    let attempts = 0;
    const locate = () => {
      if (cancelled) return;
      const el = findVisibleTarget(currentStep.selector);
      if (el || !currentStep.selector || attempts >= 15) {
        measure();
      } else {
        attempts += 1;
        pollId = window.setTimeout(locate, 80);
      }
    };

    locate();
    window.addEventListener("resize", measure);
    window.addEventListener("scroll", measure, true);

    return () => {
      cancelled = true;
      if (pollId) window.clearTimeout(pollId);
      window.removeEventListener("resize", measure);
      window.removeEventListener("scroll", measure, true);
    };
  }, [phase, currentStep]);

  // Measure rendered tooltip dimensions for smart viewport clamping
  useLayoutEffect(() => {
    if (phase !== "touring" || !tooltipRef.current) return;
    const r = tooltipRef.current.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) {
      setTooltipSize({ width: r.width, height: r.height });
    }
  }, [phase, stepIndex, currentStep, targetRect]);

  if (phase === "idle" || !config) return null;

  if (phase === "welcome") {
    return (
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="tour-welcome-title"
        className="fixed inset-0 z-[70] flex items-center justify-center bg-kasauti-900/55 p-4 backdrop-blur-[2px]"
      >
        <div className="w-full max-w-lg animate-modalIn rounded-3xl border border-paper-sand bg-paper-card p-6 shadow-lift sm:p-8">
          <div className="flex items-start justify-between gap-4">
            <div className="flex items-center gap-3">
              <Mark className="h-11 w-11 shrink-0" />
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.14em] text-bahi-700">Interactive Product Tour</p>
                <h2 id="tour-welcome-title" className="font-display text-2xl leading-tight text-ink sm:text-[1.75rem]">
                  {config.welcomeTitle}
                </h2>
              </div>
            </div>
            <button
              type="button"
              onClick={skip}
              aria-label="Close welcome dialog"
              className="flex h-9 w-9 items-center justify-center rounded-xl text-kasauti-600 transition-colors hover:bg-paper-deep hover:text-ink"
            >
              <Icon name="close" className="h-5 w-5" />
            </button>
          </div>

          <p className="mt-4 text-base leading-relaxed text-kasauti-700">{config.welcomeSubtitle}</p>

          <div className="mt-5 rounded-2xl border border-paper-line bg-paper p-4">
            <p className="text-xs font-semibold uppercase tracking-[0.1em] text-kasauti-600">What you can explore</p>
            <ul className="mt-2.5 flex flex-col gap-2">
              {config.welcomeHighlights.map((item) => (
                <li key={item} className="flex items-start gap-2.5 text-[15px] text-ink">
                  <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-bahi-700 text-paper-card">
                    <Icon name="check" className="h-3.5 w-3.5" />
                  </span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="mt-6 flex flex-col-reverse gap-2.5 sm:flex-row sm:items-center sm:justify-between">
            <button type="button" onClick={skip} className="btn-secondary min-h-[44px] px-4 text-sm">
              Skip for now
            </button>
            <button type="button" onClick={startTour} className="btn-primary min-h-[46px] px-6">
              <Icon name="compass" className="h-5 w-5" />
              Take a Guided Tour ({config.steps.length} steps)
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (!currentStep) return null;

  const total = config.steps.length;
  const isFirst = stepIndex === 0;
  const isLast = stepIndex === total - 1;
  const progressPct = Math.round(((stepIndex + 1) / total) * 100);

  // Compute smart tooltip coordinates
  const vw = typeof window !== "undefined" ? window.innerWidth : 1024;
  const vh = typeof window !== "undefined" ? window.innerHeight : 768;
  const cardWidth = Math.min(360, vw - VIEWPORT_MARGIN * 2);

  let tooltipTop = Math.max(VIEWPORT_MARGIN, (vh - tooltipSize.height) / 2);
  let tooltipLeft = Math.max(VIEWPORT_MARGIN, (vw - cardWidth) / 2);

  if (targetRect) {
    const gap = 14;
    const spaceBelow = vh - (targetRect.top + targetRect.height) - VIEWPORT_MARGIN;
    const spaceAbove = targetRect.top - VIEWPORT_MARGIN;

    if (spaceBelow >= tooltipSize.height + gap || spaceBelow >= spaceAbove) {
      tooltipTop = Math.min(vh - tooltipSize.height - VIEWPORT_MARGIN, targetRect.top + targetRect.height + gap);
    } else {
      tooltipTop = Math.max(VIEWPORT_MARGIN, targetRect.top - tooltipSize.height - gap);
    }

    tooltipLeft = Math.min(
      Math.max(VIEWPORT_MARGIN, targetRect.left + targetRect.width / 2 - cardWidth / 2),
      vw - cardWidth - VIEWPORT_MARGIN,
    );
  }

  return (
    <div className="fixed inset-0 z-[60] pointer-events-none" aria-live="polite">
      {/* Backdrop or Spotlight cutout */}
      {targetRect ? (
        <div
          aria-hidden="true"
          className="fixed rounded-2xl border-2 border-sona-300 transition-all duration-300 ease-out"
          style={{
            top: targetRect.top,
            left: targetRect.left,
            width: targetRect.width,
            height: targetRect.height,
            boxShadow: "0 0 0 9999px rgba(44, 32, 24, 0.58), 0 0 0 4px rgba(228, 208, 177, 0.45)",
          }}
        />
      ) : (
        <div aria-hidden="true" className="fixed inset-0 bg-kasauti-900/58 transition-opacity duration-200" />
      )}

      {/* Contextual Tooltip Card */}
      <div
        ref={tooltipRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="tour-step-title"
        style={{
          top: tooltipTop,
          left: tooltipLeft,
          width: cardWidth,
        }}
        className="pointer-events-auto fixed z-[70] animate-modalIn rounded-2xl border border-paper-sand bg-paper-card p-5 shadow-lift transition-all duration-200"
      >
        <div className="flex items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-paper-deep px-2.5 py-0.5 text-xs font-semibold text-bahi-700">
            Step {stepIndex + 1} of {total}
          </span>
          <button
            type="button"
            onClick={skip}
            className="text-xs font-semibold text-kasauti-600 underline-offset-4 hover:text-ink hover:underline"
          >
            Skip tour
          </button>
        </div>

        {/* Progress Bar */}
        <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-paper-deep">
          <div
            className="h-full rounded-full bg-bahi-700 transition-all duration-300 ease-out"
            style={{ width: `${progressPct}%` }}
          />
        </div>

        <h3 id="tour-step-title" className="mt-3.5 font-display text-xl leading-snug text-ink">
          {currentStep.title}
        </h3>
        <p className="mt-1.5 text-[15px] leading-relaxed text-kasauti-700">{currentStep.description}</p>

        <p className="mt-3 rounded-xl border border-paper-line bg-paper px-3 py-2 text-xs font-medium text-kasauti-700">
          <span className="font-semibold text-bahi-700">Next: </span>
          {currentStep.actionHint}
        </p>

        <div className="mt-4 flex items-center justify-between gap-2">
          <button
            type="button"
            onClick={back}
            disabled={isFirst}
            className="btn-secondary min-h-[40px] px-3.5 text-sm disabled:opacity-40"
          >
            Back
          </button>
          <button
            type="button"
            onClick={isLast ? finish : next}
            className="btn-primary min-h-[40px] px-4 text-sm"
          >
            {isLast ? "Finish" : "Next"}
            {!isLast && <Icon name="arrowRight" className="h-4 w-4" />}
          </button>
        </div>
      </div>
    </div>
  );
}
