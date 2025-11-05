#!/usr/bin/env bash
set -euo pipefail

SYSTEMD_DIR="/etc/systemd/system"

install_unit() {
  local f="$1"
  install -m 0644 -D "$f" "$SYSTEMD_DIR/$(basename "$f")"
}

install_unit systemd/insurer-produce.service
install_unit systemd/insurer-produce.timer
install_unit systemd/insurer-ingest.service
install_unit systemd/insurer-ingest.timer
install_unit systemd/consultant-process.service
install_unit systemd/consultant-process.timer

systemctl daemon-reload
systemctl enable --now insurer-produce.timer insurer-ingest.timer consultant-process.timer
echo "Instalados y habilitados timers. Configure /etc/insurer_agent.env y /etc/consultant_agent.env."

