from __future__ import annotations

import argparse
import os
import sys

from .config import load_settings
from .producer import produce_and_upload_claims
from .ingestor import ingest_results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="insurer_agent")
    parser.add_argument("command", choices=["produce-claims", "ingest-results"])
    parser.add_argument("--env", dest="env_path", default=None, help="Ruta a .env")
    parser.add_argument("--fixtures", dest="fixtures", default="insurer_agent/fixtures/claims_valid.csv")
    args = parser.parse_args(argv)

    settings = load_settings(args.env_path)
    os.makedirs(os.path.dirname(settings.log_file) or ".", exist_ok=True)

    if args.command == "produce-claims":
        produce_and_upload_claims(settings, args.fixtures)
        return 0
    if args.command == "ingest-results":
        ingest_results(settings)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
