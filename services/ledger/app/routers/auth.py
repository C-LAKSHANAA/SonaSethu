"""
Authentication Router for SonaSetu Ledger Service

Implements magic link + 6-digit OTP flow and JWT token generation with role-based access.

Flow:
1. POST /auth/request-code: Phone number → 6-digit OTP sent via SMS/console
2. POST /auth/verify: Phone number + OTP → JWT token with party_id and role

JWT token contains:
- party_id (UUID): Actor's party ID
- role (str): One of [jeweller_owner, counter_staff, karigar, karigar_helper, refiner, customer, agent]
- exp (int): Expiration timestamp

All endpoints (except /auth/*) must include Bearer token and are gated by role.

Person A: services/ledger/app/routers/auth.py
"""

from fastapi import APIRouter, HTTPException, status, Depends, Header
from pydantic import BaseModel, Field, validator
from typing import Optional
from uuid import UUID, uuid4
from datetime import datetime, timedelta
import jwt
import secrets
import re
import os

router = APIRouter(prefix="/auth", tags=["Auth"])

# ============================================================================
# Configuration
# ============================================================================

SECRET_KEY = os.environ.get("JWT_SECRET", "dev-secret-key-change-in-prod")  # WARNING: Change in production!
ALGORITHM = "HS256"
OTP_EXPIRY_MINUTES = 10
TOKEN_EXPIRY_HOURS = 24
OTP_LENGTH = 6

# ============================================================================
# In-Memory Store (Replace with database in production)
# ============================================================================

# OTP store: {phone_number: {otp, issued_at, party_id}}
otp_store = {}

# Mock party database: {phone_number: {party_id, role, name}}
parties_db = {
    "+919876543210": {
        "party_id": "550e8400-e29b-41d4-a716-446655440000",
        "role": "jeweller_owner",
        "name": "Jeweller A",
    },
    "+919876543211": {
        "party_id": "550e8400-e29b-41d4-a716-446655440001",
        "role": "karigar",
        "name": "Karigar B",
    },
    "+919876543212": {
        "party_id": "550e8400-e29b-41d4-a716-446655440002",
        "role": "agent",
        "name": "Agent Service",
    },
}

# ============================================================================
# Models
# ============================================================================


class RequestCodeRequest(BaseModel):
    """Request to send OTP to phone."""

    phone_number: str = Field(
        ..., description="Phone number in E.164 format (e.g., +919876543210)"
    )

    @validator("phone_number")
    def validate_phone(cls, v):
        """Validate E.164 format."""
        if not re.match(r"^\+\d{1,15}$", v):
            raise ValueError("Phone number must be in E.164 format (e.g., +919876543210)")
        return v


class RequestCodeResponse(BaseModel):
    """Response after OTP is sent."""

    status: str = Field(..., description="Always 'code_sent'")
    message: str = Field(..., description="Human-readable message")


class VerifyCodeRequest(BaseModel):
    """Request to verify OTP and get JWT."""

    phone_number: str = Field(..., description="Phone number in E.164 format")
    code: str = Field(..., description="6-digit OTP")

    @validator("code")
    def validate_code(cls, v):
        """Validate 6-digit code."""
        if not re.match(r"^\d{6}$", v):
            raise ValueError("Code must be 6 digits")
        return v


class VerifyCodeResponse(BaseModel):
    """Response after successful verification."""

    token: str = Field(..., description="JWT bearer token")
    party_id: UUID = Field(..., description="Actor's party ID")
    role: str = Field(
        ...,
        description="Role of the actor",
        enum=["jeweller_owner", "counter_staff", "karigar", "karigar_helper", "refiner", "customer", "agent"],
    )


class TokenPayload(BaseModel):
    """JWT token claims."""

    party_id: UUID
    role: str
    exp: int


# ============================================================================
# JWT Helpers
# ============================================================================


