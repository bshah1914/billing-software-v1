import React, { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import {
  BuildingOfficeIcon,
  UsersIcon,
  PaintBrushIcon,
  DocumentTextIcon,
  BanknotesIcon,
  PlusIcon,
  TrashIcon,
} from '@heroicons/react/24/outline';
import { companiesAPI } from '../services/api';
import useAuthStore from '../store/authStore';
import LoadingSpinner, { PageLoader } from '../components/common/LoadingSpinner';

const TABS = [
  { key: 'company', label: 'Company Profile', icon: BuildingOfficeIcon },
  { key: 'banking', label: 'Banking Details', icon: BanknotesIcon },
  { key: 'team', label: 'Team Members', icon: UsersIcon },
  { key: 'branding', label: 'Branding', icon: PaintBrushIcon },
  { key: 'invoice', label: 'Invoice Settings', icon: DocumentTextIcon },
];

export default function Settings() {
  const [activeTab, setActiveTab] = useState('company');

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">Settings</h1>
          <p className="mt-1 text-sm text-surface-500">Manage your account and preferences</p>
        </div>
      </div>

      <div className="flex flex-col lg:flex-row gap-6">
        <nav className="lg:w-60 flex-shrink-0">
          <div className="card p-2 flex lg:flex-col gap-1 overflow-x-auto">
            {TABS.map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                className={`flex items-center gap-2.5 w-full px-3 py-2.5 rounded-xl text-[13px] font-medium transition-all whitespace-nowrap ${
                  activeTab === tab.key
                    ? 'bg-brand-50 text-brand-700 shadow-sm border border-brand-100'
                    : 'text-surface-600 hover:bg-surface-50 hover:text-surface-900'
                }`}
              >
                <tab.icon className={`h-4 w-4 flex-shrink-0 ${activeTab === tab.key ? 'text-brand-500' : 'text-surface-400'}`} />
                {tab.label}
              </button>
            ))}
          </div>
        </nav>

        <div className="flex-1 min-w-0">
          {activeTab === 'company' && <CompanyProfileTab />}
          {activeTab === 'banking' && <BankingDetailsTab />}
          {activeTab === 'team' && <TeamMembersTab />}
          {activeTab === 'branding' && <BrandingTab />}
          {activeTab === 'invoice' && <InvoiceSettingsTab />}
        </div>
      </div>
    </div>
  );
}

function CompanyProfileTab() {
  const queryClient = useQueryClient();
  const { register, handleSubmit, reset, formState: { errors, isDirty } } = useForm();

  const { data: company, isLoading } = useQuery({
    queryKey: ['company'],
    queryFn: () => companiesAPI.getCompany(),
    select: (res) => res.data,
  });

  useEffect(() => {
    if (company) reset(company);
  }, [company, reset]);

  const updateMutation = useMutation({
    mutationFn: (data) => companiesAPI.updateCompany(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['company'] });
      toast.success('Company profile updated');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to update'),
  });

  if (isLoading) return <PageLoader />;

  return (
    <form onSubmit={handleSubmit((data) => updateMutation.mutate(data))} className="space-y-6 animate-fade-in">
      <div className="card p-6">
        <h2 className="text-base font-semibold text-surface-900 mb-4">Company Information</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="input-label">Company Name *</label>
            <input
              type="text"
              className={`input-field ${errors.name ? 'border-red-300' : ''}`}
              {...register('name', { required: 'Company name is required' })}
            />
            {errors.name && <p className="input-error">{errors.name.message}</p>}
          </div>
          <div>
            <label className="input-label">Email</label>
            <input type="email" className="input-field" {...register('email')} />
          </div>
          <div>
            <label className="input-label">Phone</label>
            <input type="tel" className="input-field" {...register('phone')} />
          </div>
          <div>
            <label className="input-label">Website</label>
            <input type="url" className="input-field" placeholder="https://" {...register('website')} />
          </div>
        </div>
      </div>

      <div className="card p-6">
        <h2 className="text-base font-semibold text-surface-900 mb-4">Tax Details</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="input-label">GSTIN</label>
            <input type="text" className="input-field uppercase" placeholder="22AAAAA0000A1Z5" {...register('gst_number')} />
          </div>
          <div>
            <label className="input-label">PAN</label>
            <input type="text" className="input-field uppercase" placeholder="AAAAA0000A" {...register('pan_number')} />
          </div>
          <div>
            <label className="input-label">CIN</label>
            <input type="text" className="input-field uppercase" {...register('cin_number')} />
          </div>
        </div>
      </div>

      <div className="card p-6">
        <h2 className="text-base font-semibold text-surface-900 mb-4">Address</h2>
        <div className="space-y-4">
          <div>
            <label className="input-label">Address Line 1</label>
            <input type="text" className="input-field" placeholder="Street address" {...register('address_line1')} />
          </div>
          <div>
            <label className="input-label">Address Line 2</label>
            <input type="text" className="input-field" placeholder="Apartment, suite, etc." {...register('address_line2')} />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="input-label">City</label>
              <input type="text" className="input-field" {...register('city')} />
            </div>
            <div>
              <label className="input-label">State</label>
              <input type="text" className="input-field" {...register('state')} />
            </div>
            <div>
              <label className="input-label">Pincode</label>
              <input type="text" className="input-field" {...register('pincode')} />
            </div>
          </div>
        </div>
      </div>

      <div className="flex justify-end">
        <button type="submit" disabled={!isDirty || updateMutation.isPending} className="btn-primary gap-2">
          {updateMutation.isPending && <LoadingSpinner size="sm" />}
          Save Changes
        </button>
      </div>
    </form>
  );
}

