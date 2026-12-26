import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Bot, CheckCircle2, Globe, Send, Sparkles, User } from 'lucide-react';
import { apiFetch } from '../api/client';
import { useAuth } from '../context/AuthContext';
import AgentTrace from '../components/AgentTrace';

const SAMPLE_PROMPTS = {
  en: [
    'There is a deep pothole near MG Road Metro Signal causing bikes to skid',
    'Garbage bin is overflowing and smelling bad',
    'Exposed live wire sparking from electric pole near City Hospital',
  ],
  hi: [
    'मेरे इलाके में कचरा बहुत जमा है और बदबू आ रही है',
    'नेहरू नगर रोड पर बड़ा गड्ढा है, वार्ड 5 में दुर्घटना हो रही है',
    'मुख्य बाजार के पास नाली बंद होने से जलभराव हो गया है',
  ],
};

export default function ChatbotPage() {
  const { user } = useAuth();
  const [language, setLanguage] = useState(user?.preferred_language === 'hi' ? 'hi' : 'en');
  const [sessionId, setSessionId] = useState(null);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text:
        'Hello! नमस्ते! I am the CivicOps AI Assistant. Describe any municipal issue in English or Hindi (potholes, garbage, streetlights, drainage, water supply, illegal dumping). I will understand it, check for duplicates, ask if details are missing, and help you submit it.',
    },
  ]);
  const [draft, setDraft] = useState(null);
  const [latestLogs, setLatestLogs] = useState([]);
  const [submittedCode, setSubmittedCode] = useState(null);

  const sendMessage = async (textToSend, confirmSubmit = false) => {
    const trimmed = (textToSend || '').trim();
    if (!trimmed && !confirmSubmit) return;
    setSending(true);
    setInput('');

    const optimisticText = confirmSubmit
      ? language === 'hi' ? 'हाँ, शिकायत दर्ज करें' : 'Yes, confirm and submit'
      : trimmed;
    setMessages((prev) => [...prev, { role: 'user', text: optimisticText }]);

    try {
      const res = await apiFetch('/api/chat/message', {
        method: 'POST',
        body: {
          session_id: sessionId,
          message: optimisticText,
          language,
          confirm_submit: confirmSubmit,
        },
      });
      setSessionId(res.session_id);
      setDraft(res.draft || null);
      if (res.agent_logs) setLatestLogs(res.agent_logs);
      if (res.submitted_complaint?.complaint_code) {
        setSubmittedCode(res.submitted_complaint.complaint_code);
      }
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.reply,
          requires_login: res.requires_login,
          ai_mode: res.ai_mode,
          submitted_code: res.submitted_complaint?.complaint_code,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: `Sorry, something went wrong: ${err.message}` },
      ]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="mb-5 flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-extrabold text-civic-navy">
            <Bot className="h-6 w-6 text-civic-teal" /> Bilingual AI Complaint Assistant
          </h1>
          <p className="text-sm text-slate-600">Submit grievances conversationally in English or Hindi with session memory and live agent reasoning.</p>
        </div>
        <div className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-white p-1">
          <Globe className="ml-2 h-4 w-4 text-slate-400" />
          <button
            onClick={() => setLanguage('en')}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${language === 'en' ? 'bg-civic-navy text-white' : 'text-slate-600 hover:bg-slate-100'}`}
          >
            English
          </button>
          <button
            onClick={() => setLanguage('hi')}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${language === 'hi' ? 'bg-civic-navy text-white' : 'text-slate-600 hover:bg-slate-100'}`}
          >
            हिन्दी (Hindi)
          </button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Chat Column */}
        <div className="card flex h-[600px] flex-col overflow-hidden lg:col-span-2">
          <div className="flex-1 space-y-4 overflow-y-auto p-5 bg-slate-50/50">
            {messages.map((m, idx) => (
              <div key={idx} className={`flex gap-2.5 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                {m.role === 'assistant' && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-civic-navy text-white">
                    <Bot className="h-4 w-4" />
                  </div>
                )}
                <div
                  className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-line shadow-sm ${
                    m.role === 'user'
                      ? 'bg-civic-teal text-white'
                      : 'bg-white border border-slate-200 text-slate-800'
                  }`}
                >
                  {m.text}
                  {m.requires_login && (
                    <div className="mt-2">
                      <Link to="/login" className="inline-flex items-center rounded-lg bg-civic-navy px-3 py-1.5 text-xs font-semibold text-white">
                        Sign In to Submit
                      </Link>
                    </div>
                  )}
                  {m.submitted_code && (
                    <div className="mt-3">
                      <Link to={`/track/${m.submitted_code}`} className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white">
                        <CheckCircle2 className="h-3.5 w-3.5" /> Track {m.submitted_code}
                      </Link>
                    </div>
                  )}
                </div>
                {m.role === 'user' && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-200 text-slate-700">
                    <User className="h-4 w-4" />
                  </div>
                )}
              </div>
            ))}
            {sending && (
              <div className="flex items-center gap-2 text-xs text-slate-500">
                <Sparkles className="h-4 w-4 animate-pulse text-civic-teal" /> Running 6 LangGraph agents...
              </div>
            )}
          </div>

          {/* Ready Draft Confirmation Bar */}
          {draft?.ready_to_submit && !submittedCode && (
            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-teal-200 bg-teal-50 px-4 py-2.5">
              <div className="text-xs text-teal-900">
                <strong>Ready to file:</strong> {draft.department_name} • {draft.priority?.toUpperCase()} ({draft.sla_hours}h SLA)
              </div>
              <button
                onClick={() => sendMessage('', true)}
                disabled={sending}
                className="btn-teal py-1.5 text-xs"
              >
                <CheckCircle2 className="h-3.5 w-3.5" /> {language === 'hi' ? 'पुष्टि करें और दर्ज करें' : 'Confirm & Submit'}
              </button>
            </div>
          )}

          {/* Quick Sample Prompts */}
          <div className="flex flex-wrap gap-1.5 border-t border-slate-200 bg-white px-4 py-2">
            {SAMPLE_PROMPTS[language].map((p, i) => (
              <button
                key={i}
                type="button"
                onClick={() => sendMessage(p)}
                disabled={sending}
                className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] text-slate-600 transition hover:border-civic-teal hover:bg-teal-50"
              >
                {p.slice(0, 44)}...
              </button>
            ))}
          </div>

          {/* Input Bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage(input);
            }}
            className="flex gap-2 border-t border-slate-200 bg-white p-3"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                language === 'hi'
                  ? 'अपनी शिकायत हिन्दी या इंग्लिश में लिखें...'
                  : 'Describe the civic issue and location...'
              }
              className="input-field"
              disabled={sending}
            />
            <button type="submit" disabled={sending || !input.trim()} className="btn-primary shrink-0 px-4">
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>

        {/* Live Agent Reasoning Panel */}
        <div className="card h-[600px] overflow-y-auto p-5">
          {latestLogs.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center text-center text-xs text-slate-500">
              <Sparkles className="mb-3 h-8 w-8 text-civic-teal/60" />
              <p className="font-semibold text-civic-navy">Live LangGraph Pipeline</p>
              <p className="mt-1">Send a message in English or Hindi to watch all 6 AI agents parse, classify, route, deduplicate, and calculate SLA.</p>
            </div>
          ) : (
            <AgentTrace logs={latestLogs} />
          )}
        </div>
      </div>
    </div>
  );
}
