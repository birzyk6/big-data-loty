"""Plot the three monthly indicators from the Hadoop results."""

from datetime import date
from pathlib import Path
from statistics import quantiles

import matplotlib
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from flights.models import MonthlyResult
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


def draw_cancellation_outliers(months: list[MonthlyResult], output: Path) -> None:
    """Compare months above the upper Tukey fence in the ten-year benchmark."""
    rates = [month.cancelled_pct for month in months]
    q1, _, q3 = quantiles(rates, n=4, method="inclusive")
    fence = q3 + 1.5 * (q3 - q1)
    outliers = sorted(
        (month for month in months if month.cancelled_pct > fence),
        key=lambda month: month.cancelled_pct,
        reverse=True,
    )
    fig, ax = plt.subplots(figsize=(8, 2.8), layout="constrained")
    bars = ax.barh(
        [month.period for month in outliers],
        [month.cancelled_pct for month in outliers],
        height=0.55,
        color=["#70498a" if month.period == "2001-09" else "#8b9ca5" for month in outliers],
    )
    ax.invert_yaxis()
    ax.bar_label(bars, fmt="%.2f%%", padding=4, fontsize=9)
    ax.axvline(
        fence, color="#394958", linestyle="--", linewidth=1.1, label=f"Upper fence: {fence:.2f}%"
    )
    ax.legend(loc="lower right", frameon=False)
    ax.set_xlabel("Cancelled flights (% of scheduled flights)")
    ax.margins(x=0.15)
    ax.set_xlim(left=0)
    ax.tick_params(length=0)
    ax.spines[["left", "right", "top"]].set_visible(False)
    fig.savefig(output, dpi=200)
    plt.close(fig)
