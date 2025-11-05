from __future__ import annotations

import io
import os
import posixpath
import time
from typing import List

import pandas as pd

from .config import Settings
from .logging_utils import setup_logging
from .schemas import ClaimsSchema, ResultsSchema
from .sftp_client import sftp_connect_with_retry
from .utils import sha256_bytes, make_sha256_sidecar_line, compute_siniestro_id


def _sidecar_parse(text: str) -> tuple[str, str]:
    parts = text.strip().split()
    if len(parts) < 2:
        raise ValueError("Sidecar inválido")
    return parts[0], parts[-1]


def _decide(monto: float) -> tuple[str, str]:
    if monto <= 10000.0:
        return ("TRUE", "")
    return ("FALSE", "Monto excede umbral 10000")


def sync_insurer_out_to_consultant_in(settings: Settings) -> List[str]:
    """Copia archivos de /insurer/outgoing a /consultant/incoming si no existen ya.
    Devuelve lista de archivos copiados (basenames).
    """
    copied: List[str] = []
    with sftp_connect_with_retry(
        settings.sftp_host,
        settings.sftp_port,
        settings.sftp_user,
        settings.sftp_key_path,
        settings.retries,
        settings.backoff_base,
        settings.backoff_max,
    ) as conn:
        out_entries = conn.sftp.listdir_attr(settings.remote_insurer_out)
        insurer_csvs = [e.filename for e in out_entries if e.filename.endswith(".csv")]
        existing = set()
        try:
            in_entries = conn.sftp.listdir_attr(settings.remote_consultant_in)
            existing = {e.filename for e in in_entries}
        except Exception:
            existing = set()
        for base in insurer_csvs:
            if base in existing:
                continue
            src_csv = posixpath.join(settings.remote_insurer_out, base)
            src_sha = src_csv + ".sha256"
            dst_csv = posixpath.join(settings.remote_consultant_in, base)
            dst_sha = dst_csv + ".sha256"
            # Copy as bytes: read and write (no rename across dirs)
            csv_bytes = conn.read_bytes(src_csv)
            sha_bytes = conn.read_bytes(src_sha)
            conn.put_atomic(csv_bytes, dst_csv)
            conn.put_atomic(sha_bytes, dst_sha)
            copied.append(base)
    return copied


def process_incoming(settings: Settings) -> List[str]:
    """Valida reclamos en /consultant/incoming, genera RESULTS_*.csv (+.sha256) en outgoing,
    y mueve reclamos a processed/ o error/. Devuelve basenames procesados OK.
    """
    logger = setup_logging(settings.log_file)
    t0 = time.perf_counter()
    processed: List[str] = []
    with sftp_connect_with_retry(
        settings.sftp_host,
        settings.sftp_port,
        settings.sftp_user,
        settings.sftp_key_path,
        settings.retries,
        settings.backoff_base,
        settings.backoff_max,
    ) as conn:
        entries = conn.sftp.listdir_attr(settings.remote_consultant_in)
        claim_basenames = [e.filename for e in entries if e.filename.endswith(".csv")]
        for base in claim_basenames:
            r_csv = posixpath.join(settings.remote_consultant_in, base)
            r_sha = r_csv + ".sha256"
            try:
                csv_bytes = conn.read_bytes(r_csv)
                sha_text = conn.read_bytes(r_sha).decode("utf-8")
                hex_expected, fname = _sidecar_parse(sha_text)
                if fname != os.path.basename(r_csv):
                    raise ValueError("Filename en sidecar no coincide")
                if sha256_bytes(csv_bytes) != hex_expected:
                    raise ValueError("Checksum inválido")
                df = pd.read_csv(io.BytesIO(csv_bytes))
                ClaimsSchema.validate(df, lazy=True)

                # Construir resultados
                results_rows = []
                for _, row in df.iterrows():
                    aprobado, motivo = _decide(float(row["monto_reclamo"]))
                    sid = compute_siniestro_id(
                        base,
                        str(row.get("numero_poliza", "")),
                        str(row.get("monto_reclamo", "")),
                        str(row.get("fecha_siniestro", "")),
                        str(row.get("descripcion", "")),
                    )
                    results_rows.append(
                        {
                            "siniestro_id": sid,
                            "numero_poliza": row.get("numero_poliza", ""),
                            "aprobado": aprobado,
                            "motivo": motivo,
                        }
                    )
                res_df = pd.DataFrame(results_rows)
                ResultsSchema.validate(res_df, lazy=True)

                ts = int(time.time())
                out_name = f"RESULTS_{ts}_{os.path.splitext(base)[0]}.csv"
                out_csv = posixpath.join(settings.remote_consultant_out, out_name)
                out_sha = out_csv + ".sha256"
                buf = io.StringIO()
                res_df.to_csv(buf, index=False)
                out_bytes = buf.getvalue().encode("utf-8")
                checksum = sha256_bytes(out_bytes)
                conn.put_atomic(out_bytes, out_csv)
                conn.put_atomic(make_sha256_sidecar_line(checksum, out_name).encode("utf-8"), out_sha)

                # Opcional: publicar a /insurer/incoming para consumo inmediato
                if settings.push_to_insurer:
                    ins_csv = posixpath.join(settings.remote_insurer_in, out_name)
                    ins_sha = ins_csv + ".sha256"
                    conn.put_atomic(out_bytes, ins_csv)
                    conn.put_atomic(
                        make_sha256_sidecar_line(checksum, out_name).encode("utf-8"), ins_sha
                    )

                # Mover reclamo a processed/
                dst = posixpath.join(settings.remote_consultant_processed, os.path.basename(r_csv))
                dst_sha = dst + ".sha256"
                conn.sftp.rename(r_csv, dst)
                try:
                    conn.sftp.rename(r_sha, dst_sha)
                except Exception:
                    pass
                logger.info("Procesado OK: %s -> %s", base, out_name)
                processed.append(base)
            except Exception as e:
                logger.error("Error procesando %s: %s", base, e)
                try:
                    err_dst = posixpath.join(settings.remote_consultant_error, os.path.basename(r_csv))
                    err_dst_sha = err_dst + ".sha256"
                    conn.sftp.rename(r_csv, err_dst)
                    try:
                        conn.sftp.rename(r_sha, err_dst_sha)
                    except Exception:
                        pass
                except Exception:
                    logger.error("No se pudo mover a error/: %s", base)
    elapsed = time.perf_counter() - t0
    logger.info("Proceso completado: %d archivos (%.3fs)", len(processed), elapsed)
    return processed
