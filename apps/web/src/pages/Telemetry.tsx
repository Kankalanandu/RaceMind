import { useState, useEffect } from 'react';
import { BarChart3, Gauge } from 'lucide-react';

import { getApiBaseUrl } from '../lib/env';

const API_BASE = getApiBaseUrl();
const getAuthHeaders = () => ({ Authorization: `Bearer ${localStorage.getItem('token')}`, 'Content-Type': 'application/json' });

interface LapRecord {
  id: number;
  session_id: number;
  driver_id: number;
  lap_number: number;
  lap_duration: number | null;
  sector_1_duration: number | null;
  sector_2_duration: number | null;
  sector_3_duration: number | null;
  is_pit_out_lap: boolean | null;
}

interface TelemetryData {
  session_id: number;
  driver_id: number;
  records: {
    timestamp: string;
    speed: number | null;
    throttle: number | null;
    brake: number | null;
    rpm: number | null;
    gear: number | null;
    drs: number | null;
  }[];
}

interface TelemetryAnalytics {
  session_id: number;
  driver_id: number;
  max_speed: number | null;
  avg_speed: number | null;
  total_samples: number;
  brake_events: number;
  avg_throttle: number | null;
  gear_distribution: Record<string, number> | null;
  data_status: string;
}

interface SessionOption {
  id: number;
  name: string;
  race_id: number;
}

interface DriverOption {
  id: number;
  code: string;
  first_name: string;
  last_name: string;
}

import { PageHeader } from '../components/ui/Headers';
import { ProvenanceIndicator } from '../components/ui/DataIndicators';

// ... other imports

