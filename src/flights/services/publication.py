"""Publish verified monthly results and their field definitions."""

from pathlib import Path

from flights.models import FlightRepository
from flights.sources.bts import scrape_fields
from flights.sources.monthly_csv import read_results


def publish_results(repo: FlightRepository, path: Path) -> None:
    months = read_results(path)
    fields = scrape_fields()
    for name, counts in (
        ("miesiace", repo.save_months(months)),
        ("slownik_bts", repo.save_fields(fields)),
    ):
        print(f"{name}: inserted {counts.added}, matched {counts.matched}")
