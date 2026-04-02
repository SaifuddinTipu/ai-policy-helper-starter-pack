# AI Policy & Product Helper

A local-first **RAG (Retrieval-Augmented Generation)** application for answering company policy questions with source citations. Built with **FastAPI**, **Next.js**, and **Qdrant**.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Docker Compose                        │
│                                                          │
│  ┌──────────┐    ┌──────────────────┐    ┌───────────┐  │
│  │ Frontend  │───▶│     Backend      │───▶│  Qdrant   │  │
│  │ Next.js   │    │     FastAPI      │    │ VectorDB  │  │
│  │ :3010     │    │     :8000        │    │ :6333     │  │
│  └──────────┘    └──────────────────┘    └───────────┘  │
│                          │                               │
│                    ┌─────┴──────┐                        │
│                    │  RAG Engine │                        │
│                    ├────────────┤                        │
│                    │ Embedder   │ (local hash-based)     │
│                    │ VectorStore│ (Qdrant/in-memory)     │
│                    │ LLM        │ (stub/OpenRouter)      │
│                    │ Metrics    │ (latency tracking)     │
│                    └────────────┘                        │
└─────────────────────────────────────────────────────────┘
```

### RAG Pipeline Flow

```
Query → PII Masking → Embedding → Vector Search (top-k) → LLM Generation → Response
                                                                    │
Document Ingestion: Load .md files → Split by sections → Chunk → Embed → Upsert to Qdrant
```

## Quick Start

### 1. Copy environment file

```bash
cp .env.example .env
```

### 2. Run all services

```bash
docker compose up --build
```

### 3. Open the app

| Service  | URL                          |
|----------|------------------------------|
| Frontend | http://localhost:3010         |
| Backend  | http://localhost:8000/docs    |
| Qdrant   | http://localhost:6333         |

### 4. Ingest documents

Click **"Ingest sample docs"** in the Admin panel, or:

```bash
curl -X POST http://localhost:8000/api/ingest
```

### 5. Ask a question

```bash
curl -X POST http://localhost:8000/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"query":"Can a customer return a damaged blender after 20 days?"}'
```

## API Reference

| Endpoint          | Method | Description                          |
|-------------------|--------|--------------------------------------|
| `/api/health`     | GET    | Health check                         |
| `/api/metrics`    | GET    | Metrics (docs, chunks, latencies)    |
| `/api/ingest`     | POST   | Ingest sample documents              |
| `/api/ask`        | POST   | Ask a question (body: `{query, k}`)  |

### Ask Response Schema

```json
{
  "query": "...",
  "answer": "...",
  "citations": [{"title": "Returns_and_Refunds.md", "section": "Refund Windows"}],
  "chunks": [{"title": "...", "section": "...", "text": "..."}],
  "metrics": {"retrieval_ms": 1.5, "generation_ms": 0.3}
}
```

## Running Tests

```bash
# Inside Docker
docker compose run --rm backend pytest -q

# Or locally (with virtual environment)
cd backend
python -m pytest app/tests/ -q
```

### Test Coverage

- **test_api.py** — API endpoint tests (health, metrics, ingest, ask, citations, validation)
- **test_ingest.py** — Document loading, section splitting, chunking, hashing
- **test_rag.py** — Embedder determinism, vector store operations, LLM stubs, metrics
- **test_pdpa.py** — PII masking (IC numbers, emails, phone numbers)

## LLM Configuration

| Mode         | Config                                         | Use Case          |
|--------------|-------------------------------------------------|-------------------|
| **Stub**     | `LLM_PROVIDER=stub` (default)                  | Development/CI    |
| **OpenRouter** | `LLM_PROVIDER=openrouter` + `OPENROUTER_API_KEY` | Demo/Production |

The stub LLM requires no API key and runs instantly — ideal for development and testing.

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI endpoints, PDPA masking, logging middleware
│   │   ├── settings.py      # Environment-based configuration
│   │   ├── models.py        # Pydantic request/response schemas
│   │   ├── rag.py           # RAG engine: embedder, vector store, LLM, metrics
│   │   ├── ingest.py        # Document loader, section splitter, chunker
│   │   └── tests/           # Comprehensive test suite
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── app/                  # Next.js pages and layout
│   ├── components/
│   │   ├── Chat.tsx          # Chat UI with citations and chunk expansion
│   │   └── AdminPanel.tsx    # Ingestion control and metrics dashboard
│   ├── lib/api.ts            # Typed API client with error handling
│   ├── package.json
│   └── Dockerfile
├── data/                     # Sample policy documents (6 .md files)
├── docker-compose.yml        # Orchestrates all three services
├── Makefile                  # dev, test, fmt targets
└── .env.example              # Configuration template
```

## Key Features

- **Citation Support**: Every answer includes source document titles and sections
- **Expandable Chunks**: Click to see the raw text chunks used for the answer
- **PDPA Compliance**: Automatic masking of Malaysian IC numbers, phone numbers, and emails
- **Structured Logging**: Request/response logging with timing metrics
- **Request Metrics**: Track query counts, retrieval/generation latency
- **Input Validation**: Pydantic schemas with constraints (query length, k range)
- **Deduplication**: SHA-256 hashing prevents duplicate chunk ingestion
- **Graceful Fallbacks**: Qdrant → in-memory, OpenRouter → stub LLM

## Trade-offs & Decisions

1. **Hash-based embeddings (stub mode)**: The local embedder uses SHA-1 seeded random vectors instead of real semantic embeddings. This makes retrieval effectively random in stub mode but ensures deterministic, offline operation. In production (OpenRouter mode), the real LLM compensates by synthesizing answers from whatever chunks are retrieved.

2. **Token-based chunking**: Simple whitespace tokenization with configurable overlap. Trade-off: may split mid-sentence. Benefit: predictable chunk sizes, fast, no external dependencies.

3. **No streaming**: Responses are returned as complete JSON. Keeps implementation simple and testable. Streaming would improve perceived latency for longer answers.

4. **Single-process metrics**: Request counters and latency tracking are in-memory. Resets on restart. For production, would use Prometheus/StatsD.

5. **CORS wildcard**: Set to `*` for local development convenience. Should be restricted in production.

## What I'd Ship Next

- **Semantic embeddings**: Use sentence-transformers or OpenAI embeddings for real semantic search
- **Streaming responses**: SSE-based streaming for better UX on longer answers
- **MMR reranking**: Maximal Marginal Relevance to diversify retrieved chunks
- **Persistent metrics**: Prometheus integration for production monitoring
- **File upload**: Allow users to upload their own policy documents
- **Conversation memory**: Multi-turn context for follow-up questions
- **Eval script**: Automated accuracy evaluation against known Q&A pairs
