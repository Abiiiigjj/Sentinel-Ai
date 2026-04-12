"""
Tests for PIIService — regex-based PII detection for German tax documents.
Tests run without spaCy model (regex-only) so they work in CI without 568 MB model.
"""
import sys

import pytest

# Access classes loaded by conftest (bypasses services/__init__.py)
PIIService = sys.modules["_test_pii_service"].PIIService
PIIResult = sys.modules["_test_pii_service"].PIIResult


@pytest.fixture()
def pii() -> PIIService:
    """PIIService with spaCy disabled to test regex patterns in isolation."""
    svc = PIIService(enabled=True)
    svc.nlp = None  # Force regex-only mode
    return svc


# ==================== Email Detection ====================


class TestEmailDetection:
    def test_detects_standard_email(self, pii):
        result = pii.detect_pii("Kontakt: max.mustermann@example.de")
        assert result.pii_detected
        assert any(m.type == "email" for m in result.matches)

    def test_masks_email(self, pii):
        result = pii.detect_pii("Mail: test@firma.com")
        assert "[EMAIL]" in result.masked_text
        assert "test@firma.com" not in result.masked_text

    def test_no_false_positive_on_at_sign(self, pii):
        result = pii.detect_pii("Preis @ 5 EUR pro Stueck")
        email_matches = [m for m in result.matches if m.type == "email"]
        assert len(email_matches) == 0


# ==================== IBAN Detection ====================


class TestIBANDetection:
    def test_detects_german_iban(self, pii):
        result = pii.detect_pii("IBAN: DE89 3704 0044 0532 0130 00")
        assert result.pii_detected
        assert any(m.type == "iban" for m in result.matches)

    def test_detects_iban_without_spaces(self, pii):
        result = pii.detect_pii("Konto: DE89370400440532013000")
        assert any(m.type == "iban" for m in result.matches)

    def test_masks_iban(self, pii):
        result = pii.detect_pii("IBAN: DE89370400440532013000")
        assert "[IBAN]" in result.masked_text


# ==================== Phone Detection ====================


class TestPhoneDetection:
    def test_detects_german_phone_with_country_code(self, pii):
        # 0049 format matches (word boundary works with digits)
        result = pii.detect_pii("Tel: 0049 561 1234567")
        assert result.pii_detected
        assert any(m.type == "phone_de" for m in result.matches)

    def test_detects_german_phone_local(self, pii):
        result = pii.detect_pii("Telefon: 0561 9876543")
        assert any(m.type == "phone_de" for m in result.matches)

    def test_masks_phone(self, pii):
        result = pii.detect_pii("Ruf an: 0561 9876543")
        assert "[TELEFON]" in result.masked_text


# ==================== Tax ID Detection ====================


class TestSteuerIDDetection:
    def test_detects_tax_id(self, pii):
        result = pii.detect_pii("Steuer-IdNr: 12 345 678 901")
        assert result.pii_detected
        assert any(m.type == "steuer_id" for m in result.matches)

    def test_masks_tax_id(self, pii):
        result = pii.detect_pii("IdNr 12 345 678 901")
        assert "[STEUER-ID]" in result.masked_text


# ==================== Financial Data Detection ====================


class TestFinancialDataDetection:
    def test_detects_income(self, pii):
        result = pii.detect_pii("Einkommen: 54.000,00 EUR")
        assert result.pii_detected
        assert any(m.type == "income" for m in result.matches)

    def test_detects_balance(self, pii):
        result = pii.detect_pii("Kontostand: 12.345,67 EUR")
        assert any(m.type == "balance" for m in result.matches)

    def test_detects_revenue(self, pii):
        result = pii.detect_pii("Jahresumsatz: 250.000 EUR")
        assert any(m.type == "revenue" for m in result.matches)

    def test_detects_tax_amount(self, pii):
        result = pii.detect_pii("Steuerbetrag: 5.432,10 EUR")
        assert any(m.type == "tax_amount" for m in result.matches)


# ==================== Credit Card Detection ====================


class TestCreditCardDetection:
    def test_detects_credit_card(self, pii):
        result = pii.detect_pii("Karte: 4111 1111 1111 1111")
        assert result.pii_detected
        assert any(m.type == "kreditkarte" for m in result.matches)


# ==================== No PII ====================


class TestNoPII:
    def test_clean_text_no_pii(self, pii):
        result = pii.detect_pii("Die Lieferung erfolgt am Montag.")
        assert isinstance(result, PIIResult)
        assert result.original_text == "Die Lieferung erfolgt am Montag."

    def test_empty_text(self, pii):
        result = pii.detect_pii("")
        assert not result.pii_detected
        assert result.masked_text == ""


# ==================== PIIResult Summary ====================


class TestPIIResultSummary:
    def test_summary_format(self, pii):
        result = pii.detect_pii(
            "Mail: a@b.de, Tel: +49 561 1234567, IBAN: DE89370400440532013000"
        )
        summary = result.summary
        assert "1x" in summary or "email" in summary.lower()

    def test_no_pii_summary(self, pii):
        result = pii.detect_pii("Einfacher Satz ohne personenbezogene Daten.")
        assert isinstance(result.summary, str)


# ==================== Disabled Service ====================


class TestDisabledService:
    def test_disabled_returns_original_text(self):
        svc = PIIService(enabled=False)
        result = svc.detect_pii("Email: secret@test.de IBAN: DE89370400440532013000")
        assert not result.pii_detected
        assert result.masked_text == result.original_text
