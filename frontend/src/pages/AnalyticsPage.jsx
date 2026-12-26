import React, { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Download, Star } from 'lucide-react';
import { apiFetch } from '../api/client';

const COLORS = ['#0F2942', '#0D9488', '#D97706', '#DC2626', '#1D4E89', '#7C3AED', '#64748B'];

export default function AnalyticsPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    apiFetch('/api/analytics/summary')
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  const downloadCsv = async () => {
    try {
      const blob = await apiFetch('/api/analytics/export-csv');
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'civicops_complaints_report.csv';
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message);
    }
  };

  if (error) {
    return <div className="mx-auto max-w-4xl px-4 py-12 text-center text-sm text-red-600">{error}</div>;
  }
  if (!data) {
    return <div className="mx-auto max-w-4xl px-4 py-12 text-center text-sm text-slate-500">Loading analytics...</div>;
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-extrabold text-civic-navy">Analytics & Operational Reports</h1>
          <p className="text-sm text-slate-600">
            Includes {data.kpis.demo_data_count} clearly labeled demo record(s) alongside live submissions.
          </p>
        </div>
        <button onClick={downloadCsv} className="btn-teal">
          <Download className="h-4 w-4" /> Export CSV Report
        </button>
      </div>

      {/* KPIs */}
      <div className="mt-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="card p-5">
          <div className="text-3xl font-extrabold text-civic-navy">{data.kpis.resolution_rate}%</div>
          <div className="mt-1 text-xs text-slate-500">Verified Resolution Rate</div>
        </div>
        <div className="card p-5">
          <div className="text-3xl font-extrabold text-amber-700">{data.kpis.overdue}</div>
          <div className="mt-1 text-xs text-slate-500">SLA Breached Complaints</div>
        </div>
        <div className="card p-5">
          <div className="text-3xl font-extrabold text-purple-700">{data.kpis.duplicates}</div>
          <div className="mt-1 text-xs text-slate-500">Flagged Duplicates</div>
        </div>
        <div className="card p-5">
          <div className="flex items-center gap-1.5 text-3xl font-extrabold text-emerald-700">
            <Star className="h-6 w-6 fill-amber-400 text-amber-500" /> {data.kpis.avg_rating || '—'}
          </div>
          <div className="mt-1 text-xs text-slate-500">Citizen Rating ({data.kpis.feedback_count} reviews)</div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <div className="card p-5">
          <h3 className="mb-4 text-sm font-bold text-civic-navy">Complaints by Category</h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.by_category}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="value" fill="#0D9488" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="mb-4 text-sm font-bold text-civic-navy">Status Distribution</h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={data.by_status} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={92} label>
                  {data.by_status.map((_, idx) => (
                    <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="mb-4 text-sm font-bold text-civic-navy">7-Day Submission vs Resolution Trend</h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Area type="monotone" dataKey="submitted" stroke="#0F2942" fill="#0F2942" fillOpacity={0.18} />
                <Area type="monotone" dataKey="resolved" stroke="#0D9488" fill="#0D9488" fillOpacity={0.25} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="mb-4 text-sm font-bold text-civic-navy">Workload by Department</h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.by_department} layout="vertical" margin={{ left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="name" width={140} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0F2942" radius={[0, 8, 8, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
