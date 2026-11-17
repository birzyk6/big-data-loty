import csv

import pytest
from pydantic import ValidationError

from flights.sources.bts import FIELDS, parse_fields
from flights.sources.monthly_csv import read_results


def test_bts_dictionary_uses_html_cells():
    html = (
        "<table>"
        + "".join(f"<tr><td><a>{f}</a></td><td>Definition of {f}</td></tr>" for f in FIELDS)
        + "</table>"
    )
    docs = parse_fields(html.encode())
    assert {doc.name: doc.description for doc in docs} == {f: f"Definition of {f}" for f in FIELDS}


def test_incomplete_dictionary_stops_publication():
    with pytest.raises(ValueError, match="BTS"):
        parse_fields(b"<table></table>")


def write_csv(path, rows):
    with path.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_monthly_document_preserves_zero_and_unknown(tmp_path, month):
    path = tmp_path / "output.csv"
    row = month.model_dump()
    row.update(cancelled=0, mean_arrival_delay_minutes=None)
    write_csv(path, [row])
    (result,) = read_results(path)
    assert result.cancelled == 0
    assert result.mean_arrival_delay_minutes is None


def test_duplicate_period_is_rejected(tmp_path, month):
    path = tmp_path / "duplicate.csv"
    write_csv(path, [month.model_dump()] * 2)
    with pytest.raises(ValueError, match="duplicate"):
        read_results(path)


@pytest.mark.parametrize(
    ("key", "bad_value"), [("month", 13), ("cancelled", -1), ("late_pct", 101)]
)
def test_invalid_monthly_value_is_rejected(tmp_path, month, key, bad_value):
    path = tmp_path / "invalid.csv"
    write_csv(path, [{**month.model_dump(), key: bad_value}])
    with pytest.raises(ValidationError):
        read_results(path)


def test_historical_mongo_fields_and_english_csv_describe_the_same_month(month):
    from flights.models import MonthlyResult

    stored = month.model_dump(by_alias=True)
    assert stored["rok"] == month.year
    assert stored["odwolane_proc"] == month.cancelled_pct
    assert MonthlyResult.model_validate(stored) == month
