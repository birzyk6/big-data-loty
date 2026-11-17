"""Parse and validate Data Expo flight records from a Hadoop input split."""

import csv
from collections.abc import Iterable, Iterator
from typing import NamedTuple

# A split can start in the middle of a CSV; column positions are fixed by Data Expo.
COLUMNS = {0: "Year", 1: "Month", 14: "ArrDelay", 21: "Cancelled", 23: "Diverted"}


class Flight(NamedTuple):
    period: str
    cancelled: bool
    diverted: bool
    arrival_delay: int | None


def period_key(year: int, month: int) -> str:
    if not 1987 <= year <= 2008 or not 1 <= month <= 12:
        raise ValueError("date outside the Data Expo range")
    return f"{year}-{month:02d}"


def parse_flag(value: str, column: str) -> bool:
    if value not in {"0", "1"}:
        raise ValueError(f"{column} must be 0 or 1")
    return value == "1"


def parse_flight(row: list[str]) -> Flight | None:
    if len(row) != 29:
        raise ValueError("expected 29 CSV columns")
    if row[0] == "Year":
        if any(row[index] != name for index, name in COLUMNS.items()):
            raise ValueError("unexpected CSV header")
        return None
    period = period_key(int(row[0]), int(row[1]))
    cancelled = parse_flag(row[21], "Cancelled")
    diverted = parse_flag(row[23], "Diverted")
    delay = None
    if not cancelled and not diverted and row[14] not in {"", "NA"}:
        delay = int(row[14])
    return Flight(period, cancelled, diverted, delay)


def read_flights(lines: Iterable[str]) -> Iterator[Flight]:
    reader = csv.reader(lines)
    for row in reader:
        try:
            flight = parse_flight(row)
        except ValueError as error:
            raise ValueError(f"CSV line {reader.line_num} in this input split: {error}") from error
        if flight is not None:
            yield flight
