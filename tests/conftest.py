"""Shared pytest fixtures for GrowthPilot AI automated tests."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.main import app
from backend.services.llm_service import set_demo_mode


@pytest.fixture(scope="session")
def client():
    # Ensure deterministic fast fallback mode during test suite execution
    set_demo_mode(True)
    with TestClient(app) as c:
        yield c
