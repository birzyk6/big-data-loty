"""MongoDB connection factory and repository API."""

from .connection import connect, open_repository
from .repository import MongoFlightRepository

__all__ = ["MongoFlightRepository", "connect", "open_repository"]
