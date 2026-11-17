"""Data contracts for CSV, the BTS dictionary and MongoDB."""

from typing import Annotated, NamedTuple, Protocol

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, field_validator

Percent = Annotated[float, Field(ge=0, le=100)]


# Existing MongoDB documents use these original course field names.
STORAGE_KEYS = {
    "year": "rok",
    "month": "miesiac",
    "scheduled": "zaplanowane",
    "cancelled": "odwolane",
    "diverted": "przekierowane",
    "measured_arrivals": "przyloty_z_pomiarem",
    "missing_delay": "brak_pomiaru",
    "late_arrivals": "spoznione_15_min",
    "mean_arrival_delay_minutes": "srednie_opoznienie_min",
    "late_pct": "spoznione_proc",
    "cancelled_pct": "odwolane_proc",
    "description": "opis",
    "source": "zrodlo",
}


class StoredModel(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True, alias_generator=lambda name: STORAGE_KEYS.get(name, name)
    )


class MonthlyResult(StoredModel):
    year: Annotated[int, Field(ge=1987, le=2008)]
    month: Annotated[int, Field(ge=1, le=12)]
    scheduled: NonNegativeInt
    cancelled: NonNegativeInt
    diverted: NonNegativeInt
    measured_arrivals: NonNegativeInt
    missing_delay: NonNegativeInt
    late_arrivals: NonNegativeInt
    mean_arrival_delay_minutes: float | None
    late_pct: Percent | None
    cancelled_pct: Percent

    @field_validator("mean_arrival_delay_minutes", "late_pct", mode="before")
    @classmethod
    def empty_csv_cell(cls, value: object) -> object:
        return None if value == "" else value

    @property
    def period(self) -> str:
        return f"{self.year}-{self.month:02d}"


class FieldDefinition(StoredModel):
    name: str = Field(alias="_id")
    description: str = Field(min_length=1)
    source: str


class WriteCounts(NamedTuple):
    added: int
    matched: int


class FlightRepository(Protocol):
    def month(self, period: str) -> MonthlyResult | None: ...
    def save_months(self, months: list[MonthlyResult]) -> WriteCounts: ...
    def save_fields(self, fields: list[FieldDefinition]) -> WriteCounts: ...
