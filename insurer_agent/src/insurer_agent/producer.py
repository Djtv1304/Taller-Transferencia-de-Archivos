from __future__ import annotations

import io
import os
import posixpath
import time
from typing import Tuple

import pandas as pd

from .config import Settings
from .logging_utils import setup_logging
from .schemas import ClaimsSchema
from .sftp_client import sftp_connect_with_retry
from .utils import sha256_bytes, make_sha256_sidecar_line


def produce_and_upload_claims(settings: Settings, fixtures_path: str) -> Tuple[str, str]:
    """
    Lee fixtures (CSV) y publica CLAIMS_*.csv y su .sha256 en /insurer/outgoing (remoto).
    Sube de forma atómica usando rename remoto (.part -> final).
    Devuelve (remote_csv_path, remote_sha_path).
    """
    logger = setup_logging(settings.log_file)
    os.makedirs(settings.local_work_dir, exist_ok=True)

    t0 = time.perf_counter()
    df = pd.read_csv(fixtures_path)
    ClaimsSchema.validate(df, lazy=True)

    buf = io.StringIO()
    df.to_csv(buf, index=False)
    csv_bytes = buf.getvalue().encode("utf-8")
    checksum = sha256_bytes(csv_bytes)

    ts = int(time.time())
    csv_name = f"CLAIMS_{ts}.csv"
    sha_name = f"{csv_name}.sha256"
    remote_csv = posixpath.join(settings.remote_outgoing, csv_name)
    remote_sha = posixpath.join(settings.remote_outgoing, sha_name)

    logger.info("Publicando %s (%d bytes)", csv_name, len(csv_bytes))

    with sftp_connect_with_retry(
        settings.sftp_host,
        settings.sftp_port,
        settings.sftp_user,
        settings.sftp_key_path,
        settings.retries,
        settings.backoff_base,
        settings.backoff_max,
    ) as conn:
        conn.put_atomic(csv_bytes, remote_csv)
        conn.put_atomic(make_sha256_sidecar_line(checksum, csv_name).encode("utf-8"), remote_sha)

    elapsed = time.perf_counter() - t0
    logger.info("Publicado: %s y %s (%.3fs)", remote_csv, remote_sha, elapsed)
    return remote_csv, remote_sha
