"""Export seeded scenario metadata for independent analysis."""
import argparse
import gzip
import json
from dataclasses import asdict
from pathlib import Path

from aegiscore.research import workload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as artifact:
        with gzip.GzipFile(filename="", mode="wb", fileobj=artifact, mtime=0) as stream:
            for seed in (101, 211, 307):
                for index, case in enumerate(workload(100000, seed), 1):
                    row = {"seed": seed, "case": index, **asdict(case)}
                    stream.write(json.dumps(row, sort_keys=True, separators=(",", ":")).encode() + b"\n")


if __name__ == "__main__":
    main()

