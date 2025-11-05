#!/usr/bin/env bash
set -euo pipefail

# setup_sftp_linux.sh
# Prepara un servidor OpenSSH SFTP-only chroot a /sftp con usuarios insurer y consultant.
# Requiere ejecución como root en Linux.

umask 022

groupadd -f sftp_insurer
groupadd -f sftp_consultant

# Crear usuarios de servicio sin shell
create_user() {
  local user="$1"; local sftp_group="$2"
  # Asegurar grupo primario con mismo nombre del usuario
  getent group "$user" >/dev/null 2>&1 || groupadd "$user"
  if ! id "$user" >/dev/null 2>&1; then
    useradd -m -g "$user" -G "$sftp_group" -s /usr/sbin/nologin "$user"
    passwd -l "$user" >/dev/null 2>&1 || true
  else
    usermod -g "$user" -a -G "$sftp_group" -s /usr/sbin/nologin "$user"
  fi
}

create_user insurer sftp_insurer
create_user consultant sftp_consultant

# Rutas de claves autorizadas segregadas por usuario
install -d -m 0755 /etc/ssh/authorized_keys
touch /etc/ssh/authorized_keys/insurer
touch /etc/ssh/authorized_keys/consultant
chown root:root /etc/ssh/authorized_keys/insurer /etc/ssh/authorized_keys/consultant
chmod 0644 /etc/ssh/authorized_keys/insurer /etc/ssh/authorized_keys/consultant

# Árbol chroot (propiedad root, no escribible por otros)
install -d -m 0755 -o root -g root /sftp

# Raíces por organización (propiedad de cada usuario)
for org in insurer consultant; do
  install -d -m 0755 -o "$org" -g "$org" "/sftp/${org}"
done

# Estructura completa y permisos mínimos
# insurer
install -d -m 2770 -o insurer -g insurer   /sftp/insurer/processed
install -d -m 2770 -o insurer -g insurer   /sftp/insurer/error
install -d -m 2770 -o insurer -g insurer   /sftp/insurer/archive

# Seguros publica reclamos → lectura por Consultora (solo lectura grupo)
install -d -m 2750 -o insurer -g consultant /sftp/insurer/outgoing

# Consultora deposita respuestas a Seguros → escritura y lectura por grupo
install -d -m 2770 -o insurer -g consultant /sftp/insurer/incoming

# consultant
install -d -m 2770 -o consultant -g consultant /sftp/consultant/processed
install -d -m 2770 -o consultant -g consultant /sftp/consultant/error
install -d -m 2770 -o consultant -g consultant /sftp/consultant/archive
install -d -m 2770 -o consultant -g consultant /sftp/consultant/incoming
install -d -m 2770 -o consultant -g consultant /sftp/consultant/outgoing

echo "Estructura /sftp creada. Revise config/sshd_config.example y reinicie sshd."
echo "Copie las llaves públicas en /etc/ssh/authorized_keys/{insurer,consultant}."

# Comprobación rápida de permisos
echo
echo "Permisos resultantes:"
namei -l /sftp || ls -lR /sftp
