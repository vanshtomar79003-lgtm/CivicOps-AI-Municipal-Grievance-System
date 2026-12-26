import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Bot,
  Building2,
  CheckCircle2,
  CopyCheck,
  FilePlus2,
  GitBranch,
  Search,
  ShieldCheck,
  Siren,
  Sparkles,
  Timer,
} from 'lucide-react';
import { apiFetch } from '../api/client';

const AGENTS = [
  { num: 1, title: 'Complaint Understanding', desc: 'Parses English & Hindi descriptions, checks for missing details, and redacts sensitive PII.' },
  { num: 2, title: 'Classification Agent', desc: 'Classifies issues into potholes, garbage, streetlights, drainage, water supply, or illegal dumping using RAG.' },
  { num: 3, title: 'Department Routing', desc: 'Maps grievances to the exact municipal department and suggests the least-loaded ward officer.' },
  { num: 4, title: 'Duplicate Detection', desc: 'Flags repeated complaints in the same locality via TF-IDF similarity for human review.' },
  { num: 5, title: 'Priority & SLA Agent', desc: 'Assigns priority and calculates realistic SLA deadlines from municipal policy rules.' },
  { num: 6, title: 'Resolution & Escalation', desc: 'Monitors overdue complaints, triggers escalation alerts, and blocks auto-closure without review.' },
];

