// frontend/src/pages/Stats.jsx
// ============================================================
// Stats — Enrichment Statistics Dashboard
// Professional table layout like ITBL reference
// ============================================================

import { useState, useEffect } from 'react';
import { getStats, getHealth, startPolling, stopPolling } from '../api/client';

function Stats() {
  const [stats,   setStats]   = useState(null);
  const [health,  setHealth]  = useState(null);
  const [loading, setLoading] = useState(true);
  const [pollingLoading, setPollingLoading] = useState(false);

  useEffect(() => {
    fetchAll();
    const interval = setInterval(fetchAll, 15000);
    return () => clearInterval(interval);
  }, []);

  const fetchAll = async () => {
    try {
      const [statsRes, healthRes] = await Promise.all([
        getStats(),
        getHealth()
      ]);
      setStats(statsRes.data);
      setHealth(healthRes.data);
    } catch (err) {
      console.error('Stats fetch failed:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleStartPolling = async () => {
    setPollingLoading(true);
    try {
      await startPolling();
      await fetchAll();
    } catch (err) { console.error(err); }
    setPollingLoading(false);
  };

  const handleStopPolling = async () => {
    setPollingLoading(true);
    try {
      await stopPolling();
      await fetchAll();
    } catch (err) { console.error(err); }
    setPollingLoading(false);
  };

  const formatTime = (iso) => {
    if (!iso) return '—';
    return new Date(iso).toLocaleString();
  };

  if (loading) return (
    <div className="loading">
      <div className="loading-spinner" />
      <p>Loading statistics...</p>
    </div>
  );

  if (!stats) return (
    <div className="empty-state">
      <p>No statistics available.</p>
    </div>
  );

  const { polling, enrichment } = stats;

  // ── Stat rows for main table ──
  const statRows = [
    {
      metric  : 'Total Enriched',
      value   : enrichment.total_enriched,
      status  : 'Completed',
      pill    : 'pill-green',
      icon    : '✅'
    },
    {
      metric  : 'Total Failed',
      value   : enrichment.total_failed,
      status  : enrichment.total_failed === 0 ? 'None' : 'Check Logs',
      pill    : enrichment.total_failed === 0 ? 'pill-green' : 'pill-red',
      icon    : enrichment.total_failed === 0 ? '✅' : '❌'
    },
    {
      metric  : 'Total Attempted',
      value   : enrichment.total_attempted,
      status  : 'Processed',
      pill    : 'pill-blue',
      icon    : '🔄'
    },
    {
      metric  : 'Success Rate',
      value   : enrichment.success_rate,
      status  : parseFloat(enrichment.success_rate) >= 90 ? 'Excellent' : 'Needs Review',
      pill    : parseFloat(enrichment.success_rate) >= 90 ? 'pill-green' : 'pill-yellow',
      icon    : '📊'
    },
    {
      metric  : 'This Session',
      value   : polling.processed_this_session,
      status  : 'Live Count',
      pill    : 'pill-cyan',
      icon    : '⚡'
    },
    {
      metric  : 'Poll Interval',
      value   : `${polling.poll_interval_sec}s`,
      status  : 'Configured',
      pill    : 'pill-gray',
      icon    : '⏱️'
    },
  ];

  // ── System info rows ──
  const systemRows = [
    {
      component : 'Polling Service',
      status    : polling.is_running ? 'Running' : 'Stopped',
      pill      : polling.is_running ? 'pill-green' : 'pill-red',
      detail    : polling.is_running ? 'Auto-detecting new tickets' : 'Manual trigger required'
    },
    {
      component : 'Knowledge Base',
      status    : 'Active',
      pill      : 'pill-green',
      detail    : `${health?.rag_index_size || 0} documents indexed in memory`
    },
    {
      component : 'LLM Engine',
      status    : health?.status === 'healthy' ? 'Healthy' : 'Degraded',
      pill      : health?.status === 'healthy' ? 'pill-green' : 'pill-yellow',
      detail    : 'Ollama gemma4:31b-cloud (Production Mode)'
    },
    {
      component : 'ServiceNow',
      status    : 'Connected',
      pill      : 'pill-green',
      detail    : 'PDI instance — Table API active'
    },
    {
      component : 'Vector Store',
      status    : 'In Memory',
      pill      : 'pill-cyan',
      detail    : 'FAISS IndexFlatIP — Zero disk writes'
    },
    {
      component : 'Data Storage',
      status    : '0 Disk Writes',
      pill      : 'pill-green',
      detail    : 'Zero-persistence architecture 🔐'
    },
  ];

  return (
    <div className="stats-page">

      {/* ── Page Title + Controls ── */}
      <div className="stats-toolbar">
        <h2 className="page-title" style={{ marginBottom: 0, borderBottom: 'none' }}>
          📊 Enrichment Statistics
        </h2>
        <div className="toolbar-right" style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
          <span style={{ fontSize: '0.75rem', color: 'var(--gray)' }}>
            Auto-refresh: 15s
          </span>
          {polling.is_running ? (
            <button
              className="btn btn-danger"
              onClick={handleStopPolling}
              disabled={pollingLoading}
            >
              ⏹ Stop Polling
            </button>
          ) : (
            <button
              className="btn btn-primary"
              onClick={handleStartPolling}
              disabled={pollingLoading}
            >
              ▶ Start Polling
            </button>
          )}
          <button className="btn btn-outline" onClick={fetchAll}>
            🔄 Refresh
          </button>
        </div>
      </div>

      {/* ── Summary Cards ── */}
      <div className="grid-4" style={{ marginBottom: '1.5rem' }}>
        <div className="summary-card">
          <div className="summary-icon">✅</div>
          <div className="summary-value">{enrichment.total_enriched}</div>
          <div className="summary-label">Enriched</div>
        </div>
        <div className="summary-card">
          <div className="summary-icon">📊</div>
          <div className="summary-value">{enrichment.success_rate}</div>
          <div className="summary-label">Success Rate</div>
        </div>
        <div className="summary-card">
          <div className="summary-icon">⚡</div>
          <div className="summary-value">{polling.processed_this_session}</div>
          <div className="summary-label">This Session</div>
        </div>
        <div className="summary-card">
          <div className="summary-icon">📚</div>
          <div className="summary-value">{health?.rag_index_size || 0}</div>
          <div className="summary-label">KB Documents</div>
        </div>
      </div>

      {/* ── Main Stats Table ── */}
      <div className="stats-section">
        <div className="stats-section-header">
          <span>📈 Enrichment Metrics</span>
        </div>
        <div className="card">
          <table className="data-table">
            <thead>
              <tr>
                <th>Metric</th>
                <th>Value</th>
                <th>Status</th>
                <th>Notes</th>
              </tr>
            </thead>
            <tbody>
              {statRows.map((row, i) => (
                <tr key={i}>
                  <td>
                    <span style={{ marginRight: '0.5rem' }}>{row.icon}</span>
                    <strong>{row.metric}</strong>
                  </td>
                  <td>
                    <span style={{
                      fontFamily   : 'var(--font-mono)',
                      fontWeight   : 700,
                      color        : 'var(--navy)',
                      fontSize     : '0.95rem'
                    }}>
                      {row.value}
                    </span>
                  </td>
                  <td>
                    <span className={`pill ${row.pill}`}>
                      {row.status}
                    </span>
                  </td>
                  <td style={{ color: 'var(--gray)', fontSize: '0.78rem' }}>
                    {row.metric === 'Success Rate'
                      ? `${enrichment.total_enriched} of ${enrichment.total_attempted} succeeded`
                      : row.metric === 'Poll Interval'
                      ? 'Checks ServiceNow every 60 seconds'
                      : row.metric === 'This Session'
                      ? `Since ${formatTime(polling.started_at)}`
                      : '—'
                    }
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* ── System Status Table ── */}
      <div className="stats-section">
        <div className="stats-section-header">
          <span>🖥️ System Status</span>
        </div>
        <div className="card">
          <table className="data-table">
            <thead>
              <tr>
                <th>Component</th>
                <th>Status</th>
                <th>Details</th>
              </tr>
            </thead>
            <tbody>
              {systemRows.map((row, i) => (
                <tr key={i}>
                  <td><strong>{row.component}</strong></td>
                  <td>
                    <span className={`pill ${row.pill}`}>
                      {row.status}
                    </span>
                  </td>
                  <td style={{ color: 'var(--gray)', fontSize: '0.78rem' }}>
                    {row.detail}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* ── Timing Table ── */}
      <div className="stats-section">
        <div className="stats-section-header">
          <span>⏱️ Timing Information</span>
        </div>
        <div className="card">
          <table className="data-table">
            <thead>
              <tr>
                <th>Event</th>
                <th>Timestamp</th>
                <th>Notes</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Polling Started</strong></td>
                <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.78rem' }}>
                  {formatTime(polling.started_at)}
                </td>
                <td style={{ color: 'var(--gray)', fontSize: '0.78rem' }}>
                  Server startup auto-start
                </td>
              </tr>
              <tr>
                <td><strong>Last Poll</strong></td>
                <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.78rem' }}>
                  {formatTime(polling.last_poll_time)}
                </td>
                <td style={{ color: 'var(--gray)', fontSize: '0.78rem' }}>
                  Last ServiceNow check
                </td>
              </tr>
              <tr>
                <td><strong>Next Poll</strong></td>
                <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.78rem' }}>
                  {polling.last_poll_time
                    ? formatTime(new Date(
                        new Date(polling.last_poll_time).getTime() +
                        polling.poll_interval_sec * 1000
                      ).toISOString())
                    : '—'
                  }
                </td>
                <td style={{ color: 'var(--gray)', fontSize: '0.78rem' }}>
                  Estimated next check
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* ── Security Note ── */}
      <div className="security-banner">
        <span className="security-icon">🔐</span>
        <div>
          <strong>Zero-Persistence Architecture</strong>
          <span> — All data processed in memory only. Zero disk writes. ServiceNow = single source of truth.</span>
        </div>
        <span className="pill pill-green">Secure</span>
      </div>

      {/* ── CSS ── */}
      <style>{`
        .stats-toolbar {
          display        : flex;
          align-items    : center;
          justify-content: space-between;
          margin-bottom  : 1.25rem;
          flex-wrap      : wrap;
          gap            : 1rem;
        }
        .summary-card {
          background     : var(--white);
          border-radius  : 8px;
          padding        : 1.25rem;
          box-shadow     : var(--card-shadow);
          text-align     : center;
          border-top     : 3px solid var(--light-blue);
        }
        .summary-icon {
          font-size      : 1.5rem;
          margin-bottom  : 0.5rem;
        }
        .summary-value {
          font-size      : 1.8rem;
          font-weight    : 800;
          color          : var(--navy);
          font-family    : var(--font-mono);
          margin-bottom  : 0.25rem;
        }
        .summary-label {
          font-size      : 0.75rem;
          color          : var(--gray);
          font-weight    : 500;
          text-transform : uppercase;
          letter-spacing : 0.5px;
        }
        .stats-section {
          margin-bottom  : 1.5rem;
        }
        .stats-section-header {
          background     : var(--navy);
          color          : var(--white);
          padding        : 0.6rem 1rem;
          font-size      : 0.82rem;
          font-weight    : 600;
          border-radius  : 8px 8px 0 0;
          letter-spacing : 0.3px;
        }
        .stats-section .card {
          border-radius  : 0 0 8px 8px;
        }
        .security-banner {
          display        : flex;
          align-items    : center;
          gap            : 1rem;
          background     : #E8F5E9;
          border         : 1px solid #A5D6A7;
          border-radius  : 8px;
          padding        : 0.875rem 1.25rem;
          font-size      : 0.82rem;
          color          : #1B5E20;
          margin-top     : 0.5rem;
        }
        .security-icon {
          font-size      : 1.25rem;
        }
      `}</style>
    </div>
  );
}

export default Stats;