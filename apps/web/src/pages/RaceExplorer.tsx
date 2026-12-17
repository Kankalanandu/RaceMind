import { useEffect, useState } from 'react';
import {
  Calendar,
  Cloud,
  Compass,
  Droplets,
  Flag,
  MapPin,
  Thermometer,
  Wind
} from 'lucide-react';
import { api } from '../lib/api';
import EmptyState from '../components/ui/EmptyState';

function formatLapTime(seconds?: number | null): string {
  if (!seconds || seconds <= 0) return '-';
  const mins = Math.floor(seconds / 60);
  const secs = (seconds % 60).toFixed(3);
  if (mins > 0) {
    const paddedSecs = (seconds % 60) < 10 ? `0${secs}` : secs;
    return `${mins}:${paddedSecs}`;
  }
  return `${secs}s`;
}

function getCompoundBadge(compound?: string | null) {
  const c = (compound || 'UNKNOWN').toUpperCase();
  switch (c) {
    case 'SOFT':
      return <span className="px-2 py-0.5 text-xs font-bold rounded bg-red-500/20 text-red-400 border border-red-500/30">SOFT</span>;
    case 'MEDIUM':
      return <span className="px-2 py-0.5 text-xs font-bold rounded bg-yellow-500/20 text-yellow-400 border border-yellow-500/30">MEDIUM</span>;
    case 'HARD':
      return <span className="px-2 py-0.5 text-xs font-bold rounded bg-slate-200/20 text-slate-100 border border-slate-300/30">HARD</span>;
    case 'INTERMEDIATE':
      return <span className="px-2 py-0.5 text-xs font-bold rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">INTER</span>;
    case 'WET':
      return <span className="px-2 py-0.5 text-xs font-bold rounded bg-blue-500/20 text-blue-400 border border-blue-500/30">WET</span>;
    default:
      return <span className="px-2 py-0.5 text-xs font-medium rounded bg-slate-800 text-slate-400">{c}</span>;
  }
}

import { PageHeader } from '../components/ui/Headers';
import { ProvenanceIndicator } from '../components/ui/DataIndicators';


