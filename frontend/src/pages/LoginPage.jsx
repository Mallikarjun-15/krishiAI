import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Sprout } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { AlertBanner } from '../components/CommonUI';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from || '/dashboard';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const data = await login({ email, password });
      if (data.user?.role === 'admin' && redirectTo === '/dashboard') {
        navigate('/admin');
      } else {
        navigate(redirectTo);
      }
    } catch (err) {
      setError(err.response?.data?.error || 'Login failed. Check your credentials.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-cream-100 px-4 py-12">
      <div className="krishi-card w-full max-w-md p-8">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-forest-700 text-white">
            <Sprout className="h-5 w-5" />
          </div>
          <span className="text-xl font-bold text-forest-950">KrishiAI</span>
        </Link>

        <h1 className="mt-6 text-2xl font-bold text-forest-950">Welcome Back</h1>
        <p className="mt-1 text-sm text-slate-600">Sign in to access your farm history, alerts, and AI assistant.</p>

        {error && (
          <div className="mt-4">
            <AlertBanner type="error">{error}</AlertBanner>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700">Email Address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="farmer@example.com"
              className="mt-1 w-full rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="mt-1 w-full rounded-xl border border-forest-200 px-3.5 py-2.5 text-sm focus:border-forest-600 focus:outline-none"
            />
          </div>

          <button type="submit" disabled={submitting} className="krishi-btn-primary w-full">
            {submitting ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-600">
          New to KrishiAI?{' '}
          <Link to="/register" className="font-semibold text-forest-700 hover:underline">
            Create Farmer Account
          </Link>
        </p>
      </div>
    </div>
  );
}
