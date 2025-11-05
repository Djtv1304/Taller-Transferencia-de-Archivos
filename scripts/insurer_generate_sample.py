#!/usr/bin/env python3
"""
Genera un CSV de reclamos de ejemplo con esquema:
numero_poliza,monto_reclamo,fecha_siniestro(YYYY-MM-DD),descripcion

Salida: samples/insurer/claims_<timestamp>.csv
"""

import csv
import os
import time
from datetime import date

SAMPLES = [
    ("POL-001", 950.75, "Daño en parabrisas"),
    ("POL-002", 10500.00, "Pérdida total"),
    ("POL-003", 4800.00, "Choque leve"),
]


def main():
    os.makedirs("samples/insurer", exist_ok=True)
    fname = f"samples/insurer/claims_{int(time.time())}.csv"
    with open(fname, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["numero_poliza", "monto_reclamo", "fecha_siniestro", "descripcion"])
        today = date.today().isoformat()
        for pol, monto, desc in SAMPLES:
            w.writerow([pol, f"{monto:.2f}", today, desc])
    print(fname)


if __name__ == "__main__":
    main()

