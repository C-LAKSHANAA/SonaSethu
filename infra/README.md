# SonaSetu Infrastructure

Production-ready deployment configuration for SonaSetu ledger, agents, and frontend.

## Quick Start

### Local Development

```bash
cd infra
cp .env.example .env
# Edit .env with your values
docker-compose up -d
```

This will start:
- **PostgreSQL**: Ledger database (port 5432)
- **Ledger API**: FastAPI service (port 8000)
- **Agents**: Lyzr + Sarvam agents (port 8001)
- **Frontend**: Next.js web UI (port 3000)

### Verify Services

```bash
curl http://localhost:8000/health     # Ledger health
curl http://localhost:8001/health     # Agents health
open http://localhost:3000             # Frontend
```

## Architecture

```
┌─────────────────────────────────────────────────────┐
│          Frontend (Next.js)                         │
│          Port 3000                                  │
└──────────────┬──────────────┬───────────────────────┘
               │              │
        ┌──────▼──┐    ┌──────▼──┐
        │ Ledger  │    │ Agents  │
        │ FastAPI │    │ Lyzr    │
        │ 8000    │    │ 8001    │
        └────┬────┘    └────┬────┘
             │              │
             └──────┬───────┘
                    │
            ┌───────▼────────┐
            │  PostgreSQL    │
            │  Port 5432     │
            │  Append-only   │
            │  Ledger        │
            └────────────────┘
```

## Environment Variables

Required in `.env`:

- `DB_PASSWORD`: PostgreSQL password (keep secure!)
- `JWT_SECRET`: JWT signing secret (keep secure!)
- `LYZR_API_KEY`: Lyzr API credentials
- `SARVAM_API_KEY`: Sarvam speech API credentials
- `ENVIRONMENT`: development, staging, or production

## Database

PostgreSQL schema is auto-initialized on first run:
- Loaded from `contracts/schema.sql`
- Append-only ledger with triggers
- RLS policies for access control
- 19 tables for complete workflow

## Deployment

### Staging

```bash
docker-compose -f docker-compose.yml up -d --build
```

### Production

Use environment-specific configuration:
```bash
docker-compose -f docker-compose.prod.yml up -d --build
```

See `docker-compose.prod.yml` for production overrides (resource limits, health checks, logging, etc.).

## Health Checks

Each service includes health check endpoints:
- Ledger: `GET /health` → 200 OK
- Agents: `GET /health` → 200 OK
- Frontend: Health check via HTTP port 3000

Docker Compose monitors and auto-restarts unhealthy services.

## Volumes

- `postgres_data`: PostgreSQL data persistence (named volume)
- `services/ledger`: Ledger code (development mount)
- `services/agents`: Agents code (development mount)
- `apps/web`: Frontend code (development mount)

## Logs

View service logs:
```bash
docker-compose logs -f ledger    # Ledger logs
docker-compose logs -f agents    # Agents logs
docker-compose logs -f postgres  # Database logs
docker-compose logs -f frontend  # Frontend logs
```

## Troubleshooting

### PostgreSQL connection refused
```bash
docker-compose logs postgres
# Wait 30-40 seconds for PostgreSQL to start
docker-compose restart ledger agents
```

### Port already in use
```bash
# Change ports in .env or docker-compose.yml
# Or kill processes:
lsof -i :5432  # PostgreSQL
lsof -i :8000  # Ledger
lsof -i :8001  # Agents
lsof -i :3000  # Frontend
```

### Schema not loaded
```bash
docker-compose logs postgres
# Check /docker-entrypoint-initdb.d/01-schema.sql mount
# Recreate database:
docker-compose down -v
docker-compose up
```

## Development

For local development without Docker:

### 1. PostgreSQL

```bash
brew install postgresql    # macOS
# Start PostgreSQL, create database
```

### 2. Ledger Service

```bash
cd services/ledger
pip install -e ../../packages/finegold
pip install -r ../../requirements.txt
uvicorn main:app --reload
```

### 3. Agents Service

```bash
cd services/agents
pip install -r ../../requirements.txt
python -m main
```

### 4. Frontend

```bash
cd apps/web
npm install
npm run dev
```

## CI/CD Integration

GitHub Actions deploys automatically on:
- Merge to `main` branch → Deploy to staging
- Create git tag → Deploy to production

See `.github/workflows/cd.yml` for details.

## Support

For issues or questions:
1. Check logs: `docker-compose logs -f`
2. Review documentation in `contracts/` and `docs/`
3. Contact Person D (deployment lead)
