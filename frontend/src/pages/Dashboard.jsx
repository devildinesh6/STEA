// frontend/src/pages/Dashboard.jsx
// ============================================================
// Dashboard — Main tickets page
// Professional table layout with detail panel
// ============================================================

import { useState, useEffect } from 'react';
import { getTickets, startPolling, stopPolling, getPollingStatus } from '../api/client';

function Dashboard() {
  const [tickets,       setTickets]       = useState([]);
  const [loading,       setLoading]       = useState(true);
  const [filter,        setFilter]        = useState('all');
  const [selectedTicket,setSelectedTicket]= useState(null);
  const [lastSync,      setLastSync]      = useState(null);
  const [polling,       setPolling]       = useState(null);
  const [pollingLoading,setPollingLoading]= useState(false);

  useEffect(() => {
    fetchTickets();
    fetchPolling();
    const t1 = setInterval(fetchTickets, 60000);
    const t2 = setInterval(fetchPolling, 30000);
    return () => { clearInterval(t1); clearInterval(t2); };
  }, []);

  const fetchTickets = async () => {
    try {
      const res = await getTickets(50);
      setTickets(res.data);
      setLastSync(new Date());
    } catch (err) {
      console.error('Fetch failed:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchPolling = async () => {
    try {
      const res = await getPollingStatus();
      setPolling(res.data);
    } catch (err) {
      console.error('Polling status failed:', err);
    }
  };

  const handleStartPolling = async () => {
    setPollingLoading(true);
    try {
      await startPolling();
      await fetchPolling();
    } catch (err) { console.error(err); }
    setPollingLoading(false);
  };

  const handleStopPolling = async () => {
    setPollingLoading(true);
    try {
      await stopPolling();
      await fetchPolling();
    } catch (err) { console.error(err); }
    setPollingLoading(false);
  };

  // ── Filter tickets ──
  const filters = [
    { key: 'all',                label: 'All Tickets' },
    { key: 'enriched',           label: '✅ Enriched'  },
    { key: 'awaiting_user_input',label: '🔵 Awaiting'  },
    { key: 'new',                label: '🆕 New'        },
  ];

  const filteredTickets = tickets.filter(t => {
    if (filter === 'all')      return true;
    if (filter === 'enriched') return t.is_enriched;
    return t.status === filter;
  });

  // ── Priority label ──
  const priorityLabel = (p) => {
    const map = {
      '1': ['pill-red',    'Critical'],
      '2': ['pill-red',    'High'],
      '3': ['pill-yellow', 'Moderate'],
      '4': ['pill-green',  'Low'],
      '5': ['pill-gray',   'Planning'],
    };
    const [cls, label] = map[String(p)] || ['pill-gray', `P${p}`];
    return <span className={`pill ${cls}`}>{label}</span>;
  };

  // ── Status label ──
  const statusLabel = (status) => {
    const map = {
      'new'                : ['pill-gray',   'New'],
      'enriched'           : ['pill-green',  'Enriched'],
      'awaiting_user_input': ['pill-blue',   'Awaiting User'],
      'in_progress'        : ['pill-yellow', 'In Progress'],
      'resolved'           : ['pill-cyan',   'Resolved'],
      'closed'             : ['pill-gray',   'Closed'],
    };
    const [cls, label] = map[status] || ['pill-gray', status];
    return <span className={`pill ${cls}`}>{label}</span>;
  };

  // ── Format time ──
  const formatTime = (iso) => {
    if (!iso) return '—';
    return new Date(iso).toLocaleString();
  };

  return (
    <div className="dashboard">

      {/* ── Toolbar ── */}
      <div className="dashboard-toolbar">
        <div className="toolbar-left">
          <h2 className="page-title" style={{ marginBottom: 0, borderBottom: 'none' }}>
            🎫 Ticket Management
          </h2>
          <div className="filter-tabs">
            {filters.map(f => (
              <button
                key       = {f.key}
                className = {`filter-tab ${filter === f.key ? 'active' : ''}`}
                onClick   = {() => setFilter(f.key)}
              >
                {f.label}
                <span className="filter-count">
                  {f.key === 'all' ? tickets.length
                    : f.key === 'enriched'
                      ? tickets.filter(t => t.is_enriched).length
                      : tickets.filter(t => t.status === f.key).length
                  }
                </span>
              </button>
            ))}
          </div>
        </div>

        <div className="toolbar-right">
          {lastSync && (
            <span className="last-sync">
              Synced: {lastSync.toLocaleTimeString()}
            </span>
          )}
          <button className="btn btn-outline" onClick={fetchTickets}>
            🔄 Refresh
          </button>
          {polling?.is_running ? (
            <button
              className = "btn btn-danger"
              onClick   = {handleStopPolling}
              disabled  = {pollingLoading}
            >
              ⏹ Stop Polling
            </button>
          ) : (
            <button
              className = "btn btn-primary"
              onClick   = {handleStartPolling}
              disabled  = {pollingLoading}
            >
              ▶ Start Polling
            </button>
          )}
        </div>
      </div>

      {/* ── Main Layout ── */}
      <div className={`dashboard-layout ${selectedTicket ? 'with-panel' : ''}`}>

        {/* ── Ticket Table ── */}
        <div className="card">
          {loading ? (
            <div className="loading">
              <div className="loading-spinner" />
              <p>Loading tickets...</p>
            </div>
          ) : filteredTickets.length === 0 ? (
            <div className="empty-state">
              <p style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>📭</p>
              <h3>No tickets found</h3>
              <p>
                {filter === 'all'
                  ? 'Create a ticket in ServiceNow to get started!'
                  : 'No tickets match this filter.'}
              </p>
            </div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Ticket #</th>
                  <th>Title</th>
                  <th>Category</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th>Missing Fields</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {filteredTickets.map(ticket => (
                  <tr
                    key       = {ticket.id}
                    onClick   = {() => setSelectedTicket(ticket)}
                    className = {selectedTicket?.id === ticket.id ? 'selected-row' : ''}
                  >
                    <td>
                      <span className="ticket-number-cell">
                        {ticket.snow_number || ticket.id?.slice(0, 8)}
                      </span>
                    </td>
                    <td>
                      <span className="ticket-title-cell">
                        {ticket.title}
                      </span>
                    </td>
                    <td>{ticket.category || '—'}</td>
                    <td>{priorityLabel(ticket.priority)}</td>
                    <td>{statusLabel(ticket.status)}</td>
                    <td>
                      {ticket.enrichment_result?.missing_fields?.length
                        ? <span className="pill pill-blue">
                            {ticket.enrichment_result.missing_fields.length} fields
                          </span>
                        : <span className="pill pill-gray">—</span>
                      }
                    </td>
                    <td className="time-cell">
                      {formatTime(ticket.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        {/* ── Detail Panel ── */}
        {selectedTicket && (
          <div className="detail-panel">

            {/* Panel Header */}
            <div className="panel-header">
              <div>
                <div className="panel-ticket-number">
                  {selectedTicket.snow_number || 'Ticket Detail'}
                </div>
                <div className="panel-ticket-title">
                  {selectedTicket.title}
                </div>
              </div>
              <button
                className="btn btn-outline"
                onClick={() => setSelectedTicket(null)}
              >
                ✕
              </button>
            </div>

            <div className="panel-divider" />

            {/* Ticket Info */}
            <div className="panel-section">
              <div className="panel-section-title">Ticket Info</div>
              <div className="info-grid">
                <div className="info-item">
                  <span className="info-label">Status</span>
                  <span>{statusLabel(selectedTicket.status)}</span>
                </div>
                <div className="info-item">
                  <span className="info-label">Priority</span>
                  <span>{priorityLabel(selectedTicket.priority)}</span>
                </div>
                <div className="info-item">
                  <span className="info-label">Category</span>
                  <span className="info-value">
                    {selectedTicket.category || '—'}
                  </span>
                </div>
                <div className="info-item">
                  <span className="info-label">Enriched</span>
                  <span className="info-value">
                    {selectedTicket.is_enriched ? '✅ Yes' : '⏳ No'}
                  </span>
                </div>
              </div>
              {selectedTicket.description && (
                <div className="info-item" style={{ marginTop: '0.75rem' }}>
                  <span className="info-label">Description</span>
                  <span className="info-value desc-value">
                    {selectedTicket.description}
                  </span>
                </div>
              )}
            </div>

            {/* Enrichment Result */}
            {selectedTicket.enrichment_result && (
              <>
                <div className="panel-divider" />
                <div className="panel-section">
                  <div className="panel-section-title">
                    🤖 AI Enrichment Result
                  </div>

                  <div className="info-grid">
                    <div className="info-item">
                      <span className="info-label">Confidence</span>
                      <span className="info-value">
                        {Math.round(
                          selectedTicket.enrichment_result.confidence_score * 100
                        )}%
                      </span>
                    </div>
                    <div className="info-item">
                      <span className="info-label">Suggested Priority</span>
                      <span className="info-value">
                        P{selectedTicket.enrichment_result.suggested_priority}
                      </span>
                    </div>
                  </div>

                  {/* Missing Fields */}
                  {selectedTicket.enrichment_result.missing_fields?.length > 0 && (
                    <div className="missing-fields">
                      <div className="missing-fields-title">
                        📋 Missing Information ({selectedTicket.enrichment_result.missing_fields.length})
                      </div>
                      {selectedTicket.enrichment_result.missing_fields.map((field, i) => (
                        <div key={i} className="missing-field-item">
                          <div className="missing-field-name">
                            {i + 1}. {field.field?.replace(/_/g, ' ').toUpperCase()}
                            {field.required && (
                              <span className="pill pill-red" style={{ marginLeft: '0.5rem', fontSize: '0.65rem' }}>
                                Required
                              </span>
                            )}
                          </div>
                          <div className="missing-field-desc">
                            {field.description}
                          </div>
                          {field.example && (
                            <div className="missing-field-example">
                              e.g. {field.example}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Checklist Message */}
                  {selectedTicket.enrichment_result.checklist_message && (
                    <div className="checklist-box">
                      <div className="missing-fields-title">
                        💬 Posted to ServiceNow
                      </div>
                      <pre className="checklist-text">
                        {selectedTicket.enrichment_result.checklist_message}
                      </pre>
                    </div>
                  )}
                </div>
              </>
            )}
          </div>
        )}
      </div>

      {/* ── CSS ── */}
      <style>{`
        .dashboard-toolbar {
          display        : flex;
          align-items    : center;
          justify-content: space-between;
          margin-bottom  : 1rem;
          gap            : 1rem;
          flex-wrap      : wrap;
        }
        .toolbar-left {
          display        : flex;
          align-items    : center;
          gap            : 1.5rem;
          flex-wrap      : wrap;
        }
        .toolbar-right {
          display        : flex;
          align-items    : center;
          gap            : 0.75rem;
        }
        .last-sync {
          font-size      : 0.75rem;
          color          : var(--gray);
        }
        .filter-tabs {
          display        : flex;
          gap            : 0.4rem;
        }
        .filter-tab {
          padding        : 0.35rem 0.85rem;
          border-radius  : 4px;
          border         : 1.5px solid var(--gray-light);
          background     : var(--white);
          color          : var(--gray);
          font-size      : 0.78rem;
          cursor         : pointer;
          transition     : all 0.2s;
          font-family    : var(--font-main);
          display        : flex;
          align-items    : center;
          gap            : 0.4rem;
        }
        .filter-tab:hover {
          border-color   : var(--light-blue);
          color          : var(--light-blue);
        }
        .filter-tab.active {
          background     : var(--navy);
          border-color   : var(--navy);
          color          : var(--white);
          font-weight    : 600;
        }
        .filter-count {
          background     : rgba(255,255,255,0.2);
          padding        : 0.1rem 0.4rem;
          border-radius  : 999px;
          font-size      : 0.7rem;
        }
        .filter-tab:not(.active) .filter-count {
          background     : var(--gray-light);
          color          : var(--gray);
        }
        .dashboard-layout {
          display        : block;
        }
        .dashboard-layout.with-panel {
          display        : grid;
          grid-template-columns: 1fr 380px;
          gap            : 1.25rem;
          align-items    : start;
        }
        .ticket-number-cell {
          font-family    : var(--font-mono);
          font-size      : 0.78rem;
          font-weight    : 600;
          color          : var(--light-blue);
        }
        .ticket-title-cell {
          font-weight    : 500;
          color          : var(--dark);
        }
        .time-cell {
          font-size      : 0.75rem;
          color          : var(--gray);
          white-space    : nowrap;
        }
        .selected-row td {
          background     : #EBF5FB !important;
          border-left    : 3px solid var(--light-blue);
        }
        .detail-panel {
          background     : var(--white);
          border-radius  : 8px;
          box-shadow     : var(--card-shadow);
          position       : sticky;
          top            : 120px;
          max-height     : calc(100vh - 140px);
          overflow-y     : auto;
        }
        .panel-header {
          display        : flex;
          align-items    : flex-start;
          justify-content: space-between;
          padding        : 1rem 1.25rem;
          background     : var(--navy);
          border-radius  : 8px 8px 0 0;
        }
        .panel-ticket-number {
          font-family    : var(--font-mono);
          font-size      : 0.78rem;
          color          : var(--light-blue);
          font-weight    : 600;
          margin-bottom  : 0.25rem;
        }
        .panel-ticket-title {
          font-size      : 0.9rem;
          font-weight    : 600;
          color          : var(--white);
          line-height    : 1.3;
        }
        .panel-divider {
          height         : 1px;
          background     : var(--gray-light);
        }
        .panel-section {
          padding        : 1rem 1.25rem;
        }
        .panel-section-title {
          font-size      : 0.78rem;
          font-weight    : 700;
          color          : var(--navy);
          text-transform : uppercase;
          letter-spacing : 0.5px;
          margin-bottom  : 0.75rem;
        }
        .info-grid {
          display        : grid;
          grid-template-columns: 1fr 1fr;
          gap            : 0.6rem;
        }
        .info-item {
          display        : flex;
          flex-direction : column;
          gap            : 0.2rem;
        }
        .info-label {
          font-size      : 0.7rem;
          color          : var(--gray);
          text-transform : uppercase;
          letter-spacing : 0.5px;
          font-weight    : 500;
        }
        .info-value {
          font-size      : 0.82rem;
          font-weight    : 600;
          color          : var(--dark);
        }
        .desc-value {
          font-weight    : 400;
          line-height    : 1.5;
        }
        .missing-fields {
          margin-top     : 0.75rem;
        }
        .missing-fields-title {
          font-size      : 0.75rem;
          font-weight    : 700;
          color          : var(--navy);
          margin-bottom  : 0.5rem;
          text-transform : uppercase;
          letter-spacing : 0.5px;
        }
        .missing-field-item {
          background     : #F8FAFC;
          border-left    : 3px solid var(--light-blue);
          border-radius  : 0 4px 4px 0;
          padding        : 0.6rem 0.75rem;
          margin-bottom  : 0.4rem;
        }
        .missing-field-name {
          font-size      : 0.75rem;
          font-weight    : 700;
          color          : var(--navy);
          margin-bottom  : 0.2rem;
        }
        .missing-field-desc {
          font-size      : 0.72rem;
          color          : var(--gray);
        }
        .missing-field-example {
          font-size      : 0.7rem;
          color          : var(--light-blue);
          font-style     : italic;
          margin-top     : 0.2rem;
        }
        .checklist-box {
          margin-top     : 0.75rem;
        }
        .checklist-text {
          background     : #F8FAFC;
          border-left    : 3px solid var(--navy);
          border-radius  : 0 4px 4px 0;
          padding        : 0.75rem;
          font-size      : 0.72rem;
          white-space    : pre-wrap;
          word-break     : break-word;
          color          : var(--dark);
          font-family    : var(--font-mono);
          line-height    : 1.6;
          margin-top     : 0.5rem;
        }
      `}</style>
    </div>
  );
}

export default Dashboard;