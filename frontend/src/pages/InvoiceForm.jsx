import React, { useEffect, useMemo } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useForm, useFieldArray, Controller } from 'react-hook-form';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import {
  PlusIcon,
  TrashIcon,
  ArrowLeftIcon,
} from '@heroicons/react/24/outline';
import { invoicesAPI, clientsAPI, productsAPI } from '../services/api';
import LoadingSpinner, { PageLoader } from '../components/common/LoadingSpinner';

const GST_RATES = [
  { value: 0, label: '0%' },
  { value: 5, label: '5%' },
  { value: 12, label: '12%' },
  { value: 18, label: '18%' },
  { value: 28, label: '28%' },
];

export default function InvoiceForm() {
  const { id } = useParams();
  const isEditing = Boolean(id);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { register, control, handleSubmit, watch, setValue, reset, formState: { errors } } = useForm({
    defaultValues: {
      client_id: '',
      issue_date: new Date().toISOString().split('T')[0],
      due_date: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      items: [{ description: '', quantity: 1, unit_price: 0, gst_rate: 18 }],
      discount: 0,
      discount_type: 'fixed',
      notes: '',
      terms: 'Payment due within 30 days of invoice date.',
      is_interstate: false,
    },
  });

  const { fields, append, remove } = useFieldArray({ control, name: 'items' });

  const watchItems = watch('items');
  const watchDiscount = watch('discount') || 0;
  const watchDiscountType = watch('discount_type');
  const watchIsInterstate = watch('is_interstate');

  const { data: invoice, isLoading: invoiceLoading } = useQuery({
    queryKey: ['invoice', id],
    queryFn: () => invoicesAPI.get(id),
    select: (res) => res.data,
    enabled: isEditing,
  });

  const { data: clientsData } = useQuery({
    queryKey: ['clients-list'],
    queryFn: () => clientsAPI.list({ limit: 200 }),
    select: (res) => res.data?.items || [],
  });

  const { data: productsData } = useQuery({
    queryKey: ['products-list'],
    queryFn: () => productsAPI.list({ limit: 200 }),
    select: (res) => res.data?.items || [],
  });

  const { data: nextNumber } = useQuery({
    queryKey: ['next-invoice-number'],
    queryFn: () => invoicesAPI.getNextNumber(),
    select: (res) => res.data?.next_number,
    enabled: !isEditing,
  });

  useEffect(() => {
    if (invoice && isEditing) {
      reset({
        client_id: invoice.client_id || '',
        issue_date: invoice.issue_date ? invoice.issue_date.split('T')[0] : '',
        due_date: invoice.due_date ? invoice.due_date.split('T')[0] : '',
        items: invoice.items?.length ? invoice.items.map((item) => ({
          description: item.description || '',
          quantity: item.quantity || 1,
          unit_price: item.unit_price || 0,
          gst_rate: item.tax_rate ?? 18,
          product_id: item.product_id || '',
        })) : [{ description: '', quantity: 1, unit_price: 0, gst_rate: 18 }],
        discount: invoice.discount || 0,
        discount_type: invoice.discount_type || 'fixed',
        notes: invoice.notes || '',
        terms: invoice.terms || '',
        is_interstate: invoice.is_interstate || false,
      });
    }
  }, [invoice, isEditing, reset]);

  const calculations = useMemo(() => {
    let subtotal = 0;
    let totalGst = 0;
    const itemTotals = [];

    (watchItems || []).forEach((item) => {
      const qty = parseFloat(item.quantity) || 0;
      const price = parseFloat(item.unit_price) || 0;
      const gstRate = parseFloat(item.gst_rate) || 0;
      const lineTotal = qty * price;
      const lineGst = lineTotal * (gstRate / 100);
      subtotal += lineTotal;
      totalGst += lineGst;
      itemTotals.push({ lineTotal, lineGst });
    });

    const discountAmount = watchDiscountType === 'percentage'
      ? subtotal * (parseFloat(watchDiscount) || 0) / 100
      : parseFloat(watchDiscount) || 0;

    const taxableAmount = subtotal - discountAmount;
    const adjustedGst = totalGst * (taxableAmount / (subtotal || 1));

    let cgst = 0, sgst = 0, igst = 0;
    if (watchIsInterstate) {
      igst = adjustedGst;
    } else {
      cgst = adjustedGst / 2;
      sgst = adjustedGst / 2;
    }

    const grandTotal = taxableAmount + adjustedGst;

    return { subtotal, discountAmount, taxableAmount, cgst, sgst, igst, totalGst: adjustedGst, grandTotal, itemTotals };
  }, [watchItems, watchDiscount, watchDiscountType, watchIsInterstate]);

  const createMutation = useMutation({
    mutationFn: (data) => invoicesAPI.create(data),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['invoices'] });
      toast.success('Invoice created successfully');
      navigate(`/invoices/${res.data.id}`);
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to create invoice'),
  });

  const updateMutation = useMutation({
    mutationFn: (data) => invoicesAPI.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['invoices'] });
      queryClient.invalidateQueries({ queryKey: ['invoice', id] });
      toast.success('Invoice updated successfully');
      navigate(`/invoices/${id}`);
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to update invoice'),
  });

  const onSubmit = (data) => {
    const payload = {
      client_id: data.client_id,
      issue_date: data.issue_date,
      due_date: data.due_date,
      currency: 'INR',
      notes: data.notes || null,
      terms: data.terms || null,
      items: (data.items || []).map((item) => ({
        description: item.description,
        quantity: parseFloat(item.quantity) || 1,
        unit_price: parseFloat(item.unit_price) || 0,
        tax_rate: parseFloat(item.gst_rate ?? item.tax_rate ?? 18),
        discount_percent: parseFloat(item.discount_percent || 0),
        product_id: item.product_id || null,
      })),
    };

    if (isEditing) {
      updateMutation.mutate(payload);
    } else {
      createMutation.mutate(payload);
    }
  };

  const handleProductSelect = (index, productId) => {
    const product = (productsData || []).find((p) => p.id === productId);
    if (product) {
      setValue(`items.${index}.description`, product.name);
      setValue(`items.${index}.unit_price`, product.price);
      setValue(`items.${index}.gst_rate`, product.gst_rate || 18);
    }
  };

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 2 }).format(amount || 0);

  const isSaving = createMutation.isPending || updateMutation.isPending;

  if (isEditing && invoiceLoading) return <PageLoader />;

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <button onClick={() => navigate(-1)} className="p-2 rounded-xl hover:bg-brand-50 transition-colors">
          <ArrowLeftIcon className="h-5 w-5 text-brand-500" />
        </button>
        <div>
          <h1 className="page-title">{isEditing ? 'Edit Invoice' : 'New Invoice'}</h1>
          {nextNumber && !isEditing && (
            <p className="text-sm text-brand-400 mt-0.5">#{nextNumber}</p>
          )}
        </div>
      </div>

      <form className="space-y-6">
        <div className="card rounded-2xl shadow-purple p-6">
          <h2 className="section-title text-brand-700 mb-4">Invoice Details</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="input-label">Client *</label>
              <select
                className={`input-field ${errors.client_id ? 'border-red-300' : ''}`}
                {...register('client_id', { required: 'Client is required' })}
              >
                <option value="">Select a client</option>
                {(clientsData || []).map((client) => (
                  <option key={client.id} value={client.id}>
                    {client.name} {client.company_name ? `(${client.company_name})` : ''}
                  </option>
                ))}
              </select>
              {errors.client_id && <p className="input-error">{errors.client_id.message}</p>}
            </div>

            <div>
              <label className="input-label">Invoice Date *</label>
              <input
                type="date"
                className={`input-field ${errors.issue_date ? 'border-red-300' : ''}`}
                {...register('issue_date', { required: 'Invoice date is required' })}
              />
              {errors.issue_date && <p className="input-error">{errors.issue_date.message}</p>}
            </div>

            <div>
              <label className="input-label">Due Date *</label>
              <input
                type="date"
                className={`input-field ${errors.due_date ? 'border-red-300' : ''}`}
                {...register('due_date', { required: 'Due date is required' })}
              />
              {errors.due_date && <p className="input-error">{errors.due_date.message}</p>}
            </div>
          </div>

          <div className="mt-4 flex items-center gap-2">
            <input
              type="checkbox"
              id="is_interstate"
              className="h-4 w-4 rounded border-surface-300 text-brand-600 focus:ring-brand-500"
              {...register('is_interstate')}
            />
            <label htmlFor="is_interstate" className="text-sm text-surface-700">
              Interstate supply (IGST instead of CGST + SGST)
            </label>
          </div>
        </div>

        <div className="card rounded-2xl shadow-purple overflow-hidden">
          <div className="px-6 py-4 border-b border-surface-100 bg-brand-50/30 flex items-center justify-between">
            <h2 className="section-title text-brand-700">Line Items</h2>
            <button
              type="button"
              onClick={() => append({ description: '', quantity: 1, unit_price: 0, gst_rate: 18 })}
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
                  <th className="table-header" style={{ minWidth: 200 }}>Description</th>
                  <th className="table-header w-20">Product</th>
                  <th className="table-header w-24">Qty</th>
                  <th className="table-header w-32">Price</th>
                  <th className="table-header w-28">GST Rate</th>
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
                        <select
                          className="input-field text-xs"
                          onChange={(e) => handleProductSelect(index, e.target.value)}
                          defaultValue=""
                        >
                          <option value="">-</option>
                          {(productsData || []).map((p) => (
                            <option key={p.id} value={p.id}>{p.name}</option>
                          ))}
                        </select>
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
                          {...register(`items.${index}.gst_rate`, { valueAsNumber: true })}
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

                <div className="flex items-center gap-2 text-sm">
                  <span className="text-surface-500 flex-shrink-0">Discount</span>
                  <div className="flex-1 flex items-center gap-1">
                    <input
                      type="number"
                      min="0"
                      step="0.01"
                      className="input-field text-xs text-right w-20"
                      {...register('discount', { valueAsNumber: true })}
                    />
                    <select
                      className="input-field text-xs w-16"
                      {...register('discount_type')}
                    >
                      <option value="fixed">INR</option>
                      <option value="percentage">%</option>
                    </select>
                  </div>
                  <span className="font-medium text-red-600 w-24 text-right">
                    -{formatCurrency(calculations.discountAmount)}
                  </span>
                </div>

                {!watchIsInterstate ? (
                  <>
                    <div className="flex justify-between text-sm">
                      <span className="text-surface-500">CGST</span>
                      <span className="font-medium">{formatCurrency(calculations.cgst)}</span>
                    </div>
                    <div className="flex justify-between text-sm">
                      <span className="text-surface-500">SGST</span>
                      <span className="font-medium">{formatCurrency(calculations.sgst)}</span>
                    </div>
                  </>
                ) : (
                  <div className="flex justify-between text-sm">
                    <span className="text-surface-500">IGST</span>
                    <span className="font-medium">{formatCurrency(calculations.igst)}</span>
                  </div>
                )}

                <div className="flex justify-between text-base pt-2 border-t border-brand-200">
                  <span className="font-semibold text-surface-900">Total</span>
                  <span className="font-bold text-brand-700">{formatCurrency(calculations.grandTotal)}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="card rounded-2xl shadow-purple p-6">
          <h2 className="section-title text-brand-700 mb-4">Additional Information</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="input-label">Notes</label>
              <textarea
                rows={4}
                className="input-field resize-none"
                placeholder="Notes visible to the client..."
                {...register('notes')}
              />
            </div>
            <div>
              <label className="input-label">Terms & Conditions</label>
              <textarea
                rows={4}
                className="input-field resize-none"
                placeholder="Payment terms, late fees, etc."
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
            {isEditing ? 'Update Invoice' : 'Create Invoice'}
          </button>
        </div>
      </form>
    </div>
  );
}
