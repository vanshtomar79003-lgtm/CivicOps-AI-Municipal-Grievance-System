import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Bell,
  Bot,
  Building2,
  ClipboardList,
  Database,
  FilePlus2,
  Info,
  LayoutDashboard,
  LogOut,
  Menu,
  Search,
  ShieldCheck,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../api/client';

export default function Layout({ children }) {
  const { user, logout, isStaff, health, notifications, loadNotifications } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const markRead = async (id) => {
    try {
      await apiFetch(`/api/auth/notifications/${id}/read`, { method: 'POST' });
      await loadNotifications();
    } catch {
      // ignore
    }
  };

  const markAllRead = async () => {
    try {
      await apiFetch('/api/auth/notifications/read-all', { method: 'POST' });
      await loadNotifications();
    } catch {
      // ignore
    }
  };

  const navClass = ({ isActive }) =>
    `inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
      isActive
        ? 'bg-white/15 text-white'
        : 'text-slate-200 hover:bg-white/10 hover:text-white'
    }`;

  return (
    <div className="flex min-h-screen flex-col">
      {/* Unofficial Demo Prototype Notice */}
      <div className="bg-amber-50 border-b border-amber-200 px-4 py-1.5 text-center text-xs text-amber-900">
        <span className="inline-flex flex-wrap items-center justify-center gap-x-2 gap-y-0.5">
          <Info className="h-3.5 w-3.5 shrink-0" />
          <span>
            <strong>Unofficial Demo Prototype:</strong> Not affiliated with or approved by any government authority.
            Sample data is clearly marked as demo.
          </span>
          {health?.database?.is_fallback && (
            <span className="inline-flex items-center gap-1 rounded bg-amber-200/70 px-1.5 py-0.5 font-semibold">
              <Database className="h-3 w-3" /> SQLite Fallback (PostgreSQL Ready)
            </span>
          )}
          {health?.ai && health.ai.mode !== 'gemini' && (
            <span className="inline-flex items-center gap-1 rounded bg-slate-200/80 px-1.5 py-0.5 font-semibold text-slate-700">
              <Bot className="h-3 w-3" /> Simulated AI Mode
            </span>
          )}
        </span>
      </div>

      {/* Main Header */}
      <header className="sticky top-0 z-40 bg-civic-navy text-white shadow-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-civic-teal text-white shadow-sm">
              <Building2 className="h-5 w-5" />
            </div>
            <div className="leading-tight">
              <div className="text-base font-extrabold tracking-tight">CivicOps AI</div>
              <div className="text-[10px] font-medium text-teal-300 uppercase tracking-wider">
                Municipal Grievance Ops
              </div>
            </div>
          </Link>

          {/* Desktop Nav */}
          <nav className="hidden items-center gap-1 lg:flex">
            <NavLink to="/submit" className={navClass}>
              <FilePlus2 className="h-4 w-4" /> Submit
            </NavLink>
            <NavLink to="/chatbot" className={navClass}>
              <Bot className="h-4 w-4" /> AI Assistant
            </NavLink>
            <NavLink to="/track" className={navClass}>
              <Search className="h-4 w-4" /> Track
            </NavLink>
            {user && (
              <NavLink to="/dashboard" className={navClass}>
                <ClipboardList className="h-4 w-4" /> My Complaints
              </NavLink>
            )}
            {isStaff && (
              <>
                <NavLink to="/admin" className={navClass}>
                  <LayoutDashboard className="h-4 w-4" /> Admin Ops
                </NavLink>
                <NavLink to="/analytics" className={navClass}>
                  <BarChart3 className="h-4 w-4" /> Analytics
                </NavLink>
              </>
            )}
          </nav>

          {/* Auth + Notifications */}
          <div className="flex items-center gap-2">
            {user && (
              <div className="relative">
                <button
                  onClick={() => setNotifOpen((v) => !v)}
                  className="relative rounded-lg p-2 text-slate-200 transition hover:bg-white/10 hover:text-white"
                  aria-label="Notifications"
                >
                  <Bell className="h-5 w-5" />
                  {notifications.unread_count > 0 && (
                    <span className="absolute right-1 top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-civic-crimson px-1 text-[10px] font-bold text-white">
                      {notifications.unread_count}
                    </span>
                  )}
                </button>
                {notifOpen && (
                  <div className="absolute right-0 mt-2 w-80 overflow-hidden rounded-2xl border border-slate-200 bg-white text-slate-800 shadow-xl z-50">
                    <div className="flex items-center justify-between border-b border-slate-100 px-4 py-2.5">
                      <span className="text-sm font-bold text-civic-navy">Notifications</span>
                      {notifications.unread_count > 0 && (
                        <button onClick={markAllRead} className="text-xs font-semibold text-civic-teal hover:underline">
                          Mark all read
                        </button>
                      )}
                    </div>
                    <div className="max-h-80 divide-y divide-slate-100 overflow-y-auto">
                      {notifications.items.length === 0 ? (
                        <p className="px-4 py-6 text-center text-xs text-slate-500">No notifications yet.</p>
                      ) : (
                        notifications.items.map((n) => (
                          <button
                            key={n.id}
                            onClick={() => markRead(n.id)}
                            className={`w-full px-4 py-3 text-left transition hover:bg-slate-50 ${
                              n.is_read ? 'opacity-70' : 'bg-teal-50/40'
                            }`}
                          >
                            <div className="text-xs font-bold text-slate-800">{n.title}</div>
                            <div className="mt-0.5 text-xs text-slate-600">{n.message}</div>
                          </button>
                        ))
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}

            {user ? (
              <div className="hidden items-center gap-2 sm:flex">
                <div className="text-right leading-tight">
                  <div className="text-xs font-semibold">{user.full_name}</div>
                  <div className="inline-flex items-center gap-1 text-[10px] uppercase tracking-wider text-teal-300">
                    <ShieldCheck className="h-3 w-3" /> {user.role}
                  </div>
                </div>
                <button
                  onClick={handleLogout}
                  className="inline-flex items-center gap-1 rounded-lg bg-white/10 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-white/20"
                >
                  <LogOut className="h-3.5 w-3.5" /> Logout
                </button>
              </div>
            ) : (
              <div className="hidden items-center gap-2 sm:flex">
                <Link to="/login" className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-200 hover:bg-white/10 hover:text-white">
                  Sign In
                </Link>
                <Link to="/register" className="rounded-lg bg-civic-teal px-3.5 py-1.5 text-sm font-semibold text-white shadow-sm hover:bg-teal-600">
                  Register
                </Link>
              </div>
            )}

            <button
              onClick={() => setMobileOpen((v) => !v)}
              className="rounded-lg p-2 text-slate-200 hover:bg-white/10 lg:hidden"
              aria-label="Toggle Menu"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Menu */}
        {mobileOpen && (
          <div className="border-t border-white/10 bg-civic-navy px-4 py-3 lg:hidden">
            <div className="flex flex-col gap-1">
              <NavLink to="/submit" onClick={() => setMobileOpen(false)} className={navClass}>Submit Complaint</NavLink>
              <NavLink to="/chatbot" onClick={() => setMobileOpen(false)} className={navClass}>AI Assistant (EN / HI)</NavLink>
              <NavLink to="/track" onClick={() => setMobileOpen(false)} className={navClass}>Track Complaint</NavLink>
              {user && <NavLink to="/dashboard" onClick={() => setMobileOpen(false)} className={navClass}>My Complaints</NavLink>}
              {isStaff && (
                <>
                  <NavLink to="/admin" onClick={() => setMobileOpen(false)} className={navClass}>Admin Ops Dashboard</NavLink>
                  <NavLink to="/analytics" onClick={() => setMobileOpen(false)} className={navClass}>Analytics & Reports</NavLink>
                </>
              )}
              {!user ? (
                <div className="mt-2 flex gap-2 border-t border-white/10 pt-2">
                  <Link to="/login" onClick={() => setMobileOpen(false)} className="btn-secondary flex-1 text-center">Sign In</Link>
                  <Link to="/register" onClick={() => setMobileOpen(false)} className="btn-teal flex-1 text-center">Register</Link>
                </div>
              ) : (
                <button onClick={() => { setMobileOpen(false); handleLogout(); }} className="mt-2 flex items-center gap-2 rounded-lg bg-white/10 px-3 py-2 text-sm text-white">
                  <LogOut className="h-4 w-4" /> Logout ({user.email})
                </button>
              )}
            </div>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="flex-1">{children}</main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-6 text-xs text-slate-500">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-3 px-4 sm:flex-row sm:px-6">
          <div>
            <span className="font-bold text-civic-navy">CivicOps AI</span> — Project 19: AI-Based Municipal Civic Grievance Operations System.
          </div>
          <div className="text-center sm:text-right">
            Demo prototype only • Never share Aadhaar, PAN, OTP, passwords, or bank details • Built with FastAPI, LangGraph, Gemini & React.
          </div>
        </div>
      </footer>
    </div>
  );
}
