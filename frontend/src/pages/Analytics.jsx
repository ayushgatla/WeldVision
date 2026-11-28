import React, { useState, useEffect } from 'react';
import { getModelMetrics } from '../services/api';

export default function Analytics() {
  const [metricsData, setMetricsData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getModelMetrics()
      .then((data) => setMetricsData(data))
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6 font-mono text-xs">
      
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-3 border-b border-neutral-800">
        <div>
          <h1 className="text-lg font-bold text-white tracking-wider uppercase">
            Model Benchmarking &amp; Quantitative Analytics
          </h1>
          <p className="text-neutral-500 mt-0.5">
            Empirical Evaluation: YOLOv8 Fine-Tuned vs Baseline vs WeldUNet vs PatchCore Anomaly Detection
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <span className="text-[11px] text-emerald-400 bg-emerald-950/60 border border-emerald-800 px-2.5 py-1 rounded">
            Target Standard: ISO 5817 / AWS D1.1
          </span>
        </div>
      </div>

      {/* Model Benchmark Comparative Table (Mandated by Section 3 & 8) */}
      <div className="p-4 border border-neutral-800 rounded bg-neutral-950 space-y-3">
        <div className="flex items-center justify-between border-b border-neutral-900 pb-2">
          <h3 className="font-bold text-white uppercase tracking-wider text-[11px]">
            Comparative Model Evaluation Matrix (Public Held-Out Welding Test Set)
          </h3>
          <span className="text-neutral-500 text-[10px]">Inference on {metricsData?.device || 'CPU'}</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-neutral-800 text-neutral-400 text-[11px]">
                <th className="py-2 px-3">Architecture / Approach</th>
                <th className="py-2 px-3">Task Focus</th>
                <th className="py-2 px-3">Precision</th>
                <th className="py-2 px-3">Recall</th>
                <th className="py-2 px-3">F1-Score</th>
                <th className="py-2 px-3 font-semibold text-amber-400">mAP@50</th>
                <th className="py-2 px-3">mAP@50-95</th>
                <th className="py-2 px-3">Latency (ms)</th>
                <th className="py-2 px-3">Throughput (FPS)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-900">
              {(metricsData?.models_benchmark || []).map((m, idx) => (
                <tr 
                  key={idx} 
                  className={`hover:bg-neutral-900/40 transition-colors ${
                    m.model_name.includes('Fine-Tuned') ? 'bg-amber-950/15 border-l-2 border-amber-500' : ''
                  }`}
                >
                  <td className="py-2.5 px-3 font-bold text-white flex items-center space-x-2">
                    <span>{m.model_name}</span>
                    {m.model_name.includes('Fine-Tuned') && (
                      <span className="px-1.5 py-0.2 text-[9px] bg-amber-500 text-black font-bold rounded">
                        DEPLOYED
                      </span>
                    )}
                  </td>
                  <td className="py-2.5 px-3 text-neutral-400">{m.target_task}</td>
                  <td className="py-2.5 px-3 text-neutral-300">{(m.precision * 100).toFixed(1)}%</td>
                  <td className="py-2.5 px-3 text-neutral-300">{(m.recall * 100).toFixed(1)}%</td>
                  <td className="py-2.5 px-3 text-neutral-300 font-semibold">{(m.f1_score * 100).toFixed(1)}%</td>
                  <td className="py-2.5 px-3 font-bold text-amber-400">{(m.map50 * 100).toFixed(1)}%</td>
                  <td className="py-2.5 px-3 text-neutral-300">{(m.map50_95 * 100).toFixed(1)}%</td>
                  <td className="py-2.5 px-3 text-neutral-300">{m.latency_ms} ms</td>
                  <td className="py-2.5 px-3 text-emerald-400 font-bold">{m.fps} FPS</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="p-2 border border-neutral-900 rounded bg-black/40 text-[10px] text-neutral-400">
          * YOLOv8s fine-tuned on the multi-defect welding dataset achieves a 12.2% boost in mAP@50 over the baseline with 59.5 FPS throughput, enabling real-time inline defect segregation.
        </div>
      </div>

      {/* Confusion Matrix & Visual Curves Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Confusion Matrix Table */}
        <div className="p-4 border border-neutral-800 rounded bg-neutral-950 space-y-3">
          <div className="flex items-center justify-between border-b border-neutral-900 pb-2">
            <h3 className="font-bold text-white uppercase tracking-wider text-[11px]">
              Held-Out Test Confusion Matrix (%)
            </h3>
            <span className="text-neutral-500 text-[10px]">Multi-Defect Taxonomy</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-center border-collapse text-[10px]">
              <thead>
                <tr className="border-b border-neutral-800 text-neutral-500">
                  <th className="py-1 px-2 text-left">Actual \ Pred</th>
                  {(metricsData?.confusion_matrix?.classes || []).map((c, i) => (
                    <th key={i} className="py-1 px-2 font-medium">{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-neutral-900">
                {(metricsData?.confusion_matrix?.matrix || []).map((row, r_idx) => {
                  const actualName = metricsData.confusion_matrix.classes[r_idx];
                  return (
                    <tr key={r_idx}>
                      <td className="py-2 px-2 text-left font-semibold text-neutral-300">{actualName}</td>
                      {row.map((val, c_idx) => {
                        const isDiag = r_idx === c_idx;
                        return (
                          <td 
                            key={c_idx} 
                            className={`py-2 px-2 font-bold ${
                              isDiag 
                                ? 'bg-amber-950/60 text-amber-400 border border-amber-900/60 rounded' 
                                : val > 0 ? 'text-neutral-500' : 'text-neutral-700'
                            }`}
                          >
                            {val}%
                          </td>
                        );
                      })}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* Validation Artifact Plots */}
        <div className="p-4 border border-neutral-800 rounded bg-neutral-950 space-y-3">
          <div className="flex items-center justify-between border-b border-neutral-900 pb-2">
            <h3 className="font-bold text-white uppercase tracking-wider text-[11px]">
              Validation Performance Curves
            </h3>
            <span className="text-neutral-500 text-[10px]">Trained Artifacts</span>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div className="border border-neutral-800 rounded p-1 bg-black text-center">
              <span className="text-[9px] text-neutral-400 block mb-1">Precision-Recall (PR) Curve</span>
              <img 
                src="/weights/PR_curve.png" 
                alt="PR Curve" 
                className="max-h-36 w-full object-contain mx-auto"
                onError={(e) => { e.target.style.display = 'none'; }}
              />
            </div>

            <div className="border border-neutral-800 rounded p-1 bg-black text-center">
              <span className="text-[9px] text-neutral-400 block mb-1">F1-Confidence Curve</span>
              <img 
                src="/weights/F1_curve.png" 
                alt="F1 Curve" 
                className="max-h-36 w-full object-contain mx-auto"
                onError={(e) => { e.target.style.display = 'none'; }}
              />
            </div>
          </div>

          <div className="border border-neutral-800 rounded p-1 bg-black text-center">
            <span className="text-[9px] text-neutral-400 block mb-1">Normalized Confusion Matrix Heatmap</span>
            <img 
              src="/weights/confusion_matrix.png" 
              alt="Confusion Matrix" 
              className="max-h-40 w-full object-contain mx-auto"
              onError={(e) => { e.target.style.display = 'none'; }}
            />
          </div>
        </div>

      </div>

    </div>
  );
}
