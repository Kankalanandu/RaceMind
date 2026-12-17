import { useEffect, useState } from 'react';
import {
  Activity,
  Flag,
  Layers,
  MapPin,
  Search,
  Timer
} from 'lucide-react';
import { api } from '../lib/api';
import EmptyState from '../components/ui/EmptyState';

interface CircuitSummary {
  id: number;
  name: string;
  location?: string;
  country?: string;
  length_meters?: number;
}

interface CircuitDetail {
  id: number;
  name: string;
  location?: string;
  country?: string;
  length_meters?: number;
  turns?: number | null;
  drs_zones?: number | null;
  elevation?: number | null;
  source?: string;
  data_quality_status?: string;
  races: Array<{
    id: number;
    round_number: number;
    name: string;
    date?: string;
    season_year?: number;
  }>;
  sessions_count: number;
  analytics: {
    lap_record?: {
      lap_duration: number;
      lap_number: number;
      driver_id: number;
      driver_code?: string;
      driver_name?: string;
    } | null;
    average_race_lap?: number | null;
    total_laps_recorded: number;
    pit_stops_count: number;
    avg_pit_duration?: number | null;
    avg_lane_duration?: number | null;
    tyre_compounds: Record<string, number>;
  };
}

function formatLapTime(seconds?: number | null): string {
  if (!seconds || seconds <= 0) return 'Not Available';
  const mins = Math.floor(seconds / 60);
  const secs = (seconds % 60).toFixed(3);
  if (mins > 0) {
    const paddedSecs = (seconds % 60) < 10 ? `0${secs}` : secs;
    return `${mins}:${paddedSecs}`;
  }
  return `${secs}s`;
}

import { PageHeader } from '../components/ui/Headers';
import { ProvenanceIndicator } from '../components/ui/DataIndicators';

// ... other imports stay the same (replaced below)

