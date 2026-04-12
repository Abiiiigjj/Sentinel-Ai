#!/bin/bash
# prepare_usb.sh — Bereitet einen USB-Stick für Offline-Installation vor
# Ausführen auf dem Entwicklungsrechner (Linux/Mac)
#
# Ergebnis: USB-Stick mit allem was der Kunde offline braucht
#
# Usage: ./prepare_usb.sh /pfad/zum/usb-stick

set -e

USB_TARGET="${1:?Fehler: USB-Stick Pfad als Argument angeben (z.B. /media/ahmet/USB)}"
LLM_MODEL="${LLM_MODEL:-qwen2.5:7b}"
EMBEDDING_MODEL="nomic-embed-text"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "========================================"
echo "  SentinelAI Box — USB-Stick Vorbereitung"
echo "========================================"
echo ""
echo "  Ziel:     $USB_TARGET"
echo "  LLM:      $LLM_MODEL"
echo "  Embed:    $EMBEDDING_MODEL"
echo ""

# Verify target exists
if [ ! -d "$USB_TARGET" ]; then
    echo "[FEHLER] Verzeichnis existiert nicht: $USB_TARGET"
    exit 1
fi

# Create directory structure
mkdir -p "$USB_TARGET/sentinelai"
mkdir -p "$USB_TARGET/sentinelai/docker-image"
mkdir -p "$USB_TARGET/sentinelai/ollama-models"
mkdir -p "$USB_TARGET/sentinelai/installer"
mkdir -p "$USB_TARGET/sentinelai/app"

DEST="$USB_TARGET/sentinelai"

# Step 1: Build and export Docker image
echo "[1/5] Baue Docker Image..."
docker compose -f "$SCRIPT_DIR/deploy/docker-compose.yml" build

echo "[1/5] Exportiere Docker Image als .tar..."
docker save sentinelai-backend sentinelai-frontend sentinelai-watcher -o "$DEST/docker-image/sentinelai-images.tar" 2>/dev/null || \
docker save deploy-backend deploy-frontend deploy-watcher -o "$DEST/docker-image/sentinelai-images.tar"

echo "[OK] Docker Image exportiert."
echo ""

# Step 2: Export Ollama models
echo "[2/5] Exportiere Ollama-Modelle..."

# Find Ollama model blobs directory
# Ollama models: user dir, system service dir, or custom env
if [ -n "$OLLAMA_MODELS" ]; then
    OLLAMA_DIR="$OLLAMA_MODELS"
elif [ -d "/usr/share/ollama/.ollama/models" ]; then
    OLLAMA_DIR="/usr/share/ollama/.ollama/models"
else
    OLLAMA_DIR="$HOME/.ollama/models"
fi

if [ ! -d "$OLLAMA_DIR" ]; then
    echo "[FEHLER] Ollama-Modellverzeichnis nicht gefunden: $OLLAMA_DIR"
    echo "Setze OLLAMA_MODELS=/pfad/zu/models und versuche erneut."
    exit 1
fi

# Selectively copy only required model manifests + referenced blobs
copy_ollama_model() {
    local model_ref="$1"
    local model_name="${model_ref%%:*}"
    local model_tag="${model_ref#*:}"
    [ "$model_tag" = "$model_name" ] && model_tag="latest"

    local manifest_dir="$OLLAMA_DIR/manifests/registry.ollama.ai/library/$model_name"
    local manifest_file="$manifest_dir/$model_tag"

    if [ ! -f "$manifest_file" ]; then
        echo "  [WARNUNG] Manifest nicht gefunden: $manifest_file"
        return 1
    fi

    # Copy manifest
    local dest_manifest_dir="$DEST/ollama-models/models/manifests/registry.ollama.ai/library/$model_name"
    mkdir -p "$dest_manifest_dir"
    cp "$manifest_file" "$dest_manifest_dir/$model_tag"

    # Extract blob digests from manifest and copy each blob
    local dest_blobs="$DEST/ollama-models/models/blobs"
    mkdir -p "$dest_blobs"
    for digest in $(grep -oP '"sha256:[a-f0-9]+"' "$manifest_file" | tr -d '"'); do
        local blob_file="$OLLAMA_DIR/blobs/${digest//:/-}"
        if [ -f "$blob_file" ]; then
            local dest_blob="$dest_blobs/${digest//:/-}"
            if [ ! -f "$dest_blob" ]; then
                cp "$blob_file" "$dest_blob"
            fi
        fi
    done
}

echo "  Kopiere $LLM_MODEL..."
copy_ollama_model "$LLM_MODEL"

echo "  Kopiere $EMBEDDING_MODEL..."
copy_ollama_model "$EMBEDDING_MODEL"

echo "[OK] Ollama-Modelle kopiert."
echo ""

# Step 3: Copy application files (Linux + Windows)
echo "[3/5] Kopiere Anwendungsdateien..."
# Linux
cp "$SCRIPT_DIR/start_box.sh" "$DEST/app/"
cp "$SCRIPT_DIR/deploy/docker-compose.yml" "$DEST/app/deploy/"  2>/dev/null || {
    mkdir -p "$DEST/app/deploy"
    cp "$SCRIPT_DIR/deploy/docker-compose.yml" "$DEST/app/deploy/"
}
cp "$SCRIPT_DIR/scripts/backup.sh" "$DEST/app/scripts/" 2>/dev/null || {
    mkdir -p "$DEST/app/scripts"
    cp "$SCRIPT_DIR/scripts/backup.sh" "$DEST/app/scripts/"
}
chmod +x "$DEST/app/start_box.sh" "$DEST/app/scripts/backup.sh" 2>/dev/null || true
# Windows
cp "$SCRIPT_DIR/start.bat" "$DEST/app/" 2>/dev/null || true
cp "$SCRIPT_DIR/stop.bat" "$DEST/app/" 2>/dev/null || true
cp "$SCRIPT_DIR/backup.bat" "$DEST/app/" 2>/dev/null || true
cp "$SCRIPT_DIR/deploy/docker-compose.windows.yml" "$DEST/app/deploy/" 2>/dev/null || true
# Config
cp "$SCRIPT_DIR/.env.example" "$DEST/app/.env" 2>/dev/null || echo "LLM_MODEL=$LLM_MODEL" > "$DEST/app/.env"
mkdir -p "$DEST/app/data/inbox" "$DEST/app/data/documents" "$DEST/app/data/vectorstore" "$DEST/app/data/audit"
echo "[OK] Anwendungsdateien kopiert."
echo ""

