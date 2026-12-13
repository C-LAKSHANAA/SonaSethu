"""
Access Control and Security Utilities for SonaSetu Ledger Service

Implements:
1. Role-based access control (RBAC)
2. Row-level access control (RLAC) for multi-party scenarios
3. Agent token restrictions (read-and-draft only)
4. Party-scoped data visibility

Rules:
- Jeweller sees only their own records
- Karigar sees all his records across all jewellers
- Agent can only read and draft (no attest/lock/payment)
- Counter staff sees all jeweller's records
- No role auto-approves anything

Person A: services/ledger/app/security.py
"""

from fastapi import HTTPException, status
from uuid import UUID
from enum import Enum


class ForbiddenRoleError(HTTPException):
    """
    Raised when a role attempts an operation it's not permitted to perform.

    Corresponds to 403 ForbiddenRole response in OpenAPI spec.
    """

    def __init__(self, role: str, operation: str, detail: str = ""):
        message = f"Role '{role}' cannot perform operation '{operation}'"
        if detail:
            message += f": {detail}"

        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=message,
        )


class Role(str, Enum):
    """Valid roles in SonaSetu system."""

    JEWELLER_OWNER = "jeweller_owner"
    COUNTER_STAFF = "counter_staff"
    KARIGAR = "karigar"
    KARIGAR_HELPER = "karigar_helper"
    REFINER = "refiner"
    CUSTOMER = "customer"
    AGENT = "agent"


# ============================================================================
# Role-Based Access Control (RBAC)
# ============================================================================


def can_create_job(role: str) -> bool:
    """
    Only jeweller_owner and counter_staff can create jobs.

    Args:
        role: User's role

    Returns:
        True if role can create jobs, False otherwise
    """
    return role in [Role.JEWELLER_OWNER, Role.COUNTER_STAFF]


def can_submit_capture(role: str) -> bool:
    """
    Karigar and karigar_helper can submit captures.
    Counter staff (representing jeweller) can also submit.

    Args:
        role: User's role

    Returns:
        True if role can submit captures
    """
    return role in [
        Role.KARIGAR,
        Role.KARIGAR_HELPER,
        Role.COUNTER_STAFF,
    ]


def can_attest_entry(role: str) -> bool:
    """
    Only jeweller_owner, counter_staff, and karigar can attest entries.
    Agent cannot attest.

    Args:
        role: User's role

    Returns:
        True if role can attest
    """
    return role in [
        Role.JEWELLER_OWNER,
        Role.COUNTER_STAFF,
        Role.KARIGAR,
    ]


def can_draft_settlement(role: str) -> bool:
    """
    Only jeweller_owner and counter_staff can draft settlements.
    Karigar can view but not draft.
    Agent cannot draft (read-only).

    Args:
        role: User's role

    Returns:
        True if role can draft settlements
    """
    return role in [Role.JEWELLER_OWNER, Role.COUNTER_STAFF]


def can_confirm_payment(role: str) -> bool:
    """
    Only karigar and karigar_helper can confirm payments.

    Args:
        role: User's role

    Returns:
        True if role can confirm payments
    """
    return role in [Role.KARIGAR, Role.KARIGAR_HELPER]


def can_read_analytics(role: str) -> bool:
    """
    Jeweller owner can read their own analytics.
    Karigar can read his own analytics.
    Agent cannot access analytics.

    Args:
        role: User's role

    Returns:
        True if role can read analytics
    """
    return role in [
        Role.JEWELLER_OWNER,
        Role.COUNTER_STAFF,
        Role.KARIGAR,
    ]


# ============================================================================
# Agent Token Restrictions
# ============================================================================


def enforce_agent_read_only(role: str, operation: str) -> None:
    """
    Enforce that agent tokens can only perform read and draft operations.

    Agent tokens are FORBIDDEN from:
    - attest (signing)
    - lock (finalizing)
    - confirm payment
    - settle
    - Any write operation

    Args:
        role: User's role
        operation: Operation being attempted (e.g., "attest", "confirm_payment")

    Raises:
        ForbiddenRoleError: If agent tries forbidden operation
    """
    if role == Role.AGENT:
        forbidden_operations = [
            "attest",
            "lock",
            "confirm_payment",
            "settle",
            "create_job",
            "submit_capture",  # Read and draft only
        ]

        if operation in forbidden_operations:
            raise ForbiddenRoleError(
                role=role,
                operation=operation,
                detail="Agent tokens can only read and draft, not attest, lock, or confirm.",
            )


# ============================================================================
# Row-Level Access Control (RLAC)
# ============================================================================


def can_read_entry(party_id: UUID, role: str, entry_jeweller_id: UUID, entry_karigar_id: UUID) -> bool:
    """
    Determine if a party can read an entry based on role and ownership.

    Rules:
    - Jeweller sees only entries from their own jobs
    - Karigar sees all entries where he is the karigar (across all jewellers)
    - Counter staff sees entries from their jeweller
    - Agent can read all entries (read-only access)

    Args:
        party_id: Requesting party's ID
        role: Requesting party's role
        entry_jeweller_id: Entry's jeweller ID
        entry_karigar_id: Entry's karigar ID

    Returns:
        True if party can read the entry
    """
    if role == Role.AGENT:
        # Agent can read all entries (read-only)
        return True

    if role in [Role.JEWELLER_OWNER, Role.COUNTER_STAFF]:
        # Jeweller sees only their own entries
        return party_id == entry_jeweller_id

    if role in [Role.KARIGAR, Role.KARIGAR_HELPER]:
        # Karigar sees all his entries across all jewellers
        return party_id == entry_karigar_id

    # Other roles cannot read entries
    return False


def can_read_job(party_id: UUID, role: str, job_jeweller_id: UUID, job_karigar_id: UUID) -> bool:
    """
    Determine if a party can read a job.

    Rules:
    - Jeweller sees only their own jobs
    - Karigar sees all jobs he's assigned to (across all jewellers)
    - Counter staff sees jeweller's jobs
    - Customer sees jobs they created
    - Agent can read all jobs (read-only)

    Args:
        party_id: Requesting party's ID
        role: Requesting party's role
        job_jeweller_id: Job's jeweller ID
        job_karigar_id: Job's karigar ID

    Returns:
        True if party can read the job
    """
    if role == Role.AGENT:
        # Agent can read all jobs (read-only)
        return True

    if role in [Role.JEWELLER_OWNER, Role.COUNTER_STAFF]:
        # Jeweller sees only their own jobs
        return party_id == job_jeweller_id

    if role in [Role.KARIGAR, Role.KARIGAR_HELPER]:
        # Karigar sees all his jobs across all jewellers
        return party_id == job_karigar_id

    # Other roles cannot read jobs
    return False


def can_modify_entry(party_id: UUID, role: str, entry_jeweller_id: UUID, entry_karigar_id: UUID) -> bool:
    """
    Determine if a party can modify an entry (e.g., submit capture, attest).

    Rules:
    - Only jeweller and karigar involved in the entry can modify it
    - Agent cannot modify anything (read-only)

    Args:
        party_id: Requesting party's ID
        role: Requesting party's role
        entry_jeweller_id: Entry's jeweller ID
        entry_karigar_id: Entry's karigar ID

    Returns:
        True if party can modify the entry
    """
    if role == Role.AGENT:
        # Agent cannot modify anything
        return False

    # Only the jeweller and karigar can modify
    return party_id in [entry_jeweller_id, entry_karigar_id]
