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
    remote_insurer_out: str
    remote_consultant_in: str
    remote_consultant_out: str
    remote_consultant_processed: str
    remote_consultant_error: str
    remote_insurer_in: str
    local_work_dir: str
    log_file: str
    retries: int
    backoff_base: float
    backoff_max: float
    push_to_insurer: bool


def load_settings(env_path: str | None = None) -> Settings:
    load_dotenv(env_path)
    return Settings(
        sftp_host=os.getenv("SFTP_HOST", "127.0.0.1"),
        sftp_port=int(os.getenv("SFTP_PORT", "22")),
        sftp_user=os.getenv("SFTP_USER", "consultant"),
        sftp_key_path=os.getenv("SFTP_KEY_PATH", os.path.expanduser("~/.ssh/id_ed25519")),
        remote_root=os.getenv("REMOTE_ROOT", "/"),
        remote_insurer_out=os.getenv("REMOTE_INSURER_OUT", "/insurer/outgoing"),
        remote_insurer_in=os.getenv("REMOTE_INSURER_IN", "/insurer/incoming"),
        remote_consultant_in=os.getenv("REMOTE_CONSULTANT_IN", "/consultant/incoming"),
        remote_consultant_out=os.getenv("REMOTE_CONSULTANT_OUT", "/consultant/outgoing"),
        remote_consultant_processed=os.getenv("REMOTE_CONSULTANT_PROCESSED", "/consultant/processed"),
        remote_consultant_error=os.getenv("REMOTE_CONSULTANT_ERROR", "/consultant/error"),
        local_work_dir=os.getenv("LOCAL_WORK_DIR", "work/consultant_agent"),
        log_file=os.getenv("LOG_FILE", "logs/consultant_agent.log"),
        retries=int(os.getenv("RETRIES", "4")),
        backoff_base=float(os.getenv("BACKOFF_BASE", "1.0")),
        backoff_max=float(os.getenv("BACKOFF_MAX", "10.0")),
        push_to_insurer=os.getenv("PUSH_TO_INSURER", "true").lower() in ("1", "true", "yes"),
    )
