"""
SonaSetu Ledger Service - FastAPI Application

Main entry point for the ledger service. Implements append-only gold settlement
ledger with dual-signature attestation and append-only entries.

Person A owns: services/ledger/ (except app/analytics, app/documents routers owned by D)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import sys
import os
from pathlib import Path

# Fix imports for finegold package
# Add packages/ directory to path so finegold can be imported
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "packages"))

# Add app to path so we can import routers
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "app"))

from app.routers import settlements, auth, task5_endpoints, captures

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="SonaSetu Ledger Service",
    description="Gold ledger with dual-signature attestation for job-work settlements",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(settlements.router)
app.include_router(task5_endpoints.router)
app.include_router(captures.router)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return JSONResponse({"status": "healthy", "service": "ledger"})


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "SonaSetu Ledger",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
