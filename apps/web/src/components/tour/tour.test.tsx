import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { SessionProvider } from "@/lib/auth/session";
import { LanguageProvider } from "@/lib/i18n/language";
import { TourProvider, useTour } from "./TourProvider";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

function Harness() {
  const { openWelcome, startTour } = useTour();
  return (
    <div>
      <button type="button" onClick={openWelcome}>
        Open Welcome
      </button>
      <button type="button" onClick={startTour}>
        Start Tour
      </button>
      <div data-tour="landing-hero">Hero</div>
      <div data-tour="landing-touchstone">Touchstone</div>
      <div data-tour="landing-workflow">Workflow</div>
      <div data-tour="landing-login">Login</div>
    </div>
  );
}

function renderTour() {
  const qc = new QueryClient();
  return render(
    <QueryClientProvider client={qc}>
      <LanguageProvider>
        <SessionProvider>
          <TourProvider>
            <Harness />
          </TourProvider>
        </SessionProvider>
      </LanguageProvider>
    </QueryClientProvider>,
  );
}

describe("Guided Tour", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    cleanup();
  });

  it("opens the welcome modal, starts the tour, navigates steps, and persists completion", () => {
    renderTour();

    fireEvent.click(screen.getByText("Open Welcome"));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByText("Welcome to SonaSetu")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Take a Guided Tour/i }));
    expect(screen.getByText("Step 1 of 4")).toBeInTheDocument();
    expect(screen.getByText("Dual-Signed Gold Ledger")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^Next$/i }));
    expect(screen.getByText("Step 2 of 4")).toBeInTheDocument();
    expect(screen.getByText("The Touchstone (Do-Kaanta)")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^Back$/i }));
    expect(screen.getByText("Step 1 of 4")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^Next$/i }));
    fireEvent.click(screen.getByRole("button", { name: /^Next$/i }));
    fireEvent.click(screen.getByRole("button", { name: /^Next$/i }));
    expect(screen.getByText("Step 4 of 4")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^Finish$/i }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(window.localStorage.getItem("sonasetu_tour_landing_v1")).toBe("done");
  });

  it("persists dismissal when skipped", () => {
    renderTour();

    fireEvent.click(screen.getByText("Start Tour"));
    expect(screen.getByText("Step 1 of 4")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Skip tour/i }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(window.localStorage.getItem("sonasetu_tour_landing_v1")).toBe("done");
  });
});
