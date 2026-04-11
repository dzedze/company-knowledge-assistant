import pytest
from langchain_classic.docstore.document import Document

import ingest


def test_load_doc_raises_when_path_missing(tmp_path):
    missing_path = tmp_path / "missing"

    with pytest.raises(ValueError, match="does not exist"):
        ingest._load_doc(missing_path)


def test_load_doc_sets_category_from_relative_path(
    monkeypatch, tmp_path
):
    root = tmp_path
    md_file = root / "guides" / "vpn-setup.md"
    txt_file = root / "faq.txt"

    file_paths = [str(md_file), str(txt_file)]

    monkeypatch.setattr(
        ingest.glob,
        "glob",
        lambda *_args, **_kwargs: file_paths,
    )
    monkeypatch.setattr(ingest.os.path, "isdir", lambda _p: False)

    class FakeMarkdownLoader:
        def __init__(self, _path):
            pass

        def load(self):
            return [Document(page_content="md", metadata={})]

    class FakeTextLoader:
        def __init__(self, _path):
            pass

        def load(self):
            return [Document(page_content="txt", metadata={})]

    monkeypatch.setattr(
        ingest, "UnstructuredMarkdownLoader", FakeMarkdownLoader
    )
    monkeypatch.setattr(ingest, "TextLoader", FakeTextLoader)

    docs = ingest._load_doc(root)

    assert len(docs) == 2
    assert docs[0].metadata["category"] == "guides"
    assert docs[1].metadata["category"] == "general"


def test_chunk_uses_expected_splitter_config(monkeypatch):
    input_docs = [Document(page_content="a", metadata={})]
    captured = {}

    class FakeSplitter:
        def __init__(self, chunk_size, chunk_overlap):
            captured["chunk_size"] = chunk_size
            captured["chunk_overlap"] = chunk_overlap

        def split_documents(self, docs):
            captured["docs"] = docs
            return [Document(page_content="chunk", metadata={})]

    monkeypatch.setattr(
        ingest, "RecursiveCharacterTextSplitter", FakeSplitter
    )

    result = ingest._chunk(input_docs)

    assert captured["chunk_size"] == 900
    assert captured["chunk_overlap"] == 120
    assert captured["docs"] == input_docs
    assert len(result) == 1


@pytest.mark.asyncio
async def test_create_index_calls_apply_vector_index(monkeypatch):
    captured = {}

    class FakeHNSWIndex:
        def __init__(self, **kwargs):
            captured["kwargs"] = kwargs

    class FakeStore:
        async def aapply_vector_index(self, index, concurrently):
            captured["index"] = index
            captured["concurrently"] = concurrently

    monkeypatch.setattr(ingest, "HNSWIndex", FakeHNSWIndex)

    await ingest._create_index(FakeStore())

    assert captured["kwargs"]["name"] == "hnsw_idx"
    assert captured["concurrently"] is True


@pytest.mark.asyncio
async def test_run_ingest_executes_happy_path(monkeypatch):
    docs = [Document(page_content="raw", metadata={})]
    chunks = [Document(page_content="chunk", metadata={})]
    captured = {}

    class FakeStore:
        async def aadd_documents(self, documents, concurrently):
            captured["documents"] = documents
            captured["concurrently"] = concurrently

    async def fake_get_vectorstore():
        return FakeStore()

    async def fake_create_index(store):
        captured["store_for_index"] = store

    monkeypatch.setattr(ingest, "_load_doc", lambda: docs)
    monkeypatch.setattr(ingest, "_chunk", lambda _docs: chunks)
    monkeypatch.setattr(
        ingest, "get_vectorstore", fake_get_vectorstore
    )
    monkeypatch.setattr(ingest, "_create_index", fake_create_index)

    await ingest.run_ingest()

    assert captured["documents"] == chunks
    assert captured["concurrently"] is True
    assert isinstance(captured["store_for_index"], FakeStore)


@pytest.mark.asyncio
async def test_run_ingest_exits_when_no_documents(monkeypatch):
    called = {"get_vectorstore": False}

    async def fake_get_vectorstore():
        called["get_vectorstore"] = True
        return None

    monkeypatch.setattr(ingest, "_load_doc", lambda: [])
    monkeypatch.setattr(
        ingest, "get_vectorstore", fake_get_vectorstore
    )

    await ingest.run_ingest()

    assert called["get_vectorstore"] is False
