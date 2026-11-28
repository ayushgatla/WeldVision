import React, { useState } from 'react';
import { inspectWeldImage, getPdfReportUrl } from '../services/api';

export default function InspectionHub({ onInspectionComplete }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [qualityLevel, setQualityLevel] = useState('B');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [activeView, setActiveView] = useState('annotated'); // 'annotated' | 'mask' | 'original'

  const sampleWelds = [
    { name: 'Surface Crack', filename: 'weld_defect_crack.jpg', type: 'crack' },
    { name: 'Porosity Pocket', filename: 'weld_defect_porosity.jpg', type: 'porosity' },
    { name: 'Undercut Groove', filename: 'weld_defect_undercut.jpg', type: 'undercut' },
    { name: 'Excessive Spatter', filename: 'weld_defect_spatter.jpg', type: 'spatter' },
    { name: 'Homogeneous Pass (Good)', filename: 'weld_pass_normal.jpg', type: 'normal' },
  ];

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      setSelectedFile(file);
      setPreviewUrl(URL.createObjectURL(file));
      setResult(null);
      setError(null);
    }
  };

  const handleSelectSample = async (sample) => {
    try {
      setLoading(true);
      setError(null);
      const res = await fetch(`/sample_images/${sample.filename}`);
      const blob = await res.blob();
      const file = new File([blob], sample.filename, { type: 'image/jpeg' });
      setSelectedFile(file);
      setPreviewUrl(URL.createObjectURL(file));

      // Trigger auto-inspection
      const data = await inspectWeldImage(file, `Sample inspection: ${sample.name}`, qualityLevel);
      setResult(data);
      if (onInspectionComplete) onInspectionComplete();
    } catch (err) {
      console.error(err);
      setError("Failed to load or inspect sample image.");
    } finally {
      setLoading(false);
    }
  };

  const handleInspect = async () => {
    if (!selectedFile) return;
    setLoading(true);
    setError(null);
    try {
      const data = await inspectWeldImage(selectedFile, '', qualityLevel);
      setResult(data);
      if (onInspectionComplete) onInspectionComplete();
    } catch (err) {
      console.error(err);
      setError("Inspection failed. Please ensure backend is reachable.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 font-mono text-xs">
      
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-3 border-b border-neutral-800">
        <div>
          <h1 className="text-lg font-bold text-white tracking-wider uppercase">Weld Seam Optical Inspection Hub</h1>
          <p className="text-neutral-500 mt-0.5">High-Resolution Defect Localization, Profilometry &amp; ISO 5817 Analysis</p>
        </div>
        
        {/* Quality Standard Selector */}
        <div className="flex items-center space-x-2">
          <span className="text-neutral-400">ISO 5817 Tier:</span>
          <select 
            value={qualityLevel}
            onChange={(e) => setQualityLevel(e.target.value)}
            className="bg-neutral-900 border border-neutral-700 text-white px-2 py-1 rounded cursor-pointer"
          >
            <option value="B">Level B (Stringent - Aerospace / High Pressure)</option>
            <option value="C">Level C (Intermediate - Structural / Automotive)</option>
            <option value="D">Level D (Moderate - General Fabrication)</option>
          </select>
        </div>
      </div>

      {/* Main Grid: Upload & Settings (Left) vs Visual HUD & Metrics (Right) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Left Control Column (4 Cols) */}
        <div className="lg:col-span-4 space-y-4">
          
          {/* Upload Box */}
          <div className="p-4 border border-neutral-800 rounded bg-neutral-950 space-y-3">
            <h3 className="font-bold text-white uppercase tracking-wider text-[11px] border-b border-neutral-900 pb-2">
              Seam Image Acquisition
            </h3>

            <label className="flex flex-col items-center justify-center border-2 border-dashed border-neutral-800 hover:border-amber-500 rounded p-6 cursor-pointer transition-colors bg-black/40">
              <span className="text-2xl mb-2">📸</span>
              <span className="text-neutral-300 font-semibold mb-1">Upload Macro Seam Image</span>
              <span className="text-neutral-500 text-[10px]">JPG, PNG, TIFF up to 20MB</span>
              <input 
                type="file" 
                accept="image/*" 
                onChange={handleFileChange} 
                className="hidden" 
              />
            </label>

            <button
              onClick={handleInspect}
              disabled={!selectedFile || loading}
              className={`w-full py-2 font-bold rounded uppercase tracking-wider transition ${
                !selectedFile || loading
                  ? 'bg-neutral-800 text-neutral-500 cursor-not-allowed'
                  : 'bg-amber-500 hover:bg-amber-400 text-black cursor-pointer shadow-[0_0_12px_rgba(245,158,11,0.4)]'
              }`}
            >
              {loading ? 'Processing Seam Optical Scan...' : 'Execute Deep Inspection'}
            </button>
          </div>

          {/* Quick Benchmark Samples */}
          <div className="p-4 border border-neutral-800 rounded bg-neutral-950 space-y-2">
            <h3 className="font-bold text-white uppercase tracking-wider text-[11px] border-b border-neutral-900 pb-2">
              Preset Test Weld Specimens
            </h3>
            <p className="text-[10px] text-neutral-500 mb-2">Select authentic weld sample to test detection:</p>
            <div className="grid grid-cols-1 gap-1.5">
              {sampleWelds.map((s) => (
                <button
                  key={s.type}
                  onClick={() => handleSelectSample(s)}
                  disabled={loading}
                  className="px-2.5 py-1.5 text-left border border-neutral-800 hover:border-neutral-600 rounded bg-neutral-900/60 hover:bg-neutral-900 text-neutral-300 hover:text-white flex items-center justify-between transition cursor-pointer"
                >
                  <span>{s.name}</span>
                  <span className="text-[10px] text-neutral-500 uppercase">{s.type}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Important Technical Note */}
          <div className="p-3 border border-neutral-800/80 rounded bg-neutral-950/40 text-[10px] text-neutral-400 space-y-1">
            <div className="font-bold text-neutral-300 uppercase">Industrial Engineering Note:</div>
            <div>
              WeldVision AI processes visible surface anomalies (cracks, porosity, undercut, spatter, lack of fusion). Sub-surface / volumetric defects require non-destructive radiographic (X-ray) or ultrasonic (UT) testing.
            </div>
          </div>

        </div>

        {/* Right Inspection & Telemetry Column (8 Cols) */}
        <div className="lg:col-span-8 space-y-4">
          
          {error && (
            <div className="p-3 border border-red-800 bg-red-950/30 text-red-400 rounded">
              {error}
            </div>
          )}

          {/* Image Display HUD */}
          <div className="p-4 border border-neutral-800 rounded bg-neutral-950 space-y-3">
            <div className="flex items-center justify-between border-b border-neutral-900 pb-2">
              <div className="flex items-center space-x-2">
                <span className="font-bold text-white uppercase">Visual Inspection Canvas</span>
                {result && (
                  <span className="text-[10px] text-neutral-500">
                    ID: {result.inspection_id} ({result.inference_time_ms} ms)
                  </span>
                )}
              </div>

              {/* View toggle */}
              {result && (
                <div className="flex items-center space-x-1 bg-neutral-900 p-0.5 rounded border border-neutral-800">
                  <button
                    onClick={() => setActiveView('annotated')}
                    className={`px-2 py-0.5 rounded text-[10px] cursor-pointer ${
                      activeView === 'annotated' ? 'bg-amber-500 text-black font-bold' : 'text-neutral-400 hover:text-white'
                    }`}
                  >
                    YOLO BBoxes
                  </button>
                  <button
                    onClick={() => setActiveView('mask')}
                    className={`px-2 py-0.5 rounded text-[10px] cursor-pointer ${
                      activeView === 'mask' ? 'bg-amber-500 text-black font-bold' : 'text-neutral-400 hover:text-white'
                    }`}
                  >
                    U-Net Mask
                  </button>
                  <button
                    onClick={() => setActiveView('original')}
                    className={`px-2 py-0.5 rounded text-[10px] cursor-pointer ${
                      activeView === 'original' ? 'bg-amber-500 text-black font-bold' : 'text-neutral-400 hover:text-white'
                    }`}
                  >
                    Original
                  </button>
                </div>
              )}
            </div>

            {/* Canvas Viewport */}
            <div className="relative min-h-[340px] bg-black border border-neutral-800 rounded flex items-center justify-center overflow-hidden">
              {loading && (
                <div className="absolute inset-0 bg-black/80 flex flex-col items-center justify-center space-y-2 z-10">
                  <div className="w-8 h-8 border-2 border-amber-500 border-t-transparent rounded-full animate-spin"></div>
                  <span className="text-amber-400 font-bold uppercase tracking-wider text-[11px]">
                    Analyzing Seam Ripples &amp; Flaws...
                  </span>
                </div>
              )}

              {result ? (
                <img
                  src={
                    activeView === 'annotated' 
                      ? result.annotated_image_url 
                      : activeView === 'mask' 
                      ? result.mask_image_url 
                      : result.original_image_url
                  }
                  alt="Inspection visual"
                  className="max-h-[460px] w-auto object-contain"
                />
              ) : previewUrl ? (
                <img
                  src={previewUrl}
                  alt="Preview"
                  className="max-h-[460px] w-auto object-contain opacity-80"
                />
              ) : (
                <div className="text-neutral-600 text-center space-y-1">
                  <div className="text-3xl">🔬</div>
                  <div>No seam image loaded. Upload or select a preset specimen.</div>
                </div>
              )}
            </div>
          </div>

          {/* Decision Verdict & Geometry Profiling (Shown when result is available) */}
          {result && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              
              {/* Decision Verdict Card */}
              <div className={`p-4 border rounded bg-neutral-950 space-y-2.5 ${
                result.verdict === 'ACCEPTABLE'
                  ? 'border-emerald-800 bg-emerald-950/10'
                  : result.verdict === 'REVIEW_REQUIRED'
                  ? 'border-amber-800 bg-amber-950/10'
                  : 'border-red-800 bg-red-950/10'
              }`}>
                <div className="flex items-center justify-between border-b border-neutral-900 pb-2">
                  <span className="font-bold uppercase tracking-wider text-white">Quality Verdict</span>
                  <span className={`px-2.5 py-0.5 rounded font-bold text-xs ${
                    result.verdict === 'ACCEPTABLE'
                      ? 'bg-emerald-500 text-black'
                      : result.verdict === 'REVIEW_REQUIRED'
                      ? 'bg-amber-500 text-black'
                      : 'bg-red-600 text-white'
                  }`}>
                    {result.verdict}
                  </span>
                </div>

                <div className="space-y-1">
                  <div className="flex justify-between text-neutral-400">
                    <span>Standard Applied:</span>
                    <span className="text-white font-semibold">{result.iso_grade}</span>
                  </div>
                  <div className="flex justify-between text-neutral-400">
                    <span>Severity Index:</span>
                    <span className={`font-bold ${result.severity_score >= 50 ? 'text-red-400' : 'text-emerald-400'}`}>
                      {result.severity_score} / 100
                    </span>
                  </div>
                  <div className="flex justify-between text-neutral-400">
                    <span>Defects Localized:</span>
                    <span className="text-white font-semibold">{result.defect_count}</span>
                  </div>
                  <div className="flex justify-between text-neutral-400">
                    <span>Automated Sorting Gate:</span>
                    <span className="text-amber-400 font-bold">{result.sorting_gate}</span>
                  </div>
                </div>

                {/* Recommendations */}
                <div className="pt-2 border-t border-neutral-900">
                  <div className="text-[10px] text-neutral-400 uppercase font-bold mb-1">Advisory Disposition:</div>
                  <div className="text-neutral-300 text-[11px] bg-black/40 p-2 rounded border border-neutral-800">
                    {result.recommendation}
                  </div>
                </div>

                {/* PDF Certificate Download Button */}
                <div className="pt-2">
                  <a
                    href={getPdfReportUrl(result.inspection_id)}
                    target="_blank"
                    rel="noreferrer"
                    className="w-full inline-block text-center py-2 bg-neutral-900 hover:bg-neutral-800 border border-neutral-700 hover:border-amber-500 text-white font-bold rounded transition"
                  >
                    📄 Download Official ISO 5817 Certificate (PDF)
                  </a>
                </div>
              </div>

              {/* Seam Geometry Profiling Card */}
              <div className="p-4 border border-neutral-800 rounded bg-neutral-950 space-y-2.5">
                <div className="flex items-center justify-between border-b border-neutral-900 pb-2">
                  <span className="font-bold uppercase tracking-wider text-white">Seam Geometry Profiling</span>
                  <span className="text-[10px] text-neutral-500">Macro Optical Calibration</span>
                </div>

                <div className="space-y-1.5">
                  <div className="flex justify-between">
                    <span className="text-neutral-400">Mean Bead Width:</span>
                    <span className="text-white font-bold">{result.geometry?.mean_bead_width_mm} mm</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-400">Width Deviation (Std):</span>
                    <span className="text-neutral-300">± {result.geometry?.std_bead_width_mm} mm</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-400">Bead Continuity:</span>
                    <span className="text-emerald-400 font-bold">{result.geometry?.continuity_pct} %</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-400">Surface Irregularity:</span>
                    <span className="text-neutral-300">{result.geometry?.surface_irregularity_index} idx</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-400">Total Seam Area:</span>
                    <span className="text-neutral-300">{result.geometry?.total_seam_area_mm2} mm²</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-400">Affected Defect Area:</span>
                    <span className="text-amber-400 font-bold">{result.geometry?.affected_area_pct} %</span>
                  </div>
                </div>

                {/* Defect List breakdown */}
                {result.defects && result.defects.length > 0 && (
                  <div className="pt-2 border-t border-neutral-900 space-y-1">
                    <div className="text-[10px] text-neutral-400 uppercase font-bold">Detected Indication List:</div>
                    <div className="max-h-24 overflow-y-auto space-y-1">
                      {result.defects.map((d, i) => (
                        <div key={i} className="flex justify-between text-[10px] bg-neutral-900/60 p-1 rounded">
                          <span className="text-white font-medium">{d.category}</span>
                          <span className="text-neutral-400">{d.severity} ({Math.round(d.confidence * 100)}%)</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

            </div>
          )}

        </div>

      </div>

    </div>
  );
}
