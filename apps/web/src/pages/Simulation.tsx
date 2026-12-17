import { useState, useEffect, useMemo } from 'react';
import { Play, AlertOctagon, Zap, CheckCircle2, Activity, Grid, RefreshCw } from 'lucide-react';

import { getApiBaseUrl } from '../lib/env';

const API_BASE = getApiBaseUrl();

// --- Types ---
interface StintItem {
  stint_number: number;
  compound: string;
  lap_start: number;
  lap_end: number;
  tyre_age_at_start?: number;
}

interface PresetScenario {
  id: string;
  name: string;
  description: string;
  base_strategy: StintItem[];
  counterfactual_strategy: StintItem[];
  parameters: Record<string, unknown>;
}

interface LapProjection {
  lap_number: number;
  sim_compound: string;
  base_compound: string;
  sim_lap_time: number;
  base_lap_time: number;
  cumulative_delta: number;
  track_status: string;
}

interface SimulationResult {
  id: number;
  scenario_id: number;
  simulated_total_time: number;
  delta_to_baseline: number;
  simulated_finish_position: number;
  position_delta: number;
  outcome_verdict: string;
  lap_by_lap_projection: LapProjection[];
  summary: string;
}

interface MonteCarloJob {
  id: number;
  scenario_id: number;
  status: string;
  progress_percent: number;
  statistical_results?: Record<string, {
    mean_position: number;
    mean_total_time: number;
    position_distribution: Record<string, number>;
    dnf_count: number;
  }>;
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

import { PageHeader } from '../components/ui/Headers';
import { ProvenanceIndicator } from '../components/ui/DataIndicators';

// ... other imports

export default function Simulation() {
  const [activeTab, setActiveTab] = useState<'deterministic' | 'montecarlo'>('deterministic');

  const [sessions, setSessions] = useState<SessionOption[]>([]);
  const [drivers, setDrivers] = useState<DriverOption[]>([]);
  const [selectedSession, setSelectedSession] = useState<number | null>(null);
  const [selectedDriver, setSelectedDriver] = useState<number | null>(null);
  
  const token = localStorage.getItem('token');
  const headers = useMemo(() => ({ Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }), [token]);

  // Load basic data
  useEffect(() => {
    fetch(`${API_BASE}/events/sessions`, { headers })
      .then(r => r.ok ? r.json() : [])
      .then(data => {
        const list = Array.isArray(data) ? data : [];
        setSessions(list);
        if (list.length > 0) setSelectedSession((prev) => prev ?? list[0].id);
      })
      .catch(() => setSessions([]));
    fetch(`${API_BASE}/drivers`, { headers })
      .then(r => r.ok ? r.json() : [])
      .then(data => {
        const list = Array.isArray(data) ? data : [];
        setDrivers(list);
        if (list.length > 0) setSelectedDriver((prev) => prev ?? list[0].id);
      })
      .catch(() => setDrivers([]));
  }, [headers]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <PageHeader 
          title="Race Simulation Engine" 
          description="Evaluate alternative pit windows, tyre compounds, and generate stochastic multi-car outcomes."
        >
          <ProvenanceIndicator 
            type="simulation" 
            description="WHAT-IF / PROBABILITY" 
          />
        </PageHeader>

        {/* Global Selectors */}
        <div className="flex items-center space-x-3 mt-4 sm:mt-0">
          <select
            className="bg-slate-800 border border-slate-700 text-slate-200 text-sm rounded-lg px-3 py-2"
            value={selectedSession ?? ''}
            onChange={(e) => setSelectedSession(e.target.value ? Number(e.target.value) : null)}
          >
            {sessions.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex space-x-1 border-b border-slate-800">
        <button
          onClick={() => setActiveTab('deterministic')}
          className={`flex items-center space-x-2 px-4 py-2 border-b-2 text-sm font-semibold transition ${
            activeTab === 'deterministic' ? 'border-cyan-400 text-cyan-400' : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Zap className="w-4 h-4" />
          <span>Deterministic 1-Car (Baseline Delta)</span>
        </button>
        <button
          onClick={() => setActiveTab('montecarlo')}
          className={`flex items-center space-x-2 px-4 py-2 border-b-2 text-sm font-semibold transition ${
            activeTab === 'montecarlo' ? 'border-cyan-400 text-cyan-400' : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Activity className="w-4 h-4" />
          <span>Probabilistic Multi-Car (Monte Carlo)</span>
        </button>
      </div>

      {activeTab === 'deterministic' ? (
        <DeterministicTab
          selectedSession={selectedSession}
          selectedDriver={selectedDriver}
          setSelectedDriver={setSelectedDriver}
          drivers={drivers}
          headers={headers}
        />
      ) : (
        <MonteCarloTab
          selectedSession={selectedSession}
          drivers={drivers}
          headers={headers}
        />
      )}
    </div>
  );
}

// ==========================================
// DETERMINISTIC (1-CAR) TAB
// ==========================================
function DeterministicTab({ selectedSession, selectedDriver, setSelectedDriver, drivers, headers }: any) {
  const [presets, setPresets] = useState<PresetScenario[]>([]);
  const [scenarioName, setScenarioName] = useState('Counterfactual Undercut Attempt');
  const [baseStints, setBaseStints] = useState<StintItem[]>([
    { stint_number: 1, compound: 'MEDIUM', lap_start: 1, lap_end: 24 },
    { stint_number: 2, compound: 'HARD', lap_start: 25, lap_end: 52 },
  ]);
  const [counterfactualStints, setCounterfactualStints] = useState<StintItem[]>([
    { stint_number: 1, compound: 'MEDIUM', lap_start: 1, lap_end: 18 },
    { stint_number: 2, compound: 'HARD', lap_start: 19, lap_end: 52 },
  ]);
  const [simResult, setSimResult] = useState<SimulationResult | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!selectedSession || !selectedDriver) return;
    fetch(`${API_BASE}/simulations/sessions/${selectedSession}/drivers/${selectedDriver}/presets`, { headers })
      .then(r => r.ok ? r.json() : [])
      .then(data => setPresets(Array.isArray(data) ? data : []))
      .catch(() => setPresets([]));
  }, [selectedSession, selectedDriver, headers]);

  const handleApplyPreset = (p: PresetScenario) => {
    setScenarioName(p.name);
    setBaseStints(p.base_strategy);
    setCounterfactualStints(p.counterfactual_strategy);
    setSimResult(null);
  };

  const handleRunSimulation = async () => {
    if (!selectedSession || !selectedDriver) return;
    setLoading(true);
    try {
      const createRes = await fetch(`${API_BASE}/simulations/scenarios`, {
        method: 'POST',
        headers,
        body: JSON.stringify({
          name: scenarioName,
          session_id: selectedSession,
          driver_id: selectedDriver,
          base_strategy: baseStints,
          counterfactual_strategy: counterfactualStints,
        }),
      });
      if (!createRes.ok) throw new Error('Failed to create scenario');
      const scenario = await createRes.json();

      const runRes = await fetch(`${API_BASE}/simulations/scenarios/${scenario.id}/run`, {
        method: 'POST',
        headers,
      });
      if (!runRes.ok) throw new Error('Failed to execute simulation');
      const result = await runRes.json();
      setSimResult(result);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const renderDeltaChart = () => {
    if (!simResult?.lap_by_lap_projection?.length) return null;
    const laps = simResult.lap_by_lap_projection;
    const deltas = laps.map(l => l.cumulative_delta);
    const minDelta = Math.min(...deltas, 0);
    const maxDelta = Math.max(...deltas, 0);
    const range = (maxDelta - minDelta) || 1;
    const width = 800, height = 180;
    const step = width / (laps.length - 1 || 1);
    const zeroY = height - ((0 - minDelta) / range) * (height - 30) - 15;
    const points = laps.map((l, i) => {
      const x = i * step;
      const y = height - ((l.cumulative_delta - minDelta) / range) * (height - 30) - 15;
      return `${x},${y}`;
    }).join(' ');

    return (
      <div className="bg-slate-900 border border-slate-800 rounded-lg p-5">
        <div className="flex items-center justify-between mb-3">
          <div>
            <h4 className="text-sm font-semibold text-slate-200">Cumulative Time Delta Curve</h4>
            <p className="text-xs text-slate-500">Values below baseline (0s) denote counterfactual advantage</p>
          </div>
        </div>
        <div className="relative">
          <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-44 overflow-visible">
            <line x1="0" y1={zeroY} x2={width} y2={zeroY} stroke="#475569" strokeDasharray="4 4" strokeWidth="1" />
            <text x="8" y={zeroY - 4} fill="#64748b" fontSize="10" fontFamily="monospace">0.0s (Baseline)</text>
            <polyline points={points} fill="none" stroke={simResult.delta_to_baseline <= 0 ? '#10b981' : '#ef4444'} strokeWidth="2.5" />
          </svg>
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-6 animate-in fade-in">
      <div className="flex justify-between items-center">
         <select
            className="bg-slate-800 border border-slate-700 text-slate-200 text-sm rounded-lg px-3 py-2"
            value={selectedDriver ?? ''}
            onChange={(e) => setSelectedDriver(e.target.value ? Number(e.target.value) : null)}
          >
            {drivers.map((d: any) => <option key={d.id} value={d.id}>{d.code} — {d.first_name} {d.last_name}</option>)}
          </select>
          <button
            onClick={handleRunSimulation}
            disabled={loading || !selectedSession || !selectedDriver}
            className="flex items-center space-x-2 bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-sm font-semibold px-4 py-2 rounded-lg transition"
          >
            <Play className={`w-4 h-4 ${loading ? 'animate-pulse' : ''}`} />
            <span>{loading ? 'Simulating...' : 'Run Deterministic'}</span>
          </button>
      </div>

      {presets.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <div className="flex items-center space-x-2 mb-3 text-xs font-semibold text-slate-400 uppercase tracking-wider">
            <Zap className="w-4 h-4 text-amber-400" />
            <span>Tactical Template Presets</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {presets.map(p => (
              <button
                key={p.id}
                onClick={() => handleApplyPreset(p)}
                className="text-left bg-slate-950/60 hover:bg-slate-800/60 border border-slate-800 rounded-lg p-3 transition space-y-1 group"
              >
                <div className="font-semibold text-xs text-slate-200 group-hover:text-cyan-400">{p.name}</div>
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <h3 className="text-sm font-semibold text-slate-200">Scenario Configuration</h3>
            </div>
            {/* Same config UI from original */}
            <div className="space-y-3">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider block">Counterfactual Stints</span>
              {counterfactualStints.map((stint, idx) => (
                <div key={idx} className="bg-slate-950/60 border border-slate-800 rounded p-3 text-xs space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-cyan-300 font-bold">Stint {stint.stint_number}</span>
                    <select
                      value={stint.compound}
                      onChange={(e) => {
                        const updated = [...counterfactualStints];
                        updated[idx].compound = e.target.value;
                        setCounterfactualStints(updated);
                      }}
                      className="bg-slate-800 border border-slate-700 text-slate-200 text-xs rounded px-2 py-1"
                    >
                      <option value="SOFT">SOFT</option>
                      <option value="MEDIUM">MEDIUM</option>
                      <option value="HARD">HARD</option>
                    </select>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-[11px]">
                     <div>
                      <span className="text-slate-400">Start Lap: </span>
                      <input type="number" value={stint.lap_start} onChange={(e) => { const u = [...counterfactualStints]; u[idx].lap_start = Number(e.target.value); setCounterfactualStints(u); }} className="w-16 bg-slate-800 border border-slate-700 rounded px-1.5 py-0.5 text-slate-200" />
                     </div>
                     <div>
                      <span className="text-slate-400">End Lap: </span>
                      <input type="number" value={stint.lap_end} onChange={(e) => { const u = [...counterfactualStints]; u[idx].lap_end = Number(e.target.value); setCounterfactualStints(u); }} className="w-16 bg-slate-800 border border-slate-700 rounded px-1.5 py-0.5 text-slate-200" />
                     </div>
                  </div>
                </div>
              ))}
            </div>
        </div>

        <div className="lg:col-span-2 space-y-5">
          {simResult ? (
             <div className="space-y-4">
                <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
                   <div className="text-cyan-400 font-bold text-lg">{simResult.outcome_verdict}</div>
                   <div className="text-sm text-slate-300 mt-1">{simResult.summary}</div>
                </div>
                {renderDeltaChart()}
             </div>
          ) : (
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-12 text-center text-slate-500">
               Configure the strategy on the left and run the deterministic simulation.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ==========================================
// MONTE CARLO (MULTI-CAR) TAB
// ==========================================
function MonteCarloTab({ selectedSession, drivers, headers }: any) {
  const [numSimulations, setNumSimulations] = useState(100);
  const [gridDef] = useState<any[]>([
    { driver_id: 1, base_clean_air_pace: 90.0, starting_position: 1, base_strategy: [{ stint_number: 1, compound: 'MEDIUM', lap_start: 1, lap_end: 25 }, { stint_number: 2, compound: 'HARD', lap_start: 26, lap_end: 52 }] },
    { driver_id: 11, base_clean_air_pace: 90.2, starting_position: 2, base_strategy: [{ stint_number: 1, compound: 'MEDIUM', lap_start: 1, lap_end: 20 }, { stint_number: 2, compound: 'HARD', lap_start: 21, lap_end: 52 }] }
  ]);
  const [stochasticParams, setStochasticParams] = useState({
    lap_time_std_dev: 0.3,
    pit_stop_std_dev: 0.8,
    tyre_deg_std_dev_multiplier: 0.15,
    failure_probability: 0.005
  });

  const [activeJob, setActiveJob] = useState<MonteCarloJob | null>(null);
  
  // Polling loop
  useEffect(() => {
    let interval: any = null;
    if (activeJob && (activeJob.status === 'QUEUED' || activeJob.status === 'RUNNING')) {
      interval = setInterval(async () => {
        try {
          const res = await fetch(`${API_BASE}/simulations/monte-carlo/jobs/${activeJob.id}`, { headers });
          if (res.ok) {
            const data = await res.json();
            setActiveJob(data);
            if (data.status === 'COMPLETED' || data.status === 'FAILED') {
              clearInterval(interval);
            }
          }
        } catch { }
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [activeJob, headers]);

  const handleStartMonteCarlo = async () => {
    if (!selectedSession) return;
    try {
      const scenarioRes = await fetch(`${API_BASE}/simulations/monte-carlo/scenarios`, {
        method: 'POST',
        headers,
        body: JSON.stringify({
          name: `MC N=${numSimulations}`,
          session_id: selectedSession,
          grid_definition: gridDef,
          stochastic_parameters: stochasticParams,
          num_simulations: numSimulations
        })
      });
      if (!scenarioRes.ok) throw new Error("Failed to create scenario");
      const scenario = await scenarioRes.json();

      const jobRes = await fetch(`${API_BASE}/simulations/monte-carlo/scenarios/${scenario.id}/jobs`, {
        method: 'POST',
        headers
      });
      if (!jobRes.ok) throw new Error("Failed to start job");
      const job = await jobRes.json();
      setActiveJob(job);
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="space-y-6 animate-in fade-in">
       {/* Semantic Invariant Banner */}
      <div className="bg-purple-950/40 border border-purple-800/60 rounded-lg p-3.5 flex items-start space-x-3 text-purple-200 text-xs">
        <Grid className="w-4 h-4 text-purple-400 flex-shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold uppercase tracking-wider">Semantic Invariant: </span>
          <span>SIMULATION (DISTRIBUTION) — Multi-car grid probabilities. Does not produce guaranteed race outcomes. NEVER mutate authoritative database records.</span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-5">
           <h3 className="text-sm font-semibold text-slate-200">Monte Carlo Configuration</h3>
           
           <div className="space-y-3">
              <div>
                <label className="text-xs text-slate-400 block mb-1">Number of Simulations (N)</label>
                <input type="number" value={numSimulations} onChange={e => setNumSimulations(Number(e.target.value))} className="w-full bg-slate-800 border border-slate-700 text-slate-200 text-xs rounded px-3 py-2" />
              </div>
              <div className="grid grid-cols-2 gap-3 pt-3 border-t border-slate-800">
                 <div>
                    <label className="text-[11px] text-slate-400 block mb-1">Lap Time StdDev (s)</label>
                    <input type="number" step="0.1" value={stochasticParams.lap_time_std_dev} onChange={e => setStochasticParams({...stochasticParams, lap_time_std_dev: Number(e.target.value)})} className="w-full bg-slate-800 border border-slate-700 text-slate-200 text-xs rounded px-2 py-1" />
                 </div>
                 <div>
                    <label className="text-[11px] text-slate-400 block mb-1">Pit Loss StdDev (s)</label>
                    <input type="number" step="0.1" value={stochasticParams.pit_stop_std_dev} onChange={e => setStochasticParams({...stochasticParams, pit_stop_std_dev: Number(e.target.value)})} className="w-full bg-slate-800 border border-slate-700 text-slate-200 text-xs rounded px-2 py-1" />
                 </div>
                 <div>
                    <label className="text-[11px] text-slate-400 block mb-1">Tyre Deg Noise (x)</label>
                    <input type="number" step="0.05" value={stochasticParams.tyre_deg_std_dev_multiplier} onChange={e => setStochasticParams({...stochasticParams, tyre_deg_std_dev_multiplier: Number(e.target.value)})} className="w-full bg-slate-800 border border-slate-700 text-slate-200 text-xs rounded px-2 py-1" />
                 </div>
                 <div>
                    <label className="text-[11px] text-slate-400 block mb-1">DNF Probability</label>
                    <input type="number" step="0.001" value={stochasticParams.failure_probability} onChange={e => setStochasticParams({...stochasticParams, failure_probability: Number(e.target.value)})} className="w-full bg-slate-800 border border-slate-700 text-slate-200 text-xs rounded px-2 py-1" />
                 </div>
              </div>
           </div>

           <button
            onClick={handleStartMonteCarlo}
            disabled={!selectedSession || (activeJob !== null && (activeJob.status === 'QUEUED' || activeJob.status === 'RUNNING'))}
            className="w-full flex items-center justify-center space-x-2 bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white text-sm font-semibold px-4 py-2 rounded-lg transition"
          >
            <Play className={`w-4 h-4 ${(activeJob?.status === 'QUEUED' || activeJob?.status === 'RUNNING') ? 'animate-pulse' : ''}`} />
            <span>Launch Monte Carlo Job</span>
          </button>
        </div>

        <div className="lg:col-span-2">
           {activeJob ? (
              <div className="bg-slate-900 border border-slate-800 rounded-lg p-6 space-y-6">
                 <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-lg font-bold text-slate-200">Monte Carlo Job #{activeJob.id}</h2>
                      <p className="text-xs text-slate-500 mt-1">Status: <span className="font-mono text-purple-400">{activeJob.status}</span></p>
                    </div>
                    {activeJob.status === 'RUNNING' || activeJob.status === 'QUEUED' ? (
                       <RefreshCw className="w-6 h-6 text-purple-400 animate-spin" />
                    ) : activeJob.status === 'COMPLETED' ? (
                       <CheckCircle2 className="w-6 h-6 text-emerald-400" />
                    ) : (
                       <AlertOctagon className="w-6 h-6 text-red-500" />
                    )}
                 </div>

                 {/* Results Data */}
                 {activeJob.status === 'COMPLETED' && activeJob.statistical_results && (
                    <div className="space-y-4">
                       <h3 className="text-sm font-semibold text-slate-300">Statistical Outcomes</h3>
                       <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                          {Object.entries(activeJob.statistical_results).map(([d_id, stats]) => {
                             const driver = drivers.find((d: any) => d.id === Number(d_id));
                             const label = driver ? `${driver.code}` : `Driver ${d_id}`;
                             return (
                                <div key={d_id} className="bg-slate-950/50 border border-slate-800 p-4 rounded-lg">
                                   <div className="font-bold text-slate-200 mb-2">{label}</div>
                                   <div className="flex justify-between text-xs text-slate-400 mb-1">
                                     <span>Mean Finish:</span>
                                     <span className="font-mono text-emerald-400">P{stats.mean_position.toFixed(1)}</span>
                                   </div>
                                   <div className="flex justify-between text-xs text-slate-400 mb-1">
                                     <span>Mean Time:</span>
                                     <span className="font-mono">{stats.mean_total_time.toFixed(1)}s</span>
                                   </div>
                                   <div className="flex justify-between text-xs text-slate-400 mb-2">
                                     <span>DNF Rate:</span>
                                     <span className="font-mono text-red-400">{((stats.dnf_count / numSimulations) * 100).toFixed(1)}%</span>
                                   </div>

                                   {/* Simple Distribution Visualization */}
                                   <div className="mt-3">
                                      <div className="text-[10px] text-slate-500 uppercase mb-1">Position Probabilities</div>
                                      <div className="space-y-1">
                                        {Object.entries(stats.position_distribution)
                                           .sort((a,b) => a[0] === 'DNF' ? 1 : b[0] === 'DNF' ? -1 : Number(a[0]) - Number(b[0]))
                                           .map(([pos, count]) => {
                                           const pct = (count / numSimulations) * 100;
                                           if (pct < 1) return null; // hide very rare outcomes to save space
                                           return (
                                              <div key={pos} className="flex items-center space-x-2 text-[10px]">
                                                 <div className="w-6 font-mono text-right">{pos === 'DNF' ? 'DNF' : `P${pos}`}</div>
                                                 <div className="flex-1 bg-slate-800 rounded-full h-1.5 overflow-hidden">
                                                    <div className={`h-full ${pos === 'DNF' ? 'bg-red-500' : 'bg-purple-500'}`} style={{ width: `${pct}%` }}></div>
                                                 </div>
                                                 <div className="w-8 font-mono text-slate-400 text-right">{pct.toFixed(0)}%</div>
                                              </div>
                                           );
                                        })}
                                      </div>
                                   </div>
                                </div>
                             )
                          })}
                       </div>
                    </div>
                 )}
              </div>
           ) : (
              <div className="bg-slate-900 border border-slate-800 rounded-lg p-12 text-center text-slate-500">
                 Configure the Monte Carlo parameters on the left and launch a new job to view stochastic outcome distributions.
              </div>
           )}
        </div>
      </div>
    </div>
  );
}
