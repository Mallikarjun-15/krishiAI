import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Bot,
  CloudSun,
  Landmark,
  Leaf,
  Mic,
  ShieldCheck,
  Sprout,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const FEATURES = [
  {
    title: 'Crop Disease Detection',
    desc: 'Upload leaf photos to detect diseases with confidence scores, verified treatment steps, and downloadable PDF reports.',
    icon: Leaf,
    to: '/disease-detection',
  },
  {
    title: 'Real-Time Weather Intelligence',
    desc: 'Live local forecasts with practical irrigation, spraying safety, and heavy rainfall alerts.',
    icon: CloudSun,
    to: '/weather',
  },
  {
    title: 'Soil & Crop Recommendation',
    desc: 'Enter NPK, soil pH, temperature, humidity, and rainfall for indicative crop suitability guidance.',
    icon: Sprout,
    to: '/crop-recommendation',
  },
  {
    title: 'Government Schemes & Daily Updates',
    desc: 'Verified official scheme Q&A plus automated daily 8 AM IST government portal monitoring.',
    icon: Landmark,
    to: '/schemes',
  },
  {
    title: 'AI Farming Chatbot',
    desc: 'Ask general or complex farming questions — the assistant automatically fetches disease, weather, soil, or scheme answers.',
    icon: Bot,
    to: '/chatbot',
  },
  {
    title: 'Multilingual Voice Assistant',
    desc: 'Speak naturally in Kannada, Hindi, or English and hear spoken audio replies.',
    icon: Mic,
    to: '/voice',
  },
];

export default function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-cream-50 text-slate-800">
      {/* Header */}
      <header className="border-b border-forest-100 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-forest-700 text-white">
              <Sprout className="h-5 w-5" />
            </div>
            <div>
              <span className="text-xl font-bold text-forest-950">KrishiAI</span>
              <p className="text-xs text-forest-700">Multilingual Multi-Agent Agriculture AI</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {user ? (
              <Link to="/dashboard" className="krishi-btn-primary">
                Go to Dashboard <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="krishi-btn-secondary">
                  Login
                </Link>
                <Link to="/register" className="krishi-btn-primary">
                  Get Started
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="bg-gradient-to-br from-forest-900 via-forest-800 to-forest-700 text-white">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:items-center lg:py-20">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full bg-forest-700/80 px-3.5 py-1 text-xs font-semibold text-leaf-200 border border-forest-500/40">
              <ShieldCheck className="h-3.5 w-3.5" />
              Kannada • Hindi • English | Smart Farming Assistant
            </span>
            <h1 className="mt-5 text-3xl font-bold leading-tight sm:text-5xl">
              Practical AI Decisions for Every Stage of Farming
            </h1>
            <p className="mt-4 text-base text-forest-100 sm:text-lg">
              Diagnose crop leaf diseases, check soil suitability, track real-time spraying and irrigation
              weather, and stay updated on verified Indian government agricultural schemes—by text, image,
              or voice.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to="/chatbot"
                className="inline-flex items-center gap-2 rounded-xl bg-leaf-500 px-5 py-3 text-sm font-bold text-forest-950 transition hover:bg-leaf-400"
              >
                <Bot className="h-4 w-4" />
                Open AI Chatbot
              </Link>
              <Link
                to="/disease-detection"
                className="inline-flex items-center gap-2 rounded-xl border border-forest-400 bg-forest-800/60 px-5 py-3 text-sm font-semibold text-white transition hover:bg-forest-700"
              >
                <Leaf className="h-4 w-4" />
                Scan Leaf Disease
              </Link>
              <Link
                to="/voice"
                className="inline-flex items-center gap-2 rounded-xl border border-forest-400 bg-forest-800/60 px-5 py-3 text-sm font-semibold text-white transition hover:bg-forest-700"
              >
                <Mic className="h-4 w-4" />
                Voice Assistant
              </Link>
            </div>
          </div>

          <div className="rounded-3xl border border-forest-600/50 bg-forest-950/40 p-6 backdrop-blur">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-leaf-300">
              How KrishiAI Helps Farmers
            </h2>
            <div className="mt-4 space-y-3 text-sm">
              {[
                ['1. Farmer Input', 'Voice (Kannada/Hindi/English), text, leaf photo, or soil NPK values'],
                ['2. Smart Routing', 'Detects language and selects the right crop, weather, soil, or scheme advisor'],
                ['3. Verified Analysis', 'Checks leaf health, live local weather, soil suitability, and official portals'],
                ['4. Clear Guidance', 'Simple multilingual advice with official links & spoken audio playback'],
              ].map(([step, desc]) => (
                <div key={step} className="rounded-xl bg-forest-900/70 p-3.5 border border-forest-700/60">
                  <p className="font-semibold text-leaf-200">{step}</p>
                  <p className="mt-0.5 text-xs text-forest-100">{desc}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Feature Grid */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="text-center max-w-2xl mx-auto">
          <h2 className="text-2xl font-bold text-forest-950 sm:text-3xl">
            Four Coordinated Agents + Intelligent Chatbot
          </h2>
          <p className="mt-2 text-sm text-slate-600">
            Built with verified agricultural knowledge, transparent model evaluation metrics, and zero fabricated claims.
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feat) => {
            const Icon = feat.icon;
            return (
              <Link
                key={feat.title}
                to={feat.to}
                className="krishi-card group p-6 transition hover:border-forest-400 hover:shadow-md"
              >
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-forest-50 text-forest-700 group-hover:bg-forest-700 group-hover:text-white transition">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-base font-bold text-forest-950">{feat.title}</h3>
                <p className="mt-2 text-sm text-slate-600">{feat.desc}</p>
              </Link>
            );
          })}
        </div>
      </section>

      <footer className="border-t border-forest-100 bg-white py-6 text-center text-xs text-slate-500">
        KrishiAI — Multilingual Agriculture Assistant • Crop Health, Weather, Soil &amp; Official Scheme Updates
      </footer>
    </div>
  );
}
