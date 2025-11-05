#!/usr/bin/env python3
"""
Lee un CSV de reclamos y genera un CSV de respuesta:
siniestro_id,numero_poliza,aprobado{TRUE|FALSE},motivo

Regla de ejemplo: aprobar si monto <= 10000; caso contrario rechazar indicando motivo.

Uso:
  python3 scripts/consultant_validate.py <archivo_reclamos.csv> <archivo_respuesta.csv>
"""

import csv
import sys
from decimal import Decimal, InvalidOperation
from compute_siniestro_id import compute_id


def decide(monto_str: str) -> tuple[str, str]:
    try:
        monto = Decimal(monto_str)
    except (InvalidOperation, ValueError):
        return ("FALSE", "Monto inválido")
    if monto <= Decimal("10000"):
        return ("TRUE", "")
    return ("FALSE", "Monto excede umbral 10000")


def main():
    if len(sys.argv) != 3:
        print("Uso: consultant_validate.py <reclamos.csv> <respuesta.csv>", file=sys.stderr)
        sys.exit(2)
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, newline="", encoding="utf-8") as f_in, \
         open(dst, "w", newline="", encoding="utf-8") as f_out:
        reader = csv.DictReader(f_in)
        fieldnames = ["siniestro_id", "numero_poliza", "aprobado", "motivo"]
        writer = csv.DictWriter(f_out, fieldnames=fieldnames)
        writer.writeheader()
        for row in reader:
            sid = compute_id(src, row)
            aprobado, motivo = decide(row.get("monto_reclamo", ""))
            writer.writerow({
                "siniestro_id": sid,
                "numero_poliza": row.get("numero_poliza", ""),
                "aprobado": aprobado,
                "motivo": motivo,
            })
    print(dst)


if __name__ == "__main__":
    main()

