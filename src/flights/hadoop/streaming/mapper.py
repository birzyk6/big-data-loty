"""Map an input split to monthly partial counts."""

from collections import defaultdict
from typing import TextIO

from .partials import format_partial
from .records import read_flights
from .totals import Totals


def map_flights(source: TextIO, output: TextIO) -> None:
    months: defaultdict[str, Totals] = defaultdict(Totals)
    for flight in read_flights(source):
        months[flight.period].observe(flight)

    for period, totals in months.items():
        print(format_partial(period, totals), file=output)
