"""Trzy miesięczne wskaźniki punktualności z wyników zadania Hadoop."""
import argparse
import csv
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("csv", type=Path)
parser.add_argument("png", type=Path)
args = parser.parse_args()
with args.csv.open(newline="") as source:
    rows = list(csv.DictReader(source))
dates = [date(int(row["rok"]), int(row["miesiac"]), 1) for row in rows]
series = [
    ("spoznione_proc", "Przyloty opóźnione o co najmniej 15 minut", "%", "#175a71"),
    ("srednie_opoznienie_min", "Średnia różnica między przylotem a rozkładem", "min", "#794d25"),
    ("odwolane_proc", "Odwołane loty wśród zaplanowanych", "%", "#70498a"),
]
fig, axes = plt.subplots(3, 1, figsize=(10, 7), sharex=True, layout="constrained")
for ax, (field, title, unit, color) in zip(axes, series):
    values = [float(row[field]) if row[field] else float("nan") for row in rows]
    ax.plot(dates, values, color=color, linewidth=1.6)
    ax.set_title(title, loc="left", fontsize=12)
    ax.set_ylabel(unit, rotation=0, labelpad=14)
    ax.set_ylim(bottom=min(0, ax.get_ylim()[0]))
    ax.grid(axis="y", alpha=0.22)
    ax.spines[["right", "top"]].set_visible(False)
axes[-1].xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=12))
axes[-1].xaxis.set_major_formatter(mdates.ConciseDateFormatter(axes[-1].xaxis.get_major_locator()))
fig.savefig(args.png, dpi=160)
