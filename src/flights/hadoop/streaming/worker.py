"""Entrypoint for the standalone Python archive distributed by Hadoop."""

import argparse
import io
import sys

from .mapper import map_flights
from .reducer import reduce_months


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["map", "reduce"])
    if parser.parse_args().operation == "map":
        map_flights(io.TextIOWrapper(sys.stdin.buffer, encoding="latin-1", newline=""), sys.stdout)
    else:
        reduce_months(sys.stdin, sys.stdout)


if __name__ == "__main__":
    main()
