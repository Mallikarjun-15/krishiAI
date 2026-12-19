import React, { createContext, useContext, useEffect, useState } from 'react';
import { authApi, governmentApi } from '../services/api';

const AuthContext = createContext(null);

export const LANGUAGES = [
  { code: 'en', label: 'English', native: 'English' },
  { code: 'kn', label: 'Kannada', native: 'ಕನ್ನಡ' },
  { code: 'hi', label: 'Hindi', native: 'हिंदी' },
];

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem('krishiai_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [profile, setProfile] = useState(null);
  const [language, setLanguage] = useState(() => localStorage.getItem('krishiai_lang') || 'en');
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);

  const changeLanguage = (lang) => {
    setLanguage(lang);
    localStorage.setItem('krishiai_lang', lang);
  };

  const refreshUnreadCount = async () => {
    if (!localStorage.getItem('krishiai_token')) {
      setUnreadCount(0);
      return;
    }
    try {
      const { data } = await governmentApi.unread();
      setUnreadCount(data.unread_count || 0);
    } catch {
      // ignore background poll errors
    }
  };

  const loadSession = async () => {
    const token = localStorage.getItem('krishiai_token');
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      const { data } = await authApi.me();
      setUser(data.user);
      setProfile(data.profile);
      localStorage.setItem('krishiai_user', JSON.stringify(data.user));
      if (data.user?.preferred_language) {
        changeLanguage(data.user.preferred_language);
      }
      await refreshUnreadCount();
    } catch {
      localStorage.removeItem('krishiai_token');
      localStorage.removeItem('krishiai_user');
      setUser(null);
      setProfile(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSession();
  }, []);

  const login = async (credentials) => {
    const { data } = await authApi.login(credentials);
    localStorage.setItem('krishiai_token', data.access_token);
    localStorage.setItem('krishiai_user', JSON.stringify(data.user));
    setUser(data.user);
    setProfile(data.profile);
    if (data.user?.preferred_language) {
      changeLanguage(data.user.preferred_language);
    }
    await refreshUnreadCount();
    return data;
  };

  const register = async (form) => {
    const { data } = await authApi.register(form);
    localStorage.setItem('krishiai_token', data.access_token);
    localStorage.setItem('krishiai_user', JSON.stringify(data.user));
    setUser(data.user);
    setProfile(data.profile);
    if (data.user?.preferred_language) {
      changeLanguage(data.user.preferred_language);
    }
    await refreshUnreadCount();
    return data;
  };

  const logout = () => {
    localStorage.removeItem('krishiai_token');
    localStorage.removeItem('krishiai_user');
    setUser(null);
    setProfile(null);
    setUnreadCount(0);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        profile,
        setProfile,
        language,
        changeLanguage,
        unreadCount,
        refreshUnreadCount,
        loading,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
