from pydantic import BaseModel, Field
from typing import Any, Dict, List


class IngestResponse(BaseModel):
    indexed_docs: int
    indexed_chunks: int


class AskRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    k: int | None = Field(default=4, ge=1, le=20)


class Citation(BaseModel):
    title: str
    section: str | None = None


class Chunk(BaseModel):
    title: str
    section: str | None = None
    text: str


class AskResponse(BaseModel):
    query: str
    answer: str
    citations: List[Citation]
    chunks: List[Chunk]
    metrics: Dict[str, Any]


class MetricsResponse(BaseModel):
    total_docs: int
    total_chunks: int
    avg_retrieval_latency_ms: float
    avg_generation_latency_ms: float
    embedding_model: str
    llm_model: str
    request_counts: Dict[str, int] = {}
