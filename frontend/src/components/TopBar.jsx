/**
 * NexCart — Top Bar
 * 56px with page title, live clock, MongoStatus, and avatar.
 */

import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { AlertTriangle, Bell, LogOut, RefreshCw, ShieldAlert, X } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import MongoStatus from './MongoStatus';
import { useAuth } from '../auth/AuthContext';
import { getDisruptions, getSkus } from '../api/client';
import ConfirmationDialog from './ConfirmationDialog';

export default function TopBar({ pageTitles = {} }) {
  const location = useLocation();
  const navigate = useNavigate();
  const notificationRef = useRef(null);
  const [time, setTime] = useState(new Date());
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [logoutOpen, setLogoutOpen] = useState(false);

  useEffect(() => {
    const timer = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const pageTitle = pageTitles[location.pathname] || Object.entries(pageTitles).find(([path]) => location.pathname.startsWith(`${path}/`))?.[1] || 'NexCart';
  const clockStr = time.toLocaleTimeString('en-US', { hour12: false });
  const dateStr = time.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
  const { user, logout: authLogout } = useAuth();
  const notificationsQuery = useQuery({
    queryKey: ['topbar-notifications'],
    queryFn: async () => {
      const [criticalSkus, highRiskSkus, disruptions] = await Promise.all([
        getSkus({ risk_level: 'critical', limit: 5 }),
        getSkus({ risk_level: 'high', limit: 5 }),
        getDisruptions({ severity_min: 4, limit: 5 }),
      ]);
      const entries = [
        ...(criticalSkus.items || []).map((sku) => ({
          id: `sku-critical-${sku.sku_id}`,
          title: sku.name,
          detail: `${sku.sku_id} · ${sku.risk_score ?? '—'} risk score`,
          label: 'Critical SKU risk',
          kind: 'sku',
          time: sku.last_updated,
        })),
        ...(highRiskSkus.items || []).map((sku) => ({
          id: `sku-high-${sku.sku_id}`,
          title: sku.name,
          detail: `${sku.sku_id} · ${sku.risk_score ?? '—'} risk score`,
          label: 'High SKU risk',
          kind: 'sku',
          time: sku.last_updated,
        })),
        ...(disruptions.items || []).map((event) => ({
          id: `disruption-${event.event_id || event._id}`,
          title: event.title || event.event_id || 'Supply chain disruption',
          detail: `Severity ${event.severity}/5 · ${(event.affected_regions || []).join(', ') || 'Region unavailable'}`,
          label: 'Severe disruption',
          kind: 'disruption',
          time: event.created_at,
        })),
      ].sort((a, b) => new Date(b.time || 0) - new Date(a.time || 0));
      return {
        entries: entries.slice(0, 8),
        total: (criticalSkus.total || 0) + (highRiskSkus.total || 0) + (disruptions.total || 0),
      };
    },
    staleTime: 30_000,
    refetchInterval: 60_000,
    retry: 1,
  });
  const notifications = notificationsQuery.data?.entries || [];
  const notificationTotal = notificationsQuery.data?.total || 0;
  const notificationPaths = useMemo(() => ({
    sku: user?.role === 'manager' ? '/manager/inventory' : user?.role === 'viewer' ? '/intelligence/risks' : '/admin/activity',
    disruption: user?.role === 'manager' ? '/manager/disruptions' : user?.role === 'viewer' ? '/intelligence/disruptions' : '/admin/activity',
  }), [user?.role]);

  useEffect(() => {
    const handlePointerDown = (event) => {
      if (!notificationRef.current?.contains(event.target)) setNotificationsOpen(false);
    };
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') setNotificationsOpen(false);
    };
    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, []);

  const confirmLogout = () => {
    authLogout();
    navigate('/login', { replace: true });
  };

  return (
    <header className="flex items-center justify-between h-[56px] pl-14 pr-3 md:px-6 bg-bg-card border-b border-border shrink-0">
      {/* Left: Page Title */}
      <h1 className="text-lg font-semibold text-text-primary truncate">
        {pageTitle}
      </h1>

      {/* Centre: Live Clock */}
      <div className="hidden md:flex items-center gap-2">
        <span className="text-sm text-text-secondary tabular-nums">{dateStr}</span>
        <span className="text-sm text-text-secondary">·</span>
        <span className="text-sm font-mono text-text-secondary tabular-nums">
          {clockStr}
        </span>
      </div>

      {/* Right: MongoStatus + Bell + Avatar */}
      <div className="flex items-center gap-4">
        <MongoStatus />

        <div ref={notificationRef} className="relative">
          <button
            type="button"
            onClick={() => setNotificationsOpen((open) => !open)}
            aria-label={`Notifications${notificationTotal ? `, ${notificationTotal} active alerts` : ''}`}
            aria-haspopup="dialog"
            aria-expanded={notificationsOpen}
            className="relative rounded-lg p-2 transition-colors hover:bg-bg-hover"
          >
            <Bell className="h-5 w-5 text-text-secondary" />
            {notificationTotal > 0 && (
              <span className="absolute -right-1 -top-1 min-w-4 rounded-full bg-accent-danger px-1 text-center text-[9px] font-bold leading-4 text-white">
                {notificationTotal > 99 ? '99+' : notificationTotal}
              </span>
            )}
          </button>
          {notificationsOpen && (
            <section role="dialog" aria-label="Operational notifications" className="absolute right-0 top-12 z-[60] w-[min(22rem,calc(100vw-2rem))] overflow-hidden rounded-card border border-border bg-bg-card shadow-lg">
              <div className="flex items-center justify-between border-b border-border px-4 py-3">
                <div>
                  <h2 className="text-sm font-semibold text-text-primary">Operational alerts</h2>
                  <p className="text-[11px] text-text-secondary">{notificationTotal} active · refreshes every minute</p>
                </div>
                <div className="flex items-center gap-1">
                  <button type="button" onClick={() => notificationsQuery.refetch()} aria-label="Refresh notifications" className="rounded-lg p-2 text-text-secondary hover:bg-bg-hover">
                    <RefreshCw className={`h-3.5 w-3.5 ${notificationsQuery.isFetching ? 'animate-spin' : ''}`} />
                  </button>
                  <button type="button" onClick={() => setNotificationsOpen(false)} aria-label="Close notifications" className="rounded-lg p-2 text-text-secondary hover:bg-bg-hover">
                    <X className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
              {notificationsQuery.isLoading ? (
                <p className="px-4 py-8 text-center text-xs text-text-secondary">Loading operational alerts…</p>
              ) : notificationsQuery.isError ? (
                <div className="px-4 py-6 text-center">
                  <p role="alert" className="text-xs text-accent-danger">Unable to load operational alerts.</p>
                  <button type="button" onClick={() => notificationsQuery.refetch()} className="mt-3 text-xs font-medium text-accent-purple">Try again</button>
                </div>
              ) : notifications.length ? (
                <ul className="max-h-80 divide-y divide-border/60 overflow-y-auto">
                  {notifications.map((item) => (
                    <li key={item.id}>
                      <Link
                        to={notificationPaths[item.kind]}
                        onClick={() => setNotificationsOpen(false)}
                        className="block px-4 py-3 transition-colors hover:bg-bg-hover"
                      >
                        <div className="flex items-start gap-3">
                          {item.kind === 'sku' ? <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-accent-amber" /> : <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-accent-danger" />}
                          <div className="min-w-0 flex-1">
                            <p className="text-[10px] font-semibold uppercase tracking-wide text-text-secondary">{item.label}</p>
                            <p className="mt-0.5 truncate text-xs font-medium text-text-primary">{item.title}</p>
                            <p className="mt-0.5 truncate text-[11px] text-text-secondary">{item.detail}</p>
                          </div>
                          <span className="shrink-0 text-[10px] text-text-secondary">{item.time ? new Date(item.time).toLocaleDateString() : ''}</span>
                        </div>
                      </Link>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="px-4 py-8 text-center">
                  <Bell className="mx-auto h-5 w-5 text-text-secondary" />
                  <p className="mt-2 text-xs font-medium text-text-primary">All clear</p>
                  <p className="mt-1 text-[11px] text-text-secondary">No high-risk SKUs or severe disruptions to review.</p>
                </div>
              )}
            </section>
          )}
        </div>

        <span className="hidden lg:block text-xs text-text-secondary capitalize">{user?.role || 'user'}</span>
        <div className="flex items-center justify-center w-8 h-8 rounded-full bg-accent-purple/20 text-accent-purple text-xs font-bold" title={user?.name || 'NexCart user'}>
          {(user?.name || 'NC').split(' ').map((part) => part[0]).join('').slice(0, 2).toUpperCase()}
        </div>
        <button type="button" onClick={() => setLogoutOpen(true)} aria-label="Sign out" className="rounded-lg p-2 transition-colors hover:bg-bg-hover"><LogOut className="h-4 w-4 text-text-secondary" /></button>
      </div>
      <ConfirmationDialog
        open={logoutOpen}
        title="Sign out?"
        message="You will be returned to the sign-in page. Any unsaved work may be lost."
        confirmLabel="Sign out"
        danger
        onCancel={() => setLogoutOpen(false)}
        onConfirm={confirmLogout}
      />
    </header>
  );
}

// ✓ TopBar.jsx complete
