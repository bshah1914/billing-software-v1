import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  PlusIcon,
  MagnifyingGlassIcon,
  TruckIcon,
} from '@heroicons/react/24/outline';
import { format } from 'date-fns';
import api from '../services/api';
import DataTable from '../components/common/DataTable';
import StatusBadge from '../components/common/StatusBadge';

const deliveryChallansAPI = {
  list: (params) => api.get('/delivery-challans', { params }),
};

const STATUS_OPTIONS = [
  { value: '', label: 'All Statuses' },
  { value: 'draft', label: 'Draft' },
  { value: 'dispatched', label: 'Dispatched' },
  { value: 'delivered', label: 'Delivered' },
  { value: 'cancelled', label: 'Cancelled' },
];

export default function DeliveryChallans() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const pageSize = 15;

  const { data, isPending } = useQuery({
    queryKey: ['delivery-challans', { search, status, page, pageSize }],
    queryFn: () =>
      deliveryChallansAPI.list({
        search: search || undefined,
        status: status || undefined,
        page,
        limit: pageSize,
      }),
    select: (res) => res.data,
    keepPreviousData: true,
  });

  const challans = data?.items || [];
  const total = data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  const columns = [
    {
      key: 'challan_number',
      header: 'Challan No.',
      render: (val) => <span className="font-medium text-surface-900">{val}</span>,
    },
    {
      key: 'client_name',
      header: 'Client',
      render: (val) => <span className="text-surface-700">{val || '-'}</span>,
    },
    {
      key: 'status',
      header: 'Status',
      render: (val) => <StatusBadge status={val} />,
    },
    {
      key: 'dispatch_date',
      header: 'Dispatch Date',
      render: (val) => (
        <span className="text-surface-500">
          {val ? format(new Date(val), 'dd MMM yyyy') : '-'}
        </span>
      ),
    },
    {
      key: 'transport_mode',
      header: 'Transport',
      render: (val) => (
        <span className="text-surface-600 capitalize">{val ? val.replace(/_/g, ' ') : '-'}</span>
      ),
    },
    {
      key: 'tracking_number',
      header: 'Tracking',
      render: (val) => (
        <span className="text-surface-600 font-mono text-xs">{val || '-'}</span>
      ),
    },
    {
      key: 'actions',
      header: '',
      sortable: false,
      render: (_, row) => (
        <button
          onClick={(e) => {
            e.stopPropagation();
            navigate(`/delivery-challans/${row.id}`);
          }}
          className="text-xs font-medium text-brand-600 hover:text-brand-700"
        >
          View
        </button>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="page-header">
        <div>
          <h1 className="page-title">Delivery Challans</h1>
          <p className="mt-1 text-sm text-surface-500">Manage delivery challans and shipments</p>
        </div>
        <button onClick={() => navigate('/delivery-challans/new')} className="btn-primary gap-2">
          <PlusIcon className="h-4 w-4" />
          New Challan
        </button>
      </div>

      <div className="card p-4">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <MagnifyingGlassIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-surface-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
              placeholder="Search by challan number, client..."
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
          {(search || status) && (
            <button
              type="button"
              onClick={() => { setSearch(''); setStatus(''); setPage(1); }}
              className="btn-ghost text-sm"
            >
              Clear
            </button>
          )}
        </div>
      </div>

      <DataTable
        columns={columns}
        data={challans}
        isLoading={isPending}
        emptyMessage="No delivery challans found"
        emptyIcon={TruckIcon}
        onRowClick={(row) => navigate(`/delivery-challans/${row.id}`)}
        pagination={total > 0 ? { page, pageSize, total, totalPages } : null}
        onPageChange={(p) => setPage(p)}
      />
    </div>
  );
}
