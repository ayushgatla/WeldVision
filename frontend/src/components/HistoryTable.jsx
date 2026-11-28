import React from 'react';
import { getPdfReportUrl } from '../services/api';

export default function HistoryTable({ 
  records = [], 
  onDeleteRecord, 
  onSelectRecord,
  emptyMessage = "No inspection records found."
}) {
  const getStatusBadge = (status) => {
    switch (status) {
      case 'ACCEPTABLE':
        return <span className="px-2 py-0.5 text-[11px] font-bold rounded bg-emerald-950/80 text-emerald-400 border border-emerald-800">PASS</span>;
      case 'REVIEW_REQUIRED':
        return <span className="px-2 py-0.5 text-[11px] font-bold rounded bg-amber-950/80 text-amber-400 border border-amber-800">REVIEW</span>;
      case 'REJECTED':
        return <span className="px-2 py-0.5 text-[11px] font-bold rounded bg-red-950/80 text-red-400 border border-red-800">REJECT</span>;
      default:
        return <span className="px-2 py-0.5 text-[11px] font-bold rounded bg-neutral-800 text-neutral-300">{status}</span>;
    }
  };

  if (!records || records.length === 0) {
    return (
      <div className="border border-neutral-800 p-8 text-center text-neutral-500 font-mono text-xs rounded bg-neutral-950">
        {emptyMessage}
      </div>
    );
  }

  return (
    <div className="overflow-x-auto border border-neutral-800 rounded bg-neutral-950 font-mono text-xs">
      <table className="w-full text-left border-collapse">
        <thead>
          <tr className="border-b border-neutral-800 bg-neutral-900/60 text-neutral-400">
            <th className="py-2.5 px-3 font-semibold">Inspection ID</th>
            <th className="py-2.5 px-3 font-semibold">Timestamp</th>
            <th className="py-2.5 px-3 font-semibold">Verdict</th>
            <th className="py-2.5 px-3 font-semibold">Primary Finding</th>
            <th className="py-2.5 px-3 font-semibold">Severity</th>
            <th className="py-2.5 px-3 font-semibold">Mean Width</th>
            <th className="py-2.5 px-3 font-semibold">Continuity</th>
            <th className="py-2.5 px-3 font-semibold">ISO Standard</th>
            <th className="py-2.5 px-3 text-right font-semibold">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-neutral-800/60">
          {records.map((r) => (
            <tr key={r.id} className="hover:bg-neutral-900/40 transition-colors">
              <td className="py-2.5 px-3 text-white font-medium">
                <button
                  onClick={() => onSelectRecord && onSelectRecord(r)}
                  className="hover:underline hover:text-amber-400 text-left font-mono cursor-pointer"
                >
                  {r.inspection_id}
                </button>
              </td>
              <td className="py-2.5 px-3 text-neutral-400">{r.timestamp || '--'}</td>
              <td className="py-2.5 px-3">{getStatusBadge(r.status)}</td>
              <td className="py-2.5 px-3 text-neutral-300">{r.primary_defect || 'Normal Seam'}</td>
              <td className="py-2.5 px-3">
                <span className={r.severity_score >= 50 ? 'text-red-400 font-bold' : r.severity_score >= 20 ? 'text-amber-400' : 'text-emerald-400'}>
                  {r.severity_score != null ? `${r.severity_score.toFixed(1)}/100` : '--'}
                </span>
              </td>
              <td className="py-2.5 px-3 text-neutral-300">
                {r.bead_width_mean_mm ? `${r.bead_width_mean_mm.toFixed(2)} mm` : '--'}
              </td>
              <td className="py-2.5 px-3 text-neutral-300">
                {r.continuity_pct != null ? `${r.continuity_pct.toFixed(1)}%` : '--'}
              </td>
              <td className="py-2.5 px-3 text-neutral-400">{r.iso_standard_grade || 'ISO 5817'}</td>
              <td className="py-2.5 px-3 text-right space-x-2">
                <a
                  href={getPdfReportUrl(r.inspection_id)}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-block px-2 py-0.5 border border-neutral-700 hover:border-amber-500 text-neutral-300 hover:text-amber-400 rounded transition-colors text-[10px]"
                  title="Download ISO 5817 Certificate PDF"
                >
                  📄 PDF
                </a>
                {onDeleteRecord && (
                  <button
                    onClick={() => onDeleteRecord(r.id)}
                    className="px-1.5 py-0.5 border border-neutral-800 hover:border-red-600 text-neutral-500 hover:text-red-400 rounded transition-colors text-[10px] cursor-pointer"
                    title="Delete record"
                  >
                    ✕
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
