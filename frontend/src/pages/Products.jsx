import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import toast from 'react-hot-toast';
import {
  PlusIcon,
  MagnifyingGlassIcon,
  CubeIcon,
  PencilSquareIcon,
  TrashIcon,
} from '@heroicons/react/24/outline';
import { productsAPI } from '../services/api';
import DataTable from '../components/common/DataTable';
import Modal from '../components/common/Modal';
import LoadingSpinner from '../components/common/LoadingSpinner';

const GST_RATES = [
  { value: 0, label: '0%' },
  { value: 5, label: '5%' },
  { value: 12, label: '12%' },
  { value: 18, label: '18%' },
  { value: 28, label: '28%' },
];

export default function Products() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [showModal, setShowModal] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);
  const pageSize = 15;

  const { register, handleSubmit, reset, formState: { errors } } = useForm();

  const { data, isLoading } = useQuery({
    queryKey: ['products', { search, page, pageSize }],
    queryFn: () => productsAPI.list({ search: search || undefined, page, limit: pageSize }),
    select: (res) => res.data,
    keepPreviousData: true,
  });

  const createMutation = useMutation({
    mutationFn: (data) => productsAPI.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['products'] });
      toast.success('Product created');
      closeModal();
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to create product'),
  });

  const updateMutation = useMutation({
    mutationFn: (data) => productsAPI.update(editingProduct.id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['products'] });
      toast.success('Product updated');
      closeModal();
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to update product'),
  });

  const deleteMutation = useMutation({
    mutationFn: (id) => productsAPI.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['products'] });
      toast.success('Product deleted');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to delete product'),
  });

  const products = data?.items || [];
  const total = data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 2 }).format(amount || 0);

  const openCreateModal = () => {
    setEditingProduct(null);
    reset({ name: '', description: '', type: 'service', price: '', unit: 'unit', hsn_sac_code: '', gst_rate: 18 });
    setShowModal(true);
  };

  const openEditModal = (product) => {
    setEditingProduct(product);
    reset({
      name: product.name || '',
      description: product.description || '',
      type: product.type || 'service',
      price: product.price || '',
      unit: product.unit || 'unit',
      hsn_sac_code: product.hsn_sac_code || '',
      gst_rate: product.gst_rate ?? 18,
    });
    setShowModal(true);
  };

  const closeModal = () => {
    setShowModal(false);
    setEditingProduct(null);
    reset();
  };

  const onSubmit = (data) => {
    const payload = { ...data, price: parseFloat(data.price), gst_rate: parseFloat(data.gst_rate) };
    if (editingProduct) {
      updateMutation.mutate(payload);
    } else {
      createMutation.mutate(payload);
    }
  };

  const isSaving = createMutation.isLoading || updateMutation.isLoading;

  const columns = [
    {
      key: 'name',
      header: 'Product',
      render: (val, row) => (
        <div>
          <p className="font-medium text-surface-900">{val}</p>
          {row.description && <p className="text-xs text-surface-400 truncate max-w-xs">{row.description}</p>}
        </div>
      ),
    },
    {
      key: 'hsn_sac_code',
      header: 'HSN/SAC',
      render: (val) => <span className="text-surface-600 font-mono text-xs">{val || '-'}</span>,
    },
    {
      key: 'price',
      header: 'Price',
      render: (val) => <span className="font-medium">{formatCurrency(val)}</span>,
    },
    {
      key: 'unit',
      header: 'Unit',
      render: (val) => <span className="text-surface-600 capitalize">{val || '-'}</span>,
    },
    {
      key: 'gst_rate',
      header: 'GST',
      render: (val) => <span className="text-surface-600">{val != null ? `${val}%` : '-'}</span>,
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
    <div className="space-y-4">
      <div className="page-header">
        <div>
          <h1 className="page-title">Products & Services</h1>
          <p className="mt-1 text-sm text-surface-500">Manage your product catalog</p>
        </div>
        <button onClick={openCreateModal} className="btn-primary gap-2">
          <PlusIcon className="h-4 w-4" />
          Add Product
        </button>
      </div>

      <div className="card p-4">
        <div className="relative">
          <MagnifyingGlassIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-surface-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            placeholder="Search products..."
            className="input-field pl-9"
          />
        </div>
      </div>

      <DataTable
        columns={columns}
        data={products}
        isLoading={isLoading}
        emptyMessage="No products found"
        emptyIcon={CubeIcon}
        onRowClick={openEditModal}
        pagination={total > 0 ? { page, pageSize, total, totalPages } : null}
        onPageChange={(p) => setPage(p)}
      />

      <Modal isOpen={showModal} onClose={closeModal} title={editingProduct ? 'Edit Product' : 'Add Product'}>
        <form onSubmit={handleSubmit(onSubmit)}>
          <div className="px-6 py-4 space-y-4">
            <div>
              <label className="input-label">Product Name *</label>
              <input
                type="text"
                className={`input-field ${errors.name ? 'border-red-300' : ''}`}
                placeholder="e.g., Web Development Service"
                {...register('name', { required: 'Name is required' })}
              />
              {errors.name && <p className="input-error">{errors.name.message}</p>}
            </div>
            <div>
              <label className="input-label">Type *</label>
              <select className="input-field" {...register('type', { required: 'Type is required' })}>
                <option value="product">Product</option>
                <option value="service">Service</option>
              </select>
            </div>
            <div>
              <label className="input-label">Description</label>
              <textarea
                rows={2}
                className="input-field resize-none"
                placeholder="Brief description..."
                {...register('description')}
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="input-label">Price *</label>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  className={`input-field ${errors.price ? 'border-red-300' : ''}`}
                  placeholder="0.00"
                  {...register('price', { required: 'Price is required' })}
                />
                {errors.price && <p className="input-error">{errors.price.message}</p>}
              </div>
              <div>
                <label className="input-label">Unit</label>
                <select className="input-field" {...register('unit')}>
                  <option value="unit">Unit</option>
                  <option value="hour">Hour</option>
                  <option value="day">Day</option>
                  <option value="month">Month</option>
                  <option value="project">Project</option>
                  <option value="kg">Kg</option>
                  <option value="piece">Piece</option>
                </select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="input-label">HSN/SAC Code</label>
                <input
                  type="text"
                  className="input-field"
                  placeholder="e.g., 998314"
                  {...register('hsn_sac_code')}
                />
              </div>
              <div>
                <label className="input-label">GST Rate</label>
                <select className="input-field" {...register('gst_rate', { valueAsNumber: true })}>
                  {GST_RATES.map((r) => (
                    <option key={r.value} value={r.value}>{r.label}</option>
                  ))}
                </select>
              </div>
            </div>
          </div>
          <div className="px-6 py-4 border-t border-surface-100 flex justify-end gap-3">
            <button type="button" onClick={closeModal} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={isSaving} className="btn-primary gap-2">
              {isSaving && <LoadingSpinner size="sm" />}
              {editingProduct ? 'Update' : 'Create'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
