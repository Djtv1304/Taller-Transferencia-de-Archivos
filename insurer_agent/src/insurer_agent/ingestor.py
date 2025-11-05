from __future__ import annotations

import os
import posixpath
from typing import List, Tuple

import pandas as pd
import io
import time

from .config import Settings
from .logging_utils import setup_logging
from .schemas import ResultsSchema
from .sftp_client import sftp_connect_with_retry
from .utils import sha256_bytes


def _parse_sidecar(text: str) -> Tuple[str, str]:
    # Formato estilo sha256sum: "<hex>  <filename>"
    parts = text.strip().split()
    if len(parts) < 2:
        raise ValueError("Sidecar inválido")
    return parts[0], parts[-1]


def ingest_results(settings: Settings) -> List[str]:
    """
    Descarga resultados desde /insurer/incoming, valida checksum+schema, ingesta (CSV append),
    y mueve remoto a processed/ o error/ según corresponda. Devuelve lista de procesados OK.
    """
    logger = setup_logging(settings.log_file)
    os.makedirs(settings.local_work_dir, exist_ok=True)
    local_ingested = os.path.join(settings.local_work_dir, "results_log.csv")
    processed: List[str] = []

    t0 = time.perf_counter()
    with sftp_connect_with_retry(
        settings.sftp_host,
        settings.sftp_port,
        settings.sftp_user,
        settings.sftp_key_path,
        settings.retries,
        settings.backoff_base,
        settings.backoff_max,
    ) as conn:
        # Listar candidatos
        entries = conn.sftp.listdir_attr(settings.remote_incoming)
        result_basenames = [e.filename for e in entries if e.filename.endswith(".csv")]
        for base in result_basenames:
            r_csv = posixpath.join(settings.remote_incoming, base)
            r_sha = r_csv + ".sha256"
            try:
                csv_bytes = conn.read_bytes(r_csv)
                sha_text = conn.read_bytes(r_sha).decode("utf-8")
                hex_expected, fname = _parse_sidecar(sha_text)
                if fname != os.path.basename(r_csv):
                    raise ValueError("Filename en sidecar no coincide")
                if sha256_bytes(csv_bytes) != hex_expected:
                    raise ValueError("Checksum inválido")

                # Validar schema
                df = pd.read_csv(io.BytesIO(csv_bytes))
                ResultsSchema.validate(df, lazy=True)

                # Ingestar (append CSV local)
                write_header = not os.path.exists(local_ingested)
                df.to_csv(local_ingested, mode="a", header=write_header, index=False)

                # Mover remoto a processed/
                dst = posixpath.join(settings.remote_processed, os.path.basename(r_csv))
                dst_sha = dst + ".sha256"
                conn.sftp.rename(r_csv, dst)
                # sidecar también
                try:
                    conn.sftp.rename(r_sha, dst_sha)
                except Exception:
                    pass

                processed.append(base)
                logger.info("Procesado OK: %s", base)
            except Exception as e:  # mover a error/
                logger.error("Error procesando %s: %s", base, e)
                try:
                    err_dst = posixpath.join(settings.remote_error, os.path.basename(r_csv))
                    err_dst_sha = err_dst + ".sha256"
                    conn.sftp.rename(r_csv, err_dst)
                    try:
                        conn.sftp.rename(r_sha, err_dst_sha)
                    except Exception:
                        pass
                except Exception:
                    logger.error("No se pudo mover a error/: %s", base)

    elapsed = time.perf_counter() - t0
    logger.info("Ingesta completada: %d archivos (%.3fs)", len(processed), elapsed)
    return processed
