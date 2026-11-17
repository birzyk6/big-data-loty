"""Zapisz miesięczne wyniki i definicje pobrane z tabeli HTML amerykańskiego BTS."""
import argparse
import csv
import os
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
from pymongo import MongoClient, ReplaceOne

SOURCE = "https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ"
FIELDS = {"ArrDelay", "ArrDel15", "Cancelled", "Diverted"}


def scrape_fields():
    html = subprocess.check_output(["curl", "-fLsS", "--retry", "3", SOURCE])
    descriptions = {}
    for row in BeautifulSoup(html, "html.parser").select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 2:
            continue
        field = cells[0].get_text(strip=True)
        if field in FIELDS:
            descriptions[field] = {"_id": field, "opis": cells[1].get_text(" ", strip=True),
                                   "zrodlo": SOURCE}
    if descriptions.keys() != FIELDS or any(not doc["opis"] for doc in descriptions.values()):
        raise ValueError("Tabela BTS nie zawiera oczekiwanych definicji.")
    return list(descriptions.values())


def read_results(path):
    documents = []
    with path.open(newline="") as source:
        for row in csv.DictReader(source):
            values = {key: (float(value) if "." in value else int(value)) if value else None
                      for key, value in row.items()}
            values["_id"] = f"{values['rok']}-{values['miesiac']:02d}"
            documents.append(values)
    if not documents or len({doc["_id"] for doc in documents}) != len(documents):
        raise ValueError("Wyniki są puste lub zawierają powtórzone miesiące.")
    return documents


def connect(destination):
    if destination == "atlas":
        uri = os.environ["ATLAS_URI"]
        if urlsplit(uri).scheme != "mongodb+srv":
            raise ValueError("Użyj adresu mongodb+srv prywatnego użytkownika Atlas.")
        return MongoClient(uri, tls=True, tlsAllowInvalidCertificates=False,
                           tlsAllowInvalidHostnames=False, serverSelectionTimeoutMS=10000)
    root = Path(os.environ.get("FLIGHTS_STATE", ".state")) / "mongo"
    return MongoClient("localhost", 27117, username="loty", authSource="loty",
                       password=(root / "password").read_text().strip(),
                       tls=True, tlsCAFile=str(root / "ca.pem"), serverSelectionTimeoutMS=5000)


def publish(collection, documents):
    writes = [ReplaceOne({"_id": doc["_id"]}, doc, upsert=True) for doc in documents]
    result = collection.bulk_write(writes)
    print(f"{collection.name}: dodano {result.upserted_count}, dopasowano {result.matched_count}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", choices=["local", "atlas"])
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    results = read_results(args.csv)
    fields = scrape_fields()
    with connect(args.destination) as client:
        publish(client.loty.miesiace, results)
        publish(client.loty.slownik_bts, fields)
