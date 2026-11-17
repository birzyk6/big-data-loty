#!/usr/bin/env python3
"""Zlicz loty w bloku CSV. Hadoop scali częściowe wyniki dla poszczególnych miesięcy."""
import csv
import sys
from collections import defaultdict
from dataclasses import astuple, dataclass


@dataclass
class Counts:
    planned: int = 0
    cancelled: int = 0
    diverted: int = 0
    measured: int = 0
    missing: int = 0
    late: int = 0
    minutes: int = 0


# Starsze roczniki zawierają pojedyncze bajty spoza ASCII w polach tekstowych.
sys.stdin.reconfigure(encoding="latin-1")
months = defaultdict(Counts)
# Blok HDFS może rozpocząć się w środku pliku. Pozycje są stałe w schemacie Data Expo.
for row in csv.reader(sys.stdin):
    if len(row) != 29:
        raise ValueError("Nieprawidłowa liczba kolumn")
    if row[0] == "Year":
        if [row[i] for i in (1, 14, 21, 23)] != ["Month", "ArrDelay", "Cancelled", "Diverted"]:
            raise ValueError("Niezgodny nagłówek CSV")
        continue
    year, month = int(row[0]), int(row[1])
    if not 1987 <= year <= 2008 or not 1 <= month <= 12:
        raise ValueError("Nieprawidłowa data")
    delay, cancelled, diverted = row[14], row[21], row[23]
    if cancelled not in {"0", "1"} or diverted not in {"0", "1"}:
        raise ValueError("Nieznany status lotu")
    counts = months[f"{year}-{month:02d}"]
    counts.planned += 1
    if cancelled == "1":
        counts.cancelled += 1
    elif diverted == "1":
        counts.diverted += 1
    elif delay in {"NA", ""}:
        counts.missing += 1
    else:
        minutes = int(delay)
        counts.measured += 1
        counts.late += minutes >= 15
        counts.minutes += minutes
for period, counts in months.items():
    print(period, ",".join(map(str, astuple(counts))), sep="\t")
