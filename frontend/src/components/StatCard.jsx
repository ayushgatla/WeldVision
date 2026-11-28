import React from 'react';

export default function StatCard({ label, value, subtext, status = 'default', badge }) {
  const statusColor = {
    default: 'text-white border-neutral-800',
    success: 'text-emerald-400 border-emerald-950/60 bg-emerald-950/10',
    warning: 'text-amber-400 border-amber-950/60 bg-amber-950/10',
    danger: 'text-red-400 border-red-950/60 bg-red-950/10',
  }[status] || 'text-white border-neutral-800';

  return (
    <div className={`p-4 border rounded bg-neutral-950/80 transition-all font-mono ${statusColor}`}>
      <div className="flex items-center justify-between text-neutral-400 text-xs uppercase tracking-wider mb-1">
        <span>{label}</span>
        {badge && (
          <span className="px-1.5 py-0.5 text-[10px] bg-neutral-800 text-neutral-300 rounded font-bold">
            {badge}
          </span>
        )}
      </div>
      <div className="text-2xl font-bold tracking-tight">
        {value}
      </div>
      {subtext && (
        <div className="text-[11px] text-neutral-500 mt-1">
          {subtext}
        </div>
      )}
    </div>
  );
}
