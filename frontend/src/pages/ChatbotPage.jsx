import React, { useEffect, useRef, useState } from 'react';
import {
  Bot,
  ExternalLink,
  ImagePlus,
  Loader2,
  MapPin,
  Mic,
  Send,
  Square,
  Trash2,
  Volume2,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useVoiceRecorder } from '../hooks/useVoiceRecorder';
import { chatApi, voiceApi } from '../services/api';
import { AlertBanner, PageHeader } from '../components/CommonUI';

const SUGGESTED_QUESTIONS = [
  'What disease is affecting my tomato plant?',
  'Will it rain tomorrow in Bengaluru? Should I spray today?',
  'Am I eligible for PM-KISAN and how do I apply?',
  'How can I improve soil fertility organically?',
  'What are the benefits of PMFBY crop insurance?',
];

const INTENT_LABELS = {
  disease: 'Crop Health',
  weather: 'Weather Advice',
  soil_crop: 'Soil & Crops',
  government: 'Gov Schemes',
  general_agri: 'Farming Advice',
};

export default function ChatbotPage() {
  const { user, profile, language } = useAuth();
  const [sessionId, setSessionId] = useState(() => `sess-${Date.now()}`);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [location, setLocation] = useState(profile?.district || '');
  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const { isRecording, recorderError, startRecording, stopRecording } = useVoiceRecorder();
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  useEffect(() => {
    if (profile?.district && !location) {
      setLocation(profile.district);
    }
  }, [profile?.district]);

  const handleImagePick = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImageFile(file);
    setImagePreview(URL.createObjectURL(file));
  };

  const clearImage = () => {
    setImageFile(null);
    setImagePreview('');
  };

  const sendMessage = async (textOverride) => {
    const text = (textOverride ?? input).trim();
    if (!text && !imageFile) return;

    setError('');
    setSending(true);
    const userMsg = {
      id: `u-${Date.now()}`,
      role: 'user',
      content: text || 'Uploaded leaf image for diagnosis',
      image: imagePreview || null,
    };
    setMessages((prev) => [...prev, userMsg]);
    if (!textOverride) setInput('');

    try {
      let resp;
      if (imageFile) {
        const form = new FormData();
        form.append('message', text || 'Diagnose this leaf image and provide verified treatment.');
        form.append('session_id', sessionId);
        form.append('language', language);
        if (location) form.append('location', location);
        form.append('image', imageFile);
        resp = await chatApi.send(form, true);
        clearImage();
      } else {
        resp = await chatApi.send({
          message: text,
          session_id: sessionId,
          language,
          location: location || undefined,
        });
      }

      const data = resp.data;
      setMessages((prev) => [
        ...prev,
        {
          id: data.id || `a-${Date.now()}`,
          role: 'assistant',
          content: data.response,
          intents: data.intents || [],
          citations: data.citations || [],
          language: data.language,
          audio_url: data.audio_url,
          ai_generated: data.ai_generated,
        },
      ]);
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to get response from KrishiAI orchestrator.');
    } finally {
      setSending(false);
    }
  };

  const handleMicToggle = async () => {
    if (!isRecording) {
      await startRecording();
      return;
    }
    const blob = await stopRecording();
    if (!blob) return;

    setSending(true);
    setError('');
    try {
      const form = new FormData();
      form.append('audio', blob, 'voice.webm');
      form.append('language', language);
      form.append('session_id', sessionId);
      if (location) form.append('location', location);

      const { data } = await voiceApi.ask(form);
      setMessages((prev) => [
        ...prev,
        { id: `vu-${Date.now()}`, role: 'user', content: data.transcript || '[Voice message]' },
        {
          id: data.id || `va-${Date.now()}`,
          role: 'assistant',
          content: data.response,
          intents: data.intents || [],
          citations: data.citations || [],
          language: data.language,
          audio_url: data.audio_url,
        },
      ]);
    } catch (err) {
      setError(err.response?.data?.error || 'Voice processing failed.');
    } finally {
      setSending(false);
    }
  };

  const playTTS = async (msg) => {
    try {
      if (msg.audio_url) {
        new Audio(msg.audio_url).play();
        return;
      }
      const { data } = await voiceApi.tts({ text: msg.content, language: msg.language || language });
      if (data.audio_url) {
        new Audio(data.audio_url).play();
      }
    } catch {
      setError('Audio playback unavailable.');
    }
  };

  const handleClear = async () => {
    setMessages([]);
    setSessionId(`sess-${Date.now()}`);
    if (user) {
      try {
        await chatApi.clearHistory({ session_id: sessionId });
      } catch {
        // ignore
      }
    }
  };

  return (
    <div className="flex h-[calc(100vh-8.5rem)] flex-col">
      <PageHeader
        title="KrishiAI Farming Assistant"
        subtitle="Ask any farming question in English, Kannada, or Hindi — get instant crop disease, weather, soil, and scheme guidance."
        action={
          <button onClick={handleClear} className="krishi-btn-secondary">
            <Trash2 className="h-4 w-4" /> Clear Chat
          </button>
        }
      />

      {(error || recorderError) && (
        <div className="mb-3">
          <AlertBanner type="error">{error || recorderError}</AlertBanner>
        </div>
      )}

      {/* Location bar + Suggested prompts */}
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <div className="flex items-center gap-1.5 rounded-xl border border-forest-200 bg-white px-3 py-1.5 text-xs">
          <MapPin className="h-3.5 w-3.5 text-forest-700" />
          <input
            type="text"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="Location for weather (e.g., Mandya)"
            className="w-48 bg-transparent focus:outline-none"
          />
        </div>
        {SUGGESTED_QUESTIONS.map((q) => (
          <button
            key={q}
            onClick={() => sendMessage(q)}
            disabled={sending}
            className="rounded-full border border-forest-200 bg-white px-3 py-1.5 text-xs font-medium text-forest-800 hover:bg-forest-50 transition"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Chat Messages */}
      <div className="krishi-card flex-1 overflow-y-auto p-4 sm:p-6 space-y-4">
        {messages.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center text-center text-slate-500">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-forest-50 text-forest-700">
              <Bot className="h-7 w-7" />
            </div>
            <p className="mt-3 text-base font-semibold text-forest-950">Start a Conversation</p>
            <p className="mt-1 max-w-md text-xs">
              Type a question, click a suggestion above, speak via the microphone, or attach a leaf photo for diagnosis.
            </p>
          </div>
        )}

        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-2xl rounded-2xl px-4 py-3 text-sm ${
                m.role === 'user'
                  ? 'bg-forest-700 text-white'
                  : 'border border-forest-100 bg-cream-50 text-slate-800'
              }`}
            >
              {m.image && (
                <img
                  src={m.image}
                  alt="Uploaded leaf"
                  className="mb-2 max-h-44 rounded-xl object-cover"
                />
              )}
              <p className="whitespace-pre-wrap leading-relaxed">{m.content}</p>

              {m.role === 'assistant' && (
                <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-forest-100 pt-2 text-[11px] text-slate-500">
                  {m.intents?.map((intent) => (
                    <span
                      key={intent}
                      className="rounded-full bg-forest-100 px-2 py-0.5 font-semibold text-forest-800"
                    >
                      {INTENT_LABELS[intent] || intent}
                    </span>
                  ))}
                  <button
                    onClick={() => playTTS(m)}
                    className="inline-flex items-center gap-1 rounded-full border border-forest-200 bg-white px-2.5 py-0.5 font-semibold text-forest-800 hover:bg-forest-50"
                  >
                    <Volume2 className="h-3 w-3" /> Listen
                  </button>
                </div>
              )}

              {m.citations?.length > 0 && (
                <div className="mt-2 space-y-1 text-xs">
                  <p className="font-semibold text-forest-800">Verified Official Sources:</p>
                  {m.citations.map((c) => (
                    <a
                      key={c.source_url}
                      href={c.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="flex items-center gap-1 text-forest-700 hover:underline"
                    >
                      <ExternalLink className="h-3 w-3" /> {c.scheme_name} ({c.source_url})
                    </a>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {sending && (
          <div className="flex items-center gap-2 text-sm text-forest-700">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>Orchestrating agents and generating response...</span>
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Input Bar */}
      <div className="mt-3 krishi-card p-3">
        {imagePreview && (
          <div className="mb-2 inline-flex items-center gap-2 rounded-xl bg-forest-50 p-2">
            <img src={imagePreview} alt="Preview" className="h-12 w-12 rounded-lg object-cover" />
            <span className="text-xs font-medium text-forest-900">{imageFile?.name}</span>
            <button onClick={clearImage} className="rounded-full p-1 hover:bg-forest-100">
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="flex items-center gap-2"
        >
          <label className="cursor-pointer rounded-xl border border-forest-200 p-2.5 text-forest-700 hover:bg-forest-50">
            <ImagePlus className="h-5 w-5" />
            <input type="file" accept="image/*" onChange={handleImagePick} className="hidden" />
          </label>

          <button
            type="button"
            onClick={handleMicToggle}
            className={`rounded-xl p-2.5 transition ${
              isRecording
                ? 'bg-red-600 text-white animate-pulse'
                : 'border border-forest-200 text-forest-700 hover:bg-forest-50'
            }`}
            title={isRecording ? 'Stop Recording' : 'Speak via Microphone'}
          >
            {isRecording ? <Square className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
          </button>

          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask in English, ಕನ್ನಡ, or हिंदी..."
            className="flex-1 rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
          />

          <button type="submit" disabled={sending} className="krishi-btn-primary">
            <Send className="h-4 w-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </div>
    </div>
  );
}
