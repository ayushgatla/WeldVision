import React, { useState, useEffect } from 'react';
import Header from './components/Header';
import Dashboard from './pages/Dashboard';
import SeamSimulation from './pages/SeamSimulation';
import InspectionHub from './pages/InspectionHub';
import LiveMonitor from './pages/LiveMonitor';
import History from './pages/History';
import Analytics from './pages/Analytics';
import { 
  getHealth, 
  getAnalyticsSummary, 
  getHistory, 
  deleteHistoryRecord, 
  purgeAllHistory,
  reloadModel
} from './services/api';

export default function App() {
  const [currentTab, setCurrentTab] = useState('dashboard');
  const [health, setHealth] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [records, setRecords] = useState([]);

  const fetchData = async () => {
    try {
      const [hData, aData, rData] = await Promise.all([
        getHealth().catch(() => null),
        getAnalyticsSummary().catch(() => null),
        getHistory({ limit: 50 }).catch(() => ({ records: [] }))
      ]);
      setHealth(hData);
      setAnalytics(aData);
      setRecords(rData?.records || []);
    } catch (err) {
      console.error("Data fetch error:", err);
    }
  };

  useEffect(() => {
    fetchData();
    const timer = setInterval(() => {
      getAnalyticsSummary().then(setAnalytics).catch(() => {});
      getHistory({ limit: 50 }).then((res) => setRecords(res?.records || [])).catch(() => {});
    }, 12000);
    return () => clearInterval(timer);
  }, []);

  const handleDeleteRecord = async (id) => {
    try {
      await deleteHistoryRecord(id);
      setRecords((prev) => prev.filter((r) => r.id !== id));
      getAnalyticsSummary().then(setAnalytics).catch(() => {});
    } catch (err) {
      console.error(err);
    }
  };

  const handleClearAllHistory = async () => {
    try {
      await purgeAllHistory();
      setRecords([]);
      getAnalyticsSummary().then(setAnalytics).catch(() => {});
    } catch (err) {
      console.error(err);
    }
  };

  const handleReloadModel = async () => {
    try {
      const res = await reloadModel();
      getHealth().then(setHealth);
      alert(res.status === 'success' ? `Model reloaded: ${res.model_name}` : 'Using base weights.');
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="min-h-screen bg-black text-white flex flex-col font-mono selection:bg-amber-500 selection:text-black">
      <Header
        currentTab={currentTab}
        setCurrentTab={setCurrentTab}
        health={health}
        activeAlertsCount={analytics?.active_alerts ?? 0}
        onReloadModel={handleReloadModel}
      />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        {currentTab === 'dashboard' && (
          <Dashboard
            analytics={analytics}
            records={records}
            setCurrentTab={setCurrentTab}
            onDeleteRecord={handleDeleteRecord}
            onSelectRecord={() => setCurrentTab('history')}
          />
        )}

        {currentTab === 'simulation' && (
          <SeamSimulation
            onSimulationUpdate={fetchData}
          />
        )}

        {currentTab === 'inspect' && (
          <InspectionHub
            onInspectionComplete={fetchData}
          />
        )}

        {currentTab === 'live' && (
          <LiveMonitor
            onAlertLogged={fetchData}
          />
        )}

        {currentTab === 'history' && (
          <History
            records={records}
            onDeleteRecord={handleDeleteRecord}
            onClearAll={handleClearAllHistory}
            onRefresh={fetchData}
          />
        )}

        {currentTab === 'analytics' && (
          <Analytics />
        )}
      </main>

      <footer className="border-t border-neutral-900 bg-black py-4 px-6 text-center text-neutral-600 text-[10px] uppercase tracking-wider font-mono">
        WeldVision AI — Intelligent Welding Quality Inspection &amp; Profilometry System | ISO 5817 &amp; AWS D1.1 Specification
      </footer>
    </div>
  );
}
