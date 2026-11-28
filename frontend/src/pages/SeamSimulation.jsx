import React, { useState, useEffect, useRef } from 'react';
import { getSimulationSample, getSimulationStats, resetSimulation } from '../services/api';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip } from 'recharts';

export default function SeamSimulation({ onSimulationUpdate }) {
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(1); // 1x, 2x, 4x
  const [selectedPreference, setSelectedPreference] = useState('random');
  const [currentSample, setCurrentSample] = useState(null);
  const [stats, setStats] = useState({
    total_simulated: 0,
    dispatched_gate1: 0,
    rework_gate2: 0,
    scrap_gate3: 0,
  });
  const [scanLaserPos, setScanLaserPos] = useState(0); // 0 to 100%
  const [historyEvents, setHistoryEvents] = useState([]);
  const timerRef = useRef(null);

  const fetchSample = async () => {
    try {
      const data = await getSimulationSample(selectedPreference);
      if (data && !data.error) {
        setCurrentSample(data);
        setStats(data.sim_stats);
        setHistoryEvents((prev) => [
          {
            part_id: data.part_id,
            finding: data.primary_defect,
            gate: data.sorting_gate,
            verdict: data.verdict,
            time: new Date().toLocaleTimeString(),
          },
          ...prev.slice(0, 9),
        ]);
        if (onSimulationUpdate) onSimulationUpdate();
      }
    } catch (err) {
      console.error("Simulation tick error:", err);
    }
  };

  useEffect(() => {
    getSimulationStats().then(setStats).catch(() => {});
    fetchSample(); // initial sample
  }, []);

  // Continuous run effect
  useEffect(() => {
    if (running) {
      const intervalMs = Math.max(1200, 3500 / speed);
      timerRef.current = setInterval(() => {
        fetchSample();
      }, intervalMs);
    } else {
      if (timerRef.current) clearInterval(timerRef.current);
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [running, speed, selectedPreference]);

  // Laser animation loop
  useEffect(() => {
    const laserTimer = setInterval(() => {
      setScanLaserPos((p) => (p + 3) % 100);
    }, 40);
    return () => clearInterval(laserTimer);
  }, []);

  const handleReset = async () => {
    try {
      const res = await resetSimulation();
      setStats(res.sim_stats);
      setHistoryEvents([]);
    } catch (err) {
      console.error(err);
    }
  };

  // Convert width profile to chart data
  const profileChartData = (currentSample?.geometry?.width_profile_samples || []).map((w, i) => ({
    pos: `${i * 2}mm`,
    width: w
  }));

  return (
    <div className="space-y-6 font-mono text-xs">
      
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-3 border-b border-neutral-800">
        <div>
          <h1 className="text-lg font-bold text-white tracking-wider uppercase">
            Robotic Seam Inspection Cell Simulation
          </h1>
          <p className="text-neutral-500 mt-0.5">
            Automated Laser Profilometry, High-Speed Defect Scanning &amp; Pneumatic Divert Actuation
          </p>
        </div>

        {/* Controls */}
        <div className="flex items-center space-x-2">
          <div className="flex items-center space-x-1 bg-neutral-900 border border-neutral-800 p-0.5 rounded">
            {[1, 2, 4].map((s) => (
              <button
                key={s}
                onClick={() => setSpeed(s)}
                className={`px-2 py-1 rounded text-[10px] cursor-pointer ${
                  speed === s ? 'bg-white text-black font-bold' : 'text-neutral-400 hover:text-white'
                }`}
              >
                {s}x
              </button>
            ))}
          </div>

          <button
            onClick={() => setRunning(!running)}
            className={`px-3 py-1.5 font-bold rounded uppercase transition cursor-pointer ${
              running
                ? 'bg-red-600 hover:bg-red-500 text-white'
                : 'bg-emerald-500 hover:bg-emerald-400 text-black shadow-[0_0_10px_rgba(16,185,129,0.5)]'
            }`}
          >
            {running ? '⏸ Stop Cell' : '▶ Start Automated Cell'}
          </button>

          <button
            onClick={fetchSample}
            disabled={running}
            className="px-3 py-1.5 border border-neutral-700 hover:border-neutral-500 text-neutral-300 hover:text-white rounded cursor-pointer"
          >
            Step Single
          </button>

          <button
            onClick={handleReset}
            className="px-2 py-1.5 border border-neutral-800 hover:border-red-800 text-neutral-500 hover:text-red-400 rounded cursor-pointer text-[10px]"
            title="Reset telemetry counters"
          >
            Reset
          </button>
        </div>
      </div>

      {/* Sorting Telemetry Bin Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="p-3 border border-neutral-800 rounded bg-neutral-950">
          <div className="text-neutral-500 text-[10px] uppercase">Total Parts Processed</div>
          <div className="text-xl font-bold text-white mt-1">{stats.total_simulated}</div>
          <div className="text-[10px] text-neutral-500 mt-0.5">Automated visual passes</div>
        </div>

        <div className="p-3 border border-emerald-950/80 rounded bg-emerald-950/20">
          <div className="text-emerald-500 text-[10px] uppercase flex items-center justify-between">
            <span>Gate 1: Dispatch (Pass)</span>
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
          </div>
          <div className="text-xl font-bold text-emerald-400 mt-1">{stats.dispatched_gate1}</div>
          <div className="text-[10px] text-neutral-500 mt-0.5">Satisfies ISO 5817</div>
        </div>

        <div className="p-3 border border-amber-950/80 rounded bg-amber-950/20">
          <div className="text-amber-500 text-[10px] uppercase flex items-center justify-between">
            <span>Gate 2: Rework (Review)</span>
            <span className="w-1.5 h-1.5 rounded-full bg-amber-400"></span>
          </div>
          <div className="text-xl font-bold text-amber-400 mt-1">{stats.rework_gate2}</div>
          <div className="text-[10px] text-neutral-500 mt-0.5">Manual dressing / NDT</div>
        </div>

        <div className="p-3 border border-red-950/80 rounded bg-red-950/20">
          <div className="text-red-500 text-[10px] uppercase flex items-center justify-between">
            <span>Gate 3: Scrap (Reject)</span>
            <span className="w-1.5 h-1.5 rounded-full bg-red-400"></span>
          </div>
          <div className="text-xl font-bold text-red-400 mt-1">{stats.scrap_gate3}</div>
          <div className="text-[10px] text-neutral-500 mt-0.5">Critical crack breach</div>
        </div>
      </div>

      {/* Main Simulation Rig & Telemetry Canvas */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Visual Inspection Rig (8 Cols) */}
        <div className="lg:col-span-8 space-y-4">
          
          <div className="p-4 border border-neutral-800 rounded bg-neutral-950 space-y-3">
            <div className="flex items-center justify-between border-b border-neutral-900 pb-2">
              <div className="flex items-center space-x-2">
                <span className="w-2 h-2 bg-amber-500 rounded-full animate-pulse"></span>
                <span className="font-bold text-white uppercase">Robotic Inspection Rig — Cell WLD-01</span>
              </div>
              <span className="text-[10px] text-neutral-400">
                Current Part: <strong className="text-white">{currentSample?.part_id || 'IDLE'}</strong>
              </span>
            </div>

            {/* Simulated Robotic Inspection Enclosure */}
            <div className="relative h-80 bg-neutral-950 border border-neutral-800 rounded flex flex-col justify-between overflow-hidden p-4">
              
              {/* Overhead Laser Scanner Mount */}
              <div className="flex items-center justify-between border-b border-neutral-900 pb-2 text-[10px] text-neutral-400">
                <div className="flex items-center space-x-2">
                  <span className="text-amber-400 font-bold">[OPTO-LASER SENSOR]</span>
                  <span>Triangulation Scan Active</span>
                </div>
                <div className="text-neutral-500">Position: {scanLaserPos.toFixed(0)}%</div>
              </div>

              {/* Center Workpiece with Animated Laser Beam */}
              <div className="relative flex-1 my-3 flex items-center justify-center bg-black/60 border border-neutral-900 rounded overflow-hidden">
                {currentSample?.annotated_base64 ? (
                  <img
                    src={currentSample.annotated_base64}
                    alt="Current inspected seam"
                    className="max-h-full max-w-full object-contain"
                  />
                ) : (
                  <div className="text-neutral-600">Specimen Positioning...</div>
                )}

                {/* Animated Optical Laser Sweep Line */}
                <div 
                  className="absolute top-0 bottom-0 w-0.5 bg-red-500 shadow-[0_0_12px_rgba(239,68,68,1)] transition-all pointer-events-none"
                  style={{ left: `${scanLaserPos}%` }}
                >
                  <div className="absolute top-1 left-1 bg-red-600 text-white text-[8px] px-1 py-0.2 rounded font-bold">
                    LASER SCAN
                  </div>
                </div>
              </div>

              {/* Bottom Conveyor Track & 3 Pneumatic Actuators */}
              <div className="grid grid-cols-3 gap-2 pt-2 border-t border-neutral-900 text-center text-[10px]">
                <div className={`p-1.5 rounded border transition-colors ${
                  currentSample?.sorting_gate === 'GATE_1_DISPATCH'
                    ? 'border-emerald-500 bg-emerald-950/40 text-emerald-300 font-bold shadow-[0_0_8px_rgba(16,185,129,0.3)]'
                    : 'border-neutral-900 text-neutral-500'
                }`}>
                  <div>GATE 1: DISPATCH</div>
                  <div className="text-[9px] mt-0.5">Pneumatic Arm [OFF]</div>
                </div>

                <div className={`p-1.5 rounded border transition-colors ${
                  currentSample?.sorting_gate === 'GATE_2_REWORK'
                    ? 'border-amber-500 bg-amber-950/40 text-amber-300 font-bold shadow-[0_0_8px_rgba(245,158,11,0.3)]'
                    : 'border-neutral-900 text-neutral-500'
                }`}>
                  <div>GATE 2: REWORK</div>
                  <div className="text-[9px] mt-0.5">Pneumatic Arm [ARMED]</div>
                </div>

                <div className={`p-1.5 rounded border transition-colors ${
                  currentSample?.sorting_gate === 'GATE_3_SCRAP'
                    ? 'border-red-500 bg-red-950/40 text-red-300 font-bold shadow-[0_0_8px_rgba(239,68,68,0.3)]'
                    : 'border-neutral-900 text-neutral-500'
                }`}>
                  <div>GATE 3: SCRAP</div>
                  <div className="text-[9px] mt-0.5">Pneumatic Arm [EJECT]</div>
                </div>
              </div>

            </div>

            {/* Laser Profilometry Oscilloscope Graph */}
            <div className="p-3 border border-neutral-800 rounded bg-neutral-950">
              <div className="flex items-center justify-between mb-2">
                <span className="text-[10px] font-bold text-white uppercase">
                  Optical Profilometer — Longitudinal Bead Width Profile (mm)
                </span>
                <span className="text-[10px] text-amber-400">
                  Mean: {currentSample?.geometry?.mean_bead_width_mm || 0} mm (±{currentSample?.geometry?.std_bead_width_mm || 0})
                </span>
              </div>
              <div className="h-24 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={profileChartData} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
                    <XAxis dataKey="pos" stroke="#555" fontSize={8} tickLine={false} />
                    <YAxis stroke="#555" fontSize={8} tickLine={false} domain={[0, 25]} />
                    <Tooltip contentStyle={{ backgroundColor: '#000', fontSize: '10px' }} />
                    <Line type="monotone" dataKey="width" stroke="#f59e0b" strokeWidth={1.5} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

          </div>

        </div>

        {/* Right Event Log & Telemetry Column (4 Cols) */}
        <div className="lg:col-span-4 space-y-4">
          
          {/* Active Part Disposition Box */}
          <div className="p-4 border border-neutral-800 rounded bg-neutral-950 space-y-3">
            <h3 className="font-bold text-white uppercase tracking-wider text-[11px] border-b border-neutral-900 pb-2">
              Optical Scan Disposition
            </h3>

            {currentSample ? (
              <div className="space-y-2">
                <div className="flex justify-between">
                  <span className="text-neutral-400">Verdict:</span>
                  <span className={`font-bold ${
                    currentSample.verdict === 'ACCEPTABLE' ? 'text-emerald-400' : currentSample.verdict === 'REVIEW_REQUIRED' ? 'text-amber-400' : 'text-red-400'
                  }`}>
                    {currentSample.verdict}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-neutral-400">Primary Finding:</span>
                  <span className="text-white font-medium">{currentSample.primary_defect}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-neutral-400">Severity Score:</span>
                  <span className="text-white">{currentSample.severity_score} / 100</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-neutral-400">Routed Gate:</span>
                  <span className="text-amber-400 font-bold">{currentSample.sorting_gate}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-neutral-400">Continuity:</span>
                  <span className="text-white">{currentSample.geometry?.continuity_pct}%</span>
                </div>

                <div className="pt-2 border-t border-neutral-900 text-neutral-400 text-[10px]">
                  <div>Recommendation:</div>
                  <div className="text-neutral-300 mt-0.5 bg-black/40 p-1.5 rounded border border-neutral-800">
                    {currentSample.recommendation}
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-neutral-500 py-4 text-center">Awaiting inspection cycle...</div>
            )}
          </div>

          {/* Test Defect Selector */}
          <div className="p-3 border border-neutral-800 rounded bg-neutral-950 space-y-2">
            <div className="text-neutral-400 text-[10px] uppercase font-bold">Inject Defect Profile:</div>
            <select
              value={selectedPreference}
              onChange={(e) => setSelectedPreference(e.target.value)}
              className="w-full bg-neutral-900 border border-neutral-700 text-white px-2 py-1 rounded cursor-pointer text-xs"
            >
              <option value="random">Random Sample Pool</option>
              <option value="crack">Surface Crack (Forces Scrap)</option>
              <option value="porosity">Porosity Cluster</option>
              <option value="undercut">Undercut Seam Edge</option>
              <option value="normal">Normal Homogeneous Seam</option>
            </select>
          </div>

          {/* Live Robotic Log */}
          <div className="p-3 border border-neutral-800 rounded bg-neutral-950 space-y-2">
            <div className="text-neutral-400 text-[10px] uppercase font-bold">Live Inspection Stream:</div>
            <div className="max-h-48 overflow-y-auto space-y-1.5 text-[10px]">
              {historyEvents.map((ev, i) => (
                <div key={i} className="flex justify-between items-center bg-neutral-900/60 p-1.5 rounded border border-neutral-900">
                  <div>
                    <span className="text-neutral-500 mr-1.5">[{ev.time}]</span>
                    <span className="text-white font-medium">{ev.part_id}</span>
                  </div>
                  <span className={`px-1 rounded text-[9px] font-bold ${
                    ev.verdict === 'ACCEPTABLE' ? 'bg-emerald-950 text-emerald-400' : ev.verdict === 'REVIEW_REQUIRED' ? 'bg-amber-950 text-amber-400' : 'bg-red-950 text-red-400'
                  }`}>
                    {ev.gate.replace('GATE_', 'G')}
                  </span>
                </div>
              ))}
            </div>
          </div>

        </div>

      </div>

    </div>
  );
}
