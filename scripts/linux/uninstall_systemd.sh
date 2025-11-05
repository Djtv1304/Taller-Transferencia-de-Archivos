#!/usr/bin/env bash
set -euo pipefail

systemctl disable --now insurer-produce.timer insurer-ingest.timer consultant-process.timer || true
rm -f /etc/systemd/system/insurer-produce.service
rm -f /etc/systemd/system/insurer-produce.timer
rm -f /etc/systemd/system/insurer-ingest.service
rm -f /etc/systemd/system/insurer-ingest.timer
rm -f /etc/systemd/system/consultant-process.service
rm -f /etc/systemd/system/consultant-process.timer
systemctl daemon-reload
echo "Timers/units desinstalados."

