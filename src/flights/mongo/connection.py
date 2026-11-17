"""TLS connections and persistence for the flight database."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

from dotenv import dotenv_values
from pymongo import MongoClient

from flights.models import FlightRepository

from .repository import MongoFlightRepository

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
        root = Path(".mongo-client")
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


@contextmanager
def open_repository(destination: Destination) -> Iterator[FlightRepository]:
    with connect(destination) as client:
        yield MongoFlightRepository(client["loty"])