function BankingDetailsTab() {
  const queryClient = useQueryClient();
  const { register, handleSubmit, reset, formState: { isDirty } } = useForm();

  const { data: company, isLoading } = useQuery({
    queryKey: ['company'],
    queryFn: () => companiesAPI.getCompany(),
    select: (res) => res.data,
  });

  useEffect(() => {
    if (company) {
      reset({
        bank_name: company.bank_name || '',
        bank_account_name: company.bank_account_name || '',
        bank_account_number: company.bank_account_number || '',
        bank_ifsc_code: company.bank_ifsc_code || '',
        bank_branch: company.bank_branch || '',
        bank_swift_code: company.bank_swift_code || '',
        upi_id: company.upi_id || '',
      });
    }
  }, [company, reset]);

  const updateMutation = useMutation({
    mutationFn: (data) => companiesAPI.updateCompany(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['company'] });
      toast.success('Banking details saved');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to save'),
  });

  if (isLoading) return <PageLoader />;

  return (
    <form onSubmit={handleSubmit((data) => updateMutation.mutate(data))} className="space-y-6 animate-fade-in">
      <div className="card p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="p-2.5 rounded-xl bg-brand-50">
            <BanknotesIcon className="h-5 w-5 text-brand-500" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-surface-900">Bank Account Details</h2>
            <p className="text-xs text-surface-400 mt-0.5">This will appear on your invoices for payments</p>
          </div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="input-label">Bank Name</label>
            <input type="text" className="input-field" placeholder="e.g. State Bank of India" {...register('bank_name')} />
          </div>
          <div>
            <label className="input-label">Account Holder Name</label>
            <input type="text" className="input-field" placeholder="e.g. Acme Pvt Ltd" {...register('bank_account_name')} />
          </div>
          <div>
            <label className="input-label">Account Number</label>
            <input type="text" className="input-field font-mono" placeholder="e.g. 1234567890123" {...register('bank_account_number')} />
          </div>
          <div>
            <label className="input-label">IFSC Code</label>
            <input type="text" className="input-field font-mono uppercase" placeholder="e.g. SBIN0001234" {...register('bank_ifsc_code')} />
          </div>
          <div>
            <label className="input-label">Branch</label>
            <input type="text" className="input-field" placeholder="e.g. Andheri West, Mumbai" {...register('bank_branch')} />
          </div>
          <div>
            <label className="input-label">SWIFT Code (for international)</label>
            <input type="text" className="input-field font-mono uppercase" placeholder="e.g. SBININBB" {...register('bank_swift_code')} />
          </div>
        </div>
      </div>

      <div className="card p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="p-2.5 rounded-xl bg-emerald-50">
            <svg className="h-5 w-5 text-emerald-600" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
            </svg>
          </div>
          <div>
            <h2 className="text-base font-semibold text-surface-900">UPI Payment</h2>
            <p className="text-xs text-surface-400 mt-0.5">Accept payments via UPI</p>
          </div>
        </div>
        <div className="max-w-md">
          <label className="input-label">UPI ID</label>
          <input type="text" className="input-field font-mono" placeholder="e.g. yourcompany@upi" {...register('upi_id')} />
          <p className="text-[11px] text-surface-400 mt-1.5">This UPI ID will be shown on invoices for quick payments</p>
        </div>
      </div>

      <div className="card p-5 bg-amber-50/50 border-amber-200/60">
        <div className="flex gap-3">
          <svg className="h-5 w-5 text-amber-500 flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
          </svg>
          <div>
            <p className="text-sm font-medium text-amber-800">Important</p>
            <p className="text-xs text-amber-700 mt-0.5">Banking details will be printed on all invoices and shared with clients. Please ensure the information is accurate.</p>
          </div>
        </div>
      </div>

      <div className="flex justify-end">
        <button type="submit" disabled={!isDirty || updateMutation.isPending} className="btn-primary gap-2">
          {updateMutation.isPending && <LoadingSpinner size="sm" />}
          Save Banking Details
        </button>
      </div>
    </form>
  );
}

