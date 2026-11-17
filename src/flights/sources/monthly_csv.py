"""Read monthly results from English CSVs or earlier course exports."""

import csv
from pathlib import Path

from flights.models import MonthlyResult


def read_results(path: Path) -> list[MonthlyResult]:
    with path.open(newline="") as source:
        months = [MonthlyResult.model_validate(row) for row in csv.DictReader(source)]
    if not months or len({m.period for m in months}) != len(months):
        raise ValueError("Empty results or duplicate months.")
    return months
