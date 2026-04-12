"""
Tests for API security: input validation, rate limiting logic, security headers.
These tests verify security-critical logic without starting the full app
(which requires Ollama + spaCy).

Requires all backend dependencies to be installed (imports main.py).
Skipped gracefully if dependencies are missing.
"""
import sys
import os
from datetime import datetime

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# main.py imports heavy dependencies — skip entire module if not available
_MAIN_AVAILABLE = False
_skip_reason = ""
try:
    from main import (
        StatusUpdateRequest,
        _check_rate_limit,
        _rate_limits,
        HealthResponse,
        SystemHealthResponse,
        JobAcceptedResponse,
    )
    from utils.config import settings
    _MAIN_AVAILABLE = True
except (ImportError, ModuleNotFoundError) as exc:
    _skip_reason = str(exc)

pytestmark = pytest.mark.skipif(
    not _MAIN_AVAILABLE,
    reason=f"Skipping API tests — missing dependency: {_skip_reason}",
)

from pydantic import ValidationError


# ==================== Status Validation ====================


class TestStatusValidation:
    """Verify that status updates only accept valid values (prevent injection)."""

    def test_valid_statuses_accepted(self):
        for status in ["Neu", "In Prüfung", "Erledigt", "Archiviert"]:
            req = StatusUpdateRequest(status=status)
            assert req.status == status

    def test_invalid_status_rejected(self):
        invalid = [
            "deleted",
            "",
            "Neu; DROP TABLE documents;--",
            "admin",
            "<script>alert(1)</script>",
            "Neu\nInjected-Header: value",
        ]
        for val in invalid:
            with pytest.raises(ValidationError):
                StatusUpdateRequest(status=val)


# ==================== Rate Limiter Logic ====================


class TestRateLimiter:
    """Test the in-memory rate limiter without running the server."""

    def test_rate_limit_allows_within_limit(self):
        _rate_limits.clear()
        for _ in range(10):
            assert _check_rate_limit("test-ip-allow", "upload")

    def test_rate_limit_blocks_over_limit(self):
        _rate_limits.clear()
        for _ in range(10):
            _check_rate_limit("test-ip-block", "upload")
        assert not _check_rate_limit("test-ip-block", "upload")

    def test_rate_limit_per_ip_isolation(self):
        _rate_limits.clear()
        for _ in range(10):
            _check_rate_limit("ip-a", "upload")
        assert _check_rate_limit("ip-b", "upload")

    def test_rate_limit_per_type_isolation(self):
        _rate_limits.clear()
        for _ in range(10):
            _check_rate_limit("ip-types", "upload")
        assert _check_rate_limit("ip-types", "chat")


# ==================== HealthResponse Model ====================


class TestHealthResponseModel:
    def test_healthy_response(self):
        resp = HealthResponse(
            status="healthy",
            ollama_connected=True,
            model_loaded=True,
            vector_store_ready=True,
            timestamp=datetime.utcnow(),
            disk_free_gb=50.0,
            disk_total_gb=100.0,
            disk_used_percent=50.0,
        )
        assert resp.status == "healthy"

    def test_degraded_response(self):
        resp = HealthResponse(
            status="degraded",
            ollama_connected=False,
            model_loaded=False,
            vector_store_ready=True,
            timestamp=datetime.utcnow(),
            disk_free_gb=10.0,
            disk_total_gb=100.0,
            disk_used_percent=90.0,
        )
        assert resp.status == "degraded"
        assert not resp.ollama_connected


# ==================== SystemHealthResponse Model ====================


class TestSystemHealthResponseModel:
    def test_system_health_model(self):
        resp = SystemHealthResponse(
            ram_total_gb=16.0,
            ram_used_gb=8.5,
            ram_available_gb=7.5,
            ram_used_percent=53.1,
            disk_free_gb=50.0,
            disk_total_gb=100.0,
            disk_used_percent=50.0,
            ollama_connected=True,
            ollama_model="qwen2.5:7b",
            queue_size=0,
            queue_processing=False,
            uptime_seconds=3600.0,
            timestamp=datetime.utcnow(),
        )
        assert resp.ollama_model == "qwen2.5:7b"
        assert resp.ram_total_gb == 16.0


# ==================== Upload Validation ====================


class TestUploadValidation:
    def test_job_accepted_response(self):
        resp = JobAcceptedResponse(
            job_id="abc-123",
            filename="test.pdf",
            status="queued",
            queue_position=1,
        )
        assert resp.status == "queued"

    def test_max_upload_size_setting(self):
        assert settings.MAX_UPLOAD_SIZE_BYTES == 50 * 1024 * 1024
