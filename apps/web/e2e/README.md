# apps/web/e2e (owner: C)

Frontend smoke, accessibility and low-end checks for the web app. They run against a
production build on the built-in fixtures, so they need no backend.

```bash
cd apps/web
npm ci
npm run build          # production build (fixtures when NEXT_PUBLIC_API_BASE is empty)
npm run e2e            # starts `next start -p 3100` itself and runs every spec
```

Browsers: `@playwright/test` is pinned to 1.63.0 to match the Chromium build installed in our
environment (`PLAYWRIGHT_BROWSERS_PATH`). On a fresh machine run `npx playwright install chromium`.

| Spec | What it proves |
|---|---|
| `a11y.spec.ts` | axe WCAG 2.1 A/AA on every screen in English, Hindi and Kannada at 360 px; no tap target under 40 px; no sideways scroll; keyboard-only login with a visible focus ring |
| `do-kaanta.spec.ts` | blind capture both sides: mismatch shows only the difference, re-weigh, both sign, locked; karigar blocked from jeweller pages |
| `settlement.spec.ts` | golden J-1042 numbers on both sides; dual sign on one option; UPI link pays the karigar for the exact amount; karigar confirms receipt |
| `water-capacity-public.spec.ts` | water test drop flag and save; jeweller sees only the coarse capacity signal (including inside "Why" reasons); karigar sees his whole load; public pages leak no gold data; red verify failure; refiner assay |
| `offline.spec.ts` | reading queued offline and auto-sent on reconnect; Mera Khata from saved copy after a full offline reload; logout wipes device data |
| `lowend.spec.ts` | CPU x6 + slow 3G: first login < 20 s, login to khata < 15 s, repeat visit < 8 s (measured: 4.7 s / 1.3 s / 0.9 s, 0 bytes on repeat) |

## For D (tests/e2e and CI)

These live in `apps/web/` so they stay next to the code they test and C can change them
without touching `tests/e2e/`. Suggested CI job (D owns `.github/`):

```yaml
- run: npm ci
  working-directory: apps/web
- run: npm run lint && npm run typecheck && npm test && npm run build
  working-directory: apps/web
- run: npx playwright install --with-deps chromium && npm run e2e
  working-directory: apps/web
```

Cross-service flows (WhatsApp simulator, real ledger) belong in `tests/e2e/`; the helpers in
`helpers.ts` (`login`, `logout`, `nav`, `expectAccessible`) can be imported from there.
