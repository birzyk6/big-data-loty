#!/usr/bin/env python3
"""Count flights in one input split. Hadoop groups partial results by month."""

import csv
import io
import sys
from collections import defaultdict
from typing import TypedDict


class Counts(TypedDict):
    planned: int
    cancelled: int
    diverted: int
    measured: int
    missing: int
    late: int
    minutes: int


def counts_for_month() -> Counts:
    return Counts(planned=0, cancelled=0, diverted=0, measured=0, missing=0, late=0, minutes=0)


# Some early files contain non-ASCII bytes in text fields.
source = io.TextIOWrapper(sys.stdin.buffer, encoding="latin-1", newline="")
months: defaultdict[str, Counts] = defaultdict(counts_for_month)
# Splits can start mid-file. Column positions follow the Data Expo schema.
for row in csv.reader(source):
    if len(row) != 29:
        raise ValueError("Unexpected column count")
    if row[0] == "Year":
        if [row[i] for i in (1, 14, 21, 23)] != ["Month", "ArrDelay", "Cancelled", "Diverted"]:
            raise ValueError("Unexpected CSV header")
        continue
    year, month = int(row[0]), int(row[1])
    if not 1987 <= year <= 2008 or not 1 <= month <= 12:
        raise ValueError("Invalid date")
    delay, cancelled, diverted = row[14], row[21], row[23]
    if cancelled not in {"0", "1"} or diverted not in {"0", "1"}:
        raise ValueError("Unknown flight status")
    counts = months[f"{year}-{month:02d}"]
    counts["planned"] += 1
    if cancelled == "1":
        counts["cancelled"] += 1
    elif diverted == "1":
        counts["diverted"] += 1
    elif delay in {"NA", ""}:
        counts["missing"] += 1
    else:
        minutes = int(delay)
        counts["measured"] += 1
        counts["late"] += minutes >= 15
        counts["minutes"] += minutes
for period, counts in months.items():
    print(period, ",".join(map(str, counts.values())), sep="\t")
