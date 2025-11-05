#!/usr/bin/env python3
"""
compute_siniestro_id.py

Genera un ID determinístico por fila a partir del nombre de archivo y los
campos del reclamo. Útil para correlación sin modificar el esquema de origen.

Uso (como librería):
    from compute_siniestro_id import compute_id
    sid = compute_id(filename, {
        'numero_poliza': 'ABC123',
        'monto_reclamo': '1000.50',
        'fecha_siniestro': '2025-01-02',
        'descripcion': 'Robo parcial'
    })

Uso (CLI de prueba):
    echo "ABC123,1000.50,2025-01-02,Robo parcial" | \
      python3 scripts/compute_siniestro_id.py sample.csv
"""

import csv
import hashlib
import io
import os
import sys


def compute_id(source_filename: str, row: dict) -> str:
    base = os.path.basename(source_filename or "")
    # Campos en orden fijo
    parts = [
        base,
        row.get('numero_poliza', ''),
        row.get('monto_reclamo', ''),
        row.get('fecha_siniestro', ''),
        row.get('descripcion', ''),
    ]
    raw = "|".join(parts).encode('utf-8')
    h = hashlib.sha256(raw).hexdigest()
    return h[:12]


def _cli():
    if len(sys.argv) < 2:
        print("Uso: compute_siniestro_id.py <nombre_archivo_fuente>", file=sys.stderr)
        sys.exit(2)
    src = sys.argv[1]
    data = sys.stdin.read().strip()
    if not data:
        print("Entrada vacía en stdin", file=sys.stderr)
        sys.exit(1)
    # Permite probar con una sola línea CSV sin cabecera
    buf = io.StringIO("numero_poliza,monto_reclamo,fecha_siniestro,descripcion\n" + data + "\n")
    reader = csv.DictReader(buf)
    for row in reader:
        print(compute_id(src, row))


if __name__ == "__main__":
    _cli()

