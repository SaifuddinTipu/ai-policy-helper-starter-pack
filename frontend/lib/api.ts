const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000';

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  let res: Response;
  try {
    res = await fetch(url, options);
  } catch {
    throw new Error('Cannot reach the backend. Is the server running?');
  }
  if (!res.ok) {
    const text = await res.text().catch(() => '');
    throw new Error(`Request failed (${res.status}): ${text || res.statusText}`);
  }
  return res.json();
}

export async function apiAsk(query: string, k: number = 4) {
  return apiFetch<{
    query: string;
    answer: string;
    citations: { title: string; section?: string }[];
    chunks: { title: string; section?: string; text: string }[];
    metrics: { retrieval_ms: number; generation_ms: number };
  }>('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, k }),
  });
}

export async function apiIngest() {
  return apiFetch<{ indexed_docs: number; indexed_chunks: number }>('/api/ingest', {
    method: 'POST',
  });
}

export async function apiMetrics() {
  return apiFetch<{
    total_docs: number;
    total_chunks: number;
    avg_retrieval_latency_ms: number;
    avg_generation_latency_ms: number;
    embedding_model: string;
    llm_model: string;
    request_counts?: Record<string, number>;
  }>('/api/metrics');
}
