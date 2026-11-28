import React, { useState, useRef, useEffect } from 'react';
import { inspectLiveFrame, inspectWeldImage } from '../services/api';

export default function LiveMonitor({ onAlertLogged }) {
  const [isActive, setIsActive] = useState(false);
  const [fps, setFps] = useState(0);
  const [latency, setLatency] = useState(0);
  const [status, setStatus] = useState('ACCEPTABLE');
  const [trackedDefects, setTrackedDefects] = useState([]);
  const [uniqueCumulative, setUniqueCumulative] = useState(0);
  const [errorMessage, setErrorMessage] = useState(null);
  const [annotatedFrameUrl, setAnnotatedFrameUrl] = useState(null);
  const [captureSaved, setCaptureSaved] = useState(false);

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const isProcessingRef = useRef(false);
  const animationFrameRef = useRef(null);

  // Start webcam
  const startCamera = async () => {
    try {
      setErrorMessage(null);
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480, facingMode: 'environment' },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.play();
      }
      setIsActive(true);
    } catch (err) {
      console.error("Camera access failed:", err);
      setErrorMessage("Camera access denied or unavailable. You can use simulation mode or presets.");
      setIsActive(false);
    }
  };

  // Stop camera
  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
    }
    setIsActive(false);
    setFps(0);
    setAnnotatedFrameUrl(null);
  };

  // Main processing loop
  useEffect(() => {
    let timerId;
    if (isActive) {
      timerId = setInterval(async () => {
        if (isProcessingRef.current) return;
        const video = videoRef.current;
        const canvas = canvasRef.current;

        if (video && canvas && video.readyState === 4) {
          isProcessingRef.current = true;
          try {
            canvas.width = 640;
            canvas.height = 480;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(video, 0, 0, 640, 480);
            const frameBase64 = canvas.toDataURL('image/jpeg', 0.75);

            const res = await inspectLiveFrame(frameBase64, 'webcam');
            if (res) {
              setFps(res.fps);
              setLatency(res.latency_ms);
              setStatus(res.status);
              setTrackedDefects(res.tracked_defects || []);
              setUniqueCumulative(res.cumulative_unique_defects || 0);
              if (res.annotated_frame_base64) {
                setAnnotatedFrameUrl(res.annotated_frame_base64);
              }
            }
          } catch (err) {
            console.error("Frame inference error:", err);
          } finally {
            isProcessingRef.current = false;
          }
        }
      }, 250); // 4 FPS client sampling for responsive UI
    }

    return () => {
      if (timerId) clearInterval(timerId);
    };
  }, [isActive]);

  const handleCaptureSnapshot = async () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    try {
      setCaptureSaved(false);
      canvas.toBlob(async (blob) => {
        const file = new File([blob], `live_snapshot_${Date.now()}.jpg`, { type: 'image/jpeg' });
        await inspectWeldImage(file, 'Live video inspection capture');
        setCaptureSaved(true);
        if (onAlertLogged) onAlertLogged();
        setTimeout(() => setCaptureSaved(false), 3000);
      }, 'image/jpeg', 0.95);
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="space-y-6 font-mono text-xs">
      
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-3 border-b border-neutral-800">
        <div>
          <h1 className="text-lg font-bold text-white tracking-wider uppercase">
            Live Stream Seam Monitor &amp; Temporal Tracker
          </h1>
          <p className="text-neutral-500 mt-0.5">
            Real-Time Visual Seam Feeds, Persistent Defect Tracking &amp; Duplicate Counting Prevention
          </p>
        </div>

        <div className="flex items-center space-x-2">
          {!isActive ? (
            <button
              onClick={startCamera}
              className="px-3 py-1.5 bg-emerald-500 hover:bg-emerald-400 text-black font-bold rounded uppercase transition cursor-pointer shadow-[0_0_8px_rgba(16,185,129,0.5)]"
            >
              Start Camera Feed
            </button>
          ) : (
            <button
              onClick={stopCamera}
              className="px-3 py-1.5 bg-red-600 hover:bg-red-500 text-white font-bold rounded uppercase transition cursor-pointer"
            >
              Disconnect Feed
            </button>
          )}

          {isActive && (
            <button
              onClick={handleCaptureSnapshot}
              className="px-3 py-1.5 bg-neutral-900 border border-neutral-700 hover:border-amber-500 text-white rounded transition cursor-pointer"
            >
              📸 Log Snapshot
            </button>
          )}
        </div>
      </div>

      {captureSaved && (
        <div className="p-2 border border-emerald-800 bg-emerald-950/40 text-emerald-400 rounded text-center font-bold">
          ✓ Frame Snapshot Saved &amp; Persisted to Audit Log
        </div>
      )}

      {errorMessage && (
        <div className="p-3 border border-red-800 bg-red-950/30 text-red-400 rounded">
          {errorMessage}
        </div>
      )}

      {/* Main Grid: Live HUD (8 Cols) vs Telemetry (4 Cols) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Live Video Canvas Column */}
        <div className="lg:col-span-8 space-y-4">
          <div className="p-4 border border-neutral-800 rounded bg-neutral-950 space-y-3">
            <div className="flex items-center justify-between border-b border-neutral-900 pb-2">
              <div className="flex items-center space-x-2">
                <span className={`w-2.5 h-2.5 rounded-full ${isActive ? 'bg-red-500 animate-pulse' : 'bg-neutral-600'}`}></span>
                <span className="font-bold text-white uppercase">Live Video Inspection HUD</span>
              </div>
              <div className="flex items-center space-x-3 text-[11px]">
                <span className="text-neutral-400">FPS: <strong className="text-white">{fps}</strong></span>
                <span className="text-neutral-400">Latency: <strong className="text-white">{latency} ms</strong></span>
              </div>
            </div>

            {/* Viewport */}
            <div className="relative min-h-[380px] bg-black border border-neutral-800 rounded flex items-center justify-center overflow-hidden">
              <video
                ref={videoRef}
                playsInline
                muted
                className={`w-full max-h-[460px] object-contain ${annotatedFrameUrl ? 'hidden' : 'block'}`}
              />

              {annotatedFrameUrl && (
                <img
                  src={annotatedFrameUrl}
                  alt="Live annotated stream"
                  className="w-full max-h-[460px] object-contain"
                />
              )}

              {!isActive && (
                <div className="absolute inset-0 flex flex-col items-center justify-center space-y-2 text-neutral-600">
                  <div className="text-4xl">📹</div>
                  <div>Camera stream disconnected. Click "Start Camera Feed".</div>
                </div>
              )}

              {/* Status beacon overlay */}
              {isActive && (
                <div className="absolute top-3 left-3 bg-black/80 border border-neutral-700 px-2.5 py-1 rounded backdrop-blur-xs flex items-center space-x-2">
                  <span className={`w-2 h-2 rounded-full ${
                    status === 'ACCEPTABLE' ? 'bg-emerald-500' : status === 'REVIEW_REQUIRED' ? 'bg-amber-500' : 'bg-red-500'
                  }`}></span>
                  <span className="font-bold text-white uppercase">{status}</span>
                </div>
              )}
            </div>

            {/* Hidden canvas for video sampling */}
            <canvas ref={canvasRef} className="hidden" />
          </div>
        </div>

        {/* Temporal Defect Tracker Sidebar */}
        <div className="lg:col-span-4 space-y-4">
          
          {/* Tracker Metrics Card */}
          <div className="p-4 border border-neutral-800 rounded bg-neutral-950 space-y-3">
            <h3 className="font-bold text-white uppercase tracking-wider text-[11px] border-b border-neutral-900 pb-2">
              Temporal Defect Tracker
            </h3>

            <div className="space-y-2">
              <div className="flex justify-between">
                <span className="text-neutral-400">Active Defect Tracks:</span>
                <span className="text-white font-bold">{trackedDefects.length}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-neutral-400">Cumulative Unique Defects:</span>
                <span className="text-amber-400 font-bold">{uniqueCumulative}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-neutral-400">De-Duplication Algorithm:</span>
                <span className="text-neutral-300">IoU Spatial Matching</span>
              </div>
            </div>

            <div className="p-2 border border-neutral-800/80 rounded bg-black/40 text-[10px] text-neutral-500">
              * Defects tracked over consecutive frames maintain consistent IDs, preventing duplicate count inflation in high-speed inspection.
            </div>
          </div>

          {/* Active Tracks List */}
          <div className="p-4 border border-neutral-800 rounded bg-neutral-950 space-y-3">
            <h3 className="font-bold text-white uppercase tracking-wider text-[11px] border-b border-neutral-900 pb-2">
              Active Tracked Flaws
            </h3>

            <div className="max-h-60 overflow-y-auto space-y-1.5">
              {trackedDefects.length === 0 ? (
                <div className="text-neutral-500 py-3 text-center text-[10px]">
                  No defects currently localized in field-of-view.
                </div>
              ) : (
                trackedDefects.map((t) => (
                  <div key={t.track_id} className="p-2 border border-neutral-800 rounded bg-neutral-900/40 space-y-1">
                    <div className="flex justify-between items-center">
                      <span className="text-amber-400 font-bold">#TRK-{t.track_id}</span>
                      <span className={`px-1.5 py-0.2 rounded text-[9px] font-bold ${
                        t.severity === 'CRITICAL' ? 'bg-red-950 text-red-400' : 'bg-amber-950 text-amber-400'
                      }`}>
                        {t.severity}
                      </span>
                    </div>
                    <div className="flex justify-between text-neutral-300">
                      <span>{t.category}</span>
                      <span className="text-neutral-400">{Math.round(t.confidence * 100)}%</span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

        </div>

      </div>

    </div>
  );
}
