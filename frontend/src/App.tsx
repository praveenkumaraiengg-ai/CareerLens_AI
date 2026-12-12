import { useEffect, useState } from 'react';

const API = 'http://localhost:8000';

type DocumentItem = { id: string; filename: string; type: string; chunks: number };

export default function App() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [resume, setResume] = useState<File | null>(null);
  const [job, setJob] = useState<File | null>(null);
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [analysis, setAnalysis] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');

  async function refreshDocuments() {
    try {
      const response = await fetch(`${API}/api/documents`);
      const data = await response.json();
      setDocuments(data.documents ?? []);
    } catch {
      setNotice('Backend is not reachable. Start the FastAPI server and refresh.');
    }
  }

  useEffect(() => { refreshDocuments(); }, []);

  async function upload(file: File | null, type: 'resume' | 'job') {
    if (!file) { setNotice(`Choose a ${type} file first.`); return; }
    const body = new FormData();
    body.append('file', file);
    setBusy(true); setNotice('');
    try {
      const response = await fetch(`${API}/api/upload?doc_type=${type}`, { method: 'POST', body });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Upload failed.');
      setNotice(`${file.name} uploaded and processed.`);
      await refreshDocuments();
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Upload failed.');
    } finally { setBusy(false); }
  }

  async function ask() {
    if (!question.trim()) return;
    setBusy(true); setAnswer(''); setNotice('');
    try {
      const response = await fetch(`${API}/api/chat`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Could not get an answer.');
      setAnswer(data.answer);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Request failed.');
    } finally { setBusy(false); }
  }

  async function analyze() {
    setBusy(true); setAnalysis(''); setNotice('');
    try {
      const response = await fetch(`${API}/api/analyze`, { method: 'POST' });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Analysis failed.');
      setAnalysis(data.analysis);
      setNotice(data.note || '');
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Analysis failed.');
    } finally { setBusy(false); }
  }

  return <main className="shell">
    <header className="topbar">
      <div className="brand-mark">CL</div>
      <div><div className="brand">CareerLens <span>AI</span></div><div className="tagline">A clearer view of your next career move</div></div>
      <div className="status"><i /> Local workspace</div>
    </header>

    <section className="hero">
      <p className="eyebrow">CAREER DOCUMENT ASSISTANT</p>
      <h1>Make your next move<br /><em>with more clarity.</em></h1>
      <p className="intro">Add your resume and a job description. CareerLens helps you explore the match, understand gaps, and ask questions about the documents you provided.</p>
    </section>

    <section className="grid">
      <article className="card upload-card">
        <div className="card-heading"><div><p className="eyebrow">01 / YOUR DOCUMENTS</p><h2>Bring the context</h2></div><span className="count">{documents.length} added</span></div>
        <div className="upload-row">
          <div className="upload-icon">CV</div>
          <div className="upload-copy"><strong>Resume</strong><small>PDF, DOCX or TXT</small><input type="file" accept=".pdf,.docx,.txt" onChange={e => setResume(e.target.files?.[0] ?? null)} /></div>
          <button onClick={() => upload(resume, 'resume')} disabled={busy}>Upload</button>
        </div>
        <div className="upload-row">
          <div className="upload-icon job">JD</div>
          <div className="upload-copy"><strong>Job description</strong><small>PDF, DOCX or TXT</small><input type="file" accept=".pdf,.docx,.txt" onChange={e => setJob(e.target.files?.[0] ?? null)} /></div>
          <button onClick={() => upload(job, 'job')} disabled={busy}>Upload</button>
        </div>
        <div className="document-list">
          {documents.length === 0 ? <span className="muted">Your uploaded files will appear here.</span> : documents.map(doc =>
            <div className="document-item" key={doc.id}><span>↳ {doc.filename}</span><small>{doc.type} · {doc.chunks} chunks</small></div>
          )}
        </div>
      </article>

      <article className="card analysis-card">
        <p className="eyebrow">02 / MATCH REVIEW</p><h2>See where you stand</h2>
        <p className="muted">Compare the experience in your resume with the requirements in the job description. The result is guidance, not a hiring decision.</p>
        <button className="primary wide" onClick={analyze} disabled={busy}>Generate match review <span>↗</span></button>
        {analysis && <div className="result">{analysis}</div>}
      </article>
    </section>

    <section className="card chat-card">
      <div><p className="eyebrow">03 / ASK CAREERLENS</p><h2>Explore your documents</h2><p className="muted">Ask things like “Which skills should I highlight?” or “What experience is missing from this role?”</p></div>
      <div className="ask-row"><input value={question} onChange={e => setQuestion(e.target.value)} onKeyDown={e => e.key === 'Enter' && ask()} placeholder="Ask a question about your resume or this role..." /><button className="primary" onClick={ask} disabled={busy}>Ask <span>↗</span></button></div>
      {answer && <div className="result answer">{answer}</div>}
    </section>
    {notice && <div className="notice">{notice}</div>}
    <footer>CareerLens AI <span>·</span> Built as a practical RAG learning project</footer>
  </main>;
}
