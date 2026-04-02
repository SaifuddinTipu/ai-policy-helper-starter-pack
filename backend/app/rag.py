import hashlib
import logging
import time
import uuid
from typing import Dict, List, Tuple

import numpy as np
from qdrant_client import QdrantClient
from qdrant_client import models as qm

from .ingest import chunk_text, doc_hash
from .settings import settings

logger = logging.getLogger("policy_helper.rag")


# ---- Simple local embedder (deterministic) ----
class LocalEmbedder:
    """Hash-based deterministic pseudo-embedder for offline/stub usage."""

    def __init__(self, dim: int = 384):
        self.dim = dim

    def embed(self, text: str) -> np.ndarray:
        h = hashlib.sha1(text.encode("utf-8")).digest()
        rng_seed = int.from_bytes(h[:8], "big") % (2**32 - 1)
        rng = np.random.default_rng(rng_seed)
        v = rng.standard_normal(self.dim).astype("float32")
        v = v / (np.linalg.norm(v) + 1e-9)
        return v


# ---- Vector store abstraction ----
class InMemoryStore:
    """In-memory vector store with cosine similarity search."""

    def __init__(self, dim: int = 384):
        self.dim = dim
        self.vecs: List[np.ndarray] = []
        self.meta: List[Dict] = []
        self._hashes: set = set()

    def upsert(self, vectors: List[np.ndarray], metadatas: List[Dict]) -> int:
        added = 0
        for v, m in zip(vectors, metadatas):
            h = m.get("hash")
            if h and h in self._hashes:
                continue
            self.vecs.append(v.astype("float32"))
            self.meta.append(m)
            if h:
                self._hashes.add(h)
            added += 1
        return added

    def search(self, query: np.ndarray, k: int = 4) -> List[Tuple[float, Dict]]:
        if not self.vecs:
            return []
        A = np.vstack(self.vecs)
        q = query.reshape(1, -1)
        sims = (A @ q.T).ravel() / (
            np.linalg.norm(A, axis=1) * (np.linalg.norm(q) + 1e-9) + 1e-9
        )
        idx = np.argsort(-sims)[:k]
        return [(float(sims[i]), self.meta[i]) for i in idx]

    def count(self) -> int:
        return len(self.vecs)


class QdrantStore:
    """Qdrant-backed vector store."""

    def __init__(self, collection: str, dim: int = 384):
        self.client = QdrantClient(url="http://qdrant:6333", timeout=10.0)
        self.collection = collection
        self.dim = dim
        self._ensure_collection()

    def _ensure_collection(self):
        try:
            self.client.get_collection(self.collection)
        except Exception:
            self.client.recreate_collection(
                collection_name=self.collection,
                vectors_config=qm.VectorParams(
                    size=self.dim, distance=qm.Distance.COSINE
                ),
            )

    def upsert(self, vectors: List[np.ndarray], metadatas: List[Dict]) -> int:
        points = []
        for v, m in zip(vectors, metadatas):
            # Use UUID5 derived from the hash for stable, Qdrant-compatible IDs
            seed = m.get("hash") or hashlib.md5(str(m).encode()).hexdigest()
            pid = str(uuid.uuid5(uuid.NAMESPACE_DNS, seed))
            points.append(
                qm.PointStruct(id=pid, vector=v.tolist(), payload=m)
            )
        self.client.upsert(collection_name=self.collection, points=points)
        return len(points)

    def search(self, query: np.ndarray, k: int = 4) -> List[Tuple[float, Dict]]:
        res = self.client.search(
            collection_name=self.collection,
            query_vector=query.tolist(),
            limit=k,
            with_payload=True,
        )
        return [(float(r.score), dict(r.payload)) for r in res]

    def count(self) -> int:
        info = self.client.get_collection(self.collection)
        return info.points_count


# ---- LLM providers ----
SYSTEM_PROMPT = """You are a helpful company policy assistant for a Malaysian e-commerce company.

Rules:
- Answer questions accurately based ONLY on the provided source documents.
- Always cite your sources using the document title and section name.
- If the sources don't contain enough information, say so honestly.
- Be concise and direct.
- Follow PDPA guidelines: never expose personal identifiers.
- Use a friendly, professional tone."""


class StubLLM:
    """Deterministic offline LLM for development and testing."""

    def generate(self, query: str, contexts: List[Dict]) -> str:
        if not contexts:
            return "I don't have enough information to answer that question."

        lines = ["Based on the available policy documents:\n"]
        for c in contexts:
            title = c.get("title", "Unknown")
            section = c.get("section", "")
            text = c.get("text", "")
            citation = f"**{title}**"
            if section:
                citation += f" ({section})"
            lines.append(f"According to {citation}:")
            lines.append(f"> {text[:500]}{'...' if len(text) > 500 else ''}\n")
        return "\n".join(lines)


