"""Publish monthly results and definitions scraped from the BTS data dictionary."""

import subprocess
from pathlib import Path

from bs4 import BeautifulSoup

from .models import FieldDefinition, FlightRepository
from .monthly_csv import read_results

SOURCE = "https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ"
FIELDS = {"ArrDelay", "ArrDel15", "Cancelled", "Diverted"}


def scrape_fields() -> list[FieldDefinition]:
    html = subprocess.check_output(["curl", "-fLsS", "--retry", "3", SOURCE])
    return parse_fields(html)


def parse_fields(html: bytes) -> list[FieldDefinition]:
    descriptions = {}
    for row in BeautifulSoup(html, "html.parser").select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 2:
            continue
        field = cells[0].get_text(strip=True)
        if field in FIELDS:
            descriptions[field] = FieldDefinition(
                _id=field, description=cells[1].get_text(" ", strip=True), source=SOURCE
            )
    if descriptions.keys() != FIELDS:
        raise ValueError("The BTS table is missing required definitions.")
    return list(descriptions.values())


def publish_results(repo: FlightRepository, path: Path) -> None:
    months = read_results(path)
    fields = scrape_fields()
    for name, counts in (
        ("miesiace", repo.save_months(months)),
        ("slownik_bts", repo.save_fields(fields)),
    ):
        print(f"{name}: inserted {counts.added}, matched {counts.matched}")
