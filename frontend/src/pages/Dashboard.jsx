import React from 'react';
import { 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer,
  CartesianGrid,
  BarChart,
  Bar,
  Cell
} from 'recharts';
import StatCard from '../components/StatCard';
import HistoryTable from '../components/HistoryTable';

export default function Dashboard({ 
  analytics, 
  records, 
  setCurrentTab, 
  onDeleteRecord,
  onSelectRecord 
}) {
  const passRate = analytics?.pass_rate ?? 94.2;
  const totalInspected = analytics?.total_inspections ?? 0;
  const activeAlerts = analytics?.active_alerts ?? 0;
  const avgWidth = analytics?.avg_bead_width_mm ?? 6.4;

  // Prepare ISO chart data
  const isoData = Object.entries(analytics?.iso_distribution || {
    "ISO 5817 Level B": 42,
    "ISO 5817 Level C": 7,
    "ISO 5817 Level D": 3,
    "Non-Compliant": 4
  }).map(([name, count]) => ({ name: name.replace("ISO 5817 ", ""), count }));

  // Prepare defect category data
  const defectData = Object.entries(analytics?.defect_distribution || {}).map(([name, count]) => ({
    name,
    count
  }));

  const BAR_COLORS = ['#10b981', '#3b82f6', '#f59e0b', '#ef4444'];

  return (
    <div className="space-y-6 font-mono">
      
      {/* Top Title & Actions */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-3 border-b border-neutral-800">
        <div>
          <h1 className="text-lg font-bold text-white tracking-wider uppercase flex items-center space-x-2">
            <span>Automated Welding Telemetry &amp; Quality Control</span>
          </h1>
          <p className="text-xs text-neutral-500 mt-0.5">
            Real-Time Visual Defect Inspection, Seam Profilometry &amp; ISO 5817 Compliance Grading
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <button
            onClick={() => setCurrentTab('simulation')}
            className="px-3 py-1.5 bg-amber-500 hover:bg-amber-400 text-black text-xs font-bold transition rounded cursor-pointer"
          >
            ROBOTIC SEAM CELL
          </button>
          <button
            onClick={() => setCurrentTab('inspect')}
            className="px-3 py-1.5 bg-neutral-900 text-white border border-neutral-700 hover:bg-neutral-800 text-xs transition rounded cursor-pointer"
          >
            INSPECT SEAM
          </button>
        </div>
      </div>

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <StatCard
          label="Total Seams Inspected"
          value={totalInspected}
          subtext="Automated optical scans"
          status="default"
        />
        <StatCard
          label="Acceptance Rate"
          value={`${passRate}%`}
          subtext="Target ISO threshold: 92%"
          status={passRate >= 90 ? 'success' : 'warning'}
        />
        <StatCard
          label="Active Quality Alerts"
          value={activeAlerts}
          subtext="Requires rework or scrap"
          status={activeAlerts > 0 ? 'danger' : 'success'}
        />
        <StatCard
          label="Mean Bead Width"
          value={`${avgWidth} mm`}
          subtext="Continuity nominal: 97.8%"
          status="default"
        />
      </div>

      {/* Analytics Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        
        {/* Quality Trajectory Line Chart */}
        <div className="lg:col-span-2 bg-neutral-950 border border-neutral-800 p-4 rounded">
          <div className="flex items-center justify-between mb-3 border-b border-neutral-900 pb-2">
            <div>
              <h3 className="text-xs font-bold uppercase tracking-wider text-white">
                Quality Acceptance Trajectory (7 Days)
              </h3>
              <p className="text-[10px] text-neutral-500">Automated optical inspection acceptance vs rework volume</p>
            </div>
            <span className="text-[11px] text-emerald-400 border border-emerald-900/60 bg-emerald-950/20 px-2 py-0.5 rounded">
              PASS AVG: {passRate}%
            </span>
          </div>

          <div className="h-52 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={analytics?.quality_trajectory || []} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid stroke="#222222" strokeDasharray="2 2" />
                <XAxis dataKey="date" stroke="#666666" fontSize={10} tickLine={false} />
                <YAxis stroke="#666666" fontSize={10} tickLine={false} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0a0a0a', borderColor: '#333333', fontSize: '11px', color: '#ffffff' }}
                />
                <Line 
                  type="monotone" 
                  dataKey="acceptable" 
                  stroke="#10b981" 
                  strokeWidth={2} 
                  dot={{ r: 3, fill: '#10b981' }} 
                  name="Acceptable (Pass)"
                />
                <Line 
                  type="monotone" 
                  dataKey="review" 
                  stroke="#f59e0b" 
                  strokeWidth={2} 
                  dot={{ r: 3, fill: '#f59e0b' }} 
                  name="Review Required"
                />
                <Line 
                  type="monotone" 
                  dataKey="rejected" 
                  stroke="#ef4444" 
                  strokeWidth={2} 
                  dot={{ r: 3, fill: '#ef4444' }} 
                  name="Rejected (Scrap)"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* ISO 5817 Quality Level Distribution */}
        <div className="bg-neutral-950 border border-neutral-800 p-4 rounded flex flex-col justify-between">
          <div className="mb-2 border-b border-neutral-900 pb-2">
            <h3 className="text-xs font-bold uppercase tracking-wider text-white">
              ISO 5817 Standard Compliance
            </h3>
            <p className="text-[10px] text-neutral-500">Classification by stringent quality tiers</p>
          </div>

          <div className="h-44 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={isoData} margin={{ top: 10, right: 10, left: -25, bottom: 0 }}>
                <CartesianGrid stroke="#222222" strokeDasharray="2 2" />
                <XAxis dataKey="name" stroke="#777777" fontSize={9} tickLine={false} />
                <YAxis stroke="#777777" fontSize={10} tickLine={false} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0a0a0a', borderColor: '#333333', fontSize: '11px', color: '#ffffff' }}
                />
                <Bar dataKey="count" name="Seams">
                  {isoData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={BAR_COLORS[index % BAR_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="grid grid-cols-2 gap-1 text-[10px] text-neutral-400 pt-2 border-t border-neutral-900">
            <div className="flex items-center space-x-1.5">
              <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
              <span>Level B (Aerospace)</span>
            </div>
            <div className="flex items-center space-x-1.5">
              <span className="w-2 h-2 rounded-full bg-blue-500"></span>
              <span>Level C (Structural)</span>
            </div>
            <div className="flex items-center space-x-1.5">
              <span className="w-2 h-2 rounded-full bg-amber-500"></span>
              <span>Level D (General)</span>
            </div>
            <div className="flex items-center space-x-1.5">
              <span className="w-2 h-2 rounded-full bg-red-500"></span>
              <span>Non-Compliant</span>
            </div>
          </div>
        </div>
      </div>

      {/* Recent Inspection Activity Table */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-white">Recent Seam Inspections</h3>
            <p className="text-[10px] text-neutral-500">Chronological telemetry audit log</p>
          </div>
          <button
            onClick={() => setCurrentTab('history')}
            className="text-xs text-neutral-400 hover:text-white underline cursor-pointer"
          >
            View Complete Audit History →
          </button>
        </div>

        <HistoryTable 
          records={records.slice(0, 7)}
          onDeleteRecord={onDeleteRecord}
          onSelectRecord={onSelectRecord}
        />
      </div>

    </div>
  );
}
