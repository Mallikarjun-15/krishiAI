import React, { useEffect, useState } from 'react';
import { Download, Leaf, Loader2, ShieldAlert, Upload } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { diseaseApi } from '../services/api';
import { AlertBanner, PageHeader } from '../components/CommonUI';

export default function DiseaseDetectionPage() {
  const { user, language } = useAuth();
  const [info, setInfo] = useState(null);
  const [history, setHistory] = useState([]);
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const loadHistory = () => {
    if (!user) return;
    diseaseApi
      .history()
      .then((res) => setHistory(res.data.history || []))
      .catch(() => {});
  };

  useEffect(() => {
    diseaseApi
      .info()
      .then((res) => setInfo(res.data))
      .catch(() => {});
    loadHistory();
  }, [user]);

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0];
    if (!selected) return;
    if (selected.size > 10 * 1024 * 1024) {
      setError('Image exceeds 10 MB size limit.');
      return;
    }
    setError('');
    setFile(selected);
    setPreview(URL.createObjectURL(selected));
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!file) {
      setError('Please select or capture a plant leaf image.');
      return;
    }
    setError('');
    setSubmitting(true);
    try {
      const form = new FormData();
      form.append('image', file);
      form.append('language', language);
      const { data } = await diseaseApi.predict(form);
      setResult(data);
      loadHistory();
    } catch (err) {
      setError(err.response?.data?.error || 'Disease prediction failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Crop Disease Detection"
        subtitle="Upload a clear leaf image for instant disease identification and verified treatment guidance."
      />

      {error && <AlertBanner type="error">{error}</AlertBanner>}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Upload Panel */}
        <form onSubmit={handleAnalyze} className="krishi-card p-6 lg:col-span-5 space-y-4">
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-forest-300 bg-cream-50 p-6 text-center hover:border-forest-600 transition">
            {preview ? (
              <img src={preview} alt="Leaf preview" className="max-h-56 rounded-xl object-contain" />
            ) : (
              <>
                <Upload className="h-10 w-10 text-forest-600" />
                <p className="mt-3 text-sm font-semibold text-forest-900">
                  Upload or Capture Leaf Photo
                </p>
                <p className="mt-1 text-xs text-slate-500">JPG, JPEG, PNG, WEBP (max 10 MB)</p>
              </>
            )}
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              capture="environment"
              onChange={handleFileChange}
              className="hidden"
            />
          </label>

          <button type="submit" disabled={submitting || !file} className="krishi-btn-primary w-full">
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Analyzing Leaf...
              </>
            ) : (
              <>
                <Leaf className="h-4 w-4" /> Detect Disease &amp; Get Treatment
              </>
            )}
          </button>

          {info?.supported_crops?.length > 0 && (
            <div className="rounded-xl bg-forest-50 p-3.5 text-xs text-forest-900">
              <p className="font-semibold">Supported Crops in Trained Dataset:</p>
              <p className="mt-1 text-forest-800">{info.supported_crops.join(', ')}</p>
            </div>
          )}
        </form>

        {/* Results Panel */}
        <div className="krishi-card p-6 lg:col-span-7">
          {!result ? (
            <div className="flex h-full flex-col items-center justify-center py-12 text-center text-slate-500">
              <Leaf className="h-10 w-10 text-forest-300" />
              <p className="mt-3 text-sm font-medium">Upload a leaf photo to view diagnosis and treatment.</p>
            </div>
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-forest-100 pb-4">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wider text-forest-700">
                    Leaf Diagnosis Result
                  </span>
                  <h2 className="mt-1 text-2xl font-bold text-forest-950">
                    {result.crop} — {result.disease}
                  </h2>
                  <p className="mt-1 text-sm text-slate-600">
                    Confidence:{' '}
                    <span className="font-bold text-forest-800">
                      {(Number(result.confidence) * 100).toFixed(1)}%
                    </span>
                  </p>
                </div>

                {result.prediction_id && (
                  <a
                    href={diseaseApi.reportUrl(result.prediction_id)}
                    className="krishi-btn-secondary"
                  >
                    <Download className="h-4 w-4" /> Download PDF Report
                  </a>
                )}
              </div>

              {(result.is_unknown_or_unsupported || result.low_confidence) && result.warning && (
                <AlertBanner type="warning" title="Confidence & Image Verification Notice">
                  {result.warning}
                </AlertBanner>
              )}

              {result.explanation && (
                <div className="rounded-xl border border-forest-100 bg-cream-50 p-4 text-sm text-slate-800 whitespace-pre-wrap">
                  <p className="mb-1 text-xs font-bold uppercase text-forest-800">
                    Multilingual Farmer Summary
                  </p>
                  {result.explanation}
                </div>
              )}

              {/* Verified Treatment Knowledge Base Details */}
              {result.treatment && (
                <div className="space-y-3 text-sm">
                  <h3 className="font-bold text-forest-950">Verified Treatment &amp; IPM Guidance</h3>
                  <p className="text-slate-700">{result.treatment.description}</p>

                  {[
                    ['Symptoms', result.treatment.symptoms],
                    ['Prevention Methods', result.treatment.prevention],
                    ['Cultural & Biological Control', result.treatment.cultural_biological_control],
                    ['Organic Treatment Options', result.treatment.organic_treatments],
                    ['Approved Chemical Guidance (Follow Label)', result.treatment.chemical_control],
                    ['Safety Precautions', result.treatment.safety_precautions],
                  ].map(([title, items]) =>
                    items?.length > 0 ? (
                      <div key={title} className="rounded-xl border border-forest-100 p-3.5">
                        <p className="font-semibold text-forest-900">{title}</p>
                        <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs text-slate-700">
                          {items.map((item, idx) => (
                            <li key={idx}>{item}</li>
                          ))}
                        </ul>
                      </div>
                    ) : null
                  )}

                  {result.treatment.expert_consultation && (
                    <div className="flex items-start gap-2 rounded-xl bg-amber-50 border border-amber-200 p-3.5 text-xs text-amber-950">
                      <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5" />
                      <div>
                        <span className="font-bold">When to Consult an Expert: </span>
                        {result.treatment.expert_consultation}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {user && history.length > 0 && (
        <div className="krishi-card p-5">
          <h2 className="text-base font-bold text-forest-950 mb-3">Saved Leaf Diagnosis History</h2>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {history.slice(0, 6).map((h) => (
              <div key={h.id} className="rounded-xl border border-forest-100 bg-cream-50 p-3.5 text-xs space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-sm text-forest-950">
                    {h.crop} — {h.disease}
                  </span>
                  <a href={diseaseApi.reportUrl(h.id)} className="font-semibold text-forest-700 hover:underline">
                    PDF
                  </a>
                </div>
                <p className="text-slate-600">Confidence: {(Number(h.confidence || 0) * 100).toFixed(1)}%</p>
                <p className="text-slate-400">{new Date(h.created_at).toLocaleString()}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
