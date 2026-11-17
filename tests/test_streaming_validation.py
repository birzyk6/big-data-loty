from io import StringIO

import pytest

from flights.hadoop.streaming.partials import read_partials
from flights.hadoop.streaming.records import read_flights


@pytest.mark.parametrize(
    ("column", "value", "message"),
    [(0, "Year", "header"), (1, "13", "date"), (21, "2", "Cancelled"), (23, "", "Diverted")],
)
def test_invalid_flight_identifies_input_line(column, value, message):
    row = ["NA"] * 29
    row[0], row[1], row[21], row[23] = "1987", "11", "0", "0"
    row[column] = value
    with pytest.raises(ValueError, match=f"line 1.*{message}"):
        list(read_flights(StringIO(",".join(row))))


@pytest.mark.parametrize(
    "line",
    [
        "1987-13\t1,0,0,1,0,0,-2",
        "1987-1\t1,0,0,1,0,0,0",
        "1987-11\t1,0",
        "1987-11\t1,0,0,cat,0,0,3",
        "1987-11\t2,0,0,1,0,0,0",
        "1987-11\t1,0,0,1,0,2,0",
    ],
)
def test_reducer_rejects_corrupt_partials(line):
    with pytest.raises(ValueError, match="mapper output at line 1"):
        list(read_partials([line]))
