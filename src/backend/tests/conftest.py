"""
Shared test fixtures for SentinelAI Backend tests.
All fixtures use temporary directories — no production data is touched.

NOTE: We import service modules directly (not via services/__init__.py)
to avoid pulling in ollama/chromadb/spaCy dependencies that may not be
installed in a test-only environment.
"""
import os
import sys
from pathlib import Path

import pytest

# Ensure backend root is on sys.path
_backend_root = Path(__file__).resolve().parent.parent
if str(_backend_root) not in sys.path:
    sys.path.insert(0, str(_backend_root))

# Override env before any app code imports settings
os.environ.setdefault("OLLAMA_HOST", "http://localhost:11434")
os.environ.setdefault("DATA_DIR", "/tmp/sentinelai-test-data")

# Direct imports — bypass services/__init__.py to avoid heavy dependencies.
# We use importlib.util to load individual modules without triggering the
# package __init__.py (which imports ollama, chromadb, spacy, etc.).
import importlib.util as _ilu

def _load_module(name: str, filepath: str):
    spec = _ilu.spec_from_file_location(name, filepath)
    mod = _ilu.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_services_dir = _backend_root / "services"
_db_mod = _load_module("_test_database_service", str(_services_dir / "database_service.py"))
_audit_mod = _load_module("_test_audit_service", str(_services_dir / "audit_service.py"))
_pii_mod = _load_module("_test_pii_service", str(_services_dir / "pii_service.py"))

DatabaseService = _db_mod.DatabaseService
AuditService = _audit_mod.AuditService
PIIService = _pii_mod.PIIService


@pytest.fixture()
def tmp_dir(tmp_path: Path) -> Path:
    """Provide a clean temporary directory for each test."""
    return tmp_path


@pytest.fixture()
def db_service(tmp_dir: Path) -> DatabaseService:
    """Fresh DatabaseService with an in-memory-like temp DB."""
    db_path = str(tmp_dir / "test.db")
    return DatabaseService(db_path=db_path)


@pytest.fixture()
def audit_service(tmp_dir: Path) -> AuditService:
    """Fresh AuditService with a temp directory."""
    return AuditService(data_dir=str(tmp_dir))


@pytest.fixture()
def pii_service() -> PIIService:
    """PIIService instance (regex-only if spaCy model not installed)."""
    return PIIService()
