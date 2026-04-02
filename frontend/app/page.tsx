import Chat from '@/components/Chat';
import AdminPanel from '@/components/AdminPanel';

export default function Page() {
  return (
    <main>
      <header style={{ marginBottom: 24 }}>
        <h1>AI Policy &amp; Product Helper</h1>
        <p style={{ color: 'var(--color-text-secondary)', fontSize: 15 }}>
          RAG-powered assistant for company policies. Ingest documents, ask questions, and see cited sources.
        </p>
      </header>
      <AdminPanel />
      <Chat />
      <div className="card">
        <h3>Quick Test</h3>
        <p style={{ fontSize: 14, color: 'var(--color-text-secondary)', marginBottom: 8 }}>
          After ingesting docs, try these questions:
        </p>
        <ol style={{ fontSize: 14, paddingLeft: 20, lineHeight: 1.8 }}>
          <li><em>Can a customer return a damaged blender after 20 days?</em></li>
          <li><em>What&apos;s the shipping SLA to East Malaysia for bulky items?</em></li>
          <li><em>What products are available and what are their prices?</em></li>
        </ol>
      </div>
    </main>
  );
}
