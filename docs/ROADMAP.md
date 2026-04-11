# 🗺️ SentinelAI Box – Roadmap

> **Ziel:** MVP → Production-ready, 100% lokales, DSGVO-konformes KI-Dokumentensystem für KMUs

---

## Status-Übersicht

| Phase | Name | Status | Priorität |
|-------|------|--------|-----------|
| 1 | 🏰 Fortress Mode | ✅ **ABGESCHLOSSEN** | Kritisch |
| 2 | 📥 Magic Inbox | ✅ **ABGESCHLOSSEN** | Hoch |
| 3 | 👁️ Real World Vision | ✅ **ABGESCHLOSSEN** | Hoch |
| 4 | 🛡️ Compliance Shield | ✅ **ABGESCHLOSSEN** | Gesetzlich erforderlich |
| 5 | 🧹 Clean Slate | ✅ **ABGESCHLOSSEN** | Deployment |

---

## ✅ Phase 1: Fortress Mode – ABGESCHLOSSEN

**Ziel:** Docker-Netzwerk absichern, Container isolieren

### Was wurde gemacht

- `network_mode: host` entfernt → Bridge-Netzwerk `sentinel-bridge` eingeführt
- Frontend isoliert auf Bridge-Netzwerk (nur Port 8501 nach außen)
- Backend auf `network_mode: host` für Ollama-Zugriff (Hybrid-Lösung)
- Ollama konfiguriert: hört auf `0.0.0.0:11434` statt nur `127.0.0.1`
- Ollama Autostart deaktiviert (`systemctl disable ollama`)

### Geänderte Dateien

- `deploy/docker-compose.yml` – Netzwerk-Konfiguration
- `src/backend/utils/config.py` – `OLLAMA_HOST` Default
- `src/frontend/app.py` – `API_BASE` Default
- `/etc/systemd/system/ollama.service` – `OLLAMA_HOST=0.0.0.0`

### Ergebnis

```json
{"status":"healthy","ollama_connected":true,"model_loaded":true,"vector_store_ready":true}
```

### Bekannte Trade-offs

- Backend Port 8000 ist auf `localhost` erreichbar (aber NICHT im Netzwerk)
- Hybrid-Modus nötig, da Docker Bridge Gateways nicht zurück zum Host routen können

---

## ✅ Phase 2: Magic Inbox – ABGESCHLOSSEN

**Ziel:** Ordner-Watcher für automatische Dokumentverarbeitung

### Was wurde gemacht

- `src/watcher/watcher.py` — Watchdog-basierter Folder-Watcher
- Startup-Scan: verarbeitet Dateien, die während Downtime ankamen
- `response.is_success` statt `== 200` (deckt 201/202 ab)
- Watcher `depends_on: backend: condition: service_healthy` in docker-compose
- `network_mode: host`, unterstützte Formate: PDF, DOCX, TXT, XLSX, PNG, JPG

---

## ✅ Phase 3: Real World Vision – ABGESCHLOSSEN

**Ziel:** OCR für gescannte Dokumente und Bilder

### Was wurde gemacht

- `tesseract-ocr` + Sprach-Packs (`deu`, `eng`) im Dockerfile installiert
- `poppler-utils` für PDF→Bild Konvertierung installiert
- `pytesseract`, `Pillow`, `pdf2image` als Python-Dependencies hinzugefügt
- Neuer `OCRService` mit Scanned-PDF-Erkennung, Bild-OCR, Pre-Processing
- Automatischer OCR-Fallback in `DocumentService._extract_pdf()` wenn < 50 Zeichen/Seite
- Bild-Upload (.png, .jpg, .jpeg, .tiff) im Upload-Endpoint freigeschaltet
- OCR-Metadaten (`ocr_used`, `ocr_confidence`) in API-Response und Audit-Log

### Geänderte Dateien

- `deploy/Dockerfile` – Tesseract, poppler, libgl1 installiert
- `src/backend/requirements.txt` – pytesseract, Pillow, pdf2image
- `src/backend/services/ocr_service.py` – **NEU** OCR-Pipeline
- `src/backend/services/document_service.py` – OCR-Integration + Bild-Extraktion
- `src/backend/main.py` – OCR-Service Init, Bild-Upload, Response-Felder
- `src/backend/utils/config.py` – OCR-Konfiguration

