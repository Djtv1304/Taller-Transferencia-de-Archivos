from __future__ import annotations

import hashlib
import os
from typing import Iterable


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_siniestro_id(source_name: str, numero_poliza: str, monto: str, fecha: str, descripcion: str) -> str:
    base = os.path.basename(source_name)
    raw = f"{base}|{numero_poliza}|{monto}|{fecha}|{descripcion}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:12]


def make_sha256_sidecar_line(hex_digest: str, filename: str) -> str:
    return f"{hex_digest}  {os.path.basename(filename)}\n"

