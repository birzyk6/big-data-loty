"""TLS connections and persistence for the flight database."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

from dotenv import dotenv_values
from pymongo import MongoClient, ReplaceOne
from pymongo.collection import Collection
from pymongo.database import Database

from .models import FieldDefinition, FlightRepository, MonthlyResult, WriteCounts

Destination = Literal["local", "atlas"]


def setting(name: str) -> str:
    value = os.environ.get(name)
    if value is None:
        value = dotenv_values(Path.cwd() / ".env", interpolate=False).get(name)
    if not value:
        raise ValueError(f"Set {name} in the environment or .env.")
    return value


def connect(destination: Destination) -> MongoClient:
    """Create a PyMongo client. The caller owns its lifetime."""
    if destination == "local":
        root = Path(".state/mongo-client")
        return MongoClient(
            "localhost",
            27117,
            username="loty",
            authSource="loty",
            password=setting("MONGO_PASSWORD"),
            tls=True,
            tlsCAFile=str(root / "ca.pem"),
            serverSelectionTimeoutMS=10000,
        )
    if destination != "atlas":
        raise ValueError("Choose local or atlas.")
    uri = setting("ATLAS_URI")
    if not uri or not uri.startswith("mongodb+srv://"):
        raise ValueError("Set ATLAS_URI to a mongodb+srv:// URI in the environment or .env.")
    return MongoClient(
        uri,
        tls=True,
        tlsAllowInvalidCertificates=False,
        tlsAllowInvalidHostnames=False,
        serverSelectionTimeoutMS=10000,
    )


class MongoFlightRepository:
    """Read and store monthly results and field definitions."""

    def __init__(self, database: Database):
        self.db = database

    def month(self, period: str) -> MonthlyResult | None:
        document = self.db.miesiace.find_one({"_id": period})
        return MonthlyResult.model_validate(document) if document is not None else None

    def save_months(self, months: list[MonthlyResult]) -> WriteCounts:
        documents = [{"_id": month.period, **month.model_dump(by_alias=True)} for month in months]
        return self._upsert(self.db.miesiace, documents)

    def save_fields(self, fields: list[FieldDefinition]) -> WriteCounts:
        return self._upsert(
            self.db.slownik_bts, [field.model_dump(by_alias=True) for field in fields]
        )

    @staticmethod
    def _upsert(collection: Collection, documents: list[dict]) -> WriteCounts:
        writes = [ReplaceOne({"_id": doc["_id"]}, doc, upsert=True) for doc in documents]
        result = collection.bulk_write(writes)
        return WriteCounts(result.upserted_count, result.matched_count)


@contextmanager
def open_repository(destination: Destination) -> Iterator[FlightRepository]:
    with connect(destination) as client:
        yield MongoFlightRepository(client["loty"])
