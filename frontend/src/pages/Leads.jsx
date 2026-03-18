import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import toast from 'react-hot-toast';
import {
  PlusIcon,
  MagnifyingGlassIcon,
  UserGroupIcon,
  PencilSquareIcon,
  TrashIcon,
  ArrowRightCircleIcon,
} from '@heroicons/react/24/outline';
import { format } from 'date-fns';
import api from '../services/api';
import DataTable from '../components/common/DataTable';
import Modal from '../components/common/Modal';
import StatusBadge from '../components/common/StatusBadge';
import LoadingSpinner from '../components/common/LoadingSpinner';

const leadsAPI = {
  list: (params) => api.get('/leads', { params }),
  create: (data) => api.post('/leads', data),
  update: (id, data) => api.put(`/leads/${id}`, data),
  delete: (id) => api.delete(`/leads/${id}`),
  pipeline: () => api.get('/leads/pipeline'),
  convert: (id) => api.post(`/leads/${id}/convert`),
};

const STATUS_OPTIONS = [
  { value: '', label: 'All Statuses' },
  { value: 'new', label: 'New' },
  { value: 'contacted', label: 'Contacted' },
  { value: 'qualified', label: 'Qualified' },
  { value: 'proposal', label: 'Proposal' },
  { value: 'negotiation', label: 'Negotiation' },
  { value: 'won', label: 'Won' },
  { value: 'lost', label: 'Lost' },
];

const SOURCE_OPTIONS = [
  { value: '', label: 'All Sources' },
  { value: 'website', label: 'Website' },
  { value: 'referral', label: 'Referral' },
  { value: 'social_media', label: 'Social Media' },
  { value: 'cold_call', label: 'Cold Call' },
  { value: 'email', label: 'Email' },
  { value: 'advertisement', label: 'Advertisement' },
  { value: 'other', label: 'Other' },
];

const SOURCE_COLORS = {
  website: 'bg-blue-50 text-blue-700 ring-blue-300',
  referral: 'bg-emerald-50 text-emerald-700 ring-emerald-300',
  social_media: 'bg-pink-50 text-pink-700 ring-pink-300',
  cold_call: 'bg-amber-50 text-amber-700 ring-amber-300',
  email: 'bg-indigo-50 text-indigo-700 ring-indigo-300',
  advertisement: 'bg-purple-50 text-purple-700 ring-purple-300',
  other: 'bg-surface-100 text-surface-700 ring-surface-300',
};

const PIPELINE_COLORS = {
  new: 'from-blue-500 to-blue-600',
  contacted: 'from-cyan-500 to-cyan-600',
  qualified: 'from-emerald-500 to-emerald-600',
  proposal: 'from-amber-500 to-amber-600',
  negotiation: 'from-orange-500 to-orange-600',
  won: 'from-green-500 to-green-600',
  lost: 'from-red-500 to-red-600',
};

