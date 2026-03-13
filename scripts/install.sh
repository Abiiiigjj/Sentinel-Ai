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
    COMPOSE_CMD="docker compose"
    echo "  Docker Compose v2 - OK"
elif command -v docker-compose &> /dev/null; then
    COMPOSE_CMD="docker-compose"
    echo "  Docker Compose v1 - OK"
else
    echo "  Docker Compose wird installiert..."
    sudo apt-get install -y -qq docker-compose-plugin
    COMPOSE_CMD="docker compose"
fi

# --- 3. Ollama installieren ---

echo ""
echo "[3/6] Pruefe Ollama..."

if command -v ollama &> /dev/null; then
    echo "  Ollama ist bereits installiert: $(ollama --version 2>/dev/null || echo 'Version unbekannt')"
else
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
for i in $(seq 1 15); do
    if curl -s http://127.0.0.1:11434/api/tags &> /dev/null; then
        echo "  Ollama bereit."
        break
    fi
    sleep 2
done

# KI-Modell herunterladen
echo ""
echo "[4/6] Pruefe KI-Modell (Mistral NeMo 12B)..."

if ollama list 2>/dev/null | grep -q "mistral-nemo"; then
    echo "  Modell bereits vorhanden - OK"
else
    echo "  Lade Mistral NeMo 12B herunter (ca. 7 GB, kann einige Minuten dauern)..."
    ollama pull mistral-nemo
    echo "  Modell heruntergeladen."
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
        echo "  .env aus Vorlage erstellt. Bitte bei Bedarf anpassen."
    fi
else
    echo "  .env bereits vorhanden - OK"
fi

# --- 6. Docker Images bauen ---

echo ""
echo "[6/6] Baue Docker Images (kann beim ersten Mal einige Minuten dauern)..."

$COMPOSE_CMD -f deploy/docker-compose.yml build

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
