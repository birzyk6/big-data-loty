"""Read official definitions from the BTS HTML dictionary."""

import subprocess

from bs4 import BeautifulSoup

from flights.models import FieldDefinition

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
