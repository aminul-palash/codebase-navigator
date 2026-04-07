"""
Pytest configuration and shared fixtures
"""

import sys
import os

# Add parent directory to path so navigator module can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
