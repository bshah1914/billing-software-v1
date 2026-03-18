import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import toast from 'react-hot-toast';
import {
  MagnifyingGlassIcon,
  ArchiveBoxIcon,
  AdjustmentsHorizontalIcon,
  ExclamationTriangleIcon,
} from '@heroicons/react/24/outline';
import { format } from 'date-fns';
import api from '../services/api';
import DataTable from '../components/common/DataTable';
import Modal from '../components/common/Modal';
import LoadingSpinner from '../components/common/LoadingSpinner';

const inventoryAPI = {
  list: (params) => api.get('/inventory', { params }),
  lowStock: () => api.get('/inventory/low-stock'),
  adjust: (data) => api.post('/inventory/adjust', data),
};

const ADJUSTMENT_TYPES = [
  { value: 'purchase', label: 'Purchase (Add Stock)' },
  { value: 'sale', label: 'Sale (Remove Stock)' },
  { value: 'adjustment', label: 'Adjustment' },
  { value: 'return', label: 'Return (Add Stock)' },
];

export default function Inventory() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [showModal, setShowModal] = useState(false);
  const pageSize = 15;

  const { register, handleSubmit, reset, formState: { errors } } = useForm();

  const { data, isPending } = useQuery({
    queryKey: ['inventory', { search, page, pageSize }],
    queryFn: () =>
      inventoryAPI.list({
        search: search || undefined,
        page,
        limit: pageSize,
      }),
    select: (res) => res.data,
    keepPreviousData: true,
  });

  const { data: lowStockData } = useQuery({
    queryKey: ['inventory-low-stock'],
    queryFn: () => inventoryAPI.lowStock(),
    select: (res) => res.data,
  });

  const adjustMutation = useMutation({
    mutationFn: (data) => inventoryAPI.adjust(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['inventory'] });
      queryClient.invalidateQueries({ queryKey: ['inventory-low-stock'] });
      toast.success('Stock adjusted successfully');
      closeModal();
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to adjust stock'),
  });

  const items = data?.items || [];
  const total = data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  const lowStockItems = lowStockData?.items || lowStockData || [];
  const hasLowStock = Array.isArray(lowStockItems) && lowStockItems.length > 0;

  const openAdjustModal = () => {
    reset({
      inventory_id: '',
      type: 'purchase',
      quantity: '',
      notes: '',
    });
    setShowModal(true);
  };

  const closeModal = () => {
    setShowModal(false);
    reset();
  };

  const onSubmit = (formData) => {
    const payload = {
      inventory_id: formData.inventory_id,
      type: formData.type,
      quantity: parseInt(formData.quantity, 10),
      notes: formData.notes || null,
    };
    adjustMutation.mutate(payload);
  };

  const columns = [
    {
      key: 'product_name',
      header: 'Product',
      render: (val, row) => (
        <div>
          <p className="font-medium text-surface-900">{val || row.product?.name || '-'}</p>
          {row.sku && <p className="text-xs text-surface-400">SKU: {row.sku}</p>}
        </div>
      ),
    },
    {
      key: 'current_stock',
      header: 'Current Stock',
      render: (val, row) => {
        const isLow = row.low_stock_threshold && val <= row.low_stock_threshold;
        return (
          <span className={`font-semibold ${isLow ? 'text-red-600' : 'text-surface-900'}`}>
            {val ?? 0}
            {isLow && (
              <ExclamationTriangleIcon className="inline h-4 w-4 ml-1 text-red-500" />
            )}
          </span>
        );
      },
    },
    {
      key: 'low_stock_threshold',
      header: 'Low Stock Threshold',
      render: (val) => <span className="text-surface-600">{val ?? '-'}</span>,
    },
    {
      key: 'unit',
      header: 'Unit',
      render: (val) => <span className="text-surface-600 capitalize">{val || '-'}</span>,
    },
    {
      key: 'warehouse_location',
      header: 'Location',
      render: (val) => <span className="text-surface-600">{val || '-'}</span>,
    },
    {
      key: 'last_restocked',
      header: 'Last Restocked',
      render: (val) => (
        <span className="text-surface-500">
          {val ? format(new Date(val), 'dd MMM yyyy') : '-'}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="page-header">
        <div>
          <h1 className="page-title">Inventory</h1>
          <p className="mt-1 text-sm text-surface-500">Track stock levels and manage inventory</p>
        </div>
        <button onClick={openAdjustModal} className="btn-primary gap-2">
          <AdjustmentsHorizontalIcon className="h-4 w-4" />
          Adjust Stock
        </button>
      </div>

      {/* Low Stock Alert */}
      {hasLowStock && (
        <div className="card rounded-2xl border-l-4 border-l-red-500 bg-red-50/50 p-4">
          <div className="flex items-start gap-3">
            <ExclamationTriangleIcon className="h-5 w-5 text-red-500 flex-shrink-0 mt-0.5" />
            <div>
              <h3 className="text-sm font-semibold text-red-800">Low Stock Alert</h3>
              <p className="text-sm text-red-700 mt-0.5">
                {lowStockItems.length} item{lowStockItems.length !== 1 ? 's are' : ' is'} below the minimum stock threshold:{' '}
                <span className="font-medium">
                  {lowStockItems.slice(0, 5).map((i) => i.product_name || i.product?.name || 'Unknown').join(', ')}
                  {lowStockItems.length > 5 ? ` and ${lowStockItems.length - 5} more` : ''}
                </span>
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Search */}
      <div className="card p-4">
        <div className="relative">
          <MagnifyingGlassIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-surface-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            placeholder="Search inventory..."
            className="input-field pl-9"
          />
        </div>
      </div>

      <DataTable
        columns={columns}
        data={items}
        isLoading={isPending}
        emptyMessage="No inventory items found"
        emptyIcon={ArchiveBoxIcon}
        pagination={total > 0 ? { page, pageSize, total, totalPages } : null}
        onPageChange={(p) => setPage(p)}
      />

      {/* Adjust Stock Modal */}
      <Modal isOpen={showModal} onClose={closeModal} title="Adjust Stock">
        <form onSubmit={handleSubmit(onSubmit)}>
          <div className="px-6 py-4 space-y-4">
            <div>
              <label className="input-label">Inventory Item *</label>
              <select
                className={`input-field ${errors.inventory_id ? 'border-red-300' : ''}`}
                {...register('inventory_id', { required: 'Please select an item' })}
              >
                <option value="">Select an item</option>
                {items.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.product_name || item.product?.name || 'Unknown'} (Current: {item.current_stock ?? 0})
                  </option>
                ))}
              </select>
              {errors.inventory_id && <p className="input-error">{errors.inventory_id.message}</p>}
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="input-label">Adjustment Type *</label>
                <select
                  className="input-field"
                  {...register('type', { required: 'Type is required' })}
                >
                  {ADJUSTMENT_TYPES.map((t) => (
                    <option key={t.value} value={t.value}>{t.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="input-label">Quantity *</label>
                <input
                  type="number"
                  min="1"
                  step="1"
                  className={`input-field ${errors.quantity ? 'border-red-300' : ''}`}
                  placeholder="0"
                  {...register('quantity', { required: 'Quantity is required', min: { value: 1, message: 'Must be at least 1' } })}
                />
                {errors.quantity && <p className="input-error">{errors.quantity.message}</p>}
              </div>
            </div>
            <div>
              <label className="input-label">Notes</label>
              <textarea
                rows={2}
                className="input-field resize-none"
                placeholder="Reason for adjustment..."
                {...register('notes')}
              />
            </div>
          </div>
          <div className="px-6 py-4 border-t border-surface-100 flex justify-end gap-3">
            <button type="button" onClick={closeModal} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={adjustMutation.isPending} className="btn-primary gap-2">
              {adjustMutation.isPending && <LoadingSpinner size="sm" />}
              Adjust Stock
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
