import pandas as pd
import pandera as pa

from insurer_agent.schemas import ClaimsSchema, ResultsSchema


def test_claims_schema_ok():
    df = pd.read_csv("insurer_agent/fixtures/claims_valid.csv")
    ClaimsSchema.validate(df, lazy=True)


def test_claims_schema_fails():
    df = pd.read_csv("insurer_agent/fixtures/claims_invalid_schema.csv")
    try:
        ClaimsSchema.validate(df, lazy=True)
        assert False, "Debe fallar"
    except pa.errors.SchemaErrors:
        pass


def test_results_schema_ok():
    df = pd.read_csv("insurer_agent/fixtures/results_valid.csv")
    ResultsSchema.validate(df, lazy=True)

