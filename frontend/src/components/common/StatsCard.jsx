import React from 'react';
import { ArrowUpIcon, ArrowDownIcon } from '@heroicons/react/20/solid';

export default function StatsCard({ title, value, change, changeLabel, icon: Icon, color = 'brand' }) {
  const colorMap = {
    brand: {
      bg: 'bg-brand-50',
      icon: 'text-brand-500',
      iconBg: 'bg-brand-100',
    },
    emerald: {
      bg: 'bg-emerald-50',
      icon: 'text-emerald-600',
      iconBg: 'bg-emerald-100',
    },
    amber: {
      bg: 'bg-amber-50',
      icon: 'text-amber-600',
      iconBg: 'bg-amber-100',
    },
    red: {
      bg: 'bg-red-50',
      icon: 'text-red-600',
      iconBg: 'bg-red-100',
    },
    blue: {
      bg: 'bg-blue-50',
      icon: 'text-blue-600',
      iconBg: 'bg-blue-100',
    },
  };

  const colors = colorMap[color] || colorMap.brand;
  const isPositive = change > 0;
  const isNegative = change < 0;

  return (
    <div className="card p-5 hover:shadow-card-hover transition-all duration-200 group">
      <div className="flex items-start gap-4">
        {Icon && (
          <div className={`p-3 rounded-2xl ${colors.iconBg} group-hover:scale-105 transition-transform`}>
            <Icon className={`h-5 w-5 ${colors.icon}`} />
          </div>
        )}
        <div className="flex-1 min-w-0">
          <p className="text-[13px] font-medium text-surface-500 truncate">{title}</p>
          <p className="mt-1 text-2xl font-bold text-surface-900">{value}</p>
          {change !== undefined && (
            <div className="mt-1.5 flex items-center gap-1.5">
              {isPositive && (
                <span className="inline-flex items-center gap-0.5 text-xs font-semibold text-emerald-600 bg-emerald-50 px-1.5 py-0.5 rounded-md">
                  <ArrowUpIcon className="h-3 w-3" />
                  {Math.abs(change)}%
                </span>
              )}
              {isNegative && (
                <span className="inline-flex items-center gap-0.5 text-xs font-semibold text-red-600 bg-red-50 px-1.5 py-0.5 rounded-md">
                  <ArrowDownIcon className="h-3 w-3" />
                  {Math.abs(change)}%
                </span>
              )}
              {change === 0 && (
                <span className="text-xs font-medium text-surface-500">0%</span>
              )}
              {changeLabel && (
                <span className="text-[11px] text-surface-400">{changeLabel}</span>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
