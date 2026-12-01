from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from src import api
from src.rag import llm, retriever, vector_store

client = TestClient(api.app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "AI Document Assistant",
    }


def test_ask_rejects_blank_question():
    response = client.post("/ask", json={"question": "   "})
    assert response.status_code == 400
    assert response.json()["detail"] == "Question must not be empty."


def test_ask_empty_retrieval_returns_fallback_without_calling_llm(monkeypatch):
    monkeypatch.setattr(
        api,
        "retrieve_documents",
        lambda q: {"documents": [[]], "metadatas": [[]]},
    )

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("generate_answer should not be called when no docs match")

    monkeypatch.setattr(api, "generate_answer", fail_if_called)

    response = client.post("/ask", json={"question": "How many leaves?"})
    assert response.status_code == 200
    assert response.json() == {
        "question": "How many leaves?",
        "answer": api.FALLBACK_ANSWER,
        "sources": [],
    }


def test_ask_returns_answer_and_deduplicated_sources(monkeypatch):
    monkeypatch.setattr(
        api,
        "retrieve_documents",
        lambda q: {
            "documents": [["Chunk 1", "Chunk 2"]],
            "metadatas": [[{"source": "leave_policy.txt"}, {"source": "leave_policy.txt"}]],
        },
    )
    monkeypatch.setattr(api, "generate_answer", lambda q, ctx: "15 paid days.")

    response = client.post("/ask", json={"question": "  How many paid leaves?  "})
    assert response.status_code == 200
    assert response.json() == {
        "question": "How many paid leaves?",
        "answer": "15 paid days.",
        "sources": ["leave_policy.txt"],
    }


def test_ask_returns_503_when_llm_fails(monkeypatch):
    monkeypatch.setattr(
        api,
        "retrieve_documents",
        lambda q: {"documents": [["Policy text"]], "metadatas": [[{"source": "a.txt"}]]},
    )

    def raise_llm(_q, _ctx):
        raise RuntimeError("GROQ_API_KEY missing")

    monkeypatch.setattr(api, "generate_answer", raise_llm)

    response = client.post("/ask", json={"question": "Policy details?"})
    assert response.status_code == 503


def test_retrieve_documents_handles_empty_and_small_collections(monkeypatch):
    fake_collection = MagicMock()
    fake_collection.count.return_value = 0
    monkeypatch.setattr(retriever, "get_collection", lambda: fake_collection)

    result = retriever.retrieve_documents("leave policy", n_results=3)
    assert result == {"documents": [[]], "metadatas": [[]]}
    fake_collection.query.assert_not_called()

    fake_collection.count.return_value = 1
    fake_model = MagicMock()
    fake_model.encode.return_value = [MagicMock(tolist=lambda: [0.1, 0.2])]
    monkeypatch.setattr(retriever, "get_embedding_model", lambda: fake_model)
    fake_collection.query.return_value = {"documents": [["doc"]], "metadatas": [[{"source": "a.txt"}]]}

    retriever.retrieve_documents("leave policy", n_results=5)
    fake_collection.query.assert_called_once_with(query_embeddings=[[0.1, 0.2]], n_results=1)


def test_store_documents_deletes_stale_chunks_before_upsert(monkeypatch):
    fake_collection = MagicMock()
    monkeypatch.setattr(vector_store, "get_collection", lambda: fake_collection)

    vector_store.store_documents(
        chunks=["c1", "c2"],
        embeddings=[[0.1], [0.2]],
        sources=["policy.txt", "policy.txt"],
    )

    fake_collection.delete.assert_called_once_with(where={"source": {"$in": ["policy.txt"]}})
    fake_collection.upsert.assert_called_once()


def test_store_documents_validates_lengths():
    with pytest.raises(ValueError):
        vector_store.store_documents(["c1"], [[0.1], [0.2]], ["a.txt"])


def test_get_groq_client_requires_api_key(monkeypatch):
    llm.get_groq_client.cache_clear()
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        llm.get_groq_client()
    llm.get_groq_client.cache_clear()
