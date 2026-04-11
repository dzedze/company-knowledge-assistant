import os
from langchain_openai import OpenAIEmbeddings
from langchain_postgres.v2.engine import PGEngine
from langchain_postgres.v2.vectorstores import AsyncPGVectorStore

PG_CONNECTION_STRING = os.getenv("PG_CONNECTION_STRING")


async def get_vectorstore() -> AsyncPGVectorStore:
    """Initialize and return the vector store."""
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    engine = PGEngine.from_connection_string(PG_CONNECTION_STRING)
    return await AsyncPGVectorStore.create(
        engine=engine,
        embeddings=embeddings,
        table_name="cka_langchain_pg_embeddings",
        metadata_json_column="langchain_metadata",
        metadata_columns=["category"],
    )
