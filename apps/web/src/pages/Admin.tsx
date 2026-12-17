import { useEffect, useState } from 'react';
import {
  Activity,
  CheckCircle2,
  Clock,
  Database,
  Lock,
  Play,
  RefreshCw,
  Server,
  XCircle
} from 'lucide-react';
import { api } from '../lib/api';

interface AdminOverview {
  system_health: string;
  database_status: string;
  database_dialect: string;
  jobs_summary: {
    total_jobs: number;
    successful_jobs: number;
    failed_jobs: number;
    running_jobs: number;
    last_sync_timestamp?: string | null;
  };
  data_sources: Array<{
    id: number;
    name: string;
    provider_url?: string;
    description?: string;
    status: string;
  }>;
  coverage_ledger: {
    drivers: number;
    constructors: number;
    seasons: number;
    circuits: number;
    races: number;
    sessions: number;
    results: number;
    laps: number;
    stints: number;
    pit_stops: number;
    weather_observations: number;
    telemetry_records: number;
  };
}

interface AuditLog {
  id: number;
  timestamp?: string | null;
  actor: string;
  action: string;
  resource: string;
  records_processed: number;
  status: string;
  error_message?: string | null;
}

import { PageHeader } from '../components/ui/Headers';
import { ProvenanceIndicator } from '../components/ui/DataIndicators';

// ... other imports

