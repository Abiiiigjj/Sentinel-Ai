#!/bin/bash
# =============================================================================
#  SentinelAI Box — Installations-Skript
#  Getestet auf: Ubuntu 22.04 / 24.04
# =============================================================================

set -euo pipefail

# --- Farben -------------------------------------------------------------------
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m'

# --- Hilfsfunktionen ----------------------------------------------------------
info()    { echo -e "${BLUE}[INFO]${NC}  $*"; }
success() { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error()   { echo -e "${RED}[FEHLER]${NC} $*"; exit 1; }
step()    { echo -e "\n${BOLD}━━━ $* ${NC}"; }

# --- Konfiguration ------------------------------------------------------------
INSTALL_DIR="${SENTINELAI_DIR:-/opt/sentinelai}"
OLLAMA_MODELS=("mistral-nemo:12b-instruct-2407-q4_K_M" "nomic-embed-text")
MIN_RAM_GB=8
MIN_DISK_GB=30
REQUIRED_PORTS=(8000 8501 11434)

# =============================================================================
#  BANNER
# =============================================================================
echo -e "${BOLD}"
cat << 'EOF'
  ███████╗███████╗███╗   ██╗████████╗██╗███╗   ██╗███████╗██╗      █████╗ ██╗
  ██╔════╝██╔════╝████╗  ██║╚══██╔══╝██║████╗  ██║██╔════╝██║     ██╔══██╗██║
  ███████╗█████╗  ██╔██╗ ██║   ██║   ██║██╔██╗ ██║█████╗  ██║     ███████║██║
  ╚════██║██╔══╝  ██║╚██╗██║   ██║   ██║██║╚██╗██║██╔══╝  ██║     ██╔══██║██║
  ███████║███████╗██║ ╚████║   ██║   ██║██║ ╚████║███████╗███████╗██║  ██║██║
  ╚══════╝╚══════╝╚═╝  ╚═══╝   ╚═╝   ╚═╝╚═╝  ╚═══╝╚══════╝╚══════╝╚═╝  ╚═╝╚═╝
                         KI-Dokumentenanalyse · DSGVO-konform
EOF
echo -e "${NC}"

# =============================================================================
#  SCHRITT 0 — Root-Check
# =============================================================================
step "Berechtigungen prüfen"
if [[ $EUID -ne 0 ]]; then
    error "Dieses Skript muss als root ausgeführt werden.\n       Starte neu mit: sudo bash install.sh"
fi
success "Root-Rechte vorhanden"

# =============================================================================
#  SCHRITT 1 — System-Voraussetzungen
# =============================================================================
step "System-Voraussetzungen prüfen"

# OS prüfen
if ! grep -qiE "ubuntu|debian" /etc/os-release 2>/dev/null; then
    warn "Dieses Skript ist für Ubuntu/Debian optimiert. Andere Systeme könnten Probleme verursachen."
fi

# RAM prüfen
RAM_GB=$(free -g | awk '/^Mem:/{print $2}')
if (( RAM_GB < MIN_RAM_GB )); then
    error "Zu wenig RAM: ${RAM_GB}GB vorhanden, ${MIN_RAM_GB}GB Minimum erforderlich."
fi
success "RAM: ${RAM_GB}GB ✓"

# Festplatte prüfen
DISK_GB=$(df -BG / | awk 'NR==2{gsub("G",""); print $4}')
if (( DISK_GB < MIN_DISK_GB )); then
    error "Zu wenig Speicher: ${DISK_GB}GB frei, ${MIN_DISK_GB}GB erforderlich."
fi
success "Speicher: ${DISK_GB}GB frei ✓"

# Ports prüfen
for port in "${REQUIRED_PORTS[@]}"; do
    if ss -tlnp 2>/dev/null | grep -q ":${port} "; then
        warn "Port ${port} ist bereits belegt — möglicherweise läuft SentinelAI bereits?"
    fi
done
success "Ports geprüft ✓"

# GPU (optional)
if command -v nvidia-smi &>/dev/null && nvidia-smi &>/dev/null; then
    GPU=$(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -1)
    success "GPU erkannt: ${GPU}"
else
    warn "Keine NVIDIA-GPU erkannt — Ollama läuft auf CPU (langsamer, aber funktionsfähig)"
fi

# =============================================================================
#  SCHRITT 2 — Abhängigkeiten installieren
# =============================================================================
step "System-Pakete installieren"

apt-get update -qq
apt-get install -y -qq \
    curl \
    wget \
    git \
    ca-certificates \
    gnupg \
    lsb-release \
    sqlite3 \
    jq \
    2>/dev/null

success "System-Pakete installiert"

# =============================================================================
#  SCHRITT 3 — Docker
# =============================================================================
step "Docker prüfen / installieren"

if command -v docker &>/dev/null && docker info &>/dev/null 2>&1; then
    DOCKER_VERSION=$(docker --version | awk '{print $3}' | tr -d ',')
    success "Docker bereits installiert: v${DOCKER_VERSION}"
else
    info "Docker wird installiert..."
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | \
        gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    chmod a+r /etc/apt/keyrings/docker.gpg

    echo \
        "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
        https://download.docker.com/linux/ubuntu \
        $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
        tee /etc/apt/sources.list.d/docker.list > /dev/null

    apt-get update -qq
    apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-compose-plugin

    systemctl enable docker
    systemctl start docker
    success "Docker installiert und gestartet"
fi

# Docker Compose prüfen
if ! docker compose version &>/dev/null 2>&1; then
    error "Docker Compose Plugin fehlt. Bitte Docker neu installieren."
fi
success "Docker Compose verfügbar ✓"

# =============================================================================
#  SCHRITT 4 — Ollama
# =============================================================================
step "Ollama prüfen / installieren"

if command -v ollama &>/dev/null; then
    OLLAMA_VERSION=$(ollama --version 2>/dev/null | awk '{print $NF}')
    success "Ollama bereits installiert: ${OLLAMA_VERSION}"
else
    info "Ollama wird installiert..."
    curl -fsSL https://ollama.com/install.sh | sh
    success "Ollama installiert"
fi

# Ollama als Systemd-Service einrichten (offener Punkt aus MEMORY.md!)
if ! systemctl is-enabled ollama &>/dev/null; then
    info "Ollama Autostart wird eingerichtet..."

    # Erstelle systemd service falls nicht vorhanden
    if [[ ! -f /etc/systemd/system/ollama.service ]]; then
        cat > /etc/systemd/system/ollama.service << 'SYSTEMD'
[Unit]
Description=Ollama LLM Service
After=network-online.target

[Service]
ExecStart=/usr/local/bin/ollama serve
User=ollama
Group=ollama
Restart=always
RestartSec=3
Environment="HOME=/usr/share/ollama"

[Install]
WantedBy=default.target
SYSTEMD
    fi

    # Ollama-User anlegen falls nicht vorhanden
    if ! id ollama &>/dev/null; then
        useradd -r -s /bin/false -m -d /usr/share/ollama ollama
    fi

    systemctl daemon-reload
    systemctl enable ollama
    systemctl start ollama
    success "Ollama Autostart aktiviert ✓"
else
    systemctl start ollama || true
    success "Ollama Service läuft ✓"
fi

# Warten bis Ollama erreichbar
info "Warte auf Ollama..."
for i in {1..30}; do
    if curl -sf http://localhost:11434/api/tags &>/dev/null; then
        success "Ollama erreichbar ✓"
        break
    fi
    sleep 2
    if [[ $i -eq 30 ]]; then
        error "Ollama nicht erreichbar nach 60s. Prüfe: systemctl status ollama"
    fi
done

# =============================================================================
#  SCHRITT 5 — Ollama Modelle laden
# =============================================================================
step "KI-Modelle laden (kann 10–30 Minuten dauern)"

EXISTING_MODELS=$(ollama list 2>/dev/null | awk 'NR>1{print $1}' || echo "")

for model in "${OLLAMA_MODELS[@]}"; do
    if echo "$EXISTING_MODELS" | grep -q "^${model}"; then
        success "Modell bereits vorhanden: ${model}"
    else
        info "Lade Modell: ${model}..."
        if ollama pull "$model"; then
            success "Modell geladen: ${model}"
        else
            error "Modell konnte nicht geladen werden: ${model}"
        fi
    fi
done

# =============================================================================
#  SCHRITT 6 — Installationsverzeichnis vorbereiten
# =============================================================================
step "Installationsverzeichnis einrichten: ${INSTALL_DIR}"

mkdir -p "${INSTALL_DIR}"
mkdir -p "${INSTALL_DIR}/data/"{processed,documents,audit,vectorstore,inbox/processed,inbox/error,error}
mkdir -p "${INSTALL_DIR}/logs"

success "Verzeichnisstruktur erstellt ✓"

# =============================================================================
#  SCHRITT 7 — Projektdateien kopieren
# =============================================================================
step "Projektdateien installieren"

# Prüfen ob Skript aus dem Projektordner heraus aufgerufen wird
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ -f "${SCRIPT_DIR}/deploy/docker-compose.yml" ]]; then
    info "Kopiere Projektdateien nach ${INSTALL_DIR}..."
    cp -r "${SCRIPT_DIR}/." "${INSTALL_DIR}/"
    success "Dateien kopiert ✓"
