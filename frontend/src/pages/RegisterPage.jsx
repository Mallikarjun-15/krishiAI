import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Sprout } from 'lucide-react';
import { LANGUAGES, useAuth } from '../context/AuthContext';
import { AlertBanner } from '../components/CommonUI';

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    phone: '',
    district: '',
    state: 'Karnataka',
    preferred_language: 'en',
  });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (key, val) => setForm((prev) => ({ ...prev, [key]: val }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await register(form);
      navigate('/dashboard');
    } catch (err) {
      setError(err.response?.data?.error || 'Registration failed. Please check your inputs.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-cream-100 px-4 py-10">
      <div className="krishi-card w-full max-w-lg p-8">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-forest-700 text-white">
            <Sprout className="h-5 w-5" />
          </div>
          <span className="text-xl font-bold text-forest-950">KrishiAI</span>
        </Link>

        <h1 className="mt-6 text-2xl font-bold text-forest-950">Farmer Registration</h1>
        <p className="mt-1 text-sm text-slate-600">
          Create your account to save crop diagnoses, soil reports, and receive scheme updates.
        </p>

        {error && (
          <div className="mt-4">
            <AlertBanner type="error">{error}</AlertBanner>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-sm font-medium text-slate-700">Full Name</label>
              <input
                type="text"
                required
                minLength={2}
                value={form.name}
                onChange={(e) => handleChange('name', e.target.value)}
                placeholder="Ramesh Gowda"
                className="mt-1 w-full rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">Preferred Language</label>
              <select
                value={form.preferred_language}
                onChange={(e) => handleChange('preferred_language', e.target.value)}
                className="mt-1 w-full rounded-xl border border-forest-200 bg-white px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
              >
                {LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.label} ({l.native})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Email Address</label>
            <input
              type="email"
              required
              value={form.email}
              onChange={(e) => handleChange('email', e.target.value)}
              placeholder="farmer@example.com"
              className="mt-1 w-full rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Password (min 8 characters)</label>
            <input
              type="password"
              required
              minLength={8}
              value={form.password}
              onChange={(e) => handleChange('password', e.target.value)}
              placeholder="Create a strong password"
              className="mt-1 w-full rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label className="block text-sm font-medium text-slate-700">Phone</label>
              <input
                type="text"
                value={form.phone}
                onChange={(e) => handleChange('phone', e.target.value)}
                placeholder="9876543210"
                className="mt-1 w-full rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">District</label>
              <input
                type="text"
                value={form.district}
                onChange={(e) => handleChange('district', e.target.value)}
                placeholder="Mandya"
                className="mt-1 w-full rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">State</label>
              <input
                type="text"
                value={form.state}
                onChange={(e) => handleChange('state', e.target.value)}
                className="mt-1 w-full rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
              />
            </div>
          </div>

          <button type="submit" disabled={submitting} className="krishi-btn-primary w-full">
            {submitting ? 'Creating Account...' : 'Register'}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-600">
          Already registered?{' '}
          <Link to="/login" className="font-semibold text-forest-700 hover:underline">
            Sign In
          </Link>
        </p>
      </div>
    </div>
  );
}