### Ergebnis

```
INFO:services.ocr_service:✅ OCR Service ready – Tesseract 5.5.0, Sprachen: deu+eng
```

---

## ✅ Phase 4: Compliance Shield – ABGESCHLOSSEN

**Ziel:** DSGVO-konforme Löschung und unveränderliches Audit-Log

### Was wurde gemacht

- **Audit-Log Immutabilität:** SQLite-Trigger `audit_log_no_update` + `audit_log_no_delete`
- **Physische Löschung:** nicht nötig — Rohdateien werden nie auf Disk gespeichert
- **Art. 15 Auskunft:** `GET /compliance/user-data/{user_id}/export`
- **Art. 20 Portabilität:** `GET /compliance/export/download/{user_id}` (ZIP)
- **Art. 17 Löschung:** `DELETE /compliance/user-data/{user_id}`
- **Aufbewahrungsfristen-Reporting:** `GET /compliance/retention-overdue` (HGB §257 / AO §147)
- **JSON-Metadata eliminiert:** SQLite ist einzige Datenquelle

### Offen (S-Next)
- [ ] At-Rest-Verschlüsselung `/data` (LUKS oder SQLCipher) — DSGVO Art. 32
- [ ] Automatische Löschung nach Aufbewahrungsfrist per Cron
- [ ] EU AI Act Art. 11 — technische Dokumentation

---

## ✅ Phase 5: Clean Slate – ABGESCHLOSSEN

**Ziel:** Deployment-Vorbereitung

### Was wurde gemacht

- **Worker-Queue:** `asyncio.Queue`, `POST /documents/upload` → 202 + job_id
- **Job-Polling:** `GET /documents/jobs/{job_id}` (queued/processing/done/error)
- **Ollama Autostart:** `systemctl start ollama` + 30s Wait-Loop in `start_box.sh`
- **docker compose v2:** `docker-compose` → `docker compose` überall
- **Backup-Strategie:** `scripts/backup.sh` (GPG AES-256, SHA-256, 30-Tage-Rotation)
- **Backup-Cron:** täglich 02:00 via `scripts/install.sh` (idempotent)
- **Install-Skript:** `scripts/install.sh` — Docker, Ollama, Modell, Verzeichnisse, .env
- **LLM-Modell konfigurierbar:** `LLM_MODEL` env var, Default: qwen2.5:7b (8 GB RAM)
- **Windows-Support:** `docker-compose.windows.yml` (Bridge-Netzwerk, host.docker.internal)
- **Windows-Skripte:** `start.bat` (mit Modell-Prüfung), `stop.bat`, `backup.bat`
- **USB-Stick Offline-Installer:** `prepare_usb.sh` (Docker-Image + Ollama-Modelle + Installer)
- **entrypoint.sh:** Backend bind-address konfigurierbar via HOST env

### Offen (S-Next)
- [x] Stress-Test: 50 Dokumente, 0 Fehler, Backend +4 MB Delta, Ø 2s/Dok (2026-04-07)
- [ ] Benutzerhandbuch (max. 15 Seiten, Screenshots)

---

## 🔧 Ollama Betrieb

```bash
# Starten (wenn du SentinelAI nutzen willst)
sudo systemctl start ollama

# Stoppen (wenn fertig)
sudo systemctl stop ollama

# Status prüfen
systemctl status ollama

# Verfügbare Modelle
curl http://localhost:11434/api/tags
```

**Installierte Modelle:**
- `qwen2.5:7b` – Default-Modell für Analyse (konfigurierbar via LLM_MODEL)
- `nomic-embed-text:latest` – Embeddings für Suche

---

## 🚀 SentinelAI starten

```bash
cd /home/ahmet/Downloads/SentinelAi

# Ollama starten (falls nicht aktiv)
sudo systemctl start ollama

# Container starten
docker compose -f deploy/docker-compose.yml up -d

# Status prüfen
docker ps
curl http://localhost:8000/health

# WebUI öffnen
# → http://localhost:8501
```

---

*Zuletzt aktualisiert: 2026-04-11*
