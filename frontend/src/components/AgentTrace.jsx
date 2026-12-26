import React from 'react';
import { BookOpen, CheckCircle2, Cpu, Wrench, AlertCircle } from 'lucide-react';
import { AiModeBadge } from './StatusBadge';

export default function AgentTrace({ logs = [] }) {
  if (!logs || logs.length === 0) return null;

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h4 className="flex items-center gap-2 text-sm font-bold text-civic-navy">
          <Cpu className="h-4 w-4 text-civic-teal" />
          LangGraph 6-Agent Execution Trace
        </h4>
        <AiModeBadge mode={logs[0]?.ai_mode} />
      </div>

      <div className="space-y-2.5">
        {logs.map((log, idx) => (
          <div
            key={`${log.agent_name}-${idx}`}
            className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-xs"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 font-semibold text-slate-800">
                <span className="flex h-5 w-5 items-center justify-center rounded-full bg-civic-navy text-[10px] font-bold text-white">
                  {log.step_order || idx + 1}
                </span>
                {log.agent_name}
                {log.status === 'success' ? (
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                ) : (
                  <AlertCircle className="h-3.5 w-3.5 text-amber-600" />
                )}
              </div>
              <span className="text-[11px] text-slate-500">{log.latency_ms} ms</span>
            </div>

            {log.explanation && (
              <p className="mt-1.5 leading-relaxed text-slate-600">{log.explanation}</p>
            )}

            <div className="mt-2 flex flex-wrap gap-1.5">
              {(log.tool_calls || []).map((t, i) => (
                <span
                  key={i}
                  className="inline-flex items-center gap-1 rounded-md bg-white px-2 py-0.5 text-[11px] font-medium text-slate-600 border border-slate-200"
                >
                  <Wrench className="h-2.5 w-2.5 text-civic-teal" />
                  {t.tool}
                </span>
              ))}
              {(log.rag_sources || []).map((r, i) => (
                <span
                  key={`rag-${i}`}
                  className="inline-flex items-center gap-1 rounded-md bg-teal-50 px-2 py-0.5 text-[11px] font-medium text-teal-800 border border-teal-200"
                >
                  <BookOpen className="h-2.5 w-2.5" />
                  RAG: {r.title}
                  {r.is_outdated && <span className="text-amber-700 font-bold">(Verify date)</span>}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
