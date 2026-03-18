import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  HomeIcon,
  DocumentTextIcon,
  UsersIcon,
  CubeIcon,
  CreditCardIcon,
  ChartBarIcon,
  SparklesIcon,
  Cog6ToothIcon,
  ArrowLeftOnRectangleIcon,
  XMarkIcon,
  ClipboardDocumentListIcon,
  ReceiptRefundIcon,
  DocumentDuplicateIcon,
  BanknotesIcon,
  TruckIcon,
  ArchiveBoxIcon,
  UserGroupIcon,
} from '@heroicons/react/24/outline';
import useAuthStore from '../../store/authStore';

const mainNav = [
  { name: 'Dashboard', path: '/', icon: HomeIcon },
  { name: 'Invoices', path: '/invoices', icon: DocumentTextIcon },
  { name: 'Quotations', path: '/quotations', icon: ClipboardDocumentListIcon },
  { name: 'Proforma', path: '/proforma-invoices', icon: DocumentDuplicateIcon },
  { name: 'Credit Notes', path: '/credit-notes', icon: ReceiptRefundIcon },
  { name: 'Clients', path: '/clients', icon: UsersIcon },
  { name: 'Products', path: '/products', icon: CubeIcon },
  { name: 'Payments', path: '/payments', icon: CreditCardIcon },
];

const businessNav = [
  { name: 'Expenses', path: '/expenses', icon: BanknotesIcon },
  { name: 'Purchase Orders', path: '/purchase-orders', icon: ClipboardDocumentListIcon },
  { name: 'Delivery Challans', path: '/delivery-challans', icon: TruckIcon },
  { name: 'Leads / CRM', path: '/leads', icon: UserGroupIcon },
  { name: 'Inventory', path: '/inventory', icon: ArchiveBoxIcon },
];

const toolsNav = [
  { name: 'Reports', path: '/reports', icon: ChartBarIcon },
  { name: 'AI Assistant', path: '/ai', icon: SparklesIcon, badge: 'AI' },
  { name: 'Settings', path: '/settings', icon: Cog6ToothIcon },
];

export default function Sidebar({ isOpen, onClose }) {
  const navigate = useNavigate();
  const { user, logout } = useAuthStore();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-brand-950/50 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 w-[260px] bg-white flex flex-col transition-transform duration-300 ease-in-out lg:translate-x-0 lg:static lg:z-auto ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
        style={{ borderRight: '1px solid rgba(0,0,0,0.06)' }}
      >
        {/* Logo */}
        <div className="flex items-center justify-between h-[68px] px-5">
          <NavLink to="/" className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-xl flex items-center justify-center shadow-purple"
                 style={{ background: 'linear-gradient(135deg, #7D3BDF 0%, #5623A1 100%)' }}>
              <span className="text-white font-bold text-base">B</span>
            </div>
            <div className="flex flex-col">
              <span className="text-[17px] font-bold text-surface-900 tracking-tight leading-none">BillFlow</span>
              <span className="text-[10px] font-medium text-brand-400 tracking-widest uppercase mt-0.5">Pro</span>
            </div>
          </NavLink>
          <button onClick={onClose} className="p-1.5 rounded-lg text-surface-400 hover:bg-surface-100 lg:hidden">
            <XMarkIcon className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-3 py-3 space-y-0.5 overflow-y-auto scrollbar-thin">
          <p className="px-3 pt-2 pb-2 text-[10px] font-bold text-surface-400 uppercase tracking-[0.1em]">Billing</p>
          {mainNav.map((item) => (
            <NavItem key={item.path} item={item} onClose={onClose} />
          ))}

          <div className="pt-3 pb-1">
            <p className="px-3 pt-2 pb-2 text-[10px] font-bold text-surface-400 uppercase tracking-[0.1em]">Business</p>
          </div>
          {businessNav.map((item) => (
            <NavItem key={item.path} item={item} onClose={onClose} />
          ))}

          <div className="pt-3 pb-1">
            <p className="px-3 pt-2 pb-2 text-[10px] font-bold text-surface-400 uppercase tracking-[0.1em]">Tools</p>
          </div>
          {toolsNav.map((item) => (
            <NavItem key={item.path} item={item} onClose={onClose} />
          ))}
        </nav>

        {/* User Card */}
        <div className="p-3">
          <div className="flex items-center gap-3 px-3 py-3 rounded-xl bg-gradient-to-r from-brand-50 to-surface-50">
            <div className="h-9 w-9 rounded-xl flex items-center justify-center flex-shrink-0 shadow-sm"
                 style={{ background: 'linear-gradient(135deg, #7D3BDF 0%, #bb81ff 100%)' }}>
              <span className="text-sm font-bold text-white">
                {user?.name ? user.name.charAt(0).toUpperCase() : 'U'}
              </span>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-surface-900 truncate">{user?.name || 'User'}</p>
              <p className="text-[11px] text-surface-400 truncate">{user?.email || ''}</p>
            </div>
            <button
              onClick={handleLogout}
              className="p-2 rounded-lg text-surface-400 hover:text-red-500 hover:bg-red-50 transition-all duration-200"
              title="Logout"
            >
              <ArrowLeftOnRectangleIcon className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}

function NavItem({ item, onClose }) {
  return (
    <NavLink
      to={item.path}
      end={item.path === '/'}
      onClick={onClose}
      className={({ isActive }) =>
        `flex items-center gap-3 px-3 py-2.5 rounded-xl text-[13px] font-medium transition-all duration-200 group ${
          isActive
            ? 'bg-brand-500 text-white shadow-purple'
            : 'text-surface-500 hover:bg-surface-50 hover:text-surface-900'
        }`
      }
    >
      {({ isActive }) => (
        <>
          <item.icon className={`h-[18px] w-[18px] flex-shrink-0 transition-colors ${
            isActive ? 'text-white' : 'text-surface-400 group-hover:text-surface-600'
          }`} />
          <span className="flex-1">{item.name}</span>
          {item.badge && (
            <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded-md ${
              isActive ? 'bg-white/20 text-white' : 'bg-brand-100 text-brand-600'
            }`}>
              {item.badge}
            </span>
          )}
        </>
      )}
    </NavLink>
  );
}
