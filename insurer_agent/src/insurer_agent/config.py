from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    sftp_host: str
    sftp_port: int
    sftp_user: str
    sftp_key_path: str
    remote_root: str
    remote_outgoing: str
    remote_incoming: str
    remote_processed: str
    remote_error: str
    local_work_dir: str
    log_file: str
    retries: int
    backoff_base: float
    backoff_max: float


def load_settings(env_path: str | None = None) -> Settings:
    load_dotenv(env_path)
    return Settings(
        sftp_host=os.getenv("SFTP_HOST", "127.0.0.1"),
        sftp_port=int(os.getenv("SFTP_PORT", "22")),
        sftp_user=os.getenv("SFTP_USER", "insurer"),
        sftp_key_path=os.getenv("SFTP_KEY_PATH", os.path.expanduser("~/.ssh/id_ed25519")),
        remote_root=os.getenv("REMOTE_ROOT", "/"),
        remote_outgoing=os.getenv("REMOTE_OUTGOING", "/insurer/outgoing"),
        remote_incoming=os.getenv("REMOTE_INCOMING", "/insurer/incoming"),
        remote_processed=os.getenv("REMOTE_PROCESSED", "/insurer/processed"),
        remote_error=os.getenv("REMOTE_ERROR", "/insurer/error"),
        local_work_dir=os.getenv("LOCAL_WORK_DIR", "work/insurer_agent"),
        log_file=os.getenv("LOG_FILE", "logs/insurer_agent.log"),
        retries=int(os.getenv("RETRIES", "4")),
        backoff_base=float(os.getenv("BACKOFF_BASE", "1.0")),
        backoff_max=float(os.getenv("BACKOFF_MAX", "10.0")),
    )