class OpenRouterLLM:
    """LLM via OpenRouter API (supports GPT-4o-mini, Claude, etc.)."""

    def __init__(self, api_key: str, model: str = "openai/gpt-4o-mini"):
        from openai import OpenAI

        self.client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
        )
        self.model = model

    def generate(self, query: str, contexts: List[Dict]) -> str:
        sources_text = ""
        for i, c in enumerate(contexts, 1):
            title = c.get("title", "Unknown")
            section = c.get("section", "")
            text = c.get("text", "")[:800]
            sources_text += f"\n[Source {i}] {title} | {section}\n{text}\n---"

        user_prompt = (
            f"Question: {query}\n\n"
            f"Available Sources:{sources_text}\n\n"
            "Provide a concise, accurate answer grounded in the sources above. "
            "Cite each source by its title and section. "
            "If the sources don't fully answer the question, say so."
        )

        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            max_tokens=1024,
        )
        return resp.choices[0].message.content


# ---- Metrics tracker ----
class Metrics:
    def __init__(self):
        self.t_retrieval: List[float] = []
        self.t_generation: List[float] = []

    def add_retrieval(self, ms: float):
        self.t_retrieval.append(ms)

    def add_generation(self, ms: float):
        self.t_generation.append(ms)

    def summary(self) -> Dict:
        avg_r = (
            sum(self.t_retrieval) / len(self.t_retrieval) if self.t_retrieval else 0.0
        )
        avg_g = (
            sum(self.t_generation) / len(self.t_generation)
            if self.t_generation
            else 0.0
        )
        return {
            "avg_retrieval_latency_ms": round(avg_r, 2),
            "avg_generation_latency_ms": round(avg_g, 2),
        }


# ---- RAG orchestrator ----
class RAGEngine:
    def __init__(self):
        self.embedder = LocalEmbedder(dim=384)

        # Vector store selection
        if settings.vector_store == "qdrant":
            try:
                self.store = QdrantStore(
                    collection=settings.collection_name, dim=384
                )
                logger.info("Connected to Qdrant vector store")
            except Exception as e:
                logger.warning("Qdrant unavailable (%s), falling back to in-memory", e)
                self.store = InMemoryStore(dim=384)
        else:
            self.store = InMemoryStore(dim=384)
            logger.info("Using in-memory vector store")

        # LLM selection
        if settings.llm_provider == "openrouter" and settings.openrouter_api_key:
            try:
                self.llm = OpenRouterLLM(
                    api_key=settings.openrouter_api_key,
                    model=settings.llm_model,
                )
                self.llm_name = f"openrouter:{settings.llm_model}"
                logger.info("Using OpenRouter LLM: %s", settings.llm_model)
            except Exception as e:
                logger.warning("OpenRouter init failed (%s), falling back to stub", e)
                self.llm = StubLLM()
                self.llm_name = "stub"
        else:
            self.llm = StubLLM()
            self.llm_name = "stub"
            logger.info("Using stub LLM (offline mode)")

        self.metrics = Metrics()
        self._doc_titles: set = set()
        self._chunk_count: int = 0

    def ingest_chunks(self, chunks: List[Dict]) -> Tuple[int, int]:
        vectors = []
        metas = []
        doc_titles_before = set(self._doc_titles)

        for ch in chunks:
            text = ch["text"]
            h = doc_hash(text)
            meta = {
                "id": h,
                "hash": h,
                "title": ch["title"],
                "section": ch.get("section"),
                "text": text,
            }
            v = self.embedder.embed(text)
            vectors.append(v)
            metas.append(meta)
            self._doc_titles.add(ch["title"])
            self._chunk_count += 1

        self.store.upsert(vectors, metas)
        new_docs = len(self._doc_titles) - len(doc_titles_before)
        return (new_docs, len(metas))

    def retrieve(self, query: str, k: int = 4) -> List[Dict]:
        t0 = time.time()
        qv = self.embedder.embed(query)
        results = self.store.search(qv, k=k)
        elapsed = (time.time() - t0) * 1000.0
        self.metrics.add_retrieval(elapsed)
        logger.debug("Retrieved %d chunks in %.1fms", len(results), elapsed)
        return [meta for _score, meta in results]

    def generate(self, query: str, contexts: List[Dict]) -> str:
        t0 = time.time()
        answer = self.llm.generate(query, contexts)
        elapsed = (time.time() - t0) * 1000.0
        self.metrics.add_generation(elapsed)
        logger.debug("Generated answer in %.1fms", elapsed)
        return answer

    def stats(self) -> Dict:
        m = self.metrics.summary()
        return {
            "total_docs": len(self._doc_titles),
            "total_chunks": self._chunk_count,
            "embedding_model": settings.embedding_model,
            "llm_model": self.llm_name,
            **m,
        }


# ---- Helpers ----
def build_chunks_from_docs(
    docs: List[Dict], chunk_size: int, overlap: int
) -> List[Dict]:
    out = []
    for d in docs:
        for ch in chunk_text(d["text"], chunk_size, overlap):
            out.append({"title": d["title"], "section": d["section"], "text": ch})
    return out
