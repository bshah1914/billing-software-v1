import React, { useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { ArrowLeftIcon } from '@heroicons/react/24/outline';
import { clientsAPI } from '../services/api';
import LoadingSpinner, { PageLoader } from '../components/common/LoadingSpinner';

export default function ClientForm() {
  const { id } = useParams();
  const isEditing = Boolean(id);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { register, handleSubmit, reset, formState: { errors } } = useForm({
    defaultValues: {
      name: '',
      email: '',
      phone: '',
      company_name: '',
      gst_number: '',
      pan_number: '',
      billing_address: '',
      shipping_address: '',
      city: '',
      state: '',
      pincode: '',
      country: 'India',
      notes: '',
    },
  });

  const { data: client, isLoading: clientLoading } = useQuery({
    queryKey: ['client', id],
    queryFn: () => clientsAPI.get(id),
    select: (res) => res.data,
    enabled: isEditing,
  });

  useEffect(() => {
    if (client && isEditing) reset(client);
  }, [client, isEditing, reset]);

  const createMutation = useMutation({
    mutationFn: (data) => clientsAPI.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['clients'] });
      toast.success('Client created successfully');
      navigate('/clients');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to create client'),
  });

  const updateMutation = useMutation({
    mutationFn: (data) => clientsAPI.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['clients'] });
      queryClient.invalidateQueries({ queryKey: ['client', id] });
      toast.success('Client updated successfully');
      navigate('/clients');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to update client'),
  });

  const onSubmit = (data) => {
    if (isEditing) {
      updateMutation.mutate(data);
    } else {
      createMutation.mutate(data);
    }
  };

  const isSaving = createMutation.isLoading || updateMutation.isLoading;

  if (isEditing && clientLoading) return <PageLoader />;

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <button onClick={() => navigate(-1)} className="p-2 rounded-lg hover:bg-surface-100 transition-colors">
          <ArrowLeftIcon className="h-5 w-5 text-surface-500" />
        </button>
        <h1 className="page-title">{isEditing ? 'Edit Client' : 'New Client'}</h1>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        <div className="card p-6">
          <h2 className="section-title mb-4">Basic Information</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="input-label">Contact Name *</label>
              <input
                type="text"
                className={`input-field ${errors.name ? 'border-red-300' : ''}`}
                placeholder="John Smith"
                {...register('name', { required: 'Name is required' })}
              />
              {errors.name && <p className="input-error">{errors.name.message}</p>}
            </div>
            <div>
              <label className="input-label">Company Name</label>
              <input
                type="text"
                className="input-field"
                placeholder="Acme Inc."
                {...register('company_name')}
              />
            </div>
            <div>
              <label className="input-label">Email *</label>
              <input
                type="email"
                className={`input-field ${errors.email ? 'border-red-300' : ''}`}
                placeholder="john@company.com"
                {...register('email', {
                  required: 'Email is required',
                  pattern: { value: /^\S+@\S+$/i, message: 'Invalid email' },
                })}
              />
              {errors.email && <p className="input-error">{errors.email.message}</p>}
            </div>
            <div>
              <label className="input-label">Phone</label>
              <input
                type="tel"
                className="input-field"
                placeholder="+91 9876543210"
                {...register('phone')}
              />
            </div>
          </div>
        </div>

        <div className="card p-6">
          <h2 className="section-title mb-4">Tax Information</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="input-label">GSTIN</label>
              <input
                type="text"
                className="input-field uppercase"
                placeholder="22AAAAA0000A1Z5"
                {...register('gst_number')}
              />
            </div>
            <div>
              <label className="input-label">PAN</label>
              <input
                type="text"
                className="input-field uppercase"
                placeholder="AAAAA0000A"
                {...register('pan_number')}
              />
            </div>
          </div>
        </div>

        <div className="card p-6">
          <h2 className="section-title mb-4">Address</h2>
          <div className="space-y-4">
            <div>
              <label className="input-label">Billing Address</label>
              <textarea
                rows={3}
                className="input-field resize-none"
                placeholder="Street address, apartment, suite..."
                {...register('billing_address')}
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="input-label">City</label>
                <input type="text" className="input-field" placeholder="Mumbai" {...register('city')} />
              </div>
              <div>
                <label className="input-label">State</label>
                <input type="text" className="input-field" placeholder="Maharashtra" {...register('state')} />
              </div>
              <div>
                <label className="input-label">Pincode</label>
                <input type="text" className="input-field" placeholder="400001" {...register('pincode')} />
              </div>
            </div>
            <div>
              <label className="input-label">Shipping Address (if different)</label>
              <textarea
                rows={3}
                className="input-field resize-none"
                placeholder="Leave blank if same as billing address"
                {...register('shipping_address')}
              />
            </div>
          </div>
        </div>

        <div className="card p-6">
          <h2 className="section-title mb-4">Additional Notes</h2>
          <textarea
            rows={3}
            className="input-field resize-none"
            placeholder="Internal notes about this client..."
            {...register('notes')}
          />
        </div>

        <div className="flex items-center justify-end gap-3 pb-6">
          <button type="button" onClick={() => navigate(-1)} className="btn-secondary">
            Cancel
          </button>
          <button type="submit" disabled={isSaving} className="btn-primary gap-2">
            {isSaving && <LoadingSpinner size="sm" />}
            {isEditing ? 'Update Client' : 'Create Client'}
          </button>
        </div>
      </form>
    </div>
  );
}
