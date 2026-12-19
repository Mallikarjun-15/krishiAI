import React, { useEffect, useState } from 'react';
import { Activity, Play, Power } from 'lucide-react';
import { governmentApi } from '../services/api';
import { AlertBanner, LoadingSpinner, PageHeader } from '../components/CommonUI';

export default function AdminMonitoringPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const res = await governmentApi.adminLogs({ limit: 25 });
      setData(res.data);
    } catch (err) {
      setError(err.response?.data?.error || 'Could not load monitoring logs.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, []);

  const handleManualRun = async () => {
    setRunning(true);
    setError('');
    setMessage('');
    try {
      const res = await governmentApi.runMonitoring();
      const count = res.data?.new_updates?.length || 0;
      setMessage(`Manual check completed. Newly detected verified updates: ${count}.`);
      await fetchLogs();
    } catch (err) {
      setError(err.response?.data?.error || 'Manual monitoring run failed.');
    } finally {
      setRunning(false);
    }
  };

  const handleToggle = async () => {
    const current = Boolean(data?.status?.enabled);
    try {
      await governmentApi.toggleMonitoring(!current);
      setMessage(`Daily 8 AM IST monitoring ${!current ? 'enabled' : 'disabled'}.`);
      await fetchLogs();
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to toggle scheduler.');
    }
  };

  if (loading) return <LoadingSpinner label="Loading monitoring logs..." />;

  const status = data?.status || {};
  const logs = data?.logs || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Admin Monitoring & Logs"
        subtitle="Inspect official portal checks, failed source probes, detected updates, and manually trigger or toggle the daily 8:00 AM IST worker."
        action={
          <>
            <button onClick={handleToggle} className="krishi-btn-secondary">
              <Power className="h-4 w-4" /> {status.enabled ? 'Disable Schedule' : 'Enable Schedule'}
            </button>
            <button onClick={handleManualRun} disabled={running} className="krishi-btn-primary">
              <Play className="h-4 w-4" /> {running ? 'Scanning Portals...' : 'Run Check Now'}
            </button>
          </>
        }
      />

      {message && <AlertBanner type="success">{message}</AlertBanner>}
      {error && <AlertBanner type="error">{error}</AlertBanner>}

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="krishi-card p-4 text-sm">
          <p className="text-xs font-semibold uppercase text-slate-500">Schedule State</p>
          <p className="mt-1 font-bold text-forest-950">
            {status.enabled ? 'Active' : 'Paused'} ({status.schedule})
          </p>
        </div>
        <div className="krishi-card p-4 text-sm">
          <p className="text-xs font-semibold uppercase text-slate-500">Last Successful Run</p>
          <p className="mt-1 font-bold text-forest-950">
            {status.last_successful_run?.started_at
              ? new Date(status.last_successful_run.started_at).toLocaleString()
              : 'None yet'}
          </p>
        </div>
        <div className="krishi-card p-4 text-sm">
          <p className="text-xs font-semibold uppercase text-slate-500">Next Scheduled Run</p>
          <p className="mt-1 font-bold text-forest-950">
            {status.next_scheduled_run ? new Date(status.next_scheduled_run).toLocaleString() : 'N/A'}
          </p>
        </div>
      </div>

      {/* Monitored Sources */}
      <div className="krishi-card p-5">
        <h2 className="text-base font-bold text-forest-950 mb-3">Official Sources Monitored</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 text-xs">
          {(status.monitored_sources || []).map((src) => (
            <div key={src.id} className="rounded-xl border border-forest-100 bg-cream-50 p-3">
              <p className="font-bold text-forest-900">{src.name}</p>
              <p className="text-forest-700 break-all mt-0.5">{src.url}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Logs Table */}
      <div className="krishi-card overflow-x-auto p-5">
        <div className="flex items-center gap-2 mb-3">
          <Activity className="h-5 w-5 text-forest-700" />
          <h2 className="text-base font-bold text-forest-950">Monitoring Execution Logs</h2>
        </div>

        {logs.length === 0 ? (
          <p className="text-sm text-slate-500">No monitoring runs recorded yet. Click "Run Check Now" to test.</p>
        ) : (
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-forest-100 text-slate-500 uppercase">
                <th className="py-2 pr-4">Started</th>
                <th className="py-2 pr-4">Trigger</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Scanned</th>
                <th className="py-2 pr-4">New Updates</th>
                <th className="py-2 pr-4">Failed Sources</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-forest-50">
              {logs.map((log) => (
                <tr key={log.id}>
                  <td className="py-2.5 pr-4">{new Date(log.started_at).toLocaleString()}</td>
                  <td className="py-2.5 pr-4 font-medium">{log.triggered_by}</td>
                  <td className="py-2.5 pr-4">
                    <span
                      className={`rounded-full px-2 py-0.5 font-semibold ${
                        log.status === 'success'
                          ? 'bg-forest-100 text-forest-800'
                          : 'bg-red-100 text-red-800'
                      }`}
                    >
                      {log.status}
                    </span>
                  </td>
                  <td className="py-2.5 pr-4">{log.total_notices_scanned}</td>
                  <td className="py-2.5 pr-4 font-bold">{log.new_updates_detected}</td>
                  <td className="py-2.5 pr-4 text-slate-600">
                    {log.failed_sources?.length
                      ? log.failed_sources.map((f) => `${f.source_id} (${f.status})`).join(', ')
                      : 'None'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
