// frontend/src/pages/Stats.jsx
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
    <div className="py-24 flex flex-col items-center justify-center text-slate-400">
      <div className="w-8 h-8 border-2 border-slate-200 border-t-google-blue rounded-full animate-spin mb-3" />
      <p className="text-xs font-medium">Retrieving statistics...</p>
    </div>
  );

  if (!stats) return (
    <div className="py-20 flex flex-col items-center justify-center text-center p-6 bg-white/85 rounded-2xl border border-slate-200/50">
      <span className="text-3xl mb-2">📊</span>
      <h3 className="text-sm font-semibold text-slate-800">No statistics available</h3>
      <p className="text-xs text-slate-400 mt-1">Please ensure the backend server is reachable and active.</p>
    </div>
  );

  const { polling, enrichment } = stats;

  // ── Stat rows for main table ──
  const statRows = [
    {
      metric  : 'Total Enriched',
      value   : enrichment.total_enriched,
      status  : 'Completed',
      pill    : 'bg-emerald-50 text-emerald-700 border-emerald-100',
      icon    : '✅'
    },
    {
      metric  : 'Total Failed',
      value   : enrichment.total_failed,
      status  : enrichment.total_failed === 0 ? 'None' : 'Check Logs',
      pill    : enrichment.total_failed === 0 ? 'bg-emerald-50 text-emerald-700 border-emerald-100' : 'bg-rose-50 text-rose-700 border-rose-100',
      icon    : enrichment.total_failed === 0 ? '✅' : '❌'
    },
    {
      metric  : 'Total Attempted',
      value   : enrichment.total_attempted,
      status  : 'Processed',
      pill    : 'bg-blue-50 text-blue-700 border-blue-100',
      icon    : '🔄'
    },
    {
      metric  : 'Success Rate',
      value   : enrichment.success_rate,
      status  : parseFloat(enrichment.success_rate) >= 90 ? 'Excellent' : 'Needs Review',
      pill    : parseFloat(enrichment.success_rate) >= 90 ? 'bg-emerald-50 text-emerald-700 border-emerald-100' : 'bg-amber-50 text-amber-700 border-amber-100',
      icon    : '📊'
    },
    {
      metric  : 'This Session',
      value   : polling.processed_this_session,
      status  : 'Live Count',
      pill    : 'bg-cyan-50 text-cyan-700 border-cyan-100',
      icon    : '⚡'
    },
    {
      metric  : 'Poll Interval',
      value   : `${polling.poll_interval_sec}s`,
      status  : 'Configured',
      pill    : 'bg-slate-100 text-slate-700 border-slate-200/50',
      icon    : '⏱️'
    },
  ];

  // ── System info rows ──
  const systemRows = [
    {
      component : 'Polling Service',
      status    : polling.is_running ? 'Running' : 'Stopped',
      pill      : polling.is_running ? 'bg-emerald-50 text-emerald-700 border-emerald-100' : 'bg-rose-50 text-rose-700 border-rose-100',
      detail    : polling.is_running ? 'Auto-detecting new tickets' : 'Manual trigger required'
    },
    {
      component : 'Knowledge Base',
      status    : 'Active',
      pill      : 'bg-emerald-50 text-emerald-700 border-emerald-100',
      detail    : `${health?.rag_index_size || 0} documents indexed in memory`
    },
    {
      component : 'LLM Engine',
      status    : health?.status === 'healthy' ? 'Healthy' : 'Degraded',
      pill      : health?.status === 'healthy' ? 'bg-emerald-50 text-emerald-700 border-emerald-100' : 'bg-amber-50 text-amber-700 border-amber-100',
      detail    : 'Ollama gemma4:31b-cloud (Production Mode)'
    },
    {
      component : 'ServiceNow',
      status    : 'Connected',
      pill      : 'bg-emerald-50 text-emerald-700 border-emerald-100',
      detail    : 'PDI instance — Table API active'
    },
    {
      component : 'Vector Store',
      status    : 'In Memory',
      pill      : 'bg-cyan-50 text-cyan-700 border-cyan-100',
      detail    : 'FAISS IndexFlatIP — Zero disk writes'
    },
    {
      component : 'Data Storage',
      status    : '0 Disk Writes',
      pill      : 'bg-emerald-50 text-emerald-700 border-emerald-100',
      detail    : 'Zero-persistence architecture 🔐'
    },
  ];

  return (
    <div className="space-y-6">

      {/* ── Page Title + Controls Toolbar ── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white/60 backdrop-blur-md p-4 sm:p-5 rounded-2xl border border-slate-200/50 shadow-sm">
        <h2 className="font-outfit font-bold text-2xl text-slate-800">
          📊 Enrichment Statistics
        </h2>
        <div className="flex items-center gap-3">
          <span className="text-xs text-slate-400 font-semibold tracking-wide">
            Auto-refresh: 15s
          </span>
          
          {polling.is_running ? (
            <button
              onClick={handleStopPolling}
              disabled={pollingLoading}
              className="px-4 py-2 bg-rose-600 text-white rounded-full text-xs font-semibold hover:bg-rose-700 transition-all shadow-md shadow-rose-600/10 cursor-pointer disabled:opacity-50"
            >
              ⏹ Stop Polling
            </button>
          ) : (
            <button
              onClick={handleStartPolling}
              disabled={pollingLoading}
              className="px-4 py-2 bg-slate-900 text-white rounded-full text-xs font-semibold hover:bg-slate-800 transition-all shadow-md shadow-slate-900/10 cursor-pointer disabled:opacity-50"
            >
              ▶ Start Polling
            </button>
          )}

          <button 
            onClick={fetchAll} 
            className="px-3.5 py-1.5 bg-white border border-slate-200/80 rounded-full text-xs font-semibold text-slate-600 hover:text-slate-900 hover:bg-slate-50 transition-all shadow-sm flex items-center gap-1.5 cursor-pointer"
          >
            🔄 Refresh
          </button>
        </div>
      </div>

      {/* ── Summary Card Grid ── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        
        <div className="bg-white/80 backdrop-blur-md rounded-2xl p-5 border border-slate-200/50 shadow-sm border-t-4 border-google-blue">
          <div className="text-xl mb-1">✅</div>
          <div className="text-2xl font-extrabold text-slate-800 font-mono tracking-tight">{enrichment.total_enriched}</div>
          <div className="text-[10px] text-slate-400 font-bold uppercase tracking-wider mt-1">Enriched</div>
        </div>

        <div className="bg-white/80 backdrop-blur-md rounded-2xl p-5 border border-slate-200/50 shadow-sm border-t-4 border-google-green">
          <div className="text-xl mb-1">📊</div>
          <div className="text-2xl font-extrabold text-slate-800 font-mono tracking-tight">{enrichment.success_rate}</div>
          <div className="text-[10px] text-slate-400 font-bold uppercase tracking-wider mt-1">Success Rate</div>
        </div>

        <div className="bg-white/80 backdrop-blur-md rounded-2xl p-5 border border-slate-200/50 shadow-sm border-t-4 border-purple-500">
          <div className="text-xl mb-1">⚡</div>
          <div className="text-2xl font-extrabold text-slate-800 font-mono tracking-tight">{polling.processed_this_session}</div>
          <div className="text-[10px] text-slate-400 font-bold uppercase tracking-wider mt-1">This Session</div>
        </div>

        <div className="bg-white/80 backdrop-blur-md rounded-2xl p-5 border border-slate-200/50 shadow-sm border-t-4 border-google-yellow">
          <div className="text-xl mb-1">📚</div>
          <div className="text-2xl font-extrabold text-slate-800 font-mono tracking-tight">{health?.rag_index_size || 0}</div>
          <div className="text-[10px] text-slate-400 font-bold uppercase tracking-wider mt-1">KB Documents</div>
        </div>

      </div>

      {/* ── Tables & Sections ── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* ── Left Column: Metrics ── */}
        <div className="space-y-6">
          
          {/* Enrichment Metrics Table */}
          <div className="bg-white/80 backdrop-blur-md rounded-2xl border border-slate-200/50 shadow-sm overflow-hidden">
            <div className="bg-slate-50/50 px-5 py-3.5 border-b border-slate-200/50 flex items-center justify-between">
              <span className="text-xs font-bold text-slate-700 tracking-wide uppercase flex items-center gap-1.5">
                📈 Enrichment Metrics
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs sm:text-sm">
                <thead>
                  <tr className="bg-slate-50/20 border-b border-slate-100">
                    <th className="px-5 py-3 text-[10px] font-bold text-slate-400 uppercase tracking-wider">Metric</th>
                    <th className="px-5 py-3 text-[10px] font-bold text-slate-400 uppercase tracking-wider">Value</th>
                    <th className="px-5 py-3 text-[10px] font-bold text-slate-400 uppercase tracking-wider">Status</th>
                    <th className="px-5 py-3 text-[10px] font-bold text-slate-400 uppercase tracking-wider">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {statRows.map((row, i) => (
                    <tr key={i} className="hover:bg-slate-50/30">
                      <td className="px-5 py-3.5 font-medium text-slate-800 flex items-center gap-2">
                        <span>{row.icon}</span>
                        <span>{row.metric}</span>
                      </td>
                      <td className="px-5 py-3.5 font-mono font-bold text-slate-700 text-xs sm:text-sm">
                        {row.value}
                      </td>
                      <td className="px-5 py-3.5">
                        <span className={`inline-flex px-2 py-0.5 rounded text-[10px] font-bold border ${row.pill}`}>
                          {row.status}
                        </span>
                      </td>
                      <td className="px-5 py-3.5 text-slate-400 text-xs">
                        {row.metric === 'Success Rate'
                          ? `${enrichment.total_enriched} of ${enrichment.total_attempted} succeeded`
                          : row.metric === 'Poll Interval'
                          ? 'Checks ServiceNow periodically'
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

          {/* Timing Information Table */}
          <div className="bg-white/80 backdrop-blur-md rounded-2xl border border-slate-200/50 shadow-sm overflow-hidden">
            <div className="bg-slate-50/50 px-5 py-3.5 border-b border-slate-200/50 flex items-center justify-between">
              <span className="text-xs font-bold text-slate-700 tracking-wide uppercase flex items-center gap-1.5">
                ⏱️ Timing Information
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs sm:text-sm">
                <thead>
                  <tr className="bg-slate-50/20 border-b border-slate-100">
                    <th className="px-5 py-3 text-[10px] font-bold text-slate-400 uppercase tracking-wider">Event</th>
                    <th className="px-5 py-3 text-[10px] font-bold text-slate-400 uppercase tracking-wider">Timestamp</th>
                    <th className="px-5 py-3 text-[10px] font-bold text-slate-400 uppercase tracking-wider">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  <tr className="hover:bg-slate-50/30">
                    <td className="px-5 py-3.5 font-medium text-slate-800">Polling Started</td>
                    <td className="px-5 py-3.5 font-mono text-xs text-slate-600">{formatTime(polling.started_at)}</td>
                    <td className="px-5 py-3.5 text-slate-400 text-xs">Server startup auto-start</td>
                  </tr>
                  <tr className="hover:bg-slate-50/30">
                    <td className="px-5 py-3.5 font-medium text-slate-800">Last Poll</td>
                    <td className="px-5 py-3.5 font-mono text-xs text-slate-600">{formatTime(polling.last_poll_time)}</td>
                    <td className="px-5 py-3.5 text-slate-400 text-xs">Last ServiceNow check</td>
                  </tr>
                  <tr className="hover:bg-slate-50/30">
                    <td className="px-5 py-3.5 font-medium text-slate-800">Next Poll</td>
                    <td className="px-5 py-3.5 font-mono text-xs text-slate-600">
                      {polling.last_poll_time
                        ? formatTime(new Date(
                            new Date(polling.last_poll_time).getTime() +
                            polling.poll_interval_sec * 1000
                          ).toISOString())
                        : '—'
                      }
                    </td>
                    <td className="px-5 py-3.5 text-slate-400 text-xs">Estimated next check</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

        </div>

        {/* ── Right Column: System Status ── */}
        <div className="space-y-6">
          
          {/* System Status Table */}
          <div className="bg-white/80 backdrop-blur-md rounded-2xl border border-slate-200/50 shadow-sm overflow-hidden">
            <div className="bg-slate-50/50 px-5 py-3.5 border-b border-slate-200/50 flex items-center justify-between">
              <span className="text-xs font-bold text-slate-700 tracking-wide uppercase flex items-center gap-1.5">
                🖥️ System Component Status
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs sm:text-sm">
                <thead>
                  <tr className="bg-slate-50/20 border-b border-slate-100">
                    <th className="px-5 py-3 text-[10px] font-bold text-slate-400 uppercase tracking-wider">Component</th>
                    <th className="px-5 py-3 text-[10px] font-bold text-slate-400 uppercase tracking-wider">Status</th>
                    <th className="px-5 py-3 text-[10px] font-bold text-slate-400 uppercase tracking-wider">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {systemRows.map((row, i) => (
                    <tr key={i} className="hover:bg-slate-50/30">
                      <td className="px-5 py-3.5 font-medium text-slate-800">{row.component}</td>
                      <td className="px-5 py-3.5">
                        <span className={`inline-flex px-2 py-0.5 rounded text-[10px] font-bold border ${row.pill}`}>
                          {row.status}
                        </span>
                      </td>
                      <td className="px-5 py-3.5 text-slate-500 text-xs">
                        {row.detail}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Security Note Banner */}
          <div className="bg-emerald-50/80 border border-emerald-100 rounded-2xl p-4 text-emerald-800 text-xs sm:text-sm flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 shadow-sm">
            <div className="flex items-start gap-3">
              <span className="text-xl">🔐</span>
              <div>
                <strong className="block text-emerald-900 font-semibold">Zero-Persistence Architecture</strong>
                <span className="text-xs text-emerald-700 leading-normal block mt-0.5">
                  All data is processed in-memory only. Zero local database or disk persistence. ServiceNow acts as the single source of truth.
                </span>
              </div>
            </div>
            <span className="inline-flex px-2 py-0.5 bg-emerald-100 border border-emerald-200 text-emerald-800 text-[10px] font-bold rounded-full uppercase tracking-wide self-end sm:self-auto">
              Secure
            </span>
          </div>

        </div>

      </div>

    </div>
  );
}

export default Stats;