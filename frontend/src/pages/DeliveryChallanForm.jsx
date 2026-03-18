import React, { useEffect } from 'react';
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
import { clientsAPI } from '../services/api';
import LoadingSpinner, { PageLoader } from '../components/common/LoadingSpinner';

const deliveryChallansAPI = {
  create: (data) => api.post('/delivery-challans', data),
  get: (id) => api.get(`/delivery-challans/${id}`),
  update: (id, data) => api.put(`/delivery-challans/${id}`, data),
};

const TRANSPORT_MODES = [
  { value: 'road', label: 'Road' },
  { value: 'rail', label: 'Rail' },
  { value: 'air', label: 'Air' },
  { value: 'sea', label: 'Sea' },
  { value: 'courier', label: 'Courier' },
  { value: 'hand_delivery', label: 'Hand Delivery' },
];

export default function DeliveryChallanForm() {
  const { id } = useParams();
  const isEditing = Boolean(id);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { register, control, handleSubmit, reset, formState: { errors } } = useForm({
    defaultValues: {
      client_id: '',
      dispatch_date: new Date().toISOString().split('T')[0],
      delivery_date: '',
      transport_mode: 'road',
      vehicle_number: '',
      tracking_number: '',
      shipping_address: '',
      notes: '',
      items: [{ description: '', quantity: 1, unit: 'unit' }],
    },
  });

  const { fields, append, remove } = useFieldArray({ control, name: 'items' });

  const { data: challan, isLoading: challanLoading } = useQuery({
    queryKey: ['delivery-challan', id],
    queryFn: () => deliveryChallansAPI.get(id),
    select: (res) => res.data,
    enabled: isEditing,
  });

  const { data: clientsData } = useQuery({
    queryKey: ['clients-list'],
    queryFn: () => clientsAPI.list({ limit: 200 }),
    select: (res) => res.data?.items || [],
  });

  useEffect(() => {
    if (challan && isEditing) {
      reset({
        client_id: challan.client_id || '',
        dispatch_date: challan.dispatch_date ? challan.dispatch_date.split('T')[0] : '',
        delivery_date: challan.delivery_date ? challan.delivery_date.split('T')[0] : '',
        transport_mode: challan.transport_mode || 'road',
        vehicle_number: challan.vehicle_number || '',
        tracking_number: challan.tracking_number || '',
        shipping_address: challan.shipping_address || '',
        notes: challan.notes || '',
        items: challan.items?.length
          ? challan.items.map((item) => ({
              description: item.description || '',
              quantity: item.quantity || 1,
              unit: item.unit || 'unit',
            }))
          : [{ description: '', quantity: 1, unit: 'unit' }],
      });
    }
  }, [challan, isEditing, reset]);

  const createMutation = useMutation({
    mutationFn: (data) => deliveryChallansAPI.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['delivery-challans'] });
      toast.success('Delivery challan created successfully');
      navigate('/delivery-challans');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to create delivery challan'),
  });

  const updateMutation = useMutation({
    mutationFn: (data) => deliveryChallansAPI.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['delivery-challans'] });
      queryClient.invalidateQueries({ queryKey: ['delivery-challan', id] });
      toast.success('Delivery challan updated successfully');
      navigate('/delivery-challans');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to update delivery challan'),
  });

  const onSubmit = (formData) => {
    const payload = {
      client_id: formData.client_id,
      dispatch_date: formData.dispatch_date,
      delivery_date: formData.delivery_date || null,
      transport_mode: formData.transport_mode || null,
      vehicle_number: formData.vehicle_number || null,
      tracking_number: formData.tracking_number || null,
      shipping_address: formData.shipping_address || null,
      notes: formData.notes || null,
      items: (formData.items || []).map((item) => ({
        description: item.description,
        quantity: parseFloat(item.quantity) || 1,
        unit: item.unit || 'unit',
      })),
    };

    if (isEditing) {
      updateMutation.mutate(payload);
    } else {
      createMutation.mutate(payload);
    }
  };

  const isSaving = createMutation.isPending || updateMutation.isPending;

  if (isEditing && challanLoading) return <PageLoader />;

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <button onClick={() => navigate(-1)} className="p-2 rounded-xl hover:bg-brand-50 transition-colors">
          <ArrowLeftIcon className="h-5 w-5 text-brand-500" />
        </button>
        <div>
          <h1 className="page-title">{isEditing ? 'Edit Delivery Challan' : 'New Delivery Challan'}</h1>
        </div>
      </div>

      <form className="space-y-6">
        {/* Challan Details */}
        <div className="card rounded-2xl shadow-purple p-6">
          <h2 className="section-title text-brand-700 mb-4">Challan Details</h2>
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
              <label className="input-label">Dispatch Date *</label>
              <input
                type="date"
                className={`input-field ${errors.dispatch_date ? 'border-red-300' : ''}`}
                {...register('dispatch_date', { required: 'Dispatch date is required' })}
              />
              {errors.dispatch_date && <p className="input-error">{errors.dispatch_date.message}</p>}
            </div>
            <div>
              <label className="input-label">Delivery Date</label>
              <input
                type="date"
                className="input-field"
                {...register('delivery_date')}
              />
            </div>
            <div>
              <label className="input-label">Transport Mode</label>
              <select className="input-field" {...register('transport_mode')}>
                {TRANSPORT_MODES.map((m) => (
                  <option key={m.value} value={m.value}>{m.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="input-label">Vehicle Number</label>
              <input
                type="text"
                className="input-field"
                placeholder="e.g., MH 12 AB 1234"
                {...register('vehicle_number')}
              />
            </div>
            <div>
              <label className="input-label">Tracking Number</label>
              <input
                type="text"
                className="input-field"
                placeholder="Tracking ID"
                {...register('tracking_number')}
              />
            </div>
          </div>
          <div className="mt-4">
            <label className="input-label">Shipping Address</label>
            <textarea
              rows={2}
              className="input-field resize-none"
              placeholder="Full shipping address..."
              {...register('shipping_address')}
            />
          </div>
        </div>

        {/* Items */}
        <div className="card rounded-2xl shadow-purple overflow-hidden">
          <div className="px-6 py-4 border-b border-surface-100 bg-brand-50/30 flex items-center justify-between">
            <h2 className="section-title text-brand-700">Items</h2>
            <button
              type="button"
              onClick={() => append({ description: '', quantity: 1, unit: 'unit' })}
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
                  <th className="table-header" style={{ minWidth: 280 }}>Description</th>
                  <th className="table-header w-28">Quantity</th>
                  <th className="table-header w-32">Unit</th>
                  <th className="table-header w-10"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-100">
                {fields.map((field, index) => (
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
                      <select className="input-field text-sm" {...register(`items.${index}.unit`)}>
                        <option value="unit">Unit</option>
                        <option value="piece">Piece</option>
                        <option value="kg">Kg</option>
                        <option value="litre">Litre</option>
                        <option value="meter">Meter</option>
                        <option value="box">Box</option>
                        <option value="carton">Carton</option>
                      </select>
                    </td>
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
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Notes */}
        <div className="card rounded-2xl shadow-purple p-6">
          <h2 className="section-title text-brand-700 mb-4">Additional Notes</h2>
          <textarea
            rows={4}
            className="input-field resize-none"
            placeholder="Any additional notes..."
            {...register('notes')}
          />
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
            {isEditing ? 'Update Challan' : 'Create Challan'}
          </button>
        </div>
      </form>
    </div>
  );
}
