#!/bin/bash
# SentinelAI Box - Ersteinrichtung
# Dieses Skript richtet das System auf einem frischen Ubuntu-Server ein.

set -e

echo ""
echo "============================================="
echo "  SentinelAI Box - Ersteinrichtung"
echo "============================================="
echo ""

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_DIR"

# --- Hilfsfunktionen ---

check_internet() {
    local url="$1"
    local label="$2"
    echo "  Pruefe Internetverbindung fuer $label..."
    if ! curl -s --connect-timeout 10 --max-time 15 -o /dev/null "$url"; then
        echo ""
        echo "FEHLER: Keine Internetverbindung oder $label nicht erreichbar."
        echo "  Bitte pruefen Sie Ihre Netzwerkverbindung und starten Sie das Skript erneut."
        exit 1
    fi
    echo "  Netzwerk: OK"
}

# --- 1. Systemvoraussetzungen pruefen ---

echo "[1/6] Pruefe Systemvoraussetzungen..."

# Mindestens 12 GB RAM
TOTAL_RAM_KB=$(grep MemTotal /proc/meminfo | awk '{print $2}')
TOTAL_RAM_GB=$((TOTAL_RAM_KB / 1024 / 1024))
if [ "$TOTAL_RAM_GB" -lt 12 ]; then
    echo "WARNUNG: Nur ${TOTAL_RAM_GB} GB RAM erkannt. Empfohlen: mindestens 16 GB."
    read -p "Trotzdem fortfahren? (j/N): " CONTINUE
    if [ "$CONTINUE" != "j" ] && [ "$CONTINUE" != "J" ]; then
        echo "Abgebrochen."
        exit 1
    fi
else
    echo "  RAM: ${TOTAL_RAM_GB} GB - OK"
fi

# --- 2. Docker installieren ---

echo ""
echo "[2/6] Pruefe Docker..."

if command -v docker &> /dev/null; then
    echo "  Docker ist bereits installiert: $(docker --version)"
else
    echo "  Docker wird installiert..."
    sudo apt-get update -qq
    sudo apt-get install -y -qq docker.io docker-compose-plugin
    sudo systemctl enable docker
    sudo systemctl start docker
    sudo usermod -aG docker "$USER"
    echo "  Docker installiert."
    echo "  HINWEIS: Bitte melden Sie sich ab und wieder an, damit die Docker-Gruppe wirksam wird."
    echo "  Danach dieses Skript erneut ausfuehren."
    exit 0
fi

# Docker Compose v2 pruefen
if docker compose version &> /dev/null; then
    echo "  Docker Compose v2 - OK"
else
    echo "  Docker Compose v2 wird installiert..."
    sudo apt-get install -y -qq docker-compose-plugin
    if ! docker compose version &> /dev/null; then
        echo "FEHLER: Docker Compose v2 konnte nicht installiert werden."
        exit 1
    fi
fi
COMPOSE_CMD="docker compose"

# --- 3. Ollama installieren ---

echo ""
echo "[3/6] Pruefe Ollama..."

if command -v ollama &> /dev/null; then
    echo "  Ollama ist bereits installiert: $(ollama --version 2>/dev/null || echo 'Version unbekannt')"
else
    check_internet "https://ollama.ai" "Ollama"
    echo "  Ollama wird installiert..."
    curl -fsSL https://ollama.ai/install.sh | sh
    echo "  Ollama installiert."
fi

# Ollama Systemd-Service sicherstellen
if systemctl is-enabled ollama &> /dev/null 2>&1; then
    echo "  Ollama Systemd-Service aktiv - OK"
else
    echo "  Erstelle Ollama Systemd-Service..."
    sudo tee /etc/systemd/system/ollama.service > /dev/null << 'SERVICEEOF'
[Unit]
Description=Ollama LLM Service
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=ollama
Group=ollama
ExecStart=/usr/local/bin/ollama serve
Restart=always
RestartSec=3
Environment="HOME=/usr/share/ollama"
Environment="OLLAMA_HOST=127.0.0.1:11434"

[Install]
WantedBy=multi-user.target
SERVICEEOF
    # Ollama User erstellen falls noetig
    if ! id -u ollama &> /dev/null 2>&1; then
        sudo useradd -r -s /bin/false -m -d /usr/share/ollama ollama
    fi
    sudo systemctl daemon-reload
    sudo systemctl enable ollama
    sudo systemctl start ollama
    echo "  Ollama Systemd-Service erstellt und gestartet."
fi

# Warten bis Ollama bereit ist
echo "  Warte auf Ollama..."
OLLAMA_READY=false
for i in $(seq 1 20); do
    if curl -s http://127.0.0.1:11434/api/tags &> /dev/null; then
        echo "  Ollama bereit."
        OLLAMA_READY=true
        break
    fi
    sleep 2
done
if [ "$OLLAMA_READY" = false ]; then
    echo "FEHLER: Ollama antwortet nicht. Bitte pruefen Sie den Service:"
    echo "  sudo systemctl status ollama"
    exit 1
fi

