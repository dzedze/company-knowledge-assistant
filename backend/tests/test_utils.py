import pytest
import utils


@pytest.mark.asyncio
async def test_get_vectorstore_creates_store_with_expected_config(
    monkeypatch,
):
    expected_connection = (
        "postgresql://test-user:test-pass@localhost:5432/testdb"
    )
    monkeypatch.setattr(
        utils, "PG_CONNECTION_STRING", expected_connection
    )

    captured = {}

    class FakeEmbeddings:
        def __init__(self, model):
            captured["embedding_model"] = model
            captured["embeddings_instance"] = self

    class FakePGEngine:
        @staticmethod
        def from_connection_string(connection_string):
            captured["connection_string"] = connection_string
            return "fake-engine"

    class FakeVectorStore:
        @staticmethod
        async def create(**kwargs):
            captured["create_kwargs"] = kwargs
            return "fake-vectorstore"

    monkeypatch.setattr(utils, "OpenAIEmbeddings", FakeEmbeddings)
    monkeypatch.setattr(utils, "PGEngine", FakePGEngine)
    monkeypatch.setattr(
        utils, "AsyncPGVectorStore", FakeVectorStore
    )

    result = await utils.get_vectorstore()

    assert result == "fake-vectorstore"
    assert captured["embedding_model"] == "text-embedding-3-small"
    assert captured["connection_string"] == expected_connection
    assert (
        captured["create_kwargs"]["embedding_service"]
        is captured["embeddings_instance"]
    )
    assert captured["create_kwargs"]["engine"] == "fake-engine"
    assert (
        captured["create_kwargs"]["table_name"]
        == "cka_langchain_pg_embeddings"
    )
    assert (
        captured["create_kwargs"]["metadata_json_column"]
        == "langchain_metadata"
    )
    assert captured["create_kwargs"]["metadata_columns"] == [
        "category"
    ]
