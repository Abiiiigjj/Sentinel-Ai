# SentinelAI Box

## Produkt
Lokale, DSGVO-konforme KI-Dokumentenverarbeitung für Steuerbüros.
Erster Kunde: Steuerberater in Kassel — kein IT-Wissen, erwartet Plug & Play.
Hardware: Beelink SER7, 16 GB RAM, Ryzen 7, keine GPU.

Geschäftsmodell: 350–500 € Einrichtung (einmalig) + 60–90 €/Monat Support.
Zielkunde: Handwerksmeister, nicht technikaffin, Plug & Play.

## Stack
| Komponente     | Technologie                              |
|----------------|------------------------------------------|
| Backend        | FastAPI :8000 (nur localhost)            |
| Frontend       | Streamlit :8501 (sentinel-bridge)        |
| LLM            | Ollama + qwen2.5:7b (konfigurierbar via LLM_MODEL) |
| Embeddings     | nomic-embed-text via Ollama              |
| Vektoren       | ChromaDB                                 |
| Datenbank      | SQLite + Trigger-Audit-Log (immutable)   |
| PII            | spaCy de_core_news_lg                    |
| OCR            | Tesseract 5.5 (deu+eng, seitenweise)    |
| Container      | Docker Compose v2, 3 Container + Ollama  |
| Website        | React 19 + TypeScript + Vite 6           |

## RAM-Budget — harte Grenze: 8 GB (Mindestziel)
```
Ollama qwen2.5:7b        ~5 GB   (konfigurierbar via LLM_MODEL)
Backend (Limit: 2 GB)    ~2 GB
Frontend (Limit: 512 MB) ~0.5 GB
Watcher + OS             ~1.5 GB
Peak-Puffer              ~1 GB   ← OCR seitenweise: max ~25 MB/Seite
```
Jede Änderung mit RAM-Implikation gegen dieses Budget prüfen.
Kunden mit 16 GB RAM können größere Modelle nutzen (z.B. mistral-nemo:12b).

## Roadmap-Status
| Phase | Name                        | Status             |
|-------|-----------------------------|--------------------|
| 1     | Fortress Mode               | ✅ Abgeschlossen   |
| 2     | Magic Inbox (Watcher)       | ✅ Abgeschlossen   |
| 3     | Real World Vision (OCR)     | ✅ Abgeschlossen   |
| 4     | Compliance Shield (DSGVO)   | ✅ Abgeschlossen   |
| 5     | Clean Slate (Deployment)    | ✅ Abgeschlossen   |

## Aktueller Sprint: S-Next
### Offen
- [ ] At-Rest-Verschlüsselung `/data` (LUKS oder SQLCipher) — DSGVO Art. 32
- [ ] EU AI Act Art. 11 — technische Dokumentation
- [x] Aufbewahrungsfristen — automatische Löschung per Background-Worker + manueller Trigger (HGB §257 / AO §147)
- [x] Stress-Test: 50 Dokumente, RAM-Peak gemessen (2026-04-07)
- [ ] Benutzerhandbuch (max. 15 Seiten, Screenshots)
- [x] Health-Dashboard in Streamlit (Tab "System": RAM, Disk, Queue, Ollama, Retention)
- [ ] Kontaktformular auf Website (statt mailto)

### Abgeschlossen
- [x] DSGVO Art. 15 — `GET /compliance/user-data/{user_id}/export`
- [x] DSGVO Art. 20 — `GET /compliance/export/download/{user_id}` (ZIP)
- [x] DSGVO Art. 17 — `DELETE /compliance/user-data/{user_id}`
- [x] Aufbewahrungsfristen-Reporting — `GET /compliance/retention-overdue`
- [x] Backup-Cron täglich 02:00 (GPG AES-256, 30-Tage-Rotation)
- [x] Install-Skript (`scripts/install.sh`) — Docker, Ollama, Modell, .env
- [x] SEO — meta/OG-Tags, robots.txt, sitemap.xml
- [x] LLM-Modell konfigurierbar via `LLM_MODEL` env (Default: qwen2.5:7b)
- [x] Windows-Support: docker-compose.windows.yml, start/stop/backup.bat
- [x] USB-Stick Offline-Installer (prepare_usb.sh)

## Sicherheitsregeln
```
IMMER:
  Parametrisierte Queries
  Input-Validierung an jeder Systemgrenze
  Secrets über .env
  Rate-Limiting auf allen Endpoints
  Logging ohne PII

NIEMALS:
  Dokumente außerhalb des lokalen Systems
  Stack-Traces an den Streamlit-User
  Frontend mit direktem DB-Zugriff
  Ollama-Port ohne localhost-Binding
  eval() / exec() mit User-Input
```

## DSGVO-Sensitivität
Alle Daten sind berufsrechtlich geschützt (§57 StBerG).
PII in Logs ist verboten. Kein externer Netzwerkausgang im Betrieb.
Änderungen an Lösch- oder Audit-Logik immer explizit freigeben lassen.

## Sub-Agent
`.claude/agents/aegis-sentinelai.md` für Security-Reviews und Architektur-Checks.
