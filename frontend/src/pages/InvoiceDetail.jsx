import React, { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { format } from 'date-fns';
import {
  ArrowLeftIcon,
  PencilSquareIcon,
  PaperAirplaneIcon,
  ArrowDownTrayIcon,
  CreditCardIcon,
  DocumentDuplicateIcon,
  TrashIcon,
  EnvelopeIcon,
  PhoneIcon,
  MapPinIcon,
  BuildingOfficeIcon,
  CheckCircleIcon,
  BanknotesIcon,
  ClockIcon,
  CalendarDaysIcon,
} from '@heroicons/react/24/outline';
import { invoicesAPI, companiesAPI } from '../services/api';
import StatusBadge from '../components/common/StatusBadge';
import Modal from '../components/common/Modal';
import { PageLoader } from '../components/common/LoadingSpinner';

export default function InvoiceDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [paymentAmount, setPaymentAmount] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('bank_transfer');
  const [paymentReference, setPaymentReference] = useState('');
  const [sharingWhatsapp, setSharingWhatsapp] = useState(false);

  const { data: invoice, isLoading } = useQuery({
    queryKey: ['invoice', id],
    queryFn: () => invoicesAPI.get(id),
    select: (res) => res.data,
  });

  const { data: company } = useQuery({
    queryKey: ['company'],
    queryFn: () => companiesAPI.getCompany(),
    select: (res) => res.data,
  });

  const sendMutation = useMutation({
    mutationFn: () => invoicesAPI.send(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['invoice', id] });
      toast.success('Invoice sent successfully');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to send invoice'),
  });

  const deleteMutation = useMutation({
    mutationFn: () => invoicesAPI.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['invoices'] });
      toast.success('Invoice deleted');
      navigate('/invoices');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to delete invoice'),
  });

  const paymentMutation = useMutation({
    mutationFn: (data) => invoicesAPI.recordPayment(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['invoice', id] });
      setShowPaymentModal(false);
      setPaymentAmount('');
      setPaymentReference('');
      toast.success('Payment recorded');
    },
    onError: (err) => toast.error(err.response?.data?.detail || 'Failed to record payment'),
  });

  const [pdfTheme, setPdfTheme] = useState(() => localStorage.getItem('invoice_theme') || 'classic');
  const [showThemeMenu, setShowThemeMenu] = useState(false);

  const PDF_THEMES = [
    { key: 'classic', name: 'Classic Blue', color: '#2563eb', bg: 'bg-blue-500' },
    { key: 'purple', name: 'Modern Purple', color: '#7D3BDF', bg: 'bg-purple-500' },
    { key: 'dark', name: 'Minimal Dark', color: '#e94560', bg: 'bg-rose-500' },
    { key: 'green', name: 'Elegant Green', color: '#059669', bg: 'bg-emerald-500' },
    { key: 'orange', name: 'Warm Orange', color: '#ea580c', bg: 'bg-orange-500' },
  ];

  const handleDownloadPdf = async (theme) => {
    const selectedTheme = theme || pdfTheme;
    try {
      const response = await invoicesAPI.downloadPdf(id, selectedTheme);
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `invoice-${invoice?.invoice_number || 'invoice'}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      setShowThemeMenu(false);
      localStorage.setItem('invoice_theme', selectedTheme);
      setPdfTheme(selectedTheme);
    } catch (err) {
      toast.error('Failed to download PDF');
    }
  };

  const handleShareWhatsapp = async () => {
    setSharingWhatsapp(true);
    try {
      const response = await invoicesAPI.shareWhatsapp(id);
      const url = response.data?.url || response.data?.whatsapp_url;
      if (url) {
        window.open(url, '_blank');
        toast.success('Opening WhatsApp...');
      } else {
        toast.error('No WhatsApp URL returned');
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to share via WhatsApp');
    } finally {
      setSharingWhatsapp(false);
    }
  };

  const handleRecordPayment = () => {
    paymentMutation.mutate({
      amount: parseFloat(paymentAmount),
      payment_method: paymentMethod,
      reference: paymentReference,
      payment_date: new Date().toISOString().split('T')[0],
    });
  };

  const handleDuplicate = () => {
    navigate(`/invoices/new?duplicate=${id}`);
  };

  const formatCurrency = (amount) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 2 }).format(amount || 0);

  if (isLoading) return <PageLoader />;
  if (!invoice) return <div className="text-center py-20 text-surface-500">Invoice not found</div>;

  const balanceDue = invoice.balance_due ?? 0;
  const amountPaid = (invoice.total_amount || 0) - balanceDue;

  const paymentMethodIcons = {
    bank_transfer: BanknotesIcon,
    cash: BanknotesIcon,
    upi: CreditCardIcon,
    cheque: DocumentDuplicateIcon,
    credit_card: CreditCardIcon,
    other: BanknotesIcon,
  };

  return (
    <div className="max-w-6xl mx-auto space-y-6 pb-10">
      {/* ===== HEADER CARD ===== */}
      <div className="card rounded-2xl shadow-purple overflow-hidden">
        <div className="bg-gradient-to-r from-brand-600 via-brand-500 to-purple-500 px-8 py-6">
          <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-5">
            {/* Left: Invoice info */}
            <div className="flex items-center gap-4">
              <button
                onClick={() => navigate('/invoices')}
                className="p-2.5 rounded-xl bg-white/10 hover:bg-white/20 backdrop-blur-sm transition-all"
              >
                <ArrowLeftIcon className="h-5 w-5 text-white" />
              </button>
              <div>
                <div className="flex items-center gap-3 flex-wrap">
                  <h1 className="text-2xl font-bold text-white tracking-tight">{invoice.invoice_number}</h1>
                  <StatusBadge status={invoice.status} />
                </div>
                <div className="flex items-center gap-4 mt-1.5">
                  <span className="text-sm text-white/70 flex items-center gap-1.5">
                    <CalendarDaysIcon className="h-3.5 w-3.5" />
                    {invoice.issue_date ? format(new Date(invoice.issue_date), 'dd MMM yyyy') : '-'}
                  </span>
                  {invoice.due_date && (
                    <span className="text-sm text-white/70 flex items-center gap-1.5">
                      <ClockIcon className="h-3.5 w-3.5" />
                      Due {format(new Date(invoice.due_date), 'dd MMM yyyy')}
                    </span>
                  )}
                </div>
              </div>
            </div>

            {/* Right: Action buttons */}
            <div className="flex items-center gap-2 flex-wrap">
              {invoice.status === 'draft' && (
                <button
                  onClick={() => navigate(`/invoices/${id}/edit`)}
                  className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-medium rounded-xl bg-white/10 hover:bg-white/20 text-white backdrop-blur-sm transition-all"
                >
                  <PencilSquareIcon className="h-4 w-4" /> Edit
                </button>
              )}
              {(invoice.status === 'draft' || invoice.status === 'sent') && (
                <button
                  onClick={() => sendMutation.mutate()}
                  disabled={sendMutation.isPending}
                  className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-medium rounded-xl bg-white/10 hover:bg-white/20 text-white backdrop-blur-sm transition-all disabled:opacity-50"
                >
                  <PaperAirplaneIcon className="h-4 w-4" />
                  {sendMutation.isPending ? 'Sending...' : 'Send'}
                </button>
              )}

              {/* PDF Dropdown */}
              <div className="relative">
                <button
                  onClick={() => setShowThemeMenu(!showThemeMenu)}
                  className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-medium rounded-xl bg-white/10 hover:bg-white/20 text-white backdrop-blur-sm transition-all"
                >
                  <ArrowDownTrayIcon className="h-4 w-4" /> PDF
                  <svg className="h-3 w-3 ml-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
                  </svg>
                </button>
                {showThemeMenu && (
                  <>
                    <div className="fixed inset-0 z-40" onClick={() => setShowThemeMenu(false)} />
                    <div className="absolute right-0 mt-2 w-64 bg-white rounded-2xl border border-surface-200 shadow-float animate-fade-in overflow-hidden z-50">
                      <div className="px-4 py-3 border-b border-surface-100 bg-surface-50/50">
                        <p className="text-[11px] font-bold text-surface-400 uppercase tracking-wider">Choose PDF Theme</p>
                      </div>
                      {PDF_THEMES.map((t) => (
                        <button
                          key={t.key}
                          onClick={() => handleDownloadPdf(t.key)}
                          className="flex items-center gap-3 w-full px-4 py-3 text-sm text-surface-700 hover:bg-brand-50 transition-colors group"
                        >
                          <div
                            className="h-6 w-6 rounded-full flex-shrink-0 ring-2 ring-offset-2 ring-transparent group-hover:ring-brand-300 transition-all"
                            style={{ backgroundColor: t.color }}
                          />
                          <span className="font-medium">{t.name}</span>
                          {t.key === pdfTheme && (
                            <CheckCircleIcon className="h-5 w-5 ml-auto text-brand-500" />
                          )}
                        </button>
                      ))}
                    </div>
                  </>
                )}
              </div>

              {/* Record Payment */}
              {invoice.status !== 'paid' && invoice.status !== 'cancelled' && invoice.status !== 'draft' && (
                <button
                  onClick={() => { setPaymentAmount(String(balanceDue)); setShowPaymentModal(true); }}
                  className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-semibold rounded-xl bg-white text-brand-600 hover:bg-brand-50 shadow-sm transition-all"
                >
                  <CreditCardIcon className="h-4 w-4" /> Record Payment
                </button>
              )}

              {/* WhatsApp Share */}
              <button
                onClick={handleShareWhatsapp}
                disabled={sharingWhatsapp}
                className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-medium rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white transition-all disabled:opacity-50"
                title="Share via WhatsApp"
              >
                <svg className="h-4 w-4" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/>
                </svg>
                {sharingWhatsapp ? 'Sharing...' : 'WhatsApp'}
              </button>

              {/* Duplicate */}
              <button
                onClick={handleDuplicate}
                className="p-2 rounded-xl bg-white/10 hover:bg-white/20 text-white transition-all"
                title="Duplicate Invoice"
              >
                <DocumentDuplicateIcon className="h-4 w-4" />
              </button>

              {/* Delete */}
              {invoice.status === 'draft' && (
                <button
                  onClick={() => { if (window.confirm('Delete this invoice?')) deleteMutation.mutate(); }}
                  className="p-2 rounded-xl bg-red-500/20 hover:bg-red-500/40 text-white transition-all"
                  title="Delete Invoice"
                >
                  <TrashIcon className="h-4 w-4" />
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* ===== TWO-COLUMN LAYOUT: Details + Summary ===== */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Company & Invoice Info */}
        <div className="lg:col-span-2 space-y-6">
          {/* Company Info Card */}
          <div className="card rounded-2xl hover:shadow-purple transition-shadow p-6">
            <div className="flex flex-col md:flex-row justify-between gap-6 mb-6 pb-6 border-b border-surface-100">
              <div>
                <p className="text-[10px] font-bold text-brand-400 uppercase tracking-widest mb-2">From</p>
                <h2 className="text-lg font-bold text-surface-900">{invoice.company_name || 'Your Company'}</h2>
                <p className="text-sm text-surface-500 whitespace-pre-line mt-1">{invoice.company_address || ''}</p>
                {invoice.company_gstin && (
                  <p className="text-xs text-surface-400 mt-2 font-mono bg-surface-50 inline-block px-2 py-0.5 rounded-lg">
                    GSTIN: {invoice.company_gstin}
                  </p>
                )}
              </div>
              <div className="text-right">
                <div className="inline-flex items-center gap-2 bg-gradient-to-r from-brand-500 to-purple-500 text-white px-5 py-2 rounded-xl">
                  <span className="text-xl font-bold tracking-tight">INVOICE</span>
                </div>
                <div className="mt-4 space-y-2">
                  <div className="flex items-center justify-end gap-3 text-sm">
                    <span className="text-surface-400">Invoice No.</span>
                    <span className="font-semibold text-surface-800 bg-surface-50 px-2.5 py-0.5 rounded-lg">{invoice.invoice_number}</span>
                  </div>
                  <div className="flex items-center justify-end gap-3 text-sm">
                    <span className="text-surface-400">Date</span>
                    <span className="text-surface-700">{invoice.issue_date ? format(new Date(invoice.issue_date), 'dd MMM yyyy') : '-'}</span>
                  </div>
                  <div className="flex items-center justify-end gap-3 text-sm">
                    <span className="text-surface-400">Due Date</span>
                    <span className="text-surface-700">{invoice.due_date ? format(new Date(invoice.due_date), 'dd MMM yyyy') : '-'}</span>
                  </div>
                </div>
              </div>
            </div>

            {/* Line Items Table */}
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="bg-gradient-to-r from-brand-500 to-purple-500">
                    <th className="text-left py-3 px-4 text-xs font-semibold text-white uppercase tracking-wider rounded-tl-xl">#</th>
                    <th className="text-left py-3 px-4 text-xs font-semibold text-white uppercase tracking-wider">Description</th>
                    <th className="text-center py-3 px-4 text-xs font-semibold text-white uppercase tracking-wider">Qty</th>
                    <th className="text-right py-3 px-4 text-xs font-semibold text-white uppercase tracking-wider">Price</th>
                    <th className="text-right py-3 px-4 text-xs font-semibold text-white uppercase tracking-wider">Tax</th>
                    <th className="text-right py-3 px-4 text-xs font-semibold text-white uppercase tracking-wider rounded-tr-xl">Amount</th>
                  </tr>
                </thead>
                <tbody>
                  {(invoice.items || []).map((item, idx) => (
                    <tr key={idx} className={`${idx % 2 === 0 ? 'bg-white' : 'bg-brand-50/30'} hover:bg-brand-50/60 transition-colors`}>
                      <td className="py-3.5 px-4 text-sm text-surface-400 font-mono">{idx + 1}</td>
                      <td className="py-3.5 px-4">
                        <span className="text-sm text-surface-800 font-medium">{item.description}</span>
                        {item.hsn_code && (
                          <span className="ml-2 text-[10px] text-surface-400 bg-surface-100 px-1.5 py-0.5 rounded">HSN: {item.hsn_code}</span>
                        )}
                      </td>
                      <td className="py-3.5 px-4 text-sm text-surface-600 text-center">{item.quantity}</td>
                      <td className="py-3.5 px-4 text-sm text-surface-600 text-right font-mono">{formatCurrency(item.unit_price)}</td>
                      <td className="py-3.5 px-4 text-sm text-surface-600 text-right">
                        <span className="bg-amber-50 text-amber-700 px-2 py-0.5 rounded-full text-xs font-medium">{Number(item.tax_rate)}%</span>
                      </td>
                      <td className="py-3.5 px-4 text-sm text-surface-900 font-semibold text-right font-mono">{formatCurrency(item.line_total)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Totals */}
            <div className="flex justify-end mt-6">
              <div className="w-full max-w-sm">
                <div className="space-y-3 bg-surface-50/50 rounded-2xl p-5">
                  <div className="flex justify-between text-sm">
                    <span className="text-surface-500">Subtotal</span>
                    <span className="font-medium text-surface-700 font-mono">{formatCurrency(invoice.subtotal)}</span>
                  </div>
                  {(invoice.discount_amount || 0) > 0 && (
                    <div className="flex justify-between text-sm">
                      <span className="text-surface-500">Discount</span>
                      <span className="font-medium text-red-500 font-mono">-{formatCurrency(invoice.discount_amount)}</span>
                    </div>
                  )}
                  {(invoice.tax_amount || 0) > 0 && (
                    <div className="flex justify-between text-sm">
                      <span className="text-surface-500">Tax</span>
                      <span className="font-medium text-surface-700 font-mono">{formatCurrency(invoice.tax_amount)}</span>
                    </div>
                  )}
                  <div className="h-px bg-gradient-to-r from-brand-200 to-purple-200" />
                  <div className="flex justify-between items-center pt-1">
                    <span className="text-base font-bold text-surface-900">Total</span>
                    <span className="text-xl font-bold bg-gradient-to-r from-brand-600 to-purple-600 bg-clip-text text-transparent font-mono">
                      {formatCurrency(invoice.total_amount)}
                    </span>
                  </div>
                  {amountPaid > 0 && (
                    <div className="flex justify-between text-sm">
                      <span className="text-emerald-600 font-medium">Amount Paid</span>
                      <span className="font-semibold text-emerald-600 font-mono">-{formatCurrency(amountPaid)}</span>
                    </div>
                  )}
                  {balanceDue > 0 && (
                    <>
                      <div className="h-px bg-red-100" />
                      <div className="flex justify-between items-center pt-1">
                        <span className="text-base font-bold text-red-600">Balance Due</span>
                        <span className="text-lg font-bold text-red-600 font-mono">{formatCurrency(balanceDue)}</span>
                      </div>
                    </>
                  )}
                </div>
              </div>
            </div>

            {/* Notes & Terms */}
            {(invoice.notes || invoice.terms) && (
              <div className="mt-6 pt-6 border-t border-surface-100 grid grid-cols-1 md:grid-cols-2 gap-6">
                {invoice.notes && (
                  <div className="bg-amber-50/50 rounded-xl p-4 border border-amber-100">
                    <p className="text-[10px] font-bold text-amber-500 uppercase tracking-widest mb-2">Notes</p>
                    <p className="text-sm text-surface-600 whitespace-pre-line">{invoice.notes}</p>
                  </div>
                )}
                {invoice.terms && (
                  <div className="bg-surface-50 rounded-xl p-4 border border-surface-100">
                    <p className="text-[10px] font-bold text-surface-400 uppercase tracking-widest mb-2">Terms & Conditions</p>
                    <p className="text-sm text-surface-600 whitespace-pre-line">{invoice.terms}</p>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Summary + Client Info */}
        <div className="space-y-6">
          {/* Summary Card */}
          <div className="card rounded-2xl overflow-hidden hover:shadow-purple transition-shadow">
            <div className="bg-gradient-to-br from-brand-500 to-purple-600 p-6 text-white">
              <p className="text-xs font-medium text-white/70 uppercase tracking-wider">Total Amount</p>
              <p className="text-3xl font-bold mt-1 tracking-tight">{formatCurrency(invoice.total_amount)}</p>
            </div>
            <div className="p-5 space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="h-8 w-8 rounded-xl bg-emerald-50 flex items-center justify-center">
                    <CheckCircleIcon className="h-4 w-4 text-emerald-500" />
                  </div>
                  <span className="text-sm text-surface-600">Paid</span>
                </div>
                <span className="text-lg font-bold text-emerald-600">{formatCurrency(amountPaid)}</span>
              </div>
              <div className="h-px bg-surface-100" />
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="h-8 w-8 rounded-xl bg-red-50 flex items-center justify-center">
                    <ClockIcon className="h-4 w-4 text-red-500" />
                  </div>
                  <span className="text-sm text-surface-600">Balance</span>
                </div>
                <span className={`text-lg font-bold ${balanceDue > 0 ? 'text-red-600' : 'text-surface-400'}`}>
                  {formatCurrency(balanceDue)}
                </span>
              </div>
              {/* Progress bar */}
              <div className="mt-2">
                <div className="h-2 bg-surface-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-emerald-400 to-emerald-500 rounded-full transition-all duration-500"
                    style={{ width: `${invoice.total_amount > 0 ? Math.min((amountPaid / invoice.total_amount) * 100, 100) : 0}%` }}
                  />
                </div>
                <p className="text-[11px] text-surface-400 mt-1.5 text-right">
                  {invoice.total_amount > 0 ? Math.round((amountPaid / invoice.total_amount) * 100) : 0}% collected
                </p>
              </div>
            </div>
          </div>

          {/* Client Info Card */}
          <div className="card rounded-2xl hover:shadow-purple transition-shadow p-5">
            <p className="text-[10px] font-bold text-brand-400 uppercase tracking-widest mb-4">Bill To</p>
            <div className="flex items-start gap-3 mb-4">
              <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-brand-400 to-purple-500 flex items-center justify-center flex-shrink-0">
                <span className="text-lg font-bold text-white">
                  {(invoice.client_name || 'C').charAt(0).toUpperCase()}
                </span>
              </div>
              <div>
                <h3 className="text-base font-bold text-surface-900">{invoice.client_name}</h3>
                {invoice.client_company && (
                  <p className="text-sm text-surface-500">{invoice.client_company}</p>
                )}
              </div>
            </div>
            <div className="space-y-3">
              {invoice.client_email && (
                <div className="flex items-center gap-2.5 text-sm">
                  <div className="h-7 w-7 rounded-lg bg-brand-50 flex items-center justify-center flex-shrink-0">
                    <EnvelopeIcon className="h-3.5 w-3.5 text-brand-500" />
                  </div>
                  <span className="text-surface-600 truncate">{invoice.client_email}</span>
                </div>
              )}
              {invoice.client_phone && (
                <div className="flex items-center gap-2.5 text-sm">
                  <div className="h-7 w-7 rounded-lg bg-brand-50 flex items-center justify-center flex-shrink-0">
                    <PhoneIcon className="h-3.5 w-3.5 text-brand-500" />
                  </div>
                  <span className="text-surface-600">{invoice.client_phone}</span>
                </div>
              )}
              {invoice.client_gstin && (
                <div className="flex items-center gap-2.5 text-sm">
                  <div className="h-7 w-7 rounded-lg bg-brand-50 flex items-center justify-center flex-shrink-0">
                    <BuildingOfficeIcon className="h-3.5 w-3.5 text-brand-500" />
                  </div>
                  <span className="text-surface-600 font-mono text-xs">{invoice.client_gstin}</span>
                </div>
              )}
              {invoice.client_address && (
                <div className="flex items-start gap-2.5 text-sm">
                  <div className="h-7 w-7 rounded-lg bg-brand-50 flex items-center justify-center flex-shrink-0 mt-0.5">
                    <MapPinIcon className="h-3.5 w-3.5 text-brand-500" />
                  </div>
                  <span className="text-surface-600 whitespace-pre-line">{invoice.client_address}</span>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* ===== BANKING DETAILS ===== */}
      {(company?.bank_name || company?.upi_id) && (
        <div className="card rounded-2xl p-6 bg-gradient-to-r from-brand-50/60 to-purple-50/40 border border-brand-100 hover:shadow-purple transition-shadow">
          <div className="flex items-center gap-2 mb-5">
            <div className="h-8 w-8 rounded-xl bg-brand-100 flex items-center justify-center">
              <BanknotesIcon className="h-4 w-4 text-brand-600" />
            </div>
            <h2 className="text-sm font-bold text-brand-700 uppercase tracking-wider">Payment Details</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {company.bank_name && (
              <div className="space-y-2.5">
                {[
                  ['Bank', company.bank_name],
                  ['Account Name', company.bank_account_name],
                  ['Account No.', company.bank_account_number],
                  ['IFSC', company.bank_ifsc_code],
                  ['Branch', company.bank_branch],
                  ['SWIFT', company.bank_swift_code],
                ].filter(([, v]) => v).map(([label, value]) => (
                  <div key={label} className="flex text-sm">
                    <span className="text-surface-400 w-28 flex-shrink-0">{label}</span>
                    <span className="font-medium text-surface-800 font-mono">{value}</span>
                  </div>
                ))}
              </div>
            )}
            {company.upi_id && (
              <div className="flex flex-col items-start bg-white/60 rounded-xl p-4 border border-brand-100">
                <p className="text-xs text-surface-400 mb-1 uppercase tracking-wider font-semibold">UPI ID</p>
                <p className="text-lg font-bold text-brand-600 font-mono">{company.upi_id}</p>
                <p className="text-[11px] text-surface-400 mt-1">Use this UPI ID for instant payment</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ===== PAYMENT HISTORY - TIMELINE STYLE ===== */}
      {(invoice.payments || []).length > 0 && (
        <div className="card rounded-2xl hover:shadow-purple transition-shadow overflow-hidden">
          <div className="px-6 py-4 border-b border-surface-100 bg-gradient-to-r from-brand-50/50 to-purple-50/30">
            <div className="flex items-center gap-2">
              <div className="h-8 w-8 rounded-xl bg-emerald-100 flex items-center justify-center">
                <CheckCircleIcon className="h-4 w-4 text-emerald-600" />
              </div>
              <h2 className="text-sm font-bold text-surface-800 uppercase tracking-wider">Payment History</h2>
              <span className="ml-auto text-xs font-semibold bg-emerald-50 text-emerald-700 px-2.5 py-1 rounded-full">
                {invoice.payments.length} payment{invoice.payments.length > 1 ? 's' : ''}
              </span>
            </div>
          </div>
          <div className="p-6">
            <div className="relative">
              {/* Timeline line */}
              <div className="absolute left-5 top-0 bottom-0 w-0.5 bg-gradient-to-b from-emerald-200 via-brand-200 to-surface-100" />

              <div className="space-y-4">
                {invoice.payments.map((pmt, idx) => {
                  const MethodIcon = paymentMethodIcons[pmt.payment_method] || BanknotesIcon;
                  return (
                    <div key={pmt.id || idx} className="relative flex items-start gap-4 pl-2">
                      {/* Timeline dot */}
                      <div className="relative z-10 h-7 w-7 rounded-full bg-emerald-100 border-2 border-emerald-400 flex items-center justify-center flex-shrink-0">
                        <MethodIcon className="h-3.5 w-3.5 text-emerald-600" />
                      </div>
                      {/* Payment card */}
                      <div className="flex-1 bg-white rounded-xl border border-surface-100 p-4 hover:border-brand-200 hover:shadow-sm transition-all">
                        <div className="flex items-center justify-between flex-wrap gap-2">
                          <div>
                            <span className="text-lg font-bold text-emerald-600 font-mono">{formatCurrency(pmt.amount)}</span>
                            <span className="ml-3 text-xs font-medium bg-surface-100 text-surface-500 px-2 py-0.5 rounded-full capitalize">
                              {(pmt.payment_method || 'other').replace(/_/g, ' ')}
                            </span>
                          </div>
                          <span className="text-xs text-surface-400 flex items-center gap-1">
                            <CalendarDaysIcon className="h-3.5 w-3.5" />
                            {pmt.payment_date ? format(new Date(pmt.payment_date), 'dd MMM yyyy') : '-'}
                          </span>
                        </div>
                        {pmt.reference && (
                          <p className="text-xs text-surface-400 mt-1.5 font-mono">Ref: {pmt.reference}</p>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ===== PAYMENT MODAL ===== */}
      <Modal isOpen={showPaymentModal} onClose={() => setShowPaymentModal(false)} title="Record Payment">
        <div className="px-6 py-5 space-y-5">
          <div className="bg-brand-50/50 rounded-xl p-4 border border-brand-100">
            <div className="flex items-center justify-between">
              <span className="text-sm text-surface-500">Balance Due</span>
              <span className="text-lg font-bold text-brand-600">{formatCurrency(balanceDue)}</span>
            </div>
          </div>
          <div>
            <label className="input-label">Amount *</label>
            <input
              type="number"
              min="0"
              step="0.01"
              value={paymentAmount}
              onChange={(e) => setPaymentAmount(e.target.value)}
              className="input-field text-lg font-semibold"
              placeholder="0.00"
            />
          </div>
          <div>
            <label className="input-label">Payment Method</label>
            <select
              value={paymentMethod}
              onChange={(e) => setPaymentMethod(e.target.value)}
              className="input-field"
            >
              <option value="bank_transfer">Bank Transfer</option>
              <option value="cash">Cash</option>
              <option value="upi">UPI</option>
              <option value="cheque">Cheque</option>
              <option value="credit_card">Credit Card</option>
              <option value="other">Other</option>
            </select>
          </div>
          <div>
            <label className="input-label">Reference / Transaction ID</label>
            <input
              type="text"
              value={paymentReference}
              onChange={(e) => setPaymentReference(e.target.value)}
              className="input-field"
              placeholder="e.g. TXN123456"
            />
          </div>
        </div>
        <div className="px-6 py-4 border-t border-surface-100 flex justify-end gap-3 bg-surface-50/50">
          <button onClick={() => setShowPaymentModal(false)} className="btn-secondary">Cancel</button>
          <button
            onClick={handleRecordPayment}
            disabled={!paymentAmount || parseFloat(paymentAmount) <= 0 || paymentMutation.isPending}
            className="btn-primary"
          >
            {paymentMutation.isPending ? 'Recording...' : 'Record Payment'}
          </button>
        </div>
      </Modal>
    </div>
  );
}