export default function Telemetry() {
  const [sessions, setSessions] = useState<SessionOption[]>([]);
  const [drivers, setDrivers] = useState<DriverOption[]>([]);
  const [selectedSession, setSelectedSession] = useState<number | null>(null);
  const [selectedDriverA, setSelectedDriverA] = useState<number | null>(null);
  const [selectedDriverB, setSelectedDriverB] = useState<number | null>(null);
  const [laps, setLaps] = useState<LapRecord[]>([]);
  const [analyticsA, setAnalyticsA] = useState<TelemetryAnalytics | null>(null);
  const [analyticsB, setAnalyticsB] = useState<TelemetryAnalytics | null>(null);
  const [activeChannel, setActiveChannel] = useState<string>('speed');
  const [telemetryA, setTelemetryA] = useState<TelemetryData | null>(null);
  const [loading, setLoading] = useState(false);




  // Load available sessions
  useEffect(() => {
    fetch(`${API_BASE}/events/sessions`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : [])
      .then(data => setSessions(Array.isArray(data) ? data : []))
      .catch(() => setSessions([]));
  }, []);

  // Load available drivers
  useEffect(() => {
    fetch(`${API_BASE}/drivers`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : [])
      .then(data => setDrivers(Array.isArray(data) ? data : []))
      .catch(() => setDrivers([]));
  }, []);

  // Load laps when session + driver A selected
  useEffect(() => {
    if (!selectedSession || !selectedDriverA) return;
    setLoading(true);
    fetch(`${API_BASE}/telemetry/sessions/${selectedSession}/laps?driver_id=${selectedDriverA}`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : [])
      .then(data => { setLaps(Array.isArray(data) ? data : []); setLoading(false); })
      .catch(() => { setLaps([]); setLoading(false); });
  }, [selectedSession, selectedDriverA]);

  // Load analytics for driver A
  useEffect(() => {
    if (!selectedSession || !selectedDriverA) return;
    fetch(`${API_BASE}/strategy/sessions/${selectedSession}/drivers/${selectedDriverA}/telemetry-analytics`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : null)
      .then(data => setAnalyticsA(data))
      .catch(() => setAnalyticsA(null));
  }, [selectedSession, selectedDriverA]);

  // Load analytics for driver B (comparison)
  useEffect(() => {
    if (!selectedSession || !selectedDriverB) { setAnalyticsB(null); return; }
    fetch(`${API_BASE}/strategy/sessions/${selectedSession}/drivers/${selectedDriverB}/telemetry-analytics`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : null)
      .then(data => setAnalyticsB(data))
      .catch(() => setAnalyticsB(null));
  }, [selectedSession, selectedDriverB]);

  // Load car data for driver A
  useEffect(() => {
    if (!selectedSession || !selectedDriverA) return;
    fetch(`${API_BASE}/telemetry/sessions/${selectedSession}/drivers/${selectedDriverA}/car-data?limit=2000`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : null)
      .then(data => setTelemetryA(data))
      .catch(() => setTelemetryA(null));
  }, [selectedSession, selectedDriverA]);

  const channels = ['speed', 'throttle', 'brake', 'rpm', 'gear', 'drs'];

  const formatDuration = (s: number | null) => {
    if (s === null || s === undefined) return '—';
    const mins = Math.floor(s / 60);
    const secs = (s % 60).toFixed(3);
    return mins > 0 ? `${mins}:${secs.padStart(6, '0')}` : `${secs}s`;
  };

  const renderAnalyticsCard = (analytics: TelemetryAnalytics | null, label: string) => {
    if (!analytics || analytics.data_status === 'UNAVAILABLE') {
      return (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <h4 className="text-sm text-slate-400 mb-2">{label}</h4>
          <p className="text-sm text-slate-500">No telemetry data available</p>
        </div>
      );
    }
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
        <h4 className="text-sm text-slate-400 mb-3">{label}</h4>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div>
            <p className="text-xs text-slate-500">Max Speed</p>
            <p className="text-lg font-bold text-emerald-400">{analytics.max_speed ?? '—'} km/h</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Avg Speed</p>
            <p className="text-lg font-bold text-blue-400">{analytics.avg_speed ?? '—'} km/h</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Avg Throttle</p>
            <p className="text-lg font-bold text-amber-400">{analytics.avg_throttle ?? '—'}%</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Brake Samples</p>
            <p className="text-lg font-bold text-red-400">{analytics.brake_events.toLocaleString()}</p>
          </div>
        </div>
        <div className="mt-3 text-xs text-slate-500">
          {analytics.total_samples.toLocaleString()} total telemetry samples
        </div>
      </div>
    );
  };

  // Simple SVG sparkline for telemetry channel
  const renderSparkline = () => {
    if (!telemetryA?.records?.length) return null;
    const records = telemetryA.records;
    const values = records.map(r => (r as Record<string, unknown>)[activeChannel] as number | null).filter((v): v is number => v !== null);
    if (!values.length) return <p className="text-sm text-slate-500 mt-4">No data for {activeChannel}</p>;

    const max = Math.max(...values);
    const min = Math.min(...values);
    const range = max - min || 1;
    const width = 800;
    const height = 200;
    const step = width / values.length;
    const points = values.map((v, i) => `${i * step},${height - ((v - min) / range) * (height - 20) - 10}`).join(' ');

    return (
      <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 mt-4">
        <div className="flex items-center justify-between mb-2">
          <h4 className="text-sm font-medium text-slate-300 capitalize">{activeChannel} Trace</h4>
          <span className="text-xs text-slate-500">Min: {min} / Max: {max}</span>
        </div>
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-48">
          <polyline points={points} fill="none" stroke="#10b981" strokeWidth="1.5" />
        </svg>
        <p className="text-xs text-slate-500 mt-1">
          Showing {values.length} samples • OBSERVED telemetry data
        </p>
      </div>
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader 
        title="Telemetry Analysis" 
        description="Inspect driver inputs, speed traces, and lap-by-lap telemetry records."
      >
        <ProvenanceIndicator 
          type="observed" 
        />
      </PageHeader>

      {/* Session + Driver Selectors */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <label className="text-sm text-slate-400 block mb-1">Session</label>
          <select
            className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm text-slate-200"
            value={selectedSession ?? ''}
            onChange={(e) => setSelectedSession(e.target.value ? Number(e.target.value) : null)}
          >
            <option value="">Select Session...</option>
            {sessions.map(s => <option key={s.id} value={s.id}>{s.name} (ID: {s.id})</option>)}
          </select>
        </div>
        <div>
          <label className="text-sm text-slate-400 block mb-1">Driver A</label>
          <select
            className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm text-slate-200"
            value={selectedDriverA ?? ''}
            onChange={(e) => setSelectedDriverA(e.target.value ? Number(e.target.value) : null)}
          >
            <option value="">Select Driver...</option>
            {drivers.map(d => <option key={d.id} value={d.id}>{d.code} — {d.first_name} {d.last_name}</option>)}
          </select>
        </div>
        <div>
          <label className="text-sm text-slate-400 block mb-1">Driver B (Compare)</label>
          <select
            className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm text-slate-200"
            value={selectedDriverB ?? ''}
            onChange={(e) => setSelectedDriverB(e.target.value ? Number(e.target.value) : null)}
          >
            <option value="">None (no comparison)</option>
            {drivers.filter(d => d.id !== selectedDriverA).map(d =>
              <option key={d.id} value={d.id}>{d.code} — {d.first_name} {d.last_name}</option>
            )}
          </select>
        </div>
      </div>

      {/* Channel Selector */}
      <div className="flex items-center space-x-2">
        {channels.map(ch => (
          <button
            key={ch}
            onClick={() => setActiveChannel(ch)}
            className={`px-3 py-1.5 text-xs rounded capitalize ${
              activeChannel === ch ? 'bg-emerald-700 text-white' : 'bg-slate-800 text-slate-400 hover:bg-slate-700'
            }`}
          >
            {ch}
          </button>
        ))}
      </div>

      {/* Analytics Cards */}
      {selectedSession && selectedDriverA && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {renderAnalyticsCard(analyticsA, `Driver A — ${drivers.find(d => d.id === selectedDriverA)?.code || 'N/A'}`)}
          {selectedDriverB && renderAnalyticsCard(analyticsB, `Driver B — ${drivers.find(d => d.id === selectedDriverB)?.code || 'N/A'}`)}
        </div>
      )}

      {/* Telemetry Trace */}
      {selectedSession && selectedDriverA && renderSparkline()}

      {/* Lap Table */}
      {selectedSession && selectedDriverA && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <div className="flex items-center space-x-2 mb-3">
            <BarChart3 className="w-4 h-4 text-slate-400" />
            <h3 className="text-sm font-medium text-slate-300">Lap Times</h3>
            <span className="text-xs text-slate-500">({laps.length} laps)</span>
          </div>
          {loading ? (
            <p className="text-sm text-slate-500">Loading...</p>
          ) : laps.length === 0 ? (
            <p className="text-sm text-slate-500">No lap data available for this session/driver combination. Ingest lap data first via Admin → Ingestion.</p>
          ) : (
            <div className="overflow-x-auto max-h-96 overflow-y-auto">
              <table className="w-full text-sm">
                <thead className="text-slate-400 border-b border-slate-800 sticky top-0 bg-slate-900">
                  <tr>
                    <th className="text-left py-2 pr-4">Lap</th>
                    <th className="text-left py-2 pr-4">Duration</th>
                    <th className="text-left py-2 pr-4">S1</th>
                    <th className="text-left py-2 pr-4">S2</th>
                    <th className="text-left py-2 pr-4">S3</th>
                    <th className="text-left py-2">Pit Out</th>
                  </tr>
                </thead>
                <tbody className="text-slate-200">
                  {laps.map(lap => (
                    <tr key={lap.id} className="border-b border-slate-800/50 hover:bg-slate-800/30">
                      <td className="py-1.5 pr-4 font-mono">{lap.lap_number}</td>
                      <td className="py-1.5 pr-4 font-mono">{formatDuration(lap.lap_duration)}</td>
                      <td className="py-1.5 pr-4 font-mono text-purple-400">{formatDuration(lap.sector_1_duration)}</td>
                      <td className="py-1.5 pr-4 font-mono text-blue-400">{formatDuration(lap.sector_2_duration)}</td>
                      <td className="py-1.5 pr-4 font-mono text-amber-400">{formatDuration(lap.sector_3_duration)}</td>
                      <td className="py-1.5">{lap.is_pit_out_lap ? '🔧' : ''}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {!selectedSession && (
        <div className="bg-slate-900/50 border border-slate-800 rounded-lg p-8 text-center">
          <Gauge className="w-12 h-12 text-slate-700 mx-auto mb-3" />
          <h3 className="text-lg text-slate-400 mb-1">Select a Session and Driver</h3>
          <p className="text-sm text-slate-500">Choose a session and driver to view telemetry data, lap times, and performance analytics.</p>
        </div>
      )}
    </div>
  );
}
