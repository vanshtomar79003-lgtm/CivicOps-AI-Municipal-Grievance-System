import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, ShieldCheck, UserPlus } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    phone: '',
    password: '',
    ward: '',
    preferred_language: 'en',
  });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (k, v) => setForm((prev) => ({ ...prev, [k]: v }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await register(form);
      navigate('/dashboard');
    } catch (err) {
      setError(err.message || 'Registration failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-10">
      <div className="card p-7">
        <div className="text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-civic-teal text-white">
            <UserPlus className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-2xl font-extrabold text-civic-navy">Citizen Registration</h1>
          <p className="mt-1 text-xs text-slate-500">Minimum info only. We never ask for Aadhaar, PAN, OTP, or banking details.</p>
        </div>

        <div className="mt-4 flex items-start gap-2 rounded-xl bg-teal-50 border border-teal-200 px-3 py-2 text-[11px] text-teal-900">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-civic-teal" />
          <span>Data minimization enforced: phone and ward are optional and used only for civic routing and demo updates.</span>
        </div>

        {error && (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-700">
            <AlertCircle className="h-4 w-4 shrink-0" /> {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-3.5">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Full Name *</label>
            <input required minLength={2} value={form.full_name} onChange={(e) => handleChange('full_name', e.target.value)} className="input-field" placeholder="e.g., Rohan Mehta" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Email *</label>
            <input required type="email" value={form.email} onChange={(e) => handleChange('email', e.target.value)} className="input-field" placeholder="rohan@example.com" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Ward (Optional)</label>
              <input value={form.ward} onChange={(e) => handleChange('ward', e.target.value)} className="input-field" placeholder="Ward 12" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Language</label>
              <select value={form.preferred_language} onChange={(e) => handleChange('preferred_language', e.target.value)} className="input-field">
                <option value="en">English</option>
                <option value="hi">Hindi (हिन्दी)</option>
              </select>
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Phone (Optional)</label>
            <input value={form.phone} onChange={(e) => handleChange('phone', e.target.value)} className="input-field" placeholder="Optional contact" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Password * (min 8 chars)</label>
            <input required minLength={8} type="password" value={form.password} onChange={(e) => handleChange('password', e.target.value)} className="input-field" placeholder="Choose a strong password" />
          </div>
          <button type="submit" disabled={submitting} className="btn-teal w-full py-3">
            {submitting ? 'Creating Account...' : 'Create Citizen Account'}
          </button>
        </form>

        <p className="mt-5 text-center text-xs text-slate-600">
          Already registered?{' '}
          <Link to="/login" className="font-semibold text-civic-teal hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
