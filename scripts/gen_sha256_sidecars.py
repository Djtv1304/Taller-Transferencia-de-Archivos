#!/usr/bin/env python3
import hashlib
import os
import sys


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1_048_576), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if len(sys.argv) < 2:
        print("Uso: gen_sha256_sidecars.py <file1.csv> [file2.csv ...]")
        sys.exit(2)
    for p in sys.argv[1:]:
        if not os.path.isfile(p):
            print(f"Skip no-file: {p}")
            continue
        if not p.lower().endswith(".csv"):
            print(f"Skip non-csv: {p}")
            continue
        h = sha256_file(p)
        sha = p + ".sha256"
        with open(sha, "w", encoding="utf-8") as f:
            f.write(f"{h}  {os.path.basename(p)}\n")
        print(f"Wrote {sha}")


if __name__ == "__main__":
    main()

