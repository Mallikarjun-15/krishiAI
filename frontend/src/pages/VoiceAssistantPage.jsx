import React, { useState } from 'react';
import { Loader2, MapPin, Mic, Square, Volume2 } from 'lucide-react';
import { LANGUAGES, useAuth } from '../context/AuthContext';
import { useVoiceRecorder } from '../hooks/useVoiceRecorder';
import { voiceApi } from '../services/api';
import { AlertBanner, PageHeader } from '../components/CommonUI';

const INTENT_LABELS = {
  disease: 'Crop Health',
  weather: 'Weather Advice',
  soil_crop: 'Soil & Crops',
  government: 'Gov Schemes',
  general_agri: 'Farming Advice',
};

export default function VoiceAssistantPage() {
  const { language, changeLanguage, profile } = useAuth();
  const { isRecording, recorderError, startRecording, stopRecording } = useVoiceRecorder();
  const [location, setLocation] = useState(profile?.district || '');
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const handleToggle = async () => {
    setError('');
    if (!isRecording) {
      await startRecording();
      return;
    }

    const blob = await stopRecording();
    if (!blob) return;

    setProcessing(true);
    try {
      const form = new FormData();
      form.append('audio', blob, 'voice_query.webm');
      form.append('language', language);
      if (location) form.append('location', location);

      const { data } = await voiceApi.ask(form);
      setResult(data);
      if (data.audio_url) {
        new Audio(data.audio_url).play().catch(() => {});
      }
    } catch (err) {
      setError(err.response?.data?.error || 'Voice assistant request failed.');
    } finally {
      setProcessing(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <PageHeader
        title="Multilingual Voice Assistant"
        subtitle="Speak naturally in Kannada (ಕನ್ನಡ), Hindi (हिंदी), or English and listen to instant farming advice."
      />

      {(error || recorderError) && (
        <AlertBanner type="error">{error || recorderError}</AlertBanner>
      )}

      <div className="krishi-card p-6 sm:p-8 text-center">
        <div className="mx-auto flex max-w-md flex-col items-center gap-4">
          <div className="flex flex-wrap justify-center gap-2">
            {LANGUAGES.map((l) => (
              <button
                key={l.code}
                onClick={() => changeLanguage(l.code)}
                className={`rounded-xl px-4 py-2 text-sm font-semibold border transition ${
                  language === l.code
                    ? 'border-forest-700 bg-forest-700 text-white'
                    : 'border-forest-200 bg-white text-forest-800 hover:bg-forest-50'
                }`}
              >
                {l.code === 'en' ? 'English' : `${l.label} (${l.native})`}
              </button>
            ))}
          </div>

          <div className="flex w-full items-center gap-2 rounded-xl border border-forest-200 bg-cream-50 px-3.5 py-2">
            <MapPin className="h-4 w-4 text-forest-700" />
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="Optional village/district for weather queries"
              className="w-full bg-transparent text-sm focus:outline-none"
            />
          </div>

          <button
            onClick={handleToggle}
            disabled={processing}
            className={`mt-2 flex h-28 w-28 flex-col items-center justify-center rounded-full text-white shadow-lg transition ${
              isRecording
                ? 'bg-red-600 animate-pulse'
                : 'bg-forest-700 hover:bg-forest-800'
            }`}
          >
            {processing ? (
              <Loader2 className="h-9 w-9 animate-spin" />
            ) : isRecording ? (
              <Square className="h-9 w-9" />
            ) : (
              <Mic className="h-9 w-9" />
            )}
            <span className="mt-1 text-xs font-semibold">
              {processing ? 'Thinking...' : isRecording ? 'Stop' : 'Speak'}
            </span>
          </button>

          <p className="text-xs text-slate-500">
            {isRecording
              ? 'Listening... Click Stop when finished speaking.'
              : 'Click Speak, ask about crop diseases, weather, soil, or PM-KISAN, then click Stop.'}
          </p>
        </div>
      </div>

      {result && (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="krishi-card p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Your Spoken Question ({result.language?.toUpperCase()})
            </p>
            <p className="mt-2 text-sm text-slate-800">
              {result.transcript || 'No speech detected in recording.'}
            </p>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {(result.intents || []).map((i) => (
                <span
                  key={i}
                  className="rounded-full bg-forest-100 px-2.5 py-0.5 text-xs font-semibold text-forest-800"
                >
                  {INTENT_LABELS[i] || i}
                </span>
              ))}
            </div>
          </div>

          <div className="krishi-card p-5">
            <div className="flex items-center justify-between">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                KrishiAI Written &amp; Spoken Response
              </p>
              {result.audio_url && (
                <button
                  onClick={() => new Audio(result.audio_url).play()}
                  className="inline-flex items-center gap-1 rounded-lg bg-forest-50 px-2.5 py-1 text-xs font-semibold text-forest-800 hover:bg-forest-100"
                >
                  <Volume2 className="h-3.5 w-3.5" /> Play Audio
                </button>
              )}
            </div>
            <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-slate-800">
              {result.response}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
