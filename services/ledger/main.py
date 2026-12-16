"""
SonaSetu ledger service.

Run locally:   cd services/ledger && DEMO_LOGIN_CODE=123456 python main.py
Production:    APP_ENV=production DATABASE_URL=postgresql://... JWT_SECRET=... CORS_ORIGINS=https://your.site \
               SMS_PROVIDER=msg91 uvicorn main:app --host 0.0.0.0 --port $PORT
"""

import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent.parent / "packages"))

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from app import errors  # noqa: E402
from app.config import settings  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.routes import router  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


def init_db() -> None:
    from app import models  # noqa: F401  (registers tables)

    Base.metadata.create_all(engine)
    if settings.seed_demo:
        from app.seed import seed_demo

        with SessionLocal() as db:
            if seed_demo(db):
                db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="SonaSetu Ledger",
    description="Gold job-work ledger, recorded blind and signed by both sides.",
    version="2.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,  # bearer tokens, no cookies
    allow_methods=["GET", "POST"],
    allow_headers=["authorization", "content-type", "accept"],
    expose_headers=["content-disposition"],
)
errors.install(app)
app.include_router(router)


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok", "service": "ledger", "env": settings.env}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
