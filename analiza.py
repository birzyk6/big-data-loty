"""Statystyki miesięczne lotów z jednego lub kilku roczników Data Expo 2009."""
import argparse
import bz2
import csv
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Month:
    scheduled: int = 0
    cancelled: int = 0
    diverted: int = 0
    arrivals: int = 0
    late: int = 0
    delay_minutes: int = 0
    missing_delay: int = 0

    def add(self, row):
        if row["Cancelled"] not in {"0", "1"} or row["Diverted"] not in {"0", "1"}:
            raise ValueError("Nieznany status lotu")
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


def summarize(paths):
    months = defaultdict(Month)
    for path in paths:
        with bz2.open(path, "rt", encoding="latin-1", newline="") as source:
            reader = csv.DictReader(source)
            for row in reader:
                try:
                    year, month = int(row["Year"]), int(row["Month"])
                    if path.name != f"{year}.csv.bz2" or not 1 <= month <= 12:
                        raise ValueError("Data poza zakresem rocznika")
                    months[year, month].add(row)
                except (KeyError, TypeError, ValueError) as error:
                    raise ValueError(f"{path}, wiersz {reader.line_num}: {error}") from error
    return months


def ratio(numerator, denominator):
    return round(numerator / denominator, 2) if denominator else ""


def write_results(months):
    writer = csv.writer(sys.stdout)
    writer.writerow(["rok", "miesiac", "zaplanowane", "odwolane", "przekierowane",
                     "przyloty_z_pomiarem", "brak_pomiaru", "spoznione_15_min",
                     "srednie_opoznienie_min", "spoznione_proc", "odwolane_proc"])
    for (year, month), m in sorted(months.items()):
        writer.writerow([year, month, m.scheduled, m.cancelled, m.diverted, m.arrivals,
                         m.missing_delay, m.late, ratio(m.delay_minutes, m.arrivals),
                         ratio(100 * m.late, m.arrivals), ratio(100 * m.cancelled, m.scheduled)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args()
    if len({p.name for p in args.files}) != len(args.files):
        parser.error("Podano ten sam rocznik więcej niż raz.")
    write_results(summarize(args.files))
