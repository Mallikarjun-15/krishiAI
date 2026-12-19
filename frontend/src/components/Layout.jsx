import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  Bell,
  Bot,
  CloudSun,
  FileText,
  History,
  Landmark,
  LayoutDashboard,
  Leaf,
  LogOut,
  Menu,
  Mic,
  Newspaper,
  ShieldCheck,
  Sprout,
  User,
  X,
} from 'lucide-react';
import { LANGUAGES, useAuth } from '../context/AuthContext';

const FARMER_NAV = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/chatbot', label: 'AI Chatbot', icon: Bot },
  { to: '/voice', label: 'Voice Assistant', icon: Mic },
  { to: '/disease-detection', label: 'Disease Detection', icon: Leaf },
  { to: '/weather', label: 'Weather Intelligence', icon: CloudSun },
  { to: '/crop-recommendation', label: 'Soil & Crop Advisor', icon: Sprout },
  { to: '/schemes', label: 'Government Schemes', icon: Landmark },
  { to: '/government-updates', label: 'Daily Gov Updates', icon: Newspaper },
  { to: '/notifications', label: 'Notifications', icon: Bell, showBadge: true },
  { to: '/chat-history', label: 'Chat History', icon: History },
  { to: '/profile', label: 'Farmer Profile', icon: User },
];

const ADMIN_NAV = [
  { to: '/admin', label: 'Admin Dashboard', icon: ShieldCheck },
  { to: '/admin/monitoring', label: 'Monitoring & Logs', icon: Activity },
];

export default function Layout({ children }) {
  const { user, language, changeLanguage, unreadCount, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="flex min-h-screen bg-cream-50">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-68 flex-col bg-forest-900 text-white transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between border-b border-forest-800 px-5 py-4">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-leaf-500 text-forest-950">
              <Sprout className="h-5 w-5" />
            </div>
            <div>
              <span className="text-lg font-bold tracking-tight">KrishiAI</span>
              <p className="text-[11px] text-forest-200">Multilingual Agri Assistant</p>
            </div>
          </Link>
          <button
            className="rounded-lg p-1 text-forest-200 hover:bg-forest-800 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          <p className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-wider text-forest-300">
            Farmer Tools
          </p>
          {FARMER_NAV.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center justify-between rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                    isActive
                      ? 'bg-forest-700 text-white shadow-sm'
                      : 'text-forest-100 hover:bg-forest-800/70 hover:text-white'
                  }`
                }
              >
                <span className="flex items-center gap-3">
                  <Icon className="h-4 w-4 shrink-0 text-leaf-300" />
                  <span>{item.label}</span>
                </span>
                {item.showBadge && unreadCount > 0 && (
                  <span className="rounded-full bg-leaf-500 px-2 py-0.5 text-xs font-bold text-forest-950">
                    {unreadCount}
                  </span>
                )}
              </NavLink>
            );
          })}

          {user?.role === 'admin' && (
            <div className="pt-4">
              <p className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-wider text-forest-300">
                Administration
              </p>
              {ADMIN_NAV.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end
                    onClick={() => setSidebarOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                        isActive
                          ? 'bg-forest-700 text-white'
                          : 'text-forest-100 hover:bg-forest-800/70'
                      }`
                    }
                  >
                    <Icon className="h-4 w-4 shrink-0 text-leaf-300" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          )}
        </nav>

        <div className="border-t border-forest-800 p-4">
          {user ? (
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-white">{user.name}</p>
                <p className="truncate text-xs text-forest-300 capitalize">{user.role}</p>
              </div>
              <button
                onClick={handleLogout}
                title="Logout"
                className="rounded-lg p-2 text-forest-200 hover:bg-forest-800 hover:text-white"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <div className="flex gap-2">
              <Link
                to="/login"
                className="flex-1 rounded-xl bg-forest-700 py-2 text-center text-xs font-semibold text-white hover:bg-forest-600"
              >
                Login
              </Link>
              <Link
                to="/register"
                className="flex-1 rounded-xl border border-forest-600 py-2 text-center text-xs font-semibold text-forest-100 hover:bg-forest-800"
              >
                Register
              </Link>
            </div>
          )}
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col min-w-0">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-forest-100 bg-white/95 px-4 py-3 backdrop-blur sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-forest-800 hover:bg-forest-50 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-slate-500">
              <FileText className="h-3.5 w-3.5 text-forest-600" />
              <span>Crop Health • Live Weather • Soil Advice • Government Schemes</span>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {/* Language Switcher */}
            <div className="flex items-center rounded-xl border border-forest-200 bg-cream-50 p-0.5">
              {LANGUAGES.map((lang) => (
                <button
                  key={lang.code}
                  onClick={() => changeLanguage(lang.code)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                    language === lang.code
                      ? 'bg-forest-700 text-white'
                      : 'text-slate-600 hover:text-forest-900'
                  }`}
                >
                  {lang.native}
                </button>
              ))}
            </div>

            <Link
              to="/voice"
              className="hidden sm:inline-flex items-center gap-1.5 rounded-xl bg-leaf-500 px-3 py-1.5 text-xs font-semibold text-forest-950 hover:bg-leaf-400"
            >
              <Mic className="h-3.5 w-3.5" />
              <span>Voice</span>
            </Link>

            <Link
              to="/notifications"
              className="relative rounded-xl border border-forest-200 p-2 text-forest-800 hover:bg-forest-50"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-red-600 text-[10px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
