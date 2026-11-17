#!/usr/bin/env python3
"""Combine split totals for each month before calculating the indicators."""

import sys
from itertools import groupby


def records():
    for line in sys.stdin:
        period, counts = line.rstrip().split("\t")
        yield period, list(map(int, counts.split(",")))


for period, group in groupby(records(), key=lambda pair: pair[0]):
    totals = [sum(column) for column in zip(*(counts for _, counts in group), strict=True)]
    planned, cancelled, diverted, arrived, missing, late, minutes = totals
    avg = round(minutes / arrived, 2) if arrived else ""
    late_pct = round(100 * late / arrived, 2) if arrived else ""
    cancel_pct = round(100 * cancelled / planned, 2)
    year, month = map(int, period.split("-"))
    print(
        year,
        month,
        planned,
        cancelled,
        diverted,
        arrived,
        missing,
        late,
        avg,
        late_pct,
        cancel_pct,
        sep=",",
    )