export default function Admin() {
  const [currentUser, setCurrentUser] = useState<any | null>(null);
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [selectedProvider, setSelectedProvider] = useState<'demo' | 'openf1'>('demo');
  const [loading, setLoading] = useState(true);
  const [triggeringJob, setTriggeringJob] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const fetchAdminData = async () => {
    try {
      const [userResp, overviewResp, auditResp] = await Promise.all([
        api.get('/users/me'),
        api.get('/admin/overview'),
        api.get('/admin/audit-logs'),
      ]);
      setCurrentUser(userResp.data);
      setOverview(overviewResp.data);
      setAuditLogs(auditResp.data);
    } catch (error: any) {
      if (error.response?.status === 403) {
        // Forbidden: Not a superuser
        setCurrentUser({ is_superuser: false });
      }
      console.error('Failed to fetch admin data', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAdminData();
  }, []);

  const handleTriggerJob = async (endpointPath: string, jobKey: string) => {
    setTriggeringJob(jobKey);
    setActionMessage(null);
    try {
      const resp = await api.post(endpointPath);
      setActionMessage({
        type: 'success',
        text: resp.data?.message || `Job ${jobKey} triggered successfully.`,
      });
      await fetchAdminData();
    } catch (err: any) {
      setActionMessage({
        type: 'error',
        text: err.response?.data?.detail || `Failed to trigger ${jobKey}.`,
      });
    } finally {
      setTriggeringJob(null);
    }
  };

  if (loading) {
    return (
      <div className="p-12 text-center text-slate-400 animate-pulse">
        Verifying administrator authorization and loading system overview...
      </div>
    );
  }

  // Strict RBAC UI Guard
  if (!currentUser?.is_superuser) {
    return (
      <div className="min-h-[500px] flex items-center justify-center">
        <div className="bg-slate-900 border border-red-500/40 rounded-xl p-8 max-w-md text-center shadow-lg space-y-4">
          <div className="w-12 h-12 rounded-full bg-red-500/10 border border-red-500/30 flex items-center justify-center mx-auto">
            <Lock className="w-6 h-6 text-red-400" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-slate-100">Access Restricted</h2>
            <p className="text-xs text-slate-400 mt-2">
              Administrative privileges (<code className="text-red-300 font-mono">is_superuser=true</code>) are required to view and operate the RaceMind Administration Console.
            </p>
          </div>
          <div className="text-[11px] text-slate-500 bg-slate-950 p-3 rounded-lg border border-slate-800">
            HTTP 403 Forbidden • Role-Based Access Control Enforced
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <PageHeader 
          title="Administration Console" 
          description="System health, database coverage ledger, ingestion orchestration, and audit logs."
        >
          <ProvenanceIndicator 
            type="derived" 
            description="Administrator Authorized" 
          />
        </PageHeader>

        <div className="flex items-center gap-3 mt-4 md:mt-0">
          <button
            onClick={fetchAdminData}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-all"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {actionMessage && (
        <div
          className={`p-3 rounded-lg text-xs flex items-center gap-2 border ${
            actionMessage.type === 'success'
              ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
              : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
          }`}
        >
          {actionMessage.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          ) : (
            <XCircle className="w-4 h-4 text-rose-400 shrink-0" />
          )}
          <span>{actionMessage.text}</span>
        </div>
      )}

      {/* System Health & Architecture Summary */}
      {overview && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm">
            <div className="flex items-center justify-between text-xs text-slate-400 uppercase tracking-wider">
              <span>System Health</span>
              <Server className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-emerald-400 font-mono mt-2">
              {overview.system_health}
            </div>
            <span className="text-[11px] text-slate-500 mt-1 block">FastAPI Engine Operational</span>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm">
            <div className="flex items-center justify-between text-xs text-slate-400 uppercase tracking-wider">
              <span>Database Status</span>
              <Database className="w-4 h-4 text-cyan-400" />
            </div>
            <div className="text-2xl font-bold text-cyan-400 font-mono mt-2">
              {overview.database_status}
            </div>
            <span className="text-[11px] text-slate-500 mt-1 block">
              Dialect: {overview.database_dialect}
            </span>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm">
            <div className="flex items-center justify-between text-xs text-slate-400 uppercase tracking-wider">
              <span>Ingestion Pipeline</span>
              <Activity className="w-4 h-4 text-yellow-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100 font-mono mt-2">
              {overview.jobs_summary.successful_jobs} / {overview.jobs_summary.total_jobs}
            </div>
            <span className="text-[11px] text-slate-500 mt-1 block">
              {overview.jobs_summary.failed_jobs} failed • {overview.jobs_summary.running_jobs} active
            </span>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm">
            <div className="flex items-center justify-between text-xs text-slate-400 uppercase tracking-wider">
              <span>Last Provenance Sync</span>
              <Clock className="w-4 h-4 text-purple-400" />
            </div>
            <div className="text-sm font-bold text-slate-200 font-mono mt-3 truncate">
              {overview.jobs_summary.last_sync_timestamp
                ? new Date(overview.jobs_summary.last_sync_timestamp).toLocaleTimeString()
                : 'Never Synced'}
            </div>
            <span className="text-[11px] text-slate-500 mt-1 block">
              {overview.data_sources.length} active data sources
            </span>
          </div>
        </div>
      )}

      {/* Ingestion Orchestration & Control Center */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 border-b border-slate-800 pb-4">
          <div>
            <h3 className="font-semibold text-slate-100 text-sm">Ingestion Pipeline Controls</h3>
            <p className="text-xs text-slate-400">
              Trigger asynchronous or synchronous canonical ingestion runs across supported domains.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <label className="text-xs text-slate-400">Target Provider:</label>
            <select
              value={selectedProvider}
              onChange={e => setSelectedProvider(e.target.value as any)}
              className="bg-slate-950 border border-slate-700 text-slate-200 rounded px-2.5 py-1 text-xs focus:ring-2 focus:ring-emerald-500"
            >
              <option value="demo">demo (2024 Bahrain Archive)</option>
              <option value="openf1">openf1 (External REST Provider)</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          <button
            onClick={() => handleTriggerJob(`/admin/all/${selectedProvider}?sync=true`, 'all_sync')}
            disabled={triggeringJob !== null}
            className="p-3 bg-emerald-600/20 border border-emerald-500/40 hover:bg-emerald-600/30 text-emerald-300 rounded-lg text-xs font-semibold flex flex-col items-center justify-center gap-1.5 transition-all disabled:opacity-50"
          >
            <Play className="w-4 h-4 text-emerald-400" />
            <span>Full Sync (All)</span>
            <span className="text-[10px] text-emerald-400/80 font-normal">Synchronous</span>
          </button>

          <button
            onClick={() => handleTriggerJob(`/admin/drivers/${selectedProvider}`, 'drivers')}
            disabled={triggeringJob !== null}
            className="p-3 bg-slate-950 border border-slate-800 hover:border-slate-700 text-slate-200 rounded-lg text-xs font-medium flex flex-col items-center justify-center gap-1.5 transition-all disabled:opacity-50"
          >
            <span>Sync Drivers</span>
            <span className="text-[10px] text-slate-500">2024 Grid</span>
          </button>

          <button
            onClick={() => handleTriggerJob(`/admin/meetings/${selectedProvider}`, 'meetings')}
            disabled={triggeringJob !== null}
            className="p-3 bg-slate-950 border border-slate-800 hover:border-slate-700 text-slate-200 rounded-lg text-xs font-medium flex flex-col items-center justify-center gap-1.5 transition-all disabled:opacity-50"
          >
            <span>Sync Meetings</span>
            <span className="text-[10px] text-slate-500">Seasons & Circuits</span>
          </button>

          <button
            onClick={() => handleTriggerJob(`/admin/sessions/${selectedProvider}`, 'sessions')}
            disabled={triggeringJob !== null}
            className="p-3 bg-slate-950 border border-slate-800 hover:border-slate-700 text-slate-200 rounded-lg text-xs font-medium flex flex-col items-center justify-center gap-1.5 transition-all disabled:opacity-50"
          >
            <span>Sync Sessions</span>
            <span className="text-[10px] text-slate-500">Practice, Quali, Race</span>
          </button>

          <button
            onClick={() => handleTriggerJob(`/admin/results/${selectedProvider}`, 'results')}
            disabled={triggeringJob !== null}
            className="p-3 bg-slate-950 border border-slate-800 hover:border-slate-700 text-slate-200 rounded-lg text-xs font-medium flex flex-col items-center justify-center gap-1.5 transition-all disabled:opacity-50"
          >
            <span>Sync Results</span>
            <span className="text-[10px] text-slate-500">Official Classifications</span>
          </button>
        </div>
      </div>

      {/* Database Coverage Ledger */}
      {overview && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
              Canonical Database Coverage Ledger
            </h3>
            <span className="text-[11px] text-slate-500 font-mono">12 Entity Tables Monitored</span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3 text-xs font-mono">
            {Object.entries(overview.coverage_ledger).map(([entity, count]) => (
              <div key={entity} className="bg-slate-950/70 p-3 rounded-lg border border-slate-800/80">
                <div className="text-slate-500 text-[10px] uppercase truncate">{entity.replace('_', ' ')}</div>
                <div className="text-base font-bold text-slate-200 mt-1">{count}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Audit Logs Ledger */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-sm">
        <div className="p-4 border-b border-slate-800 flex justify-between items-center bg-slate-800/40">
          <div>
            <h3 className="font-semibold text-slate-200 text-sm">Administrative Audit Ledger</h3>
            <p className="text-xs text-slate-500">Traceable historical logs for all ingestion and data mutation tasks.</p>
          </div>
          <span className="text-xs text-slate-400 px-2.5 py-0.5 bg-slate-950 border border-slate-800 rounded font-mono">
            {auditLogs.length} Events
          </span>
        </div>

        <div className="overflow-x-auto max-h-[380px] overflow-y-auto">
          <table className="w-full text-xs text-left">
            <thead className="text-[11px] text-slate-400 uppercase bg-slate-950 border-b border-slate-800 sticky top-0">
              <tr>
                <th className="px-4 py-2.5">Timestamp</th>
                <th className="px-4 py-2.5">Actor</th>
                <th className="px-4 py-2.5">Action</th>
                <th className="px-4 py-2.5">Resource</th>
                <th className="px-4 py-2.5 text-right">Processed</th>
                <th className="px-4 py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50 font-mono">
              {auditLogs.length > 0 ? (
                auditLogs.map(log => (
                  <tr key={log.id} className="hover:bg-slate-800/30">
                    <td className="px-4 py-2 text-slate-400">
                      {log.timestamp ? new Date(log.timestamp).toLocaleTimeString() : '--'}
                    </td>
                    <td className="px-4 py-2 text-slate-300">{log.actor}</td>
                    <td className="px-4 py-2 font-semibold text-emerald-400">{log.action}</td>
                    <td className="px-4 py-2 text-slate-400">{log.resource}</td>
                    <td className="px-4 py-2 text-right font-bold text-slate-200">{log.records_processed}</td>
                    <td className="px-4 py-2">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          log.status === 'SUCCESS'
                            ? 'bg-emerald-500/20 text-emerald-400'
                            : log.status === 'RUNNING'
                            ? 'bg-cyan-500/20 text-cyan-400'
                            : 'bg-rose-500/20 text-rose-400'
                        }`}
                      >
                        {log.status}
                      </span>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    No administrative audit events recorded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
