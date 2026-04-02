import './globals.css';

export const metadata = {
  title: 'AI Policy Helper',
  description: 'RAG-powered policy assistant with citation support',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div style={{ maxWidth: 860, margin: '0 auto', padding: '24px 16px' }}>
          {children}
        </div>
      </body>
    </html>
  );
}