export default function Circuits() {
  const [circuits, setCircuits] = useState<CircuitSummary[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCircuitId, setSelectedCircuitId] = useState<number | null>(null);
  const [circuitDetail, setCircuitDetail] = useState<CircuitDetail | null>(null);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);

  useEffect(() => {
    api.get('/events/circuits')
      .then((res: any) => {
        const list = res.data || [];
        setCircuits(list);
        if (list.length > 0) {
          setSelectedCircuitId(list[0].id);
        }
      })
      .catch(console.error)
      .finally(() => setLoadingList(false));
  }, []);

  useEffect(() => {
    if (!selectedCircuitId) return;
    setLoadingDetail(true);
    api.get(`/events/circuits/${selectedCircuitId}`)
      .then((res: any) => {
        setCircuitDetail(res.data);
      })
      .catch(console.error)
      .finally(() => setLoadingDetail(false));
  }, [selectedCircuitId]);

  const filteredCircuits = circuits.filter(c => {
    const q = searchQuery.toLowerCase();
    return (
      c.name.toLowerCase().includes(q) ||
      (c.country && c.country.toLowerCase().includes(q)) ||
      (c.location && c.location.toLowerCase().includes(q))
    );
  });

  return (
    <div className="space-y-6">
      <PageHeader 
        title="Circuit Intelligence & Track Dynamics" 
        description="Canonical circuit specifications, historical Grand Prix association, and derived track dynamics."
      >
        <ProvenanceIndicator 
          type="observed" 
          description="Verified Database Records" 
        />
      </PageHeader>

      {/* Main Grid: Directory on Left, Profile & Analytics on Right */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        
        {/* Left Column: Circuit Search & Directory */}
        <div className="col-span-1 space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-sm space-y-3">
            <div className="relative">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="text"
                placeholder="Search circuits or country..."
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 text-slate-200 rounded-lg pl-9 pr-3 py-2 text-xs focus:ring-2 focus:ring-emerald-500 focus:outline-none"
              />
            </div>

            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex justify-between">
              <span>Circuits</span>
              <span>{filteredCircuits.length} venues</span>
            </div>

            <div className="space-y-1.5 max-h-[500px] overflow-y-auto pr-1">
              {loadingList ? (
                <div className="p-6 text-center text-slate-500 text-xs animate-pulse">Loading circuits...</div>
              ) : filteredCircuits.length > 0 ? (
                filteredCircuits.map(c => (
                  <button
                    key={c.id}
                    onClick={() => setSelectedCircuitId(c.id)}
                    className={`w-full text-left px-3.5 py-2.5 rounded-lg text-xs transition-all ${
                      selectedCircuitId === c.id
                        ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/40 font-medium'
                        : 'text-slate-300 hover:bg-slate-800/80 hover:text-slate-100 border border-transparent'
                    }`}
                  >
                    <div className="font-semibold text-slate-100 truncate">{c.name}</div>
                    <div className="text-[11px] text-slate-400 flex items-center justify-between mt-1">
                      <span>{c.location || 'Unknown'}, {c.country || 'Global'}</span>
                      {c.length_meters && <span>{(c.length_meters / 1000).toFixed(3)} km</span>}
                    </div>
                  </button>
                ))
              ) : (
                <div className="p-6 text-center text-slate-500 text-xs">No matching circuits found.</div>
              )}
            </div>
          </div>
        </div>

        {/* Right Columns: Profile, Track Specs, Historical Calendar, Analytics */}
        <div className="col-span-1 lg:col-span-3 space-y-6">
          {loadingDetail ? (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-12 text-center text-slate-400 animate-pulse">
              Loading circuit profile and track dynamics...
            </div>
          ) : circuitDetail ? (
            <>
              {/* Circuit Profile Header */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-sm">
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 border-b border-slate-800 pb-4 mb-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold uppercase tracking-wider px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400">
                        {circuitDetail.country || 'International'}
                      </span>
                      <span className="text-xs text-slate-400 flex items-center gap-1">
                        <MapPin className="w-3.5 h-3.5 text-emerald-400" />
                        {circuitDetail.location || 'Not Available'}
                      </span>
                    </div>
                    <h2 className="text-2xl font-bold text-slate-100 mt-1">{circuitDetail.name}</h2>
                  </div>

                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono px-2.5 py-1 rounded bg-slate-950 border border-slate-800 text-slate-300">
                      ID: #{circuitDetail.id}
                    </span>
                    <span className="text-xs px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                      {circuitDetail.data_quality_status || 'VERIFIED'}
                    </span>
                  </div>
                </div>

                {/* Track Technical Specifications (Strict Invariant: Nulls shown as 'Not Available') */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs bg-slate-950/60 p-4 rounded-lg border border-slate-800">
                  <div>
                    <span className="text-slate-500 block uppercase tracking-wider text-[10px]">Track Length</span>
                    <span className="font-semibold text-slate-100 text-sm">
                      {circuitDetail.length_meters
                        ? `${(circuitDetail.length_meters / 1000).toFixed(3)} km (${circuitDetail.length_meters} m)`
                        : 'Not Available'}
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-500 block uppercase tracking-wider text-[10px]">Turns Count</span>
                    <span className="font-semibold text-slate-100 text-sm">
                      {circuitDetail.turns !== null && circuitDetail.turns !== undefined
                        ? `${circuitDetail.turns} turns`
                        : 'Not Available'}
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-500 block uppercase tracking-wider text-[10px]">DRS Zones</span>
                    <span className="font-semibold text-slate-100 text-sm">
                      {circuitDetail.drs_zones !== null && circuitDetail.drs_zones !== undefined
                        ? `${circuitDetail.drs_zones} detection zones`
                        : 'Not Available'}
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-500 block uppercase tracking-wider text-[10px]">Elevation Change</span>
                    <span className="font-semibold text-slate-100 text-sm">
                      {circuitDetail.elevation !== null && circuitDetail.elevation !== undefined
                        ? `${circuitDetail.elevation} m`
                        : 'Not Available'}
                    </span>
                  </div>
                </div>
              </div>

              {/* Observed Lap Record Card */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <Timer className="w-4 h-4 text-emerald-400" />
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                      Observed Official Lap Record
                    </h3>
                  </div>
                  <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-400 font-mono">
                    OBSERVED TELEMETRY
                  </span>
                </div>

                {circuitDetail.analytics.lap_record ? (
                  <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-slate-950/70 p-4 rounded-lg border border-slate-800/80">
                    <div>
                      <div className="text-2xl font-bold font-mono text-emerald-400">
                        {formatLapTime(circuitDetail.analytics.lap_record.lap_duration)}
                      </div>
                      <div className="text-xs text-slate-400 mt-1">
                        Lap #{circuitDetail.analytics.lap_record.lap_number}
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="font-bold text-slate-200">
                        {circuitDetail.analytics.lap_record.driver_name || 'Official Driver'}
                      </div>
                      <span className="px-2 py-0.5 rounded text-xs font-mono font-bold bg-slate-800 text-slate-300 border border-slate-700">
                        {circuitDetail.analytics.lap_record.driver_code || 'F1'}
                      </span>
                    </div>
                  </div>
                ) : (
                  <div className="text-xs text-slate-500 italic p-4 bg-slate-950/40 rounded-lg border border-slate-800/60">
                    No official lap times recorded for this circuit yet. Run pipeline sync to ingest race laps.
                  </div>
                )}
              </div>

              {/* Derived Circuit Analytics Matrix */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Activity className="w-4 h-4 text-cyan-400" />
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                      Derived Circuit Dynamics
                    </h3>
                  </div>
                  <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 font-mono">
                    DERIVED ANALYTICS
                  </span>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                  <div className="bg-slate-950/60 p-3.5 rounded-lg border border-slate-800">
                    <div className="text-slate-500 text-xs">Average Race Pace</div>
                    <div className="text-base font-bold font-mono text-slate-100 mt-1">
                      {formatLapTime(circuitDetail.analytics.average_race_lap)}
                    </div>
                    <div className="text-[10px] text-slate-500 mt-0.5">Mean duration per lap</div>
                  </div>

                  <div className="bg-slate-950/60 p-3.5 rounded-lg border border-slate-800">
                    <div className="text-slate-500 text-xs">Pit Stationary Loss</div>
                    <div className="text-base font-bold font-mono text-slate-100 mt-1">
                      {circuitDetail.analytics.avg_pit_duration
                        ? `${circuitDetail.analytics.avg_pit_duration.toFixed(2)}s`
                        : 'Not Available'}
                    </div>
                    <div className="text-[10px] text-slate-500 mt-0.5">Mean box duration</div>
                  </div>

                  <div className="bg-slate-950/60 p-3.5 rounded-lg border border-slate-800">
                    <div className="text-slate-500 text-xs">Pit Lane Transit Delta</div>
                    <div className="text-base font-bold font-mono text-slate-100 mt-1">
                      {circuitDetail.analytics.avg_lane_duration
                        ? `${circuitDetail.analytics.avg_lane_duration.toFixed(2)}s`
                        : 'Not Available'}
                    </div>
                    <div className="text-[10px] text-slate-500 mt-0.5">Total pit lane loss</div>
                  </div>

                  <div className="bg-slate-950/60 p-3.5 rounded-lg border border-slate-800">
                    <div className="text-slate-500 text-xs">Total Laps Logged</div>
                    <div className="text-base font-bold font-mono text-slate-100 mt-1">
                      {circuitDetail.analytics.total_laps_recorded} laps
                    </div>
                    <div className="text-[10px] text-slate-500 mt-0.5">
                      {circuitDetail.analytics.pit_stops_count} pit stops
                    </div>
                  </div>
                </div>

                {/* Tyre Compound Utilization */}
                {Object.keys(circuitDetail.analytics.tyre_compounds).length > 0 && (
                  <div className="pt-2 border-t border-slate-800/80">
                    <div className="flex items-center gap-1.5 text-xs text-slate-400 mb-2">
                      <Layers className="w-3.5 h-3.5 text-amber-400" />
                      <span>Tyre Compound Utilization (Stints Run)</span>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(circuitDetail.analytics.tyre_compounds).map(([compound, count]) => {
                        const c = compound.toUpperCase();
                        const colorClass =
                          c === 'SOFT'
                            ? 'bg-red-500/20 text-red-300 border-red-500/30'
                            : c === 'MEDIUM'
                            ? 'bg-yellow-500/20 text-yellow-300 border-yellow-500/30'
                            : c === 'HARD'
                            ? 'bg-slate-200/20 text-slate-200 border-slate-300/30'
                            : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30';
                        return (
                          <div
                            key={compound}
                            className={`px-3 py-1.5 rounded-lg text-xs font-mono font-semibold border ${colorClass} flex items-center gap-2`}
                          >
                            <span>{c}</span>
                            <span className="opacity-75 font-normal">({count} stints)</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>

              {/* Historical Grand Prix Sessions Hosted */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-sm">
                <div className="p-4 border-b border-slate-800 flex justify-between items-center bg-slate-800/40">
                  <div className="flex items-center gap-2">
                    <Flag className="w-4 h-4 text-emerald-400" />
                    <h3 className="font-semibold text-slate-200 text-sm">
                      Associated Grand Prix Calendar
                    </h3>
                  </div>
                  <span className="text-xs text-slate-400 px-2 py-0.5 bg-slate-950 border border-slate-800 rounded">
                    {circuitDetail.races.length} Races Associated
                  </span>
                </div>

                {circuitDetail.races.length > 0 ? (
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs text-left">
                      <thead className="text-[11px] text-slate-400 uppercase bg-slate-950 border-b border-slate-800">
                        <tr>
                          <th className="px-4 py-3">Season</th>
                          <th className="px-4 py-3">Round</th>
                          <th className="px-4 py-3">Grand Prix Name</th>
                          <th className="px-4 py-3 text-right">Race Date</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800/50 font-mono">
                        {circuitDetail.races.map(r => (
                          <tr key={r.id} className="hover:bg-slate-800/30">
                            <td className="px-4 py-2.5 font-bold text-slate-200">
                              {r.season_year || 2024}
                            </td>
                            <td className="px-4 py-2.5 text-slate-400">Round {r.round_number}</td>
                            <td className="px-4 py-2.5 text-slate-200 font-sans font-medium">{r.name}</td>
                            <td className="px-4 py-2.5 text-right text-slate-400">
                              {r.date ? new Date(r.date).toLocaleDateString() : 'Not Available'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="p-8 text-center text-slate-500 text-xs">
                    No race sessions associated with this circuit in the database.
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="p-12">
              <EmptyState
                icon={Flag}
                title="Select a Circuit"
                description="Select a circuit from the directory to inspect track dynamics, lap records, and race calendar history."
              />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
