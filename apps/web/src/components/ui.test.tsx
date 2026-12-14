import { afterEach, describe, expect, it, vi } from "vitest";
import { act, fireEvent, render, screen } from "@testing-library/react";
import { LanguageProvider } from "@/lib/i18n/language";
import { ApiError, networkError } from "@/lib/api/errors";
import { ShapeError } from "@/lib/api/shape";
import { ErrorBox, Loading } from "./ui";

const wrap = (ui: React.ReactNode) => render(<LanguageProvider>{ui}</LanguageProvider>);
afterEach(() => vi.useRealTimers());

describe("Loading", () => {
  it("is announced to screen readers and adds a 'still working' note after 3 s", () => {
    vi.useFakeTimers();
    wrap(<Loading />);
    expect(screen.getByRole("status")).toHaveTextContent("Loading…");
    expect(screen.queryByText(/still working/i)).not.toBeInTheDocument();
    act(() => vi.advanceTimersByTime(3100));
    expect(screen.getByText(/still working/i)).toBeInTheDocument();
  });
});

describe("ErrorBox says what actually went wrong", () => {
  it.each([
    [networkError(new TypeError("x")), /could not reach the server/i],
    [new ApiError(403, "FORBIDDEN_ROLE", "no"), /do not have access/i],
    [new ShapeError("x", "y"), /did not understand/i],
    [new ApiError(409, "ALREADY_LOCKED", "Entry is already locked"), /Entry is already locked \(ALREADY_LOCKED\)/],
    [new Error("boom"), /something went wrong/i],
    [new ApiError(404, "NOT_ON_SERVER", "Not Found"), /not switched on yet on the server/i],
  ])("%s", (err, text) => {
    wrap(<ErrorBox error={err} />);
    expect(screen.getByRole("alert")).toHaveTextContent(text);
  });

  it("offers retry when given one", () => {
    const retry = vi.fn();
    wrap(<ErrorBox error={networkError(null)} onRetry={retry} />);
    fireEvent.click(screen.getByRole("button", { name: /try again/i }));
    expect(retry).toHaveBeenCalledOnce();
  });
});
