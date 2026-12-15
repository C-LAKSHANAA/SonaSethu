"use client";

import { Icon } from "@/components/Icon";
import { useOptionalTour } from "./TourProvider";

export function TourTriggerButton({
  variant = "pill",
  label = "Guided Tour",
  className = "",
}: {
  variant?: "pill" | "button";
  label?: string;
  className?: string;
}) {
  const tour = useOptionalTour();
  if (!tour || !tour.config) return null;

  if (variant === "button") {
    return (
      <button
        type="button"
        onClick={tour.startTour}
        className={`btn-secondary min-h-[44px] px-4 text-sm ${className}`}
      >
        <Icon name="compass" className="h-4 w-4 text-bahi-700" />
        <span>{label}</span>
      </button>
    );
  }

  return (
    <button
      type="button"
      onClick={tour.startTour}
      aria-label={label}
      className={`inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-paper-sand bg-paper px-3 text-sm font-semibold text-bahi-700 transition-colors hover:border-sona-400 hover:bg-paper-deep ${className}`}
    >
      <Icon name="compass" className="h-4 w-4 shrink-0" />
      <span className="hidden sm:inline">{label}</span>
    </button>
  );
}
