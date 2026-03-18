import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import toast from 'react-hot-toast';
import {
  PlusIcon,
  MagnifyingGlassIcon,
  FunnelIcon,
  BanknotesIcon,
  PencilSquareIcon,
  TrashIcon,
  CalendarDaysIcon,
  CurrencyRupeeIcon,
  TagIcon,
} from '@heroicons/react/24/outline';
import { format } from 'date-fns';
import api from '../services/api';
import DataTable from '../components/common/DataTable';
import Modal from '../components/common/Modal';
import LoadingSpinner from '../components/common/LoadingSpinner';

const expensesAPI = {
  list: (params) => api.get('/expenses', { params }),
  create: (data) => api.post('/expenses', data),
  update: (id, data) => api.put(`/expenses/${id}`, data),
  delete: (id) => api.delete(`/expenses/${id}`),
};

const CATEGORY_OPTIONS = [
  { value: '', label: 'All Categories' },
  { value: 'office', label: 'Office' },
  { value: 'travel', label: 'Travel' },
  { value: 'utilities', label: 'Utilities' },
  { value: 'salary', label: 'Salary' },
  { value: 'rent', label: 'Rent' },
  { value: 'marketing', label: 'Marketing' },
  { value: 'software', label: 'Software' },
  { value: 'other', label: 'Other' },
];

const PAYMENT_METHODS = [
  { value: 'cash', label: 'Cash' },
  { value: 'bank_transfer', label: 'Bank Transfer' },
  { value: 'upi', label: 'UPI' },
  { value: 'card', label: 'Card' },
];

const CATEGORY_COLORS = {
  office: 'bg-blue-50 text-blue-700 ring-blue-300',
  travel: 'bg-amber-50 text-amber-700 ring-amber-300',
  utilities: 'bg-emerald-50 text-emerald-700 ring-emerald-300',
  salary: 'bg-purple-50 text-purple-700 ring-purple-300',
  rent: 'bg-red-50 text-red-700 ring-red-300',
  marketing: 'bg-pink-50 text-pink-700 ring-pink-300',
  software: 'bg-indigo-50 text-indigo-700 ring-indigo-300',
  other: 'bg-surface-100 text-surface-700 ring-surface-300',
};

