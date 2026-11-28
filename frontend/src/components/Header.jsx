import React from 'react';

export default function Header({ 
  currentTab, 
  setCurrentTab, 
  health, 
  activeAlertsCount = 0,
  onReloadModel 
}) {
  const navItems = [
    { id: 'dashboard', label: 'Dashboard' },
    { id: 'simulation', label: 'Robotic Seam Cell' },
    { id: 'inspect', label: 'Inspection Hub' },
    { id: 'live', label: 'Live Monitor' },
    { id: 'history', label: 'Audit History', badge: activeAlertsCount },
    { id: 'analytics', label: 'Model Benchmark & Reports' },
  ];

  return (
    <header className="border-b border-neutral-800 bg-black sticky top-0 z-50 font-mono">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 flex items-center justify-between h-14">
        
        {/* Brand Title */}
        <div 
          className="cursor-pointer" 
          onClick={() => setCurrentTab('dashboard')}
        >
          <div className="font-bold text-white text-sm tracking-wider uppercase flex items-center space-x-2">
            <span className="inline-block w-2.5 h-2.5 bg-amber-500 rounded-xs shadow-[0_0_8px_rgba(245,158,11,0.6)]"></span>
            <span className="tracking-tight">WELDVISION AI</span>
            <span className="text-[10px] bg-neutral-800 text-neutral-300 px-1.5 py-0.5 rounded font-normal">v2.1 ISO-5817</span>
          </div>
          <div className="text-[10px] text-neutral-400 uppercase tracking-widest">
            Intelligent Welding Quality Inspection System
          </div>
        </div>

        {/* Desktop Navigation Tabs */}
        <nav className="hidden md:flex items-center space-x-1">
          {navItems.map((item) => {
            const active = currentTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setCurrentTab(item.id)}
                className={`px-3 py-1.5 text-xs transition-colors cursor-pointer flex items-center space-x-1.5 ${
                  active
                    ? 'text-white border-b-2 border-amber-500 font-bold'
                    : 'text-neutral-400 hover:text-white'
                }`}
              >
                <span>{item.label}</span>
                {item.badge > 0 && (
                  <span className="px-1.5 py-0.2 text-[9px] bg-red-600 text-white font-bold rounded">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* System Status Indicators */}
        <div className="flex items-center space-x-3 text-xs">
          <div className="hidden sm:flex items-center space-x-1.5 text-[11px] text-neutral-400 border border-neutral-800 px-2 py-1 rounded bg-neutral-950">
            <span className={`w-1.5 h-1.5 rounded-full ${health?.status === 'healthy' ? 'bg-emerald-500 animate-pulse' : 'bg-red-500'}`}></span>
            <span className="text-neutral-300 font-medium">{health?.model_name || 'YOLOv8s-Weld'}</span>
            <span className="text-neutral-500">[{health?.device || 'CPU'}]</span>
          </div>

          <button
            onClick={onReloadModel}
            title="Reload Model Weights"
            className="border border-neutral-700 hover:border-neutral-500 text-neutral-300 hover:text-white px-2 py-1 text-[11px] transition-colors rounded cursor-pointer"
          >
            ↻ Weights
          </button>
        </div>
      </div>
    </header>
  );
}
