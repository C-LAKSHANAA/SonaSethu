import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { LanguageProvider } from "@/lib/i18n/language";

const session = { claims: { party_id: "p", role: "counter_staff" } };
vi.mock("@/lib/auth/session", () => ({ useSession: () => session }));
const { RoleBadge } = await import("./RoleBadge");
const show = () => render(<LanguageProvider><RoleBadge /></LanguageProvider>);

describe("RoleBadge (who you are logged in as, and what that lets you do)", () => {
  it("names the role and, when opened, lists what it can and cannot do", () => {
    session.claims.role = "karigar";
    show();
    fireEvent.click(screen.getByText(/Karigar/));
    expect(screen.getByRole("list", { name: /^you can$/i })).toHaveTextContent(/Sign/);
    expect(screen.getByRole("list", { name: /you cannot/i })).toHaveTextContent(/Prepare settlement drafts/);
  });
  it("an agent is shown as read-only, with sign, lock and pay under 'cannot'", () => {
    session.claims.role = "agent";
    show();
    expect(screen.getByText(/Agent · read-only/)).toBeInTheDocument();
    fireEvent.click(screen.getByText(/Agent · read-only/));
    const cannot = screen.getByRole("list", { name: /you cannot/i });
    for (const w of [/Sign/, /Lock/, /payment/i]) expect(cannot).toHaveTextContent(w);
  });
});
