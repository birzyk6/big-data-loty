"""Persist flight results and the BTS dictionary in MongoDB."""

from pymongo import ReplaceOne
from pymongo.collection import Collection
from pymongo.database import Database

from flights.models import FieldDefinition, MonthlyResult, WriteCounts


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
