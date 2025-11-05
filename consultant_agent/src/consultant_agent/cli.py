from __future__ import annotations

import argparse

from .config import load_settings
from .processor import sync_insurer_out_to_consultant_in, process_incoming


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="consultant_agent")
    parser.add_argument("command", choices=["sync", "process"], help="sync or process queue")
    parser.add_argument("--env", dest="env_path", default=None, help="Ruta a .env")
    args = parser.parse_args(argv)

    settings = load_settings(args.env_path)
    if args.command == "sync":
        sync_insurer_out_to_consultant_in(settings)
        return 0
    if args.command == "process":
        sync_insurer_out_to_consultant_in(settings)
        process_incoming(settings)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

