import React, { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';
import { reportsAPI } from '../services/api';
import { PageLoader } from '../components/common/LoadingSpinner';

const TABS = [
  { key: 'revenue', label: 'Revenue' },
  { key: 'outstanding', label: 'Outstanding' },
  { key: 'gst', label: 'GST Summary' },
  { key: 'client-revenue', label: 'Client Revenue' },
  { key: 'aging', label: 'Aging' },
];

const AGING_COLORS = ['#7D3BDF', '#9B5DE5', '#f59e0b', '#f97316', '#ef4444'];

function getDateRange(months) {
  const end = new Date();
  const start = new Date();
  start.setMonth(start.getMonth() - parseInt(months, 10));
  const fmt = (d) => d.toISOString().split('T')[0];
  return { start_date: fmt(start), end_date: fmt(end) };
}

export default function Reports() {
  const [activeTab, setActiveTab] = useState('revenue');
  const [period, setPeriod] = useState('12');

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(amount || 0);

  return (
    <div className="space-y-6">
      <div className="page-header">
        <div>
          <h1 className="page-title">Reports</h1>
          <p className="mt-1 text-sm text-surface-500">Financial reports and analytics</p>
        </div>
        <select
          value={period}
          onChange={(e) => setPeriod(e.target.value)}
          className="input-field w-40"
        >
          <option value="3">Last 3 months</option>
          <option value="6">Last 6 months</option>
          <option value="12">Last 12 months</option>
          <option value="24">Last 24 months</option>
        </select>
      </div>

      <div className="border-b border-surface-200">
        <nav className="flex gap-1 overflow-x-auto pb-px">
          {TABS.map((tab) => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`px-4 py-2.5 text-sm font-medium whitespace-nowrap border-b-2 transition-colors ${
                activeTab === tab.key
                  ? 'border-brand-600 text-brand-700'
                  : 'border-transparent text-surface-500 hover:text-surface-700 hover:border-surface-300'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {activeTab === 'revenue' && <RevenueTab period={period} formatCurrency={formatCurrency} />}
      {activeTab === 'outstanding' && <OutstandingTab formatCurrency={formatCurrency} />}
      {activeTab === 'gst' && <GSTTab period={period} formatCurrency={formatCurrency} />}
      {activeTab === 'client-revenue' && <ClientRevenueTab period={period} formatCurrency={formatCurrency} />}
      {activeTab === 'aging' && <AgingTab formatCurrency={formatCurrency} />}
    </div>
  );
}

function RevenueTab({ period, formatCurrency }) {
  const dateRange = useMemo(() => getDateRange(period), [period]);

  const { data, isPending } = useQuery({
    queryKey: ['report-revenue', period],
    queryFn: () => reportsAPI.revenue({ period: 'monthly', ...dateRange }),
    select: (res) => res.data,
    retry: false,
  });

  const periods = data?.periods || [];
  const totalRevenue = data?.total_revenue || 0;

  const chartData = periods.map((p) => ({
    month: p.period,
    revenue: parseFloat(p.revenue),
    payment_count: p.payment_count,
  }));

  const avgMonthly = periods.length > 0 ? totalRevenue / periods.length : 0;

  if (isPending) return <PageLoader />;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="card p-5">
          <p className="text-sm text-surface-500">Total Revenue</p>
          <p className="text-2xl font-semibold text-surface-900 mt-1">{formatCurrency(totalRevenue)}</p>
        </div>
        <div className="card p-5">
          <p className="text-sm text-surface-500">Average Monthly</p>
          <p className="text-2xl font-semibold text-surface-900 mt-1">{formatCurrency(avgMonthly)}</p>
        </div>
        <div className="card p-5">
          <p className="text-sm text-surface-500">Periods</p>
          <p className="text-2xl font-semibold text-surface-900 mt-1">{periods.length}</p>
        </div>
      </div>

      <div className="card p-6">
        <h3 className="section-title mb-4">Revenue Trend</h3>
        <ResponsiveContainer width="100%" height={350}>
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
            <XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: '#94a3b8' }} />
            <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: '#94a3b8' }} tickFormatter={(v) => `${(v/1000).toFixed(0)}k`} />
            <Tooltip contentStyle={{ backgroundColor: '#fff', border: '1px solid #e2e8f0', borderRadius: '8px', fontSize: '13px' }} formatter={(v) => [formatCurrency(v), 'Revenue']} />
            <Line type="monotone" dataKey="revenue" stroke="#7D3BDF" strokeWidth={2.5} dot={false} activeDot={{ r: 5, fill: '#7D3BDF', stroke: '#fff', strokeWidth: 2 }} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {chartData.length > 0 && (
        <div className="card overflow-hidden">
          <div className="px-6 py-4 border-b border-surface-100">
            <h3 className="section-title">Monthly Breakdown</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-surface-100 bg-surface-50/50">
                  <th className="table-header">Period</th>
                  <th className="table-header text-right">Revenue</th>
                  <th className="table-header text-right">Payments</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-100">
                {chartData.map((row) => (
                  <tr key={row.month} className="hover:bg-surface-50/50">
                    <td className="table-cell font-medium">{row.month}</td>
                    <td className="table-cell text-right">{formatCurrency(row.revenue)}</td>
                    <td className="table-cell text-right text-surface-500">{row.payment_count || 0}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

function OutstandingTab({ formatCurrency }) {
  const { data, isPending } = useQuery({
    queryKey: ['report-outstanding'],
    queryFn: () => reportsAPI.outstanding(),
    select: (res) => res.data,
    retry: false,
  });

  const totalOutstanding = data?.total_outstanding || 0;
  const totalOverdue = data?.total_overdue || 0;
  const count = data?.count || 0;
  const invoices = data?.invoices || [];

  if (isPending) return <PageLoader />;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="card p-5">
          <p className="text-sm text-surface-500">Total Outstanding</p>
          <p className="text-2xl font-semibold text-amber-600 mt-1">{formatCurrency(totalOutstanding)}</p>
        </div>
        <div className="card p-5">
          <p className="text-sm text-surface-500">Overdue Amount</p>
          <p className="text-2xl font-semibold text-red-600 mt-1">{formatCurrency(totalOverdue)}</p>
        </div>
        <div className="card p-5">
          <p className="text-sm text-surface-500">Outstanding Invoices</p>
          <p className="text-2xl font-semibold text-surface-900 mt-1">{count}</p>
        </div>
      </div>

      {invoices.length > 0 && (
        <div className="card overflow-hidden">
          <div className="px-6 py-4 border-b border-surface-100">
            <h3 className="section-title">Outstanding Invoices</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-surface-100 bg-surface-50/50">
                  <th className="table-header">Invoice</th>
                  <th className="table-header">Client</th>
                  <th className="table-header text-right">Total Amount</th>
                  <th className="table-header text-right">Balance Due</th>
                  <th className="table-header">Due Date</th>
                  <th className="table-header">Days Overdue</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-100">
                {invoices.map((inv) => (
                  <tr key={inv.id} className="hover:bg-surface-50/50">
                    <td className="table-cell font-medium text-brand-600">{inv.invoice_number}</td>
                    <td className="table-cell">{inv.client_name}</td>
                    <td className="table-cell text-right">{formatCurrency(inv.total_amount)}</td>
                    <td className="table-cell text-right font-medium text-red-600">{formatCurrency(inv.balance_due)}</td>
                    <td className="table-cell text-surface-500">{inv.due_date || '-'}</td>
                    <td className="table-cell">
                      {inv.days_overdue > 0 ? (
                        <span className="text-red-600 font-medium">{inv.days_overdue} days</span>
                      ) : (
                        <span className="text-surface-400">-</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

function GSTTab({ period, formatCurrency }) {
  const dateRange = useMemo(() => getDateRange(period), [period]);

  const { data, isPending } = useQuery({
    queryKey: ['report-gst', period],
    queryFn: () => reportsAPI.gstSummary(dateRange),
    select: (res) => res.data,
    retry: false,
  });

  const totalTaxable = data?.total_taxable || 0;
  const totalTax = data?.total_tax || 0;
  const entries = data?.entries || [];

  if (isPending) return <PageLoader />;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="card p-5">
          <p className="text-sm text-surface-500">Total Taxable Amount</p>
          <p className="text-2xl font-semibold text-surface-900 mt-1">{formatCurrency(totalTaxable)}</p>
        </div>
        <div className="card p-5">
          <p className="text-sm text-surface-500">Total Tax Collected</p>
          <p className="text-2xl font-semibold text-brand-600 mt-1">{formatCurrency(totalTax)}</p>
        </div>
        <div className="card p-5">
          <p className="text-sm text-surface-500">Period</p>
          <p className="text-lg font-semibold text-surface-900 mt-1">
            {data?.period_start || '-'} to {data?.period_end || '-'}
          </p>
        </div>
      </div>

      {entries.length > 0 && (
        <div className="card overflow-hidden">
          <div className="px-6 py-4 border-b border-surface-100">
            <h3 className="section-title">GST Breakdown by Tax Rate</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-surface-100 bg-surface-50/50">
                  <th className="table-header">Tax Rate</th>
                  <th className="table-header text-right">Taxable Amount</th>
                  <th className="table-header text-right">Tax Amount</th>
                  <th className="table-header text-right">Invoices</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-100">
                {entries.map((row, idx) => (
                  <tr key={idx} className="hover:bg-surface-50/50">
                    <td className="table-cell font-medium">{parseFloat(row.tax_rate)}%</td>
                    <td className="table-cell text-right">{formatCurrency(row.taxable_amount)}</td>
                    <td className="table-cell text-right text-brand-600">{formatCurrency(row.tax_amount)}</td>
                    <td className="table-cell text-right text-surface-500">{row.invoice_count}</td>
                  </tr>
                ))}
                <tr className="bg-surface-50/50 font-semibold">
                  <td className="table-cell">Total</td>
                  <td className="table-cell text-right">{formatCurrency(totalTaxable)}</td>
                  <td className="table-cell text-right text-brand-600">{formatCurrency(totalTax)}</td>
                  <td className="table-cell text-right text-surface-500">-</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

function ClientRevenueTab({ period, formatCurrency }) {
  const dateRange = useMemo(() => getDateRange(period), [period]);

  const { data, isPending } = useQuery({
    queryKey: ['report-client-revenue', period],
    queryFn: () => reportsAPI.clientRevenue(dateRange),
    select: (res) => res.data,
    retry: false,
  });

  const clients = data?.clients || [];
  const totalRevenue = data?.total_revenue || 0;

  const chartData = clients.slice(0, 15).map((c) => ({
    name: c.client_name,
    revenue: parseFloat(c.total_revenue),
  }));

  if (isPending) return <PageLoader />;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="card p-5">
        <p className="text-sm text-surface-500">Total Revenue from All Clients</p>
        <p className="text-2xl font-semibold text-surface-900 mt-1">{formatCurrency(totalRevenue)}</p>
      </div>

      {chartData.length > 0 && (
        <div className="card p-6">
          <h3 className="section-title mb-4">Revenue by Client</h3>
          <ResponsiveContainer width="100%" height={Math.max(300, chartData.length * 40)}>
            <BarChart data={chartData} layout="vertical" margin={{ left: 120 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
              <XAxis type="number" axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: '#94a3b8' }} tickFormatter={(v) => `${(v/1000).toFixed(0)}k`} />
              <YAxis dataKey="name" type="category" axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: '#475569' }} width={110} />
              <Tooltip contentStyle={{ backgroundColor: '#fff', border: '1px solid #e2e8f0', borderRadius: '8px', fontSize: '13px' }} formatter={(v) => [formatCurrency(v), 'Revenue']} />
              <Bar dataKey="revenue" fill="#7D3BDF" radius={[0, 4, 4, 0]} barSize={24} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {clients.length > 0 && (
        <div className="card overflow-hidden">
          <div className="px-6 py-4 border-b border-surface-100">
            <h3 className="section-title">Client Revenue Details</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-surface-100 bg-surface-50/50">
                  <th className="table-header">Client</th>
                  <th className="table-header text-right">Revenue</th>
                  <th className="table-header text-right">Invoices</th>
                  <th className="table-header text-right">Outstanding</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-100">
                {clients.map((c) => (
                  <tr key={c.client_id} className="hover:bg-surface-50/50">
                    <td className="table-cell font-medium">{c.client_name}</td>
                    <td className="table-cell text-right font-medium">{formatCurrency(c.total_revenue)}</td>
                    <td className="table-cell text-right text-surface-500">{c.invoice_count || 0}</td>
                    <td className="table-cell text-right text-amber-600">{formatCurrency(c.outstanding)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

function AgingTab({ formatCurrency }) {
  const { data, isPending } = useQuery({
    queryKey: ['report-aging'],
    queryFn: () => reportsAPI.aging(),
    select: (res) => res.data,
    retry: false,
  });

  const buckets = data?.buckets || [];
  const totalOutstanding = data?.total_outstanding || 0;

  if (isPending) return <PageLoader />;

  const BUCKET_LABELS = ['Current', '1-30 days', '31-60 days', '61-90 days', '90+ days'];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="card p-6">
        <h3 className="section-title mb-4">Aging Analysis</h3>
        <div className="flex items-end justify-center gap-6 py-8">
          {(buckets.length > 0 ? buckets : BUCKET_LABELS.map((l) => ({ label: l, amount: 0, count: 0 }))).map((bucket, idx) => {
            const maxAmount = Math.max(...(buckets.length > 0 ? buckets : [{ amount: 1 }]).map((b) => b.amount || 1));
            const height = Math.max(20, ((bucket.amount || 0) / maxAmount) * 200);
            return (
              <div key={idx} className="flex flex-col items-center gap-2">
                <span className="text-sm font-medium text-surface-900">{formatCurrency(bucket.amount)}</span>
                <div
                  className="w-16 sm:w-20 rounded-t-lg transition-all duration-500"
                  style={{ height: `${height}px`, backgroundColor: AGING_COLORS[idx] || AGING_COLORS[0] }}
                />
                <span className="text-xs text-surface-500 text-center">{bucket.label || BUCKET_LABELS[idx]}</span>
                <span className="text-xs text-surface-400">{bucket.count || 0} invoices</span>
              </div>
            );
          })}
        </div>
        <div className="text-center mt-4 pt-4 border-t border-surface-100">
          <span className="text-sm text-surface-500">Total Outstanding: </span>
          <span className="text-lg font-semibold text-surface-900">{formatCurrency(totalOutstanding)}</span>
        </div>
      </div>
    </div>
  );
}
