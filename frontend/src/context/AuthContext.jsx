import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { apiFetch, getStoredToken, setStoredToken } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [health, setHealth] = useState(null);
  const [notifications, setNotifications] = useState({ unread_count: 0, items: [] });

  const loadHealth = useCallback(async () => {
    try {
      const data = await apiFetch('/api/health');
      setHealth(data);
    } catch {
      setHealth(null);
    }
  }, []);

  const loadNotifications = useCallback(async () => {
    if (!getStoredToken()) {
      setNotifications({ unread_count: 0, items: [] });
      return;
    }
    try {
      const data = await apiFetch('/api/auth/notifications');
      setNotifications(data);
    } catch {
      // ignore transient errors
    }
  }, []);

  const loadUser = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiFetch('/api/auth/me');
      setUser(me);
      await loadNotifications();
    } catch {
      setStoredToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [loadNotifications]);

  useEffect(() => {
    loadHealth();
    loadUser();
  }, [loadHealth, loadUser]);

  const login = async (email, password) => {
    const res = await apiFetch('/api/auth/login', {
      method: 'POST',
      body: { email, password },
    });
    setStoredToken(res.access_token);
    setUser(res.user);
    await loadNotifications();
    return res.user;
  };

  const register = async (payload) => {
    const res = await apiFetch('/api/auth/register', {
      method: 'POST',
      body: payload,
    });
    setStoredToken(res.access_token);
    setUser(res.user);
    await loadNotifications();
    return res.user;
  };

  const logout = () => {
    setStoredToken(null);
    setUser(null);
    setNotifications({ unread_count: 0, items: [] });
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        health,
        notifications,
        loadNotifications,
        login,
        register,
        logout,
        isStaff: user?.role === 'admin' || user?.role === 'officer',
        isAdmin: user?.role === 'admin',
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
