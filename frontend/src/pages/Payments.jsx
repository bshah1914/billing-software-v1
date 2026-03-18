import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, keepPreviousData } from '@tanstack/react-query';
import {
  MagnifyingGlassIcon,
  CreditCardIcon,
  FunnelIcon,
} from '@heroicons/react/24/outline';
import { format } from 'date-fns';
import { paymentsAPI } from '../services/api';
import DataTable from '../components/common/DataTable';

const METHOD_OPTIONS = [
  { value: '', label: 'All Methods' },
  { value: 'cash', label: 'Cash' },
  { value: 'bank_transfer', label: 'Bank Transfer' },
  { value: 'upi', label: 'UPI' },
  { value: 'card', label: 'Card' },
  { value: 'cheque', label: 'Cheque' },
  { value: 'other', label: 'Other' },
];

export default function Payments() {
  const navigate = useNavigate();
  const [method, setMethod] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [page, setPage] = useState(1);
  const [showFilters, setShowFilters] = useState(false);
  const pageSize = 15;

  const { data, isPending } = useQuery({
    queryKey: ['payments', { method, dateFrom, dateTo, page, pageSize }],
    queryFn: () =>
      paymentsAPI.list({
        payment_method: method || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        page,
        page_size: pageSize,
      }),
    select: (res) => res.data,
    placeholderData: keepPreviousData,
  });

  const payments = data?.items || [];
  const total = data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 2 }).format(amount || 0);

  const clearFilters = () => {
    setMethod('');
    setDateFrom('');
    setDateTo('');
    setPage(1);
  };

  const columns = [
    {
      key: 'payment_date',
      header: 'Date',
      render: (val) => (
        <span className="text-surface-700">
          {val ? format(new Date(val + 'T00:00:00'), 'dd MMM yyyy') : '-'}
        </span>
      ),
    },
    {
      key: 'invoice_number',
      header: 'Invoice',
      render: (val, row) => (
        <button
          onClick={(e) => { e.stopPropagation(); navigate(`/invoices/${row.invoice_id}`); }}
          className="font-medium text-brand-600 hover:text-brand-700 hover:underline"
        >
          {val || '-'}
        </button>
      ),
    },
    {
      key: 'client_name',
      header: 'Client',
      render: (val) => <span className="text-surface-700">{val || '-'}</span>,
    },
    {
      key: 'amount',
      header: 'Amount',
      render: (val) => <span className="font-semibold text-emerald-600">{formatCurrency(val)}</span>,
    },
    {
      key: 'payment_method',
      header: 'Method',
      render: (val) => (
        <span className="inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium bg-brand-50 text-brand-700 capitalize">
          {(val || '').replace('_', ' ')}
        </span>
      ),
    },
    {
      key: 'reference',
      header: 'Reference',
      render: (val) => (
        <span className="text-surface-500 font-mono text-xs">{val || '-'}</span>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="page-header">
        <div>
          <h1 className="page-title">Payments</h1>
          <p className="mt-1 text-sm text-surface-500">Track all payment transactions</p>
        </div>
      </div>

      <div className="card p-4">
        <div className="flex flex-col sm:flex-row gap-3">
          <select
            value={method}
            onChange={(e) => { setMethod(e.target.value); setPage(1); }}
            className="input-field sm:w-44"
          >
            {METHOD_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => setShowFilters(!showFilters)}
            className={`btn-secondary gap-2 ${showFilters ? 'bg-brand-50 border-brand-200 text-brand-700' : ''}`}
          >
            <FunnelIcon className="h-4 w-4" />
            Filters
          </button>
          {(method || dateFrom || dateTo) && (
            <button onClick={clearFilters} className="btn-ghost text-sm">Clear</button>
          )}
        </div>

        {showFilters && (
          <div className="mt-3 pt-3 border-t border-surface-100 flex flex-wrap gap-3 animate-fade-in">
            <div>
              <label className="input-label">From Date</label>
              <input
                type="date"
                value={dateFrom}
                onChange={(e) => { setDateFrom(e.target.value); setPage(1); }}
                className="input-field"
              />
            </div>
            <div>
              <label className="input-label">To Date</label>
              <input
                type="date"
                value={dateTo}
                onChange={(e) => { setDateTo(e.target.value); setPage(1); }}
                className="input-field"
              />
            </div>
          </div>
        )}
      </div>

      <DataTable
        columns={columns}
        data={payments}
        isLoading={isPending}
        emptyMessage="No payments found"
        emptyIcon={CreditCardIcon}
        pagination={total > 0 ? { page, pageSize, total, totalPages } : null}
        onPageChange={(p) => setPage(p)}
      />
    </div>
  );
}
