Runbook: operación y pruebas

Pre-requisitos
- Servidor Linux con OpenSSH (sshd) activo.
- Puesto de Seguros y de Consultora con `sftp` (OpenSSH) y Python 3.
- DNS/Firewall interno habilitando TCP/22 hacia el servidor SFTP.

1) Configurar servidor SFTP
- Copiar `config/sshd_config.example` a `/etc/ssh/sshd_config` (merge si corresponde).
  - Reiniciar servicio: `systemctl restart sshd` y verificar: `systemctl status sshd`.
  - Ejecutar `infra/setup_sftp_linux.sh` como root.
  - Colocar llaves públicas en:
  - `/etc/ssh/authorized_keys/insurer`
  - `/etc/ssh/authorized_keys/consultant`
- Probar acceso sin shell: `sftp -i <key> consultant@<host>` (debería entrar directo al chroot y denegar comandos interactivos de shell).
  - Verificar políticas por grupo: `AllowGroups sftp_insurer sftp_consultant` y bloques `Match Group` con `-d /insurer` y `-d /consultant`.

2) Prueba punta a punta
- En Seguros (microservicio):
  - `python -m insurer_agent.cli produce-claims --env insurer_agent/.env.example --fixtures insurer_agent/fixtures/claims_valid.csv`

- En Consultora (microservicio):
  - `python -m consultant_agent.cli process --env consultant_agent/.env.example`
  - Ver en servidor: `/sftp/consultant/outgoing/RESULTS_*.csv` y `/sftp/insurer/incoming` (si se habilita push).

- En Seguros (microservicio):
  - `python -m insurer_agent.cli ingest-results --env insurer_agent/.env.example`
  - Ver `work/insurer_agent/results_log.csv` con registros ingresados.

3) Programación
- Cron (Consultora): cada 5 min
  `*/5 * * * * SFTP_HOST=<host> SFTP_USER=consultant SFTP_KEY=/path/key bash /ruta/scripts/consultant_pull_and_respond.sh >>/var/log/consultant.cron.log 2>&1`

- Cron (Seguros): cada 5 min
  `*/5 * * * * SFTP_HOST=<host> SFTP_USER=insurer SFTP_KEY=/path/key bash /ruta/scripts/insurer_pull_results.sh >>/var/log/insurer.cron.log 2>&1`

4) Recuperación ante fallos
- Reintentar SFTP: los scripts fallan rápido y registran errores; usar cron para reintentos.
- Duplicados: el lado Consultora mantiene ledger local `.processed.claims` para no reemitir respuestas.
- Limpieza: mover/archivar archivos remotos periódicamente (carpetas `processed/`).

5) Seguridad
- Rotar llaves cada 6-12 meses.
- Restringir `AllowGroups sftponly` y usuarios específicos si aplica.
- Asegurar `/sftp` propiedad root y subcarpetas con permisos según `infra/setup_sftp_linux.sh`.
