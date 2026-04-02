'use client';
import React from 'react';
import { apiAsk } from '@/lib/api';

type Citation = { title: string; section?: string };
type ChunkData = { title: string; section?: string; text: string };
type Message = {
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
  chunks?: ChunkData[];
  metrics?: { retrieval_ms: number; generation_ms: number };
};

export default function Chat() {
  const [messages, setMessages] = React.useState<Message[]>([]);
  const [query, setQuery] = React.useState('');
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const chatEndRef = React.useRef<HTMLDivElement>(null);

  React.useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const send = async () => {
    const q = query.trim();
    if (!q || loading) return;
    setError(null);
    setMessages(m => [...m, { role: 'user', content: q }]);
    setQuery('');
    setLoading(true);
    try {
      const res = await apiAsk(q);
      setMessages(m => [...m, {
        role: 'assistant',
        content: res.answer,
        citations: res.citations,
        chunks: res.chunks,
        metrics: res.metrics,
      }]);
    } catch (e: any) {
      const msg = e?.message || 'Something went wrong. Please try again.';
      setError(msg);
      setMessages(m => [...m, { role: 'assistant', content: `Error: ${msg}` }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card">
      <h2>Chat</h2>

      {/* Message area */}
      <div
        role="log"
        aria-label="Chat messages"
        aria-live="polite"
        style={{
          minHeight: 120,
          maxHeight: 420,
          overflowY: 'auto',
          padding: 12,
          border: '1px solid var(--color-border)',
          borderRadius: 'var(--radius-md)',
          marginBottom: 12,
          background: 'var(--color-bg)',
        }}
      >
        {messages.length === 0 && (
          <p style={{ color: 'var(--color-text-secondary)', fontSize: 14, textAlign: 'center', padding: 24 }}>
            Ask a question about company policies, products, or shipping.
          </p>
        )}
        {messages.map((m, i) => (
          <div key={i} style={{ marginBottom: 16 }}>
            {/* Role label */}
            <div style={{
              fontSize: 12,
              fontWeight: 600,
              color: m.role === 'user' ? 'var(--color-primary)' : 'var(--color-text-secondary)',
              marginBottom: 4,
              textTransform: 'uppercase',
              letterSpacing: '0.5px',
            }}>
              {m.role === 'user' ? 'You' : 'Assistant'}
            </div>

            {/* Message content */}
            <div style={{
              background: m.role === 'user' ? '#f0f4ff' : 'var(--color-surface)',
              padding: '10px 14px',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--color-border)',
              whiteSpace: 'pre-wrap',
              lineHeight: 1.6,
              fontSize: 14,
            }}>
              {m.content}
            </div>

            {/* Citations */}
            {m.citations && m.citations.length > 0 && (
              <div style={{ marginTop: 8 }}>
                <span style={{ fontSize: 11, color: 'var(--color-text-secondary)', marginRight: 6 }}>Sources:</span>
                {m.citations.map((c, idx) => (
                  <span key={idx} className="badge" title={c.section || 'Full document'}>
                    {c.title}{c.section ? ` — ${c.section}` : ''}
                  </span>
                ))}
              </div>
            )}

            {/* Expandable chunks */}
            {m.chunks && m.chunks.length > 0 && (
              <details style={{ marginTop: 8 }}>
                <summary style={{
                  cursor: 'pointer',
                  fontSize: 13,
                  color: 'var(--color-primary)',
                  fontWeight: 500,
                }}>
                  View supporting chunks ({m.chunks.length})
                </summary>
                <div style={{ marginTop: 8 }}>
                  {m.chunks.map((c, idx) => (
                    <div key={idx} style={{
                      padding: 12,
                      background: 'var(--color-code-bg)',
                      borderRadius: 'var(--radius-sm)',
                      marginBottom: 8,
                      border: '1px solid var(--color-border)',
                    }}>
                      <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 4, color: 'var(--color-badge-text)' }}>
                        {c.title}{c.section ? ` — ${c.section}` : ''}
                      </div>
                      <div style={{ whiteSpace: 'pre-wrap', fontSize: 13, lineHeight: 1.5 }}>{c.text}</div>
                    </div>
                  ))}
                </div>
              </details>
            )}

            {/* Response metrics */}
            {m.metrics && (
              <div style={{ marginTop: 6, fontSize: 11, color: 'var(--color-text-secondary)' }}>
                Retrieval: {m.metrics.retrieval_ms.toFixed(1)}ms | Generation: {m.metrics.generation_ms.toFixed(1)}ms
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div style={{ textAlign: 'center', padding: 12, color: 'var(--color-text-secondary)', fontSize: 14 }}>
            Searching documents and generating answer...
          </div>
        )}
        <div ref={chatEndRef} />
      </div>

      {/* Error banner */}
      {error && (
        <div className="status-error" style={{ marginBottom: 10 }}>
          {error}
        </div>
      )}

      {/* Input */}
      <div style={{ display: 'flex', gap: 8 }}>
        <input
          type="text"
          aria-label="Ask a question"
          placeholder="Ask about policies, products, shipping..."
          value={query}
          onChange={e => setQuery(e.target.value)}
          onKeyDown={e => { if (e.key === 'Enter') send(); }}
          disabled={loading}
          style={{
            flex: 1,
            padding: '10px 14px',
            borderRadius: 'var(--radius-sm)',
            border: '1px solid var(--color-border)',
            fontSize: 14,
            outline: 'none',
          }}
        />
        <button
          className="btn btn-primary"
          onClick={send}
          disabled={loading || !query.trim()}
          aria-label="Send message"
        >
          {loading ? 'Thinking...' : 'Send'}
        </button>
      </div>
    </div>
  );
}
