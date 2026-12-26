import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, KeyRound, LogIn } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const user = await login(email, password);
      navigate(user.role === 'admin' || user.role === 'officer' ? '/admin' : '/dashboard');
    } catch (err) {
      setError(err.message || 'Sign in failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (demoEmail, demoPass) => {
    setEmail(demoEmail);
    setPassword(demoPass);
    setError('');
  };

  return (
    <div className="mx-auto max-w-md px-4 py-12">
      <div className="card p-7">
        <div className="text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-civic-navy text-white">
            <LogIn className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-2xl font-extrabold text-civic-navy">Sign In to CivicOps AI</h1>
          <p className="mt-1 text-xs text-slate-500">Access your complaints, AI assistant, or authorized operations dashboard.</p>
        </div>

        {error && (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-700">
            <AlertCircle className="h-4 w-4 shrink-0" /> {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Email Address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="input-field"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              className="input-field"
            />
          </div>
          <button type="submit" disabled={submitting} className="btn-primary w-full py-3">
            {submitting ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        {/* Clearly labeled demo credentials */}
        <div className="mt-6 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-3.5">
          <div className="mb-2 flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-600">
            <KeyRound className="h-3.5 w-3.5 text-civic-teal" /> Demo Accounts (Unofficial Prototype)
          </div>
          <div className="grid gap-1.5">
            <button type="button" onClick={() => fillDemo('citizen@civicops.demo', 'Citizen@123')} className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs hover:bg-teal-50">
              <span className="font-semibold text-civic-navy">Citizen</span>
              <span className="text-slate-500">citizen@civicops.demo</span>
            </button>
            <button type="button" onClick={() => fillDemo('officer.roads@civicops.demo', 'Officer@123')} className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs hover:bg-teal-50">
              <span className="font-semibold text-civic-navy">Roads Officer</span>
              <span className="text-slate-500">officer.roads@civicops.demo</span>
            </button>
            <button type="button" onClick={() => fillDemo('admin@civicops.demo', 'Admin@123')} className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs hover:bg-teal-50">
              <span className="font-semibold text-civic-navy">Admin</span>
              <span className="text-slate-500">admin@civicops.demo</span>
            </button>
          </div>
        </div>

        <p className="mt-5 text-center text-xs text-slate-600">
          New citizen?{' '}
          <Link to="/register" className="font-semibold text-civic-teal hover:underline">
            Create an account
          </Link>
        </p>
      </div>
    </div>
  );
}
