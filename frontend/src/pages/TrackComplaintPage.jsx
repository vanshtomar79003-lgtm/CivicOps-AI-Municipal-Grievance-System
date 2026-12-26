import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  AlertCircle,
  CalendarClock,
  CheckCircle2,
  Copy,
  MapPin,
  Search,
  Star,
  UserCheck,
} from 'lucide-react';
import { apiFetch } from '../api/client';
import AgentTrace from '../components/AgentTrace';
import { AiModeBadge, OverdueBadge, PriorityBadge, StatusBadge } from '../components/StatusBadge';

export default function TrackComplaintPage() {
  const { complaintCode: urlCode } = useParams();
  const navigate = useNavigate();
  const [query, setQuery] = useState(urlCode || '');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Feedback state
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState('');
  const [fbDone, setFbDone] = useState(false);
  const [fbError, setFbError] = useState('');

  const fetchComplaint = async (code) => {
    const clean = (code || '').trim().toUpperCase();
    if (!clean) return;
    setLoading(true);
    setError('');
    setData(null);
    setFbDone(false);
    setFbError('');
    try {
      const res = await apiFetch(`/api/complaints/track/${encodeURIComponent(clean)}`);
      setData(res);
    } catch (err) {
      setError(err.message || 'Complaint not found.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (urlCode) {
      setQuery(urlCode);
      fetchComplaint(urlCode);
    }
  }, [urlCode]);

  const handleSearch = (e) => {
    e.preventDefault();
    if (query.trim()) {
      navigate(`/track/${query.trim().toUpperCase()}`);
    }
  };

  const handleFeedback = async (e) => {
    e.preventDefault();
    setFbError('');
    try {
      await apiFetch(`/api/complaints/${data.complaint_code}/feedback`, {
        method: 'POST',
        body: { rating, comment },
      });
      setFbDone(true);
      await fetchComplaint(data.complaint_code);
    } catch (err) {
      setFbError(err.message);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
      <div className="text-center">
        <h1 className="text-2xl font-extrabold text-civic-navy">Track Complaint Status</h1>
        <p className="mt-1 text-sm text-slate-600">Enter your unique tracking ID to view live progress, SLA deadline, and AI routing rationale.</p>
      </div>

      <form onSubmit={handleSearch} className="mx-auto mt-6 flex max-w-xl gap-2">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="e.g., GRV-2026-1001"
          className="input-field font-mono uppercase"
        />
        <button type="submit" disabled={loading} className="btn-primary shrink-0 px-5">
          <Search className="h-4 w-4" /> Track
        </button>
      </form>

      <div className="mt-3 flex flex-wrap justify-center gap-2 text-xs text-slate-500">
        <span>Demo IDs:</span>
        {['GRV-2026-1001', 'GRV-2026-1003', 'GRV-2026-1004', 'GRV-2026-1005', 'GRV-2026-1007'].map((id) => (
          <button
            key={id}
            type="button"
            onClick={() => navigate(`/track/${id}`)}
            className="rounded-md border border-slate-200 bg-white px-2 py-0.5 font-mono text-[11px] font-semibold text-civic-teal hover:bg-teal-50"
          >
            {id}
          </button>
        ))}
      </div>

      {loading && <div className="card mt-8 p-10 text-center text-sm text-slate-500">Looking up complaint...</div>}

      {error && (
        <div className="mx-auto mt-6 flex max-w-xl items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          <AlertCircle className="h-5 w-5 shrink-0" /> {error}
        </div>
      )}

      {data && (
        <div className="mt-8 space-y-6">
          <div className="card p-6">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-sm font-extrabold text-civic-teal">{data.complaint_code}</span>
                  <StatusBadge status={data.status} />
                  <PriorityBadge priority={data.priority} />
                  <AiModeBadge mode={data.ai_mode} />
                  {data.is_overdue && <OverdueBadge />}
                  {data.is_demo_data && (
                    <span className="rounded bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-800">DEMO DATA</span>
                  )}
                </div>
                <h2 className="mt-2 text-xl font-extrabold text-civic-navy">{data.title}</h2>
              </div>
              {data.duplicate_of_code && (
                <div className="inline-flex items-center gap-1.5 rounded-xl border border-purple-200 bg-purple-50 px-3 py-1.5 text-xs font-semibold text-purple-900">
                  <Copy className="h-3.5 w-3.5" /> Linked Duplicate of {data.duplicate_of_code}
                </div>
              )}
            </div>

            <p className="mt-3 text-sm leading-relaxed text-slate-700">{data.description}</p>

            {data.image_path && (
              <div className="mt-4">
                <img src={data.image_path} alt="Uploaded civic evidence" className="max-h-64 rounded-xl border border-slate-200 object-cover" />
              </div>
            )}

            <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
              <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
                <div className="text-slate-500 flex items-center gap-1"><MapPin className="h-3.5 w-3.5" /> Location</div>
                <div className="mt-1 font-bold text-slate-800">{data.location_text}</div>
                {data.ward && <div className="text-slate-500">{data.ward}</div>}
              </div>
              <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
                <div className="text-slate-500">Department</div>
                <div className="mt-1 font-bold text-civic-navy">{data.department_name || 'Pending Triage'}</div>
                <div className="capitalize text-slate-500">{data.category?.replace('_', ' ')}</div>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
                <div className="text-slate-500 flex items-center gap-1"><UserCheck className="h-3.5 w-3.5" /> Assigned Officer</div>
                <div className="mt-1 font-bold text-slate-800">{data.assigned_officer_name || 'Queued for assignment'}</div>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
                <div className="text-slate-500 flex items-center gap-1"><CalendarClock className="h-3.5 w-3.5" /> SLA Target</div>
                <div className="mt-1 font-bold text-slate-800">{data.sla_hours} hours</div>
                {data.sla_deadline && (
                  <div className="text-slate-500">{new Date(data.sla_deadline).toLocaleString()}</div>
                )}
              </div>
            </div>

            {data.ai_explanation && (
              <div className="mt-5 rounded-xl border border-teal-200 bg-teal-50/60 p-4 text-xs leading-relaxed text-slate-700">
                <strong className="text-civic-navy">AI Classification & Routing Explanation:</strong> {data.ai_explanation}
              </div>
            )}

            {data.resolution_notes && (
              <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-900">
                <strong className="inline-flex items-center gap-1"><CheckCircle2 className="h-4 w-4" /> Verified Resolution Notes:</strong> {data.resolution_notes}
              </div>
            )}
          </div>

          {/* Status Timeline & Feedback */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="card p-6">
              <h3 className="text-sm font-bold text-civic-navy">Status Timeline</h3>
              <ol className="mt-4 space-y-4 border-l-2 border-slate-200 pl-4">
                {(data.status_history || []).map((h) => (
                  <li key={h.id} className="relative">
                    <span className="absolute -left-[21px] top-1 h-2.5 w-2.5 rounded-full bg-civic-teal ring-4 ring-white" />
                    <div className="flex items-center gap-2">
                      <StatusBadge status={h.new_status} />
                      <span className="text-[11px] uppercase text-slate-400">{h.changed_by_role}</span>
                    </div>
                    <p className="mt-1 text-xs text-slate-600">{h.remarks}</p>
                    <p className="text-[10px] text-slate-400">{h.created_at ? new Date(h.created_at).toLocaleString() : ''}</p>
                  </li>
                ))}
              </ol>
            </div>

            <div className="card p-6">
              <h3 className="text-sm font-bold text-civic-navy">Citizen Feedback</h3>
              {data.feedback ? (
                <div className="mt-4 rounded-xl bg-amber-50 border border-amber-200 p-4">
                  <div className="flex items-center gap-1 text-amber-500">
                    {[1, 2, 3, 4, 5].map((n) => (
                      <Star key={n} className={`h-4 w-4 ${n <= data.feedback.rating ? 'fill-amber-400' : 'text-slate-300'}`} />
                    ))}
                    <span className="ml-2 text-xs font-bold text-amber-900">{data.feedback.rating}/5</span>
                  </div>
                  <p className="mt-2 text-xs text-slate-700">{data.feedback.comment || 'No written comment.'}</p>
                </div>
              ) : data.can_submit_feedback ? (
                <form onSubmit={handleFeedback} className="mt-4 space-y-3">
                  {fbError && <div className="text-xs text-red-600">{fbError}</div>}
                  {fbDone && <div className="text-xs text-emerald-700 font-semibold">Thank you for your feedback!</div>}
                  <div>
                    <label className="text-xs font-semibold text-slate-700">Rate Resolution Quality</label>
                    <div className="mt-1.5 flex gap-1.5">
                      {[1, 2, 3, 4, 5].map((n) => (
                        <button
                          key={n}
                          type="button"
                          onClick={() => setRating(n)}
                          className="rounded-lg border border-slate-200 p-1.5 hover:bg-amber-50"
                        >
                          <Star className={`h-5 w-5 ${n <= rating ? 'fill-amber-400 text-amber-500' : 'text-slate-300'}`} />
                        </button>
                      ))}
                    </div>
                  </div>
                  <textarea
                    rows={3}
                    value={comment}
                    onChange={(e) => setComment(e.target.value)}
                    placeholder="Share your feedback on how this issue was resolved..."
                    className="input-field"
                  />
                  <button type="submit" className="btn-teal w-full">Submit Feedback</button>
                </form>
              ) : (
                <p className="mt-3 text-xs text-slate-500">
                  {data.status !== 'resolved'
                    ? 'Feedback unlocks after an authorized municipal officer confirms the complaint is resolved.'
                    : 'Sign in as the original citizen submitter to rate this resolution.'}
                </p>
              )}
            </div>
          </div>

          {data.agent_logs && data.agent_logs.length > 0 && (
            <div className="card p-6">
              <AgentTrace logs={data.agent_logs} />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
