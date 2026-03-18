import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  MagnifyingGlassIcon,
  HomeIcon,
  DocumentTextIcon,
  UsersIcon,
  CubeIcon,
  CreditCardIcon,
  ChartBarIcon,
  SparklesIcon,
  Cog6ToothIcon,
  ClipboardDocumentListIcon,
  ReceiptRefundIcon,
  DocumentDuplicateIcon,
  BanknotesIcon,
  TruckIcon,
  ArchiveBoxIcon,
  UserGroupIcon,
  PlusIcon,
  UserPlusIcon,
  DocumentPlusIcon,
} from '@heroicons/react/24/outline';

const ITEMS = [
  // Navigation
  { id: 'nav-dashboard', name: 'Dashboard', path: '/', icon: HomeIcon, group: 'Navigation', hint: 'G D' },
  { id: 'nav-invoices', name: 'Invoices', path: '/invoices', icon: DocumentTextIcon, group: 'Navigation', hint: 'G I' },
  { id: 'nav-quotations', name: 'Quotations', path: '/quotations', icon: ClipboardDocumentListIcon, group: 'Navigation', hint: 'G Q' },
  { id: 'nav-proforma', name: 'Proforma', path: '/proforma-invoices', icon: DocumentDuplicateIcon, group: 'Navigation' },
  { id: 'nav-credit-notes', name: 'Credit Notes', path: '/credit-notes', icon: ReceiptRefundIcon, group: 'Navigation' },
  { id: 'nav-clients', name: 'Clients', path: '/clients', icon: UsersIcon, group: 'Navigation', hint: 'G C' },
  { id: 'nav-products', name: 'Products', path: '/products', icon: CubeIcon, group: 'Navigation' },
  { id: 'nav-payments', name: 'Payments', path: '/payments', icon: CreditCardIcon, group: 'Navigation' },
  { id: 'nav-expenses', name: 'Expenses', path: '/expenses', icon: BanknotesIcon, group: 'Navigation' },
  { id: 'nav-purchase-orders', name: 'Purchase Orders', path: '/purchase-orders', icon: ClipboardDocumentListIcon, group: 'Navigation' },
  { id: 'nav-delivery-challans', name: 'Delivery Challans', path: '/delivery-challans', icon: TruckIcon, group: 'Navigation' },
  { id: 'nav-leads', name: 'Leads', path: '/leads', icon: UserGroupIcon, group: 'Navigation' },
  { id: 'nav-inventory', name: 'Inventory', path: '/inventory', icon: ArchiveBoxIcon, group: 'Navigation' },
  { id: 'nav-reports', name: 'Reports', path: '/reports', icon: ChartBarIcon, group: 'Navigation' },
  { id: 'nav-ai', name: 'AI Assistant', path: '/ai', icon: SparklesIcon, group: 'Navigation', hint: 'G A' },
  { id: 'nav-settings', name: 'Settings', path: '/settings', icon: Cog6ToothIcon, group: 'Navigation' },
  // Actions
  { id: 'act-new-invoice', name: 'New Invoice', path: '/invoices/new', icon: DocumentPlusIcon, group: 'Actions', hint: 'N I' },
  { id: 'act-new-client', name: 'New Client', path: '/clients/new', icon: UserPlusIcon, group: 'Actions', hint: 'N C' },
  { id: 'act-new-quotation', name: 'New Quotation', path: '/quotations/new', icon: PlusIcon, group: 'Actions', hint: 'N Q' },
  { id: 'act-new-expense', name: 'New Expense', path: '/expenses', icon: BanknotesIcon, group: 'Actions', hint: 'N E' },
  // Documents
  { id: 'doc-invoices', name: 'Search Invoices', path: '/invoices', icon: DocumentTextIcon, group: 'Documents' },
  { id: 'doc-quotations', name: 'Search Quotations', path: '/quotations', icon: ClipboardDocumentListIcon, group: 'Documents' },
  { id: 'doc-credit-notes', name: 'Search Credit Notes', path: '/credit-notes', icon: ReceiptRefundIcon, group: 'Documents' },
];

const GROUP_ORDER = ['Actions', 'Navigation', 'Documents'];

