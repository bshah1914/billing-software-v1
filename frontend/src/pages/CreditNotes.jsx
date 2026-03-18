import React, { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import {
  PlusIcon,
  MagnifyingGlassIcon,
  FunnelIcon,
  DocumentTextIcon,
  CheckCircleIcon,
} from '@heroicons/react/24/outline';
import { format } from 'date-fns';
import { creditNotesAPI } from '../services/api';
import DataTable from '../components/common/DataTable';
import StatusBadge from '../components/common/StatusBadge';

const STATUS_OPTIONS = [
  { value: '', label: 'All Statuses' },
  { value: 'draft', label: 'Draft' },
  { value: 'issued', label: 'Issued' },
  { value: 'applied', label: 'Applied' },
  { value: 'cancelled', label: 'Cancelled' },
];

export default function CreditNotes() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const [search, setSearch] = useState(searchParams.get('search') || '');
  const [status, setStatus] = useState(searchParams.get('status') || '');
  const [dateFrom, setDateFrom] = useState(searchParams.get('date_from') || '');
  const [dateTo, setDateTo] = useState(searchParams.get('date_to') || '');
  const [page, setPage] = useState(parseInt(searchParams.get('page') || '1', 10));
  const [showFilters, setShowFilters] = useState(false);
  const pageSize = 15;

  const { data, isPending } = useQuery({
    queryKey: ['credit-notes', { search, status, dateFrom, dateTo, page, pageSize }],
    queryFn: () =>
      creditNotesAPI.list({
        search: search || undefined,
        status: status || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        page,
        limit: pageSize,
      }),
    select: (res) => res.data,
    keepPreviousData: true,
  });

  const applyMutation = useMutation({
    mutationFn: (id) => creditNotesAPI.apply(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['credit-notes'] });
      toast.success('Credit note applied successfully');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to apply credit note'),
  });

  const creditNotes = data?.items || [];
  const total = data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', {
      style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 0,
    }).format(amount || 0);

  const handleSearch = (e) => {
    e.preventDefault();
    setPage(1);
    setSearchParams({ search, status, date_from: dateFrom, date_to: dateTo, page: '1' });
  };

  const clearFilters = () => {
    setSearch('');
    setStatus('');
    setDateFrom('');
    setDateTo('');
    setPage(1);
    setSearchParams({});
  };

  const columns = [
    {
      key: 'credit_note_number',
      header: 'Credit Note',
      render: (val) => <p className="font-medium text-surface-900">{val}</p>,
    },
    {
      key: 'client_name',
      header: 'Client',
      render: (val) => <span className="text-surface-700">{val}</span>,
    },
    {
      key: 'invoice_number',
      header: 'Invoice',
      render: (val, row) => (
        val ? (
          <button
            onClick={(e) => {
              e.stopPropagation();
              if (row.invoice_id) navigate(`/invoices/${row.invoice_id}`);
            }}
            className="text-brand-600 hover:text-brand-700 font-medium text-sm underline"
          >
            {val}
          </button>
        ) : (
          <span className="text-surface-400">-</span>
        )
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (val) => <StatusBadge status={val} />,
    },
    {
      key: 'total_amount',
      header: 'Amount',
      render: (val) => <span className="font-semibold">{formatCurrency(val)}</span>,
    },
    {
      key: 'issue_date',
      header: 'Issue Date',
      render: (val) => (
        <span className="text-surface-500">
          {val ? format(new Date(val), 'dd MMM yyyy') : '-'}
        </span>
      ),
    },
    {
      key: 'actions',
      header: '',
      sortable: false,
      render: (_, row) => (
        <div className="flex items-center gap-2">
          <button
            onClick={(e) => {
              e.stopPropagation();
              navigate(`/credit-notes/${row.id}/edit`);
            }}
            className="text-xs font-medium text-brand-600 hover:text-brand-700"
          >
            Edit
          </button>
          {row.status !== 'applied' && row.status !== 'cancelled' && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                applyMutation.mutate(row.id);
              }}
              disabled={applyMutation.isPending}
              className="text-xs font-medium text-green-600 hover:text-green-700 flex items-center gap-1"
            >
              <CheckCircleIcon className="h-3 w-3" />
              Apply
            </button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="page-header">
        <div>
          <h1 className="page-title">Credit Notes</h1>
          <p className="mt-1 text-sm text-surface-500">Issue and manage credit notes against invoices</p>
        </div>
        <button onClick={() => navigate('/credit-notes/new')} className="btn-primary gap-2">
          <PlusIcon className="h-4 w-4" />
          New Credit Note
        </button>
      </div>

      <div className="card rounded-2xl p-4">
        <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <MagnifyingGlassIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-surface-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by credit note number, client..."
              className="input-field pl-9"
            />
          </div>
          <select
            value={status}
            onChange={(e) => { setStatus(e.target.value); setPage(1); }}
            className="input-field sm:w-44"
          >
            {STATUS_OPTIONS.map((opt) => (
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
          {(search || status || dateFrom || dateTo) && (
            <button type="button" onClick={clearFilters} className="btn-ghost text-sm">
              Clear
            </button>
          )}
        </form>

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
        data={creditNotes}
        isLoading={isPending}
        emptyMessage="No credit notes found"
        emptyIcon={DocumentTextIcon}
        onRowClick={(row) => navigate(`/credit-notes/${row.id}/edit`)}
        pagination={
          total > 0
            ? { page, pageSize, total, totalPages }
            : null
        }
        onPageChange={(p) => setPage(p)}
      />
    </div>
  );
}
