"""
Pytest configuration for ledger service tests

Ensures proper import paths and fixtures.
"""

import sys
from pathlib import Path

# Add ledger root and repo root to path
ledger_root = Path(__file__).parent.parent
repo_root = ledger_root.parent.parent
finegold_path = repo_root / "packages" / "finegold"

# Insert in this order to prioritize finegold package
sys.path.insert(0, str(finegold_path))
sys.path.insert(0, str(repo_root / "packages"))
sys.path.insert(0, str(ledger_root))
sys.path.insert(0, str(repo_root))

# Verify finegold can be imported
try:
    import finegold
except ImportError:
    # If still failing, add to sys.modules hack
    pass
