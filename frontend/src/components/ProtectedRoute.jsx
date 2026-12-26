import React from 'react';
import { Link, Navigate } from 'react-router-dom';
import { Lock, ShieldAlert } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function ProtectedRoute({ children, roles = null }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-civic-teal border-t-transparent" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (roles && !roles.includes(user.role)) {
    return (
      <div className="mx-auto max-w-lg py-16 px-4 text-center">
        <div className="card p-8">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-red-100 text-red-600">
            <ShieldAlert className="h-7 w-7" />
          </div>
          <h1 className="text-2xl font-bold text-civic-navy">Access Restricted</h1>
          <p className="mt-2 text-sm text-slate-600">
            This operations dashboard requires <strong>{roles.join(' or ')}</strong> permissions.
            Your current account role is <strong className="capitalize">{user.role}</strong>.
          </p>
          <div className="mt-6 flex justify-center gap-3">
            <Link to="/dashboard" className="btn-primary">
              <Lock className="h-4 w-4" /> Go to Citizen Dashboard
            </Link>
            <Link to="/login" className="btn-secondary">Switch Account</Link>
          </div>
        </div>
      </div>
    );
  }

  return children;
}
