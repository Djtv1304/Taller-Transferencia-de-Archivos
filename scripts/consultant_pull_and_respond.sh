#!/usr/bin/env bash
set -euo pipefail

# Pull de reclamos (Seguros) y push de respuestas (Consultora) por SFTP.
# Requisitos: binario `sftp`, Python3. Ejecutar en host de Consultora.

SFTP_HOST=${SFTP_HOST:-"127.0.0.1"}
SFTP_PORT=${SFTP_PORT:-"22"}
SFTP_USER=${SFTP_USER:-"consultant"}
SFTP_KEY=${SFTP_KEY:-"$HOME/.ssh/id_ed25519"}
REMOTE_ROOT=${REMOTE_ROOT:-"/"} # raíz del chroot

LOG_DIR=${LOG_DIR:-"logs"}
LOG_FILE="$LOG_DIR/consultant.log"
WORK_DIR=${WORK_DIR:-"work/consultant"}
CLAIMS_DIR="$WORK_DIR/claims"
RESP_DIR="$WORK_DIR/responses"
LEDGER="$WORK_DIR/.processed.claims"

mkdir -p "$LOG_DIR" "$CLAIMS_DIR" "$RESP_DIR"
touch "$LEDGER"

ts() { date +"%Y-%m-%dT%H:%M:%S%z"; }
log() { echo "[$(ts)] $*" | tee -a "$LOG_FILE" >&2; }

remote_insurer_out="$REMOTE_ROOT/insurer/outgoing"
remote_insurer_in="$REMOTE_ROOT/insurer/incoming"
remote_consult_out="$REMOTE_ROOT/consultant/outgoing"

log "Inicio ciclo: pull reclamos desde $SFTP_HOST:$remote_insurer_out"

# Descarga todos los CSV a staging local (simple). Optimizaciones posibles: ledger remoto/procesados.
cat >"$WORK_DIR/sftp_pull_insurer.batch" <<EOF
cd $remote_insurer_out
lcd $CLAIMS_DIR
mget -p *.csv
EOF

if ! sftp -i "$SFTP_KEY" -P "$SFTP_PORT" -b "$WORK_DIR/sftp_pull_insurer.batch" "$SFTP_USER@$SFTP_HOST" >>"$LOG_FILE" 2>&1; then
  log "ERROR: Falló SFTP pull de reclamos"
  exit 1
fi

new_count=0
for f in "$CLAIMS_DIR"/*.csv; do
  [ -e "$f" ] || continue
  base=$(basename "$f")
  if grep -Fxq "$base" "$LEDGER"; then
    continue
  fi
  out="$RESP_DIR/response_$base"
  log "Procesando $base → $(basename "$out")"
  if ! python3 scripts/consultant_validate.py "$f" "$out" >>"$LOG_FILE" 2>&1; then
    log "ERROR: Falló validación para $base"
    continue
  fi
  # Subir respuesta a ambos destinos remotos
  cat >"$WORK_DIR/sftp_push_response.batch" <<EOF
cd $remote_consult_out
put "$out"
cd $remote_insurer_in
put "$out"
EOF
  if ! sftp -i "$SFTP_KEY" -P "$SFTP_PORT" -b "$WORK_DIR/sftp_push_response.batch" "$SFTP_USER@$SFTP_HOST" >>"$LOG_FILE" 2>&1; then
    log "ERROR: Falló SFTP push de respuesta para $base"
    continue
  fi
  echo "$base" >>"$LEDGER"
  new_count=$((new_count+1))
done

log "Ciclo completado. Nuevos procesados: $new_count"

