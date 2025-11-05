from __future__ import annotations

import hashlib
import os
from typing import Iterable


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compute_siniestro_id(source_name: str, numero_poliza: str, monto: str, fecha: str, descripcion: str) -> str:
    base = os.path.basename(source_name)
    raw = f"{base}|{numero_poliza}|{monto}|{fecha}|{descripcion}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:12]


def make_sha256_sidecar_line(hex_digest: str, filename: str) -> str:
    return f"{hex_digest}  {os.path.basename(filename)}\n"

