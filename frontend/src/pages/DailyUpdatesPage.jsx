import React, { useEffect, useState } from 'react';
import { Calendar, ExternalLink, Newspaper } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { governmentApi } from '../services/api';
import { LoadingSpinner, PageHeader } from '../components/CommonUI';

export default function DailyUpdatesPage() {
  const { language } = useAuth();
  const [updates, setUpdates] = useState([]);
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      governmentApi.notifications({ limit: 40 }),
      governmentApi.monitoringStatus(),
    ])
      .then(([notifRes, statusRes]) => {
        setUpdates(notifRes.data.notifications || []);
        setStatus(statusRes.data);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading official daily government updates..." />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Daily Official Government Updates"
        subtitle="Automatically monitored daily at 8:00 AM IST across agriwelfare.gov.in, myscheme.gov.in, pmkisan.gov.in, pmfby.gov.in, and raitamitra.karnataka.gov.in."
      />

      {status && (
        <div className="krishi-card flex flex-wrap items-center justify-between gap-4 p-4 text-xs">
          <div>
            <span className="font-semibold text-forest-900">Monitoring Schedule: </span>
            <span>{status.schedule} ({status.enabled ? 'Active' : 'Paused'})</span>
          </div>
          <div>
            <span className="font-semibold text-forest-900">Last Check: </span>
            <span>
              {status.last_run?.started_at
                ? new Date(status.last_run.started_at).toLocaleString()
                : 'Not run yet'}
            </span>
          </div>
        </div>
      )}

      {updates.length === 0 ? (
        <div className="krishi-card p-8 text-center text-sm text-slate-500">
          <Newspaper className="mx-auto h-10 w-10 text-forest-300" />
          <p className="mt-3">
            No new announcements published yet. An administrator can run a manual portal check or wait for the
            daily 8:00 AM IST scheduled scan.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {updates.map((item) => {
            const localizedSummary = item.summaries?.[language] || item.summary;
            return (
              <article key={item.id} className="krishi-card p-5 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="rounded-full bg-forest-100 px-3 py-0.5 text-xs font-semibold text-forest-800">
                    {item.category}
                  </span>
                  <span className="inline-flex items-center gap-1 text-xs text-slate-500">
                    <Calendar className="h-3.5 w-3.5" /> Published: {item.published_date} • Detected:{' '}
                    {new Date(item.detected_at).toLocaleDateString()}
                  </span>
                </div>
                <h2 className="text-lg font-bold text-forest-950">{item.title}</h2>
                <p className="text-xs font-medium text-forest-700">
                  {item.scheme_name} — {item.department}
                </p>
                <p className="text-sm text-slate-700 leading-relaxed">{localizedSummary}</p>
                <div className="flex flex-wrap items-center justify-between gap-2 pt-2 text-xs text-slate-600 border-t border-forest-100">
                  <span>Deadline: {item.deadline}</span>
                  <a
                    href={item.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-semibold text-forest-700 hover:underline"
                  >
                    Read Official Notice <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
