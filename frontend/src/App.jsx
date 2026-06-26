// frontend/src/App.jsx
import { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import Stats     from './pages/Stats';
import { getHealth, getPollingStatus, startPolling, stopPolling } from './api/client';
import ParticleCanvas from './components/ParticleCanvas';

function App() {
  const [health,  setHealth]  = useState(null);
  const [polling, setPolling] = useState(null);
  const [pollingLoading, setPollingLoading] = useState(false);

  // ── Fetch header stats every 30 seconds ──
  useEffect(() => {
    fetchHeaderStats();
    const interval = setInterval(fetchHeaderStats, 30000);
    return () => clearInterval(interval);
  }, []);

  const fetchHeaderStats = async () => {
    try {
      const [h, p] = await Promise.all([
        getHealth(),
        getPollingStatus()
      ]);
      setHealth(h.data);
      setPolling(p.data);
    } catch (err) {
      console.error('Header stats failed:', err);
    }
  };

  const togglePolling = async () => {
    setPollingLoading(true);
    try {
      if (polling?.is_running) {
        await stopPolling();
      } else {
        await startPolling();
      }
      await fetchHeaderStats();
    } catch (err) {
      console.error('Failed to toggle polling:', err);
    } finally {
      setPollingLoading(false);
    }
  };

  return (
    <BrowserRouter>
      <div className="flex flex-col min-h-screen font-sans relative bg-slate-50/20 text-slate-800">
        {/* Animated Particle Background */}
        <ParticleCanvas />

        {/* ── Top Header / Navbar ── */}
        <header className="sticky top-0 z-50 backdrop-blur-md bg-white/75 border-b border-slate-200/50 shadow-sm transition-all duration-300">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
            
            {/* Brand Logo & Title */}
            <div className="flex items-center gap-3">
              {/* Stylized Google Antigravity Rainbow 'A' Logo */}
              <svg width="30" height="30" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg" className="transform hover:scale-110 transition-transform duration-200">
                <defs>
                  <linearGradient id="antigravity-grad" x1="0%" y1="100%" x2="100%" y2="0%">
                    <stop offset="0%" stopColor="#34a853" />
                    <stop offset="30%" stopColor="#4285f4" />
                    <stop offset="60%" stopColor="#a069ff" />
                    <stop offset="85%" stopColor="#ea4335" />
                    <stop offset="100%" stopColor="#fbbc05" />
                  </linearGradient>
                </defs>
                <path 
                  d="M16 4C14.5 4 6 21 6 25C6 27.5 8 28.5 10 28.5C12.5 28.5 14.5 25.5 16 23C17.5 25.5 19.5 28.5 22 28.5C24 28.5 26 27.5 26 25C26 21 17.5 4 16 4Z" 
                  fill="url(#antigravity-grad)"
                />
                <path 
                  d="M12.5 20C14 17.5 18 17.5 19.5 20" 
                  stroke="#ffffff" 
                  strokeWidth="2.5" 
                  strokeLinecap="round" 
                  opacity="0.9"
                />
              </svg>
              
              <div className="flex flex-col">
                <div className="font-outfit font-semibold text-[15px] sm:text-base tracking-tight text-slate-900 flex items-center gap-1.5">
                  Smart Ticket <span className="font-light text-slate-500">Enrichment</span>
                  <span className="bg-google-blue/10 text-google-blue text-[9px] font-bold px-1.5 py-0.5 rounded-full uppercase tracking-wide">
                    STEA
                  </span>
                </div>
                <span className="text-[9px] text-slate-400 font-medium tracking-wider uppercase -mt-0.5 hidden sm:inline">
                  AI Powered Ticket Enrichment
                </span>
              </div>
            </div>

            {/* Navigation Tabs */}
            <nav className="flex items-center gap-1">
              <NavLink
                to="/"
                end
                className={({ isActive }) =>
                  `px-3 py-1.5 sm:px-4 sm:py-2 text-xs sm:text-sm font-medium rounded-full transition-all duration-200 ${
                    isActive
                      ? 'text-google-blue bg-google-blue/8 font-semibold shadow-sm'
                      : 'text-slate-500 hover:text-slate-900 hover:bg-slate-100/60'
                  }`
                }
              >
                🎫 Tickets
              </NavLink>
              <NavLink
                to="/stats"
                className={({ isActive }) =>
                  `px-3 py-1.5 sm:px-4 sm:py-2 text-xs sm:text-sm font-medium rounded-full transition-all duration-200 ${
                    isActive
                      ? 'text-google-blue bg-google-blue/8 font-semibold shadow-sm'
                      : 'text-slate-500 hover:text-slate-900 hover:bg-slate-100/60'
                  }`
                }
              >
                📊 Statistics
              </NavLink>
            </nav>

            {/* Live Metrics & Polling Trigger */}
            <div className="flex items-center">
              {/* Header metrics */}
              <div className="hidden lg:flex items-center gap-4 text-right mr-4 border-r border-slate-200/60 pr-4">
                <div className="flex flex-col">
                  <span className="text-[9px] uppercase tracking-wider text-slate-400 font-semibold">KB Docs</span>
                  <span className="text-xs font-semibold text-slate-700 font-mono">{health?.rag_index_size ?? '0'}</span>
                </div>
                <div className="w-[1px] h-5 bg-slate-200/60" />
                <div className="flex flex-col">
                  <span className="text-[9px] uppercase tracking-wider text-slate-400 font-semibold">Enriched</span>
                  <span className="text-xs font-semibold text-slate-700 font-mono">{polling?.total_processed ?? '0'}</span>
                </div>
                <div className="w-[1px] h-5 bg-slate-200/60" />
                <div className="flex flex-col">
                  <span className="text-[9px] uppercase tracking-wider text-slate-400 font-semibold">Interval</span>
                  <span className="text-xs font-semibold text-slate-700 font-mono">{polling?.poll_interval_sec ? `${polling.poll_interval_sec}s` : '—'}</span>
                </div>
              </div>

              {/* Polling Toggle Pill (styled like Google Antigravity black pill button) */}
              <button
                onClick={togglePolling}
                disabled={pollingLoading}
                className={`relative px-4 py-2 rounded-full text-xs font-medium tracking-wide shadow-md transition-all duration-300 flex items-center gap-2 overflow-hidden hover:scale-105 active:scale-95 disabled:opacity-50 cursor-pointer ${
                  polling?.is_running
                    ? 'bg-emerald-600 text-white hover:bg-emerald-700 shadow-emerald-600/20'
                    : 'bg-slate-900 text-white hover:bg-slate-800 shadow-slate-900/20'
                }`}
              >
                <span className="relative flex h-2 w-2">
                  {polling?.is_running && (
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-300 opacity-75"></span>
                  )}
                  <span className={`relative inline-flex rounded-full h-2 w-2 ${polling?.is_running ? 'bg-emerald-400' : 'bg-rose-400'}`}></span>
                </span>
                <span>{polling?.is_running ? 'LIVE POLLING' : 'START POLL'}</span>
              </button>
            </div>

          </div>
        </header>

        {/* ── Page Content ── */}
        <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8 z-10">
          <Routes>
            <Route path="/"      element={<Dashboard />} />
            <Route path="/stats" element={<Stats />}     />
          </Routes>
        </main>

        {/* ── Footer ── */}
        <footer className="w-full bg-white/50 backdrop-blur-sm border-t border-slate-200/40 py-6 z-10">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-400">
            <div className="flex items-center gap-1.5">
              Developed by <span className="font-semibold text-slate-600">SURA DINESH VENKATA SAI KARTHIK</span>
            </div>
            <div className="flex items-center gap-4 font-medium">
              <a href="#" className="hover:text-slate-600 transition-colors">Docs</a>
              <span className="text-slate-200">•</span>
              <a href="#" className="hover:text-slate-600 transition-colors">Support</a>
              <span className="text-slate-200">•</span>
              <a href="#" className="hover:text-slate-600 transition-colors">HCLTech</a>
            </div>
          </div>
        </footer>

      </div>
    </BrowserRouter>
  );
}

export default App;