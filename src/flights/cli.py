"""Explore US flight performance using Data Expo 2009."""

import argparse
from pathlib import Path

from pymongo.errors import PyMongoError

from flights.services.analysis import summarize, write_results
from flights.services.publication import publish_results
from flights.sources.dataverse import download_years

from .hadoop import Hadoop
from .mongo import open_repository


def main() -> None:
    parser = argparse.ArgumentParser(prog="flights", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    download = commands.add_parser("download", help="Download and verify annual files.")
    download.add_argument("years", type=int, nargs="+", choices=range(1987, 2009))
    download.add_argument("--folder", type=Path, default=Path("data"))
    analysis = commands.add_parser(
        "analyze", help="Calculate reference statistics from CSV.bz2 files."
    )
    analysis.add_argument("files", nargs="+", type=Path)
    chart = commands.add_parser("plot", help="Plot monthly indicators.")
    chart.add_argument("csv", type=Path)
    chart.add_argument("png", type=Path)
    publish = commands.add_parser("publish", help="Publish results and the BTS dictionary.")
    publish.add_argument("destination", choices=["local", "atlas"])
    publish.add_argument("csv", type=Path)
    month = commands.add_parser("month", help="Read a month from MongoDB.")
    month.add_argument("destination", choices=["local", "atlas"])
    month.add_argument("period", metavar="YYYY-MM")
    hdfs = commands.add_parser("hdfs", help="Start or stop the single-node HDFS.")
    hdfs.add_argument("action", choices=["start", "stop"])
    process = commands.add_parser("process", help="Run the Hadoop Streaming analysis.")
    process.add_argument("files", nargs="+", type=Path)
    process.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        match args.command:
            case "hdfs":
                cluster = Hadoop()
                if args.action == "start":
                    cluster.start()
                else:
                    cluster.stop()
            case "process":
                Hadoop().process(args.files, args.output)
            case "download":
                download_years(args.years, args.folder)
            case "analyze":
                if len({p.name for p in args.files}) != len(args.files):
                    parser.error("Each annual file may be specified only once.")
                write_results(summarize(args.files))
            case "plot":
                from flights.services.chart import draw_chart

                draw_chart(args.csv, args.png)
            case "publish":
                with open_repository(args.destination) as repo:
                    publish_results(repo, args.csv)
            case "month":
                with open_repository(args.destination) as repo:
                    document = repo.month(args.period)
                if document is None:
                    parser.exit(1, f"No result for {args.period}.\n")
                print(document.model_dump_json(indent=2))
    except PyMongoError as error:
        parser.exit(
            1, f"MongoDB: {type(error).__name__}. Check database access and cluster status.\n"
        )
    except ValueError as error:
        parser.exit(1, f"{error}\n")
