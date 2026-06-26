// frontend/src/pages/Dashboard.jsx
import { useState, useEffect } from 'react';
import { getTickets, getPollingStatus } from '../api/client';

function Dashboard() {
  const [tickets,       setTickets]       = useState([]);
  const [loading,       setLoading]       = useState(true);
  const [filter,        setFilter]        = useState('all');
  const [selectedTicket,setSelectedTicket]= useState(null);
  const [lastSync,      setLastSync]      = useState(null);
  const [polling,       setPolling]       = useState(null);
  const [searchQuery,   setSearchQuery]   = useState('');
  const [isRefreshing,  setIsRefreshing]  = useState(false);

  useEffect(() => {
    fetchTickets();
    fetchPolling();
    const t1 = setInterval(fetchTickets, 60000);
    const t2 = setInterval(fetchPolling, 30000);
    return () => { clearInterval(t1); clearInterval(t2); };
  }, []);

  const fetchTickets = async () => {
    setIsRefreshing(true);
    try {
      const res = await getTickets(50);
      setTickets(res.data);
      setLastSync(new Date());
    } catch (err) {
      console.error('Fetch failed:', err);
    } finally {
      setLoading(false);
      setIsRefreshing(false);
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

  // ── Filter and Search tickets ──
  const filters = [
    { key: 'all',                label: 'All Tickets' },
    { key: 'enriched',           label: '✨ Enriched'  },
    { key: 'awaiting_user_input',label: '⏳ Awaiting Field'  },
    { key: 'new',                label: '🆕 New'        },
  ];

  const filteredTickets = tickets.filter(t => {
    // 1. Apply status/enrichment filter
    let matchesFilter = true;
    if (filter === 'enriched') {
      matchesFilter = t.is_enriched;
    } else if (filter !== 'all') {
      matchesFilter = t.status === filter;
    }

    // 2. Apply search query filter
    let matchesSearch = true;
    if (searchQuery.trim() !== '') {
      const q = searchQuery.toLowerCase();
      const snow = (t.snow_number || '').toLowerCase();
      const title = (t.title || '').toLowerCase();
      const cat = (t.category || '').toLowerCase();
      matchesSearch = snow.includes(q) || title.includes(q) || cat.includes(q);
    }

    return matchesFilter && matchesSearch;
  });

  // ── Priority label ──
  const priorityLabel = (p) => {
    const map = {
      '1': ['bg-rose-50 text-rose-700 border-rose-100', 'Critical'],
      '2': ['bg-orange-50 text-orange-700 border-orange-100', 'High'],
      '3': ['bg-amber-50 text-amber-700 border-amber-100', 'Moderate'],
      '4': ['bg-emerald-50 text-emerald-700 border-emerald-100', 'Low'],
      '5': ['bg-slate-50 text-slate-600 border-slate-100', 'Planning'],
    };
    const [cls, label] = map[String(p)] || ['bg-slate-50 text-slate-600 border-slate-100', `P${p}`];
    return <span className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold border ${cls}`}>{label}</span>;
  };

  // ── Status label ──
  const statusLabel = (status) => {
    const map = {
      'new'                : ['bg-slate-100 text-slate-700 border-slate-200/50', 'New'],
      'enriched'           : ['bg-emerald-50 text-emerald-700 border-emerald-100', 'Enriched'],
      'awaiting_user_input': ['bg-blue-50 text-blue-700 border-blue-100', 'Awaiting User'],
      'in_progress'        : ['bg-amber-50 text-amber-700 border-amber-100', 'In Progress'],
      'resolved'           : ['bg-cyan-50 text-cyan-700 border-cyan-100', 'Resolved'],
      'closed'             : ['bg-slate-100 text-slate-500 border-slate-200/30', 'Closed'],
    };
    const [cls, label] = map[status] || ['bg-slate-100 text-slate-600 border-slate-200/50', status];
    return <span className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold border ${cls}`}>{label}</span>;
  };

  // ── Format time ──
  const formatTime = (iso) => {
    if (!iso) return '—';
    return new Date(iso).toLocaleString();
  };

  // Confidence color matching
  const getConfidenceColor = (score) => {
    if (score >= 0.8) return 'bg-emerald-500';
    if (score >= 0.5) return 'bg-amber-500';
    return 'bg-rose-500';
  };

  const getConfidenceTextClass = (score) => {
    if (score >= 0.8) return 'text-emerald-700';
    if (score >= 0.5) return 'text-amber-700';
    return 'text-rose-700';
  };

  return (
    <div className="space-y-6">
      
      {/* ── Toolbar / Navigation header ── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-white/60 backdrop-blur-md p-4 sm:p-5 rounded-2xl border border-slate-200/50 shadow-sm">
        
        {/* Left: Filter Pills */}
        <div className="flex flex-wrap items-center gap-1.5">
          {filters.map(f => {
            const count = f.key === 'all' ? tickets.length
              : f.key === 'enriched'
                ? tickets.filter(t => t.is_enriched).length
                : tickets.filter(t => t.status === f.key).length;

            const isActive = filter === f.key;
            return (
              <button
                key={f.key}
                onClick={() => setFilter(f.key)}
                className={`px-4 py-2 rounded-full text-xs font-semibold tracking-wide transition-all duration-200 flex items-center gap-2 cursor-pointer border ${
                  isActive
                    ? 'bg-google-blue border-google-blue text-white shadow-sm shadow-google-blue/15'
                    : 'bg-white/80 border-slate-200/60 text-slate-600 hover:text-slate-900 hover:bg-slate-50'
                }`}
              >
                <span>{f.label}</span>
                <span className={`px-1.5 py-0.5 rounded-full text-[10px] font-bold ${
                  isActive
                    ? 'bg-white/20 text-white'
                    : 'bg-slate-100 text-slate-500'
                }`}>
                  {count}
                </span>
              </button>
            );
          })}
        </div>

        {/* Right: Search & Sync */}
        <div className="flex items-center gap-3">
          {/* Search bar */}
          <div className="relative w-full sm:w-60">
            <span className="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none text-slate-400">
              🔍
            </span>
            <input
              type="text"
              placeholder="Search tickets..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full bg-white/80 border border-slate-200/60 rounded-full pl-9 pr-4 py-1.5 text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-1 focus:ring-google-blue/50 focus:border-google-blue transition-all"
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery('')}
                className="absolute inset-y-0 right-0 flex items-center pr-3 text-slate-400 hover:text-slate-600 text-xs"
              >
                ✕
              </button>
            )}
          </div>

          <button 
            onClick={fetchTickets}
            disabled={isRefreshing}
            className="px-3.5 py-1.5 bg-white border border-slate-200/80 rounded-full text-xs font-semibold text-slate-600 hover:text-slate-900 hover:bg-slate-50 active:scale-95 transition-all shadow-sm flex items-center gap-1.5 disabled:opacity-50 cursor-pointer"
          >
            <span className={`inline-block ${isRefreshing ? 'animate-spin' : ''}`}>🔄</span>
            <span>Refresh</span>
          </button>
        </div>

      </div>

      {/* ── Main Layout Split Grid ── */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        
        {/* ── Tickets Table (Col span matches details view state) ── */}
        <div className={`bg-white/80 backdrop-blur-md rounded-2xl border border-slate-200/50 shadow-sm overflow-hidden transition-all duration-300 ${
          selectedTicket ? 'lg:col-span-2' : 'lg:col-span-3'
        }`}>
          
          {loading ? (
            <div className="py-20 flex flex-col items-center justify-center text-slate-400">
              <div className="w-8 h-8 border-2 border-slate-200 border-t-google-blue rounded-full animate-spin mb-3" />
              <p className="text-xs font-medium">Retrieving incidents...</p>
            </div>
          ) : filteredTickets.length === 0 ? (
            <div className="py-20 flex flex-col items-center justify-center text-center p-6">
              <span className="text-4xl mb-3">📭</span>
              <h3 className="text-sm font-semibold text-slate-800 mb-1">No tickets match this filter</h3>
              <p className="text-xs text-slate-400 max-w-xs">
                {searchQuery 
                  ? "Try resetting your search query or choosing a different filter option."
                  : "No tickets detected in this queue. Make sure polling is running."
                }
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs sm:text-sm">
                <thead>
                  <tr className="bg-slate-50/40 border-b border-slate-200/50">
                    <th className="px-4 py-3 text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Ticket #</th>
                    <th className="px-4 py-3 text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Title</th>
                    <th className="px-4 py-3 text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Category</th>
                    <th className="px-4 py-3 text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Priority</th>
                    <th className="px-4 py-3 text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Status</th>
                    <th className="px-4 py-3 text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Missing Fields</th>
                    <th className="px-4 py-3 text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Created</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {filteredTickets.map(ticket => {
                    const isSelected = selectedTicket?.id === ticket.id;
                    return (
                      <tr
                        key={ticket.id}
                        onClick={() => setSelectedTicket(isSelected ? null : ticket)}
                        className={`hover:bg-slate-50/70 transition-all duration-150 cursor-pointer ${
                          isSelected ? 'bg-google-blue/[0.04] border-l-2 border-google-blue' : ''
                        }`}
                      >
                        <td className="px-4 py-3.5 font-medium whitespace-nowrap">
                          <span className="font-mono text-xs font-semibold text-google-blue bg-google-blue/5 px-2 py-0.5 rounded">
                            {ticket.snow_number || ticket.id?.slice(0, 8)}
                          </span>
                        </td>
                        <td className="px-4 py-3.5 font-medium text-slate-800 max-w-xs truncate">
                          {ticket.title}
                        </td>
                        <td className="px-4 py-3.5 text-slate-500 whitespace-nowrap">
                          {ticket.category || <span className="text-slate-300">—</span>}
                        </td>
                        <td className="px-4 py-3.5 whitespace-nowrap">
                          {priorityLabel(ticket.priority)}
                        </td>
                        <td className="px-4 py-3.5 whitespace-nowrap">
                          {statusLabel(ticket.status)}
                        </td>
                        <td className="px-4 py-3.5 whitespace-nowrap">
                          {ticket.enrichment_result?.missing_fields?.length ? (
                            <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-rose-50 text-rose-700 border border-rose-100">
                              ⚠️ {ticket.enrichment_result.missing_fields.length} missing
                            </span>
                          ) : (
                            <span className="text-slate-300">—</span>
                          )}
                        </td>
                        <td className="px-4 py-3.5 text-slate-400 text-xs whitespace-nowrap">
                          {formatTime(ticket.created_at)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {lastSync && (
            <div className="bg-slate-50/20 px-4 py-3 border-t border-slate-200/40 flex justify-between items-center text-[10px] text-slate-400">
              <div>Showing {filteredTickets.length} of {tickets.length} incidents</div>
              <div>Last Synced: {lastSync.toLocaleTimeString()}</div>
            </div>
          )}

        </div>

        {/* ── Detail Panel (Slide/Card on Right) ── */}
        {selectedTicket && (
          <div className="bg-white border border-slate-200/60 rounded-2xl shadow-md overflow-hidden sticky top-24 max-h-[calc(100vh-180px)] overflow-y-auto lg:col-span-1 transition-all duration-300 flex flex-col">
            
            {/* Panel Header */}
            <div className="bg-slate-900 px-5 py-4 text-white flex items-start justify-between">
              <div>
                <span className="font-mono text-xs font-semibold text-google-blue bg-white/10 px-2 py-0.5 rounded tracking-wider">
                  {selectedTicket.snow_number || 'STEA TICKET'}
                </span>
                <h4 className="text-sm font-bold tracking-tight text-white mt-1.5 leading-tight">
                  {selectedTicket.title}
                </h4>
              </div>
              <button
                onClick={() => setSelectedTicket(null)}
                className="text-white/60 hover:text-white bg-white/5 hover:bg-white/10 p-1.5 rounded-full text-xs font-semibold transition-all cursor-pointer"
              >
                ✕
              </button>
            </div>

            {/* Panel Content */}
            <div className="p-5 space-y-5 flex-1">
              
              {/* Ticket Info Section */}
              <div className="space-y-3">
                <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Ticket Meta</span>
                <div className="grid grid-cols-2 gap-3.5 bg-slate-50 p-3.5 rounded-xl border border-slate-100">
                  <div className="flex flex-col">
                    <span className="text-[10px] text-slate-400 font-medium">STATUS</span>
                    <span className="mt-0.5">{statusLabel(selectedTicket.status)}</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-[10px] text-slate-400 font-medium">PRIORITY</span>
                    <span className="mt-0.5">{priorityLabel(selectedTicket.priority)}</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-[10px] text-slate-400 font-medium">CATEGORY</span>
                    <span className="text-xs font-semibold text-slate-800 mt-1">{selectedTicket.category || '—'}</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-[10px] text-slate-400 font-medium">ENRICHED</span>
                    <span className="text-xs font-semibold text-slate-800 mt-1">
                      {selectedTicket.is_enriched ? '✅ Yes' : '⏳ No'}
                    </span>
                  </div>
                </div>
              </div>

              {/* Description section */}
              {selectedTicket.description && (
                <div className="space-y-1.5">
                  <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Description</span>
                  <div className="bg-slate-50/50 p-3.5 rounded-xl text-xs text-slate-600 leading-relaxed border border-slate-100 max-h-36 overflow-y-auto whitespace-pre-wrap">
                    {selectedTicket.description}
                  </div>
                </div>
              )}

              {/* AI Enrichment Results section */}
              {selectedTicket.enrichment_result ? (
                <div className="pt-4 border-t border-slate-100 space-y-4">
                  <span className="text-[10px] font-bold text-slate-800 uppercase tracking-wider flex items-center gap-1.5">
                    ✨ AI Agent Analysis
                  </span>

                  {/* Confidence rating card */}
                  <div className="bg-slate-50 p-3.5 rounded-xl border border-slate-100 space-y-2">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-slate-500 font-medium">Confidence Score</span>
                      <span className={`font-bold ${getConfidenceTextClass(selectedTicket.enrichment_result.confidence_score)}`}>
                        {Math.round(selectedTicket.enrichment_result.confidence_score * 100)}%
                      </span>
                    </div>
                    {/* Progress indicator bar */}
                    <div className="w-full bg-slate-200/70 h-2 rounded-full overflow-hidden">
                      <div 
                        className={`h-full rounded-full transition-all duration-500 ${getConfidenceColor(selectedTicket.enrichment_result.confidence_score)}`} 
                        style={{ width: `${Math.round(selectedTicket.enrichment_result.confidence_score * 100)}%` }}
                      />
                    </div>
                    <div className="flex justify-between items-center text-[10px] text-slate-400 pt-1">
                      <span>Suggested Priority: <span className="font-semibold text-slate-700">P{selectedTicket.enrichment_result.suggested_priority}</span></span>
                      <span>Target: ServiceNow</span>
                    </div>
                  </div>

                  {/* Missing Fields Checklist */}
                  {selectedTicket.enrichment_result.missing_fields?.length > 0 && (
                    <div className="space-y-2">
                      <span className="text-[10px] font-bold text-rose-500 uppercase tracking-wider block">
                        📋 Missing Fields Required ({selectedTicket.enrichment_result.missing_fields.length})
                      </span>
                      <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                        {selectedTicket.enrichment_result.missing_fields.map((field, i) => (
                          <div 
                            key={i} 
                            className="bg-rose-50/50 border border-rose-100/50 rounded-xl p-3 text-xs space-y-1 relative"
                          >
                            <div className="font-bold text-rose-800 flex items-center justify-between">
                              <span>{field.field?.replace(/_/g, ' ').toUpperCase()}</span>
                              {field.required && (
                                <span className="bg-rose-100 text-rose-800 text-[8px] font-extrabold px-1.5 py-0.5 rounded-full">
                                  REQUIRED
                                </span>
                              )}
                            </div>
                            <p className="text-[11px] text-slate-600 leading-normal">{field.description}</p>
                            {field.example && (
                              <div className="text-[10px] text-slate-400 bg-white/70 px-2 py-0.5 rounded italic inline-block mt-1">
                                e.g. "{field.example}"
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* ServiceNow Post details */}
                  {selectedTicket.enrichment_result.checklist_message && (
                    <div className="space-y-1.5">
                      <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider block">
                        💬 Posted to ServiceNow Checklist
                      </span>
                      <pre className="bg-slate-950 text-slate-300 text-[10px] font-mono p-3 rounded-xl overflow-x-auto whitespace-pre-wrap leading-relaxed max-h-48">
                        {selectedTicket.enrichment_result.checklist_message}
                      </pre>
                    </div>
                  )}

                </div>
              ) : (
                selectedTicket.is_enriched === false && (
                  <div className="pt-6 border-t border-slate-100 text-center py-6 flex flex-col items-center">
                    <span className="text-xl animate-pulse">⚙️</span>
                    <span className="text-xs text-slate-400 mt-2 font-medium">Incident enrichment in progress...</span>
                  </div>
                )
              )}

            </div>

          </div>
        )}

      </div>

    </div>
  );
}

export default Dashboard;