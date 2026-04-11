# SentinelAI Box — Technische Architektur

*Stand: April 2026*

---

## System-Übersicht

```
┌─────────────────────────────────────────────────────────────┐
│                        HOST MACHINE                          │
│                                                              │
│  Browser → http://localhost:8501                             │
│                  │                                           │
│  ┌───────────────▼──────────────────────────────────────┐   │
│  │  sentinelai-frontend  (Docker, network_mode: host)   │   │
│  │  Streamlit :8501                                     │   │
│  │  RAM-Limit: 512 MB                                   │   │
│  └───────────────┬──────────────────────────────────────┘   │
│                  │ REST API http://127.0.0.1:8000             │
│  ┌───────────────▼──────────────────────────────────────┐   │
│  │  sentinelai-backend   (Docker, network_mode: host)   │   │
│  │  FastAPI :8000 (nur localhost, nicht im Netzwerk)    │   │
│  │  RAM-Limit: 2 GB                                     │   │
│  │                                                      │   │
│  │  Services: PII · OCR · LLM · VectorStore · Audit    │   │
│  │  Datenbank: SQLite (data/sentinel.db)                │   │
│  └───────────────┬──────────────────────────────────────┘   │
│                  │ http://127.0.0.1:11434                    │
│  ┌───────────────▼──────────────────────────────────────┐   │
│  │  Ollama  (Host-Prozess, kein Container)              │   │
│  │  qwen2.5:7b  (Default, ~5 GB RAM, konfigurierbar)   │   │
│  │  nomic-embed-text  (Embeddings, 274 MB)              │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  sentinelai-watcher  (Docker, network_mode: host)    │  │
│  │  Watchdog auf /app/data/inbox                        │  │
│  │  RAM-Limit: 256 MB                                   │  │
│  │  Start: erst nach Backend-Healthcheck                │  │
│  └───────────────────────────────────────────────────────┘  │
│                                                              │
│  📁 data/           📁 logs/                                │
│     sentinel.db        app.log                              │
│     vectorstore/        backup.log                          │
│     inbox/                                                   │
│     processed/                                               │
│     error/                                                   │
└─────────────────────────────────────────────────────────────┘
```

---

## RAM-Budget (Mindestziel: 8 GB)

```
Ollama qwen2.5:7b        ~5.0 GB   Default (konfigurierbar via LLM_MODEL)
Backend (Limit: 2 GB)    ~2.0 GB
Frontend (Limit: 512 MB) ~0.5 GB
Watcher (Limit: 256 MB)  ~0.3 GB
OS + Puffer              ~0.2 GB   OCR: max ~25 MB/Seite (seitenweise)
```

Kunden mit 16 GB RAM können größere Modelle nutzen (z.B. `LLM_MODEL=mistral-nemo:12b`).

**Stress-Test (2026-04-07):** 50 Dokumente sequentiell, 0 Fehler, Ø 2s/Dokument.
Backend RAM-Delta: +4 MB über alle 50 Dokumente — kein Memory Leak nachweisbar.
Peak Backend: 1.032 GiB / 2 GiB Limit (51.6%).

---

## Backend-Services

| Service | Datei | Funktion |
|---|---|---|
| `DocumentService` | `services/document_service.py` | Upload-Pipeline, OCR-Fallback, PII, Chunking |
| `LLMService` | `services/llm_service.py` | Ollama-Client, Chat-Stream, Embeddings |
| `PIIService` | `services/pii_service.py` | spaCy de_core_news_lg, Maskierung |
| `OCRService` | `services/ocr_service.py` | Tesseract 5.5, seitenweise, deu+eng |
| `VectorStoreService` | `services/vector_store.py` | ChromaDB, semantische Suche |
| `DatabaseService` | `services/database_service.py` | SQLite, Triggers, Audit-Immutabilität |
| `AuditService` | `services/audit_service.py` | Append-only DSGVO-Protokoll |
| `NLPAnalysisService` | `services/nlp_analysis_service.py` | Textanalyse, Klassifikation |

---

## Datenfluss — Dokument-Upload

