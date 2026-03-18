import React, { useState, useEffect, useRef } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  CurrencyRupeeIcon,
  ClockIcon,
  UsersIcon,
  DocumentTextIcon,
  PlusIcon,
  UserPlusIcon,
  ArrowRightIcon,
  ArrowTrendingUpIcon,
  ArrowTrendingDownIcon,
  ExclamationTriangleIcon,
  SparklesIcon,
  ClipboardDocumentListIcon,
  BanknotesIcon,
  CreditCardIcon,
  DocumentPlusIcon,
  CheckCircleIcon,
  UserGroupIcon,
} from '@heroicons/react/24/outline';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';
import { format, formatDistanceToNow } from 'date-fns';
import { companiesAPI, invoicesAPI } from '../services/api';
import StatusBadge from '../components/common/StatusBadge';
import { PageLoader } from '../components/common/LoadingSpinner';
import useAuthStore from '../store/authStore';

// ---- Animated Number Counter ----
function AnimatedCounter({ value, format: fmt, duration = 1200 }) {
  const [display, setDisplay] = useState(0);
  const ref = useRef(null);

  useEffect(() => {
    if (!value) { setDisplay(0); return; }
    let start = 0;
    const startTime = performance.now();
    const animate = (now) => {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      // ease-out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      const current = Math.round(eased * value);
      setDisplay(current);
      if (progress < 1) ref.current = requestAnimationFrame(animate);
    };
    ref.current = requestAnimationFrame(animate);
    return () => ref.current && cancelAnimationFrame(ref.current);
  }, [value, duration]);

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(amount || 0);

  return <span>{fmt === 'currency' ? formatCurrency(display) : display.toLocaleString('en-IN')}</span>;
}

// ---- Mini Sparkline (pure CSS) ----
function Sparkline({ color = '#7D3BDF' }) {
  const heights = [30, 50, 35, 65, 45, 75, 55, 80, 60, 90, 70, 85];
  return (
    <div className="flex items-end gap-[3px] h-8">
      {heights.map((h, i) => (
        <div
          key={i}
          className="w-[4px] rounded-full opacity-60"
          style={{
            height: `${h}%`,
            backgroundColor: color,
            animation: `sparkGrow 0.6s ease-out ${i * 0.05}s both`,
          }}
        />
      ))}
    </div>
  );
}

const STAT_CONFIGS = [
  { key: 'total_revenue', label: 'Total Revenue', icon: CurrencyRupeeIcon, format: 'currency', color: '#10b981', sparkColor: '#10b981', trend: '+12.5%', trendUp: true },
  { key: 'total_outstanding', label: 'Outstanding', icon: ClockIcon, format: 'currency', color: '#f59e0b', sparkColor: '#f59e0b', trend: '-3.2%', trendUp: false },
  { key: 'total_clients', label: 'Total Clients', icon: UsersIcon, format: 'number', color: '#3b82f6', sparkColor: '#3b82f6', trend: '+8', trendUp: true },
  { key: 'total_invoices', label: 'Total Invoices', icon: DocumentTextIcon, format: 'number', color: '#7D3BDF', sparkColor: '#7D3BDF', trend: '+15', trendUp: true },
];

const COLOR_MAP = {
  '#10b981': { bg: 'bg-emerald-50', icon: 'text-emerald-600', ring: 'ring-emerald-100' },
  '#f59e0b': { bg: 'bg-amber-50', icon: 'text-amber-600', ring: 'ring-amber-100' },
  '#3b82f6': { bg: 'bg-blue-50', icon: 'text-blue-600', ring: 'ring-blue-100' },
  '#7D3BDF': { bg: 'bg-brand-50', icon: 'text-brand-600', ring: 'ring-brand-100' },
};

const QUICK_ACTIONS = [
  { label: 'New Invoice', desc: 'Create a new invoice', icon: DocumentPlusIcon, path: '/invoices/new' },
  { label: 'Add Client', desc: 'Register a new client', icon: UserPlusIcon, path: '/clients/new' },
  { label: 'New Quotation', desc: 'Draft a quotation', icon: ClipboardDocumentListIcon, path: '/quotations/new' },
  { label: 'Record Payment', desc: 'Log a payment', icon: CreditCardIcon, path: '/payments' },
  { label: 'Add Expense', desc: 'Track an expense', icon: BanknotesIcon, path: '/expenses' },
  { label: 'AI Assistant', desc: 'Ask anything', icon: SparklesIcon, path: '/ai' },
];

