import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bell,
  Bot,
  CloudSun,
  ExternalLink,
  Landmark,
  Leaf,
  Mic,
  Sprout,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { cropApi, diseaseApi, governmentApi, weatherApi } from '../services/api';
import { PageHeader, StatCard } from '../components/CommonUI';

const AGENT_CARDS = [
  {
    title: 'Crop Disease Care',
    desc: 'Upload a leaf photo for instant disease diagnosis and verified treatment guidance.',
    to: '/disease-detection',
    icon: Leaf,
  },
  {
    title: 'Weather Intelligence',
    desc: 'Live local weather conditions, spraying safety, and irrigation advice.',
    to: '/weather',
    icon: CloudSun,
  },
  {
    title: 'Soil & Crop Advisor',
    desc: 'Crop suitability guidance from soil N, P, K, pH, and rainfall values.',
    to: '/crop-recommendation',
    icon: Sprout,
  },
  {
    title: 'Government Schemes',
    desc: 'Verified central & state agricultural schemes with official portal links.',
    to: '/schemes',
    icon: Landmark,
  },
];

export default function DashboardPage() {
  const { user, profile, unreadCount, language } = useAuth();
  const [weather, setWeather] = useState(null);
  const [weatherErr, setWeatherErr] = useState('');
  const [notifications, setNotifications] = useState([]);
  const [recentDiseases, setRecentDiseases] = useState([]);
  const [recentCrops, setRecentCrops] = useState([]);

  useEffect(() => {
    const loc = profile?.district || 'Bengaluru';
    weatherApi
      .current({ location: loc, language })
      .then((res) => setWeather(res.data))
      .catch((err) => setWeatherErr(err.response?.data?.error || 'Weather unavailable'));

    governmentApi
      .notifications({ limit: 4 })
      .then((res) => setNotifications(res.data.notifications || []))
      .catch(() => {});

    if (user) {
      diseaseApi
        .history()
        .then((res) => setRecentDiseases((res.data.history || []).slice(0, 3)))
        .catch(() => {});
      cropApi
        .history()
        .then((res) => setRecentCrops((res.data.history || []).slice(0, 3)))
        .catch(() => {});
    }
  }, [profile?.district, language, user]);

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Namaste, ${user?.name || 'Farmer'}`}
        subtitle="Your central KrishiAI workspace for crop health, weather advisories, soil planning, and government updates."
        action={
          <>
            <Link to="/voice" className="krishi-btn-secondary">
              <Mic className="h-4 w-4 text-forest-700" /> Voice Assistant
            </Link>
            <Link to="/chatbot" className="krishi-btn-primary">
              <Bot className="h-4 w-4" /> Ask AI Chatbot
            </Link>
          </>
        }
      />

      {/* Top KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Live Weather"
          value={weather ? `${weather.current.temperature_c} °C` : '--'}
          hint={weather ? `${weather.location} • ${weather.current.condition}` : weatherErr || 'Fetching...'}
          icon={CloudSun}
          accent="sky"
        />
        <StatCard
          label="Unread Alerts"
          value={unreadCount}
          hint="Official government portal updates"
          icon={Bell}
          accent="amber"
        />
        <StatCard
          label="Disease Scans"
          value={recentDiseases.length}
          hint="Recent leaf analyses saved"
          icon={Leaf}
          accent="forest"
        />
        <StatCard
          label="Crop Recommendations"
          value={recentCrops.length}
          hint="Recent soil reports generated"
          icon={Sprout}
          accent="leaf"
        />
      </div>

      {/* Quick Shortcuts + Agent Cards */}
      <div>
        <h2 className="mb-3 text-base font-bold text-forest-950">Smart Farming Services</h2>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {AGENT_CARDS.map((card) => {
            const Icon = card.icon;
            return (
              <Link
                key={card.title}
                to={card.to}
                className="krishi-card p-5 transition hover:border-forest-400 hover:shadow-md"
              >
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-forest-50 text-forest-700">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-3 text-sm font-bold text-forest-950">{card.title}</h3>
                <p className="mt-1 text-xs text-slate-600">{card.desc}</p>
              </Link>
            );
          })}
        </div>
      </div>

      {/* Bottom Grid: Latest Notifications & Recent Activity */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="krishi-card p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-forest-950">Latest Government Notifications</h2>
            <Link to="/notifications" className="text-xs font-semibold text-forest-700 hover:underline">
              View All
            </Link>
          </div>
          {notifications.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">
              No automated portal announcements detected yet. Check Government Schemes or run daily monitoring.
            </p>
          ) : (
            <ul className="mt-4 space-y-3">
              {notifications.map((n) => (
                <li key={n.id} className="rounded-xl border border-forest-100 bg-cream-50 p-3.5">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-sm font-semibold text-forest-950">{n.title}</p>
                    <span className="shrink-0 rounded-full bg-forest-100 px-2 py-0.5 text-[11px] font-medium text-forest-800">
                      {n.category}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-600 line-clamp-2">{n.summary}</p>
                  <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                    <span>Published: {n.published_date}</span>
                    <a
                      href={n.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-forest-700 hover:underline"
                    >
                      Source <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="krishi-card p-5">
          <h2 className="text-base font-bold text-forest-950">Recent Farm Activity</h2>
          <div className="mt-4 space-y-3">
            {recentDiseases.map((d) => (
              <div
                key={d.id}
                className="flex items-center justify-between rounded-xl border border-forest-100 p-3"
              >
                <div>
                  <p className="text-sm font-semibold text-forest-950">
                    Leaf Scan: {d.crop} — {d.disease}
                  </p>
                  <p className="text-xs text-slate-500">
                    Confidence: {(Number(d.confidence || 0) * 100).toFixed(1)}%
                  </p>
                </div>
                <a
                  href={diseaseApi.reportUrl(d.id)}
                  className="text-xs font-semibold text-forest-700 hover:underline"
                >
                  PDF
                </a>
              </div>
            ))}
            {recentCrops.map((c) => (
              <div
                key={c.id}
                className="flex items-center justify-between rounded-xl border border-forest-100 p-3"
              >
                <div>
                  <p className="text-sm font-semibold text-forest-950 capitalize">
                    Crop Advice: {c.recommended_crop}
                  </p>
                  <p className="text-xs text-slate-500">
                    N:{c.inputs?.N} P:{c.inputs?.P} K:{c.inputs?.K} pH:{c.inputs?.ph}
                  </p>
                </div>
                <a
                  href={cropApi.reportUrl(c.id)}
                  className="text-xs font-semibold text-forest-700 hover:underline"
                >
                  PDF
                </a>
              </div>
            ))}
            {recentDiseases.length === 0 && recentCrops.length === 0 && (
              <p className="text-sm text-slate-500">
                No recent activity yet. Try scanning a leaf image or running a soil crop recommendation.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
