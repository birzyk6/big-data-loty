"""Reproduce the 1995–2004 analysis from the repository root."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from flights.hadoop import Hadoop
from flights.mongo import open_repository
from flights.mongo.connection import Destination
from flights.services.chart import draw_cancellation_outliers, draw_chart
from flights.services.publication import publish_results
from flights.sources.dataverse import download_years
from flights.sources.monthly_csv import read_results


def run_benchmark(destination: Destination | None = None) -> None:
    years = list(range(1995, 2005))
    reference = read_results(Path("results/monthly_1995_2004.csv"))
    cluster = Hadoop()
    data = Path("data")
    download_years(years, data)
    archives = [data / f"{year}.csv.bz2" for year in years]
    output = Path(".state/benchmark")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as temporary:
        csv = Path(temporary) / "monthly.csv"
        chart = Path(temporary) / "chart.png"
        with cluster.running():
            start = perf_counter()
            cluster.process(archives, csv)
            elapsed = perf_counter() - start
        months = read_results(csv)
        if months != reference:
            raise ValueError("Hadoop results differ from results/monthly_1995_2004.csv.")
        draw_chart(csv, chart)
        outliers = Path(temporary) / "cancellation_outliers.png"
        draw_cancellation_outliers(months, outliers)
        csv.replace(output / csv.name)
        chart.replace(output / chart.name)
        outliers.replace(output / outliers.name)
    print(f"Verified {len(months)} months. Hadoop processing took {elapsed:.1f} seconds.")
    print(f"Results in {output}: {csv.name}, {chart.name}, {outliers.name}")
    if destination:
        with open_repository(destination) as repository:
            publish_results(repository, output / csv.name)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", choices=("local", "atlas"), help="Publish verified results.")
    args = parser.parse_args()
    run_benchmark(args.publish)
