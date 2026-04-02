import logging
import re
import time
from typing import Dict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .ingest import load_documents
from .models import (
    AskRequest,
    AskResponse,
    Chunk,
    Citation,
    IngestResponse,
    MetricsResponse,
)
from .rag import RAGEngine, build_chunks_from_docs
from .settings import settings

# ---- Structured logging ----
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("policy_helper")

app = FastAPI(
    title="AI Policy & Product Helper",
    description="RAG-powered policy assistant with citation support",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = RAGEngine()

# ---- Request counter ----
_request_counts: Dict[str, int] = {
    "ask": 0,
    "ingest": 0,
    "health": 0,
    "metrics": 0,
}


# ---- PDPA masking ----
_IC_PATTERN = re.compile(r"\b\d{6}[-]?\d{2}[-]?\d{4}\b")
_PHONE_PATTERN = re.compile(r"\b(?:\+?60|0)\d{1,2}[-\s]?\d{7,8}\b")
_EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")


def mask_pii(text: str) -> str:
    """Mask Malaysian IC numbers, phone numbers, and emails for PDPA compliance."""
    text = _IC_PATTERN.sub("[IC REDACTED]", text)
    text = _PHONE_PATTERN.sub("[PHONE REDACTED]", text)
    text = _EMAIL_PATTERN.sub("[EMAIL REDACTED]", text)
    return text


# ---- Request logging middleware ----
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    elapsed_ms = (time.time() - start) * 1000
    logger.info(
        "%s %s -> %d (%.1fms)",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    return response


@app.on_event("startup")
async def startup_log():
    logger.info(
        "Starting Policy Helper | LLM=%s | Embeddings=%s | VectorStore=%s",
        settings.llm_provider,
        settings.embedding_model,
        settings.vector_store,
    )


# ---- Endpoints ----
@app.get("/api/health")
def health():
    _request_counts["health"] += 1
    return {"status": "ok"}


@app.get("/api/metrics", response_model=MetricsResponse)
def metrics():
    _request_counts["metrics"] += 1
    s = engine.stats()
    s["request_counts"] = dict(_request_counts)
    return MetricsResponse(**s)


@app.post("/api/ingest", response_model=IngestResponse)
def ingest():
    _request_counts["ingest"] += 1
    logger.info("Starting document ingestion from %s", settings.data_dir)
    docs = load_documents(settings.data_dir)
    chunks = build_chunks_from_docs(docs, settings.chunk_size, settings.chunk_overlap)
    new_docs, new_chunks = engine.ingest_chunks(chunks)
    logger.info("Ingested %d new docs, %d new chunks", new_docs, new_chunks)
    return IngestResponse(indexed_docs=new_docs, indexed_chunks=new_chunks)


@app.post("/api/ask", response_model=AskResponse)
def ask(req: AskRequest):
    _request_counts["ask"] += 1
    logger.info("Query received: %s (k=%d)", req.query[:80], req.k or 4)

    # Mask PII in the incoming query
    safe_query = mask_pii(req.query)

    ctx = engine.retrieve(safe_query, k=req.k or 4)
    answer = engine.generate(safe_query, ctx)

    # Mask PII in the generated answer
    answer = mask_pii(answer)

    # Deduplicate citations while preserving order
    seen = set()
    citations = []
    for c in ctx:
        key = (c.get("title"), c.get("section"))
        if key not in seen:
            seen.add(key)
            citations.append(Citation(title=c.get("title"), section=c.get("section")))

    chunks = [
        Chunk(title=c.get("title"), section=c.get("section"), text=c.get("text"))
        for c in ctx
    ]
    stats = engine.stats()

    logger.info(
        "Answer generated | citations=%d | retrieval=%.1fms | generation=%.1fms",
        len(citations),
        stats["avg_retrieval_latency_ms"],
        stats["avg_generation_latency_ms"],
    )

    return AskResponse(
        query=req.query,
        answer=answer,
        citations=citations,
        chunks=chunks,
        metrics={
            "retrieval_ms": stats["avg_retrieval_latency_ms"],
            "generation_ms": stats["avg_generation_latency_ms"],
        },
    )
