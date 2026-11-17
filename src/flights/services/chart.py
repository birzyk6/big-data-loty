"""Plot the three monthly indicators from the Hadoop results."""

from datetime import date
from pathlib import Path

import matplotlib
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from flights.sources.monthly_csv import read_results

matplotlib.use("Agg")


def draw_chart(csv_path: Path, png_path: Path) -> None:
    rows = read_results(csv_path)
    dates = [date(row.year, row.month, 1) for row in rows]
    series = [
        ("late_pct", "Arrivals delayed by at least 15 minutes", "%", "#175a71"),
        (
            "mean_arrival_delay_minutes",
            "Mean arrival delay relative to schedule",
            "min",
            "#794d25",
        ),
        ("cancelled_pct", "Cancelled flights as a share of scheduled flights", "%", "#70498a"),
    ]
    fig, axes = plt.subplots(3, 1, figsize=(10, 7), sharex=True, layout="constrained")
    for ax, (field, title, unit, color) in zip(axes, series):
        values = [getattr(row, field) for row in rows]
        ax.plot(dates, values, color=color, linewidth=1.6)
        ax.set_title(title, loc="left", fontsize=12)
        ax.set_ylabel(unit, rotation=0, labelpad=14)
        ax.set_ylim(bottom=min(0, ax.get_ylim()[0]))
        ax.grid(axis="y", alpha=0.22)
        ax.spines[["right", "top"]].set_visible(False)
    axes[-1].xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=12))
    axes[-1].xaxis.set_major_formatter(
        mdates.ConciseDateFormatter(axes[-1].xaxis.get_major_locator())
    )
    fig.savefig(png_path, dpi=160)
    plt.close(fig)
