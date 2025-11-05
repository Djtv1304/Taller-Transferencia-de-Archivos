SFTP y aplicación: monitoreo y logs

SFTP (OpenSSH)
- Config: `Subsystem sftp internal-sftp -f AUTHPRIV -l VERBOSE` en `sshd_config`.
- Ubicación de logs (según distro):
  - Debian/Ubuntu: `/var/log/auth.log`
  - RHEL/CentOS/Rocky: `/var/log/secure`
- Comandos útiles:
  - `journalctl -u ssh -S today`
  - `grep sftp /var/log/auth.log`
  - `ss -tnp | grep :22` (ver puerto 22)

Eventos esperados (ejemplos)
- Conexiones: Accepted publickey for <user>
- Operaciones SFTP (VERBOSE): open, close, rename, realpath, stat, etc.

Aplicación (scripts)
- Logs locales en `logs/consultant.log`, `logs/insurer.log` y variantes `.ps1.log`.
- Contenido: timestamps ISO8601, inicio/fin de ciclos, errores de SFTP, conteos de archivos.

Rotación de logs
- Linux: usar `logrotate` (ej. `/etc/logrotate.d/sftp-app` apuntando a `logs/*.log`).
- Windows: Programador de tareas + truncado semanal (o usar herramientas de rotación).

Alarmas mínimas
- Fallo de conexión SFTP (>3 consecutivos).
- Crecimiento anómalo en `incoming` sin consumo (>N archivos por >X horas).

