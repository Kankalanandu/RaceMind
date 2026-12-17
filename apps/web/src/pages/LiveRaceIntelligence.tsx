import { useState, useEffect } from 'react';
import { 
  Play, 
  Pause, 
  RotateCcw, 
  FastForward, 
  Flag, 
  ShieldAlert, 
  Gauge, 
  Thermometer, 
  Wind, 
  Activity, 
  AlertTriangle,
  Radio,
  Timer,
  Wifi,
  WifiOff
} from 'lucide-react';
import { api } from '../lib/api';
import { useLiveRaceStream } from '../hooks/useLiveRaceStream';

import { PageHeader } from '../components/ui/Headers';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { DataFreshnessIndicator } from '../components/ui/DataIndicators';
import { StatusIndicator } from '../components/ui/StatusIndicator';

export default function LiveRaceIntelligence() {
  const [sessions, setSessions] = useState<{ id: number; name: string }[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<number>(1);
  const [driver1, setDriver1] = useState<string>('VER');
  const [driver2, setDriver2] = useState<string>('LEC');
  const [isPlaying, setIsPlaying] = useState<boolean>(false);

  // Discover sessions
  useEffect(() => {
    async function loadSessions() {
      try {
        const seasonsRes = await api.get('/events/seasons');
        if (seasonsRes.data && seasonsRes.data.length > 0) {
          const seasonId = seasonsRes.data[0].id;
          const racesRes = await api.get(`/events/seasons/${seasonId}/races`);
          if (racesRes.data && racesRes.data.length > 0) {
            const raceId = racesRes.data[0].id;
            const sessionsRes = await api.get(`/events/races/${raceId}/sessions`);
            if (sessionsRes.data && sessionsRes.data.length > 0) {
              setSessions(sessionsRes.data);
              setSelectedSessionId(sessionsRes.data[0].id);
              return;
            }
          }
        }
        setSessions([{ id: 1, name: 'Grand Prix (Session 1)' }]);
        setSelectedSessionId(1);
      } catch {
        setSessions([{ id: 1, name: 'Grand Prix (Default)' }]);
        setSelectedSessionId(1);
      }
    }
    loadSessions();
  }, []);

  // Real-Time WebSocket Streaming with automatic HTTP polling fallback
  const {
    state,
    timingTower,
    raceControl,
    pitAlerts,
    telemetry,
    connectionStatus,
    freshnessMs,
    loading,
    stepForward,
    seekLap,
    resetReplay,
    refreshSnapshot,
  } = useLiveRaceStream({
    sessionId: selectedSessionId,
    driver1,
    driver2,
    isPlaying,
  });

  const handleStepForward = () => {
    stepForward();
  };

  const handleReset = () => {
    setIsPlaying(false);
    resetReplay();
  };

  const handleSeekLap = (lap: number) => {
    seekLap(lap);
  };

  const formatLapTime = (seconds: number | null) => {
    if (!seconds || seconds <= 0) return '-:--.---';
    const m = Math.floor(seconds / 60);
    const s = (seconds % 60).toFixed(3).padStart(6, '0');
    return `${m}:${s}`;
  };

  const getCompoundColor = (compound: string) => {
    const c = (compound || '').toUpperCase();
    if (c.includes('SOFT')) return 'bg-red-500/20 text-red-400 border-red-500/30';
    if (c.includes('HARD')) return 'bg-white/20 text-white border-white/30';
    if (c.includes('INTER')) return 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30';
    if (c.includes('WET')) return 'bg-blue-500/20 text-blue-400 border-blue-500/30';
    return 'bg-amber-500/20 text-amber-400 border-amber-500/30'; // Medium default
  };

  const getSectorBadge = (status: string) => {
    if (status === 'PURPLE') return <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-purple-900/60 text-purple-300 border border-purple-500/50">P</span>;
    if (status === 'GREEN') return <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-emerald-900/60 text-emerald-300 border border-emerald-500/50">G</span>;
    if (status === 'YELLOW') return <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-amber-900/60 text-amber-300 border border-amber-500/50">Y</span>;
    return <span className="px-1.5 py-0.5 rounded text-[10px] font-mono text-slate-600">-</span>;
  };

  // Telemetry SVG points generator
  const renderTelemetrySVG = () => {
    if (!telemetry || !telemetry.samples || telemetry.samples.length === 0) {
      return (
        <div className="h-44 flex items-center justify-center text-slate-500 text-sm">
          No telemetry stream available for selected drivers.
        </div>
      );
    }

    const width = 520;
    const height = 140;
    const padding = 20;

    const maxSpeed = 350;
    const minSpeed = 60;

    const pointsD1 = telemetry.samples.map((s, idx) => {
      const x = padding + (idx / (telemetry.samples.length - 1)) * (width - 2 * padding);
      const speed = s.driver_1_speed || minSpeed;
      const y = height - padding - ((speed - minSpeed) / (maxSpeed - minSpeed)) * (height - 2 * padding);
      return `${x},${y}`;
    }).join(' ');

    const pointsD2 = telemetry.samples.map((s, idx) => {
      const x = padding + (idx / (telemetry.samples.length - 1)) * (width - 2 * padding);
      const speed = s.driver_2_speed || minSpeed;
      const y = height - padding - ((speed - minSpeed) / (maxSpeed - minSpeed)) * (height - 2 * padding);
      return `${x},${y}`;
    }).join(' ');

    return (
      <div className="space-y-2">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-40 bg-slate-950/80 rounded border border-slate-800">
          {/* Grid lines */}
          <line x1={padding} y1={padding} x2={width - padding} y2={padding} stroke="#334155" strokeDasharray="3,3" />
          <line x1={padding} y1={height / 2} x2={width - padding} y2={height / 2} stroke="#334155" strokeDasharray="3,3" />
          <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} stroke="#334155" strokeDasharray="3,3" />

          {/* Speed curves */}
          <polyline points={pointsD1} fill="none" stroke="#06b6d4" strokeWidth="2" />
          <polyline points={pointsD2} fill="none" stroke="#f97316" strokeWidth="2" strokeDasharray="4,2" />
        </svg>

        <div className="flex justify-between items-center text-xs px-1 text-slate-400">
          <div className="flex items-center gap-2">
            <span className="inline-block w-3 h-0.5 bg-cyan-400"></span>
            <span className="font-semibold text-cyan-300">{driver1} Speed</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="inline-block w-3 h-0.5 bg-orange-500 border-b border-dashed border-orange-500"></span>
            <span className="font-semibold text-orange-400">{driver2} Speed</span>
          </div>
          <span className="text-slate-500">Track Distance: 0m → 5,412m</span>
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader 
        title="Live Race Intelligence" 
        description={`${state?.race_name || 'Grand Prix'} • ${state?.circuit_name || 'Circuit'} • Real-Time Strategy Telemetry`}
      >
        <div className="flex flex-col items-end gap-2">
          <div className="flex items-center gap-2">
            <Badge variant="secondary">MISSION CONTROL</Badge>
            <Badge variant="simulation">SIMULATION REPLAY</Badge>
            <Badge variant={
              connectionStatus === 'LIVE' ? 'success' :
              connectionStatus === 'POLLING FALLBACK' ? 'warning' :
              connectionStatus === 'CONNECTING' ? 'info' : 'destructive'
            } className="flex items-center gap-1.5">
              <StatusIndicator 
                status={
                  connectionStatus === 'LIVE' ? 'live' :
                  connectionStatus === 'POLLING FALLBACK' ? 'stale' :
                  connectionStatus === 'CONNECTING' ? 'paused' : 'offline'
                } 
                pulse={connectionStatus === 'LIVE' || connectionStatus === 'CONNECTING'} 
              />
              {connectionStatus === 'LIVE' ? (
                <span className="flex items-center gap-1"><Wifi className="h-3 w-3" /> STREAM LIVE</span>
              ) : connectionStatus === 'POLLING FALLBACK' ? (
                <span className="flex items-center gap-1"><WifiOff className="h-3 w-3" /> HTTP FALLBACK</span>
              ) : (
                connectionStatus
              )}
            </Badge>
          </div>
          {freshnessMs !== null && (
            <DataFreshnessIndicator 
              isLive={connectionStatus === 'LIVE'} 
              timestamp={connectionStatus !== 'LIVE' ? new Date(new Date().getTime() - freshnessMs).toISOString() : undefined} 
            />
          )}
        </div>
      </PageHeader>

      {/* Session Selection & Track Status */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900 border border-slate-800 p-4 rounded-xl shadow-sm">
        <div className="flex items-center gap-2">
          <Radio className="h-4 w-4 text-emerald-400 animate-pulse" />
          <select
            className="bg-slate-950 border border-slate-800 text-sm text-slate-200 rounded-md px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-blue-500"
            value={selectedSessionId}
            onChange={(e) => setSelectedSessionId(Number(e.target.value))}
          >
            {sessions.map(s => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        </div>

          {/* Track Status Banner */}
          <div className={`px-4 py-1.5 rounded-lg font-bold text-sm flex items-center gap-2 border ${
            state?.track_status === 'SC' 
              ? 'bg-amber-500/20 text-amber-300 border-amber-500/40 animate-pulse'
              : state?.track_status === 'VSC'
              ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
              : state?.track_status === 'RED'
              ? 'bg-red-500/20 text-red-300 border-red-500/40'
              : state?.track_status === 'YELLOW'
              ? 'bg-yellow-500/20 text-yellow-300 border-yellow-500/40'
              : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
          }`}>
            <ShieldAlert className="h-4 w-4" />
            {state?.track_status === 'SC' ? 'SAFETY CAR' : state?.track_status === 'VSC' ? 'VSC ACTIVE' : state?.track_status === 'YELLOW' ? 'YELLOW FLAG' : 'TRACK CLEAR'}
          </div>
      </div>

      {/* Fallback Notice Banner */}
      {connectionStatus === 'POLLING FALLBACK' && (
        <div className="px-4 py-2.5 bg-amber-500/10 border border-amber-500/20 rounded-xl text-amber-400 text-xs flex items-center justify-between shadow-sm">
          <span className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-amber-400 shrink-0" />
            <span>
              <strong>Stream Notice:</strong> WebSocket stream temporarily degraded. Automated HTTP polling fallback is active (2.5s intervals). Auto-reconnecting in background...
            </span>
          </span>
          <button
            onClick={() => refreshSnapshot()}
            className="text-xs font-semibold px-2.5 py-1 bg-amber-500/20 hover:bg-amber-500/30 rounded border border-amber-500/30 text-amber-200 transition-colors"
          >
            Resync
          </button>
        </div>
      )}

      {/* Environmental & Replay Progress Strip */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {/* Lap Progress */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="flex items-center gap-1.5"><Timer className="h-3.5 w-3.5 text-blue-400" /> RACE PROGRESS</span>
            <span className="font-mono text-slate-200 font-semibold">{state?.current_lap || 0} / {state?.total_laps || 57} LAPS</span>
          </div>
          <div className="mt-3 w-full bg-slate-800 h-2 rounded-full overflow-hidden">
            <div 
              className="bg-blue-500 h-full transition-all duration-300"
              style={{ width: `${Math.min(100, (((state?.current_lap || 0) / (state?.total_laps || 57)) * 100))}%` }}
            />
          </div>
          <div className="mt-2 text-[11px] text-slate-500 font-mono text-right">
            Elapsed: {Math.floor((state?.session_time_seconds || 0) / 60)}m {(state?.session_time_seconds || 0) % 60}s
          </div>
        </div>

        {/* Environmental Gauges */}
        <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl flex items-center justify-around">
          <div className="flex items-center gap-2">
            <Thermometer className="h-5 w-5 text-red-400" />
            <div>
              <div className="text-xs text-slate-400">Track Temp</div>
              <div className="text-lg font-bold text-slate-100 font-mono">{state?.track_temp || 38.2}°C</div>
            </div>
          </div>
          <div className="h-8 w-px bg-slate-800" />
          <div className="flex items-center gap-2">
            <Wind className="h-5 w-5 text-cyan-400" />
            <div>
              <div className="text-xs text-slate-400">Air Temp</div>
              <div className="text-lg font-bold text-slate-100 font-mono">{state?.air_temp || 24.5}°C</div>
            </div>
          </div>
        </div>

        {/* Replay Controls */}
        <div className="col-span-1 md:col-span-2 bg-slate-900 border border-slate-800 p-4 rounded-xl flex items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Button
              onClick={() => setIsPlaying(!isPlaying)}
              variant={isPlaying ? "destructive" : "default"}
              size="sm"
              className="flex items-center gap-1.5"
            >
              {isPlaying ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
              {isPlaying ? 'Pause' : 'Live Sync'}
            </Button>

            <Button
              onClick={handleStepForward}
              disabled={isPlaying}
              variant="secondary"
              size="sm"
              title="Advance 1 Lap"
            >
              <FastForward className="h-4 w-4 mr-1" />
              Step Lap
            </Button>

            <Button
              onClick={handleReset}
              variant="outline"
              size="sm"
              title="Reset to Lap 1"
            >
              <RotateCcw className="h-4 w-4" />
            </Button>
          </div>

          {/* Lap Scrubber */}
          <div className="flex-1 flex items-center gap-2">
            <span className="text-xs text-slate-400 whitespace-nowrap">Seek:</span>
            <input
              type="range"
              min={1}
              max={state?.total_laps || 57}
              value={state?.current_lap || 1}
              onChange={(e) => handleSeekLap(Number(e.target.value))}
              className="w-full accent-blue-500 cursor-pointer"
            />
            <span className="text-xs font-mono text-slate-300 w-8 text-right">L{state?.current_lap || 1}</span>
          </div>
        </div>
      </div>

      {/* Main Grid: Timing Tower & Telemetry/Strategy Hub */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Timing Tower (7 Cols) */}
        <div className="lg:col-span-7 space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-md">
            <div className="p-4 border-b border-slate-800 flex justify-between items-center bg-slate-950/50">
              <div className="flex items-center gap-2">
                <Flag className="h-4 w-4 text-blue-400" />
                <h2 className="font-semibold text-slate-100 text-sm">Official Timing Tower</h2>
              </div>
              <span className="text-xs font-mono text-slate-400">
                Laps: {state?.current_lap || 0} • {timingTower.length} Drivers Tracked
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="text-[11px] text-slate-400 uppercase bg-slate-950 border-b border-slate-800/80">
                  <tr>
                    <th className="px-3 py-2.5 text-center">POS</th>
                    <th className="px-3 py-2.5">DRIVER</th>
                    <th className="px-2 py-2.5 text-right">GAP</th>
                    <th className="px-2 py-2.5 text-right">INTERVAL</th>
                    <th className="px-2 py-2.5 text-center">SECTORS</th>
                    <th className="px-2 py-2.5 text-center">TYRE</th>
                    <th className="px-2 py-2.5 text-center">PITS</th>
                    <th className="px-3 py-2.5 text-right">LAST LAP</th>
                    <th className="px-3 py-2.5 text-right">BEST</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/50">
                  {loading ? (
                    <tr>
                      <td colSpan={9} className="py-8 text-center text-slate-500">
                        Compiling live timing data...
                      </td>
                    </tr>
                  ) : timingTower.length === 0 ? (
                    <tr>
                      <td colSpan={9} className="py-8 text-center text-slate-500">
                        No timing tower entries found for this session.
                      </td>
                    </tr>
                  ) : (
                    timingTower.map((row) => {
                      const isDrsWindow = row.interval_to_ahead !== null && row.interval_to_ahead > 0 && row.interval_to_ahead <= 1.0;
                      return (
                        <tr 
                          key={row.driver_id} 
                          className={`hover:bg-slate-800/40 transition-colors ${
                            row.position === 1 ? 'bg-blue-950/20' : ''
                          }`}
                        >
                          <td className="px-3 py-2 font-mono font-bold text-center text-slate-300">
                            {row.position}
                          </td>
                          <td className="px-3 py-2">
                            <div className="flex items-center gap-2">
                              <span className="font-bold text-slate-100 font-mono text-sm">{row.driver_code}</span>
                              <span className="text-slate-400 truncate max-w-[110px]">{row.driver_name}</span>
                              {isDrsWindow && (
                                <span className="px-1.5 py-0.2 rounded text-[9px] font-bold bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 animate-pulse">
                                  DRS
                                </span>
                              )}
                            </div>
                            <div className="text-[10px] text-slate-500 truncate">{row.constructor_name}</div>
                          </td>
                          <td className="px-2 py-2 text-right font-mono font-medium text-slate-300">
                            {row.position === 1 ? (
                              <span className="text-blue-400 font-bold">LEADER</span>
                            ) : row.gap_to_leader !== null ? (
                              `+${row.gap_to_leader.toFixed(3)}s`
                            ) : '-'}
                          </td>
                          <td className="px-2 py-2 text-right font-mono">
                            {row.position === 1 ? (
                              <span className="text-slate-600">-</span>
                            ) : row.interval_to_ahead !== null ? (
                              <span className={isDrsWindow ? 'text-amber-400 font-bold' : 'text-slate-400'}>
                                +{row.interval_to_ahead.toFixed(3)}s
                              </span>
                            ) : '-'}
                          </td>
                          <td className="px-2 py-2 text-center">
                            <div className="flex items-center justify-center gap-1">
                              {getSectorBadge(row.s1_status)}
                              {getSectorBadge(row.s2_status)}
                              {getSectorBadge(row.s3_status)}
                            </div>
                          </td>
                          <td className="px-2 py-2 text-center">
                            <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border ${getCompoundColor(row.current_compound)}`}>
                              {row.current_compound?.[0] || 'M'} <span className="opacity-80">({row.tyre_age}L)</span>
                            </span>
                          </td>
                          <td className="px-2 py-2 text-center font-mono text-slate-400">
                            {row.pit_stops}
                          </td>
                          <td className="px-3 py-2 text-right font-mono text-slate-300">
                            {formatLapTime(row.last_lap_time)}
                          </td>
                          <td className="px-3 py-2 text-right font-mono text-emerald-400 font-semibold">
                            {formatLapTime(row.best_lap_time)}
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Right Column: Telemetry Comparison & Pit Strategy Hub (5 Cols) */}
        <div className="lg:col-span-5 space-y-4">
          {/* Head to Head Telemetry */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-md">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-cyan-400" />
                <h3 className="font-semibold text-slate-100 text-sm">Telemetry Head-to-Head</h3>
              </div>
              <div className="flex items-center gap-2">
                <select
                  className="bg-slate-950 border border-slate-800 rounded px-2 py-1 text-xs text-cyan-400 font-mono font-bold"
                  value={driver1}
                  onChange={(e) => setDriver1(e.target.value)}
                >
                  {timingTower.map(d => (
                    <option key={d.driver_code} value={d.driver_code}>{d.driver_code}</option>
                  ))}
                </select>
                <span className="text-xs text-slate-500 font-bold">VS</span>
                <select
                  className="bg-slate-950 border border-slate-800 rounded px-2 py-1 text-xs text-orange-400 font-mono font-bold"
                  value={driver2}
                  onChange={(e) => setDriver2(e.target.value)}
                >
                  {timingTower.filter(d => d.driver_code !== driver1).map(d => (
                    <option key={d.driver_code} value={d.driver_code}>{d.driver_code}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="pt-3">
              {renderTelemetrySVG()}
            </div>
          </div>

          {/* Live Pit Window & Undercut Intelligence */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-md">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Gauge className="h-4 w-4 text-amber-400" />
                <h3 className="font-semibold text-slate-100 text-sm">Pit Window & Undercut Radar</h3>
              </div>
              <span className="text-[11px] text-slate-500 font-mono">Pit Loss: ~21.5s</span>
            </div>

            <div className="pt-3 space-y-3">
              {pitAlerts.length === 0 ? (
                <div className="text-xs text-slate-500 text-center py-4">No active pit window alerts for lead cars.</div>
              ) : (
                pitAlerts.map((alert) => (
                  <div key={alert.driver_code} className="bg-slate-950/60 p-3 rounded-lg border border-slate-800/80">
                    <div className="flex justify-between items-center">
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-bold text-slate-100 text-sm">{alert.driver_code}</span>
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          alert.pit_window_status === 'OPEN' 
                            ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                            : alert.pit_window_status === 'CLOSED'
                            ? 'bg-slate-700/30 text-slate-400'
                            : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                        }`}>
                          WINDOW {alert.pit_window_status}
                        </span>
                      </div>
                      <span className="text-xs text-slate-400 font-mono">
                        Target Lap: <strong className="text-slate-200">{alert.recommended_lap}</strong>
                      </span>
                    </div>

                    {alert.undercut_threats.length > 0 && (
                      <div className="mt-2.5 pt-2 border-t border-slate-800/60 space-y-1">
                        {alert.undercut_threats.map(threat => (
                          <div key={threat.driver_code} className="flex items-center justify-between text-xs">
                            <span className="flex items-center gap-1.5 text-amber-400 font-medium">
                              <AlertTriangle className="h-3 w-3 text-amber-400" />
                              Undercut Risk: <strong className="text-slate-200">{threat.driver_code}</strong> ({threat.gap_seconds}s)
                            </span>
                            <span className="text-[11px] font-mono text-emerald-400">
                              Gain: +{threat.projected_gain_seconds}s
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Race Control Feed */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-md">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-red-400" />
                <h3 className="font-semibold text-slate-100 text-sm">Race Control Ticker</h3>
              </div>
              <span className="text-[11px] text-slate-500">Active Notices</span>
            </div>

            <div className="pt-3 max-h-48 overflow-y-auto space-y-2 pr-1">
              {raceControl.length === 0 ? (
                <div className="text-xs text-slate-500 text-center py-4">No race control incidents recorded.</div>
              ) : (
                raceControl.map((item) => (
                  <div key={item.id} className="p-2 rounded bg-slate-950/40 border border-slate-800/60 flex items-start gap-2.5 text-xs">
                    <span className="font-mono text-[10px] text-slate-500 whitespace-nowrap mt-0.5">
                      {item.lap_number ? `L${item.lap_number}` : 'INC'}
                    </span>
                    <div className="flex-1">
                      <div className="text-slate-300">{item.message}</div>
                      <div className="text-[10px] text-slate-500 capitalize">{item.category}</div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