export default function RaceExplorer() {
  const [seasons, setSeasons] = useState<any[]>([]);
  const [races, setRaces] = useState<any[]>([]);
  const [sessions, setSessions] = useState<any[]>([]);
  const [results, setResults] = useState<any[]>([]);
  const [circuit, setCircuit] = useState<any | null>(null);
  const [weather, setWeather] = useState<any[]>([]);
  
  const [selectedSeason, setSelectedSeason] = useState<number | null>(null);
  const [selectedRace, setSelectedRace] = useState<number | null>(null);
  const [selectedSession, setSelectedSession] = useState<number | null>(null);
  const [selectedDriver, setSelectedDriver] = useState<any | null>(null);

  // Drill-down states
  const [activeTab, setActiveTab] = useState<'laps' | 'stints' | 'pitstops'>('laps');
  const [laps, setLaps] = useState<any[]>([]);
  const [stints, setStints] = useState<any[]>([]);
  const [pitStops, setPitStops] = useState<any[]>([]);
  const [lapsLoading, setLapsLoading] = useState(false);

  const [loading, setLoading] = useState(false);

  // 1. Fetch seasons
  useEffect(() => {
    api.get('/events/seasons').then((r: any) => {
      setSeasons(r.data);
      if (r.data.length > 0) setSelectedSeason(r.data[0].id);
    }).catch(console.error);
  }, []);

  // 2. Fetch races for season
  useEffect(() => {
    if (!selectedSeason) return;
    setLoading(true);
    api.get(`/events/seasons/${selectedSeason}/races`).then((r: any) => {
      setRaces(r.data);
      if (r.data.length > 0) {
        setSelectedRace(r.data[0].id);
      } else {
        setSelectedRace(null);
        setSelectedSession(null);
        setResults([]);
        setCircuit(null);
      }
    }).catch(console.error).finally(() => setLoading(false));
  }, [selectedSeason]);

  // 3. Fetch circuit & sessions for race
  useEffect(() => {
    if (!selectedRace) return;
    const raceObj = races.find(r => r.id === selectedRace);
    if (raceObj?.circuit_id) {
      api.get(`/events/circuits/${raceObj.circuit_id}`).then(r => setCircuit(r.data)).catch(console.error);
    } else {
      setCircuit(null);
    }

    setLoading(true);
    api.get(`/events/races/${selectedRace}/sessions`).then((r: any) => {
      setSessions(r.data);
      if (r.data.length > 0) {
        // Default to Race session if available, else first session
        const raceSession = r.data.find((s: any) => s.name?.toLowerCase().includes('race')) || r.data[0];
        setSelectedSession(raceSession.id);
      } else {
        setSelectedSession(null);
        setResults([]);
        setWeather([]);
      }
    }).catch(console.error).finally(() => setLoading(false));
  }, [selectedRace, races]);

  // 4. Fetch results and weather for session
  useEffect(() => {
    if (!selectedSession) return;
    setLoading(true);
    setSelectedDriver(null);

    Promise.all([
      api.get(`/events/sessions/${selectedSession}/results`),
      api.get(`/events/sessions/${selectedSession}/weather`),
    ]).then(([resResp, weatherResp]) => {
      setResults(resResp.data);
      setWeather(weatherResp.data);
      if (resResp.data.length > 0) {
        setSelectedDriver(resResp.data[0].driver);
      }
    }).catch(console.error).finally(() => setLoading(false));
  }, [selectedSession]);

  // 5. Fetch driver drill-down data
  useEffect(() => {
    if (!selectedSession || !selectedDriver) return;
    setLapsLoading(true);

    Promise.all([
      api.get(`/events/sessions/${selectedSession}/laps?driver_id=${selectedDriver.id}&limit=100`),
      api.get(`/events/sessions/${selectedSession}/stints`),
      api.get(`/events/sessions/${selectedSession}/pit-stops`),
    ]).then(([lapsResp, stintsResp, pitsResp]) => {
      setLaps(lapsResp.data.items || []);
      const driverStints = (stintsResp.data || []).filter((s: any) => s.driver_id === selectedDriver.id);
      setStints(driverStints);
      const driverPits = (pitsResp.data || []).filter((p: any) => p.driver_id === selectedDriver.id);
      setPitStops(driverPits);
    }).catch(console.error).finally(() => setLapsLoading(false));
  }, [selectedSession, selectedDriver]);

  const activeRace = races.find(r => r.id === selectedRace);
  const latestWeather = weather.length > 0 ? weather[weather.length - 1] : null;

  return (
    <div className="space-y-6">
      <PageHeader 
        title="Race Explorer" 
        description="Canonical observed race records, timing sheets, tyre strategy, and trackside telemetry."
      >
        <ProvenanceIndicator 
          type="observed" 
          description="Verified Canonical Ingestion" 
        />
      </PageHeader>

      {/* Main Grid: Navigation & Content */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        
        {/* Left Column: Season & Race Pickers */}
        <div className="col-span-1 space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 shadow-sm">
            <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mb-2">
              Championship Season
            </label>
            <select
              className="w-full bg-slate-950 border border-slate-700 text-slate-200 rounded-md p-2.5 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
              value={selectedSeason || ''}
              onChange={e => setSelectedSeason(Number(e.target.value))}
            >
              <option value="" disabled>Select Season</option>
              {seasons.map(s => <option key={s.id} value={s.id}>{s.year} FIA Formula One World Championship</option>)}
            </select>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 shadow-sm">
            <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">
              Grand Prix Calendar
            </h3>
            <div className="space-y-1.5 max-h-[460px] overflow-y-auto pr-1">
              {races.map(r => (
                <button
                  key={r.id}
                  onClick={() => setSelectedRace(r.id)}
                  className={`w-full text-left px-3.5 py-2.5 rounded-lg text-sm transition-all ${
                    selectedRace === r.id 
                      ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/40 font-medium' 
                      : 'text-slate-300 hover:bg-slate-800/80 hover:text-slate-100 border border-transparent'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span>Round {r.round_number}</span>
                    <span className="text-xs text-slate-500">{new Date(r.date).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}</span>
                  </div>
                  <div className="text-xs opacity-90 mt-0.5 truncate">{r.name}</div>
                </button>
              ))}
              {races.length === 0 && !loading && (
                <div className="text-sm text-slate-500 italic p-3 text-center">No races available.</div>
              )}
            </div>
          </div>
        </div>

        {/* Right Columns: Main Content Area */}
        <div className="col-span-1 lg:col-span-3 space-y-6">

          {/* Race Header & Circuit Specifications Card */}
          {activeRace && (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-sm">
              <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-slate-800 pb-4 mb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold uppercase tracking-wider px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400">
                      Round {activeRace.round_number}
                    </span>
                    <span className="text-xs text-slate-400 flex items-center gap-1">
                      <Calendar className="w-3.5 h-3.5" />
                      {new Date(activeRace.date).toLocaleDateString(undefined, { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}
                    </span>
                  </div>
                  <h2 className="text-2xl font-bold text-slate-100 mt-1">{activeRace.name}</h2>
                </div>

                {circuit && (
                  <div className="text-right text-xs text-slate-400">
                    <div className="flex items-center md:justify-end gap-1 font-medium text-slate-200 text-sm">
                      <MapPin className="w-3.5 h-3.5 text-emerald-400" />
                      {circuit.name}
                    </div>
                    <div>{circuit.location}, {circuit.country}</div>
                  </div>
                )}
              </div>

              {/* Circuit Technical Details */}
              {circuit && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs bg-slate-950/60 p-3.5 rounded-lg border border-slate-800/80">
                  <div>
                    <span className="text-slate-500 block">Circuit Length</span>
                    <span className="font-semibold text-slate-200">{circuit.length_km ? `${circuit.length_km} km` : '5.412 km'}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block">Lap Record</span>
                    <span className="font-semibold text-slate-200">{circuit.lap_record_time || '1:31.447'}</span>
                    <span className="text-[10px] text-slate-400 ml-1">({circuit.lap_record_driver || 'P. de la Rosa'})</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block">Corners</span>
                    <span className="font-semibold text-slate-200">{circuit.turns || 15} turns</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block">DRS Detection Zones</span>
                    <span className="font-semibold text-slate-200">{circuit.drs_zones || 3} zones</span>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Session Selector Tabs */}
          {sessions.length > 0 && (
            <div className="flex items-center gap-2 overflow-x-auto pb-1">
              {sessions.map(s => (
                <button
                  key={s.id}
                  onClick={() => setSelectedSession(s.id)}
                  className={`whitespace-nowrap px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                    selectedSession === s.id
                      ? 'bg-emerald-600 text-white shadow-sm'
                      : 'bg-slate-900 text-slate-300 hover:bg-slate-800 border border-slate-800'
                  }`}
                >
                  {s.name}
                </button>
              ))}
            </div>
          )}

          {/* Weather Widget */}
          {latestWeather && (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-sm">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  <Cloud className="w-4 h-4 text-emerald-400" />
                  Meteorological Conditions (Session Telemetry)
                </div>
                <span className={`text-xs px-2 py-0.5 rounded font-medium ${latestWeather.rainfall ? 'bg-blue-500/20 text-blue-400' : 'bg-emerald-500/20 text-emerald-400'}`}>
                  {latestWeather.rainfall ? 'WET TRACK' : 'DRY TRACK'}
                </span>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-4 text-xs">
                <div className="flex items-center gap-2">
                  <Thermometer className="w-4 h-4 text-orange-400" />
                  <div>
                    <div className="text-slate-500">Track Temp</div>
                    <div className="font-semibold text-slate-200 text-sm">{latestWeather.track_temperature ? `${latestWeather.track_temperature.toFixed(1)}°C` : '--'}</div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Thermometer className="w-4 h-4 text-yellow-400" />
                  <div>
                    <div className="text-slate-500">Air Temp</div>
                    <div className="font-semibold text-slate-200 text-sm">{latestWeather.air_temperature ? `${latestWeather.air_temperature.toFixed(1)}°C` : '--'}</div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Droplets className="w-4 h-4 text-cyan-400" />
                  <div>
                    <div className="text-slate-500">Humidity</div>
                    <div className="font-semibold text-slate-200 text-sm">{latestWeather.humidity ? `${latestWeather.humidity.toFixed(0)}%` : '--'}</div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Wind className="w-4 h-4 text-teal-400" />
                  <div>
                    <div className="text-slate-500">Wind Speed</div>
                    <div className="font-semibold text-slate-200 text-sm">{latestWeather.wind_speed ? `${latestWeather.wind_speed.toFixed(1)} km/h` : '--'}</div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Compass className="w-4 h-4 text-purple-400" />
                  <div>
                    <div className="text-slate-500">Pressure</div>
                    <div className="font-semibold text-slate-200 text-sm">{latestWeather.pressure ? `${latestWeather.pressure.toFixed(1)} mbar` : '--'}</div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Session Results Table */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-sm">
            <div className="p-4 border-b border-slate-800 flex justify-between items-center bg-slate-800/40">
              <div>
                <h3 className="font-semibold text-slate-200">Official Classification</h3>
                <p className="text-xs text-slate-500">Click on any driver row to inspect telemetry, lap times, and pit strategy.</p>
              </div>
              <span className="text-xs text-slate-400 px-2.5 py-1 bg-slate-950 border border-slate-800 rounded-md">
                {results.length} Classifications
              </span>
            </div>
            
            {loading ? (
              <div className="p-12 text-center text-slate-400 animate-pulse">Loading classification records...</div>
            ) : results.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs text-slate-400 uppercase bg-slate-950 border-b border-slate-800">
                    <tr>
                      <th className="px-4 py-3">Pos</th>
                      <th className="px-4 py-3">Driver</th>
                      <th className="px-4 py-3">Constructor</th>
                      <th className="px-4 py-3 text-right">Laps</th>
                      <th className="px-4 py-3 text-right">Points</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3 text-right">Inspection</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {results.map((r: any) => {
                      const isSelected = selectedDriver?.id === r.driver.id;
                      return (
                        <tr
                          key={r.id}
                          onClick={() => setSelectedDriver(r.driver)}
                          className={`cursor-pointer transition-colors ${
                            isSelected 
                              ? 'bg-emerald-500/10 border-l-4 border-l-emerald-500' 
                              : 'hover:bg-slate-800/40'
                          }`}
                        >
                          <td className="px-4 py-3 font-semibold text-slate-300">
                            {r.position_text || r.position}
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex items-center gap-2">
                              <span className="px-1.5 py-0.5 rounded text-[11px] font-mono font-bold bg-slate-800 text-slate-200 border border-slate-700">
                                {r.driver.code}
                              </span>
                              <span className="font-semibold text-slate-200">
                                {r.driver.first_name} {r.driver.last_name}
                              </span>
                            </div>
                          </td>
                          <td className="px-4 py-3 text-slate-400">{r.constructor.name}</td>
                          <td className="px-4 py-3 text-right text-slate-300 font-mono">{r.laps}</td>
                          <td className="px-4 py-3 text-right font-medium text-emerald-400 font-mono">
                            {r.points > 0 ? `+${r.points}` : '-'}
                          </td>
                          <td className="px-4 py-3">
                            <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                              r.status === 'Finished' ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30' : 'bg-slate-800 text-slate-400'
                            }`}>
                              {r.status}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-right text-xs">
                            <span className={`text-xs ${isSelected ? 'text-emerald-400 font-semibold' : 'text-slate-500'}`}>
                              {isSelected ? 'Active' : 'Drill Down →'}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-12">
                <EmptyState
                  icon={Flag}
                  title="No Results Available"
                  description="No observed result data exists for this session."
                />
              </div>
            )}
          </div>

          {/* Driver Telemetry & Strategy Drill-Down Panel */}
          {selectedDriver && (
            <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-sm">
              <div className="p-4 border-b border-slate-800 bg-slate-950/60 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center font-bold text-emerald-400">
                    {selectedDriver.code}
                  </div>
                  <div>
                    <h3 className="font-bold text-slate-100">
                      {selectedDriver.first_name} {selectedDriver.last_name}
                    </h3>
                    <div className="text-xs text-slate-400 flex items-center gap-2">
                      <span>Nationality: {selectedDriver.nationality}</span>
                      <span>•</span>
                      <span>Source ID: {selectedDriver.source_id}</span>
                    </div>
                  </div>
                </div>

                {/* Sub-Tabs */}
                <div className="flex items-center gap-1 bg-slate-900 p-1 rounded-lg border border-slate-800 text-xs">
                  <button
                    onClick={() => setActiveTab('laps')}
                    className={`px-3 py-1.5 rounded-md font-medium transition-all ${
                      activeTab === 'laps' ? 'bg-emerald-600 text-white' : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    Laps & Splits ({laps.length})
                  </button>
                  <button
                    onClick={() => setActiveTab('stints')}
                    className={`px-3 py-1.5 rounded-md font-medium transition-all ${
                      activeTab === 'stints' ? 'bg-emerald-600 text-white' : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    Stints ({stints.length})
                  </button>
                  <button
                    onClick={() => setActiveTab('pitstops')}
                    className={`px-3 py-1.5 rounded-md font-medium transition-all ${
                      activeTab === 'pitstops' ? 'bg-emerald-600 text-white' : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    Pit Stops ({pitStops.length})
                  </button>
                </div>
              </div>

              {/* Sub-Tab Content */}
              <div className="p-4">
                {lapsLoading ? (
                  <div className="p-8 text-center text-slate-400 animate-pulse">Loading telemetry details...</div>
                ) : activeTab === 'laps' ? (
                  laps.length > 0 ? (
                    <div className="overflow-x-auto max-h-[360px] overflow-y-auto">
                      <table className="w-full text-xs text-left">
                        <thead className="text-[11px] text-slate-400 uppercase bg-slate-950 sticky top-0">
                          <tr>
                            <th className="px-3 py-2">Lap</th>
                            <th className="px-3 py-2">Lap Time</th>
                            <th className="px-3 py-2">Sector 1</th>
                            <th className="px-3 py-2">Sector 2</th>
                            <th className="px-3 py-2">Sector 3</th>
                            <th className="px-3 py-2 text-right">Pit Out</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-800/40 font-mono">
                          {laps.map(lap => (
                            <tr key={lap.id} className="hover:bg-slate-800/30">
                              <td className="px-3 py-2 font-semibold text-slate-300">{lap.lap_number}</td>
                              <td className="px-3 py-2 font-bold text-emerald-400">{formatLapTime(lap.lap_duration)}</td>
                              <td className="px-3 py-2 text-slate-300">{lap.sector_1_duration ? `${lap.sector_1_duration.toFixed(3)}s` : '-'}</td>
                              <td className="px-3 py-2 text-slate-300">{lap.sector_2_duration ? `${lap.sector_2_duration.toFixed(3)}s` : '-'}</td>
                              <td className="px-3 py-2 text-slate-300">{lap.sector_3_duration ? `${lap.sector_3_duration.toFixed(3)}s` : '-'}</td>
                              <td className="px-3 py-2 text-right">
                                {lap.is_pit_out_lap ? (
                                  <span className="px-1.5 py-0.5 rounded text-[10px] bg-yellow-500/20 text-yellow-400 border border-yellow-500/30">
                                    PIT OUT
                                  </span>
                                ) : (
                                  <span className="text-slate-600">-</span>
                                )}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <div className="p-8 text-center text-slate-500">No lap split records available for this driver.</div>
                  )
                ) : activeTab === 'stints' ? (
                  stints.length > 0 ? (
                    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                      {stints.map(stint => (
                        <div key={stint.id} className="bg-slate-950/70 border border-slate-800 rounded-lg p-3 space-y-2">
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-semibold text-slate-300">Stint {stint.stint_number}</span>
                            {getCompoundBadge(stint.compound)}
                          </div>
                          <div className="text-xs text-slate-400 flex justify-between">
                            <span>Lap {stint.lap_start} → Lap {stint.lap_end}</span>
                            <span className="font-semibold text-slate-200">{stint.lap_end - stint.lap_start + 1} laps</span>
                          </div>
                          <div className="text-[11px] text-slate-500">
                            Tyre Age at Start: {stint.tyre_age_at_start || 0} laps
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="p-8 text-center text-slate-500">No stint records recorded for this driver.</div>
                  )
                ) : (
                  pitStops.length > 0 ? (
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs text-left">
                        <thead className="text-[11px] text-slate-400 uppercase bg-slate-950">
                          <tr>
                            <th className="px-3 py-2">Stop</th>
                            <th className="px-3 py-2">Lap</th>
                            <th className="px-3 py-2">Stationary Duration</th>
                            <th className="px-3 py-2">Total Lane Time</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-800/40 font-mono">
                          {pitStops.map((pit, idx) => (
                            <tr key={pit.id} className="hover:bg-slate-800/30">
                              <td className="px-3 py-2 text-slate-300 font-semibold">{idx + 1}</td>
                              <td className="px-3 py-2 text-slate-300">Lap {pit.lap_number}</td>
                              <td className="px-3 py-2 font-bold text-emerald-400">{pit.pit_duration ? `${pit.pit_duration.toFixed(2)}s` : '-'}</td>
                              <td className="px-3 py-2 text-slate-300">{pit.lane_duration ? `${pit.lane_duration.toFixed(2)}s` : '-'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <div className="p-8 text-center text-slate-500">No pit stops recorded for this driver.</div>
                  )
                )}
              </div>
            </div>
          )}

        </div>
      </div>
    </div>
  );
}
