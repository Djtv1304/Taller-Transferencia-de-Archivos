# Integración On-Premise de Reclamos vía CSV sobre SFTP

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![Status](https://img.shields.io/badge/status-internal-green)

Integración on‑premise basada en intercambio de archivos (CSV + checksum SHA‑256) sobre SFTP entre:
- Seguros (productor/consumidor) y
- Consultora (validadora/productora de resultados),

sin nube ni APIs. El diseño prioriza simplicidad operativa, seguridad y auditabilidad.

## Tabla de contenidos
- [Arquitectura](#arquitectura)
- [Esquemas CSV](#esquemas-csv)
- [Flujos de punta a punta](#flujos-de-punta-a-punta)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Puesta en marcha](#puesta-en-marcha)
  - [Requisitos](#requisitos)
  - [Instalación](#instalación)
  - [Variables de entorno](#variables-de-entorno)
  - [Uso (CLI)](#uso-cli)
  - [Automatización (systemd / Windows)](#automatización-systemd--windows)
  - [Docker (opcional)](#docker-opcional)
- [Seguridad](#seguridad)
- [Monitoreo](#monitoreo)
- [Pruebas](#pruebas)
- [Scripts útiles](#scripts-útiles)
- [Licencia](#licencia)

## Arquitectura

```
Seguros (insurer_agent)             Servidor SFTP (OpenSSH)               Consultora (consultant_agent)
----------------------              -------------------------             -----------------------------
fixtures -> CLAIMS_*.csv  --SFTP-->  /insurer/outgoing    <--pull copy--   /consultant/incoming -> valida schema+sha
                                     /insurer/incoming     <--push------   /consultant/outgoing: RESULTS_*.csv (+sha)
ingesta RESULTS_*  <--------SFTP-----
```

- Servidor SFTP central (OpenSSH) con chroot a `/sftp` y `internal-sftp`.
- Cuentas técnicas: `insurer` (Seguros) y `consultant` (Consultora) con autenticación por llave SSH, sin shell.
- Grupos dedicados: `sftp_insurer` y `sftp_consultant` para aplicar políticas por grupo.
- Árbol remoto (chroot `/sftp`):
  - `/sftp/insurer/outgoing` (Seguros publica reclamos; lectura por Consultora)
  - `/sftp/insurer/incoming` (Consultora deposita respuestas; lectura por Seguros)
  - `/sftp/consultant/incoming|outgoing|processed|error` (ciclo de vida en Consultora)

## Esquemas CSV

- Reclamos (Seguros → Consultora):
  - `numero_poliza,monto_reclamo,fecha_siniestro(YYYY-MM-DD),descripcion`
- Respuestas (Consultora → Seguros):
  - `siniestro_id,numero_poliza,aprobado{TRUE|FALSE},motivo` (motivo opcional)

Clave de correlación: `siniestro_id` se calcula de forma determinística (SHA‑256 truncado) combinando nombre del archivo fuente y columnas de la fila. Evita modificar el esquema de origen y permite trazabilidad robusta.

## Flujos de punta a punta

1) Seguros publica reclamos en `/sftp/insurer/outgoing` (CSV + `.sha256`).
2) Consultora sincroniza a `/consultant/incoming`, valida schema y checksum, y genera `RESULTS_*.csv` (+ sidecar `.sha256`) en `/consultant/outgoing`.
3) Opcionalmente, Consultora empuja el mismo resultado a `/insurer/incoming`.
4) Seguros ingesta resultados desde `/insurer/incoming` y mueve procesados a `processed/`.

## Estructura del repositorio

```
consultant_agent/        # Agente de Consultora (Python)
  ├─ src/consultant_agent/
  │  ├─ cli.py           # Comandos: sync | process
  │  ├─ config.py        # Settings por .env
  │  ├─ processor.py     # Sincroniza, valida y produce RESULTS_*
  │  ├─ sftp_client.py   # Conexión SFTP con backoff
  │  └─ schemas.py       # Pandera schemas
  └─ .env.example        # Variables de entorno de ejemplo

insurer_agent/           # Agente de Seguros (Python)
  ├─ src/insurer_agent/
  │  ├─ cli.py           # Comandos: produce-claims | ingest-results
  │  ├─ producer.py      # Publica CLAIMS_*
  │  ├─ ingestor.py      # Ingresa RESULTS_*
  │  └─ schemas.py       # Pandera schemas
  └─ .env.example

config/sshd_config.example      # Plantilla endurecida de OpenSSH (SFTP only + chroot)
infra/setup_sftp_linux.sh       # Crea usuarios, grupos y árbol /sftp con permisos mínimos
systemd/*.service|*.timer       # Unidades y timers de systemd (cada 5 min)
scripts/                        # Scripts Linux/Windows y utilitarios
docs/                           # Runbook, monitoreo y seguridad
```

## Puesta en marcha

### Requisitos
- Python 3.12+
- OpenSSH en el servidor (sshd) con `internal-sftp` y chroot a `/sftp`
- Acceso por llave SSH para usuarios `insurer` y `consultant`

### Instalación

Opción rápida con Makefile:

```
make setup    # instala dependencias y ambos paquetes en editable
make test     # ejecuta tests
```

Instalación manual:

```
pip install -U pip
pip install -e ./insurer_agent -e ./consultant_agent
pip install black ruff pytest
```

Preparar servidor SFTP (Linux):

```
sudo cp config/sshd_config.example /etc/ssh/sshd_config   # revisar/merge según distro
sudo systemctl restart sshd && systemctl status sshd
sudo bash infra/setup_sftp_linux.sh
# Instalar llaves públicas en:
#   /etc/ssh/authorized_keys/insurer
#   /etc/ssh/authorized_keys/consultant
```

### Variables de entorno

Copiar y ajustar las plantillas:

- `insurer_agent/.env.example`
- `consultant_agent/.env.example`

Ejemplo (Seguros):

```
SFTP_HOST=127.0.0.1
SFTP_PORT=22
SFTP_USER=insurer
SFTP_KEY_PATH=~/.ssh/id_ed25519
REMOTE_OUTGOING=/insurer/outgoing
REMOTE_INCOMING=/insurer/incoming
REMOTE_PROCESSED=/insurer/processed
REMOTE_ERROR=/insurer/error
LOCAL_WORK_DIR=work/insurer_agent
LOG_FILE=logs/insurer_agent.log
RETRIES=4
BACKOFF_BASE=1.0
BACKOFF_MAX=10.0
```

Ejemplo (Consultora):

```
SFTP_HOST=127.0.0.1
SFTP_PORT=22
SFTP_USER=consultant
SFTP_KEY_PATH=~/.ssh/id_ed25519
REMOTE_INSURER_OUT=/insurer/outgoing
REMOTE_INSURER_IN=/insurer/incoming
REMOTE_CONSULTANT_IN=/consultant/incoming
REMOTE_CONSULTANT_OUT=/consultant/outgoing
REMOTE_CONSULTANT_PROCESSED=/consultant/processed
REMOTE_CONSULTANT_ERROR=/consultant/error
LOCAL_WORK_DIR=work/consultant_agent
LOG_FILE=logs/consultant_agent.log
RETRIES=4
BACKOFF_BASE=1.0
BACKOFF_MAX=10.0
PUSH_TO_INSURER=true
```

### Uso (CLI)

Seguros:

```
python -m insurer_agent.cli produce-claims --env insurer_agent/.env.example \
  --fixtures insurer_agent/fixtures/claims_valid.csv

python -m insurer_agent.cli ingest-results --env insurer_agent/.env.example
```

Consultora:

```
python -m consultant_agent.cli sync --env consultant_agent/.env.example     # sólo sincroniza incoming
python -m consultant_agent.cli process --env consultant_agent/.env.example  # sync + procesa
```

Atajos con Makefile:

```
make run-insurer      # produce + ingesta
make run-consultant   # process (sync + validate + results)
```

### Automatización (systemd / Windows)

Linux (systemd, cada 5 minutos):

```
sudo bash scripts/linux/install_systemd.sh
# Editar /etc/insurer_agent.env y /etc/consultant_agent.env
systemctl list-timers | grep -E 'insurer|consultant'
```

Windows (Programador de tareas):

```
PowerShell -ExecutionPolicy Bypass -File scripts\windows\Register-InsurerTasks.ps1 -EnvFile C:\\etc\\insurer_agent.env
PowerShell -ExecutionPolicy Bypass -File scripts\windows\Register-ConsultantTasks.ps1 -EnvFile C:\\etc\\consultant_agent.env
```

### Docker (opcional)

Se proveen `Dockerfile.insurer` y `Dockerfile.consultant` para ejecutar cada agente:

```
docker build -f Dockerfile.insurer -t insurer-agent .
docker run --rm insurer-agent

docker build -f Dockerfile.consultant -t consultant-agent .
docker run --rm consultant-agent
```

> Nota: monte archivos `.env` y llaves SSH según su entorno si desea producción.

## Seguridad

- Autenticación por llave SSH únicamente (sin contraseñas, sin shell).
- `internal-sftp` + chroot `/sftp` + políticas por grupo (`sftp_insurer`, `sftp_consultant`).
- Permisos mínimos por ruta: escritura/lectura segregadas entre `incoming`, `outgoing`, `processed`, `error`.

Plantilla recomendada: `config/sshd_config.example` (incluye logging `VERBOSE` para SFTP).

## Monitoreo

Guías en `docs/monitoring.md` y `docs/runbook.md`.
- SFTP (OpenSSH): logs en `AUTHPRIV` (`/var/log/auth.log` o `/var/log/secure`).
- Agentes: logs rotativos en `logs/*.log` (2MB, 5 backups).

## Pruebas

```
pytest
```

Incluye validaciones de schemas (Pandera) y utilitarios (checksum, backoff).

## Scripts útiles

- `scripts/insurer_generate_sample.py` — genera CSVs de ejemplo de reclamos.
- `scripts/consultant_validate.py` — valida un CSV de reclamos y produce la respuesta.
- `scripts/consultant_pull_and_respond.sh` — ciclo completo en Consultora usando `sftp` CLI.
- `scripts/insurer_pull_results.sh` — pull de resultados en Seguros usando `sftp` CLI.

## Licencia

No especificada. Defina una licencia para el repositorio según su política (por ejemplo, MIT, Apache‑2.0 o uso interno).

