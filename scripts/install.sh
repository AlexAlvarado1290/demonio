#!/bin/bash
set -euo pipefail

APP_USER="monitord"
APP_GROUP="monitord"
APP_BIN="/usr/local/bin/monitord.py"
APP_CONFIG_DIR="/etc/monitord"
APP_CONFIG_FILE="$APP_CONFIG_DIR/config.conf"
APP_LOG_DIR="/var/log/monitord"
APP_LOG_FILE="$APP_LOG_DIR/monitord.log"
SERVICE_FILE="/etc/systemd/system/monitord.service"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SRC_PY="$REPO_ROOT/src/monitord.py"
SRC_CONFIG="$REPO_ROOT/config/config.conf"
SRC_SERVICE="$REPO_ROOT/systemd/monitord.service"

log() {
  echo "[install] $1"
}

if [[ "$EUID" -ne 0 ]]; then
  echo "Este script debe ejecutarse con sudo." >&2
  exit 1
fi

for file in "$SRC_PY" "$SRC_CONFIG" "$SRC_SERVICE"; do
  if [[ ! -f "$file" ]]; then
    echo "No se encontró el archivo requerido: $file" >&2
    exit 1
  fi
done

log "Actualizando repositorios e instalando dependencias..."
apt-get update
apt-get install -y python3 python3-psutil mailutils

log "Creando usuario del sistema si no existe..."
if ! id "$APP_USER" >/dev/null 2>&1; then
  useradd --system --user-group --no-create-home --shell /usr/sbin/nologin "$APP_USER"
fi

log "Creando directorios de configuración y logs..."
mkdir -p "$APP_CONFIG_DIR"
mkdir -p "$APP_LOG_DIR"

log "Copiando binario principal..."
install -m 755 -o root -g root "$SRC_PY" "$APP_BIN"

log "Copiando archivo de configuración..."
install -m 640 -o root -g "$APP_GROUP" "$SRC_CONFIG" "$APP_CONFIG_FILE"

log "Preparando directorio y archivo de logs..."
touch "$APP_LOG_FILE"
chown "$APP_USER:$APP_GROUP" "$APP_LOG_DIR" "$APP_LOG_FILE"
chmod 750 "$APP_LOG_DIR"
chmod 640 "$APP_LOG_FILE"

log "Instalando unidad systemd..."
install -m 644 -o root -g root "$SRC_SERVICE" "$SERVICE_FILE"

log "Recargando systemd..."
systemctl daemon-reload

log "Habilitando e iniciando servicio..."
systemctl enable monitord
systemctl restart monitord

log "Estado final del servicio:"
systemctl --no-pager --full status monitord || true

log "Instalación completada correctamente."