export default function Leads() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [source, setSource] = useState('');
  const [page, setPage] = useState(1);
  const [showModal, setShowModal] = useState(false);
  const [editingLead, setEditingLead] = useState(null);
  const pageSize = 15;

  const { register, handleSubmit, reset, formState: { errors } } = useForm();

  const { data, isPending } = useQuery({
    queryKey: ['leads', { search, status, source, page, pageSize }],
    queryFn: () =>
      leadsAPI.list({
        search: search || undefined,
        status: status || undefined,
        source: source || undefined,
        page,
        limit: pageSize,
      }),
    select: (res) => res.data,
    keepPreviousData: true,
  });

  const { data: pipelineData } = useQuery({
    queryKey: ['leads-pipeline'],
    queryFn: () => leadsAPI.pipeline(),
    select: (res) => res.data,
  });

  const createMutation = useMutation({
    mutationFn: (data) => leadsAPI.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['leads'] });
      queryClient.invalidateQueries({ queryKey: ['leads-pipeline'] });
      toast.success('Lead created');
      closeModal();
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to create lead'),
  });

  const updateMutation = useMutation({
    mutationFn: (data) => leadsAPI.update(editingLead.id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['leads'] });
      queryClient.invalidateQueries({ queryKey: ['leads-pipeline'] });
      toast.success('Lead updated');
      closeModal();
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to update lead'),
  });

  const deleteMutation = useMutation({
    mutationFn: (id) => leadsAPI.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['leads'] });
      queryClient.invalidateQueries({ queryKey: ['leads-pipeline'] });
      toast.success('Lead deleted');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to delete lead'),
  });

  const convertMutation = useMutation({
    mutationFn: (id) => leadsAPI.convert(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['leads'] });
      queryClient.invalidateQueries({ queryKey: ['leads-pipeline'] });
      queryClient.invalidateQueries({ queryKey: ['clients'] });
      toast.success('Lead converted to client successfully');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to convert lead'),
  });

  const leads = data?.items || [];
  const total = data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', {
      style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 0,
    }).format(amount || 0);

  const pipelineStages = pipelineData?.stages || pipelineData || [];

  const openCreateModal = () => {
    setEditingLead(null);
    reset({
      name: '',
      email: '',
      phone: '',
      company_name: '',
      source: 'website',
      status: 'new',
      expected_value: '',
      notes: '',
      follow_up_date: '',
    });
    setShowModal(true);
  };

  const openEditModal = (lead) => {
    setEditingLead(lead);
    reset({
      name: lead.name || '',
      email: lead.email || '',
      phone: lead.phone || '',
      company_name: lead.company_name || '',
      source: lead.source || 'website',
      status: lead.status || 'new',
      expected_value: lead.expected_value || '',
      notes: lead.notes || '',
      follow_up_date: lead.follow_up_date ? lead.follow_up_date.split('T')[0] : '',
    });
    setShowModal(true);
  };

  const closeModal = () => {
    setShowModal(false);
    setEditingLead(null);
    reset();
  };

  const onSubmit = (formData) => {
    const payload = {
      ...formData,
      expected_value: formData.expected_value ? parseFloat(formData.expected_value) : null,
      follow_up_date: formData.follow_up_date || null,
    };
    if (editingLead) {
      updateMutation.mutate(payload);
    } else {
      createMutation.mutate(payload);
    }
  };

  const isSaving = createMutation.isPending || updateMutation.isPending;

  const columns = [
    {
      key: 'name',
      header: 'Name',
      render: (val, row) => (
        <div>
          <p className="font-medium text-surface-900">{val}</p>
          {row.company_name && <p className="text-xs text-surface-400">{row.company_name}</p>}
        </div>
      ),
    },
    {
      key: 'company_name',
      header: 'Company',
      render: (val) => <span className="text-surface-600">{val || '-'}</span>,
    },
    {
      key: 'source',
      header: 'Source',
      render: (val) => {
        const style = SOURCE_COLORS[val] || SOURCE_COLORS.other;
        return (
          <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ring-1 ring-inset ${style}`}>
            {val ? val.charAt(0).toUpperCase() + val.slice(1).replace(/_/g, ' ') : '-'}
          </span>
        );
      },
    },
    {
      key: 'status',
      header: 'Status',
      render: (val) => <StatusBadge status={val} />,
    },
    {
      key: 'expected_value',
      header: 'Expected Value',
      render: (val) => <span className="font-semibold">{val ? formatCurrency(val) : '-'}</span>,
    },
    {
      key: 'follow_up_date',
      header: 'Follow Up',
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
        <div className="flex items-center gap-1">
          <button
            onClick={(e) => { e.stopPropagation(); openEditModal(row); }}
            className="p-1.5 rounded-lg text-surface-400 hover:text-brand-600 hover:bg-brand-50 transition-colors"
            title="Edit"
          >
            <PencilSquareIcon className="h-4 w-4" />
          </button>
          {row.status !== 'won' && row.status !== 'lost' && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                if (window.confirm(`Convert "${row.name}" to a client?`)) convertMutation.mutate(row.id);
              }}
              className="p-1.5 rounded-lg text-surface-400 hover:text-emerald-600 hover:bg-emerald-50 transition-colors"
              title="Convert to Client"
            >
              <ArrowRightCircleIcon className="h-4 w-4" />
            </button>
          )}
          <button
            onClick={(e) => {
              e.stopPropagation();
              if (window.confirm(`Delete "${row.name}"?`)) deleteMutation.mutate(row.id);
            }}
            className="p-1.5 rounded-lg text-surface-400 hover:text-red-600 hover:bg-red-50 transition-colors"
            title="Delete"
          >
            <TrashIcon className="h-4 w-4" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="page-header">
        <div>
          <h1 className="page-title">Leads / CRM</h1>
          <p className="mt-1 text-sm text-surface-500">Manage your sales pipeline and leads</p>
        </div>
        <button onClick={openCreateModal} className="btn-primary gap-2">
          <PlusIcon className="h-4 w-4" />
          Add Lead
        </button>
      </div>

      {/* Pipeline Summary */}
      {Array.isArray(pipelineStages) && pipelineStages.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
          {pipelineStages.map((stage) => (
            <div key={stage.status} className="card p-4 hover:shadow-card-hover transition-all duration-200">
              <div className="flex items-center gap-2 mb-2">
                <div className={`h-2 w-2 rounded-full bg-gradient-to-r ${PIPELINE_COLORS[stage.status] || 'from-surface-400 to-surface-500'}`} />
                <span className="text-xs font-semibold text-surface-500 uppercase tracking-wide">
                  {stage.status ? stage.status.charAt(0).toUpperCase() + stage.status.slice(1) : '-'}
                </span>
              </div>
              <p className="text-2xl font-bold text-surface-900">{stage.count || 0}</p>
              <p className="text-xs text-surface-400 mt-0.5">{formatCurrency(stage.expected_value || stage.total_value || 0)}</p>
            </div>
          ))}
        </div>
      )}

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <MagnifyingGlassIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-surface-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
              placeholder="Search leads..."
              className="input-field pl-9"
            />
          </div>
          <select
            value={status}
            onChange={(e) => { setStatus(e.target.value); setPage(1); }}
            className="input-field sm:w-40"
          >
            {STATUS_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
          <select
            value={source}
            onChange={(e) => { setSource(e.target.value); setPage(1); }}
            className="input-field sm:w-40"
          >
            {SOURCE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
          {(search || status || source) && (
            <button
              type="button"
              onClick={() => { setSearch(''); setStatus(''); setSource(''); setPage(1); }}
              className="btn-ghost text-sm"
            >
              Clear
            </button>
          )}
        </div>
      </div>

      <DataTable
        columns={columns}
        data={leads}
        isLoading={isPending}
        emptyMessage="No leads found"
        emptyIcon={UserGroupIcon}
        onRowClick={openEditModal}
        pagination={total > 0 ? { page, pageSize, total, totalPages } : null}
        onPageChange={(p) => setPage(p)}
      />

      <Modal isOpen={showModal} onClose={closeModal} title={editingLead ? 'Edit Lead' : 'Add Lead'} size="lg">
        <form onSubmit={handleSubmit(onSubmit)}>
          <div className="px-6 py-4 space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="input-label">Name *</label>
                <input
                  type="text"
                  className={`input-field ${errors.name ? 'border-red-300' : ''}`}
                  placeholder="Contact name"
                  {...register('name', { required: 'Name is required' })}
                />
                {errors.name && <p className="input-error">{errors.name.message}</p>}
              </div>
              <div>
                <label className="input-label">Company Name</label>
                <input
                  type="text"
                  className="input-field"
                  placeholder="Company"
                  {...register('company_name')}
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="input-label">Email</label>
                <input
                  type="email"
                  className="input-field"
                  placeholder="email@example.com"
                  {...register('email')}
                />
              </div>
              <div>
                <label className="input-label">Phone</label>
                <input
                  type="text"
                  className="input-field"
                  placeholder="+91 9876543210"
                  {...register('phone')}
                />
              </div>
            </div>
            <div className="grid grid-cols-3 gap-4">
              <div>
                <label className="input-label">Source</label>
                <select className="input-field" {...register('source')}>
                  {SOURCE_OPTIONS.filter((o) => o.value).map((opt) => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="input-label">Status</label>
                <select className="input-field" {...register('status')}>
                  {STATUS_OPTIONS.filter((o) => o.value).map((opt) => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="input-label">Expected Value</label>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  className="input-field"
                  placeholder="0.00"
                  {...register('expected_value')}
                />
              </div>
            </div>
            <div>
              <label className="input-label">Follow Up Date</label>
              <input
                type="date"
                className="input-field"
                {...register('follow_up_date')}
              />
            </div>
            <div>
              <label className="input-label">Notes</label>
              <textarea
                rows={3}
                className="input-field resize-none"
                placeholder="Additional notes about this lead..."
                {...register('notes')}
              />
            </div>
          </div>
          <div className="px-6 py-4 border-t border-surface-100 flex justify-end gap-3">
            <button type="button" onClick={closeModal} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={isSaving} className="btn-primary gap-2">
              {isSaving && <LoadingSpinner size="sm" />}
              {editingLead ? 'Update' : 'Create'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
