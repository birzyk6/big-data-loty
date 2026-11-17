from pathlib import Path

import pytest

from flights.models import MonthlyResult
from flights.sources.monthly_csv import read_results


@pytest.fixture
def month() -> MonthlyResult:
    return read_results(Path(__file__).resolve().parents[1] / "results/monthly_1987.csv")[0]
