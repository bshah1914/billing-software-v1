import React, { useEffect, useMemo } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useForm, useFieldArray } from 'react-hook-form';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import {
  PlusIcon,
  TrashIcon,
  ArrowLeftIcon,
} from '@heroicons/react/24/outline';
import api from '../services/api';
import LoadingSpinner, { PageLoader } from '../components/common/LoadingSpinner';

const purchaseOrdersAPI = {
  create: (data) => api.post('/purchase-orders', data),
  get: (id) => api.get(`/purchase-orders/${id}`),
  update: (id, data) => api.put(`/purchase-orders/${id}`, data),
};

const GST_RATES = [
  { value: 0, label: '0%' },
  { value: 5, label: '5%' },
  { value: 12, label: '12%' },
  { value: 18, label: '18%' },
  { value: 28, label: '28%' },
];

export default function PurchaseOrderForm() {
  const { id } = useParams();
  const isEditing = Boolean(id);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { register, control, handleSubmit, watch, reset, formState: { errors } } = useForm({
    defaultValues: {
      vendor_name: '',
      vendor_email: '',
      vendor_phone: '',
      vendor_gstin: '',
      issue_date: new Date().toISOString().split('T')[0],
      expected_date: new Date(Date.now() + 14 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      notes: '',
      terms: '',
      items: [{ description: '', quantity: 1, unit_price: 0, tax_rate: 18 }],
    },
  });

  const { fields, append, remove } = useFieldArray({ control, name: 'items' });
  const watchItems = watch('items');

  const { data: purchaseOrder, isLoading: poLoading } = useQuery({
    queryKey: ['purchase-order', id],
    queryFn: () => purchaseOrdersAPI.get(id),
    select: (res) => res.data,
    enabled: isEditing,
  });

  useEffect(() => {
    if (purchaseOrder && isEditing) {
      reset({
        vendor_name: purchaseOrder.vendor_name || '',
        vendor_email: purchaseOrder.vendor_email || '',
        vendor_phone: purchaseOrder.vendor_phone || '',
        vendor_gstin: purchaseOrder.vendor_gstin || '',
        issue_date: purchaseOrder.issue_date ? purchaseOrder.issue_date.split('T')[0] : '',
        expected_date: purchaseOrder.expected_date ? purchaseOrder.expected_date.split('T')[0] : '',
        notes: purchaseOrder.notes || '',
        terms: purchaseOrder.terms || '',
        items: purchaseOrder.items?.length
          ? purchaseOrder.items.map((item) => ({
              description: item.description || '',
              quantity: item.quantity || 1,
              unit_price: item.unit_price || 0,
              tax_rate: item.tax_rate ?? 18,
            }))
          : [{ description: '', quantity: 1, unit_price: 0, tax_rate: 18 }],
      });
    }
  }, [purchaseOrder, isEditing, reset]);

  const calculations = useMemo(() => {
    let subtotal = 0;
    let totalTax = 0;
    const itemTotals = [];

    (watchItems || []).forEach((item) => {
      const qty = parseFloat(item.quantity) || 0;
      const price = parseFloat(item.unit_price) || 0;
      const taxRate = parseFloat(item.tax_rate) || 0;
      const lineTotal = qty * price;
      const lineTax = lineTotal * (taxRate / 100);
      subtotal += lineTotal;
      totalTax += lineTax;
      itemTotals.push({ lineTotal, lineTax });
    });

    return { subtotal, totalTax, grandTotal: subtotal + totalTax, itemTotals };
  }, [watchItems]);

  const createMutation = useMutation({
    mutationFn: (data) => purchaseOrdersAPI.create(data),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['purchase-orders'] });
      toast.success('Purchase order created successfully');
      navigate('/purchase-orders');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to create purchase order'),
  });

  const updateMutation = useMutation({
    mutationFn: (data) => purchaseOrdersAPI.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['purchase-orders'] });
      queryClient.invalidateQueries({ queryKey: ['purchase-order', id] });
      toast.success('Purchase order updated successfully');
      navigate('/purchase-orders');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to update purchase order'),
  });

  const onSubmit = (formData) => {
    const payload = {
      vendor_name: formData.vendor_name,
      vendor_email: formData.vendor_email || null,
      vendor_phone: formData.vendor_phone || null,
      vendor_gstin: formData.vendor_gstin || null,
      issue_date: formData.issue_date,
      expected_date: formData.expected_date || null,
      notes: formData.notes || null,
      terms: formData.terms || null,
      items: (formData.items || []).map((item) => ({
        description: item.description,
        quantity: parseFloat(item.quantity) || 1,
        unit_price: parseFloat(item.unit_price) || 0,
        tax_rate: parseFloat(item.tax_rate ?? 18),
      })),
    };

    if (isEditing) {
      updateMutation.mutate(payload);
    } else {
      createMutation.mutate(payload);
    }
  };

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 2 }).format(amount || 0);

  const isSaving = createMutation.isPending || updateMutation.isPending;

  if (isEditing && poLoading) return <PageLoader />;

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <button onClick={() => navigate(-1)} className="p-2 rounded-xl hover:bg-brand-50 transition-colors">
          <ArrowLeftIcon className="h-5 w-5 text-brand-500" />
        </button>
        <div>
          <h1 className="page-title">{isEditing ? 'Edit Purchase Order' : 'New Purchase Order'}</h1>
        </div>
      </div>

      <form className="space-y-6">
        {/* Vendor Details */}
        <div className="card rounded-2xl shadow-purple p-6">
          <h2 className="section-title text-brand-700 mb-4">Vendor Details</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="input-label">Vendor Name *</label>
              <input
                type="text"
                className={`input-field ${errors.vendor_name ? 'border-red-300' : ''}`}
                placeholder="Vendor company name"
                {...register('vendor_name', { required: 'Vendor name is required' })}
              />
              {errors.vendor_name && <p className="input-error">{errors.vendor_name.message}</p>}
            </div>
            <div>
              <label className="input-label">Vendor Email</label>
              <input
                type="email"
                className="input-field"
                placeholder="vendor@example.com"
                {...register('vendor_email')}
              />
            </div>
            <div>
              <label className="input-label">Vendor Phone</label>
              <input
                type="text"
                className="input-field"
                placeholder="+91 9876543210"
                {...register('vendor_phone')}
              />
            </div>
            <div>
              <label className="input-label">Vendor GSTIN</label>
              <input
                type="text"
                className="input-field"
                placeholder="22AAAAA0000A1Z5"
                {...register('vendor_gstin')}
              />
            </div>
            <div>
              <label className="input-label">Issue Date *</label>
              <input
                type="date"
                className={`input-field ${errors.issue_date ? 'border-red-300' : ''}`}
                {...register('issue_date', { required: 'Issue date is required' })}
              />
              {errors.issue_date && <p className="input-error">{errors.issue_date.message}</p>}
            </div>
            <div>
              <label className="input-label">Expected Delivery Date</label>
              <input
                type="date"
                className="input-field"
                {...register('expected_date')}
              />
            </div>
          </div>
        </div>

        {/* Line Items */}
        <div className="card rounded-2xl shadow-purple overflow-hidden">
          <div className="px-6 py-4 border-b border-surface-100 bg-brand-50/30 flex items-center justify-between">
            <h2 className="section-title text-brand-700">Line Items</h2>
            <button
              type="button"
              onClick={() => append({ description: '', quantity: 1, unit_price: 0, tax_rate: 18 })}
              className="btn-secondary gap-1.5 text-xs py-1.5"
            >
              <PlusIcon className="h-3.5 w-3.5" />
              Add Item
            </button>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-brand-100 bg-surface-50/50">
                  <th className="table-header w-10">#</th>
                  <th className="table-header" style={{ minWidth: 240 }}>Description</th>
                  <th className="table-header w-24">Qty</th>
                  <th className="table-header w-32">Unit Price</th>
                  <th className="table-header w-28">Tax Rate</th>
                  <th className="table-header w-32 text-right">Amount</th>
                  <th className="table-header w-10"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-100">
                {fields.map((field, index) => {
                  const lineTotal = calculations.itemTotals[index]?.lineTotal || 0;
                  return (
                    <tr key={field.id} className="group">
                      <td className="table-cell text-surface-400 text-center">{index + 1}</td>
                      <td className="px-2 py-2">
                        <input
                          type="text"
                          placeholder="Item description"
                          className="input-field text-sm"
                          {...register(`items.${index}.description`, { required: true })}
                        />
                      </td>
                      <td className="px-2 py-2">
                        <input
                          type="number"
                          min="0"
                          step="1"
                          className="input-field text-sm text-center"
                          {...register(`items.${index}.quantity`, { required: true, valueAsNumber: true, min: 0 })}
                        />
                      </td>
                      <td className="px-2 py-2">
                        <input
                          type="number"
                          min="0"
                          step="0.01"
                          className="input-field text-sm"
                          {...register(`items.${index}.unit_price`, { required: true, valueAsNumber: true, min: 0 })}
                        />
                      </td>
                      <td className="px-2 py-2">
                        <select
                          className="input-field text-sm"
                          {...register(`items.${index}.tax_rate`, { valueAsNumber: true })}
                        >
                          {GST_RATES.map((r) => (
                            <option key={r.value} value={r.value}>{r.label}</option>
                          ))}
                        </select>
                      </td>
                      <td className="table-cell text-right font-medium">{formatCurrency(lineTotal)}</td>
                      <td className="px-2 py-2 text-center">
                        {fields.length > 1 && (
                          <button
                            type="button"
                            onClick={() => remove(index)}
                            className="p-1 rounded text-surface-300 hover:text-red-500 hover:bg-red-50 opacity-0 group-hover:opacity-100 transition-all"
                          >
                            <TrashIcon className="h-4 w-4" />
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="px-6 py-4 border-t border-surface-100 bg-brand-50/10">
            <div className="flex justify-end">
              <div className="w-full max-w-xs space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-surface-500">Subtotal</span>
                  <span className="font-medium">{formatCurrency(calculations.subtotal)}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-surface-500">Tax</span>
                  <span className="font-medium">{formatCurrency(calculations.totalTax)}</span>
                </div>
                <div className="flex justify-between text-base pt-2 border-t border-brand-200">
                  <span className="font-semibold text-surface-900">Total</span>
                  <span className="font-bold text-brand-700">{formatCurrency(calculations.grandTotal)}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Additional Info */}
        <div className="card rounded-2xl shadow-purple p-6">
          <h2 className="section-title text-brand-700 mb-4">Additional Information</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="input-label">Notes</label>
              <textarea
                rows={4}
                className="input-field resize-none"
                placeholder="Internal notes..."
                {...register('notes')}
              />
            </div>
            <div>
              <label className="input-label">Terms & Conditions</label>
              <textarea
                rows={4}
                className="input-field resize-none"
                placeholder="Payment terms, delivery terms..."
                {...register('terms')}
              />
            </div>
          </div>
        </div>

        <div className="flex items-center justify-end gap-3 pb-6">
          <button type="button" onClick={() => navigate(-1)} className="btn-secondary">
            Cancel
          </button>
          <button
            type="button"
            disabled={isSaving}
            onClick={handleSubmit(onSubmit)}
            className="btn-primary gap-2"
          >
            {isSaving && <LoadingSpinner size="sm" />}
            {isEditing ? 'Update PO' : 'Create PO'}
          </button>
        </div>
      </form>
    </div>
  );
}
