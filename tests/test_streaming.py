"""Compare Hadoop Streaming with the name-based reference implementation."""

import bz2
import csv
import io
import subprocess
import sys
from pathlib import Path

import pytest

from flights.analysis import summarize, write_results

JOBS = Path(__file__).resolve().parents[1] / "src/flights/streaming"
HEADER = ["unused"] * 29
for index, name in [
    (0, "Year"),
    (1, "Month"),
    (14, "ArrDelay"),
    (21, "Cancelled"),
    (23, "Diverted"),
]:
    HEADER[index] = name


def flight(delay, cancelled="0", diverted="0", month="1"):
    row = ["NA"] * len(HEADER)
    for i, value in [(0, "2001"), (1, month), (14, delay), (21, cancelled), (23, diverted)]:
        row[i] = value
    return ",".join(row)


def run_job(name, lines):
    return subprocess.run(
        [sys.executable, JOBS / name],
        input="\n".join(lines) + "\n",
        capture_output=True,
        check=True,
        text=True,
    ).stdout.splitlines()


def test_weighted_results_across_splits_and_missing_denominators(tmp_path, capsys):
    first = [",".join(HEADER), flight("-3"), flight("14"), flight("15")]
    second = [
        flight("34"),
        flight("NA"),
        flight("NA", cancelled="1"),
        flight("NA", diverted="1"),
        flight("NA", cancelled="1", month="2"),
    ]
    partials = run_job("mapper.py", first) + run_job("mapper.py", second)
    output = run_job("reducer.py", sorted(partials))
    rows = list(csv.reader(output))
    assert rows == [
        ["2001", "1", "7", "1", "1", "4", "1", "2", "15.0", "50.0", "14.29"],
        ["2001", "2", "1", "1", "0", "0", "0", "0", "", "", "100.0"],
    ]
    source = tmp_path / "2001.csv.bz2"
    source.write_bytes(bz2.compress(("\n".join(first + second) + "\n").encode()))
    write_results(summarize([source]))
    assert list(csv.reader(io.StringIO(capsys.readouterr().out)))[1:] == rows


def test_bad_flag_stops_mapper():
    with pytest.raises(subprocess.CalledProcessError):
        run_job("mapper.py", [flight("0", cancelled="2")])
