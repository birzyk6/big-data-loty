"""Run from the repository root with uv run examples/demo.py."""

import argparse
import tempfile
from pathlib import Path

from flights.hadoop import Hadoop
from flights.mongo import open_repository
from flights.services.publication import publish_results
from flights.sources.monthly_csv import read_results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, nargs="?", default=Path("data/1987.csv.bz2"))
    args = parser.parse_args()
    cluster = Hadoop()
    cluster.start()
    with tempfile.TemporaryDirectory() as temporary:
        output = Path(temporary) / "monthly.csv"
        cluster.process([args.archive], output)
        if read_results(output) != read_results(Path("results/monthly_1987.csv")):
            raise ValueError("The Hadoop sample differs from the reference.")
        with open_repository("local") as repository:
            publish_results(repository, output)
    for target in ("local", "atlas"):
        with open_repository(target) as repository:
            month = repository.month("2001-09")
            if month is None:
                raise ValueError(f"Import the 1995–2004 results into {target} first.")
            print(target, month.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
