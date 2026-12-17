import { useState, useEffect } from 'react';
import { Crosshair, Flag, Timer, Wrench, AlertTriangle } from 'lucide-react';

import { getApiBaseUrl } from '../lib/env';

const API_BASE = getApiBaseUrl();
const getAuthHeaders = () => ({ Authorization: `Bearer ${localStorage.getItem('token')}`, 'Content-Type': 'application/json' });

interface StrategyEvent {
  event_type: 'STINT_START' | 'PIT_STOP' | 'RACE_CONTROL' | 'LAP';
  lap_number: number | null;
  timestamp: string | null;
  description: string;
  detail: Record<string, unknown> | null;
}

interface StrategyTimeline {
  session_id: number;
  driver_id: number;
  events: StrategyEvent[];
  total_laps: number;
  total_pit_stops: number;
  total_stints: number;
}

interface StintRecord {
  id: number;
  session_id: number;
  driver_id: number;
  stint_number: number;
  compound: string | null;
  lap_start: number;
  lap_end: number;
  tyre_age_at_start: number | null;
}

interface PitStopRecord {
  id: number;
  session_id: number;
  driver_id: number;
  lap_number: number;
  pit_duration: number | null;
  lane_duration: number | null;
}

interface SessionOption {
  id: number;
  name: string;
}

interface DriverOption {
  id: number;
  code: string;
  first_name: string;
  last_name: string;
}

const compoundColors: Record<string, string> = {
  SOFT: 'text-red-400 bg-red-900/20 border-red-800',
  MEDIUM: 'text-yellow-400 bg-yellow-900/20 border-yellow-800',
  HARD: 'text-slate-300 bg-slate-800/50 border-slate-700',
  INTERMEDIATE: 'text-green-400 bg-green-900/20 border-green-800',
  WET: 'text-blue-400 bg-blue-900/20 border-blue-800',
  UNKNOWN: 'text-slate-500 bg-slate-800/30 border-slate-700',
};

const eventIcons: Record<string, React.ReactNode> = {
  STINT_START: <Flag className="w-4 h-4 text-emerald-400" />,
  PIT_STOP: <Wrench className="w-4 h-4 text-amber-400" />,
  RACE_CONTROL: <AlertTriangle className="w-4 h-4 text-red-400" />,
  LAP: <Timer className="w-4 h-4 text-slate-400" />,
};

import { PageHeader } from '../components/ui/Headers';
import { ProvenanceIndicator } from '../components/ui/DataIndicators';

// ... other imports

