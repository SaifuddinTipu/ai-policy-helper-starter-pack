'use client';
import React from 'react';
import { apiIngest, apiMetrics } from '@/lib/api';

type Metrics = {
  total_docs: number;
  total_chunks: number;
  avg_retrieval_latency_ms: number;
  avg_generation_latency_ms: number;
  embedding_model: string;
  llm_model: string;
  request_counts?: Record<string, number>;
};

export default function AdminPanel() {
  const [metrics, setMetrics] = React.useState<Metrics | null>(null);
  const [busy, setBusy] = React.useState(false);
  const [ingestResult, setIngestResult] = React.useState<string | null>(null);
  const [error, setError] = React.useState<string | null>(null);

  const refresh = async () => {
    try {
      const m = await apiMetrics();
      setMetrics(m);
      setError(null);
    } catch (e: any) {
      setError('Failed to load metrics. Is the backend running?');
    }
  };

  const ingest = async () => {
    setBusy(true);
    setError(null);
    setIngestResult(null);
    try {
      const res = await apiIngest();
      setIngestResult(`Indexed ${res.indexed_docs} docs, ${res.indexed_chunks} chunks`);
      await refresh();
    } catch (e: any) {
      setError('Ingestion failed. Check backend logs.');
    } finally {
      setBusy(false);
    }
  };

  React.useEffect(() => { refresh(); }, []);

  return (
    <div className="card">
      <h2>Admin Panel</h2>

      <div style={{ display: 'flex', gap: 8, marginBottom: 12, flexWrap: 'wrap' }}>
        <button className="btn" onClick={ingest} disabled={busy} aria-label="Ingest sample documents">
          {busy ? 'Indexing...' : 'Ingest sample docs'}
        </button>
        <button className="btn" onClick={refresh} aria-label="Refresh metrics">
          Refresh metrics
        </button>
      </div>

      {ingestResult && <div className="status-success" style={{ marginBottom: 10 }}>{ingestResult}</div>}
      {error && <div className="status-error" style={{ marginBottom: 10 }}>{error}</div>}

      {metrics && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 10 }}>
          <MetricCard label="Documents" value={metrics.total_docs} />
          <MetricCard label="Chunks" value={metrics.total_chunks} />
          <MetricCard label="Avg Retrieval" value={`${metrics.avg_retrieval_latency_ms.toFixed(1)}ms`} />
          <MetricCard label="Avg Generation" value={`${metrics.avg_generation_latency_ms.toFixed(1)}ms`} />
          <MetricCard label="Embedding Model" value={metrics.embedding_model} />
          <MetricCard label="LLM Model" value={metrics.llm_model} />
        </div>
      )}
    </div>
  );
}

function MetricCard({ label, value }: { label: string; value: string | number }) {
  return (
    <div style={{
      padding: '10px 14px',
      background: 'var(--color-bg)',
      borderRadius: 'var(--radius-sm)',
      border: '1px solid var(--color-border)',
    }}>
      <div style={{ fontSize: 11, color: 'var(--color-text-secondary)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
        {label}
      </div>
      <div style={{ fontSize: 16, fontWeight: 600, marginTop: 2, wordBreak: 'break-word' }}>
        {value}
      </div>
    </div>
  );
}
