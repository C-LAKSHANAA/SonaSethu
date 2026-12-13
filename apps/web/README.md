# apps/web — SonaSetu frontend (owner: C)

Next.js 14 (App Router) + TypeScript + Tailwind. Mobile-first, works at 360 px.

## Run

```bash
cd apps/web
npm ci
cp .env.example .env.local   # leave NEXT_PUBLIC_API_BASE empty to use built-in fixtures
npm run dev                  # http://localhost:3000
```

Before you open a PR, run:

```bash
npm test          # vitest: units, parsing, permissions, components
npm run typecheck
npm run lint
npm run build
```

## Data source

| `NEXT_PUBLIC_API_BASE` | Behaviour |
|---|---|
| empty | Built-in fixtures (`src/lib/api/fixtures.ts`). Code `123456`; phones `9000000001` owner, `…02` counter, `…03` karigar, `…04` helper, `…05` refiner. `/preview` shows the components with J-1042 numbers. |
| `http://localhost:4010` | Prism mock from `contracts/openapi.yaml` (once A's contract PR lands) |
| ledger URL | Real ledger service |

## Rules this app follows

- Weights, purity, percentages and money arrive as integers (`_mg`, `_ppt`, `_bp`, `_paise`). They are displayed with `src/lib/format/units.ts`, which places the decimal point with string operations and does no float division. The frontend never computes fine gold or settlement figures.
- `src/lib/api/types.ts` holds **provisional** types typed by hand from plan section 3. Replace them with the `openapi-typescript` output once `contracts/openapi.yaml` exists.
- JWT claims are read only to choose menus. The ledger service enforces access. Agent tokens are refused by the UI.
- The token lives in `sessionStorage` (assumption, pending A).
- `SignatureButton` always shows the full summary of what is signed and only calls `onSign` after an explicit confirm.
- Hindi and Kannada strings in `src/lib/i18n/dictionaries.ts` are drafts and need native-speaker review (D).
