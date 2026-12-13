# CI/CD guide (owner: D)

The pipeline is described in [`infra/README.md`](../infra/README.md#ci-githubworkflowsciyml), and deployment in
[`infra/DEPLOY.md`](../infra/DEPLOY.md). In short:

- **CI** (`workflows/ci.yml`) runs on every push and pull request. The jobs:
  - secret scan,
  - Python lint,
  - ledger, finegold, analytics, documents and seed tests,
  - agents tests,
  - strict schema load in Postgres,
  - web typecheck, lint, unit tests, build and Playwright smoke,
  - OpenAPI lint,
  - compose build and start.
- **Deploys** happen on Render (ledger, agents) once CI passes on `main`, and on Vercel (web) on every push to
  `main`. **`cd.yml`** then checks that the deployed services answer.
- **Manual:** `db.yml` sets up the Supabase database. **Scheduled:** `anchor.yml` runs the daily hash anchor.
- **Workflow changes** are checked by `validate-workflows.yml` (actionlint and yamllint).

Before you push: run your own tests, never commit `.env` files or keys, and keep each change inside your own folders.
