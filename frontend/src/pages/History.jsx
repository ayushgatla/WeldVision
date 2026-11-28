import React, { useState } from 'react';
import HistoryTable from '../components/HistoryTable';
import { getExportCsvUrl, getPdfReportUrl } from '../services/api';

export default function History({ 
  records = [], 
  onDeleteRecord, 
  onClearAll, 
  onRefresh 
}) {
  const [search, setSearch] = useState('');
  const [filterStatus, setFilterStatus] = useState('ALL');
  const [selectedRecord, setSelectedRecord] = useState(null);

  const filteredRecords = records.filter((r) => {
    const matchesSearch = 
      (r.inspection_id && r.inspection_id.toLowerCase().includes(search.toLowerCase())) ||
      (r.primary_defect && r.primary_defect.toLowerCase().includes(search.toLowerCase())) ||
      (r.recommendation && r.recommendation.toLowerCase().includes(search.toLowerCase()));

    const matchesStatus = 
      filterStatus === 'ALL' || 
      r.status?.toUpperCase() === filterStatus.toUpperCase();

    return matchesSearch && matchesStatus;
  });

  return (
    <div className="space-y-4 font-mono text-xs">
      
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-neutral-800">
        <div>
          <h1 className="text-base font-bold text-white uppercase tracking-wider">
            Welding Seam Inspection Audit History
          </h1>
          <p className="text-neutral-500">
            Relational SQLite Audit Log — Traceable ISO 5817 Inspection Certificates
          </p>
        </div>

        <div className="flex items-center space-x-2">
          {onRefresh && (
            <button
              onClick={onRefresh}
              className="px-2.5 py-1 bg-black hover:bg-neutral-900 border border-neutral-700 text-neutral-300 rounded cursor-pointer"
            >
              ↻ Refresh
            </button>
          )}

          <a
            href={getExportCsvUrl()}
            download="weldvision_audit_log.csv"
            className="px-3 py-1 bg-neutral-900 hover:bg-neutral-800 border border-neutral-700 text-neutral-200 hover:text-white rounded cursor-pointer inline-block"
          >
            📊 Export CSV
          </a>

          {onClearAll && (
            <button
              onClick={() => {
                if (window.confirm("Purge all historical records and database entries?")) {
                  onClearAll();
                }
              }}
              className="px-2.5 py-1 border border-neutral-800 hover:border-red-900 text-neutral-500 hover:text-red-400 rounded cursor-pointer"
            >
              Clear All
            </button>
          )}
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1">
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by Inspection ID, defect category, or recommendation..."
            className="w-full bg-neutral-950 border border-neutral-800 focus:border-amber-500 text-white px-3 py-1.5 rounded placeholder-neutral-600 outline-none"
          />
        </div>

        <div className="flex items-center space-x-1 bg-neutral-950 border border-neutral-800 p-0.5 rounded">
          {['ALL', 'ACCEPTABLE', 'REVIEW_REQUIRED', 'REJECTED'].map((st) => (
            <button
              key={st}
              onClick={() => setFilterStatus(st)}
              className={`px-2.5 py-1 rounded text-[11px] cursor-pointer ${
                filterStatus === st 
                  ? 'bg-amber-500 text-black font-bold' 
                  : 'text-neutral-400 hover:text-white'
              }`}
            >
              {st === 'REVIEW_REQUIRED' ? 'REVIEW' : st}
            </button>
          ))}
        </div>
      </div>

      {/* Records Table */}
      <HistoryTable
        records={filteredRecords}
        onDeleteRecord={onDeleteRecord}
        onSelectRecord={(r) => setSelectedRecord(r)}
        emptyMessage="No historical inspection records found matching criteria."
      />

      {/* Record Detail Modal */}
      {selectedRecord && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-neutral-950 border border-neutral-700 rounded-lg max-w-2xl w-full p-6 space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-neutral-800 pb-3">
              <div>
                <h3 className="text-sm font-bold text-white uppercase">
                  Inspection Details: {selectedRecord.inspection_id}
                </h3>
                <span className="text-neutral-500 text-[10px]">{selectedRecord.timestamp}</span>
              </div>
              <button
                onClick={() => setSelectedRecord(null)}
                className="text-neutral-400 hover:text-white text-lg font-bold cursor-pointer"
              >
                ✕
              </button>
            </div>

            {/* Images Side-by-Side if available */}
            <div className="grid grid-cols-2 gap-3">
              {selectedRecord.original_image_path && (
                <div className="border border-neutral-800 rounded p-1 bg-black">
                  <div className="text-[10px] text-neutral-400 mb-1">Original Macro Seam</div>
                  <img src={selectedRecord.original_image_path} alt="Original" className="max-h-48 w-full object-contain" />
                </div>
              )}
              {selectedRecord.annotated_image_path && (
                <div className="border border-neutral-800 rounded p-1 bg-black">
                  <div className="text-[10px] text-neutral-400 mb-1">YOLO Defect Overlay</div>
                  <img src={selectedRecord.annotated_image_path} alt="Annotated" className="max-h-48 w-full object-contain" />
                </div>
              )}
            </div>

            {/* Metric Details */}
            <div className="grid grid-cols-2 gap-2 bg-neutral-900/60 p-3 rounded text-[11px]">
              <div>Verdict: <strong className="text-white">{selectedRecord.status}</strong></div>
              <div>Primary Defect: <strong className="text-white">{selectedRecord.primary_defect}</strong></div>
              <div>Severity: <strong className="text-amber-400">{selectedRecord.severity_score}/100</strong></div>
              <div>Mean Bead Width: <strong className="text-white">{selectedRecord.bead_width_mean_mm} mm</strong></div>
              <div>Continuity: <strong className="text-white">{selectedRecord.continuity_pct}%</strong></div>
              <div>ISO Grade: <strong className="text-white">{selectedRecord.iso_standard_grade}</strong></div>
            </div>

            <div className="text-[11px] text-neutral-300 bg-black/40 p-3 rounded border border-neutral-800">
              <strong className="text-neutral-400 block mb-1">Disposition Advisory:</strong>
              {selectedRecord.recommendation}
            </div>

            <div className="flex justify-end space-x-2 pt-2 border-t border-neutral-800">
              <a
                href={getPdfReportUrl(selectedRecord.inspection_id)}
                target="_blank"
                rel="noreferrer"
                className="px-3 py-1.5 bg-amber-500 hover:bg-amber-400 text-black font-bold rounded"
              >
                Download PDF Certificate
              </a>
              <button
                onClick={() => setSelectedRecord(null)}
                className="px-3 py-1.5 border border-neutral-700 text-neutral-300 hover:text-white rounded cursor-pointer"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
