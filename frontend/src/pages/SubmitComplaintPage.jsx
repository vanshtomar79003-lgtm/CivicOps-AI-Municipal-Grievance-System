import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  CheckCircle2,
  Copy,
  HelpCircle,
  ImagePlus,
  Send,
  ShieldAlert,
  Sparkles,
} from 'lucide-react';
import { apiFetch } from '../api/client';
import AgentTrace from '../components/AgentTrace';
import { PriorityBadge, StatusBadge } from '../components/StatusBadge';

export default function SubmitComplaintPage() {
  const [form, setForm] = useState({
    title: '',
    description: '',
    category: 'auto',
    location_text: '',
    ward: '',
    landmark: '',
    language: 'en',
  });
  const [image, setImage] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');
  const [preview, setPreview] = useState(null);
  const [clarification, setClarification] = useState(null);
  const [result, setResult] = useState(null);

  const update = (k, v) => setForm((p) => ({ ...p, [k]: v }));

  const buildFormData = (forceSubmit = false) => {
    const fd = new FormData();
    Object.entries(form).forEach(([k, v]) => fd.append(k, v || ''));
    if (image) fd.append('image', image);
    if (forceSubmit) fd.append('confirm_submit_despite_missing', 'true');
    return fd;
  };

  const handleAnalyzePreview = async () => {
    setError('');
    setClarification(null);
    setAnalyzing(true);
    try {
      const fd = new FormData();
      Object.entries(form).forEach(([k, v]) => fd.append(k, v || ''));
      const data = await apiFetch('/api/complaints/analyze', { method: 'POST', body: fd });
      setPreview(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setAnalyzing(false);
    }
  };

  const handleSubmit = async (e, forceSubmit = false) => {
    if (e) e.preventDefault();
    setError('');
    setClarification(null);
    setSubmitting(true);
    try {
      const data = await apiFetch('/api/complaints', {
        method: 'POST',
        body: buildFormData(forceSubmit),
      });
      if (data.needs_clarification) {
        setClarification(data);
      } else {
        setResult(data);
        setPreview(null);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (result?.complaint) {
    const c = result.complaint;
    return (
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
        <div className="card p-7">
          <div className="flex items-start gap-3">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-700">
              <CheckCircle2 className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-2xl font-extrabold text-civic-navy">Complaint Registered Successfully</h1>
              <p className="mt-1 text-sm text-slate-600">
                Save your tracking ID: <strong className="font-mono text-civic-teal text-base">{c.complaint_code}</strong>
              </p>
            </div>
          </div>

          {result.pii_warning && (
            <div className="mt-4 flex items-start gap-2 rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
              <span>
                <strong>Privacy Protection Triggered:</strong> Sensitive info ({result.pii_types?.join(', ')}) was detected and redacted automatically. Never share Aadhaar, PAN, OTP, or bank details.
              </span>
            </div>
          )}

          {c.is_duplicate && (
            <div className="mt-4 flex items-start gap-2 rounded-xl border border-purple-200 bg-purple-50 p-3 text-xs text-purple-900">
              <Copy className="mt-0.5 h-4 w-4 shrink-0" />
              <span>
                <strong>Potential Duplicate Flagged:</strong> Similar to open complaint <strong>{c.duplicate_of_code}</strong>. An administrator will review it before merging.
              </span>
            </div>
          )}

          <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
              <div className="text-[11px] font-semibold text-slate-500">Status</div>
              <div className="mt-1"><StatusBadge status={c.status} /></div>
            </div>
            <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
              <div className="text-[11px] font-semibold text-slate-500">Priority & SLA</div>
              <div className="mt-1 flex items-center gap-2">
                <PriorityBadge priority={c.priority} />
                <span className="text-xs font-bold text-slate-700">{c.sla_hours}h</span>
              </div>
            </div>
            <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
              <div className="text-[11px] font-semibold text-slate-500">Routed Department</div>
              <div className="mt-1 text-xs font-bold text-civic-navy">{c.department_name || 'Pending Triage'}</div>
            </div>
            <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
              <div className="text-[11px] font-semibold text-slate-500">Category</div>
              <div className="mt-1 text-xs font-bold capitalize text-civic-navy">{c.category.replace('_', ' ')} ({Math.round((c.ai_confidence || 0) * 100)}%)</div>
            </div>
          </div>

          <div className="mt-5 rounded-xl bg-teal-50/70 border border-teal-200 p-4 text-xs leading-relaxed text-slate-700">
            <strong className="text-civic-navy">Why the AI routed this complaint here:</strong> {c.ai_explanation}
          </div>

          <div className="mt-6">
            <AgentTrace logs={result.agent_logs} />
          </div>

          <div className="mt-6 flex flex-wrap gap-3">
            <Link to={`/track/${c.complaint_code}`} className="btn-primary">Track This Complaint</Link>
            <Link to="/dashboard" className="btn-secondary">Go to My Dashboard</Link>
            <button onClick={() => { setResult(null); setForm({ title: '', description: '', category: 'auto', location_text: '', ward: '', landmark: '', language: 'en' }); setImage(null); }} className="btn-secondary">
              Submit Another
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="mb-6">
        <h1 className="text-2xl font-extrabold text-civic-navy">Submit a Civic Complaint</h1>
        <p className="text-sm text-slate-600">Describe the problem in English or Hindi. Our 6 AI agents will classify, check duplicates, assign SLA, and route it.</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <form onSubmit={(e) => handleSubmit(e, false)} className="card p-6 space-y-4 lg:col-span-3">
          {/* Privacy Reminder */}
          <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>
              <strong>Privacy Rule:</strong> Never enter Aadhaar, PAN, bank details, passwords, or OTPs. Any detected identifiers are automatically redacted.
            </span>
          </div>

          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-700">
              {error}
            </div>
          )}

          {clarification && (
            <div className="rounded-xl border border-orange-300 bg-orange-50 p-4 text-xs text-orange-950 space-y-2">
              <div className="flex items-center gap-2 font-bold">
                <HelpCircle className="h-4 w-4 text-orange-700" /> Clarification Needed Before Routing
              </div>
              <p>{clarification.message}</p>
              <ul className="list-disc pl-5 space-y-1">
                {clarification.questions?.map((q, i) => <li key={i}>{q}</li>)}
              </ul>
              <button type="button" onClick={() => handleSubmit(null, true)} className="mt-2 rounded-lg border border-orange-400 bg-white px-3 py-1.5 font-semibold text-orange-900 hover:bg-orange-100">
                Submit Anyway (Admin will request details)
              </button>
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Language</label>
              <select value={form.language} onChange={(e) => update('language', e.target.value)} className="input-field">
                <option value="en">English</option>
                <option value="hi">Hindi / Hinglish (हिन्दी)</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Category (AI Auto-Detect Recommended)</label>
              <select value={form.category} onChange={(e) => update('category', e.target.value)} className="input-field">
                <option value="auto">Let AI Auto-Classify</option>
                <option value="potholes">Potholes & Roads</option>
                <option value="garbage">Garbage & Sanitation</option>
                <option value="streetlights">Streetlights & Electrical</option>
                <option value="drainage">Drainage & Waterlogging</option>
                <option value="water_supply">Water Supply & Leaks</option>
                <option value="illegal_dumping">Illegal Dumping</option>
                <option value="other">Other Civic Issue</option>
              </select>
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Short Title (Optional)</label>
            <input value={form.title} onChange={(e) => update('title', e.target.value)} className="input-field" placeholder="e.g., Large pothole near bus stop" />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Complaint Description *</label>
            <textarea
              required
              rows={4}
              value={form.description}
              onChange={(e) => update('description', e.target.value)}
              className="input-field"
              placeholder="Describe the issue clearly in English or Hindi (e.g., Deep pothole near Metro Pillar 42 causing bikes to skid...)"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Location / Street *</label>
              <input value={form.location_text} onChange={(e) => update('location_text', e.target.value)} className="input-field" placeholder="e.g., 100ft Road, Indiranagar" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Ward (Optional)</label>
              <input value={form.ward} onChange={(e) => update('ward', e.target.value)} className="input-field" placeholder="e.g., Ward 12 - Indiranagar" />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Nearest Landmark (Optional)</label>
            <input value={form.landmark} onChange={(e) => update('landmark', e.target.value)} className="input-field" placeholder="e.g., Opposite City Library" />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Attach Photo (Optional — JPG/PNG/WEBP, max 5MB)</label>
            <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-4 text-xs text-slate-600 transition hover:border-civic-teal hover:bg-teal-50/40">
              <ImagePlus className="h-4 w-4 text-civic-teal" />
              <span>{image ? image.name : 'Click to upload evidence photo'}</span>
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                onChange={(e) => setImage(e.target.files?.[0] || null)}
              />
            </label>
          </div>

          <div className="flex flex-wrap gap-3 pt-2">
            <button type="button" onClick={handleAnalyzePreview} disabled={analyzing || !form.description.trim()} className="btn-secondary">
              <Sparkles className="h-4 w-4 text-civic-teal" /> {analyzing ? 'Analyzing...' : 'Preview AI Analysis'}
            </button>
            <button type="submit" disabled={submitting} className="btn-teal flex-1 sm:flex-none px-6">
              <Send className="h-4 w-4" /> {submitting ? 'Submitting...' : 'Submit Complaint'}
            </button>
          </div>
        </form>

        {/* Live AI Preview Sidebar */}
        <div className="lg:col-span-2 space-y-4">
          <div className="card p-5">
            <h3 className="text-sm font-bold text-civic-navy flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-civic-teal" /> Real-Time AI Triage Preview
            </h3>
            {!preview ? (
              <p className="mt-2 text-xs leading-relaxed text-slate-500">
                Click <strong>Preview AI Analysis</strong> to inspect how the 6 LangGraph agents classify your issue,
                retrieve municipal policy RAG rules, check for duplicates, and calculate SLA before submitting.
              </p>
            ) : (
              <div className="mt-4 space-y-3">
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <span className="text-slate-500">Category</span>
                    <div className="font-bold capitalize text-civic-navy">{preview.category?.replace('_', ' ')}</div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <span className="text-slate-500">Priority / SLA</span>
                    <div className="mt-0.5 flex items-center gap-1.5">
                      <PriorityBadge priority={preview.priority} />
                      <span className="font-bold">{preview.sla_hours}h</span>
                    </div>
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-2.5 text-xs">
                  <span className="text-slate-500">Department</span>
                  <div className="font-bold text-civic-navy">{preview.department_name}</div>
                </div>
                {preview.is_duplicate && (
                  <div className="rounded-lg bg-purple-50 border border-purple-200 p-2.5 text-xs text-purple-900">
                    <strong>Duplicate Alert:</strong> {preview.duplicate_reason}
                  </div>
                )}
                {preview.pii_warning && (
                  <div className="rounded-lg bg-amber-50 border border-amber-200 p-2.5 text-xs text-amber-900">
                    <strong>PII Detected & Redacted:</strong> {preview.pii_types?.join(', ')}
                  </div>
                )}
                <AgentTrace logs={preview.agent_logs} />
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
