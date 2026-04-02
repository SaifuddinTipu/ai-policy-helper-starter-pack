"""Unit tests for the RAG module."""
import numpy as np
from app.rag import LocalEmbedder, InMemoryStore, StubLLM, Metrics


def test_local_embedder_deterministic():
    emb = LocalEmbedder(dim=384)
    v1 = emb.embed("test text")
    v2 = emb.embed("test text")
    assert np.allclose(v1, v2)


def test_local_embedder_different_inputs():
    emb = LocalEmbedder(dim=384)
    v1 = emb.embed("hello")
    v2 = emb.embed("world")
    assert not np.allclose(v1, v2)


def test_local_embedder_normalized():
    emb = LocalEmbedder(dim=384)
    v = emb.embed("some text")
    norm = np.linalg.norm(v)
    assert abs(norm - 1.0) < 0.01


def test_inmemory_store_upsert_and_search():
    store = InMemoryStore(dim=4)
    vecs = [np.array([1, 0, 0, 0], dtype="float32"), np.array([0, 1, 0, 0], dtype="float32")]
    metas = [{"hash": "a", "text": "doc1"}, {"hash": "b", "text": "doc2"}]
    store.upsert(vecs, metas)
    results = store.search(np.array([1, 0, 0, 0], dtype="float32"), k=1)
    assert len(results) == 1
    assert results[0][1]["text"] == "doc1"


def test_inmemory_store_dedup():
    store = InMemoryStore(dim=4)
    v = np.array([1, 0, 0, 0], dtype="float32")
    meta = {"hash": "same", "text": "doc"}
    store.upsert([v], [meta])
    store.upsert([v], [meta])
    assert store.count() == 1


def test_inmemory_store_empty_search():
    store = InMemoryStore(dim=4)
    results = store.search(np.array([1, 0, 0, 0], dtype="float32"), k=4)
    assert results == []


def test_stub_llm_generates_answer():
    llm = StubLLM()
    contexts = [{"title": "Doc.md", "section": "Section1", "text": "Some policy text."}]
    answer = llm.generate("What is the policy?", contexts)
    assert len(answer) > 0
    assert "Doc.md" in answer


def test_stub_llm_empty_contexts():
    llm = StubLLM()
    answer = llm.generate("What?", [])
    assert "don't have enough information" in answer.lower()


def test_metrics_summary():
    m = Metrics()
    m.add_retrieval(10.0)
    m.add_retrieval(20.0)
    m.add_generation(50.0)
    s = m.summary()
    assert s["avg_retrieval_latency_ms"] == 15.0
    assert s["avg_generation_latency_ms"] == 50.0


def test_metrics_empty():
    m = Metrics()
    s = m.summary()
    assert s["avg_retrieval_latency_ms"] == 0.0
    assert s["avg_generation_latency_ms"] == 0.0
