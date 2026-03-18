import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Bars3Icon,
  MagnifyingGlassIcon,
  BellIcon,
  UserCircleIcon,
  Cog6ToothIcon,
  ArrowLeftOnRectangleIcon,
} from '@heroicons/react/24/outline';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import useAuthStore from '../../store/authStore';
import { notificationsAPI } from '../../services/api';

export default function TopBar({ onMenuClick }) {
  const navigate = useNavigate();
  const { user, logout } = useAuthStore();
  const queryClient = useQueryClient();
  const [showSearch, setShowSearch] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);
  const [showProfile, setShowProfile] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const notifRef = useRef(null);
  const profileRef = useRef(null);

  const { data: notificationsData } = useQuery({
    queryKey: ['notifications'],
    queryFn: () => notificationsAPI.list({ unread: true, limit: 10 }),
    select: (res) => res.data,
    refetchInterval: 30000,
    retry: false,
  });

  const markAllReadMutation = useMutation({
    mutationFn: () => notificationsAPI.markAllRead(),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  });

  const notifications = notificationsData?.items || [];
  const unreadCount = notificationsData?.unread_count || 0;

  useEffect(() => {
    function handleClick(e) {
      if (notifRef.current && !notifRef.current.contains(e.target)) setShowNotifications(false);
      if (profileRef.current && !profileRef.current.contains(e.target)) setShowProfile(false);
    }
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, []);

  const handleLogout = () => { logout(); navigate('/login'); };

  const handleSearch = (e) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      navigate(`/invoices?search=${encodeURIComponent(searchQuery.trim())}`);
      setSearchQuery('');
      setShowSearch(false);
    }
  };

  return (
    <header className="sticky top-0 z-30 h-[68px] bg-white/80 backdrop-blur-xl" style={{ borderBottom: '1px solid rgba(0,0,0,0.06)' }}>
      <div className="flex items-center justify-between h-full px-4 lg:px-8">
        <div className="flex items-center gap-3">
          <button onClick={onMenuClick} className="p-2 rounded-xl text-surface-400 hover:bg-surface-100 lg:hidden">
            <Bars3Icon className="h-5 w-5" />
          </button>

          <div className="hidden sm:block relative">
            <form onSubmit={handleSearch}>
              <MagnifyingGlassIcon className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-surface-300" />
              <input
                type="text"
                placeholder="Search invoices, clients..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-72 pl-10 pr-4 py-2.5 text-sm bg-surface-50/80 border-0 rounded-xl placeholder-surface-300 focus:outline-none focus:ring-2 focus:ring-brand-400/30 focus:bg-white transition-all"
              />
            </form>
          </div>
        </div>

        <div className="flex items-center gap-1">
          <button onClick={() => setShowSearch(!showSearch)} className="p-2.5 rounded-xl text-surface-400 hover:bg-surface-100 sm:hidden">
            <MagnifyingGlassIcon className="h-5 w-5" />
          </button>

          {/* Notifications */}
          <div className="relative" ref={notifRef}>
            <button
              onClick={() => { setShowNotifications(!showNotifications); setShowProfile(false); }}
              className="relative p-2.5 rounded-xl text-surface-400 hover:bg-surface-100 transition-colors"
            >
              <BellIcon className="h-5 w-5" />
              {unreadCount > 0 && (
                <span className="absolute top-1.5 right-1.5 h-4 min-w-[16px] px-1 flex items-center justify-center rounded-full text-[10px] font-bold text-white ring-2 ring-white"
                      style={{ background: 'linear-gradient(135deg, #7D3BDF, #bb81ff)' }}>
                  {unreadCount > 9 ? '9+' : unreadCount}
                </span>
              )}
            </button>

            {showNotifications && (
              <div className="absolute right-0 mt-2 w-80 bg-white rounded-2xl border border-surface-100 shadow-float animate-fade-in overflow-hidden">
                <div className="flex items-center justify-between px-4 py-3 border-b border-surface-100">
                  <h3 className="text-sm font-semibold text-surface-900">Notifications</h3>
                  {unreadCount > 0 && (
                    <button onClick={() => markAllReadMutation.mutate()} className="text-[11px] font-semibold text-brand-500 hover:text-brand-600">
                      Mark all read
                    </button>
                  )}
                </div>
                <div className="max-h-80 overflow-y-auto scrollbar-thin">
                  {notifications.length === 0 ? (
                    <div className="px-4 py-10 text-center">
                      <BellIcon className="h-8 w-8 mx-auto mb-2 text-surface-200" />
                      <p className="text-sm text-surface-400">No notifications</p>
                    </div>
                  ) : (
                    notifications.map((notif) => (
                      <div key={notif.id} className={`px-4 py-3 border-b border-surface-50 hover:bg-surface-50 cursor-pointer transition-colors ${!notif.read ? 'bg-brand-50/30' : ''}`}>
                        <p className="text-sm text-surface-700">{notif.message}</p>
                        <p className="text-[11px] text-surface-400 mt-1">{notif.created_at}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Profile */}
          <div className="relative" ref={profileRef}>
            <button
              onClick={() => { setShowProfile(!showProfile); setShowNotifications(false); }}
              className="flex items-center gap-2.5 p-1.5 rounded-xl hover:bg-surface-100 transition-colors"
            >
              <div className="h-8 w-8 rounded-xl flex items-center justify-center shadow-sm"
                   style={{ background: 'linear-gradient(135deg, #7D3BDF 0%, #bb81ff 100%)' }}>
                <span className="text-sm font-bold text-white">{user?.name?.charAt(0)?.toUpperCase() || 'U'}</span>
              </div>
              <span className="hidden md:block text-sm font-medium text-surface-700 max-w-[120px] truncate">{user?.name || 'User'}</span>
            </button>

            {showProfile && (
              <div className="absolute right-0 mt-2 w-56 bg-white rounded-2xl border border-surface-100 shadow-float animate-fade-in overflow-hidden">
                <div className="px-4 py-3 border-b border-surface-100">
                  <p className="text-sm font-semibold text-surface-900">{user?.name || 'User'}</p>
                  <p className="text-[11px] text-surface-400 truncate">{user?.email || ''}</p>
                </div>
                <div className="py-1">
                  <button onClick={() => { navigate('/settings'); setShowProfile(false); }}
                    className="flex items-center gap-3 w-full px-4 py-2.5 text-sm text-surface-700 hover:bg-surface-50 transition-colors">
                    <UserCircleIcon className="h-4 w-4 text-surface-400" />
                    Profile
                  </button>
                  <button onClick={() => { navigate('/settings'); setShowProfile(false); }}
                    className="flex items-center gap-3 w-full px-4 py-2.5 text-sm text-surface-700 hover:bg-surface-50 transition-colors">
                    <Cog6ToothIcon className="h-4 w-4 text-surface-400" />
                    Settings
                  </button>
                </div>
                <div className="py-1 border-t border-surface-100">
                  <button onClick={handleLogout}
                    className="flex items-center gap-3 w-full px-4 py-2.5 text-sm text-red-600 hover:bg-red-50 transition-colors">
                    <ArrowLeftOnRectangleIcon className="h-4 w-4" />
                    Sign Out
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {showSearch && (
        <div className="px-4 py-2 bg-white border-b border-surface-100 sm:hidden animate-slide-up">
          <form onSubmit={handleSearch}>
            <input type="text" placeholder="Search..." value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} autoFocus className="input-field" />
          </form>
        </div>
      )}
    </header>
  );
}
