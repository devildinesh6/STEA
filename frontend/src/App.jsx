// frontend/src/App.jsx
// ============================================================
// App — Layout + Routing
// ============================================================

import { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import Stats     from './pages/Stats';
import { getHealth, getPollingStatus } from './api/client';
import './App.css';

function App() {
  const [health,  setHealth]  = useState(null);
  const [polling, setPolling] = useState(null);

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

  return (
    <BrowserRouter>
      <div className="app">

        {/* ── Header ── */}
        <header className="header">
          <div className="header-top">

            {/* ── Brand ── */}
            <div className="header-brand">
              <span className="header-brand-icon">🎫</span>
              <div className="header-brand-text">
                <span className="header-brand-title">
                  Smart Ticket Enrichment Agent Dashboard
                </span>
                <span className="header-brand-sub">STEA — AI Powered ITSM</span>
              </div>
            </div>

            {/* ── Live Stats ── */}
            <div className="header-status">

              <div className="header-stat">
                <span className="header-stat-value">
                  {polling?.is_running
                    ? <span style={{ color: '#00C853' }}>● LIVE</span>
                    : <span style={{ color: '#F44336' }}>● OFF</span>
                  }
                </span>
                <span className="header-stat-label">Polling</span>
              </div>

              <div className="header-stat-divider" />

              <div className="header-stat">
                <span className="header-stat-value">
                  {health?.rag_index_size ?? '—'}
                </span>
                <span className="header-stat-label">KB Docs</span>
              </div>

              <div className="header-stat-divider" />

              <div className="header-stat">
                <span className="header-stat-value">
                  {polling?.total_processed ?? '—'}
                </span>
                <span className="header-stat-label">Enriched</span>
              </div>

              <div className="header-stat-divider" />

              <div className="header-stat">
                <span className="header-stat-value">
                  {polling?.poll_interval_sec
                    ? `${polling.poll_interval_sec}s`
                    : '—'
                  }
                </span>
                <span className="header-stat-label">Interval</span>
              </div>

              <div className="header-stat-divider" />

              <div className="header-stat">
                <span className="header-stat-value">
                  {health
                    ? (health.status === 'healthy'
                        ? <span style={{ color: '#00C853' }}>✓</span>
                        : <span style={{ color: '#FFB300' }}>⚠</span>)
                    : '—'
                  }
                </span>
                <span className="header-stat-label">Health</span>
              </div>

            </div>
          </div>

          {/* ── Nav Tabs ── */}
          <nav className="header-nav">
            <NavLink
              to="/"
              end
              className={({ isActive }) =>
                isActive ? 'nav-tab active' : 'nav-tab'
              }
            >
              🎫 Tickets
            </NavLink>
            <NavLink
              to="/stats"
              className={({ isActive }) =>
                isActive ? 'nav-tab active' : 'nav-tab'
              }
            >
              📊 Statistics
            </NavLink>
          </nav>
        </header>

        {/* ── Page Content ── */}
        <main className="main-content">
          <Routes>
            <Route path="/"      element={<Dashboard />} />
            <Route path="/stats" element={<Stats />}     />
          </Routes>
        </main>

        {/* ── Footer ── */}
        <footer className="footer">
          <div className="footer-left">
            Developed by{' '}
            <span>SURA DINESH VENKATA SAI KARTHIK</span>
          </div>
          <div className="footer-right">HCLTech</div>
        </footer>

      </div>
    </BrowserRouter>
  );
}

export default App;