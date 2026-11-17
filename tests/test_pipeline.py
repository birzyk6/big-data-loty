"""Exercise Hadoop, CSV validation, plotting, scraping and TLS MongoDB together."""

import bz2
import os
import subprocess
from pathlib import Path

import pytest

from flights.hadoop import Hadoop
from flights.mongo import open_repository
from flights.services import publication
from flights.services.chart import draw_chart
from flights.sources import bts
from flights.sources.monthly_csv import read_results


@pytest.mark.e2e
@pytest.mark.skipif(
    os.getenv("RUN_FLIGHTS_E2E") != "1",
    reason="Requires an isolated Compose database and an active HDFS.",
)
def test_pipeline_with_real_services(tmp_path, monkeypatch, capsys):
    fixtures = Path(__file__).with_name("fixtures")
    archive = tmp_path / "1987.csv.bz2"
    archive.write_bytes(bz2.compress((fixtures / "flights.csv").read_bytes()))
    output = tmp_path / "monthly.csv"
    Hadoop().process([archive], output)

    reference = tmp_path / "reference.csv"
    with reference.open("w") as stream:
        subprocess.run(["flights", "analyze", archive], check=True, stdout=stream)
    months = read_results(output)
    assert months == read_results(reference)
    assert [month.period for month in months] == ["1987-10", "1987-11"]

    chart = tmp_path / "chart.png"
    draw_chart(output, chart)
    assert chart.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")

    # Use local HTML so the real scraper runs without depending on BTS availability.
    monkeypatch.setattr(bts, "SOURCE", (fixtures / "dictionary.html").as_uri())
    with open_repository("local") as repository:
        publication.publish_results(repository, output)
        capsys.readouterr()
        publication.publish_results(repository, output)
        stats = capsys.readouterr().out
        assert "miesiace: inserted 0, matched 2" in stats
        assert "slownik_bts: inserted 0, matched 4" in stats
        assert [repository.month(month.period) for month in months] == months
