from __future__ import annotations

import pandera as pa
from pandera import Column, DataFrameSchema


ClaimsSchema = DataFrameSchema(
    {
        "numero_poliza": Column(pa.String, nullable=False),
        "monto_reclamo": Column(pa.Float, nullable=False),
        "fecha_siniestro": Column(pa.String, checks=pa.Check.str_matches(r"^\d{4}-\d{2}-\d{2}$")),
        "descripcion": Column(pa.String, nullable=True),
    },
    coerce=True,
)


ResultsSchema = DataFrameSchema(
    {
        "siniestro_id": Column(pa.String, nullable=False),
        "numero_poliza": Column(pa.String, nullable=False),
        "aprobado": Column(pa.String, checks=pa.Check.isin(["TRUE", "FALSE"])),
        "motivo": Column(pa.String, nullable=True),
    },
    coerce=True,
)