export default function CommandPalette() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const navigate = useNavigate();
  const inputRef = useRef(null);
  const listRef = useRef(null);

  // Filter items
  const filtered = query.trim()
    ? ITEMS.filter(
        (item) =>
          item.name.toLowerCase().includes(query.toLowerCase()) ||
          item.group.toLowerCase().includes(query.toLowerCase())
      )
    : ITEMS;

  // Group filtered items
  const grouped = GROUP_ORDER.reduce((acc, group) => {
    const items = filtered.filter((i) => i.group === group);
    if (items.length > 0) acc.push({ group, items });
    return acc;
  }, []);

  const flatItems = grouped.flatMap((g) => g.items);

  // Keyboard shortcut to open
  useEffect(() => {
    const handler = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, []);

  // Focus input when opened
  useEffect(() => {
    if (open) {
      setQuery('');
      setSelectedIndex(0);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  }, [open]);

  // Scroll selected item into view
  useEffect(() => {
    if (!listRef.current) return;
    const el = listRef.current.querySelector(`[data-index="${selectedIndex}"]`);
    if (el) el.scrollIntoView({ block: 'nearest' });
  }, [selectedIndex]);

  const handleSelect = useCallback(
    (item) => {
      setOpen(false);
      navigate(item.path);
    },
    [navigate]
  );

  const handleKeyDown = (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex((prev) => (prev + 1) % flatItems.length);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex((prev) => (prev - 1 + flatItems.length) % flatItems.length);
    } else if (e.key === 'Enter' && flatItems[selectedIndex]) {
      e.preventDefault();
      handleSelect(flatItems[selectedIndex]);
    } else if (e.key === 'Escape') {
      e.preventDefault();
      setOpen(false);
    }
  };

  // Reset selected index when query changes
  useEffect(() => {
    setSelectedIndex(0);
  }, [query]);

  if (!open) return null;

  let runningIndex = 0;

  return (
    <div className="fixed inset-0 z-[100]" onKeyDown={handleKeyDown}>
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-brand-950/40 backdrop-blur-sm"
        onClick={() => setOpen(false)}
        style={{ animation: 'cmdFadeIn 0.15s ease-out' }}
      />

      {/* Modal */}
      <div className="relative flex items-start justify-center pt-[15vh] px-4">
        <div
          className="w-full max-w-[560px] bg-white rounded-2xl overflow-hidden"
          style={{
            boxShadow: '0 25px 60px rgba(0,0,0,0.18), 0 0 0 1px rgba(0,0,0,0.05)',
            animation: 'cmdSlideUp 0.2s ease-out',
          }}
        >
          {/* Search Input */}
          <div className="flex items-center gap-3 px-5 border-b border-surface-100">
            <MagnifyingGlassIcon className="h-5 w-5 text-surface-400 flex-shrink-0" />
            <input
              ref={inputRef}
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search pages, actions, documents..."
              className="flex-1 h-14 bg-transparent text-[15px] text-surface-900 placeholder:text-surface-400 outline-none"
            />
            <kbd className="hidden sm:flex items-center gap-0.5 px-2 py-1 rounded-md bg-surface-100 text-[11px] font-medium text-surface-400 border border-surface-200">
              ESC
            </kbd>
          </div>

          {/* Results */}
          <div ref={listRef} className="max-h-[380px] overflow-y-auto py-2 scrollbar-thin">
            {flatItems.length === 0 ? (
              <div className="flex flex-col items-center py-12 text-surface-400">
                <MagnifyingGlassIcon className="h-10 w-10 mb-3 text-surface-300" />
                <p className="text-sm font-medium text-surface-500">No results found</p>
                <p className="text-xs mt-1">Try a different search term</p>
              </div>
            ) : (
              grouped.map((group) => {
                const groupItems = group.items.map((item) => {
                  const idx = runningIndex++;
                  return { ...item, flatIndex: idx };
                });
                return (
                  <div key={group.group}>
                    <p className="px-5 pt-3 pb-1.5 text-[10px] font-bold text-surface-400 uppercase tracking-[0.1em]">
                      {group.group}
                    </p>
                    {groupItems.map((item) => {
                      const isSelected = item.flatIndex === selectedIndex;
                      return (
                        <button
                          key={item.id}
                          data-index={item.flatIndex}
                          onClick={() => handleSelect(item)}
                          onMouseEnter={() => setSelectedIndex(item.flatIndex)}
                          className={`w-full flex items-center gap-3 px-5 py-2.5 text-left transition-colors duration-75 ${
                            isSelected
                              ? 'bg-brand-50 text-brand-700'
                              : 'text-surface-600 hover:bg-surface-50'
                          }`}
                        >
                          <div
                            className={`h-8 w-8 rounded-xl flex items-center justify-center flex-shrink-0 transition-colors ${
                              isSelected
                                ? 'bg-brand-500 text-white shadow-purple'
                                : 'bg-surface-100 text-surface-500'
                            }`}
                          >
                            <item.icon className="h-4 w-4" />
                          </div>
                          <span className="flex-1 text-[13px] font-medium">{item.name}</span>
                          {item.hint && (
                            <span
                              className={`text-[11px] font-mono px-2 py-0.5 rounded-md ${
                                isSelected
                                  ? 'bg-brand-100 text-brand-600'
                                  : 'bg-surface-100 text-surface-400'
                              }`}
                            >
                              {item.hint}
                            </span>
                          )}
                        </button>
                      );
                    })}
                  </div>
                );
              })
            )}
          </div>

          {/* Footer */}
          <div className="flex items-center gap-4 px-5 py-3 border-t border-surface-100 bg-surface-50/50">
            <span className="flex items-center gap-1.5 text-[11px] text-surface-400">
              <kbd className="px-1.5 py-0.5 rounded bg-surface-100 border border-surface-200 text-[10px] font-medium">
                &uarr;&darr;
              </kbd>
              Navigate
            </span>
            <span className="flex items-center gap-1.5 text-[11px] text-surface-400">
              <kbd className="px-1.5 py-0.5 rounded bg-surface-100 border border-surface-200 text-[10px] font-medium">
                &crarr;
              </kbd>
              Select
            </span>
            <span className="flex items-center gap-1.5 text-[11px] text-surface-400">
              <kbd className="px-1.5 py-0.5 rounded bg-surface-100 border border-surface-200 text-[10px] font-medium">
                Esc
              </kbd>
              Close
            </span>
          </div>
        </div>
      </div>

      {/* Inline keyframes */}
      <style>{`
        @keyframes cmdFadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        @keyframes cmdSlideUp {
          from { opacity: 0; transform: translateY(16px) scale(0.98); }
          to { opacity: 1; transform: translateY(0) scale(1); }
        }
      `}</style>
    </div>
  );
}
