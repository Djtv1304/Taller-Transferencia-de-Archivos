import pandas as pd
import pandera as pa

from consultant_agent.schemas import ClaimsSchema, ResultsSchema


def test_claims_schema_ok():
    df = pd.read_csv("insurer_agent/fixtures/claims_valid.csv")
    ClaimsSchema.validate(df, lazy=True)


def test_results_schema_ok():
    df = pd.read_csv("insurer_agent/fixtures/results_valid.csv")
    ResultsSchema.validate(df, lazy=True)

