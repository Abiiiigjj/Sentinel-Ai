# SentinelAI Box — Betriebshandbuch

*Stand: April 2026*

---

## Schnellstart

```bash
# System starten (empfohlen)
./start_box.sh

# Browser öffnet sich automatisch → http://localhost:8501
```

---

## Täglicher Betrieb

### Starten

```bash
./start_box.sh
```

Das Skript startet Ollama (falls nicht aktiv), baut die Container (falls nötig) und wartet bis Backend und Frontend bereit sind.

### Stoppen

```bash
docker compose -f deploy/docker-compose.yml down
sudo systemctl stop ollama
```

### Status prüfen

```bash
# Container-Status
docker compose -f deploy/docker-compose.yml ps

# Health-Check (mit Disk-Info)
curl -s http://localhost:8000/health | python3 -m json.tool

# Ollama-Status
systemctl status ollama

# Logs live
docker compose -f deploy/docker-compose.yml logs -f backend
docker compose -f deploy/docker-compose.yml logs -f frontend
```

---

## Ollama

```bash
# Starten / Stoppen
sudo systemctl start ollama
sudo systemctl stop ollama

# Installierte Modelle anzeigen
ollama list

# Benötigte Modelle
ollama pull mistral-nemo           # Haupt-LLM (~7 GB)
ollama pull nomic-embed-text       # Embeddings (274 MB)
```

**Installierte Modelle:**

| Modell | Größe | Verwendung |
|---|---|---|
| `mistral-nemo:latest` | 7.1 GB | Dokumentanalyse, Chat |
| `nomic-embed-text:latest` | 274 MB | Semantische Suche |

---

## Container-Management

```bash
# Nach Code-Änderungen neu bauen
docker compose -f deploy/docker-compose.yml up -d --build

# Einzelnen Service neu starten
docker compose -f deploy/docker-compose.yml restart backend
docker compose -f deploy/docker-compose.yml restart frontend

# In Container einloggen (Debugging)
docker exec -it sentinelai-backend bash
docker exec -it sentinelai-frontend bash

# Alle Container stoppen und entfernen
docker compose -f deploy/docker-compose.yml down
```

---

## Backup

```bash
# Manuelles Backup (GPG-verschlüsselt)
./scripts/backup.sh

# Backup-Log anzeigen
tail -f logs/backup.log
```

Das automatische Backup läuft täglich um 02:00 Uhr (eingerichtet durch `install.sh`).

Backup-Inhalt: `data/sentinel.db` + `data/vectorstore/` — alles was zum Wiederherstellen nötig ist.

---

## Troubleshooting

### Problem: `ollama_connected: false`

```bash
# 1. Ollama läuft?
systemctl status ollama

# 2. Starten
sudo systemctl start ollama

# 3. Erreichbar?
curl http://localhost:11434/api/tags

# 4. Backend neu starten
docker compose -f deploy/docker-compose.yml restart backend
```

### Problem: Frontend nicht erreichbar (Port 8501)

```bash
# Container-Status
docker compose -f deploy/docker-compose.yml ps

# Logs
docker compose -f deploy/docker-compose.yml logs frontend

# Port belegt?
ss -tlnp | grep 8501
```

### Problem: Upload schlägt fehl / Job bleibt auf "queued"

```bash
# Backend-Logs auf Fehler prüfen
docker compose -f deploy/docker-compose.yml logs backend --tail=50

# Häufige Ursache: nomic-embed-text Modell fehlt
ollama list | grep nomic
# Falls nicht vorhanden:
ollama pull nomic-embed-text
```

### Problem: Speicherplatz voll

```bash
# Speicherplatz prüfen
df -h

# Docker aufräumen (unbenutzte Images/Container)
docker system prune -f

# Alte Backups prüfen
ls -lh ~/sentinelai-backups/
```

### Problem: Container startet nicht (RAM)

```bash
# RAM-Verbrauch prüfen
free -h

# Ollama RAM-Verbrauch
ps aux | grep ollama

# Ollama benutzt ~9 GB — wenn RAM voll, andere Prozesse beenden
```

---

## Datenbank direkt abfragen

```bash
sqlite3 data/sentinel.db

# Alle Dokumente
SELECT id, filename, status, uploaded_at FROM documents ORDER BY uploaded_at DESC LIMIT 20;

# Audit-Log (letzte 10 Einträge)
SELECT action, details, timestamp FROM audit_log ORDER BY timestamp DESC LIMIT 10;

# Beenden
.quit
```

---

## Netzwerk-Übersicht

| Dienst | Adresse | Erreichbar von |
|---|---|---|
| Frontend (WebUI) | `http://localhost:8501` | Lokal + Netzwerk |
| Backend API | `http://localhost:8000` | Nur localhost |
| Ollama | `http://localhost:11434` | Nur localhost |

**Wichtig:** Das Backend ist bewusst nur auf localhost gebunden. Direkter Zugriff von außen ist nicht möglich — nur über das Frontend.

---

## Systemanforderungen

| Ressource | Wert |
|---|---|
| RAM | 16 GB (Minimum, keine GPU nötig) |
| CPU | x86_64, 4+ Kerne |
| Speicher | 50 GB frei (Modelle ~8 GB, Daten variabel) |
| OS | Ubuntu 22.04+ |
| Docker | 24.0+ mit Compose v2 |
