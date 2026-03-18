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
import { creditNotesAPI, clientsAPI, invoicesAPI } from '../services/api';
import LoadingSpinner, { PageLoader } from '../components/common/LoadingSpinner';

const GST_RATES = [
  { value: 0, label: '0%' },
  { value: 5, label: '5%' },
  { value: 12, label: '12%' },
  { value: 18, label: '18%' },
  { value: 28, label: '28%' },
];

export default function CreditNoteForm() {
  const { id } = useParams();
  const isEditing = Boolean(id);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { register, handleSubmit, watch, setValue, reset, formState: { errors }, control } = useForm({
    defaultValues: {
      client_id: '',
      invoice_id: '',
      issue_date: new Date().toISOString().split('T')[0],
      reason: '',
      items: [{ description: '', quantity: 1, unit_price: 0, tax_rate: 18 }],
      notes: '',
    },
  });

  const { fields, append, remove } = useFieldArray({ control, name: 'items' });
  const watchItems = watch('items');
  const watchClientId = watch('client_id');

  const { data: creditNote, isPending: creditNoteLoading } = useQuery({
    queryKey: ['credit-note', id],
    queryFn: () => creditNotesAPI.get(id),
    select: (res) => res.data,
    enabled: isEditing,
  });

  const { data: clientsData } = useQuery({
    queryKey: ['clients-list'],
    queryFn: () => clientsAPI.list({ limit: 200 }),
    select: (res) => res.data?.items || [],
  });

  const { data: invoicesData } = useQuery({
    queryKey: ['invoices-for-client', watchClientId],
    queryFn: () => invoicesAPI.list({ client_id: watchClientId, limit: 200 }),
    select: (res) => res.data?.items || [],
    enabled: Boolean(watchClientId),
  });

  useEffect(() => {
    if (creditNote && isEditing) {
      reset({
        client_id: creditNote.client_id || '',
        invoice_id: creditNote.invoice_id || '',
        issue_date: creditNote.issue_date ? creditNote.issue_date.split('T')[0] : '',
        reason: creditNote.reason || '',
        items: creditNote.items?.length ? creditNote.items.map((item) => ({
          description: item.description || '',
          quantity: item.quantity || 1,
          unit_price: item.unit_price || 0,
          tax_rate: item.tax_rate ?? 18,
        })) : [{ description: '', quantity: 1, unit_price: 0, tax_rate: 18 }],
        notes: creditNote.notes || '',
      });
    }
  }, [creditNote, isEditing, reset]);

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

    const grandTotal = subtotal + totalTax;
    return { subtotal, totalTax, grandTotal, itemTotals };
  }, [watchItems]);

  const createMutation = useMutation({
    mutationFn: (data) => creditNotesAPI.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['credit-notes'] });
      toast.success('Credit note created successfully');
      navigate('/credit-notes');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to create credit note'),
  });

  const updateMutation = useMutation({
    mutationFn: (data) => creditNotesAPI.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['credit-notes'] });
      queryClient.invalidateQueries({ queryKey: ['credit-note', id] });
      toast.success('Credit note updated successfully');
      navigate('/credit-notes');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to update credit note'),
  });

  const onSubmit = (data) => {
    const payload = {
      client_id: data.client_id,
      invoice_id: data.invoice_id || null,
      issue_date: data.issue_date,
      currency: 'INR',
      reason: data.reason || null,
      notes: data.notes || null,
      items: (data.items || []).map((item) => ({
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

  if (isEditing && creditNoteLoading) return <PageLoader />;

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <button onClick={() => navigate(-1)} className="p-2 rounded-xl hover:bg-brand-50 transition-colors">
          <ArrowLeftIcon className="h-5 w-5 text-brand-500" />
        </button>
        <div>
          <h1 className="page-title">{isEditing ? 'Edit Credit Note' : 'New Credit Note'}</h1>
          <p className="text-sm text-surface-500 mt-0.5">
            {isEditing ? 'Update credit note details' : 'Issue a credit note against an invoice'}
          </p>
        </div>
      </div>

      <form className="space-y-6">
        <div className="card rounded-2xl shadow-purple p-6">
          <h2 className="section-title text-brand-700 mb-4">Credit Note Details</h2>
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
              <label className="input-label">Invoice</label>
              <select
                className="input-field"
                {...register('invoice_id')}
                disabled={!watchClientId}
              >
                <option value="">Select an invoice (optional)</option>
                {(invoicesData || []).map((inv) => (
                  <option key={inv.id} value={inv.id}>
                    {inv.invoice_number}
                  </option>
                ))}
              </select>
              {!watchClientId && (
                <p className="text-xs text-surface-400 mt-1">Select a client first</p>
              )}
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
          </div>

          <div className="mt-4">
            <label className="input-label">Reason</label>
            <input
              type="text"
              className="input-field"
              placeholder="Reason for credit note (e.g., returned goods, billing error)"
              {...register('reason')}
            />
          </div>
        </div>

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
                  <th className="table-header" style={{ minWidth: 200 }}>Description</th>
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
                  <span className="font-semibold text-surface-900">Total Credit</span>
                  <span className="font-bold text-brand-700">{formatCurrency(calculations.grandTotal)}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="card rounded-2xl shadow-purple p-6">
          <h2 className="section-title text-brand-700 mb-4">Additional Information</h2>
          <div>
            <label className="input-label">Notes</label>
            <textarea
              rows={4}
              className="input-field resize-none"
              placeholder="Additional notes..."
              {...register('notes')}
            />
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
            {isEditing ? 'Update Credit Note' : 'Create Credit Note'}
          </button>
        </div>
      </form>
    </div>
  );
}
