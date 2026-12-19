import React, { useEffect, useState } from 'react';
import { History, Trash2 } from 'lucide-react';
import { chatApi } from '../services/api';
import { LoadingSpinner, PageHeader } from '../components/CommonUI';

export default function ChatHistoryPage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    chatApi
      .history({ limit: 100 })
      .then((res) => setItems(res.data.history || []))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleClearAll = async () => {
    await chatApi.clearHistory();
    setItems([]);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Conversation History"
        subtitle="Review your past AI Chatbot and Voice Assistant interactions saved in MongoDB."
        action={
          items.length > 0 && (
            <button onClick={handleClearAll} className="krishi-btn-secondary">
              <Trash2 className="h-4 w-4" /> Clear All History
            </button>
          )
        }
      />

      {loading ? (
        <LoadingSpinner label="Loading chat history..." />
      ) : items.length === 0 ? (
        <div className="krishi-card p-8 text-center text-sm text-slate-500">
          <History className="mx-auto h-10 w-10 text-forest-300" />
          <p className="mt-2">No saved conversations yet.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {items.map((item) => (
            <div key={item.id} className="krishi-card p-5 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
                <span>
                  Mode: <strong className="uppercase">{item.input_type}</strong> • Language:{' '}
                  <strong className="uppercase">{item.language}</strong>
                </span>
                <span>{new Date(item.created_at).toLocaleString()}</span>
              </div>
              <div className="rounded-xl bg-forest-50 p-3 text-sm font-medium text-forest-950">
                Farmer: {item.user_message}
              </div>
              <div className="rounded-xl bg-cream-50 p-3 text-sm text-slate-800 whitespace-pre-wrap">
                KrishiAI: {item.assistant_response}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
