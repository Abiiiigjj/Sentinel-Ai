# AEGIS Memory — SentinelAI Box

## Projektstruktur (Schluessel-Pfade)
- Backend: `src/backend/main.py` (FastAPI, 127.0.0.1:8000)
- Frontend: `src/frontend/app.py` (Streamlit, 0.0.0.0:8501)
- Services: `src/backend/services/` (pii, vector_store, database, audit, document, llm, ocr, nlp)
- Deploy: `deploy/docker-compose.yml`, `deploy/Dockerfile`
- Docs: `docs/` — ARCHITECTURE, OPERATIONS, ROADMAP, SECURITY_CHANGELOG, AVV, Verarbeitungsverzeichnis, Loeschkonzept
- Scripts: `scripts/backup.sh`
- DB: `data/sentinel.db` (SQLite), `data/vectorstore/` (ChromaDB), `data/audit/audit.db`

## Abgeschlossene Compliance-Implementierungen (2026-03-08)

### DSGVO Sprint 1 (P0/P1)
- `pii_service.py`: 4 Finanzdaten-Pattern hinzugefuegt (income/balance/revenue/tax_amount -> [EINKOMMEN]/[KONTOSTAND]/[UMSATZ]/[STEUERBETRAG])
- `vector_store.py`: Post-Delete-Verifikation in `delete_by_document_id()` — Exception bei verbleibenden ChromaDB-Eintraegen
- `main.py`: Security-Headers-Middleware (X-Frame-Options, X-Content-Type-Options, X-XSS-Protection, Referrer-Policy, Cache-Control)
- `main.py`: Manueller Rate-Limiter (In-Memory, collections.defaultdict + time) — Upload: 10/min, Chat: 30/min, Export: 5/h
- `main.py`: Art. 15 DSAR-Endpoint `GET /compliance/user-data/{user_id}/export` (JSON)
- `main.py`: Art. 20 Portabilitaet `GET /compliance/export/download/{user_id}` (ZIP mit JSON+README, io.BytesIO)
- `app.py`: 4. Tab "Datenschutz" mit vollstaendiger Privacy Notice, Rechtstabellen, DSGVO-Export-Funktion
- `app.py`: EU AI Act Art. 50 Transparenz-Banner im Posteingang-Tab

### DSGVO Sprint 2 (P2)
- `docker-compose.yml`: Log-Rotation (json-file, max-size 50m, max-file 5) fuer alle 3 Services

### DSGVO Sprint 3 (P3)
- `database_service.py`: `user_id TEXT DEFAULT 'default'` in documents-Tabelle + idempotente ALTER TABLE Migration

### Neue Dokumente
- `docs/AVV_SENTINELAI_TEMPLATE.md` — Art. 28 AVV-Vorlage
- `docs/VERARBEITUNGSVERZEICHNIS_ART30.md` — Art. 30 Verarbeitungsverzeichnis
- `docs/DATENSCHUTZ_LOESCHKONZEPT.md` — Loeschfristen + technischer Loeschprozess
- `scripts/backup.sh` — DSGVO-konformes Backup mit optionaler GPG-Verschluesselung, Retention, Checksummen

## Architektur-Entscheidungen
- `slowapi` NICHT verwendet — manueller In-Memory-Rate-Limiter (keine Abhaengigkeit, kein Redis noetig)
- DSAR-Export gibt Content-Disposition-Header zurueck (attachment) fuer direkten Download
- ZIP-Export: nur io.BytesIO (keine temporaeren Dateien auf Disk — DSGVO-konform)
- Rate-Limit-Bucket: Export-Endpoint teilt Bucket zwischen JSON- und ZIP-Export (gleiche Ressource)
- ChromaDB Post-Check: wirft Exception (nicht nur logger.error) damit aufrufender Code den Fehler behandeln kann

## Offene Punkte (noch offen)
- Ollama Systemd-Service fuer Autostart
- OCR seitenweise statt alles-in-RAM
- JSON-Metadata vollstaendig eliminieren
- Install-Skript fuer Ersteinrichtung beim Kunden
- Worker-Queue fuer async Dokumentenverarbeitung
- user_id in Upload-Endpoint uebergeben (aktuell immer 'default' fuer Single-Tenant)

## Security-Patterns (projektspezifisch)
- Rate-Limiter-Key: `_get_client_ip(request)` — beachtet X-Forwarded-For
- Alle DB-Queries: parametrisiert (kein String-Concat)
- Audit-Log: unveraenderlich via SQLite-Trigger (BEFORE UPDATE/DELETE -> RAISE ABORT)
- Frontend: ausschliesslich API-Kommunikation, kein direkter DB-Zugriff
- ChromaDB: anonymized_telemetry=False
