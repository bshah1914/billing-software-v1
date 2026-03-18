import React, { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import {
  PlusIcon,
  MagnifyingGlassIcon,
  UsersIcon,
  TrashIcon,
  PencilSquareIcon,
  TableCellsIcon,
  Squares2X2Icon,
  EnvelopeIcon,
  PhoneIcon,
  CurrencyRupeeIcon,
  DocumentTextIcon,
  BuildingOfficeIcon,
  XMarkIcon,
} from '@heroicons/react/24/outline';
import { clientsAPI } from '../services/api';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';

export default function Clients() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [viewMode, setViewMode] = useState(() => localStorage.getItem('clients_view') || 'cards');
  const [activeFilter, setActiveFilter] = useState('all');
  const pageSize = 15;

  const { data, isLoading, isPending } = useQuery({
    queryKey: ['clients', { search, page, pageSize }],
    queryFn: () => clientsAPI.list({ search: search || undefined, page, limit: pageSize }),
    select: (res) => res.data,
    keepPreviousData: true,
  });

  const deleteMutation = useMutation({
    mutationFn: (id) => clientsAPI.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['clients'] });
      toast.success('Client deleted');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to delete client'),
  });

  const clients = data?.items || [];
  const total = data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  // Compute stats
  const stats = useMemo(() => {
    const totalRevenue = clients.reduce((sum, c) => sum + (c.total_revenue || 0), 0);
    const activeThisMonth = clients.filter((c) => {
      if (!c.last_invoice_date) return false;
      const d = new Date(c.last_invoice_date);
      const now = new Date();
      return d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear();
    }).length;
    return { totalRevenue, activeThisMonth };
  }, [clients]);

  // Filter
  const filteredClients = useMemo(() => {
    if (activeFilter === 'all') return clients;
    if (activeFilter === 'active') {
      return clients.filter((c) => (c.invoices_count || 0) > 0);
    }
    if (activeFilter === 'no_invoices') {
      return clients.filter((c) => (c.invoices_count || 0) === 0);
    }
    return clients;
  }, [clients, activeFilter]);

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(amount || 0);

  const setView = (mode) => {
    setViewMode(mode);
    localStorage.setItem('clients_view', mode);
  };

  const filterChips = [
    { key: 'all', label: 'All Clients', count: total },
    { key: 'active', label: 'With Invoices', count: clients.filter((c) => (c.invoices_count || 0) > 0).length },
    { key: 'no_invoices', label: 'No Invoices', count: clients.filter((c) => (c.invoices_count || 0) === 0).length },
  ];

  const columns = [
    {
      key: 'name',
      header: 'Client',
      render: (val, row) => (
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-brand-400 to-purple-500 flex items-center justify-center flex-shrink-0">
            <span className="text-sm font-bold text-white">{(val || 'C').charAt(0).toUpperCase()}</span>
          </div>
          <div>
            <p className="font-semibold text-surface-900">{val}</p>
            {row.company_name && <p className="text-xs text-surface-400">{row.company_name}</p>}
          </div>
        </div>
      ),
    },
    {
      key: 'email',
      header: 'Email',
      render: (val) => (
        <span className="text-surface-600 text-sm">{val || '-'}</span>
      ),
    },
    {
      key: 'phone',
      header: 'Phone',
      render: (val) => <span className="text-surface-600 text-sm">{val || '-'}</span>,
    },
    {
      key: 'total_revenue',
      header: 'Revenue',
      render: (val) => (
        <span className={`font-semibold text-sm font-mono ${val > 0 ? 'text-emerald-600' : 'text-surface-400'}`}>
          {formatCurrency(val)}
        </span>
      ),
    },
    {
      key: 'invoices_count',
      header: 'Invoices',
      render: (val) => (
        <span className="inline-flex items-center justify-center h-6 min-w-[24px] px-2 rounded-full bg-brand-50 text-brand-600 text-xs font-semibold">
          {val || 0}
        </span>
      ),
    },
    {
      key: 'actions',
      header: '',
      sortable: false,
      render: (_, row) => (
        <div className="flex items-center gap-1">
          <button
            onClick={(e) => { e.stopPropagation(); navigate(`/clients/${row.id}/edit`); }}
            className="p-1.5 rounded-lg text-surface-400 hover:text-brand-600 hover:bg-brand-50 transition-colors"
          >
            <PencilSquareIcon className="h-4 w-4" />
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              if (window.confirm(`Delete "${row.name}"?`)) deleteMutation.mutate(row.id);
            }}
            className="p-1.5 rounded-lg text-surface-400 hover:text-red-600 hover:bg-red-50 transition-colors"
          >
            <TrashIcon className="h-4 w-4" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* ===== PAGE HEADER ===== */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="page-title flex items-center gap-2">
            <div className="h-10 w-10 rounded-2xl bg-gradient-to-br from-brand-500 to-purple-600 flex items-center justify-center">
              <UsersIcon className="h-5 w-5 text-white" />
            </div>
            Clients
          </h1>
          <p className="mt-1 text-sm text-surface-500 ml-12">Manage your client directory</p>
        </div>
        <button
          onClick={() => navigate('/clients/new')}
          className="btn-primary gap-2 px-6 py-2.5 text-sm font-semibold shadow-purple hover:shadow-lg transition-all"
        >
          <PlusIcon className="h-5 w-5" />
          Add Client
        </button>
      </div>

      {/* ===== STAT CARDS ===== */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="card rounded-2xl p-5 hover:shadow-purple transition-shadow border-l-4 border-brand-500">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-[11px] font-bold text-surface-400 uppercase tracking-wider">Total Clients</p>
              <p className="text-3xl font-bold text-surface-900 mt-1">{total}</p>
            </div>
            <div className="h-12 w-12 rounded-2xl bg-brand-50 flex items-center justify-center">
              <UsersIcon className="h-6 w-6 text-brand-500" />
            </div>
          </div>
        </div>
        <div className="card rounded-2xl p-5 hover:shadow-purple transition-shadow border-l-4 border-emerald-500">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-[11px] font-bold text-surface-400 uppercase tracking-wider">Total Revenue</p>
              <p className="text-3xl font-bold text-surface-900 mt-1">{formatCurrency(stats.totalRevenue)}</p>
            </div>
            <div className="h-12 w-12 rounded-2xl bg-emerald-50 flex items-center justify-center">
              <CurrencyRupeeIcon className="h-6 w-6 text-emerald-500" />
            </div>
          </div>
        </div>
        <div className="card rounded-2xl p-5 hover:shadow-purple transition-shadow border-l-4 border-purple-500">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-[11px] font-bold text-surface-400 uppercase tracking-wider">Active This Month</p>
              <p className="text-3xl font-bold text-surface-900 mt-1">{stats.activeThisMonth}</p>
            </div>
            <div className="h-12 w-12 rounded-2xl bg-purple-50 flex items-center justify-center">
              <DocumentTextIcon className="h-6 w-6 text-purple-500" />
            </div>
          </div>
        </div>
      </div>

      {/* ===== SEARCH + FILTER + VIEW TOGGLE ===== */}
      <div className="card rounded-2xl p-4">
        <div className="flex flex-col sm:flex-row gap-4">
          {/* Search */}
          <div className="relative flex-1">
            <MagnifyingGlassIcon className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-surface-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
              placeholder="Search clients by name, email, phone..."
              className="input-field pl-10 pr-10"
            />
            {search && (
              <button
                onClick={() => { setSearch(''); setPage(1); }}
                className="absolute right-3 top-1/2 -translate-y-1/2 p-0.5 rounded-full hover:bg-surface-100 transition-colors"
              >
                <XMarkIcon className="h-4 w-4 text-surface-400" />
              </button>
            )}
          </div>

          {/* View Toggle */}
          <div className="flex items-center gap-1 bg-surface-100 p-1 rounded-xl">
            <button
              onClick={() => setView('cards')}
              className={`p-2 rounded-lg transition-all ${viewMode === 'cards' ? 'bg-white text-brand-600 shadow-sm' : 'text-surface-400 hover:text-surface-600'}`}
              title="Card View"
            >
              <Squares2X2Icon className="h-4 w-4" />
            </button>
            <button
              onClick={() => setView('table')}
              className={`p-2 rounded-lg transition-all ${viewMode === 'table' ? 'bg-white text-brand-600 shadow-sm' : 'text-surface-400 hover:text-surface-600'}`}
              title="Table View"
            >
              <TableCellsIcon className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Filter Chips */}
        <div className="flex items-center gap-2 mt-3 flex-wrap">
          {filterChips.map((chip) => (
            <button
              key={chip.key}
              onClick={() => setActiveFilter(chip.key)}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium transition-all ${
                activeFilter === chip.key
                  ? 'bg-brand-500 text-white shadow-sm'
                  : 'bg-surface-100 text-surface-600 hover:bg-surface-200'
              }`}
            >
              {chip.label}
              <span className={`inline-flex items-center justify-center h-4 min-w-[16px] px-1 rounded-full text-[10px] font-bold ${
                activeFilter === chip.key ? 'bg-white/20 text-white' : 'bg-surface-200 text-surface-500'
              }`}>
                {chip.count}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* ===== LOADING ===== */}
      {isLoading && (
        <div className="flex items-center justify-center py-20">
          <LoadingSpinner size="lg" />
        </div>
      )}

      {/* ===== CARD VIEW ===== */}
      {!isLoading && viewMode === 'cards' && (
        <>
          {filteredClients.length === 0 ? (
            <div className="card rounded-2xl">
              <div className="flex flex-col items-center justify-center py-20 text-surface-400">
                <div className="h-16 w-16 rounded-2xl bg-brand-50 flex items-center justify-center mb-4">
                  <UsersIcon className="h-8 w-8 text-brand-400" />
                </div>
                <p className="text-sm font-medium text-surface-500">No clients found</p>
                <p className="text-xs text-surface-400 mt-1">Get started by adding your first client</p>
              </div>
            </div>
          ) : (
            <div className={`grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 ${isPending ? 'opacity-60' : ''}`}>
              {filteredClients.map((client) => (
                <div
                  key={client.id}
                  onClick={() => navigate(`/clients/${client.id}/edit`)}
                  className="card rounded-2xl p-5 cursor-pointer hover:shadow-purple hover:border-brand-200 border border-transparent transition-all group"
                >
                  {/* Client header */}
                  <div className="flex items-start gap-3 mb-4">
                    <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-brand-400 to-purple-500 flex items-center justify-center flex-shrink-0 group-hover:scale-105 transition-transform">
                      <span className="text-lg font-bold text-white">
                        {(client.name || 'C').charAt(0).toUpperCase()}
                      </span>
                    </div>
                    <div className="flex-1 min-w-0">
                      <h3 className="font-bold text-surface-900 truncate group-hover:text-brand-600 transition-colors">
                        {client.name}
                      </h3>
                      {client.company_name && (
                        <p className="text-xs text-surface-400 truncate flex items-center gap-1 mt-0.5">
                          <BuildingOfficeIcon className="h-3 w-3 flex-shrink-0" />
                          {client.company_name}
                        </p>
                      )}
                    </div>
                    {/* Revenue badge */}
                    <div className={`px-2.5 py-1 rounded-xl text-xs font-bold ${
                      (client.total_revenue || 0) > 0
                        ? 'bg-emerald-50 text-emerald-600'
                        : 'bg-surface-50 text-surface-400'
                    }`}>
                      {formatCurrency(client.total_revenue)}
                    </div>
                  </div>

                  {/* Contact details */}
                  <div className="space-y-2 mb-4">
                    {client.email && (
                      <div className="flex items-center gap-2 text-xs text-surface-500">
                        <EnvelopeIcon className="h-3.5 w-3.5 text-surface-300 flex-shrink-0" />
                        <span className="truncate">{client.email}</span>
                      </div>
                    )}
                    {client.phone && (
                      <div className="flex items-center gap-2 text-xs text-surface-500">
                        <PhoneIcon className="h-3.5 w-3.5 text-surface-300 flex-shrink-0" />
                        <span>{client.phone}</span>
                      </div>
                    )}
                  </div>

                  {/* Footer */}
                  <div className="flex items-center justify-between pt-3 border-t border-surface-100">
                    <div className="flex items-center gap-1.5">
                      <DocumentTextIcon className="h-3.5 w-3.5 text-brand-400" />
                      <span className="text-xs font-medium text-surface-500">
                        {client.invoices_count || 0} invoice{(client.invoices_count || 0) !== 1 ? 's' : ''}
                      </span>
                    </div>
                    {client.last_invoice_date && (
                      <span className="text-[11px] text-surface-400">
                        Last: {new Date(client.last_invoice_date).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}
                      </span>
                    )}
                  </div>

                  {/* Hover action icons */}
                  <div className="flex items-center gap-1 mt-3 opacity-0 group-hover:opacity-100 transition-opacity">
                    <button
                      onClick={(e) => { e.stopPropagation(); navigate(`/clients/${client.id}/edit`); }}
                      className="flex-1 flex items-center justify-center gap-1.5 py-1.5 rounded-lg text-xs font-medium text-brand-600 bg-brand-50 hover:bg-brand-100 transition-colors"
                    >
                      <PencilSquareIcon className="h-3.5 w-3.5" /> Edit
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        if (window.confirm(`Delete "${client.name}"?`)) deleteMutation.mutate(client.id);
                      }}
                      className="flex-1 flex items-center justify-center gap-1.5 py-1.5 rounded-lg text-xs font-medium text-red-600 bg-red-50 hover:bg-red-100 transition-colors"
                    >
                      <TrashIcon className="h-3.5 w-3.5" /> Delete
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Pagination for cards */}
          {total > pageSize && (
            <div className="flex items-center justify-center gap-2 pt-2">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page <= 1}
                className="px-4 py-2 rounded-xl text-sm font-medium text-surface-600 bg-white border border-surface-200 hover:bg-surface-50 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
              >
                Previous
              </button>
              <span className="text-sm text-surface-500">
                Page <span className="font-semibold text-surface-700">{page}</span> of <span className="font-semibold text-surface-700">{totalPages}</span>
              </span>
              <button
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                disabled={page >= totalPages}
                className="px-4 py-2 rounded-xl text-sm font-medium text-surface-600 bg-white border border-surface-200 hover:bg-surface-50 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
              >
                Next
              </button>
            </div>
          )}
        </>
      )}

      {/* ===== TABLE VIEW ===== */}
      {!isLoading && viewMode === 'table' && (
        <div className={isPending ? 'opacity-60' : ''}>
          <DataTable
            columns={columns}
            data={filteredClients}
            isLoading={false}
            emptyMessage="No clients found"
            emptyIcon={UsersIcon}
            onRowClick={(row) => navigate(`/clients/${row.id}/edit`)}
            pagination={total > 0 ? { page, pageSize, total, totalPages } : null}
            onPageChange={(p) => setPage(p)}
          />
        </div>
      )}
    </div>
  );
}
