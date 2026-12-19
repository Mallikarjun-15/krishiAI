import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, Bot, Landmark, Leaf, ShieldCheck, Sprout, Users } from 'lucide-react';
import { governmentApi } from '../services/api';
import { AlertBanner, LoadingSpinner, PageHeader, StatCard } from '../components/CommonUI';

export default function AdminDashboardPage() {
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    governmentApi
      .adminOverview()
      .then((res) => setOverview(res.data))
      .catch((err) => setError(err.response?.data?.error || 'Failed to load admin overview.'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading Admin Dashboard..." />;

  const c = overview?.counts || {};
  const mon = overview?.monitoring_status || {};

  return (
    <div className="space-y-6">
      <PageHeader
        title="Admin Dashboard"
        subtitle="System overview across farmer accounts, ML predictions, chatbot sessions, and automated government monitoring."
        action={
          <Link to="/admin/monitoring" className="krishi-btn-primary">
            <Activity className="h-4 w-4" /> Open Monitoring &amp; Logs
          </Link>
        }
      />

      {error && <AlertBanner type="error">{error}</AlertBanner>}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Total Users" value={c.users || 0} hint={`${c.farmers || 0} farmers`} icon={Users} />
        <StatCard label="Disease Scans" value={c.disease_predictions || 0} icon={Leaf} accent="leaf" />
        <StatCard label="Crop Reports" value={c.crop_recommendations || 0} icon={Sprout} accent="forest" />
        <StatCard label="Chatbot Turns" value={c.chat_turns || 0} icon={Bot} accent="sky" />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="krishi-card p-5 space-y-2">
          <div className="flex items-center gap-2 font-bold text-forest-950">
            <Landmark className="h-5 w-5 text-forest-700" />
            <span>Government Monitoring Status</span>
          </div>
          <p className="text-sm text-slate-700">
            Scheduler: <strong>{mon.enabled ? 'Enabled' : 'Disabled'}</strong> ({mon.schedule})
          </p>
          <p className="text-sm text-slate-700">
            Notifications Stored: <strong>{c.government_notifications || 0}</strong> ({c.monitoring_runs || 0}{' '}
            runs logged)
          </p>
          <p className="text-xs text-slate-500">
            Next scheduled run: {mon.next_scheduled_run ? new Date(mon.next_scheduled_run).toLocaleString() : 'N/A'}
          </p>
        </div>

        <div className="krishi-card p-5">
          <div className="flex items-center gap-2 font-bold text-forest-950 mb-3">
            <ShieldCheck className="h-5 w-5 text-forest-700" />
            <span>Recent Admin Activity</span>
          </div>
          {(overview?.recent_admin_activity || []).length === 0 ? (
            <p className="text-sm text-slate-500">No admin actions recorded yet.</p>
          ) : (
            <ul className="space-y-2 text-xs">
              {overview.recent_admin_activity.map((act) => (
                <li key={act.id} className="flex items-center justify-between rounded-lg bg-cream-50 p-2.5">
                  <span className="font-semibold text-forest-900">{act.action}</span>
                  <span className="text-slate-500">{new Date(act.created_at).toLocaleString()}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
