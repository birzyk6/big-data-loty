import os
from uuid import uuid4

import pytest
from pymongo import MongoClient

from flights.models import FieldDefinition
from flights.mongo import MongoFlightRepository, connect


def test_missing_atlas_configuration(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ATLAS_URI", raising=False)
    with pytest.raises(ValueError, match="ATLAS_URI"):
        connect("atlas")


def test_environment_overrides_dotenv(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("ATLAS_URI=mongodb+srv://fixture.invalid")
    monkeypatch.setenv("ATLAS_URI", "bad")
    with pytest.raises(ValueError, match="ATLAS_URI"):
        connect("atlas")


def test_repository_replaces_month_and_keeps_dictionary_separate(month):
    uri = os.environ.get("TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set TEST_MONGO_URI to run this test against a disposable MongoDB instance.")
    with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
        database = client["test_loty_" + uuid4().hex]
        repo = MongoFlightRepository(database)
        try:
            assert repo.save_months([month]).added == 1
            corrected = month.model_copy(update={"cancelled": month.cancelled + 1})
            result = repo.save_months([corrected])
            assert result.matched == 1
            assert result.added == 0
            assert repo.month(month.period) == corrected
            repo.save_fields([FieldDefinition(_id="ArrDelay", description="minutes", source="BTS")])
            assert repo.month("ArrDelay") is None
            assert database.slownik_bts.count_documents({"_id": "ArrDelay"}) == 1
        finally:
            client.drop_database(database.name)