const PERIOD_TABS = [
  { label: '7d', value: 7 },
  { label: '30d', value: 30 },
  { label: '90d', value: 90 },
  { label: '1y', value: 365 },
];

export default function Dashboard() {
  const navigate = useNavigate();
  const { user } = useAuthStore();
  const [period, setPeriod] = useState(365);
  const userName = user?.name?.split(' ')[0] || 'there';

  const { data: stats, isPending: statsPending } = useQuery({
    queryKey: ['company-stats'],
    queryFn: () => companiesAPI.getStats(),
    select: (res) => res.data,
    retry: false,
  });

  const { data: recentInvoices } = useQuery({
    queryKey: ['recent-invoices'],
    queryFn: () => invoicesAPI.list({ limit: 8, sort: '-created_at' }),
    select: (res) => res.data?.items || [],
    retry: false,
  });

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(amount || 0);

  const revenueData = stats?.monthly_revenue || [];
  const overdueInvoices = stats?.overdue_invoices || [];

  const getGreeting = () => {
    const h = new Date().getHours();
    if (h < 12) return 'Good morning';
    if (h < 18) return 'Good afternoon';
    return 'Good evening';
  };

  const todayFormatted = format(new Date(), 'EEEE, dd MMMM yyyy');

  // Build activity feed from recent invoices
  const activityFeed = (recentInvoices || []).slice(0, 6).map((inv) => {
    const actions = [
      { text: `Invoice ${inv.invoice_number} created`, icon: DocumentTextIcon, color: 'brand' },
      { text: `Payment received for ${inv.invoice_number}`, icon: CurrencyRupeeIcon, color: 'emerald' },
      { text: `Client ${inv.client_name} added`, icon: UserGroupIcon, color: 'blue' },
    ];
    // Pick based on status to simulate variety
    let action;
    if (inv.status === 'paid') action = actions[1];
    else if (inv.status === 'draft') action = actions[0];
    else action = actions[0];

    return {
      id: inv.id,
      text: action.text,
      icon: action.icon,
      color: action.color,
      amount: inv.total_amount,
      time: inv.created_at,
    };
  });

  if (statsPending) return <PageLoader />;

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Welcome Banner */}
      <div
        className="relative rounded-2xl overflow-hidden p-8 lg:p-10 animate-slide-up"
        style={{
          background: 'linear-gradient(135deg, #7D3BDF 0%, #5623A1 40%, #2E0E63 100%)',
        }}
      >
        {/* Mesh decoration */}
        <div className="absolute top-0 right-0 w-80 h-80 opacity-20" style={{
          background: 'radial-gradient(circle at 70% 30%, #bb81ff 0%, transparent 60%)',
        }} />
        <div className="absolute bottom-0 left-1/3 w-60 h-60 opacity-10" style={{
          background: 'radial-gradient(circle, #d4b8ff 0%, transparent 70%)',
        }} />
        <div className="relative z-10">
          <p className="text-brand-200 text-sm font-medium">{todayFormatted}</p>
          <h1 className="text-[32px] lg:text-[36px] font-bold text-white tracking-tight mt-2">
            {getGreeting()}, {userName}
          </h1>
          <p className="text-brand-200 text-sm mt-2 max-w-lg">
            Here is an overview of your business. Stay on top of invoices, track payments, and keep growing.
          </p>
          <div className="flex items-center gap-3 mt-6">
            <button
              onClick={() => navigate('/invoices/new')}
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-white text-brand-700 rounded-xl text-sm font-semibold hover:bg-brand-50 transition-all duration-200 shadow-lg"
            >
              <PlusIcon className="h-4 w-4" />
              New Invoice
            </button>
            <button
              onClick={() => navigate('/clients/new')}
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-white/15 text-white rounded-xl text-sm font-semibold hover:bg-white/25 transition-all duration-200 backdrop-blur-sm"
            >
              <UserPlusIcon className="h-4 w-4" />
              Add Client
            </button>
          </div>
        </div>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {STAT_CONFIGS.map((config, i) => {
          const colors = COLOR_MAP[config.color];
          const value = stats?.[config.key] || 0;
          return (
            <div
              key={config.key}
              className="card p-5 group hover:shadow-card-hover transition-all duration-300 hover:-translate-y-0.5 animate-slide-up"
              style={{ animationDelay: `${i * 80}ms`, animationFillMode: 'both' }}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1 min-w-0">
                  <p className="text-[12px] font-semibold text-surface-400 uppercase tracking-wider">{config.label}</p>
                  <p className="mt-2 text-[26px] font-bold text-surface-900 tracking-tight">
                    <AnimatedCounter value={value} format={config.format} />
                  </p>
                  <div className="flex items-center gap-2 mt-2">
                    <span className={`inline-flex items-center gap-0.5 text-[11px] font-bold ${config.trendUp ? 'text-emerald-600' : 'text-red-500'}`}>
                      {config.trendUp ? (
                        <ArrowTrendingUpIcon className="h-3.5 w-3.5" />
                      ) : (
                        <ArrowTrendingDownIcon className="h-3.5 w-3.5" />
                      )}
                      {config.trend}
                    </span>
                    <span className="text-[10px] text-surface-400">vs last month</span>
                  </div>
                </div>
                <div className="flex flex-col items-end gap-2">
                  <div className={`p-3 rounded-2xl ${colors.bg} ring-1 ${colors.ring} group-hover:scale-110 transition-transform duration-300`}>
                    <config.icon className={`h-5 w-5 ${colors.icon}`} />
                  </div>
                  <Sparkline color={config.sparkColor} />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Revenue Chart + Activity Feed */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Revenue Chart */}
        <div className="lg:col-span-2 card p-6 animate-slide-up" style={{ animationDelay: '200ms', animationFillMode: 'both' }}>
          <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-6 gap-4">
            <div>
              <h2 className="text-lg font-bold text-surface-900">Revenue Overview</h2>
              <p className="text-xs text-surface-400 mt-0.5">Track your income trends over time</p>
            </div>
            <div className="flex items-center bg-surface-100 rounded-xl p-1">
              {PERIOD_TABS.map((tab) => (
                <button
                  key={tab.value}
                  onClick={() => setPeriod(tab.value)}
                  className={`px-3.5 py-1.5 rounded-lg text-[12px] font-semibold transition-all duration-200 ${
                    period === tab.value
                      ? 'bg-white text-brand-600 shadow-sm'
                      : 'text-surface-500 hover:text-surface-700'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>
          {revenueData.length > 0 ? (
            <ResponsiveContainer width="100%" height={320}>
              <AreaChart data={revenueData}>
                <defs>
                  <linearGradient id="revenueGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#7D3BDF" stopOpacity={0.2} />
                    <stop offset="100%" stopColor="#7D3BDF" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f5" vertical={false} />
                <XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: '#9ca3af' }} />
                <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: '#9ca3af' }} tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#fff', border: '1px solid #e8eaed', borderRadius: '12px', boxShadow: '0 8px 25px rgba(0,0,0,0.08)', fontSize: '13px', padding: '10px 14px' }}
                  formatter={(value) => [formatCurrency(value), 'Revenue']}
                />
                <Area type="monotone" dataKey="revenue" stroke="#7D3BDF" strokeWidth={2.5} fill="url(#revenueGrad)" dot={false}
                  activeDot={{ r: 6, fill: '#7D3BDF', stroke: '#fff', strokeWidth: 3 }} />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex flex-col items-center justify-center h-[320px] text-surface-400">
              <div className="h-16 w-16 rounded-2xl bg-brand-50 flex items-center justify-center mb-4">
                <ArrowTrendingUpIcon className="h-8 w-8 text-brand-300" />
              </div>
              <p className="text-sm font-medium text-surface-500">No revenue data yet</p>
              <p className="text-xs mt-1 text-surface-400">Create invoices to see trends</p>
            </div>
          )}
        </div>

        {/* Activity Feed */}
        <div className="card p-5 animate-slide-up" style={{ animationDelay: '280ms', animationFillMode: 'both' }}>
          <div className="flex items-center justify-between mb-5">
            <h3 className="text-base font-bold text-surface-900">Recent Activity</h3>
            <Link to="/invoices" className="text-[11px] font-semibold text-brand-500 hover:text-brand-600 uppercase tracking-wider">
              View all
            </Link>
          </div>
          {activityFeed.length === 0 ? (
            <div className="flex flex-col items-center py-12 text-surface-400">
              <div className="h-12 w-12 rounded-2xl bg-surface-100 flex items-center justify-center mb-3">
                <ClockIcon className="h-6 w-6 text-surface-300" />
              </div>
              <p className="text-sm font-medium text-surface-500">No recent activity</p>
              <p className="text-xs mt-1">Activity will appear here</p>
            </div>
          ) : (
            <div className="space-y-1">
              {activityFeed.map((item, i) => {
                const colorClasses = {
                  brand: { bg: 'bg-brand-50', text: 'text-brand-600' },
                  emerald: { bg: 'bg-emerald-50', text: 'text-emerald-600' },
                  blue: { bg: 'bg-blue-50', text: 'text-blue-600' },
                };
                const c = colorClasses[item.color] || colorClasses.brand;
                return (
                  <div
                    key={`${item.id}-${i}`}
                    className="flex items-start gap-3 p-3 rounded-xl hover:bg-surface-50 transition-colors cursor-pointer"
                    onClick={() => navigate(`/invoices/${item.id}`)}
                  >
                    <div className={`h-8 w-8 rounded-xl flex items-center justify-center flex-shrink-0 ${c.bg}`}>
                      <item.icon className={`h-4 w-4 ${c.text}`} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-[13px] font-medium text-surface-800 leading-tight truncate">{item.text}</p>
                      <div className="flex items-center gap-2 mt-1">
                        {item.amount > 0 && (
                          <span className="text-[11px] font-bold text-surface-600">{formatCurrency(item.amount)}</span>
                        )}
                        <span className="text-[10px] text-surface-400">
                          {item.time ? formatDistanceToNow(new Date(item.time), { addSuffix: true }) : ''}
                        </span>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Quick Actions Grid */}
      <div className="animate-slide-up" style={{ animationDelay: '350ms', animationFillMode: 'both' }}>
        <h2 className="text-lg font-bold text-surface-900 mb-4">Quick Actions</h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
          {QUICK_ACTIONS.map((action, i) => (
            <button
              key={action.label}
              onClick={() => navigate(action.path)}
              className="card flex flex-col items-center gap-3 p-5 group hover:-translate-y-1 hover:shadow-purple transition-all duration-300 text-center animate-slide-up"
              style={{ animationDelay: `${380 + i * 60}ms`, animationFillMode: 'both' }}
            >
              <div className="h-11 w-11 rounded-2xl bg-brand-50 flex items-center justify-center group-hover:bg-brand-500 group-hover:shadow-purple transition-all duration-300">
                <action.icon className="h-5 w-5 text-brand-500 group-hover:text-white transition-colors duration-300" />
              </div>
              <div>
                <p className="text-[13px] font-semibold text-surface-800 group-hover:text-brand-700 transition-colors">{action.label}</p>
                <p className="text-[10px] text-surface-400 mt-0.5 hidden sm:block">{action.desc}</p>
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Overdue Invoices - Horizontal Scrollable Cards */}
      <div className="animate-slide-up" style={{ animationDelay: '450ms', animationFillMode: 'both' }}>
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-lg font-bold text-surface-900">Overdue Invoices</h2>
            <p className="text-xs text-surface-400 mt-0.5">Invoices that need your attention</p>
          </div>
          <Link to="/invoices?status=overdue" className="flex items-center gap-1.5 text-sm font-semibold text-brand-500 hover:text-brand-600 transition-colors">
            View all
            <ArrowRightIcon className="h-3.5 w-3.5" />
          </Link>
        </div>
        {overdueInvoices.length === 0 ? (
          <div className="card p-8 flex flex-col items-center">
            <div className="h-14 w-14 rounded-2xl bg-emerald-50 flex items-center justify-center mb-3">
              <CheckCircleIcon className="h-7 w-7 text-emerald-500" />
            </div>
            <p className="text-sm font-semibold text-surface-700">All clear!</p>
            <p className="text-xs text-surface-400 mt-0.5">No overdue invoices right now</p>
          </div>
        ) : (
          <div className="flex gap-4 overflow-x-auto pb-2 scrollbar-thin -mx-1 px-1">
            {overdueInvoices.slice(0, 8).map((inv) => {
              const daysOverdue = inv.due_date
                ? Math.max(0, Math.floor((Date.now() - new Date(inv.due_date).getTime()) / (1000 * 60 * 60 * 24)))
                : 0;
              const initials = (inv.client_name || 'U')
                .split(' ')
                .map((w) => w[0])
                .join('')
                .toUpperCase()
                .slice(0, 2);
              return (
                <div
                  key={inv.id}
                  onClick={() => navigate(`/invoices/${inv.id}`)}
                  className="flex-shrink-0 w-[220px] card p-4 cursor-pointer hover:-translate-y-1 hover:shadow-card-hover transition-all duration-300 border-l-4 border-red-400"
                >
                  <div className="flex items-center gap-3 mb-3">
                    <div
                      className="h-9 w-9 rounded-xl flex items-center justify-center flex-shrink-0 text-white text-xs font-bold"
                      style={{ background: 'linear-gradient(135deg, #ef4444, #dc2626)' }}
                    >
                      {initials}
                    </div>
                    <div className="min-w-0">
                      <p className="text-[13px] font-semibold text-surface-900 truncate">{inv.client_name}</p>
                      <p className="text-[10px] text-surface-400">{inv.invoice_number}</p>
                    </div>
                  </div>
                  <div className="flex items-end justify-between">
                    <p className="text-lg font-bold text-red-600">{formatCurrency(inv.total)}</p>
                    <span className="text-[10px] font-semibold text-red-500 bg-red-50 px-2 py-0.5 rounded-md">
                      {daysOverdue}d overdue
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Section Divider */}
      <div className="border-t border-surface-100" />

      {/* Recent Invoices Table */}
      <div className="card overflow-hidden animate-slide-up" style={{ animationDelay: '520ms', animationFillMode: 'both' }}>
        <div className="flex items-center justify-between px-6 py-5 border-b border-surface-100">
          <div>
            <h2 className="text-lg font-bold text-surface-900">Recent Invoices</h2>
            <p className="text-xs text-surface-400 mt-0.5">Your latest billing activity</p>
          </div>
          <Link to="/invoices" className="flex items-center gap-1.5 text-sm font-semibold text-brand-500 hover:text-brand-600 transition-colors">
            View all
            <ArrowRightIcon className="h-3.5 w-3.5" />
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-surface-100 bg-surface-50/50">
                <th className="table-header">Invoice</th>
                <th className="table-header">Client</th>
                <th className="table-header">Amount</th>
                <th className="table-header">Status</th>
                <th className="table-header">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-50">
              {(recentInvoices || []).length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-6 py-16 text-center">
                    <div className="h-14 w-14 rounded-2xl bg-brand-50 flex items-center justify-center mx-auto mb-4">
                      <DocumentTextIcon className="h-7 w-7 text-brand-300" />
                    </div>
                    <p className="text-sm font-medium text-surface-500">No invoices yet</p>
                    <p className="text-xs text-surface-400 mt-1">Create your first invoice to get started</p>
                    <button onClick={() => navigate('/invoices/new')} className="btn-primary mt-4 gap-2 text-xs">
                      <PlusIcon className="h-3.5 w-3.5" />
                      Create Invoice
                    </button>
                  </td>
                </tr>
              ) : (
                (recentInvoices || []).map((inv) => (
                  <tr
                    key={inv.id}
                    className="hover:bg-brand-50/20 cursor-pointer transition-colors"
                    onClick={() => navigate(`/invoices/${inv.id}`)}
                  >
                    <td className="table-cell font-semibold text-surface-900">{inv.invoice_number}</td>
                    <td className="table-cell text-surface-600">{inv.client_name}</td>
                    <td className="table-cell font-semibold">{formatCurrency(inv.total_amount)}</td>
                    <td className="table-cell"><StatusBadge status={inv.status} /></td>
                    <td className="table-cell text-surface-400 text-xs">
                      {inv.created_at ? format(new Date(inv.created_at), 'dd MMM yyyy') : '-'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Sparkline animation keyframe */}
      <style>{`
        @keyframes sparkGrow {
          from { transform: scaleY(0); transform-origin: bottom; }
          to { transform: scaleY(1); transform-origin: bottom; }
        }
      `}</style>
    </div>
  );
}
