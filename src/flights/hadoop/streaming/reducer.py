"""Reduce sorted monthly partials to final CSV rows."""

import csv
from itertools import groupby
from operator import attrgetter
from typing import TextIO

from .partials import read_partials
from .totals import Totals


def summary_row(period: str, totals: Totals) -> tuple[int | float | str, ...]:
    year, month = map(int, period.split("-"))
    mean_delay = round(totals.delay_minutes / totals.measured, 2) if totals.measured else ""
    late_pct = round(100 * totals.late / totals.measured, 2) if totals.measured else ""
    cancelled_pct = round(100 * totals.cancelled / totals.scheduled, 2)
    return (
        year,
        month,
        totals.scheduled,
        totals.cancelled,
        totals.diverted,
        totals.measured,
        totals.missing,
        totals.late,
        mean_delay,
        late_pct,
        cancelled_pct,
    )


def reduce_months(source: TextIO, output: TextIO) -> None:
    writer = csv.writer(output, lineterminator="\n")
    for period, partials in groupby(read_partials(source), key=attrgetter("period")):
        totals = Totals()
        for partial in partials:
            totals.merge(partial.totals)
        writer.writerow(summary_row(period, totals))