```
POST /documents/upload
        │
        ▼ (sofort)
   202 Accepted + job_id        ← Queue-basiert, kein Blockieren
        │
        ▼ (Worker, sequentiell)
   Magic-Byte-Validierung       ← Dateiformat prüfen
        │
        ▼
   Text-Extraktion
   ├── PDF mit Text → pypdf
   ├── PDF gescannt → pdf2image → Tesseract OCR (seitenweise)
   ├── Bild (PNG/JPG) → Tesseract OCR
   └── DOCX → python-docx
        │
        ▼
   PII-Erkennung (spaCy)
   ├── Entitäten: PER, LOC, ORG
   └── Muster: IBAN, Telefon, PLZ, E-Mail, Steuer-ID
        │
        ▼
   Text-Maskierung + Chunking
        │
        ▼
   Embeddings (nomic-embed-text via Ollama)
        │
        ▼
   ChromaDB (Vektordatenbank)   ← durchsuchbar
        │
        ▼
   SQLite (Metadaten)           ← Audit-Log-Trigger aktiv
        │
        ▼
   GET /documents/jobs/{id}     ← Polling: queued → processing → done/error
```

---

## API-Endpunkte (wichtigste)

| Methode | Endpunkt | Funktion |
|---|---|---|
| GET | `/health` | System-Status, Disk, Ollama |
| POST | `/documents/upload` | Upload → 202 + job_id |
| GET | `/documents/jobs/{id}` | Job-Status polling |
| GET | `/documents/list` | Dokumente (mit Filter + Limit) |
| GET | `/documents/{id}` | Einzeldokument |
| PATCH | `/documents/{id}/status` | Status ändern |
| DELETE | `/documents/{id}` | DSGVO-Löschung |
| POST | `/api/search/quality` | Semantische Suche |
| POST | `/chat` | LLM Chat-Stream |
| GET | `/compliance/user-data/{user_id}/export` | DSGVO Art. 15 Auskunft |
| GET | `/compliance/export/download/{user_id}` | DSGVO Art. 20 ZIP-Export |
| DELETE | `/compliance/user-data/{user_id}` | DSGVO Art. 17 Löschung |
| GET | `/compliance/retention-overdue` | Aufbewahrungsfristen-Reporting |
| GET | `/documents/stats` | Statistiken Dashboard |

---

## Datenpersistenz

```
data/
├── sentinel.db          SQLite — Dokumente, Status, Audit-Log
├── vectorstore/         ChromaDB — Embeddings für Suche
│   └── chroma.sqlite3
├── inbox/               Watcher-Eingang
├── processed/           Erfolgreich verarbeitete Dokumente
└── error/               Fehlgeschlagene Uploads (mit .log)
```

**Wichtig:** `data/` ist als Docker-Volume gemountet — überlebt Container-Neustarts und Rebuilds.

---

## Sicherheitsarchitektur

| Maßnahme | Wo |
|---|---|
| Backend nur auf localhost | `uvicorn --host 127.0.0.1` |
| Passwort-Login | `APP_PASSWORD` in `.env`, Session-State |
| Magic-Byte-Validierung | `main.py` Upload-Endpoint |
| Parametrisierte SQL-Queries | `database_service.py` überall |
| Audit-Log Immutabilität | SQLite-Trigger `audit_log_no_update`, `audit_log_no_delete` |
| Rate-Limiting | In-Memory, per IP, alle Endpoints |
| Security Headers | FastAPI Middleware |
| Kein PII in Logs | Alle Logger geprüft |

---

## Technologie-Stack

| Bereich | Technologie |
|---|---|
| Backend | FastAPI + Uvicorn (Python 3.11) |
| Frontend | Streamlit (Python 3.11) |
| Watcher | Watchdog (Python 3.11) |
| LLM | Ollama + qwen2.5:7b (Default, konfigurierbar via LLM_MODEL) |
| Embeddings | nomic-embed-text via Ollama |
| Vektordatenbank | ChromaDB |
| Datenbank | SQLite 3 |
| NLP/PII | spaCy de_core_news_lg |
| OCR | Tesseract 5.5 + pytesseract + pdf2image |
| Container | Docker Compose v2 |