# KI-Modell herunterladen
# LLM-Modell aus .env oder Default
LLM_MODEL="${LLM_MODEL:-qwen2.5:7b}"
if [ -f "$PROJECT_DIR/.env" ]; then
    ENV_MODEL=$(grep "^LLM_MODEL=" "$PROJECT_DIR/.env" 2>/dev/null | cut -d'=' -f2)
    [ -n "$ENV_MODEL" ] && LLM_MODEL="$ENV_MODEL"
fi

echo ""
echo "[4/6] Pruefe KI-Modell ($LLM_MODEL)..."

if ollama list 2>/dev/null | grep -q "${LLM_MODEL%%:*}"; then
    echo "  Modell bereits vorhanden - OK"
else
    check_internet "https://registry.ollama.ai" "Ollama Registry"
    echo "  Lade $LLM_MODEL herunter..."
    echo "  Hinweis: Bei langsamer Verbindung kann dies 30-60 Minuten dauern."
    echo "  Das Skript laeuft weiter — bitte nicht abbrechen."
    if ! ollama pull "$LLM_MODEL"; then
        echo "FEHLER: Modell-Download fehlgeschlagen."
        echo "  Bitte pruefen Sie Ihre Internetverbindung und fuehren Sie das Skript erneut aus."
        exit 1
    fi
    echo "  Modell heruntergeladen."
fi

# Embedding-Modell pruefen
if ollama list 2>/dev/null | grep -q "nomic-embed-text"; then
    echo "  Embedding-Modell bereits vorhanden - OK"
else
    echo "  Lade nomic-embed-text herunter (ca. 300 MB)..."
    if ! ollama pull nomic-embed-text; then
        echo "FEHLER: Embedding-Modell-Download fehlgeschlagen."
        exit 1
    fi
    echo "  Embedding-Modell heruntergeladen."
fi

# --- 5. Verzeichnisse und Konfiguration ---

echo ""
echo "[5/6] Erstelle Verzeichnisse und Konfiguration..."

mkdir -p data/vectorstore data/documents data/audit data/inbox data/processed data/error logs
echo "  Verzeichnisse erstellt."

# .env erstellen falls nicht vorhanden
if [ ! -f .env ]; then
    if [ -f .env.example ]; then
        cp .env.example .env
        echo "  .env aus Vorlage erstellt."
    else
        echo "FEHLER: .env.example nicht gefunden. Bitte pruefen Sie die Installation."
        exit 1
    fi
else
    echo "  .env bereits vorhanden - OK"
fi

# APP_PASSWORD Pflicht-Check
CURRENT_PW=$(grep "^APP_PASSWORD=" .env | cut -d'=' -f2)
if [ -z "$CURRENT_PW" ]; then
    echo ""
    echo "  SICHERHEIT: Kein Zugangspasswort gesetzt."
    echo "  Das Passwort schuetzt alle Mandantendaten im Frontend."
    echo ""
    while true; do
        read -rsp "  Bitte Passwort eingeben (min. 8 Zeichen): " APP_PW
        echo ""
        if [ ${#APP_PW} -lt 8 ]; then
            echo "  Passwort zu kurz. Bitte mindestens 8 Zeichen verwenden."
            continue
        fi
        read -rsp "  Passwort bestaetigen: " APP_PW2
        echo ""
        if [ "$APP_PW" != "$APP_PW2" ]; then
            echo "  Passwoerter stimmen nicht ueberein. Bitte erneut versuchen."
            continue
        fi
        break
    done
    # Sicher schreiben via Python (kein Problem mit Sonderzeichen)
    python3 -c "
import re, sys
pw = sys.argv[1]
with open('.env', 'r') as f:
    content = f.read()
content = re.sub(r'^APP_PASSWORD=.*$', 'APP_PASSWORD=' + pw, content, flags=re.MULTILINE)
with open('.env', 'w') as f:
    f.write(content)
" "$APP_PW"
    echo "  Passwort gesetzt."
else
    echo "  APP_PASSWORD bereits gesetzt - OK"
fi

# --- 6. Docker Images bauen ---

echo ""
echo "[6/6] Baue Docker Images (kann beim ersten Mal einige Minuten dauern)..."

$COMPOSE_CMD -f deploy/docker-compose.yml build

# --- 7. Backup-Cron einrichten ---

echo ""
echo "[+] Richte automatisches Backup ein (taeglich 02:00)..."

BACKUP_CRON="0 2 * * * cd $PROJECT_DIR && ./scripts/backup.sh >> $PROJECT_DIR/logs/backup.log 2>&1"
if ! crontab -l 2>/dev/null | grep -q "backup.sh"; then
    (crontab -l 2>/dev/null; echo "$BACKUP_CRON") | crontab -
    echo "  Backup-Cron eingerichtet (taeglich 02:00)"
else
    echo "  Backup-Cron bereits vorhanden - OK"
fi

echo ""
echo "============================================="
echo "  Einrichtung abgeschlossen!"
echo "============================================="
echo ""
echo "  Starten:   ./start_box.sh"
echo "  Stoppen:   docker compose -f deploy/docker-compose.yml down"
echo "  WebUI:     http://localhost:8501"
echo "  Backup:    ./scripts/backup.sh"
echo ""
echo "  Bei Fragen: Dokumentation in docs/ lesen"
echo ""
