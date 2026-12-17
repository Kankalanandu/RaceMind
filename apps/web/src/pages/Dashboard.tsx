import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle2, Clock, Cloud, Database, ExternalLink, Flag, Layers, RefreshCw, ShieldCheck, Timer, Users, Wrench, XCircle
} from 'lucide-react';
import { api } from '../lib/api';
import { PageHeader } from '../components/ui/Headers';
import { Button } from '../components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/Card';
import { MetricCard } from '../components/ui/MetricCard';
import { Badge } from '../components/ui/Badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/Table';

interface Summary {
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
  telemetry: number;
  weather: number;
  latest_race?: {
    id: number;
    name: string;
    date?: string;
    round_number?: number;
  };
  latest_session?: {
    id: number;
    name: string;
    race_id: number;
  };
}

interface IngestionJob {
  id: number;
  provider: string;
  entity_type: string;
  status: string;
  records_processed: number;
  error_message?: string;
  completed_at?: string;
}

interface DataSource {
  id: number;
  name: string;
  provider_url?: string;
  description?: string;
}

export default function Dashboard() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [jobs, setJobs] = useState<IngestionJob[]>([]);
  const [sources, setSources] = useState<DataSource[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState<string | null>(null);

  const fetchDashboardData = async () => {
    try {
      const [sumResp, statusResp, sourcesResp] = await Promise.all([
        api.get('/events/summary'),
        api.get('/admin/ingest/status?limit=10').catch(() => ({ data: [] })),
        api.get('/admin/ingest/sources').catch(() => ({ data: [] })),
      ]);
      setSummary(sumResp.data);
      setJobs(statusResp.data);
      setSources(sourcesResp.data);
    } catch (error) {
      console.error("Failed to fetch dashboard data", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const handleSyncDemo = async () => {
    setSyncing(true);
    setSyncMessage(null);
    try {
      const resp = await api.post('/admin/ingest/all/demo?sync=true');
      setSyncMessage(resp.data?.message || 'Ingestion completed successfully.');
      await fetchDashboardData();
    } catch (err: any) {
      setSyncMessage(err.response?.data?.detail || 'Ingestion failed.');
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader 
        title="Operations & Coverage" 
        description="Real-time canonical database telemetry, observed race coverage, and data pipeline status."
      >
        <Button onClick={handleSyncDemo} disabled={syncing} variant="outline" size="sm">
          <RefreshCw className={`w-4 h-4 mr-2 ${syncing ? 'animate-spin' : ''}`} />
          {syncing ? 'Ingesting Pipeline...' : 'Run Pipeline Sync'}
        </Button>
      </PageHeader>

      {syncMessage && (
        <div className="bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 px-4 py-3 rounded-lg text-sm flex items-center gap-2 mb-6">
          <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
          {syncMessage}
        </div>
      )}

      {/* Semantic Architecture Invariant Card */}
      <Card className="bg-slate-900 border-slate-800">
        <CardContent className="p-4 flex flex-col md:flex-row items-start md:items-center justify-between gap-3 text-sm">
          <div className="flex items-center gap-3">
            <ShieldCheck className="w-5 h-5 text-emerald-400 shrink-0" />
            <div>
              <span className="font-semibold text-slate-200">Semantic Architecture Invariant:</span>
              <span className="text-slate-400 ml-2 font-mono text-xs">
                OBSERVED FACT ≠ DERIVED METRIC ≠ PREDICTION ≠ SIMULATION
              </span>
            </div>
          </div>
          <span className="text-slate-500 text-xs">
            Authoritative database contains only verified observations.
          </span>
        </CardContent>
      </Card>

      {/* Metric Cards - 4 Key Coverage Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard 
          title="Drivers" 
          value={loading ? '--' : summary?.drivers ?? 0} 
          icon={Users} 
          subtitle="Active 2024 FIA F1 grid"
        />
        <MetricCard 
          title="Constructors" 
          value={loading ? '--' : summary?.constructors ?? 0} 
          icon={Wrench} 
          subtitle="Formula 1 Teams"
        />
        <MetricCard 
          title="Races Ingested" 
          value={loading ? '--' : summary?.races ?? 0} 
          icon={Flag} 
          subtitle={`${summary?.circuits ?? 0} Canonical circuits`}
        />
        <MetricCard 
          title="Race Results" 
          value={loading ? '--' : summary?.results ?? 0} 
          icon={Database} 
          subtitle="Verified classifications"
        />
      </div>

      {/* Secondary Metric Grid: Telemetry, Laps, Stints, Weather */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <Card className="bg-slate-900/80">
          <CardContent className="p-4">
            <div className="flex items-center gap-2 text-xs text-slate-400 font-medium">
              <Timer className="w-4 h-4 text-emerald-400" />
              LAPS LOGGED
            </div>
            <div className="text-2xl font-bold text-slate-200 mt-2 font-mono">{loading ? '--' : summary?.laps ?? 0}</div>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/80">
          <CardContent className="p-4">
            <div className="flex items-center gap-2 text-xs text-slate-400 font-medium">
              <Layers className="w-4 h-4 text-amber-400" />
              TYRE STINTS
            </div>
            <div className="text-2xl font-bold text-slate-200 mt-2 font-mono">{loading ? '--' : summary?.stints ?? 0}</div>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/80">
          <CardContent className="p-4">
            <div className="flex items-center gap-2 text-xs text-slate-400 font-medium">
              <Clock className="w-4 h-4 text-rose-400" />
              PIT STOPS
            </div>
            <div className="text-2xl font-bold text-slate-200 mt-2 font-mono">{loading ? '--' : summary?.pit_stops ?? 0}</div>
          </CardContent>
        </Card>
        <Card className="bg-slate-900/80">
          <CardContent className="p-4">
            <div className="flex items-center gap-2 text-xs text-slate-400 font-medium">
              <Cloud className="w-4 h-4 text-teal-400" />
              WEATHER SAMPLES
            </div>
            <div className="text-2xl font-bold text-slate-200 mt-2 font-mono">{loading ? '--' : summary?.weather ?? 0}</div>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="col-span-1 lg:col-span-2 flex flex-col justify-between">
          <CardHeader>
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs font-semibold uppercase tracking-wider text-emerald-400">Latest Ingested Grand Prix</span>
              {summary?.latest_race?.date && (
                <span className="text-xs text-slate-500 font-mono">
                  {new Date(summary.latest_race.date).toLocaleDateString()}
                </span>
              )}
            </div>
            <CardTitle className="text-2xl">{summary?.latest_race?.name || 'Loading...'}</CardTitle>
            <CardDescription className="max-w-xl">
              Complete official telemetry available including full 20-car driver classification, 
              lap-by-lap sector durations, tyre stint breakdowns, stationary pit stop durations, 
              and track meteorological observations.
            </CardDescription>
          </CardHeader>
          <CardContent className="pt-4 border-t border-slate-800 flex items-center justify-between mt-auto">
            <span className="text-sm text-slate-400">
              Session: <strong className="text-slate-200">{summary?.latest_session?.name || 'Race'}</strong>
            </span>
            <Link to="/races">
              <Button variant="outline" size="sm">
                Inspect in Race Explorer
                <ExternalLink className="w-4 h-4 ml-2" />
              </Button>
            </Link>
          </CardContent>
        </Card>

        <Card className="col-span-1">
          <CardHeader>
            <CardTitle className="text-sm">Registered Data Providers</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {sources.length > 0 ? (
                sources.map(source => (
                  <div key={source.id} className="bg-slate-950/70 border border-slate-800 rounded-lg p-3 text-sm space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-200 uppercase tracking-wider">{source.name}</span>
                      <Badge variant="success" className="text-[10px] px-1.5 py-0">ACTIVE</Badge>
                    </div>
                    <div className="text-slate-400 font-mono text-xs truncate">{source.provider_url}</div>
                    <div className="text-slate-500 text-xs">{source.description}</div>
                  </div>
                ))
              ) : (
                <div className="text-sm text-slate-500 italic p-3 bg-slate-950/40 rounded-lg border border-slate-800/60">
                  Run Pipeline Sync to register the canonical data source provider.
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between pb-4">
          <div>
            <CardTitle className="text-lg">Ingestion Audit Ledger</CardTitle>
            <CardDescription>Traceable provenance logs for recent ingestion pipeline jobs.</CardDescription>
          </div>
          <Badge variant="secondary" className="font-mono">{jobs.length} Recent Runs</Badge>
        </CardHeader>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Job ID</TableHead>
              <TableHead>Provider</TableHead>
              <TableHead>Entity Type</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Records Processed</TableHead>
              <TableHead className="text-right">Completed At</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody className="font-mono text-xs">
            {jobs.length > 0 ? (
              jobs.map(job => (
                <TableRow key={job.id}>
                  <TableCell className="text-slate-400">#{job.id}</TableCell>
                  <TableCell className="font-semibold text-slate-300 uppercase">{job.provider}</TableCell>
                  <TableCell>{job.entity_type}</TableCell>
                  <TableCell>
                    {job.status === 'SUCCESS' ? (
                      <span className="flex items-center gap-1 text-emerald-400">
                        <CheckCircle2 className="w-4 h-4" /> SUCCESS
                      </span>
                    ) : job.status === 'RUNNING' ? (
                      <span className="flex items-center gap-1 text-cyan-400">
                        <RefreshCw className="w-4 h-4 animate-spin" /> RUNNING
                      </span>
                    ) : (
                      <span className="flex items-center gap-1 text-rose-400">
                        <XCircle className="w-4 h-4" /> FAILED
                      </span>
                    )}
                  </TableCell>
                  <TableCell className="text-right font-bold text-slate-200">{job.records_processed}</TableCell>
                  <TableCell className="text-right text-slate-400">
                    {job.completed_at ? new Date(job.completed_at).toLocaleTimeString() : '--'}
                  </TableCell>
                </TableRow>
              ))
            ) : (
              <TableRow>
                <TableCell colSpan={6} className="text-center text-slate-500 italic py-6">
                  No ingestion jobs recorded yet.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </Card>
    </div>
  );
}