def create_jwt_token(party_id: UUID, role: str) -> str:
    """Create JWT token with party_id and role."""
    payload = {
        "party_id": str(party_id),
        "role": role,
        "exp": datetime.utcnow() + timedelta(hours=TOKEN_EXPIRY_HOURS),
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return token


def verify_jwt_token(token: str) -> TokenPayload:
    """Verify and decode JWT token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return TokenPayload(
            party_id=UUID(payload["party_id"]),
            role=payload["role"],
            exp=payload["exp"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )


# ============================================================================
# Dependency for route protection
# ============================================================================


async def get_current_user(authorization: Optional[str] = Header(None)) -> TokenPayload:
    """
    Extract and verify JWT from Authorization header.

    Expected format: "Bearer <token>"

    Usage in route:
        @router.get("/protected")
        async def protected_route(user: TokenPayload = Depends(get_current_user)):
            ...
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header",
        )

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization header format. Use: Bearer <token>",
        )

    token = parts[1]
    return verify_jwt_token(token)


# ============================================================================
# Endpoints
# ============================================================================


@router.post("/request-code", response_model=RequestCodeResponse)
async def request_code(request: RequestCodeRequest) -> RequestCodeResponse:
    """
    Request OTP to be sent to phone number.

    Implements /auth/request-code POST endpoint from OpenAPI spec.

    Flow:
    1. Validate phone number format
    2. Generate 6-digit OTP
    3. Store OTP with 10-minute expiry
    4. Send OTP via SMS (or log in development)
    5. Return success message

    Args:
        request: Phone number in E.164 format

    Returns:
        RequestCodeResponse with status 'code_sent'

    Raises:
        HTTPException 400: Invalid phone number format
    """
    phone_number = request.phone_number

    # Check if party exists
    if phone_number not in parties_db:
        # In production, create new party with this phone
        # For now, return error
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Phone number not registered. Please contact administrator.",
        )

    # Generate OTP
    otp = "".join([str(secrets.randbelow(10)) for _ in range(OTP_LENGTH)])

    # Store OTP
    otp_store[phone_number] = {
        "otp": otp,
        "issued_at": datetime.utcnow(),
        "party_id": parties_db[phone_number]["party_id"],
    }

    # In development, log the OTP; in production, send via SMS
    print(f"[DEV] OTP for {phone_number}: {otp}")

    return RequestCodeResponse(
        status="code_sent",
        message=f"OTP sent to {phone_number}. Valid for {OTP_EXPIRY_MINUTES} minutes.",
    )


@router.post("/verify", response_model=VerifyCodeResponse, status_code=200)
async def verify_code(request: VerifyCodeRequest) -> VerifyCodeResponse:
    """
    Verify OTP and issue JWT token.

    Implements /auth/verify POST endpoint from OpenAPI spec.

    Flow:
    1. Validate phone number and OTP exist and not expired
    2. Retrieve party_id and role from parties table
    3. Create JWT token with party_id and role
    4. Return token and party info

    Args:
        request: Phone number and 6-digit OTP

    Returns:
        VerifyCodeResponse with JWT token, party_id, and role

    Raises:
        HTTPException 401: Invalid or expired OTP
        HTTPException 404: Phone number not found
    """
    phone_number = request.phone_number
    code = request.code

    # Check if OTP exists
    if phone_number not in otp_store:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No OTP found for this phone number. Request a new one.",
        )

    otp_data = otp_store[phone_number]

    # Check if OTP matches
    if otp_data["otp"] != code:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid OTP",
        )

    # Check if OTP is expired
    issued_at = otp_data["issued_at"]
    if datetime.utcnow() - issued_at > timedelta(minutes=OTP_EXPIRY_MINUTES):
        del otp_store[phone_number]
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="OTP expired. Request a new one.",
        )

    # Retrieve party info
    party_info = parties_db[phone_number]
    party_id = UUID(party_info["party_id"])
    role = party_info["role"]

    # Create JWT token
    token = create_jwt_token(party_id, role)

    # Clean up OTP
    del otp_store[phone_number]

    return VerifyCodeResponse(
        token=token,
        party_id=party_id,
        role=role,
    )
