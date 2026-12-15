"""Generate an AGENT_TOKEN for the agents service to authenticate with the ledger."""
import jwt
import os
from datetime import datetime, timedelta
from uuid import UUID

# Configuration - must match what you set in Render
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-secret-key-change-in-prod")
ALGORITHM = "HS256"

# Agent party details (from auth.py mock database)
AGENT_PARTY_ID = "550e8400-e29b-41d4-a716-446655440002"
AGENT_ROLE = "agent"

# Token expiry (24 hours by default, or longer for deployment)
TOKEN_EXPIRY_HOURS = 24 * 365  # 1 year for deployment

def generate_agent_token(jwt_secret: str = None, expiry_hours: int = TOKEN_EXPIRY_HOURS) -> str:
    """Generate a JWT token for the agent service."""
    secret = jwt_secret or JWT_SECRET
    
    payload = {
        "party_id": AGENT_PARTY_ID,
        "role": AGENT_ROLE,
        "exp": datetime.utcnow() + timedelta(hours=expiry_hours),
    }
    
    token = jwt.encode(payload, secret, algorithm=ALGORITHM)
    return token


if __name__ == "__main__":
    print("=" * 70)
    print("SonaSetu AGENT_TOKEN Generator")
    print("=" * 70)
    print()
    
    # Option 1: Use environment variable
    if "JWT_SECRET" in os.environ:
        print("✓ Using JWT_SECRET from environment variable")
        secret = os.environ["JWT_SECRET"]
    else:
        print("⚠ JWT_SECRET not found in environment!")
        print("Please enter your JWT_SECRET (from Render environment variables):")
        secret = input("JWT_SECRET: ").strip()
        
        if not secret:
            print("❌ JWT_SECRET is required!")
            exit(1)
    
    print()
    print("Generating token with:")
    print(f"  Party ID: {AGENT_PARTY_ID}")
    print(f"  Role: {AGENT_ROLE}")
    print(f"  Expiry: {TOKEN_EXPIRY_HOURS} hours ({TOKEN_EXPIRY_HOURS // 24} days)")
    print()
    
    token = generate_agent_token(jwt_secret=secret)
    
    print("=" * 70)
    print("AGENT_TOKEN (copy this to Render):")
    print("=" * 70)
    print(token)
    print("=" * 70)
    print()
    print("Steps to add to Render:")
    print("1. Go to Render dashboard → SonaSethu_Agent service")
    print("2. Click 'Environment' tab")
    print("3. Click '+ New' or 'Add Environment Variable'")
    print("4. Key: AGENT_TOKEN")
    print("5. Value: (paste the token above)")
    print("6. Click 'Save Changes'")
    print("7. Service will auto-redeploy")
    print()
