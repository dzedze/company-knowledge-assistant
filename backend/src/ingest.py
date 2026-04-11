from __future__ import annotations
import os
import glob
import traceback
from typing import List, cast
from pathlib import Path

from langchain_classic.docstore.document import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    TextLoader,
    UnstructuredMarkdownLoader,
    UnstructuredWordDocumentLoader,
    PyMuPDFLoader,
)
from langchain_postgres.v2.indexes import (
    HNSWIndex,
    DistanceStrategy,
)

from utils import get_vectorstore
from config import DATA_DIR


def _load_doc(path: str | Path = DATA_DIR) -> List[Document]:
    """Load documents from the specified path."""
    if not os.path.exists(path):
        raise ValueError(f"Path '{path}' does not exist")

    documents: List[Document] = []

    for file_path in glob.glob(
        os.path.join(path, "**", "*"), recursive=True
    ):
        if os.path.isdir(file_path) or os.path.basename(
            file_path
        ).startswith("."):
            continue  # skip directories and hidden files
        ext = os.path.splitext(file_path)[1].lower()

        relative_path = os.path.relpath(file_path, path)
        category = (
            relative_path.split(os.sep)[0]
            if os.sep in relative_path
            else "general"
        )

        try:
            loaded_docs = []
            if ext == ".md":
                for d in UnstructuredMarkdownLoader(
                    file_path
                ).load():
                    loaded_docs.append(d)
            elif ext == ".pdf":
                for d in PyMuPDFLoader(file_path).load():
                    loaded_docs.append(d)
            elif ext == ".docx":
                for d in UnstructuredWordDocumentLoader(
                    file_path
                ).load():
                    loaded_docs.append(d)
            elif ext == ".txt":
                for d in TextLoader(file_path).load():
                    loaded_docs.append(d)

            for d in loaded_docs:
                d.metadata["category"] = category
                documents.append(d)
        except Exception:
            print(f"INGEST ERROR: failed to load {file_path}")
            traceback.print_exc()

    return documents


def _chunk(documents: List[Document]) -> List[Document]:
    """Chunk documents into smaller pieces."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=900, chunk_overlap=120
    )

    try:
        return cast(
            List[Document], text_splitter.split_documents(documents)
        )
    except Exception:
        print("INGEST ERROR: chunking failed")
        traceback.print_exc()
        raise


async def _create_index(store):
    """Create HNSW index in the vector store."""
    index = HNSWIndex(
        name="hnsw_idx",
        distance_strategy=DistanceStrategy.COSINE_DISTANCE,
        m=16,
        ef_construction=64,
    )
    await store.aapply_vector_index(index, concurrently=True)
    print("Index Created Succesfully")


async def run_ingest():
    """Main function to run the ingestion process."""
    print("Starting ingestion process...")
    documents = _load_doc()
    print(f"Loaded {len(documents)} documents")

    if not documents:
        print("No documents to ingest. Exiting.")
        return

    chunked_docs = _chunk(documents)
    print(f"Chunked into {len(chunked_docs)} pieces")

    store = await get_vectorstore()
    await store.aadd_documents(chunked_docs, concurrently=True)
    print("Documents inserted successfully")

    await _create_index(store)
    print("Ingestion process completed successfully")


if __name__ == "__main__":
    import asyncio

    asyncio.run(run_ingest())
