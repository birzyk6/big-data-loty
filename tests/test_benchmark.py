from contextlib import nullcontext
from pathlib import Path
from shutil import copyfile

import pytest

from flights import benchmark


@pytest.mark.parametrize("matches", [True, False])
def test_benchmark_verifies_results_before_replacing_outputs(tmp_path, monkeypatch, matches):
    reference = Path(__file__).resolve().parents[1] / "results/monthly_1995_2004.csv"
    monkeypatch.chdir(tmp_path)
    Path("results").mkdir()
    copyfile(reference, Path("results") / reference.name)
    output = Path(".state/benchmark")
    output.mkdir(parents=True)
    prior = output / "monthly.csv"
    prior.write_text("previous run")
    years = list(range(1995, 2005))

    def download(requested, folder):
        assert requested == years and folder == Path("data")

    class Cluster:
        def running(self):
            return nullcontext()

        def process(self, archives, csv):
            assert archives == [Path(f"data/{year}.csv.bz2") for year in years]
            source = reference if matches else reference.with_name("monthly_1987.csv")
            copyfile(source, csv)

    monkeypatch.setattr(benchmark, "download_years", download)
    monkeypatch.setattr(benchmark, "Hadoop", Cluster)
    if matches:
        benchmark.run_benchmark()
        assert prior.read_bytes() == reference.read_bytes()
        assert (output / "cancellation_outliers.png").read_bytes().startswith(b"\x89PNG")
        assert (output / "chart.png").read_bytes().startswith(b"\x89PNG")
    else:
        with pytest.raises(ValueError, match="differ"):
            benchmark.run_benchmark()
        assert prior.read_text() == "previous run"
        assert not (output / "chart.png").exists()
