Seguridad y auditoría

SSH (claves ed25519)
- Generar claves (en Seguros/Consultora):
  - `ssh-keygen -t ed25519 -a 100 -f ~/.ssh/id_ed25519 -C insurer@onprem`
  - `ssh-keygen -t ed25519 -a 100 -f ~/.ssh/id_ed25519 -C consultant@onprem`
- Instalar claves públicas en el servidor SFTP:
  - Insurer → `/etc/ssh/authorized_keys/insurer`
  - Consultant → `/etc/ssh/authorized_keys/consultant`

OpenSSH (endurecimiento)
- Deshabilitar contraseñas: `PasswordAuthentication no`.
- Forzar `internal-sftp` con `ForceCommand` y `ChrootDirectory`.
- `AllowGroups sftp_insurer sftp_consultant`.
- `X11Forwarding no`, `AllowTcpForwarding no`.
- Logging SFTP VERBOSE: `Subsystem sftp internal-sftp -f AUTHPRIV -l VERBOSE`.

Permisos en /sftp (resumen)
- `/sftp` propiedad `root:root` 0755 (requisito chroot).
- `insurer/outgoing` → `insurer:consultant` 2750 (escribe insurer, lee consultant).
- `insurer/incoming` → `insurer:consultant` 2770 (escribe consultant, lee insurer).
- `consultant/*` → `consultant:consultant` 2770 (uso interno consultora).

Logs y retención
- SFTP: AUTHPRIV (`/var/log/auth.log` o `/var/log/secure`).
- Aplicación: `logs/*.log` con RotatingFileHandler (2MB, 5 backups). Rotar con logrotate si se ejecuta vía systemd/cron.
- Retención: `processed/` 90 días, `error/` 180 días, `archive/` 365 días (ejemplo) — ajustar según política.

Auditoría (ejemplos)
- Accesos SFTP por usuario: `grep 'Accepted publickey for' /var/log/auth.log`.
- Operaciones SFTP: `grep -E 'sftp-server|internal-sftp' /var/log/auth.log`.
- Correlación de archivos: usar `siniestro_id` y nombre de fichero CLAIMS/RESULTS.

Manejo de errores
- Checksum inválido: mover a `error/` y alertar (ej. mail/SIEM).
- Schema inválido: idem.
- Reintentos: backoff exponencial hasta N (configurable en .env).