export default function LandingPage() {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    apiFetch('/api/public/stats').then(setStats).catch(() => {});
  }, []);

  return (
    <div>
      {/* Hero */}
      <section className="relative overflow-hidden bg-gradient-to-br from-civic-navy via-civic-blue to-slate-900 text-white">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:py-24">
          <div className="grid items-center gap-12 lg:grid-cols-2">
            <div>
              <span className="inline-flex items-center gap-2 rounded-full border border-teal-400/30 bg-teal-500/15 px-3 py-1 text-xs font-semibold text-teal-200">
                <Sparkles className="h-3.5 w-3.5" /> Project 19 • LangGraph + Google Gemini Demo
              </span>
              <h1 className="mt-5 text-4xl font-extrabold tracking-tight sm:text-5xl leading-tight">
                AI-Based Municipal Civic Grievance Operations
              </h1>
              <p className="mt-4 text-lg font-medium text-teal-200">
                “Report a Problem. Let AI Understand It. Get It to the Right Department. Track It Until Resolution.”
              </p>
              <p className="mt-3 max-w-xl text-sm leading-relaxed text-slate-300">
                A full-stack civic operations portal powered by 6 connected LangGraph agents, municipal policy RAG,
                bilingual English/Hindi complaint chat, duplicate detection, SLA tracking, and human-in-the-loop approvals.
              </p>

              <div className="mt-8 flex flex-wrap gap-3">
                <Link to="/submit" className="btn-teal px-5 py-3 text-base">
                  <FilePlus2 className="h-5 w-5" /> Report an Issue
                </Link>
                <Link to="/chatbot" className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-5 py-3 text-base font-semibold text-white transition hover:bg-white/20">
                  <Bot className="h-5 w-5" /> Use AI Chatbot (EN / हिं)
                </Link>
                <Link to="/track" className="inline-flex items-center gap-2 rounded-xl border border-white/20 px-4 py-3 text-sm font-semibold text-slate-200 transition hover:bg-white/10">
                  <Search className="h-4 w-4" /> Track Status
                </Link>
              </div>
            </div>

            {/* Live Demo Stats Card */}
            <div className="rounded-3xl border border-white/15 bg-white/10 p-6 backdrop-blur-md">
              <div className="flex items-center justify-between border-b border-white/15 pb-3">
                <span className="text-sm font-bold text-white">Live Operations Snapshot</span>
                <span className="rounded-full bg-amber-400/20 px-2.5 py-0.5 text-[11px] font-semibold text-amber-200">
                  Includes Demo Data
                </span>
              </div>
              <div className="mt-5 grid grid-cols-2 gap-4">
                <div className="rounded-2xl bg-white/10 p-4">
                  <div className="text-3xl font-extrabold">{stats?.total ?? '—'}</div>
                  <div className="mt-1 text-xs text-slate-200">Total Complaints</div>
                </div>
                <div className="rounded-2xl bg-white/10 p-4">
                  <div className="text-3xl font-extrabold text-teal-300">{stats?.resolved ?? '—'}</div>
                  <div className="mt-1 text-xs text-slate-200">Verified Resolved</div>
                </div>
                <div className="rounded-2xl bg-white/10 p-4">
                  <div className="text-3xl font-extrabold text-amber-300">{stats?.pending ?? '—'}</div>
                  <div className="mt-1 text-xs text-slate-200">Active / Pending</div>
                </div>
                <div className="rounded-2xl bg-white/10 p-4">
                  <div className="text-3xl font-extrabold text-rose-300">{stats?.escalated ?? '—'}</div>
                  <div className="mt-1 text-xs text-slate-200">Escalated</div>
                </div>
              </div>
              <div className="mt-5 rounded-xl bg-civic-navy/60 p-3.5 text-xs text-slate-200">
                Try tracking sample ID{' '}
                <Link to="/track/GRV-2026-1001" className="font-bold text-teal-300 underline">
                  GRV-2026-1001
                </Link>{' '}
                (Pothole),{' '}
                <Link to="/track/GRV-2026-1004" className="font-bold text-amber-300 underline">
                  GRV-2026-1004
                </Link>{' '}
                (Escalated), or{' '}
                <Link to="/track/GRV-2026-1003" className="font-bold text-emerald-300 underline">
                  GRV-2026-1003
                </Link>{' '}
                (Resolved).
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 6 Connected AI Agents */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="text-center">
          <span className="text-xs font-bold uppercase tracking-widest text-civic-teal">
            LangGraph Orchestration
          </span>
          <h2 className="mt-2 text-3xl font-extrabold text-civic-navy">
            6 Connected AI Agents Working Together
          </h2>
          <p className="mx-auto mt-2 max-w-2xl text-sm text-slate-600">
            Every complaint runs through a transparent, auditable pipeline backed by municipal policy RAG,
            custom Python tools, and human approval checkpoints.
          </p>
        </div>

        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {AGENTS.map((a) => (
            <div key={a.num} className="card p-5 transition hover:-translate-y-0.5 hover:shadow-md">
              <div className="flex items-center gap-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-civic-navy text-sm font-extrabold text-white">
                  {a.num}
                </span>
                <h3 className="text-base font-bold text-civic-navy">{a.title}</h3>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-slate-600">{a.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Feature Highlights */}
      <section className="border-t border-slate-200 bg-white py-14">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="grid gap-6 md:grid-cols-4">
            {[
              { icon: ShieldCheck, title: 'Privacy-First Guard', desc: 'Automatically detects & redacts Aadhaar, PAN, OTP, and bank details.' },
              { icon: CopyCheck, title: 'Duplicate Review', desc: 'Links similar grievances and routes them to admins before closing.' },
              { icon: Timer, title: 'SLA Monitoring', desc: 'Flags overdue complaints and drafts human-approved escalations.' },
              { icon: GitBranch, title: 'Explainable AI', desc: 'Shows classification reasoning, confidence, tool calls, and RAG sources.' },
            ].map((f) => (
              <div key={f.title} className="flex gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal-50 text-civic-teal">
                  <f.icon className="h-5 w-5" />
                </div>
                <div>
                  <h4 className="text-sm font-bold text-civic-navy">{f.title}</h4>
                  <p className="mt-1 text-xs leading-relaxed text-slate-600">{f.desc}</p>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-10 rounded-2xl bg-civic-surface p-6 flex flex-col items-start justify-between gap-4 border border-slate-200 sm:flex-row sm:items-center">
            <div className="flex items-start gap-3">
              <Building2 className="mt-0.5 h-6 w-6 text-civic-navy" />
              <div>
                <h3 className="text-base font-bold text-civic-navy">Ready to explore the Admin Operations Dashboard?</h3>
                <p className="text-xs text-slate-600">
                  Demo Citizen, Officer, and Admin credentials are available right on the Sign In page.
                </p>
              </div>
            </div>
            <Link to="/login" className="btn-primary shrink-0">
              Sign In to Portal <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
