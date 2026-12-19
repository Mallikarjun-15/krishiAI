import React, { useEffect, useState } from 'react';
import { ExternalLink, Landmark, Loader2, Search, Send } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { governmentApi } from '../services/api';
import { AlertBanner, PageHeader } from '../components/CommonUI';

export default function GovernmentSchemesPage() {
  const { language } = useAuth();
  const [schemes, setSchemes] = useState([]);
  const [search, setSearch] = useState('');
  const [question, setQuestion] = useState('');
  const [asking, setAsking] = useState(false);
  const [ragAnswer, setRagAnswer] = useState(null);
  const [error, setError] = useState('');

  const loadSchemes = async (q = '') => {
    try {
      const { data } = await governmentApi.schemes({ search: q });
      setSchemes(data.schemes || []);
    } catch {
      setError('Could not load government schemes.');
    }
  };

  useEffect(() => {
    loadSchemes();
  }, []);

  const handleAsk = async (e) => {
    e.preventDefault();
    if (!question.trim()) return;
    setError('');
    setAsking(true);
    try {
      const { data } = await governmentApi.ask({ query: question, language });
      setRagAnswer(data);
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to query scheme assistant.');
    } finally {
      setAsking(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Verified Government Agricultural Schemes"
        subtitle="Ask eligibility, benefits, required documents, and application questions sourced from official government portals."
      />

      {error && <AlertBanner type="error">{error}</AlertBanner>}

      {/* Scheme Q&A Box */}
      <div className="krishi-card p-6 space-y-4">
        <h2 className="text-base font-bold text-forest-950">Ask About Government Schemes</h2>
        <form onSubmit={handleAsk} className="flex flex-wrap gap-2">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="e.g., How do I apply for PM-KISAN or PMFBY crop insurance?"
            className="flex-1 min-w-[240px] rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
          />
          <button type="submit" disabled={asking} className="krishi-btn-primary">
            {asking ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            <span>Ask Assistant</span>
          </button>
        </form>

        {ragAnswer && (
          <div className="rounded-xl border border-forest-200 bg-cream-50 p-4 space-y-3 text-sm">
            <p className="whitespace-pre-wrap leading-relaxed text-slate-800">{ragAnswer.answer}</p>
            {ragAnswer.citations?.length > 0 && (
              <div className="border-t border-forest-100 pt-2 text-xs">
                <p className="font-semibold text-forest-900">Official Citations:</p>
                {ragAnswer.citations.map((c) => (
                  <a
                    key={c.source_url}
                    href={c.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-1 flex items-center gap-1 text-forest-700 hover:underline"
                  >
                    <ExternalLink className="h-3 w-3" /> {c.scheme_name} — {c.source_url} (Effective: {c.effective_date})
                  </a>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Directory Search */}
      <div className="flex items-center gap-2 rounded-xl border border-forest-200 bg-white px-3.5 py-2.5 max-w-md">
        <Search className="h-4 w-4 text-slate-400" />
        <input
          type="text"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            loadSchemes(e.target.value);
          }}
          placeholder="Filter schemes (PM-KISAN, PMFBY, KCC, Raita Mitra...)"
          className="w-full text-sm focus:outline-none"
        />
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        {schemes.map((s) => (
          <div key={s.scheme_id} className="krishi-card p-5 space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <Landmark className="h-5 w-5 text-forest-700 shrink-0" />
                <h3 className="text-base font-bold text-forest-950">{s.scheme_name}</h3>
              </div>
              <span className="rounded-full bg-forest-50 px-2.5 py-0.5 text-xs font-semibold text-forest-800">
                {s.category}
              </span>
            </div>
            <p className="text-xs text-slate-500">{s.department}</p>
            <p className="text-sm text-slate-700">{s.summary}</p>
            <div className="space-y-1.5 rounded-xl bg-cream-50 p-3 text-xs text-slate-700">
              <p><strong>Eligibility:</strong> {s.eligibility}</p>
              <p><strong>Benefits:</strong> {s.benefits}</p>
              <p><strong>How to Apply:</strong> {s.application_procedure}</p>
              <p><strong>Documents:</strong> {(s.required_documents || []).join(', ')}</p>
              <p><strong>Deadline:</strong> {s.deadline_info}</p>
            </div>
            <div className="flex items-center justify-between text-xs pt-1">
              <span className="text-slate-500">Effective: {s.effective_date}</span>
              <a
                href={s.source_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 font-semibold text-forest-700 hover:underline"
              >
                Official Portal <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
