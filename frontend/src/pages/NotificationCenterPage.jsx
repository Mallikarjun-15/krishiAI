import React, { useEffect, useState } from 'react';
import { Bell, CheckCheck, ExternalLink, Search } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { governmentApi } from '../services/api';
import { LoadingSpinner, PageHeader } from '../components/CommonUI';

const CATEGORIES = ['All', 'Central Ministry', 'Income Support', 'Crop Insurance', 'Scheme Discovery', 'State Welfare'];

export default function NotificationCenterPage() {
  const { user, language, refreshUnreadCount } = useAuth();
  const [items, setItems] = useState([]);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [dateFrom, setDateFrom] = useState('');
  const [sort, setSort] = useState('newest');
  const [expandedId, setExpandedId] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadNotifications = async () => {
    setLoading(true);
    try {
      const { data } = await governmentApi.notifications({
        search,
        category: category === 'All' ? '' : category,
        date_from: dateFrom,
        sort,
      });
      setItems(data.notifications || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadNotifications();
  }, [category, dateFrom, sort]);

  const handleMarkRead = async (id) => {
    if (!user) return;
    await governmentApi.markRead(id);
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    refreshUnreadCount();
  };

  const handleMarkAllRead = async () => {
    if (!user) return;
    await governmentApi.markAllRead();
    setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
    refreshUnreadCount();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notification Center"
        subtitle="Track verified government agricultural updates with search, filters, and multilingual summaries."
        action={
          user && (
            <button onClick={handleMarkAllRead} className="krishi-btn-secondary">
              <CheckCheck className="h-4 w-4 text-forest-700" /> Mark All Read
            </button>
          )
        }
      />

      {/* Filter Bar */}
      <div className="krishi-card grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="flex items-center gap-2 rounded-xl border border-forest-200 px-3 py-2">
          <Search className="h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadNotifications()}
            placeholder="Search updates..."
            className="w-full text-sm focus:outline-none"
          />
          <button
            type="button"
            onClick={loadNotifications}
            className="rounded-lg bg-forest-700 px-2.5 py-1 text-xs font-semibold text-white hover:bg-forest-800"
          >
            Go
          </button>
        </div>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="rounded-xl border border-forest-200 bg-white px-3 py-2 text-sm"
        >
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>
              Category: {c}
            </option>
          ))}
        </select>
        <input
          type="date"
          value={dateFrom}
          onChange={(e) => setDateFrom(e.target.value)}
          className="rounded-xl border border-forest-200 px-3 py-2 text-sm"
        />
        <select
          value={sort}
          onChange={(e) => setSort(e.target.value)}
          className="rounded-xl border border-forest-200 bg-white px-3 py-2 text-sm"
        >
          <option value="newest">Sort: Newest First</option>
          <option value="oldest">Sort: Oldest First</option>
        </select>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading notifications..." />
      ) : items.length === 0 ? (
        <div className="krishi-card p-8 text-center text-sm text-slate-500">
          <Bell className="mx-auto h-10 w-10 text-forest-300" />
          <p className="mt-2">No notifications match the selected filters.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((n) => {
            const summary = n.summaries?.[language] || n.summary;
            const expanded = expandedId === n.id;
            return (
              <div
                key={n.id}
                className={`krishi-card p-5 transition ${
                  !n.is_read ? 'border-l-4 border-l-forest-600' : 'opacity-90'
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      {!n.is_read && user && (
                        <span className="h-2 w-2 rounded-full bg-forest-600" title="Unread" />
                      )}
                      <h3 className="text-base font-bold text-forest-950">{n.title}</h3>
                    </div>
                    <p className="mt-0.5 text-xs text-slate-500">
                      {n.scheme_name} • {n.department} • Published: {n.published_date}
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    <span className="rounded-full bg-forest-50 px-2.5 py-0.5 text-xs font-semibold text-forest-800">
                      {n.category}
                    </span>
                    {user && !n.is_read && (
                      <button
                        onClick={() => handleMarkRead(n.id)}
                        className="rounded-lg border border-forest-200 px-2.5 py-1 text-xs font-semibold text-forest-700 hover:bg-forest-50"
                      >
                        Mark Read
                      </button>
                    )}
                  </div>
                </div>

                <p className="mt-2.5 text-sm text-slate-700">{summary}</p>

                {expanded && (
                  <div className="mt-3 rounded-xl bg-cream-50 p-3 text-xs text-slate-700 space-y-1">
                    <p><strong>Eligibility:</strong> {n.eligibility}</p>
                    <p><strong>Deadline:</strong> {n.deadline}</p>
                    <p><strong>Detected at:</strong> {new Date(n.detected_at).toLocaleString()}</p>
                  </div>
                )}

                <div className="mt-3 flex items-center justify-between text-xs">
                  <button
                    onClick={() => setExpandedId(expanded ? null : n.id)}
                    className="font-semibold text-forest-700 hover:underline"
                  >
                    {expanded ? 'Show Less' : 'Read More'}
                  </button>
                  <a
                    href={n.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-semibold text-forest-700 hover:underline"
                  >
                    Official Source <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
