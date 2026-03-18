import React from 'react';

const statusStyles = {
  draft: 'bg-surface-100 text-surface-700 ring-surface-300',
  sent: 'bg-blue-50 text-blue-700 ring-blue-300',
  viewed: 'bg-purple-50 text-purple-700 ring-purple-300',
  paid: 'bg-emerald-50 text-emerald-700 ring-emerald-300',
  partially_paid: 'bg-amber-50 text-amber-700 ring-amber-300',
  overdue: 'bg-red-50 text-red-700 ring-red-300',
  cancelled: 'bg-surface-100 text-surface-500 ring-surface-300',
  active: 'bg-emerald-50 text-emerald-700 ring-emerald-300',
  inactive: 'bg-surface-100 text-surface-500 ring-surface-300',
  pending: 'bg-amber-50 text-amber-700 ring-amber-300',
  completed: 'bg-emerald-50 text-emerald-700 ring-emerald-300',
  failed: 'bg-red-50 text-red-700 ring-red-300',
};

const dotStyles = {
  draft: 'bg-surface-400',
  sent: 'bg-blue-500',
  viewed: 'bg-purple-500',
  paid: 'bg-emerald-500',
  partially_paid: 'bg-amber-500',
  overdue: 'bg-red-500',
  cancelled: 'bg-surface-400',
  active: 'bg-emerald-500',
  inactive: 'bg-surface-400',
  pending: 'bg-amber-500',
  completed: 'bg-emerald-500',
  failed: 'bg-red-500',
};

const labelMap = {
  partially_paid: 'Partially Paid',
};

export default function StatusBadge({ status, showDot = true, className = '' }) {
  const normalizedStatus = (status || 'draft').toLowerCase();
  const style = statusStyles[normalizedStatus] || statusStyles.draft;
  const dot = dotStyles[normalizedStatus] || dotStyles.draft;
  const label = labelMap[normalizedStatus] || (status ? status.charAt(0).toUpperCase() + status.slice(1).replace(/_/g, ' ') : 'Draft');

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium ring-1 ring-inset ${style} ${className}`}
    >
      {showDot && <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />}
      {label}
    </span>
  );
}
