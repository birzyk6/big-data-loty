"""Monthly counters shared by mapper and reducer. Counts precede all division."""

from .records import Flight


class Totals:
    def __init__(
        self,
        scheduled: int = 0,
        cancelled: int = 0,
        diverted: int = 0,
        measured: int = 0,
        missing: int = 0,
        late: int = 0,
        delay_minutes: int = 0,
    ) -> None:
        self.scheduled = scheduled
        self.cancelled = cancelled
        self.diverted = diverted
        self.measured = measured
        self.missing = missing
        self.late = late
        self.delay_minutes = delay_minutes

    def observe(self, flight: Flight) -> None:
        self.scheduled += 1
        if flight.cancelled:
            self.cancelled += 1
        elif flight.diverted:
            self.diverted += 1
        elif flight.arrival_delay is None:
            self.missing += 1
        else:
            self.measured += 1
            self.late += flight.arrival_delay >= 15
            self.delay_minutes += flight.arrival_delay

    def merge(self, other: "Totals") -> None:
        self.scheduled += other.scheduled
        self.cancelled += other.cancelled
        self.diverted += other.diverted
        self.measured += other.measured
        self.missing += other.missing
        self.late += other.late
        self.delay_minutes += other.delay_minutes

    def counters(self) -> tuple[int, ...]:
        return (
            self.scheduled,
            self.cancelled,
            self.diverted,
            self.measured,
            self.missing,
            self.late,
            self.delay_minutes,
        )

    def validate(self) -> None:
        if self.scheduled <= 0 or min(self.counters()[:-1]) < 0:
            raise ValueError("invalid flight count")
        if self.scheduled != self.cancelled + self.diverted + self.measured + self.missing:
            raise ValueError("flight counts do not balance")
        if self.late > self.measured:
            raise ValueError("late arrivals exceed measured arrivals")
