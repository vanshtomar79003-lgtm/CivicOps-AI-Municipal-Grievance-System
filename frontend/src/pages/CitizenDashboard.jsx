import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bot, Eye, FilePlus2, MapPin, RefreshCw, Star } from 'lucide-react';
import { apiFetch } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { OverdueBadge, PriorityBadge, StatusBadge } from '../components/StatusBadge';

export default function CitizenDashboard() {
  const { user } = useAuth();
  const [data, setData] = useState({ items: [], counts: { total: 0, pending: 0, resolved: 0, escalated: 0 } });
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);

  const load = async (statusFilter = filter) => {
    setLoading(true);
    try {
      const qs = statusFilter && statusFilter !== 'all' ? `?status=${statusFilter}` : '';
      const res = await apiFetch(`/api/complaints/my${qs}`);
      setData(res);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(filter);
  }, [filter]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-extrabold text-civic-navy">Welcome, {user?.full_name}</h1>
          <p className="text-sm text-slate-600">View your complaint history, track SLA progress, and submit feedback after resolution.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/submit" className="btn-teal">
            <FilePlus2 className="h-4 w-4" /> New Complaint
          </Link>
          <Link to="/chatbot" className="btn-primary">
            <Bot className="h-4 w-4" /> AI Assistant
          </Link>
        </div>
      </div>

      {/* KPIs */}
      <div className="mt-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
        {[
          { label: 'Total Submitted', val: data.counts.total, color: 'text-civic-navy' },
          { label: 'In Progress / Open', val: data.counts.pending, color: 'text-blue-700' },
          { label: 'Resolved', val: data.counts.resolved, color: 'text-emerald-700' },
          { label: 'Escalated', val: data.counts.escalated, color: 'text-red-700' },
        ].map((k) => (
          <div key={k.label} className="card p-5">
            <div className={`text-3xl font-extrabold ${k.color}`}>{k.val}</div>
            <div className="mt-1 text-xs font-medium text-slate-500">{k.label}</div>
          </div>
        ))}
      </div>

      {/* Filter Tabs */}
      <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {['all', 'submitted', 'under_review', 'assigned', 'in_progress', 'escalated', 'resolved'].map((s) => (
            <button
              key={s}
              onClick={() => setFilter(s)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold capitalize transition ${
                filter === s
                  ? 'bg-civic-navy text-white'
                  : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              {s.replace('_', ' ')}
            </button>
          ))}
        </div>
        <button onClick={() => load(filter)} className="btn-secondary py-1.5 text-xs">
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </button>
      </div>

      {/* Complaint Cards */}
      <div className="mt-5 space-y-3">
        {loading ? (
          <div className="card p-10 text-center text-sm text-slate-500">Loading your complaints...</div>
        ) : data.items.length === 0 ? (
          <div className="card p-10 text-center">
            <p className="text-sm font-medium text-slate-600">No complaints found for this filter.</p>
            <Link to="/submit" className="btn-teal mt-4">Submit Your First Complaint</Link>
          </div>
        ) : (
          data.items.map((c) => (
            <div key={c.id} className="card p-5 transition hover:border-civic-teal/50">
              <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-bold text-civic-teal">{c.complaint_code}</span>
                    <StatusBadge status={c.status} />
                    <PriorityBadge priority={c.priority} />
                    {c.is_overdue && <OverdueBadge />}
                    {c.is_demo_data && (
                      <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-800">
                        DEMO DATA
                      </span>
                    )}
                  </div>
                  <h3 className="text-base font-bold text-civic-navy">{c.title}</h3>
                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
                    <span className="inline-flex items-center gap-1"><MapPin className="h-3.5 w-3.5" /> {c.location_text}</span>
                    <span className="capitalize">Category: <strong className="text-slate-700">{c.category.replace('_', ' ')}</strong></span>
                    <span>Dept: <strong className="text-slate-700">{c.department_name || 'Pending'}</strong></span>
                    <span>SLA: <strong className="text-slate-700">{c.sla_hours}h</strong></span>
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  {c.status === 'resolved' && !c.feedback && (
                    <Link to={`/track/${c.complaint_code}`} className="inline-flex items-center gap-1 rounded-lg bg-amber-100 px-3 py-1.5 text-xs font-bold text-amber-900 hover:bg-amber-200">
                      <Star className="h-3.5 w-3.5" /> Give Feedback
                    </Link>
                  )}
                  <Link to={`/track/${c.complaint_code}`} className="btn-secondary py-1.5 text-xs">
                    <Eye className="h-3.5 w-3.5" /> Track & Trace
                  </Link>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