else
    warn "Skript läuft nicht im SentinelAI-Projektordner."
    warn "Bitte das Skript aus dem SentinelAI-Verzeichnis heraus ausführen:"
    warn "  cd /pfad/zu/SentinelAI && sudo bash install.sh"
    error "Projektdateien nicht gefunden."
fi

# =============================================================================
#  SCHRITT 8 — Konfiguration (.env)
# =============================================================================
step "Konfigurationsdatei einrichten"

ENV_FILE="${INSTALL_DIR}/.env"

if [[ -f "${ENV_FILE}" ]]; then
    warn ".env existiert bereits — wird nicht überschrieben"
else
    if [[ -f "${INSTALL_DIR}/.env.example" ]]; then
        cp "${INSTALL_DIR}/.env.example" "${ENV_FILE}"
        # Pfade auf Installationsverzeichnis anpassen
        sed -i "s|DATA_DIR=.*|DATA_DIR=${INSTALL_DIR}/data|g" "${ENV_FILE}"
        sed -i "s|VECTOR_STORE_DIR=.*|VECTOR_STORE_DIR=${INSTALL_DIR}/data/vectorstore|g" "${ENV_FILE}"
        sed -i "s|AUDIT_LOG_DIR=.*|AUDIT_LOG_DIR=${INSTALL_DIR}/data/audit|g" "${ENV_FILE}"
        success ".env erstellt aus .env.example ✓"
    else
        error ".env.example nicht gefunden — Installation unvollständig?"
    fi
