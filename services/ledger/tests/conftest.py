"""
Pytest configuration for ledger service tests.

Ensures imports work correctly from test directory.
"""

import sys
import os

# Add ledger service to path
ledger_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ledger_path)
