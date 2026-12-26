import React from 'react';
import { AlertTriangle, Bot, CheckCircle2, Clock, Copy, ShieldAlert } from 'lucide-react';

const STATUS_STYLES = {
  submitted: 'bg-slate-100 text-slate-700 border-slate-200',
  under_review: 'bg-amber-50 text-amber-800 border-amber-200',
  assigned: 'bg-blue-50 text-blue-800 border-blue-200',
  in_progress: 'bg-indigo-50 text-indigo-800 border-indigo-200',
  pending_info: 'bg-orange-50 text-orange-800 border-orange-200',
  escalated: 'bg-red-50 text-red-800 border-red-200',
  resolved: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  rejected: 'bg-slate-200 text-slate-600 border-slate-300',
  duplicate: 'bg-purple-50 text-purple-800 border-purple-200',
};

const PRIORITY_STYLES = {
  low: 'bg-slate-100 text-slate-700',
  medium: 'bg-sky-100 text-sky-800',
  high: 'bg-amber-100 text-amber-900',
  critical: 'bg-red-600 text-white',
};

export function StatusBadge({ status }) {
  const cls = STATUS_STYLES[status] || STATUS_STYLES.submitted;
  const label = (status || 'submitted').replace(/_/g, ' ');
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold capitalize ${cls}`}>
      {status === 'resolved' && <CheckCircle2 className="h-3 w-3" />}
      {status === 'escalated' && <ShieldAlert className="h-3 w-3" />}
      {status === 'duplicate' && <Copy className="h-3 w-3" />}
      {label}
    </span>
  );
}

export function PriorityBadge({ priority }) {
  const cls = PRIORITY_STYLES[priority] || PRIORITY_STYLES.medium;
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-bold uppercase tracking-wide ${cls}`}>
      {priority === 'critical' && <AlertTriangle className="h-3 w-3" />}
      {priority || 'medium'}
    </span>
  );
}

export function OverdueBadge() {
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-red-100 px-2 py-0.5 text-[11px] font-bold text-red-700">
      <Clock className="h-3 w-3" /> SLA Breached
    </span>
  );
}

export function AiModeBadge({ mode }) {
  const isLive = mode === 'gemini';
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
        isLive
          ? 'bg-teal-100 text-teal-800 border border-teal-200'
          : 'bg-slate-100 text-slate-600 border border-slate-200'
      }`}
      title={isLive ? 'Powered by Google Gemini API' : 'Rule-based simulated AI fallback (no API key or AI unavailable)'}
    >
      <Bot className="h-3 w-3" />
      {isLive ? 'Live Gemini AI' : mode === 'simulated_fallback' ? 'Fallback AI' : 'Simulated AI'}
    </span>
  );
}