# Step 4: Write installer README
echo "[4/5] Erstelle Installationsanleitung..."
cat > "$DEST/README_INSTALL.txt" << 'READMEEOF'
================================================================
  SentinelAI Box — Offline-Installation
================================================================

VORAUSSETZUNGEN:
- Linux (Ubuntu 22.04+) oder Windows 10/11 (64-bit)
- Mindestens 8 GB RAM (16 GB empfohlen)
- Docker + Docker Compose v2
- Ollama

================================================================
  LINUX-INSTALLATION
================================================================

SCHRITT 1 — Docker installieren (falls nicht vorhanden)
  sudo apt install docker.io docker-compose-plugin
  sudo systemctl enable docker && sudo systemctl start docker
  sudo usermod -aG docker $USER
  → Abmelden und neu anmelden!

SCHRITT 2 — Ollama installieren (falls nicht vorhanden)
  curl -fsSL https://ollama.ai/install.sh | sh

SCHRITT 3 — Ollama-Modelle offline laden
  sudo systemctl start ollama
  # Modellverzeichnis vom USB kopieren:
  sudo cp -r ollama-models/models/* /usr/share/ollama/.ollama/models/
  sudo chown -R ollama:ollama /usr/share/ollama/.ollama/models/
  sudo systemctl restart ollama
  # Pruefen:
  ollama list

SCHRITT 4 — Docker Image laden
  docker load -i docker-image/sentinelai-images.tar

SCHRITT 5 — Anwendung einrichten
  cp -r app /opt/sentinelai
  cd /opt/sentinelai
  # .env bearbeiten und APP_PASSWORD setzen:
  nano .env
  # Starten:
  ./start_box.sh

TÄGLICHE NUTZUNG (Linux):
  → ./start_box.sh     = System starten + Browser oeffnet sich
  → docker compose -f deploy/docker-compose.yml down = Stoppen
  → ./scripts/backup.sh = Backup erstellen
  → Browser: http://localhost:8501

================================================================
  WINDOWS-INSTALLATION
================================================================

SCHRITT 1 — Docker Desktop installieren
  → https://docs.docker.com/desktop/install/windows-install/
  → Nach Installation: Neustart, Docker Desktop starten

SCHRITT 2 — Ollama installieren
  → Datei: installer/OllamaSetup.exe
  → ODER: https://ollama.com/download/windows

SCHRITT 3 — Ollama-Modelle laden
  → Terminal: ollama pull qwen2.5:7b
  → Terminal: ollama pull nomic-embed-text

SCHRITT 4 — Docker Image laden
  → Terminal: docker load -i docker-image\sentinelai-images.tar

SCHRITT 5 — Anwendung einrichten
  → Ordner "app" auf C:\SentinelAI kopieren
  → .env oeffnen und APP_PASSWORD setzen
  → start.bat doppelklicken

TÄGLICHE NUTZUNG (Windows):
  → start.bat  = System starten + Browser oeffnet sich
  → stop.bat   = System herunterfahren
  → backup.bat = Backup auf externe Festplatte (E:\)

================================================================
BEI PROBLEMEN:
  → Logs: docker logs sentinelai-backend
  → Neustart: System stoppen, dann neu starten
================================================================
READMEEOF

echo "[OK] README_INSTALL.txt erstellt."
echo ""

# Step 5: Download installers (if internet available)
echo "[5/5] Lade Installer herunter (optional, benötigt Internet)..."

if curl -s --head https://ollama.com >/dev/null 2>&1; then
    echo "  Internet verfügbar — lade Installer..."

    # Ollama Windows installer
    curl -L -o "$DEST/installer/OllamaSetup.exe" \
        "https://ollama.com/download/OllamaSetup.exe" 2>/dev/null && \
        echo "  [OK] OllamaSetup.exe" || echo "  [SKIP] Ollama-Download fehlgeschlagen"

    # Docker Desktop — just write the URL (file is too large ~600MB)
    echo "Docker Desktop Download:" > "$DEST/installer/DOCKER_DOWNLOAD.txt"
    echo "https://docs.docker.com/desktop/install/windows-install/" >> "$DEST/installer/DOCKER_DOWNLOAD.txt"
    echo "  [INFO] Docker Desktop zu gross für automatischen Download."
    echo "         URL in installer/DOCKER_DOWNLOAD.txt hinterlegt."
else
    echo "  Kein Internet — überspringe Installer-Download."
    echo "  Bitte manuell herunterladen und in installer/ ablegen:"
    echo "    - https://ollama.com/download/OllamaSetup.exe"
    echo "    - https://docs.docker.com/desktop/install/windows-install/"
fi

echo ""
echo "========================================"
echo "  USB-Stick Vorbereitung abgeschlossen!"
echo ""
echo "  Inhalt: $DEST"
du -sh "$DEST" 2>/dev/null || true
echo "========================================"
