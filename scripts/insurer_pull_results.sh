#!/usr/bin/env bash
set -euo pipefail

# Pull de respuestas desde /sftp/insurer/incoming por SFTP (ejecutar en host de Seguros).

SFTP_HOST=${SFTP_HOST:-"127.0.0.1"}
SFTP_PORT=${SFTP_PORT:-"22"}
SFTP_USER=${SFTP_USER:-"insurer"}
SFTP_KEY=${SFTP_KEY:-"$HOME/.ssh/id_ed25519"}
REMOTE_ROOT=${REMOTE_ROOT:-"/"}

LOG_DIR=${LOG_DIR:-"logs"}
LOG_FILE="$LOG_DIR/insurer.log"
WORK_DIR=${WORK_DIR:-"work/insurer"}
IN_DIR="$WORK_DIR/incoming"
ARCHIVE_LOCAL="$WORK_DIR/archived"

mkdir -p "$LOG_DIR" "$IN_DIR" "$ARCHIVE_LOCAL"

ts() { date +"%Y-%m-%dT%H:%M:%S%z"; }
log() { echo "[$(ts)] $*" | tee -a "$LOG_FILE" >&2; }

remote_in="$REMOTE_ROOT/insurer/incoming"
remote_processed="$REMOTE_ROOT/insurer/processed"

log "Inicio pull de respuestas desde $SFTP_HOST:$remote_in"

# Descargar respuestas nuevas (simple: descarga todo). Luego mover remoto a processed/.
cat >"$WORK_DIR/sftp_pull_results.batch" <<EOF
cd $remote_in
lcd $IN_DIR
mget -p *.csv
EOF

if ! sftp -i "$SFTP_KEY" -P "$SFTP_PORT" -b "$WORK_DIR/sftp_pull_results.batch" "$SFTP_USER@$SFTP_HOST" >>"$LOG_FILE" 2>&1; then
  log "ERROR: Falló SFTP pull de respuestas"
  exit 1
fi

# Mover remoto a processed/ para evitar reprocesos
tmpbat="$WORK_DIR/sftp_move_processed.batch"
echo "cd $remote_in" >"$tmpbat"
for f in "$IN_DIR"/*.csv; do
  [ -e "$f" ] || continue
  base=$(basename "$f")
  echo "rename $remote_in/$base $remote_processed/$base" >>"$tmpbat"
done

if ! sftp -i "$SFTP_KEY" -P "$SFTP_PORT" -b "$tmpbat" "$SFTP_USER@$SFTP_HOST" >>"$LOG_FILE" 2>&1; then
  log "ADVERTENCIA: No se pudieron mover archivos a processed/ (revisar permisos)"
else
  log "Archivos remotos movidos a $remote_processed"
fi

log "Pull completado. Archivos locales en $IN_DIR"

