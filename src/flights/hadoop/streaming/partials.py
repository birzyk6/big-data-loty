"""The Hadoop shuffle format: a YYYY-MM key, a tab and seven integer counters."""

from collections.abc import Iterable, Iterator
from typing import NamedTuple

from .records import period_key
from .totals import Totals


class Partial(NamedTuple):
    period: str
    totals: Totals


def format_partial(period: str, totals: Totals) -> str:
    return f"{period}\t" + ",".join(map(str, totals.counters()))


def read_partials(lines: Iterable[str]) -> Iterator[Partial]:
    for number, line in enumerate(lines, start=1):
        try:
            period, payload = line.rstrip("\r\n").split("\t")
            year, month = period.split("-")
            if period != period_key(int(year), int(month)):
                raise ValueError("expected YYYY-MM")
            counters = [int(value) for value in payload.split(",")]
            if len(counters) != 7:
                raise ValueError("expected seven counters")
            totals = Totals(*counters)
            totals.validate()
        except ValueError as error:
            raise ValueError(f"Invalid mapper output at line {number}: {error}") from error
        yield Partial(period, totals)