fi

# =============================================================================
#  SCHRITT 9 — Docker Image bauen
# =============================================================================
step "Docker Container bauen"

cd "${INSTALL_DIR}"

info "Baue Images (kann 5–10 Minuten dauern)..."
if docker compose -f deploy/docker-compose.yml build --no-cache; then
    success "Docker Images gebaut ✓"
else
    error "Docker Build fehlgeschlagen. Prüfe Logs oben."
fi

# =============================================================================
#  SCHRITT 10 — Container starten
# =============================================================================
step "Container starten"

docker compose -f deploy/docker-compose.yml up -d

info "Warte auf Backend-Healthcheck (bis zu 90 Sekunden)..."
for i in {1..45}; do
    if curl -sf http://localhost:8000/health &>/dev/null; then
        success "Backend erreichbar ✓"
        break
    fi
    sleep 2
    if [[ $i -eq 45 ]]; then
        warn "Backend noch nicht erreichbar — Container läuft möglicherweise noch hoch."
        warn "Prüfe mit: docker compose -f ${INSTALL_DIR}/deploy/docker-compose.yml logs backend"
    fi
done

# =============================================================================
#  SCHRITT 11 — Autostart beim Systemstart
# =============================================================================
step "System-Autostart einrichten"

cat > /etc/systemd/system/sentinelai.service << SYSTEMD
[Unit]
Description=SentinelAI Box
Requires=docker.service ollama.service
After=docker.service ollama.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=${INSTALL_DIR}
ExecStart=/usr/bin/docker compose -f ${INSTALL_DIR}/deploy/docker-compose.yml up -d
ExecStop=/usr/bin/docker compose -f ${INSTALL_DIR}/deploy/docker-compose.yml down
TimeoutStartSec=120

[Install]
WantedBy=multi-user.target
SYSTEMD

systemctl daemon-reload
systemctl enable sentinelai
success "Autostart aktiviert — SentinelAI startet automatisch nach Neustart ✓"

# =============================================================================
#  SCHRITT 12 — Abschluss-Health-Check
# =============================================================================
step "Abschluss-Prüfung"

HEALTH=$(curl -sf http://localhost:8000/health 2>/dev/null || echo '{"status":"error"}')
OLLAMA_OK=$(echo "$HEALTH" | jq -r '.ollama_connected // "false"' 2>/dev/null || echo "unbekannt")
STATUS=$(echo "$HEALTH" | jq -r '.status // "error"' 2>/dev/null || echo "error")

if [[ "$STATUS" == "healthy" ]]; then
    success "Backend: healthy ✓"
else
    warn "Backend-Status: ${STATUS}"
fi

if [[ "$OLLAMA_OK" == "true" ]]; then
    success "Ollama verbunden ✓"
else
    warn "Ollama nicht verbunden — ggf. noch am Laden"
fi

# =============================================================================
#  FERTIG
# =============================================================================
echo ""
echo -e "${GREEN}${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}${BOLD}  ✓  SentinelAI erfolgreich installiert!${NC}"
echo -e "${GREEN}${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "  ${BOLD}WebUI:${NC}        http://localhost:8501"
echo -e "  ${BOLD}API:${NC}          http://localhost:8000"
echo -e "  ${BOLD}Health:${NC}       http://localhost:8000/health"
echo -e "  ${BOLD}Installiert:${NC}  ${INSTALL_DIR}"
echo ""
echo -e "  ${BOLD}Nützliche Befehle:${NC}"
echo -e "  Status prüfen:   docker compose -f ${INSTALL_DIR}/deploy/docker-compose.yml ps"
echo -e "  Logs anzeigen:   docker compose -f ${INSTALL_DIR}/deploy/docker-compose.yml logs -f"
echo -e "  Neu starten:     sudo systemctl restart sentinelai"
echo -e "  Stoppen:         sudo systemctl stop sentinelai"
echo ""
