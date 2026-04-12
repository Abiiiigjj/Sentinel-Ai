"""
Tests for DatabaseService — CRUD, status validation, audit immutability, DSGVO deletion.
Uses db_service fixture from conftest.py.
"""
import sqlite3
import uuid

import pytest


def _make_doc_id() -> str:
    return str(uuid.uuid4())


# ==================== Document CRUD ====================


class TestDocumentCRUD:
    def test_add_and_get_document(self, db_service):
        doc_id = _make_doc_id()
        assert db_service.add_document(doc_id, "rechnung.pdf", file_size=1024, file_type="pdf")

        doc = db_service.get_document(doc_id)
        assert doc is not None
        assert doc["filename"] == "rechnung.pdf"
        assert doc["file_size"] == 1024
        assert doc["status"] == "Neu"

    def test_get_nonexistent_document_returns_none(self, db_service):
        assert db_service.get_document("does-not-exist") is None

    def test_add_duplicate_id_fails(self, db_service):
        doc_id = _make_doc_id()
        assert db_service.add_document(doc_id, "a.pdf")
        assert not db_service.add_document(doc_id, "b.pdf")

    def test_list_documents_default_filter(self, db_service):
        for i in range(3):
            db_service.add_document(_make_doc_id(), f"doc_{i}.pdf")

        docs = db_service.get_all_documents()
        assert len(docs) == 3

    def test_list_documents_status_filter(self, db_service):
        id1 = _make_doc_id()
        id2 = _make_doc_id()
        db_service.add_document(id1, "a.pdf")
        db_service.add_document(id2, "b.pdf")
        db_service.update_document_status(id2, "Erledigt")

        neu = db_service.get_all_documents(status="Neu")
        assert len(neu) == 1
        assert neu[0]["id"] == id1

    def test_list_documents_respects_limit(self, db_service):
        for i in range(5):
            db_service.add_document(_make_doc_id(), f"doc_{i}.pdf")

        docs = db_service.get_all_documents(limit=2)
        assert len(docs) == 2

    def test_pii_fields_stored_correctly(self, db_service):
        doc_id = _make_doc_id()
        db_service.add_document(
            doc_id, "personal.pdf",
            pii_detected=True,
            pii_summary="2x E-Mail, 1x IBAN",
        )
        doc = db_service.get_document(doc_id)
        assert doc["pii_detected"] == 1  # SQLite stores bool as int
        assert doc["pii_summary"] == "2x E-Mail, 1x IBAN"


# ==================== Status Updates ====================


class TestStatusUpdates:
    def test_valid_status_transitions(self, db_service):
        doc_id = _make_doc_id()
        db_service.add_document(doc_id, "test.pdf")

        for status in ["In Prüfung", "Erledigt", "Archiviert", "Neu"]:
            assert db_service.update_document_status(doc_id, status)
            doc = db_service.get_document(doc_id)
            assert doc["status"] == status

    def test_invalid_status_rejected(self, db_service):
        doc_id = _make_doc_id()
        db_service.add_document(doc_id, "test.pdf")

        assert not db_service.update_document_status(doc_id, "Gelöscht")
        assert not db_service.update_document_status(doc_id, "")
        assert not db_service.update_document_status(doc_id, "deleted; DROP TABLE documents;--")

    def test_last_modified_updated_on_status_change(self, db_service):
        doc_id = _make_doc_id()
        db_service.add_document(doc_id, "test.pdf")
        original = db_service.get_document(doc_id)["last_modified"]

        db_service.update_document_status(doc_id, "Erledigt")
        updated = db_service.get_document(doc_id)["last_modified"]
        assert updated >= original


# ==================== Archive ====================


class TestArchive:
    def test_archive_document(self, db_service):
        doc_id = _make_doc_id()
        db_service.add_document(doc_id, "old.pdf")
        assert db_service.archive_document(doc_id)

        doc = db_service.get_document(doc_id)
        assert doc["archived"] == 1
        assert doc["status"] == "Archiviert"

    def test_archived_docs_excluded_from_default_list(self, db_service):
        id1 = _make_doc_id()
        id2 = _make_doc_id()
        db_service.add_document(id1, "active.pdf")
        db_service.add_document(id2, "old.pdf")
        db_service.archive_document(id2)

        docs = db_service.get_all_documents()
        assert len(docs) == 1
        assert docs[0]["id"] == id1


# ==================== DSGVO Deletion ====================


class TestDSGVODeletion:
    def test_delete_document_removes_from_db(self, db_service):
        doc_id = _make_doc_id()
        db_service.add_document(doc_id, "sensitive.pdf")
        assert db_service.delete_document(doc_id)
        assert db_service.get_document(doc_id) is None

    def test_complete_deletion_creates_audit_entry(self, db_service):
        doc_id = _make_doc_id()
        db_service.add_document(doc_id, "gdpr_delete.pdf")

        result = db_service.delete_document_complete(doc_id)
        assert result["deleted"] is True

        logs = db_service.get_audit_logs(document_id=doc_id)
        assert len(logs) == 1
        assert logs[0]["action"] == "gdpr_document_deletion"

    def test_complete_deletion_nonexistent_returns_not_found(self, db_service):
        result = db_service.delete_document_complete("nonexistent")
        assert result["deleted"] is False
        assert result["reason"] == "not_found"


# ==================== Audit Log Immutability ====================


class TestAuditImmutability:
    def test_audit_log_insert_works(self, db_service):
        assert db_service.add_audit_log(action="test_action", user="tester")
        logs = db_service.get_audit_logs()
        assert len(logs) >= 1
        assert logs[0]["action"] == "test_action"

    def test_audit_log_delete_blocked_by_trigger(self, db_service):
        db_service.add_audit_log(action="immutable_test")

        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            with db_service.get_connection() as conn:
                conn.execute("DELETE FROM audit_log WHERE action = 'immutable_test'")

    def test_audit_log_update_blocked_by_trigger(self, db_service):
        db_service.add_audit_log(action="original_action")

        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            with db_service.get_connection() as conn:
                conn.execute(
                    "UPDATE audit_log SET action = 'tampered' WHERE action = 'original_action'"
                )


# ==================== Statistics ====================


class TestStatistics:
    def test_statistics_empty_db(self, db_service):
        stats = db_service.get_statistics()
        assert stats["total_documents"] == 0
        assert stats["pii_documents"] == 0

    def test_statistics_counts_correctly(self, db_service):
        db_service.add_document(_make_doc_id(), "a.pdf", pii_detected=False)
        db_service.add_document(_make_doc_id(), "b.pdf", pii_detected=True)
        db_service.add_document(_make_doc_id(), "c.pdf", pii_detected=True)

        stats = db_service.get_statistics()
        assert stats["total_documents"] == 3
        assert stats["pii_documents"] == 2
        assert stats["status_counts"].get("Neu") == 3
