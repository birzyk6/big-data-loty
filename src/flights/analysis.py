"""Compute reference monthly statistics from Data Expo annual files."""

import bz2
import csv
import sys
from collections import defaultdict
from pathlib import Path


class Month:
    def __init__(self) -> None:
        self.scheduled: int = 0
        self.cancelled: int = 0
        self.diverted: int = 0
        self.arrivals: int = 0
        self.late: int = 0
        self.delay_minutes: int = 0
        self.missing_delay: int = 0

    def add(self, row: dict[str, str]) -> None:
        if row["Cancelled"] not in {"0", "1"} or row["Diverted"] not in {"0", "1"}:
            raise ValueError("Unknown flight status")
        self.scheduled += 1
        if row["Cancelled"] == "1":
            self.cancelled += 1
        elif row["Diverted"] == "1":
            self.diverted += 1
        elif row["ArrDelay"] in {"NA", ""}:
            self.missing_delay += 1
        else:
            delay = int(row["ArrDelay"])
            self.arrivals += 1
            self.late += delay >= 15
            self.delay_minutes += delay


def summarize(paths: list[Path]) -> dict[tuple[int, int], Month]:
    months: defaultdict[tuple[int, int], Month] = defaultdict(Month)
    for path in paths:
        with bz2.open(path, "rt", encoding="latin-1", newline="") as source:
            reader = csv.DictReader(source)
            for row in reader:
                try:
                    year, month = int(row["Year"]), int(row["Month"])
                    if path.name != f"{year}.csv.bz2" or not 1 <= month <= 12:
                        raise ValueError("Date outside the annual file range")
                    months[year, month].add(row)
                except (KeyError, TypeError, ValueError) as error:
                    raise ValueError(f"{path}, row {reader.line_num}: {error}") from error
    return months


def ratio(numerator: int, denominator: int) -> float | str:
    return round(numerator / denominator, 2) if denominator else ""


def write_results(months: dict[tuple[int, int], Month]) -> None:
    writer = csv.writer(sys.stdout)
    writer.writerow(
        [
            "year",
            "month",
            "scheduled",
            "cancelled",
            "diverted",
            "measured_arrivals",
            "missing_delay",
            "late_arrivals",
            "mean_arrival_delay_minutes",
            "late_pct",
            "cancelled_pct",
        ]
    )
    for (year, month), m in sorted(months.items()):
        writer.writerow(
            [
                year,
                month,
                m.scheduled,
                m.cancelled,
                m.diverted,
                m.arrivals,
                m.missing_delay,
                m.late,
                ratio(m.delay_minutes, m.arrivals),
                ratio(100 * m.late, m.arrivals),
                ratio(100 * m.cancelled, m.scheduled),
            ]
        )