export default function Strategy() {
  const [sessions, setSessions] = useState<SessionOption[]>([]);
  const [drivers, setDrivers] = useState<DriverOption[]>([]);
  const [selectedSession, setSelectedSession] = useState<number | null>(null);
  const [selectedDriver, setSelectedDriver] = useState<number | null>(null);
  const [timeline, setTimeline] = useState<StrategyTimeline | null>(null);
  const [stints, setStints] = useState<StintRecord[]>([]);
  const [pitStops, setPitStops] = useState<PitStopRecord[]>([]);
  const [loading, setLoading] = useState(false);




  useEffect(() => {
    fetch(`${API_BASE}/events/sessions`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : [])
      .then(data => setSessions(Array.isArray(data) ? data : []))
      .catch(() => setSessions([]));
  }, []);

  useEffect(() => {
    fetch(`${API_BASE}/drivers`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : [])
      .then(data => setDrivers(Array.isArray(data) ? data : []))
      .catch(() => setDrivers([]));
  }, []);

  // Load strategy timeline
  useEffect(() => {
    if (!selectedSession || !selectedDriver) { setTimeline(null); return; }
    setLoading(true);
    fetch(`${API_BASE}/strategy/sessions/${selectedSession}/drivers/${selectedDriver}/timeline`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : null)
      .then(data => { setTimeline(data); setLoading(false); })
      .catch(() => { setTimeline(null); setLoading(false); });
  }, [selectedSession, selectedDriver]);

  // Load stints
  useEffect(() => {
    if (!selectedSession || !selectedDriver) { setStints([]); return; }
    fetch(`${API_BASE}/telemetry/sessions/${selectedSession}/stints?driver_id=${selectedDriver}`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : [])
      .then(data => setStints(Array.isArray(data) ? data : []))
      .catch(() => setStints([]));
  }, [selectedSession, selectedDriver]);

  // Load pit stops
  useEffect(() => {
    if (!selectedSession || !selectedDriver) { setPitStops([]); return; }
    fetch(`${API_BASE}/telemetry/sessions/${selectedSession}/pit-stops?driver_id=${selectedDriver}`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : [])
      .then(data => setPitStops(Array.isArray(data) ? data : []))
      .catch(() => setPitStops([]));
  }, [selectedSession, selectedDriver]);

  const getCompoundClass = (compound: string | null) => compoundColors[compound || 'UNKNOWN'] || compoundColors['UNKNOWN'];

  return (
    <div className="space-y-6">
      <PageHeader 
        title="Race Strategy" 
        description="Analyze tyre stints, pit stop execution, and race control events."
      >
        <ProvenanceIndicator 
          type="observed" 
        />
      </PageHeader>

      {/* Selectors */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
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
          <label className="text-sm text-slate-400 block mb-1">Driver</label>
          <select
            className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm text-slate-200"
            value={selectedDriver ?? ''}
            onChange={(e) => setSelectedDriver(e.target.value ? Number(e.target.value) : null)}
          >
            <option value="">Select Driver...</option>
            {drivers.map(d => <option key={d.id} value={d.id}>{d.code} — {d.first_name} {d.last_name}</option>)}
          </select>
        </div>
      </div>

      {/* Summary Cards */}
      {timeline && (
        <div className="grid grid-cols-3 gap-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 text-center">
            <p className="text-xs text-slate-500">Total Laps</p>
            <p className="text-2xl font-bold text-slate-100">{timeline.total_laps}</p>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 text-center">
            <p className="text-xs text-slate-500">Pit Stops</p>
            <p className="text-2xl font-bold text-amber-400">{timeline.total_pit_stops}</p>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 text-center">
            <p className="text-xs text-slate-500">Stints</p>
            <p className="text-2xl font-bold text-emerald-400">{timeline.total_stints}</p>
          </div>
        </div>
      )}

      {/* Stint Visualization */}
      {stints.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <h3 className="text-sm font-medium text-slate-300 mb-3">Tyre Stints</h3>
          <div className="flex gap-1">
            {stints.map(stint => {
              const length = stint.lap_end - stint.lap_start + 1;
              const totalLaps = timeline?.total_laps || stints[stints.length - 1]?.lap_end || 1;
              const widthPct = Math.max((length / totalLaps) * 100, 8);
              return (
                <div
                  key={stint.id}
                  className={`border rounded px-2 py-2 text-center ${getCompoundClass(stint.compound)}`}
                  style={{ width: `${widthPct}%`, minWidth: '60px' }}
                >
                  <p className="text-xs font-bold">{stint.compound || '?'}</p>
                  <p className="text-xs opacity-70">L{stint.lap_start}–L{stint.lap_end}</p>
                  <p className="text-xs opacity-50">{length} laps</p>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Pit Stops Table */}
      {pitStops.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <h3 className="text-sm font-medium text-slate-300 mb-3">Pit Stops</h3>
          <table className="w-full text-sm">
            <thead className="text-slate-400 border-b border-slate-800">
              <tr>
                <th className="text-left py-2 pr-4">Stop</th>
                <th className="text-left py-2 pr-4">Lap</th>
                <th className="text-left py-2 pr-4">Pit Duration</th>
                <th className="text-left py-2">Lane Duration</th>
              </tr>
            </thead>
            <tbody className="text-slate-200">
              {pitStops.map((pit, idx) => (
                <tr key={pit.id} className="border-b border-slate-800/50">
                  <td className="py-1.5 pr-4">{idx + 1}</td>
                  <td className="py-1.5 pr-4 font-mono">{pit.lap_number}</td>
                  <td className="py-1.5 pr-4 font-mono text-amber-400">
                    {pit.pit_duration !== null ? `${pit.pit_duration.toFixed(1)}s` : '—'}
                  </td>
                  <td className="py-1.5 font-mono text-blue-400">
                    {pit.lane_duration !== null ? `${pit.lane_duration.toFixed(1)}s` : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Strategy Timeline */}
      {timeline && timeline.events.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <h3 className="text-sm font-medium text-slate-300 mb-3">Strategy Timeline</h3>
          <div className="space-y-1">
            {timeline.events.map((event, idx) => (
              <div key={idx} className="flex items-start space-x-3 py-1.5 border-b border-slate-800/30 last:border-0">
                <div className="mt-0.5">{eventIcons[event.event_type] || <Timer className="w-4 h-4 text-slate-500" />}</div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-slate-200">{event.description}</p>
                  <div className="flex items-center space-x-3 mt-0.5">
                    {event.lap_number !== null && (
                      <span className="text-xs text-slate-500">Lap {event.lap_number}</span>
                    )}
                    <span className="text-xs text-slate-600 uppercase">{event.event_type.replace('_', ' ')}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {loading && (
        <div className="text-center py-8">
          <p className="text-sm text-slate-500">Loading strategy data...</p>
        </div>
      )}

      {!selectedSession && (
        <div className="bg-slate-900/50 border border-slate-800 rounded-lg p-8 text-center">
          <Crosshair className="w-12 h-12 text-slate-700 mx-auto mb-3" />
          <h3 className="text-lg text-slate-400 mb-1">Select a Session and Driver</h3>
          <p className="text-sm text-slate-500">Choose a session and driver to view their race strategy timeline, tyre stints, and pit stops.</p>
          <p className="text-xs text-slate-600 mt-2">All displayed data represents observed events — no predictions or simulated alternatives.</p>
        </div>
      )}

      {selectedSession && selectedDriver && !loading && timeline && timeline.events.length === 0 && stints.length === 0 && pitStops.length === 0 && (
        <div className="bg-slate-900/50 border border-slate-800 rounded-lg p-8 text-center">
          <AlertTriangle className="w-8 h-8 text-slate-700 mx-auto mb-3" />
          <h3 className="text-lg text-slate-400 mb-1">No Strategy Data</h3>
          <p className="text-sm text-slate-500">No stints, pit stops, or race control events found for this session/driver.</p>
          <p className="text-xs text-slate-600 mt-1">Use Admin → Ingestion to import data from a provider first.</p>
        </div>
      )}
    </div>
  );
}
