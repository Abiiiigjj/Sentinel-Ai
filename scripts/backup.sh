#!/bin/bash
# DSGVO-konformes Backup-Skript fuer SentinelAI Box
# Erstellt verschluesseltes, checksummietes Backup mit konfigurierbarer Retention
#
# Umgebungsvariablen:
#   GPG_PASSPHRASE  — Falls gesetzt, wird das Backup mit AES-256 verschluesselt
#   RETENTION_DAYS  — Anzahl Tage fuer Backup-Retention (Standard: 30)
#   BACKUP_DIR      — Zielverzeichnis fuer Backups (Standard: ./backup)
#   DATA_DIR        — Quellverzeichnis mit SentinelAI-Daten (Standard: ./data)
#
# Verwendung:
#   ./scripts/backup.sh
#   GPG_PASSPHRASE="sicheres-passwort" ./scripts/backup.sh
#   RETENTION_DAYS=90 ./scripts/backup.sh

set -euo pipefail

# ============== KONFIGURATION ==============

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

BACKUP_DIR="${BACKUP_DIR:-${PROJECT_ROOT}/backup}"
DATA_DIR="${DATA_DIR:-${PROJECT_ROOT}/data}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"
DATE="$(date +%Y-%m-%d_%H-%M-%S)"
BACKUP_PATH="${BACKUP_DIR}/${DATE}"

# ============== HILFSFUNKTIONEN ==============

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"
}

error() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] FEHLER: $*" >&2
}

check_dependencies() {
    local missing=()

    if ! command -v tar &>/dev/null; then
        missing+=("tar")
    fi

    if [ -n "${GPG_PASSPHRASE:-}" ] && ! command -v gpg &>/dev/null; then
        missing+=("gpg")
    fi

    if ! command -v sha256sum &>/dev/null; then
        missing+=("sha256sum (coreutils)")
    fi

    if [ ${#missing[@]} -gt 0 ]; then
        error "Fehlende Abhaengigkeiten: ${missing[*]}"
        error "Installation: sudo apt-get install tar gnupg coreutils"
        exit 1
    fi
}

# ============== HAUPTLOGIK ==============

log "=== SentinelAI Box Backup gestartet ==="
log "Quellverzeichnis: ${DATA_DIR}"
log "Zielverzeichnis:  ${BACKUP_PATH}"
log "Retention:        ${RETENTION_DAYS} Tage"

# Abhaengigkeiten pruefen
check_dependencies

# Quellverzeichnis pruefen
if [ ! -d "${DATA_DIR}" ]; then
    error "Quellverzeichnis nicht gefunden: ${DATA_DIR}"
    exit 1
fi

# Zielverzeichnis anlegen
mkdir -p "${BACKUP_PATH}"

# ============== BACKUP ERSTELLEN ==============

ARCHIVE_NAME="sentinelai-backup.tar.gz"
ARCHIVE_PATH="${BACKUP_PATH}/${ARCHIVE_NAME}"

log "Erstelle Archiv..."
tar -czf "${ARCHIVE_PATH}" \
    -C "${DATA_DIR}" \
    --exclude="*.tmp" \
    --exclude="__pycache__" \
    . 2>/dev/null || {
    error "tar-Archivierung fehlgeschlagen"
    rm -rf "${BACKUP_PATH}"
    exit 1
}

ARCHIVE_SIZE=$(du -sh "${ARCHIVE_PATH}" | cut -f1)
log "Archiv erstellt: ${ARCHIVE_PATH} (${ARCHIVE_SIZE})"

# ============== OPTIONALE VERSCHLUESSELUNG ==============

if [ -n "${GPG_PASSPHRASE:-}" ]; then
    log "Verschluessele Backup mit AES-256..."
    gpg \
        --batch \
        --yes \
        --passphrase "${GPG_PASSPHRASE}" \
        --symmetric \
        --cipher-algo AES256 \
        --output "${ARCHIVE_PATH}.gpg" \
        "${ARCHIVE_PATH}" || {
        error "GPG-Verschluesselung fehlgeschlagen"
        rm -rf "${BACKUP_PATH}"
        exit 1
    }

    # Unverschluesseltes Archiv sicher loeschen
    rm "${ARCHIVE_PATH}"
    FINAL_FILE="${ARCHIVE_PATH}.gpg"
    log "Backup verschluesselt: ${FINAL_FILE}"
else
    FINAL_FILE="${ARCHIVE_PATH}"
    log "WARNUNG: Backup ist NICHT verschluesselt."
    log "         Setzen Sie GPG_PASSPHRASE fuer verschluesselte Backups."
    log "         Beispiel: GPG_PASSPHRASE='sicheres-pw' ./scripts/backup.sh"
fi

# ============== CHECKSUMME ERSTELLEN ==============

log "Erstelle SHA-256-Checksumme..."
sha256sum "${FINAL_FILE}" > "${BACKUP_PATH}/checksums.sha256"
log "Checksumme: ${BACKUP_PATH}/checksums.sha256"

# ============== BACKUP-METADATEN ERSTELLEN ==============

cat > "${BACKUP_PATH}/backup-info.txt" <<EOF
SentinelAI Box Backup
=====================
Erstellt am: $(date '+%d.%m.%Y %H:%M:%S %Z')
Hostname:    $(hostname)
Quellpfad:   ${DATA_DIR}
Archiv:      $(basename "${FINAL_FILE}")
Verschluesselt: $([ -n "${GPG_PASSPHRASE:-}" ] && echo "Ja (AES-256)" || echo "Nein")

DSGVO-Hinweis:
Dieses Backup enthaelt moeglicherweise personenbezogene Daten.
Aufbewahrung: gemaess HGB §257 / AO §147 (max. 10 Jahre)
Zugriffsbeschraenkung: Nur authorisierte Personen
Loeschung: Nach Ablauf der Aufbewahrungsfrist sicher vernichten
EOF

# ============== ALTE BACKUPS LOESCHEN (Retention) ==============

log "Pruefte auf abgelaufene Backups (aelter als ${RETENTION_DAYS} Tage)..."
DELETED_COUNT=0

if [ -d "${BACKUP_DIR}" ]; then
    while IFS= read -r -d '' old_backup; do
        if [ "${old_backup}" != "${BACKUP_PATH}" ]; then
            log "Loesche abgelaufenes Backup: $(basename "${old_backup}")"
            rm -rf "${old_backup}"
            DELETED_COUNT=$((DELETED_COUNT + 1))
        fi
    done < <(find "${BACKUP_DIR}" -maxdepth 1 -type d -mtime "+${RETENTION_DAYS}" -print0 2>/dev/null)
fi

if [ "${DELETED_COUNT}" -gt 0 ]; then
    log "${DELETED_COUNT} abgelaufene Backup(s) geloescht"
fi

# ============== ABSCHLUSS ==============

log "=== Backup abgeschlossen ==="
log "Speicherort: ${BACKUP_PATH}"
log "Dateien:"
ls -lh "${BACKUP_PATH}" | tail -n +2 | while read -r line; do
    log "  ${line}"
done

# Pruefe verfuegbaren Speicherplatz
AVAILABLE=$(df -h "${BACKUP_DIR}" | tail -1 | awk '{print $4}')
log "Verfuegbarer Speicherplatz: ${AVAILABLE}"

exit 0
