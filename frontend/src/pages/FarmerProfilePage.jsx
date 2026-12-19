import React, { useEffect, useState } from 'react';
import { Save, User } from 'lucide-react';
import { LANGUAGES, useAuth } from '../context/AuthContext';
import { authApi } from '../services/api';
import { AlertBanner, PageHeader } from '../components/CommonUI';

export default function FarmerProfilePage() {
  const { profile, setProfile, changeLanguage } = useAuth();
  const [form, setForm] = useState({
    name: '',
    phone: '',
    preferred_language: 'en',
    village: '',
    district: '',
    state: 'Karnataka',
    farm_size_acres: '',
    soil_type: '',
    irrigation_type: '',
    primary_crops: '',
  });
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    if (profile) {
      setForm({
        name: profile.name || '',
        phone: profile.phone || '',
        preferred_language: profile.preferred_language || 'en',
        village: profile.village || '',
        district: profile.district || '',
        state: profile.state || 'Karnataka',
        farm_size_acres: profile.farm_size_acres ?? '',
        soil_type: profile.soil_type || '',
        irrigation_type: profile.irrigation_type || '',
        primary_crops: Array.isArray(profile.primary_crops) ? profile.primary_crops.join(', ') : '',
      });
    }
  }, [profile]);

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    setStatusMsg('');
    setSaving(true);
    try {
      const payload = {
        ...form,
        farm_size_acres: form.farm_size_acres === '' ? null : Number(form.farm_size_acres),
        primary_crops: form.primary_crops
          .split(',')
          .map((c) => c.trim())
          .filter(Boolean),
      };
      const { data } = await authApi.updateProfile(payload);
      setProfile(data.profile);
      changeLanguage(form.preferred_language);
      setStatusMsg('Farmer profile updated in MongoDB.');
    } catch (err) {
      setError(err.response?.data?.error || 'Could not update profile.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader
        title="Farmer Profile"
        subtitle="Manage your farm location, soil details, primary crops, and preferred language."
      />

      {statusMsg && <AlertBanner type="success">{statusMsg}</AlertBanner>}
      {error && <AlertBanner type="error">{error}</AlertBanner>}

      <form onSubmit={handleSave} className="krishi-card p-6 space-y-4">
        <div className="flex items-center gap-3 border-b border-forest-100 pb-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-forest-100 text-forest-800">
            <User className="h-6 w-6" />
          </div>
          <div>
            <p className="font-bold text-forest-950">{profile?.name || 'Farmer'}</p>
            <p className="text-xs text-slate-500">{profile?.email}</p>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700">Full Name</label>
            <input
              type="text"
              required
              value={form.name}
              onChange={(e) => setForm((p) => ({ ...p, name: e.target.value }))}
              className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Preferred Language</label>
            <select
              value={form.preferred_language}
              onChange={(e) => setForm((p) => ({ ...p, preferred_language: e.target.value }))}
              className="mt-1 w-full rounded-xl border border-forest-200 bg-white px-3 py-2 text-sm"
            >
              {LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.label} ({l.native})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Phone</label>
            <input
              type="text"
              value={form.phone}
              onChange={(e) => setForm((p) => ({ ...p, phone: e.target.value }))}
              className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Village</label>
            <input
              type="text"
              value={form.village}
              onChange={(e) => setForm((p) => ({ ...p, village: e.target.value }))}
              className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">District</label>
            <input
              type="text"
              value={form.district}
              onChange={(e) => setForm((p) => ({ ...p, district: e.target.value }))}
              className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">State</label>
            <input
              type="text"
              value={form.state}
              onChange={(e) => setForm((p) => ({ ...p, state: e.target.value }))}
              className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Farm Size (Acres)</label>
            <input
              type="number"
              min="0"
              step="0.1"
              value={form.farm_size_acres}
              onChange={(e) => setForm((p) => ({ ...p, farm_size_acres: e.target.value }))}
              className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Soil Type</label>
            <input
              type="text"
              value={form.soil_type}
              onChange={(e) => setForm((p) => ({ ...p, soil_type: e.target.value }))}
              placeholder="Red loam / Black cotton / Alluvial"
              className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Irrigation Type</label>
            <input
              type="text"
              value={form.irrigation_type}
              onChange={(e) => setForm((p) => ({ ...p, irrigation_type: e.target.value }))}
              placeholder="Rainfed / Drip / Borewell / Canal"
              className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Primary Crops (comma-separated)</label>
            <input
              type="text"
              value={form.primary_crops}
              onChange={(e) => setForm((p) => ({ ...p, primary_crops: e.target.value }))}
              placeholder="Tomato, Maize, Paddy"
              className="mt-1 w-full rounded-xl border border-forest-200 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <button type="submit" disabled={saving} className="krishi-btn-primary">
          <Save className="h-4 w-4" /> {saving ? 'Saving...' : 'Save Profile'}
        </button>
      </form>
    </div>
  );
}
