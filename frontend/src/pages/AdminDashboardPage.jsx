import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  Building2,
  CheckCircle2,
  CopyCheck,
  Cpu,
  Eye,
  Plus,
  RefreshCw,
  Search,
  ShieldAlert,
  Users,
} from 'lucide-react';
import { apiFetch } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { AiModeBadge, OverdueBadge, PriorityBadge, StatusBadge } from '../components/StatusBadge';

export default function AdminDashboardPage() {
  const { isAdmin } = useAuth();
  const [tab, setTab] = useState('complaints');
  const [overview, setOverview] = useState(null);
  const [complaints, setComplaints] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [officers, setOfficers] = useState([]);
  const [duplicates, setDuplicates] = useState([]);
  const [agentLogs, setAgentLogs] = useState([]);

  // Filters
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [priorityFilter, setPriorityFilter] = useState('all');
  const [onlyOverdue, setOnlyOverdue] = useState(false);

  // Modal state for assigning / updating status
  const [selected, setSelected] = useState(null);
  const [assignDept, setAssignDept] = useState('');
  const [assignOff, setAssignOff] = useState('');
  const [newStatus, setNewStatus] = useState('in_progress');
  const [remarks, setRemarks] = useState('');
  const [confirmResolve, setConfirmResolve] = useState(false);
  const [actionMsg, setActionMsg] = useState('');
  const [actionErr, setActionErr] = useState('');

  // Create department / officer forms
  const [deptForm, setDeptForm] = useState({ name: '', code: '', description: '', default_sla_hours: 48, categories_handled: 'other' });
  const [offForm, setOffForm] = useState({ full_name: '', email: '', password: '', department_id: '', badge_number: '', designation: '', assigned_ward: '' });

  const loadAll = async () => {
    try {
      const qs = new URLSearchParams();
      if (search.trim()) qs.set('search', search.trim());
      if (statusFilter !== 'all') qs.set('status', statusFilter);
      if (priorityFilter !== 'all') qs.set('priority', priorityFilter);
      if (onlyOverdue) qs.set('only_overdue', 'true');

      const [ov, comps, depts, offs, dups, logs] = await Promise.all([
        apiFetch('/api/admin/overview'),
        apiFetch(`/api/admin/complaints?${qs.toString()}`),
        apiFetch('/api/admin/departments'),
        apiFetch('/api/admin/officers'),
        apiFetch('/api/admin/duplicates'),
        apiFetch('/api/admin/agent-logs'),
      ]);
      setOverview(ov);
      setComplaints(comps.items || []);
      setDepartments(depts || []);
      setOfficers(offs || []);
      setDuplicates(dups.items || []);
      setAgentLogs(logs.items || []);
    } catch (err) {
      setActionErr(err.message);
    }
  };

  useEffect(() => {
    loadAll();
  }, [statusFilter, priorityFilter, onlyOverdue]);

  const openManage = (c) => {
    setSelected(c);
    setAssignDept(c.department_id || '');
    setAssignOff(c.assigned_officer_id || '');
    setNewStatus(c.status === 'resolved' ? 'resolved' : 'in_progress');
    setRemarks('');
    setConfirmResolve(false);
    setActionErr('');
    setActionMsg('');
  };

  const handleAssign = async () => {
    setActionErr('');
    try {
      await apiFetch(`/api/admin/complaints/${selected.id}/assign`, {
        method: 'POST',
        body: { department_id: Number(assignDept), officer_id: assignOff ? Number(assignOff) : null, notes: remarks },
      });
      setActionMsg('Assignment updated successfully.');
      setSelected(null);
      await loadAll();
    } catch (err) {
      setActionErr(err.message);
    }
  };

  const handleStatusUpdate = async () => {
    setActionErr('');
    try {
      await apiFetch(`/api/admin/complaints/${selected.id}/status`, {
        method: 'POST',
        body: { new_status: newStatus, remarks, confirm_resolution: confirmResolve },
      });
      setActionMsg('Status updated successfully.');
      setSelected(null);
      await loadAll();
    } catch (err) {
      setActionErr(err.message);
    }
  };

  const handleApproval = async (complaintId, decision) => {
    setActionErr('');
    try {
      await apiFetch(`/api/admin/complaints/${complaintId}/approval`, {
        method: 'POST',
        body: { decision, remarks: `Reviewed via Admin Ops queue (${decision}).` },
      });
      setActionMsg(`Human approval ${decision}.`);
      await loadAll();
    } catch (err) {
      setActionErr(err.message);
    }
  };

  const handleDupReview = async (dupId, decision) => {
    setActionErr('');
    try {
      await apiFetch(`/api/admin/duplicates/${dupId}/review`, {
        method: 'POST',
        body: { decision, remarks: `Duplicate review decision: ${decision}.` },
      });
      setActionMsg(`Duplicate marked as ${decision}.`);
      await loadAll();
    } catch (err) {
      setActionErr(err.message);
    }
  };

  const handleCreateDept = async (e) => {
    e.preventDefault();
    setActionErr('');
    try {
      await apiFetch('/api/admin/departments', {
        method: 'POST',
        body: {
          ...deptForm,
          default_sla_hours: Number(deptForm.default_sla_hours),
          categories_handled: deptForm.categories_handled.split(',').map((s) => s.trim()).filter(Boolean),
        },
      });
      setDeptForm({ name: '', code: '', description: '', default_sla_hours: 48, categories_handled: 'other' });
      setActionMsg('Department created.');
      await loadAll();
    } catch (err) {
      setActionErr(err.message);
    }
  };

  const handleCreateOfficer = async (e) => {
    e.preventDefault();
    setActionErr('');
    try {
      await apiFetch('/api/admin/officers', {
        method: 'POST',
        body: { ...offForm, department_id: Number(offForm.department_id) },
      });
      setOffForm({ full_name: '', email: '', password: '', department_id: '', badge_number: '', designation: '', assigned_ward: '' });
      setActionMsg('Officer added.');
      await loadAll();
    } catch (err) {
      setActionErr(err.message);
    }
  };

  const pendingApprovalsList = complaints.filter((c) => c.human_approval_required && c.human_approval_status === 'pending');

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-extrabold text-civic-navy">Municipal Operations Dashboard</h1>
          <p className="text-sm text-slate-600">Triage complaints, review duplicates, approve critical escalations, and manage departments & officers.</p>
        </div>
        <div className="flex gap-2">
          <Link to="/analytics" className="btn-secondary">View Analytics</Link>
          <button onClick={loadAll} className="btn-primary">
            <RefreshCw className="h-4 w-4" /> Refresh
          </button>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="mt-6 grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">
        {[
          { label: 'Total', value: overview?.total_complaints ?? '—', cls: 'text-civic-navy' },
          { label: 'Open', value: overview?.open_complaints ?? '—', cls: 'text-blue-700' },
          { label: 'Resolved', value: overview?.resolved_complaints ?? '—', cls: 'text-emerald-700' },
          { label: 'Escalated', value: overview?.escalated_complaints ?? '—', cls: 'text-red-700' },
          { label: 'SLA Breached', value: overview?.overdue_count ?? '—', cls: 'text-amber-700' },
          { label: 'Human Review', value: (overview?.pending_approvals ?? 0) + (overview?.pending_duplicates ?? 0), cls: 'text-purple-700' },
        ].map((k) => (
          <div key={k.label} className="card p-4">
            <div className={`text-2xl font-extrabold ${k.cls}`}>{k.value}</div>
            <div className="mt-0.5 text-[11px] font-semibold uppercase tracking-wide text-slate-500">{k.label}</div>
          </div>
        ))}
      </div>

      {actionMsg && (
        <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-800">
          {actionMsg}
        </div>
      )}
      {actionErr && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-xs font-semibold text-red-700">
          {actionErr}
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="mt-6 flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[
          { id: 'complaints', label: 'All Complaints', icon: Search },
          { id: 'approvals', label: `Human Approvals (${pendingApprovalsList.length})`, icon: ShieldAlert },
          { id: 'duplicates', label: `Duplicates (${duplicates.filter((d) => d.review_status === 'pending').length})`, icon: CopyCheck },
          { id: 'departments', label: 'Departments & Officers', icon: Building2 },
          { id: 'logs', label: 'AI Agent Logs', icon: Cpu },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold transition ${
              tab === t.id ? 'bg-civic-navy text-white' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
            }`}
          >
            <t.icon className="h-3.5 w-3.5" /> {t.label}
          </button>
        ))}
      </div>

      {/* TAB 1: All Complaints */}
      {tab === 'complaints' && (
        <div className="mt-5 space-y-4">
          <div className="card flex flex-wrap items-center gap-3 p-4">
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && loadAll()}
              placeholder="Search ID, title, ward, location..."
              className="input-field max-w-xs"
            />
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="input-field max-w-[160px]">
              <option value="all">All Statuses</option>
              {['submitted', 'under_review', 'assigned', 'in_progress', 'pending_info', 'escalated', 'resolved', 'duplicate'].map((s) => (
                <option key={s} value={s}>{s.replace('_', ' ')}</option>
              ))}
            </select>
            <select value={priorityFilter} onChange={(e) => setPriorityFilter(e.target.value)} className="input-field max-w-[140px]">
              <option value="all">All Priorities</option>
              {['low', 'medium', 'high', 'critical'].map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
            <label className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-700">
              <input type="checkbox" checked={onlyOverdue} onChange={(e) => setOnlyOverdue(e.target.checked)} className="rounded" />
              SLA Breached Only
            </label>
            <button onClick={loadAll} className="btn-teal py-2 text-xs">Apply Search</button>
          </div>

          <div className="card overflow-x-auto">
            <table className="w-full min-w-[900px] text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-bold uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">ID & Title</th>
                  <th className="px-4 py-3">Category / Dept</th>
                  <th className="px-4 py-3">Priority / SLA</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Officer</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {complaints.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 max-w-[280px]">
                      <div className="flex items-center gap-1.5">
                        <span className="font-mono font-bold text-civic-teal">{c.complaint_code}</span>
                        {c.is_demo_data && <span className="rounded bg-amber-100 px-1 text-[9px] font-bold text-amber-800">DEMO</span>}
                      </div>
                      <div className="font-semibold text-slate-800 truncate">{c.title}</div>
                      <div className="text-[11px] text-slate-500 truncate">{c.location_text}</div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-semibold capitalize text-slate-800">{c.category.replace('_', ' ')}</div>
                      <div className="text-slate-500">{c.department_name || 'Unassigned'}</div>
                    </td>
                    <td className="px-4 py-3 space-y-1">
                      <PriorityBadge priority={c.priority} />
                      <div className="text-[11px] text-slate-500">{c.sla_hours}h SLA</div>
                      {c.is_overdue && <OverdueBadge />}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={c.status} />
                      {c.human_approval_required && c.human_approval_status === 'pending' && (
                        <div className="mt-1 text-[10px] font-bold text-amber-700">Approval Pending</div>
                      )}
                    </td>
                    <td className="px-4 py-3 text-slate-600">{c.assigned_officer_name || '—'}</td>
                    <td className="px-4 py-3 text-right space-x-1.5 whitespace-nowrap">
                      <Link to={`/track/${c.complaint_code}`} className="inline-flex items-center rounded-lg border border-slate-200 px-2.5 py-1.5 text-[11px] font-semibold text-slate-700 hover:bg-slate-100">
                        <Eye className="h-3.5 w-3.5" />
                      </Link>
                      <button onClick={() => openManage(c)} className="rounded-lg bg-civic-navy px-2.5 py-1.5 text-[11px] font-semibold text-white hover:bg-civic-blue">
                        Manage
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 2: Human Approvals */}
      {tab === 'approvals' && (
        <div className="mt-5 space-y-3">
          {pendingApprovalsList.length === 0 ? (
            <div className="card p-10 text-center text-sm text-slate-500">No items currently waiting for human approval.</div>
          ) : (
            pendingApprovalsList.map((c) => (
              <div key={c.id} className="card p-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-bold text-civic-teal">{c.complaint_code}</span>
                    <PriorityBadge priority={c.priority} />
                    <StatusBadge status={c.status} />
                  </div>
                  <h3 className="text-sm font-bold text-civic-navy">{c.title}</h3>
                  <p className="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-2.5 py-1.5 inline-block">
                    <AlertTriangle className="inline h-3.5 w-3.5 mr-1" /> {c.human_approval_reason}
                  </p>
                </div>
                <div className="flex shrink-0 gap-2">
                  {isAdmin ? (
                    <>
                      <button onClick={() => handleApproval(c.id, 'approved')} className="btn-teal py-2 text-xs">
                        <CheckCircle2 className="h-3.5 w-3.5" /> Approve AI Triage
                      </button>
                      <button onClick={() => openManage(c)} className="btn-secondary py-2 text-xs">Override / Reassign</button>
                    </>
                  ) : (
                    <span className="text-xs text-slate-500 italic">Admin role required</span>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* TAB 3: Duplicates */}
      {tab === 'duplicates' && (
        <div className="mt-5 space-y-3">
          {duplicates.length === 0 ? (
            <div className="card p-10 text-center text-sm text-slate-500">No duplicate complaints detected yet.</div>
          ) : (
            duplicates.map((d) => (
              <div key={d.id} className="card p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="rounded-full bg-purple-100 px-2.5 py-0.5 text-xs font-bold text-purple-900">
                      {Math.round(d.similarity_score * 100)}% Similarity
                    </span>
                    <span className="text-xs font-semibold uppercase text-slate-500">Status: {d.review_status}</span>
                  </div>
                  {d.review_status === 'pending' && isAdmin && (
                    <div className="flex gap-2">
                      <button onClick={() => handleDupReview(d.id, 'confirmed')} className="rounded-lg bg-purple-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-purple-800">
                        Confirm Duplicate
                      </button>
                      <button onClick={() => handleDupReview(d.id, 'rejected')} className="btn-secondary py-1.5 text-xs">
                        Not a Duplicate
                      </button>
                    </div>
                  )}
                </div>
                <p className="mt-2 text-xs text-slate-600">{d.reason}</p>
                <div className="mt-3 grid gap-3 sm:grid-cols-2 text-xs">
                  <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                    <div className="text-[10px] font-bold uppercase text-slate-500">New Flagged Complaint</div>
                    <div className="font-mono font-bold text-civic-teal">{d.complaint.code}</div>
                    <div className="font-semibold text-slate-800">{d.complaint.title}</div>
                    <div className="text-slate-500">{d.complaint.location}</div>
                  </div>
                  <div className="rounded-xl bg-teal-50/50 border border-teal-200 p-3">
                    <div className="text-[10px] font-bold uppercase text-teal-700">Original Open Complaint</div>
                    <div className="font-mono font-bold text-civic-navy">{d.original.code}</div>
                    <div className="font-semibold text-slate-800">{d.original.title}</div>
                    <div className="text-slate-500">{d.original.location}</div>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* TAB 4: Departments & Officers */}
      {tab === 'departments' && (
        <div className="mt-5 grid gap-6 lg:grid-cols-2">
          <div className="space-y-4">
            <h3 className="text-base font-bold text-civic-navy flex items-center gap-2"><Building2 className="h-4 w-4 text-civic-teal" /> Municipal Departments</h3>
            <div className="space-y-2.5">
              {departments.map((d) => (
                <div key={d.id} className="card p-4 flex items-start justify-between gap-3">
                  <div>
                    <div className="text-sm font-bold text-civic-navy">{d.name} <span className="font-mono text-xs text-slate-400">({d.code})</span></div>
                    <p className="mt-0.5 text-xs text-slate-600">{d.description}</p>
                    <div className="mt-1.5 text-[11px] text-slate-500">Default SLA: <strong>{d.default_sla_hours}h</strong> • Officers: <strong>{d.officer_count}</strong> • Complaints: <strong>{d.complaint_count}</strong></div>
                  </div>
                </div>
              ))}
            </div>
            {isAdmin && (
              <form onSubmit={handleCreateDept} className="card p-4 space-y-2.5">
                <div className="text-xs font-bold text-civic-navy flex items-center gap-1"><Plus className="h-3.5 w-3.5" /> Add Department</div>
                <div className="grid grid-cols-2 gap-2">
                  <input required placeholder="Name" value={deptForm.name} onChange={(e) => setDeptForm((p) => ({ ...p, name: e.target.value }))} className="input-field py-2 text-xs" />
                  <input required placeholder="Code (e.g., PARKS)" value={deptForm.code} onChange={(e) => setDeptForm((p) => ({ ...p, code: e.target.value }))} className="input-field py-2 text-xs uppercase" />
                </div>
                <input required placeholder="Description" value={deptForm.description} onChange={(e) => setDeptForm((p) => ({ ...p, description: e.target.value }))} className="input-field py-2 text-xs" />
                <div className="grid grid-cols-2 gap-2">
                  <input type="number" placeholder="SLA Hours" value={deptForm.default_sla_hours} onChange={(e) => setDeptForm((p) => ({ ...p, default_sla_hours: e.target.value }))} className="input-field py-2 text-xs" />
                  <input placeholder="Categories (comma-sep)" value={deptForm.categories_handled} onChange={(e) => setDeptForm((p) => ({ ...p, categories_handled: e.target.value }))} className="input-field py-2 text-xs" />
                </div>
                <button type="submit" className="btn-teal py-2 text-xs w-full">Create Department</button>
              </form>
            )}
          </div>

          <div className="space-y-4">
            <h3 className="text-base font-bold text-civic-navy flex items-center gap-2"><Users className="h-4 w-4 text-civic-teal" /> Field Officers</h3>
            <div className="space-y-2.5">
              {officers.map((o) => (
                <div key={o.id} className="card p-4 flex items-center justify-between text-xs">
                  <div>
                    <div className="font-bold text-civic-navy">{o.full_name}</div>
                    <div className="text-slate-600">{o.designation} • {o.department_name}</div>
                    <div className="text-slate-400">{o.badge_number} • {o.assigned_ward || 'All Wards'}</div>
                  </div>
                  <div className="text-right">
                    <span className="rounded-full bg-blue-50 px-2 py-0.5 font-semibold text-blue-800">Load: {o.active_load}</span>
                  </div>
                </div>
              ))}
            </div>
            {isAdmin && (
              <form onSubmit={handleCreateOfficer} className="card p-4 space-y-2.5">
                <div className="text-xs font-bold text-civic-navy flex items-center gap-1"><Plus className="h-3.5 w-3.5" /> Add Officer</div>
                <div className="grid grid-cols-2 gap-2">
                  <input required placeholder="Full Name" value={offForm.full_name} onChange={(e) => setOffForm((p) => ({ ...p, full_name: e.target.value }))} className="input-field py-2 text-xs" />
                  <input required type="email" placeholder="Email" value={offForm.email} onChange={(e) => setOffForm((p) => ({ ...p, email: e.target.value }))} className="input-field py-2 text-xs" />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <input required type="password" minLength={8} placeholder="Password (8+ chars)" value={offForm.password} onChange={(e) => setOffForm((p) => ({ ...p, password: e.target.value }))} className="input-field py-2 text-xs" />
                  <select required value={offForm.department_id} onChange={(e) => setOffForm((p) => ({ ...p, department_id: e.target.value }))} className="input-field py-2 text-xs">
                    <option value="">Select Department</option>
                    {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                  </select>
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <input required placeholder="Badge #" value={offForm.badge_number} onChange={(e) => setOffForm((p) => ({ ...p, badge_number: e.target.value }))} className="input-field py-2 text-xs" />
                  <input required placeholder="Designation" value={offForm.designation} onChange={(e) => setOffForm((p) => ({ ...p, designation: e.target.value }))} className="input-field py-2 text-xs" />
                  <input placeholder="Ward" value={offForm.assigned_ward} onChange={(e) => setOffForm((p) => ({ ...p, assigned_ward: e.target.value }))} className="input-field py-2 text-xs" />
                </div>
                <button type="submit" className="btn-primary py-2 text-xs w-full">Register Officer</button>
              </form>
            )}
          </div>
        </div>
      )}

      {/* TAB 5: AI Agent Logs */}
      {tab === 'logs' && (
        <div className="mt-5 card overflow-x-auto">
          <table className="w-full min-w-[800px] text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-bold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Complaint</th>
                <th className="px-4 py-3">Agent</th>
                <th className="px-4 py-3">Mode</th>
                <th className="px-4 py-3">Explanation</th>
                <th className="px-4 py-3">Latency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {agentLogs.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2.5 font-mono font-bold text-civic-teal">{l.complaint_code || '—'}</td>
                  <td className="px-4 py-2.5 font-semibold text-slate-800">{l.agent_name}</td>
                  <td className="px-4 py-2.5"><AiModeBadge mode={l.ai_mode} /></td>
                  <td className="px-4 py-2.5 text-slate-600 max-w-md">{l.explanation}</td>
                  <td className="px-4 py-2.5 text-slate-500">{l.latency_ms} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Manage Complaint Modal */}
      {selected && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl space-y-4">
            <div className="flex items-start justify-between">
              <div>
                <div className="font-mono text-xs font-bold text-civic-teal">{selected.complaint_code}</div>
                <h3 className="text-lg font-extrabold text-civic-navy">{selected.title}</h3>
              </div>
              <button onClick={() => setSelected(null)} className="text-xs font-bold text-slate-400 hover:text-slate-700">CLOSE</button>
            </div>

            {actionErr && <div className="rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-xs text-red-700">{actionErr}</div>}

            <div className="rounded-xl bg-slate-50 p-3.5 space-y-2.5">
              <div className="text-xs font-bold text-civic-navy">Assign Department & Officer</div>
              <div className="grid grid-cols-2 gap-2">
                <select value={assignDept} onChange={(e) => setAssignDept(e.target.value)} className="input-field py-2 text-xs">
                  {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                </select>
                <select value={assignOff} onChange={(e) => setAssignOff(e.target.value)} className="input-field py-2 text-xs">
                  <option value="">Auto / None</option>
                  {officers.map((o) => <option key={o.id} value={o.id}>{o.full_name}</option>)}
                </select>
              </div>
              <button onClick={handleAssign} className="btn-primary py-2 text-xs w-full">Save Assignment</button>
            </div>

            <div className="rounded-xl bg-slate-50 p-3.5 space-y-2.5">
              <div className="text-xs font-bold text-civic-navy">Update Status</div>
              <select value={newStatus} onChange={(e) => setNewStatus(e.target.value)} className="input-field py-2 text-xs">
                {['under_review', 'assigned', 'in_progress', 'pending_info', 'escalated', 'resolved', 'rejected'].map((s) => (
                  <option key={s} value={s}>{s.replace('_', ' ')}</option>
                ))}
              </select>
              <textarea
                rows={2}
                value={remarks}
                onChange={(e) => setRemarks(e.target.value)}
                placeholder="Remarks / resolution notes (sent to citizen as notification)..."
                className="input-field text-xs"
              />
              {newStatus === 'resolved' && (
                <label className="flex items-start gap-2 rounded-lg border border-amber-300 bg-amber-50 p-2.5 text-[11px] font-medium text-amber-900">
                  <input type="checkbox" checked={confirmResolve} onChange={(e) => setConfirmResolve(e.target.checked)} className="mt-0.5" />
                  <span>I confirm as an authorized officer/admin that field resolution has been verified before marking this complaint <strong>Resolved</strong>.</span>
                </label>
              )}
              <button onClick={handleStatusUpdate} className="btn-teal py-2 text-xs w-full">Update Complaint Status</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