function TeamMembersTab() {
  const { user } = useAuthStore();
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('accountant');

  const handleInvite = (e) => {
    e.preventDefault();
    if (!inviteEmail) return;
    toast.success(`Invitation sent to ${inviteEmail}`);
    setInviteEmail('');
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="card p-6">
        <h2 className="text-base font-semibold text-surface-900 mb-4">Invite Team Member</h2>
        <form onSubmit={handleInvite} className="flex flex-col sm:flex-row gap-3">
          <input
            type="email"
            value={inviteEmail}
            onChange={(e) => setInviteEmail(e.target.value)}
            placeholder="colleague@company.com"
            className="input-field flex-1"
          />
          <select
            value={inviteRole}
            onChange={(e) => setInviteRole(e.target.value)}
            className="input-field sm:w-40"
          >
            <option value="admin">Admin</option>
            <option value="accountant">Accountant</option>
            <option value="viewer">Viewer</option>
          </select>
          <button type="submit" className="btn-primary gap-2">
            <PlusIcon className="h-4 w-4" />
            Invite
          </button>
        </form>
      </div>

      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-surface-100">
          <h2 className="text-base font-semibold text-surface-900">Team Members</h2>
        </div>
        <div className="divide-y divide-surface-100">
          <div className="flex items-center justify-between px-6 py-4">
            <div className="flex items-center gap-3">
              <div className="h-9 w-9 rounded-xl bg-brand-gradient flex items-center justify-center shadow-sm">
                <span className="text-sm font-bold text-white">
                  {user?.name?.charAt(0)?.toUpperCase() || 'U'}
                </span>
              </div>
              <div>
                <p className="text-sm font-medium text-surface-900">{user?.name || 'You'}</p>
                <p className="text-xs text-surface-500">{user?.email || ''}</p>
              </div>
            </div>
            <span className="inline-flex items-center px-2.5 py-1 rounded-lg text-xs font-semibold bg-brand-50 text-brand-700 capitalize">
              {user?.role || 'owner'}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

function BrandingTab() {
  const queryClient = useQueryClient();
  const [brandColor, setBrandColor] = useState('#7D3BDF');
  const [logoPreview, setLogoPreview] = useState(null);
  const [invoiceTheme, setInvoiceTheme] = useState(() => localStorage.getItem('invoice_theme') || 'classic');

  const { data: company } = useQuery({
    queryKey: ['company'],
    queryFn: () => companiesAPI.getCompany(),
    select: (res) => res.data,
  });

  useEffect(() => {
    if (company?.brand_color) setBrandColor(company.brand_color);
    if (company?.logo_url) setLogoPreview(company.logo_url);
  }, [company]);

  const handleLogoUpload = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onloadend = () => setLogoPreview(reader.result);
      reader.readAsDataURL(file);
    }
  };

  const handleSave = async () => {
    try {
      await companiesAPI.updateCompany({ brand_color: brandColor });
      localStorage.setItem('invoice_theme', invoiceTheme);
      queryClient.invalidateQueries({ queryKey: ['company'] });
      toast.success('Branding settings saved');
    } catch {
      toast.error('Failed to save branding');
    }
  };

  const APP_THEMES = [
    { name: 'Royal Purple', color: '#7D3BDF', bg: 'from-purple-500 to-purple-900' },
    { name: 'Ocean Blue', color: '#2563eb', bg: 'from-blue-500 to-blue-900' },
    { name: 'Emerald Green', color: '#059669', bg: 'from-emerald-500 to-emerald-900' },
    { name: 'Sunset Orange', color: '#ea580c', bg: 'from-orange-500 to-orange-900' },
    { name: 'Rose Pink', color: '#E6007B', bg: 'from-pink-500 to-pink-900' },
    { name: 'Slate Gray', color: '#475569', bg: 'from-slate-500 to-slate-900' },
  ];

  const INVOICE_THEMES = [
    { key: 'classic', name: 'Classic Blue', color: '#2563eb', desc: 'Clean corporate style with blue accents' },
    { key: 'purple', name: 'Modern Purple', color: '#7D3BDF', desc: 'Refrens-inspired purple gradient' },
    { key: 'dark', name: 'Minimal Dark', color: '#e94560', desc: 'Elegant dark background with red accents' },
    { key: 'green', name: 'Elegant Green', color: '#059669', desc: 'Fresh and professional green theme' },
    { key: 'orange', name: 'Warm Orange', color: '#ea580c', desc: 'Bold and energetic orange design' },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Logo */}
      <div className="card p-6">
        <h2 className="text-base font-semibold text-surface-900 mb-4">Company Logo</h2>
        <div className="flex items-start gap-6">
          <div className="h-24 w-24 rounded-2xl border-2 border-dashed border-surface-300 flex items-center justify-center bg-surface-50 overflow-hidden">
            {logoPreview ? (
              <img src={logoPreview} alt="Logo" className="h-full w-full object-contain" />
            ) : (
              <PaintBrushIcon className="h-8 w-8 text-surface-300" />
            )}
          </div>
          <div>
            <label className="btn-secondary cursor-pointer">
              Upload Logo
              <input type="file" accept="image/*" onChange={handleLogoUpload} className="hidden" />
            </label>
            <p className="text-xs text-surface-400 mt-2">PNG, JPG up to 2MB. Recommended: 200x200px</p>
          </div>
        </div>
      </div>

      {/* App Brand Color */}
      <div className="card p-6">
        <h2 className="text-base font-semibold text-surface-900 mb-1">App Theme Color</h2>
        <p className="text-xs text-surface-400 mb-5">Choose your brand color for the dashboard</p>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
          {APP_THEMES.map((theme) => (
            <button
              key={theme.color}
              onClick={() => setBrandColor(theme.color)}
              className={`relative p-4 rounded-2xl border-2 transition-all duration-200 text-left ${
                brandColor === theme.color
                  ? 'border-surface-900 shadow-lg scale-[1.02]'
                  : 'border-surface-200 hover:border-surface-300 hover:shadow-sm'
              }`}
            >
              <div className="flex items-center gap-3 mb-3">
                <div
                  className="h-10 w-10 rounded-xl shadow-md"
                  style={{ background: `linear-gradient(135deg, ${theme.color}, ${theme.color}dd)` }}
                />
                <span className="text-sm font-semibold text-surface-800">{theme.name}</span>
              </div>
              <div className="flex gap-1.5">
                <div className="h-2 flex-1 rounded-full" style={{ backgroundColor: theme.color, opacity: 1 }} />
                <div className="h-2 flex-1 rounded-full" style={{ backgroundColor: theme.color, opacity: 0.6 }} />
                <div className="h-2 flex-1 rounded-full" style={{ backgroundColor: theme.color, opacity: 0.3 }} />
              </div>
              {brandColor === theme.color && (
                <div className="absolute top-2 right-2 h-5 w-5 rounded-full bg-surface-900 flex items-center justify-center">
                  <svg className="h-3 w-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                  </svg>
                </div>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Invoice PDF Theme */}
      <div className="card p-6">
        <h2 className="text-base font-semibold text-surface-900 mb-1">Invoice PDF Theme</h2>
        <p className="text-xs text-surface-400 mb-5">Choose the default theme for your invoice PDFs</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {INVOICE_THEMES.map((theme) => (
            <button
              key={theme.key}
              onClick={() => setInvoiceTheme(theme.key)}
              className={`relative p-4 rounded-2xl border-2 transition-all duration-200 text-left ${
                invoiceTheme === theme.key
                  ? 'border-surface-900 shadow-lg scale-[1.02]'
                  : 'border-surface-200 hover:border-surface-300 hover:shadow-sm'
              }`}
            >
              {/* Mini invoice preview */}
              <div className="mb-3 p-3 rounded-xl bg-surface-50 border border-surface-100">
                <div className="flex justify-between items-start mb-2">
                  <div>
                    <div className="h-1.5 w-16 rounded-full mb-1" style={{ backgroundColor: theme.color }} />
                    <div className="h-1 w-10 rounded-full bg-surface-300" />
                  </div>
                  <div className="h-3 w-12 rounded" style={{ backgroundColor: theme.color, opacity: 0.2 }}>
                    <div className="h-full w-full flex items-center justify-center">
                      <span style={{ fontSize: '5px', color: theme.color, fontWeight: 700 }}>INVOICE</span>
                    </div>
                  </div>
                </div>
                <div className="space-y-1">
                  <div className="h-1 w-full rounded-full" style={{ backgroundColor: theme.color, opacity: 0.15 }} />
                  <div className="h-1 w-3/4 rounded-full bg-surface-200" />
                  <div className="h-1 w-5/6 rounded-full bg-surface-200" />
                </div>
                <div className="mt-2 flex justify-end">
                  <div className="h-2 w-14 rounded" style={{ backgroundColor: theme.color, opacity: 0.3 }} />
                </div>
              </div>
              <div className="flex items-center gap-2">
                <div className="h-4 w-4 rounded-md" style={{ backgroundColor: theme.color }} />
                <span className="text-sm font-semibold text-surface-800">{theme.name}</span>
              </div>
              <p className="text-[11px] text-surface-400 mt-1">{theme.desc}</p>
              {invoiceTheme === theme.key && (
                <div className="absolute top-2 right-2 h-5 w-5 rounded-full bg-surface-900 flex items-center justify-center">
                  <svg className="h-3 w-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                  </svg>
                </div>
              )}
            </button>
          ))}
        </div>
      </div>

      <div className="flex justify-end">
        <button onClick={handleSave} className="btn-primary">Save Branding</button>
      </div>
    </div>
  );
}

function InvoiceSettingsTab() {
  const queryClient = useQueryClient();

  const { data: company } = useQuery({
    queryKey: ['company'],
    queryFn: () => companiesAPI.getCompany(),
    select: (res) => res.data,
  });

  const { register, handleSubmit, reset } = useForm({
    defaultValues: {
      invoice_prefix: 'INV',
      next_invoice_number: 1,
    },
  });

  useEffect(() => {
    if (company) {
      reset({
        invoice_prefix: company.invoice_prefix || 'INV',
        next_invoice_number: company.next_invoice_number || 1,
      });
    }
  }, [company, reset]);

  const onSubmit = async (data) => {
    try {
      await companiesAPI.updateCompany({
        invoice_prefix: data.invoice_prefix,
      });
      queryClient.invalidateQueries({ queryKey: ['company'] });
      toast.success('Invoice settings saved');
    } catch {
      toast.error('Failed to save settings');
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6 animate-fade-in">
      <div className="card p-6">
        <h2 className="text-base font-semibold text-surface-900 mb-4">Invoice Numbering</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="input-label">Prefix</label>
            <input type="text" className="input-field font-mono" {...register('invoice_prefix')} />
          </div>
          <div>
            <label className="input-label">Next Number</label>
            <input type="number" className="input-field" {...register('next_invoice_number', { valueAsNumber: true })} />
          </div>
          <div>
            <label className="input-label">Preview</label>
            <input
              type="text"
              className="input-field bg-surface-50"
              value={`${company?.invoice_prefix || 'INV'}-${String(company?.next_invoice_number || 1).padStart(4, '0')}`}
              disabled
            />
          </div>
        </div>
      </div>

      <div className="card p-6">
        <h2 className="text-base font-semibold text-surface-900 mb-4">Default Payment Terms</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="input-label">Default Due Days</label>
            <select className="input-field" defaultValue="30">
              <option value="7">Net 7</option>
              <option value="15">Net 15</option>
              <option value="30">Net 30</option>
              <option value="45">Net 45</option>
              <option value="60">Net 60</option>
            </select>
          </div>
          <div>
            <label className="input-label">Currency</label>
            <select className="input-field" defaultValue="INR">
              <option value="INR">INR - Indian Rupee</option>
              <option value="USD">USD - US Dollar</option>
              <option value="EUR">EUR - Euro</option>
              <option value="GBP">GBP - British Pound</option>
            </select>
          </div>
        </div>
      </div>

      <div className="flex justify-end">
        <button type="submit" className="btn-primary">Save Settings</button>
      </div>
    </form>
  );
}
