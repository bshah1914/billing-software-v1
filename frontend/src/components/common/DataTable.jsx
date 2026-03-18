import React, { useState, useMemo } from 'react';
import { ChevronUpIcon, ChevronDownIcon, ChevronLeftIcon, ChevronRightIcon } from '@heroicons/react/20/solid';
import LoadingSpinner from './LoadingSpinner';

export default function DataTable({
  columns,
  data = [],
  isLoading = false,
  sortable = true,
  pagination = null,
  onPageChange,
  onSort,
  emptyMessage = 'No data found',
  emptyIcon: EmptyIcon,
  onRowClick,
  rowClassName,
}) {
  const [localSort, setLocalSort] = useState({ key: null, direction: 'asc' });

  const sortedData = useMemo(() => {
    if (onSort || !localSort.key) return data;
    return [...data].sort((a, b) => {
      const aVal = a[localSort.key];
      const bVal = b[localSort.key];
      if (aVal == null) return 1;
      if (bVal == null) return -1;
      const cmp = typeof aVal === 'string' ? aVal.localeCompare(bVal) : aVal - bVal;
      return localSort.direction === 'asc' ? cmp : -cmp;
    });
  }, [data, localSort, onSort]);

  const handleSort = (key) => {
    if (!sortable) return;
    const direction = localSort.key === key && localSort.direction === 'asc' ? 'desc' : 'asc';
    setLocalSort({ key, direction });
    if (onSort) onSort(key, direction);
  };

  const SortIcon = ({ columnKey }) => {
    if (localSort.key !== columnKey) {
      return <span className="ml-1 text-surface-300 opacity-0 group-hover:opacity-100 transition-opacity">
        <ChevronUpIcon className="h-3.5 w-3.5" />
      </span>;
    }
    return localSort.direction === 'asc' ? (
      <ChevronUpIcon className="ml-1 h-3.5 w-3.5 text-brand-500" />
    ) : (
      <ChevronDownIcon className="ml-1 h-3.5 w-3.5 text-brand-500" />
    );
  };

  if (isLoading) {
    return (
      <div className="card">
        <div className="flex items-center justify-center py-20">
          <LoadingSpinner size="lg" />
        </div>
      </div>
    );
  }

  if (!data.length) {
    return (
      <div className="card">
        <div className="flex flex-col items-center justify-center py-20 text-surface-400">
          {EmptyIcon && (
            <div className="h-16 w-16 rounded-2xl bg-brand-50 flex items-center justify-center mb-4">
              <EmptyIcon className="h-8 w-8 text-brand-400" />
            </div>
          )}
          <p className="text-sm font-medium text-surface-500">{emptyMessage}</p>
          <p className="text-xs text-surface-400 mt-1">Get started by adding your first entry</p>
        </div>
      </div>
    );
  }

  return (
    <div className="card overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-surface-200 bg-surface-50/70">
              {columns.map((col) => (
                <th
                  key={col.key}
                  className={`table-header group ${sortable && col.sortable !== false ? 'cursor-pointer select-none hover:text-surface-700' : ''} ${col.headerClassName || ''}`}
                  onClick={() => sortable && col.sortable !== false && handleSort(col.key)}
                  style={col.width ? { width: col.width } : undefined}
                >
                  <div className="flex items-center">
                    {col.header}
                    {sortable && col.sortable !== false && <SortIcon columnKey={col.key} />}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-surface-100">
            {sortedData.map((row, idx) => (
              <tr
                key={row.id || idx}
                className={`hover:bg-brand-50/30 transition-colors ${onRowClick ? 'cursor-pointer' : ''} ${rowClassName ? rowClassName(row) : ''}`}
                onClick={() => onRowClick && onRowClick(row)}
              >
                {columns.map((col) => (
                  <td key={col.key} className={`table-cell ${col.className || ''}`}>
                    {col.render ? col.render(row[col.key], row) : row[col.key]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {pagination && (
        <div className="flex items-center justify-between px-5 py-3.5 border-t border-surface-100 bg-surface-50/30">
          <div className="text-[13px] text-surface-500">
            Showing <span className="font-medium text-surface-700">{((pagination.page - 1) * pagination.pageSize) + 1}</span> to{' '}
            <span className="font-medium text-surface-700">{Math.min(pagination.page * pagination.pageSize, pagination.total)}</span> of{' '}
            <span className="font-medium text-surface-700">{pagination.total}</span> results
          </div>
          <div className="flex items-center gap-1">
            <button
              onClick={() => onPageChange(pagination.page - 1)}
              disabled={pagination.page <= 1}
              className="p-1.5 rounded-xl text-surface-500 hover:bg-surface-100 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeftIcon className="h-4 w-4" />
            </button>
            {Array.from({ length: Math.min(pagination.totalPages, 5) }, (_, i) => {
              let pageNum;
              if (pagination.totalPages <= 5) {
                pageNum = i + 1;
              } else if (pagination.page <= 3) {
                pageNum = i + 1;
              } else if (pagination.page >= pagination.totalPages - 2) {
                pageNum = pagination.totalPages - 4 + i;
              } else {
                pageNum = pagination.page - 2 + i;
              }
              return (
                <button
                  key={pageNum}
                  onClick={() => onPageChange(pageNum)}
                  className={`min-w-[32px] h-8 px-2 rounded-xl text-sm font-medium transition-all ${
                    pageNum === pagination.page
                      ? 'bg-brand-500 text-white shadow-purple'
                      : 'text-surface-600 hover:bg-surface-100'
                  }`}
                >
                  {pageNum}
                </button>
              );
            })}
            <button
              onClick={() => onPageChange(pagination.page + 1)}
              disabled={pagination.page >= pagination.totalPages}
              className="p-1.5 rounded-xl text-surface-500 hover:bg-surface-100 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronRightIcon className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
