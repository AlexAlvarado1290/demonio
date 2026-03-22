#!/bin/bash
set -euo pipefail

APP_USER="monitord"
APP_BIN="/usr/local/bin/monitord.py"
APP_CONFIG_DIR="/etc/monitord"
APP_LOG_DIR="/var/log/monitord"
SERVICE_FILE="/etc/systemd/system/monitord.service"

log() {
  echo "[uninstall] $1"
}

if [[ "$EUID" -ne 0 ]]; then
  echo "Este script debe ejecutarse con sudo." >&2
  exit 1
fi

log "Deteniendo y deshabilitando servicio..."
systemctl stop monitord 2>/dev/null || true
systemctl disable monitord 2>/dev/null || true

log "Eliminando unidad systemd..."
rm -f "$SERVICE_FILE"
systemctl daemon-reload

log "Eliminando binario, configuración y logs..."
rm -f "$APP_BIN"
rm -rf "$APP_CONFIG_DIR"
rm -rf "$APP_LOG_DIR"

log "Eliminando usuario del sistema si existe..."
if id "$APP_USER" >/dev/null 2>&1; then
  userdel "$APP_USER" || true
fi

log "Desinstalación completada."