export default function Expenses() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [showFilters, setShowFilters] = useState(false);
  const [page, setPage] = useState(1);
  const [showModal, setShowModal] = useState(false);
  const [editingExpense, setEditingExpense] = useState(null);
  const pageSize = 15;

  const { register, handleSubmit, reset, formState: { errors } } = useForm();

  const { data, isPending } = useQuery({
    queryKey: ['expenses', { search, category, paymentMethod, dateFrom, dateTo, page, pageSize }],
    queryFn: () =>
      expensesAPI.list({
        search: search || undefined,
        category: category || undefined,
        payment_method: paymentMethod || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        page,
        limit: pageSize,
      }),
    select: (res) => res.data,
    keepPreviousData: true,
  });

  const createMutation = useMutation({
    mutationFn: (data) => expensesAPI.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['expenses'] });
      toast.success('Expense created');
      closeModal();
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to create expense'),
  });

  const updateMutation = useMutation({
    mutationFn: (data) => expensesAPI.update(editingExpense.id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['expenses'] });
      toast.success('Expense updated');
      closeModal();
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to update expense'),
  });

  const deleteMutation = useMutation({
    mutationFn: (id) => expensesAPI.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['expenses'] });
      toast.success('Expense deleted');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to delete expense'),
  });

  const expenses = data?.items || [];
  const total = data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', {
      style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 0,
    }).format(amount || 0);

  // Summary calculations
  const totalExpenses = data?.total_amount || expenses.reduce((sum, e) => sum + (e.amount || 0), 0);
  const now = new Date();
  const thisMonthExpenses = data?.this_month_amount || expenses
    .filter((e) => {
      const d = new Date(e.expense_date);
      return d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear();
    })
    .reduce((sum, e) => sum + (e.amount || 0), 0);

  const categoryTotals = {};
  expenses.forEach((e) => {
    categoryTotals[e.category] = (categoryTotals[e.category] || 0) + (e.amount || 0);
  });
  const largestCategory = Object.entries(categoryTotals).sort((a, b) => b[1] - a[1])[0];

  const openCreateModal = () => {
    setEditingExpense(null);
    reset({
      description: '',
      amount: '',
      expense_date: new Date().toISOString().split('T')[0],
      category: 'office',
      payment_method: 'bank_transfer',
      vendor_name: '',
      notes: '',
      is_deductible: false,
    });
    setShowModal(true);
  };

  const openEditModal = (expense) => {
    setEditingExpense(expense);
    reset({
      description: expense.description || '',
      amount: expense.amount || '',
      expense_date: expense.expense_date ? expense.expense_date.split('T')[0] : '',
      category: expense.category || 'office',
      payment_method: expense.payment_method || 'bank_transfer',
      vendor_name: expense.vendor_name || '',
      notes: expense.notes || '',
      is_deductible: expense.is_deductible || false,
    });
    setShowModal(true);
  };

  const closeModal = () => {
    setShowModal(false);
    setEditingExpense(null);
    reset();
  };

  const onSubmit = (formData) => {
    const payload = {
      ...formData,
      amount: parseFloat(formData.amount),
    };
    if (editingExpense) {
      updateMutation.mutate(payload);
    } else {
      createMutation.mutate(payload);
    }
  };

  const clearFilters = () => {
    setSearch('');
    setCategory('');
    setPaymentMethod('');
    setDateFrom('');
    setDateTo('');
    setPage(1);
  };

  const isSaving = createMutation.isPending || updateMutation.isPending;

  const columns = [
    {
      key: 'expense_date',
      header: 'Date',
      render: (val) => (
        <span className="text-surface-500">
          {val ? format(new Date(val), 'dd MMM yyyy') : '-'}
        </span>
      ),
    },
    {
      key: 'description',
      header: 'Description',
      render: (val, row) => (
        <div>
          <p className="font-medium text-surface-900">{val}</p>
          {row.vendor_name && <p className="text-xs text-surface-400">{row.vendor_name}</p>}
        </div>
      ),
    },
    {
      key: 'category',
      header: 'Category',
      render: (val) => {
        const style = CATEGORY_COLORS[val] || CATEGORY_COLORS.other;
        return (
          <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ring-1 ring-inset ${style}`}>
            {val ? val.charAt(0).toUpperCase() + val.slice(1) : '-'}
          </span>
        );
      },
    },
    {
      key: 'amount',
      header: 'Amount',
      render: (val) => <span className="font-semibold">{formatCurrency(val)}</span>,
    },
    {
      key: 'payment_method',
      header: 'Payment',
      render: (val) => (
        <span className="text-surface-600 capitalize">{val ? val.replace(/_/g, ' ') : '-'}</span>
      ),
    },
    {
      key: 'vendor_name',
      header: 'Vendor',
      render: (val) => <span className="text-surface-600">{val || '-'}</span>,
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
          >
            <PencilSquareIcon className="h-4 w-4" />
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              if (window.confirm('Delete this expense?')) deleteMutation.mutate(row.id);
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
    <div className="space-y-4">
      <div className="page-header">
        <div>
          <h1 className="page-title">Expenses</h1>
          <p className="mt-1 text-sm text-surface-500">Track and manage business expenses</p>
        </div>
        <button onClick={openCreateModal} className="btn-primary gap-2">
          <PlusIcon className="h-4 w-4" />
          Add Expense
        </button>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="card p-5 hover:shadow-card-hover transition-all duration-200 group">
          <div className="flex items-start gap-4">
            <div className="p-3 rounded-2xl bg-brand-100 group-hover:scale-105 transition-transform">
              <CurrencyRupeeIcon className="h-5 w-5 text-brand-500" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-[13px] font-medium text-surface-500">Total Expenses</p>
              <p className="mt-1 text-2xl font-bold text-surface-900">{formatCurrency(totalExpenses)}</p>
            </div>
          </div>
        </div>
        <div className="card p-5 hover:shadow-card-hover transition-all duration-200 group">
          <div className="flex items-start gap-4">
            <div className="p-3 rounded-2xl bg-emerald-100 group-hover:scale-105 transition-transform">
              <CalendarDaysIcon className="h-5 w-5 text-emerald-600" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-[13px] font-medium text-surface-500">This Month</p>
              <p className="mt-1 text-2xl font-bold text-surface-900">{formatCurrency(thisMonthExpenses)}</p>
            </div>
          </div>
        </div>
        <div className="card p-5 hover:shadow-card-hover transition-all duration-200 group">
          <div className="flex items-start gap-4">
            <div className="p-3 rounded-2xl bg-amber-100 group-hover:scale-105 transition-transform">
              <TagIcon className="h-5 w-5 text-amber-600" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-[13px] font-medium text-surface-500">Largest Category</p>
              <p className="mt-1 text-2xl font-bold text-surface-900">
                {largestCategory ? largestCategory[0].charAt(0).toUpperCase() + largestCategory[0].slice(1) : '-'}
              </p>
              {largestCategory && (
                <p className="text-xs text-surface-400">{formatCurrency(largestCategory[1])}</p>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <MagnifyingGlassIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-surface-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
              placeholder="Search expenses..."
              className="input-field pl-9"
            />
          </div>
          <select
            value={category}
            onChange={(e) => { setCategory(e.target.value); setPage(1); }}
            className="input-field sm:w-44"
          >
            {CATEGORY_OPTIONS.map((opt) => (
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
          {(search || category || paymentMethod || dateFrom || dateTo) && (
            <button type="button" onClick={clearFilters} className="btn-ghost text-sm">
              Clear
            </button>
          )}
        </div>

        {showFilters && (
          <div className="mt-3 pt-3 border-t border-surface-100 flex flex-wrap gap-3 animate-fade-in">
            <div>
              <label className="input-label">Payment Method</label>
              <select
                value={paymentMethod}
                onChange={(e) => { setPaymentMethod(e.target.value); setPage(1); }}
                className="input-field"
              >
                <option value="">All Methods</option>
                {PAYMENT_METHODS.map((m) => (
                  <option key={m.value} value={m.value}>{m.label}</option>
                ))}
              </select>
            </div>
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
        data={expenses}
        isLoading={isPending}
        emptyMessage="No expenses found"
        emptyIcon={BanknotesIcon}
        onRowClick={openEditModal}
        pagination={total > 0 ? { page, pageSize, total, totalPages } : null}
        onPageChange={(p) => setPage(p)}
      />

      <Modal isOpen={showModal} onClose={closeModal} title={editingExpense ? 'Edit Expense' : 'Add Expense'}>
        <form onSubmit={handleSubmit(onSubmit)}>
          <div className="px-6 py-4 space-y-4">
            <div>
              <label className="input-label">Description *</label>
              <input
                type="text"
                className={`input-field ${errors.description ? 'border-red-300' : ''}`}
                placeholder="e.g., Office supplies from Amazon"
                {...register('description', { required: 'Description is required' })}
              />
              {errors.description && <p className="input-error">{errors.description.message}</p>}
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="input-label">Amount *</label>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  className={`input-field ${errors.amount ? 'border-red-300' : ''}`}
                  placeholder="0.00"
                  {...register('amount', { required: 'Amount is required' })}
                />
                {errors.amount && <p className="input-error">{errors.amount.message}</p>}
              </div>
              <div>
                <label className="input-label">Date *</label>
                <input
                  type="date"
                  className={`input-field ${errors.expense_date ? 'border-red-300' : ''}`}
                  {...register('expense_date', { required: 'Date is required' })}
                />
                {errors.expense_date && <p className="input-error">{errors.expense_date.message}</p>}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="input-label">Category</label>
                <select className="input-field" {...register('category')}>
                  {CATEGORY_OPTIONS.filter((o) => o.value).map((opt) => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="input-label">Payment Method</label>
                <select className="input-field" {...register('payment_method')}>
                  {PAYMENT_METHODS.map((m) => (
                    <option key={m.value} value={m.value}>{m.label}</option>
                  ))}
                </select>
              </div>
            </div>
            <div>
              <label className="input-label">Vendor Name</label>
              <input
                type="text"
                className="input-field"
                placeholder="e.g., Amazon, Swiggy"
                {...register('vendor_name')}
              />
            </div>
            <div>
              <label className="input-label">Notes</label>
              <textarea
                rows={2}
                className="input-field resize-none"
                placeholder="Additional notes..."
                {...register('notes')}
              />
            </div>
            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                id="is_deductible"
                className="h-4 w-4 rounded border-surface-300 text-brand-600 focus:ring-brand-500"
                {...register('is_deductible')}
              />
              <label htmlFor="is_deductible" className="text-sm text-surface-700">
                Tax deductible expense
              </label>
            </div>
          </div>
          <div className="px-6 py-4 border-t border-surface-100 flex justify-end gap-3">
            <button type="button" onClick={closeModal} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={isSaving} className="btn-primary gap-2">
              {isSaving && <LoadingSpinner size="sm" />}
              {editingExpense ? 'Update' : 'Create'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
