import React, { useEffect, useState } from 'react';
import { Download, Loader2, Sprout } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useAuth } from '../context/AuthContext';
import { cropApi } from '../services/api';
import { AlertBanner, PageHeader } from '../components/CommonUI';

const FIELDS = [
  { key: 'N', label: 'Nitrogen (N) kg/ha', min: 0, max: 300, step: 1, placeholder: '90' },
  { key: 'P', label: 'Phosphorus (P) kg/ha', min: 0, max: 300, step: 1, placeholder: '42' },
  { key: 'K', label: 'Potassium (K) kg/ha', min: 0, max: 400, step: 1, placeholder: '43' },
  { key: 'ph', label: 'Soil pH (0 - 14)', min: 0, max: 14, step: 0.1, placeholder: '6.5' },
  { key: 'temperature', label: 'Temperature (°C)', min: -10, max: 60, step: 0.1, placeholder: '24' },
  { key: 'humidity', label: 'Humidity (%)', min: 0, max: 100, step: 0.1, placeholder: '80' },
  { key: 'rainfall', label: 'Rainfall (mm)', min: 0, max: 5000, step: 0.5, placeholder: '200' },
];

export default function CropRecommendationPage() {
  const { user, language } = useAuth();
  const [form, setForm] = useState({
    N: 90,
    P: 42,
    K: 43,
    ph: 6.5,
    temperature: 23,
    humidity: 82,
    rainfall: 210,
  });
  const [modelInfo, setModelInfo] = useState(null);
  const [history, setHistory] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const loadHistory = () => {
    if (!user) return;
    cropApi
      .history()
      .then((res) => setHistory(res.data.history || []))
      .catch(() => {});
  };

  useEffect(() => {
    cropApi
      .info()
      .then((res) => setModelInfo(res.data))
      .catch(() => {});
    loadHistory();
  }, [user]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const { data } = await cropApi.recommend({ ...form, language });
      setResult(data);
      loadHistory();
    } catch (err) {
      setError(err.response?.data?.error || 'Crop recommendation failed. Check input ranges.');
    } finally {
      setSubmitting(false);
    }
  };

  const chartData = (result?.top_crops || []).map((c) => ({
    crop: c.crop.toUpperCase(),
    probability: Number((c.probability * 100).toFixed(1)),
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Soil & Crop Recommendation"
        subtitle="Enter soil nutrients and local climate parameters to evaluate indicative suitable crops."
      />

      {error && <AlertBanner type="error">{error}</AlertBanner>}

      <div className="grid gap-6 lg:grid-cols-12">
        <form onSubmit={handleSubmit} className="krishi-card p-6 lg:col-span-5 space-y-4">
          <div className="grid gap-3.5 sm:grid-cols-2">
            {FIELDS.map((f) => (
              <div key={f.key}>
                <label className="block text-xs font-semibold text-slate-700">{f.label}</label>
                <input
                  type="number"
                  required
                  min={f.min}
                  max={f.max}
                  step={f.step}
                  value={form[f.key]}
                  onChange={(e) => setForm((p) => ({ ...p, [f.key]: Number(e.target.value) }))}
                  className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2 text-sm focus:border-forest-600 focus:outline-none"
                />
              </div>
            ))}
          </div>

          <button type="submit" disabled={submitting} className="krishi-btn-primary w-full">
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Predicting Best Crops...
              </>
            ) : (
              <>
                <Sprout className="h-4 w-4" /> Recommend Crops
              </>
            )}
          </button>

          {modelInfo?.metrics && (
            <div className="rounded-xl bg-forest-50 p-3.5 text-xs text-forest-900">
              <p className="font-semibold">Supported Crop Coverage</p>
              <p className="mt-1">
                Trained across <strong>{modelInfo.metrics.num_classes} major crops</strong> with{' '}
                <strong>{(modelInfo.metrics.accuracy * 100).toFixed(1)}%</strong> validation accuracy.
              </p>
            </div>
          )}
        </form>

        <div className="krishi-card p-6 lg:col-span-7 space-y-4">
          {!result ? (
            <div className="flex h-full flex-col items-center justify-center py-12 text-center text-slate-500">
              <Sprout className="h-10 w-10 text-forest-300" />
              <p className="mt-3 text-sm">Submit your soil &amp; climate parameters to see indicative recommendations.</p>
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-forest-100 pb-4">
                <div>
                  <span className="text-xs font-semibold uppercase text-forest-700">
                    Top Indicative Crop Match
                  </span>
                  <h2 className="mt-1 text-2xl font-bold capitalize text-forest-950">
                    {result.recommended_crop} ({(result.confidence * 100).toFixed(1)}%)
                  </h2>
                </div>
                {result.recommendation_id && (
                  <a href={cropApi.reportUrl(result.recommendation_id)} className="krishi-btn-secondary">
                    <Download className="h-4 w-4" /> Download PDF Report
                  </a>
                )}
              </div>

              <AlertBanner type="info" title="Indicative Guidance">
                {result.disclaimer}
              </AlertBanner>

              <div className="h-48 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis type="number" domain={[0, 100]} unit="%" />
                    <YAxis type="category" dataKey="crop" width={110} tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Bar dataKey="probability" name="Model Confidence %" fill="#256c46" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {result.explanation && (
                <div className="rounded-xl bg-cream-50 border border-forest-100 p-4 text-sm text-slate-800 whitespace-pre-wrap">
                  {result.explanation}
                </div>
              )}

              {result.cultivation_guide && (
                <div className="rounded-xl border border-forest-100 p-4 text-xs space-y-1.5">
                  <p className="font-bold text-sm text-forest-950">Verified Basic Cultivation Reference</p>
                  <p><strong>Season:</strong> {result.cultivation_guide.season}</p>
                  <p><strong>Soil Preference:</strong> {result.cultivation_guide.soil_preference}</p>
                  <p><strong>Water Requirement:</strong> {result.cultivation_guide.water_requirement}</p>
                  <p><strong>Notes:</strong> {result.cultivation_guide.notes}</p>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {/* Model Evaluation Artifacts */}
      {modelInfo?.model_ready && (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="krishi-card p-5">
            <h2 className="text-base font-bold text-forest-950">Key Soil &amp; Climate Factors</h2>
            <p className="mt-1 text-xs text-slate-500">
              Shows how rainfall, humidity, soil nutrients (N, P, K), pH, and temperature influence crop selection.
            </p>
            <img
              src={cropApi.artifactUrl('feature_importance.png')}
              alt="Soil and climate feature importances"
              className="mt-3 w-full rounded-xl border border-forest-100"
            />
          </div>
          <div className="krishi-card p-5">
            <h2 className="text-base font-bold text-forest-950">22-Crop Validation Matrix</h2>
            <img
              src={cropApi.artifactUrl('confusion_matrix.png')}
              alt="Crop prediction validation matrix"
              className="mt-3 w-full rounded-xl border border-forest-100"
            />
          </div>
        </div>
      )}

      {/* Saved Recommendation History */}
      {user && history.length > 0 && (
        <div className="krishi-card p-5">
          <h2 className="text-base font-bold text-forest-950 mb-3">Your Saved Crop Recommendations</h2>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {history.slice(0, 6).map((h) => (
              <div key={h.id} className="rounded-xl border border-forest-100 bg-cream-50 p-3.5 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-sm capitalize text-forest-950">{h.recommended_crop}</span>
                  <a href={cropApi.reportUrl(h.id)} className="font-semibold text-forest-700 hover:underline">
                    PDF
                  </a>
                </div>
                <p className="text-slate-600">
                  N:{h.inputs?.N} P:{h.inputs?.P} K:{h.inputs?.K} pH:{h.inputs?.ph} Rain:{h.inputs?.rainfall}mm
                </p>
                <p className="text-slate-400">{new Date(h.created_at).toLocaleString()}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
