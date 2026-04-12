"""
Tests for AuditService — logging, immutability, filtering, DSGVO export.
Uses audit_service fixture from conftest.py.
"""
import sqlite3

import pytest


# ==================== Basic Logging ====================


class TestAuditLogging:
    @pytest.mark.asyncio
    async def test_log_creates_entry(self, audit_service):
        entry_id = await audit_service.log("user1", "document_upload", details="test.pdf")
        assert entry_id > 0

    @pytest.mark.asyncio
    async def test_log_stores_all_fields(self, audit_service):
        await audit_service.log(
            user_id="user42",
            action="chat",
            details="Query about tax law",
            ip_address="127.0.0.1",
            metadata={"session": "abc123"},
        )
        entries = await audit_service.get_entries(user_id="user42")
        assert len(entries) == 1
        entry = entries[0]
        assert entry["action"] == "chat"
        assert entry["details"] == "Query about tax law"
        assert entry["ip_address"] == "127.0.0.1"
        assert entry["metadata"] == {"session": "abc123"}

    @pytest.mark.asyncio
    async def test_log_without_optional_fields(self, audit_service):
        entry_id = await audit_service.log("system", "startup")
        assert entry_id > 0
        entries = await audit_service.get_entries(action="startup")
        assert len(entries) == 1
        assert entries[0]["details"] is None


# ==================== Immutability ====================


class TestAuditImmutability:
    @pytest.mark.asyncio
    async def test_delete_blocked(self, audit_service):
        await audit_service.log("system", "test_immutable")

        with pytest.raises((sqlite3.IntegrityError, sqlite3.OperationalError), match="immutable"):
            with audit_service._get_db() as conn:
                conn.execute("DELETE FROM audit_log WHERE action = 'test_immutable'")

    @pytest.mark.asyncio
    async def test_update_blocked(self, audit_service):
        await audit_service.log("system", "original")

        with pytest.raises((sqlite3.IntegrityError, sqlite3.OperationalError), match="immutable"):
            with audit_service._get_db() as conn:
                conn.execute("UPDATE audit_log SET action = 'tampered'")


# ==================== Filtering & Pagination ====================


class TestAuditFiltering:
    @pytest.mark.asyncio
    async def test_filter_by_user(self, audit_service):
        await audit_service.log("alice", "upload")
        await audit_service.log("bob", "chat")
        await audit_service.log("alice", "delete")

        alice_entries = await audit_service.get_entries(user_id="alice")
        assert len(alice_entries) == 2
        assert all(e["user_id"] == "alice" for e in alice_entries)

    @pytest.mark.asyncio
    async def test_filter_by_action(self, audit_service):
        await audit_service.log("system", "startup")
        await audit_service.log("user1", "chat")
        await audit_service.log("system", "startup")

        startups = await audit_service.get_entries(action="startup")
        assert len(startups) == 2

    @pytest.mark.asyncio
    async def test_pagination(self, audit_service):
        for i in range(10):
            await audit_service.log("system", f"event_{i}")

        page1 = await audit_service.get_entries(limit=3, offset=0)
        page2 = await audit_service.get_entries(limit=3, offset=3)
        assert len(page1) == 3
        assert len(page2) == 3
        assert page1[0]["id"] != page2[0]["id"]


# ==================== Statistics ====================


class TestAuditStats:
    @pytest.mark.asyncio
    async def test_stats_empty(self, audit_service):
        stats = await audit_service.get_stats()
        assert stats["total_entries"] == 0
        assert stats["last_activity"] is None

    @pytest.mark.asyncio
    async def test_stats_counts(self, audit_service):
        await audit_service.log("system", "startup")
        await audit_service.log("user1", "upload")
        await audit_service.log("user1", "upload")

        stats = await audit_service.get_stats()
        assert stats["total_entries"] == 3
        assert stats["action_breakdown"]["upload"] == 2
        assert stats["action_breakdown"]["startup"] == 1
        assert stats["last_activity"] is not None


# ==================== DSGVO Export ====================


class TestAuditExport:
    @pytest.mark.asyncio
    async def test_export_for_user(self, audit_service):
        await audit_service.log("target_user", "upload", details="doc1.pdf")
        await audit_service.log("other_user", "chat")
        await audit_service.log("target_user", "delete", details="doc1.pdf")

        export = await audit_service.export_for_user("target_user")
        assert len(export) == 2
        assert all(e["user_id"] == "target_user" for e in export)

    @pytest.mark.asyncio
    async def test_user_activity_summary(self, audit_service):
        await audit_service.log("user1", "upload")
        await audit_service.log("user1", "chat")
        await audit_service.log("user1", "chat")

        summary = await audit_service.get_user_activity_summary("user1")
        assert summary["total_actions"] == 3
        assert summary["action_breakdown"]["chat"] == 2
        assert summary["first_activity"] is not None
