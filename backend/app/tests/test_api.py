"""API endpoint tests for the Policy Helper backend."""


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_metrics_initial(client):
    r = client.get("/api/metrics")
    assert r.status_code == 200
    data = r.json()
    assert "total_docs" in data
    assert "total_chunks" in data
    assert "embedding_model" in data
    assert "llm_model" in data
    assert "avg_retrieval_latency_ms" in data
    assert "avg_generation_latency_ms" in data


def test_ingest(client):
    r = client.post("/api/ingest")
    assert r.status_code == 200
    data = r.json()
    assert "indexed_docs" in data
    assert "indexed_chunks" in data
    assert data["indexed_chunks"] > 0


def test_ask_returns_citations(client):
    client.post("/api/ingest")
    r = client.post("/api/ask", json={"query": "What is the refund window for small appliances?"})
    assert r.status_code == 200
    data = r.json()
    assert "answer" in data
    assert isinstance(data["answer"], str)
    assert len(data["answer"]) > 0
    assert "citations" in data
    assert len(data["citations"]) > 0
    assert "chunks" in data
    assert len(data["chunks"]) > 0
    assert "metrics" in data


def test_ask_citations_have_title_and_section(client):
    client.post("/api/ingest")
    r = client.post("/api/ask", json={"query": "What is the warranty coverage?"})
    assert r.status_code == 200
    for citation in r.json()["citations"]:
        assert "title" in citation
        assert citation["title"] is not None


def test_ask_chunks_have_text(client):
    client.post("/api/ingest")
    r = client.post("/api/ask", json={"query": "Tell me about shipping"})
    assert r.status_code == 200
    for chunk in r.json()["chunks"]:
        assert "text" in chunk
        assert len(chunk["text"]) > 0


def test_ask_custom_k(client):
    client.post("/api/ingest")
    r = client.post("/api/ask", json={"query": "Returns policy", "k": 2})
    assert r.status_code == 200
    data = r.json()
    assert len(data["chunks"]) <= 2


def test_ask_empty_query_rejected(client):
    r = client.post("/api/ask", json={"query": ""})
    assert r.status_code == 422


def test_metrics_after_queries(client):
    client.post("/api/ingest")
    client.post("/api/ask", json={"query": "test query"})
    r = client.get("/api/metrics")
    assert r.status_code == 200
    data = r.json()
    assert data["total_chunks"] > 0
    assert data["total_docs"] > 0


def test_ask_response_includes_metrics(client):
    client.post("/api/ingest")
    r = client.post("/api/ask", json={"query": "shipping SLA"})
    assert r.status_code == 200
    metrics = r.json()["metrics"]
    assert "retrieval_ms" in metrics
    assert "generation_ms" in metrics
