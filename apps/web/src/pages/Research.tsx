import { useEffect, useState } from 'react';
import {
  BarChart3,
  Filter,
  Scale,
  ShieldCheck,
  Zap
} from 'lucide-react';
import { api } from '../lib/api';

interface QueryResultItem {
  label: string;
  secondary_label?: string;
  entity_id?: number;
  value?: number | null;
  formatted_value: string;
  sample_size: number;
}

interface QueryProvenance {
  metric: string;
  dimension: string;
  group_by: string;
  filters_applied: Record<string, any>;
  data_source: string;
  data_quality_status: string;
  records_aggregated: number;
  execution_time_ms: number;
  semantic_invariant: string;
}

interface MetricCard {
  metric_name: string;
  display_name: string;
  value_1?: number | null;
  formatted_1: string;
  value_2?: number | null;
  formatted_2: string;
  winning_entity?: number | null;
}

interface ComparisonResult {
  entity_type: string;
  entity_1: { id: number; name: string; code?: string; nationality?: string };
  entity_2: { id: number; name: string; code?: string; nationality?: string };
  metrics: MetricCard[];
  provenance: Record<string, any>;
}

import { PageHeader } from '../components/ui/Headers';
import { ProvenanceIndicator } from '../components/ui/DataIndicators';

// ... other imports

export default function Research() {
  const [activeTab, setActiveTab] = useState<'query' | 'compare'>('query');

  // Query Builder State
  const [dimension, setDimension] = useState('driver');
  const [metric, setMetric] = useState('points');
  const [selectedSeason, setSelectedSeason] = useState<string>('');
  const [selectedRace, setSelectedRace] = useState<string>('');
  const groupBy = 'none';
  const [queryLoading, setQueryLoading] = useState(false);
  const [queryResults, setQueryResults] = useState<QueryResultItem[]>([]);
  const [provenance, setProvenance] = useState<QueryProvenance | null>(null);

  // Comparison State
  const [compareType, setCompareType] = useState<'driver' | 'constructor'>('driver');
  const [entity1, setEntity1] = useState<string>('');
  const [entity2, setEntity2] = useState<string>('');
  const [compareLoading, setCompareLoading] = useState(false);
  const [comparisonResult, setComparisonResult] = useState<ComparisonResult | null>(null);

  // Metadata catalogs
  const [seasons, setSeasons] = useState<any[]>([]);
  const [races, setRaces] = useState<any[]>([]);
  const [drivers, setDrivers] = useState<any[]>([]);
  const [constructors, setConstructors] = useState<any[]>([]);

  useEffect(() => {
    // Pre-load reference metadata for dropdowns
    Promise.all([
      api.get('/events/seasons'),
      api.get('/drivers'),
      api.get('/events/constructors').catch(() => ({ data: [] })),
    ])
      .then(([seasonsRes, driversRes, constrRes]) => {
        setSeasons(seasonsRes.data || []);
        setDrivers(driversRes.data || []);
        setConstructors(constrRes.data || []);
        if (driversRes.data?.length >= 2) {
          setEntity1(String(driversRes.data[0].id));
          setEntity2(String(driversRes.data[1].id));
        }
      })
      .catch(console.error);
  }, []);

  useEffect(() => {
    if (!selectedSeason) {
      setRaces([]);
      return;
    }
    api.get(`/events/seasons/${selectedSeason}/races`)
      .then(res => setRaces(res.data || []))
      .catch(console.error);
  }, [selectedSeason]);

  const handleExecuteQuery = async () => {
    setQueryLoading(true);
    try {
      const payload: any = {
        dimension,
        metric,
        group_by: groupBy,
      };
      if (selectedSeason) payload.filter_season_id = Number(selectedSeason);
      if (selectedRace) payload.filter_race_id = Number(selectedRace);

      const resp = await api.post('/research/query', payload);
      setQueryResults(resp.data.results || []);
      setProvenance(resp.data.provenance);
    } catch (err) {
      console.error('Query execution failed', err);
    } finally {
      setQueryLoading(false);
    }
  };

  const handleExecuteComparison = async () => {
    if (!entity1 || !entity2) return;
    setCompareLoading(true);
    try {
      const payload = {
        entity_type: compareType,
        entity_id_1: Number(entity1),
        entity_id_2: Number(entity2),
      };
      const resp = await api.post('/research/compare', payload);
      setComparisonResult(resp.data);
    } catch (err) {
      console.error('Comparison failed', err);
    } finally {
      setCompareLoading(false);
    }
  };

  // Initial query run on mount
  useEffect(() => {
    api.post('/research/query', { dimension: 'driver', metric: 'total_points', group_by: 'driver' }).then(resp => { setQueryResults(resp.data.results || []); setProvenance(resp.data.provenance); }).catch(console.error);
  }, []);

  const maxValue = queryResults.reduce(
    (max, r) => (r.value !== null && r.value !== undefined ? Math.max(max, r.value) : max),
    0
  );

  return (
    <div className="space-y-6">
      <PageHeader 
        title="Research Platform & Controlled Analytics" 
        description="Safe, deterministic motorsport data analysis across dimensions without arbitrary SQL exposure."
      >
        <ProvenanceIndicator 
          type="derived" 
          description="Safe Query Engine" 
        />
      </PageHeader>

      {/* Mode Switcher */}
      <div className="flex items-center gap-2 border-b border-slate-800 pb-3">
        <button
          onClick={() => setActiveTab('query')}
          className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-2 transition-all ${
            activeTab === 'query'
              ? 'bg-emerald-600 text-white shadow-sm'
              : 'bg-slate-900 text-slate-400 hover:text-slate-200 border border-slate-800'
          }`}
        >
          <BarChart3 className="w-4 h-4" />
          Controlled Metric Query Builder
        </button>

        <button
          onClick={() => setActiveTab('compare')}
          className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-2 transition-all ${
            activeTab === 'compare'
              ? 'bg-emerald-600 text-white shadow-sm'
              : 'bg-slate-900 text-slate-400 hover:text-slate-200 border border-slate-800'
          }`}
        >
          <Scale className="w-4 h-4" />
          Head-to-Head Comparison
        </button>
      </div>

      {activeTab === 'query' ? (
        <div className="space-y-6">
          {/* Query Filter Controls */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
                <Filter className="w-4 h-4 text-emerald-400" />
                Query Parameters & Dimensions
              </div>
              <span className="text-[11px] text-slate-500 font-mono">
                SQL Injection Protected • Whitelisted Schema
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
              {/* Dimension */}
              <div>
                <label className="text-slate-400 block mb-1">Dimension</label>
                <select
                  value={dimension}
                  onChange={e => {
                    setDimension(e.target.value);
                    if (e.target.value === 'circuit') setMetric('avg_lap_time');
                    else setMetric('points');
                  }}
                  className="w-full bg-slate-950 border border-slate-700 text-slate-200 rounded-lg p-2 focus:ring-2 focus:ring-emerald-500"
                >
                  <option value="driver">Drivers</option>
                  <option value="constructor">Constructors</option>
                  <option value="circuit">Circuits</option>
                  <option value="season">Seasons</option>
                </select>
              </div>

              {/* Metric */}
              <div>
                <label className="text-slate-400 block mb-1">Analytical Metric</label>
                <select
                  value={metric}
                  onChange={e => setMetric(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 text-slate-200 rounded-lg p-2 focus:ring-2 focus:ring-emerald-500"
                >
                  {dimension === 'driver' && (
                    <>
                      <option value="points">Total Championship Points</option>
                      <option value="avg_finish">Average Finish Position</option>
                      <option value="win_rate">Win Rate Percentage</option>
                      <option value="podium_rate">Podium Rate Percentage</option>
                      <option value="avg_lap_time">Average Lap Duration</option>
                      <option value="dnf_count">Non-Classified (DNF) Count</option>
                      <option value="total_laps">Total Completed Laps</option>
                    </>
                  )}
                  {dimension === 'constructor' && (
                    <>
                      <option value="points">Total Constructors Points</option>
                      <option value="avg_finish">Average Finishing Position</option>
                      <option value="win_rate">Win Rate Percentage</option>
                      <option value="podium_rate">Podium Rate Percentage</option>
                      <option value="dnf_count">DNF Total Count</option>
                    </>
                  )}
                  {dimension === 'circuit' && (
                    <>
                      <option value="avg_lap_time">Mean Lap Duration</option>
                      <option value="avg_pit_duration">Mean Pit Box Duration</option>
                    </>
                  )}
                  {dimension === 'season' && (
                    <option value="total_laps">Calendar Grand Prix Count</option>
                  )}
                </select>
              </div>

              {/* Season Filter */}
              <div>
                <label className="text-slate-400 block mb-1">Filter Season</label>
                <select
                  value={selectedSeason}
                  onChange={e => setSelectedSeason(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 text-slate-200 rounded-lg p-2 focus:ring-2 focus:ring-emerald-500"
                >
                  <option value="">All Seasons</option>
                  {seasons.map(s => (
                    <option key={s.id} value={s.id}>
                      {s.year} F1 Season
                    </option>
                  ))}
                </select>
              </div>

              {/* Race Filter */}
              <div>
                <label className="text-slate-400 block mb-1">Filter Race</label>
                <select
                  value={selectedRace}
                  onChange={e => setSelectedRace(e.target.value)}
                  disabled={races.length === 0}
                  className="w-full bg-slate-950 border border-slate-700 text-slate-200 rounded-lg p-2 focus:ring-2 focus:ring-emerald-500 disabled:opacity-40"
                >
                  <option value="">All Races</option>
                  {races.map(r => (
                    <option key={r.id} value={r.id}>
                      Round {r.round_number}: {r.name}
                    </option>
                  ))}
                </select>
              </div>

              {/* Action Button */}
              <div className="flex items-end">
                <button
                  onClick={handleExecuteQuery}
                  disabled={queryLoading}
                  className="w-full py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-semibold rounded-lg transition-all flex items-center justify-center gap-2 shadow-sm disabled:opacity-50"
                >
                  <Zap className={`w-4 h-4 ${queryLoading ? 'animate-spin' : ''}`} />
                  {queryLoading ? 'Executing...' : 'Run Query'}
                </button>
              </div>
            </div>
          </div>

          {/* Query Provenance Ledger */}
          {provenance && (
            <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 text-xs shadow-sm flex flex-col md:flex-row items-start md:items-center justify-between gap-3 font-mono">
              <div className="flex items-center gap-3">
                <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
                <div>
                  <span className="text-slate-400">Data Source:</span>{' '}
                  <span className="text-slate-200 font-bold">{provenance.data_source}</span>
                  <span className="mx-2 text-slate-600">•</span>
                  <span className="text-slate-400">Aggregated Rows:</span>{' '}
                  <span className="text-emerald-400 font-bold">{provenance.records_aggregated}</span>
                  <span className="mx-2 text-slate-600">•</span>
                  <span className="text-slate-400">Execution Time:</span>{' '}
                  <span className="text-cyan-400 font-bold">{provenance.execution_time_ms} ms</span>
                </div>
              </div>

              <div className="text-[11px] text-slate-500">
                Status:{' '}
                <span className="px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                  {provenance.data_quality_status}
                </span>
              </div>
            </div>
          )}

          {/* Results Visual Distribution & Table */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Visual Bar Chart */}
            <div className="col-span-1 lg:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Analytical Distribution
              </h3>

              {queryLoading ? (
                <div className="p-12 text-center text-slate-500 animate-pulse">Aggregating records...</div>
              ) : queryResults.length > 0 ? (
                <div className="space-y-2.5 max-h-[460px] overflow-y-auto pr-2">
                  {queryResults.slice(0, 15).map((item, idx) => {
                    const widthPercent =
                      maxValue > 0 && item.value !== null && item.value !== undefined
                        ? Math.max(8, Math.min(100, (item.value / maxValue) * 100))
                        : 20;
                    return (
                      <div key={idx} className="space-y-1 text-xs font-mono">
                        <div className="flex justify-between text-slate-300">
                          <span className="font-semibold truncate max-w-[240px]">
                            {idx + 1}. {item.label}
                          </span>
                          <span className="font-bold text-emerald-400">{item.formatted_value}</span>
                        </div>
                        <div className="h-3 bg-slate-950 rounded-full overflow-hidden border border-slate-800">
                          <div
                            className="h-full bg-gradient-to-r from-emerald-600 to-teal-400 rounded-full transition-all duration-500"
                            style={{ width: `${widthPercent}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="p-12 text-center text-slate-500">No records found matching query filters.</div>
              )}
            </div>

            {/* Results Table */}
            <div className="col-span-1 bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-sm">
              <div className="p-3.5 border-b border-slate-800 bg-slate-800/40 flex justify-between items-center">
                <h3 className="text-xs font-semibold text-slate-200">Aggregated Output</h3>
                <span className="text-[11px] text-slate-400 font-mono">{queryResults.length} records</span>
              </div>

              <div className="overflow-x-auto max-h-[460px] overflow-y-auto">
                <table className="w-full text-xs text-left">
                  <thead className="text-[11px] text-slate-400 uppercase bg-slate-950 border-b border-slate-800 sticky top-0">
                    <tr>
                      <th className="px-3 py-2">Rank</th>
                      <th className="px-3 py-2">Entity</th>
                      <th className="px-3 py-2 text-right">Value</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/50 font-mono">
                    {queryResults.map((r, i) => (
                      <tr key={i} className="hover:bg-slate-800/30">
                        <td className="px-3 py-2 text-slate-500">#{i + 1}</td>
                        <td className="px-3 py-2 font-medium text-slate-200 truncate max-w-[140px]">
                          {r.label}
                        </td>
                        <td className="px-3 py-2 text-right font-bold text-emerald-400">
                          {r.formatted_value}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      ) : (
        /* Tab 2: Head-to-Head Comparison Mode */
        <div className="space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
                <Scale className="w-4 h-4 text-emerald-400" />
                Select Comparison Targets
              </div>
              <span className="text-[11px] text-slate-500 font-mono">
                Comparative Analytics Engine
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 text-xs">
              <div>
                <label className="text-slate-400 block mb-1">Entity Domain</label>
                <select
                  value={compareType}
                  onChange={e => {
                    const val = e.target.value as any;
                    setCompareType(val);
                    if (val === 'constructor' && constructors.length >= 2) {
                      setEntity1(String(constructors[0].id));
                      setEntity2(String(constructors[1].id));
                    } else if (val === 'driver' && drivers.length >= 2) {
                      setEntity1(String(drivers[0].id));
                      setEntity2(String(drivers[1].id));
                    }
                  }}
                  className="w-full bg-slate-950 border border-slate-700 text-slate-200 rounded-lg p-2 focus:ring-2 focus:ring-emerald-500"
                >
                  <option value="driver">Driver vs Driver</option>
                  <option value="constructor">Constructor vs Constructor</option>
                </select>
              </div>

              <div>
                <label className="text-slate-400 block mb-1">Entity 1</label>
                <select
                  value={entity1}
                  onChange={e => setEntity1(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 text-slate-200 rounded-lg p-2 focus:ring-2 focus:ring-emerald-500"
                >
                  {compareType === 'driver'
                    ? drivers.map(d => (
                        <option key={d.id} value={d.id}>
                          {d.code} - {d.first_name} {d.last_name}
                        </option>
                      ))
                    : constructors.map(c => (
                        <option key={c.id} value={c.id}>
                          {c.name}
                        </option>
                      ))}
                </select>
              </div>

              <div>
                <label className="text-slate-400 block mb-1">Entity 2</label>
                <select
                  value={entity2}
                  onChange={e => setEntity2(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 text-slate-200 rounded-lg p-2 focus:ring-2 focus:ring-emerald-500"
                >
                  {compareType === 'driver'
                    ? drivers.map(d => (
                        <option key={d.id} value={d.id}>
                          {d.code} - {d.first_name} {d.last_name}
                        </option>
                      ))
                    : constructors.map(c => (
                        <option key={c.id} value={c.id}>
                          {c.name}
                        </option>
                      ))}
                </select>
              </div>

              <div className="flex items-end">
                <button
                  onClick={handleExecuteComparison}
                  disabled={compareLoading || !entity1 || !entity2}
                  className="w-full py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-semibold rounded-lg transition-all flex items-center justify-center gap-2 shadow-sm disabled:opacity-50"
                >
                  <Scale className={`w-4 h-4 ${compareLoading ? 'animate-spin' : ''}`} />
                  {compareLoading ? 'Comparing...' : 'Run Head-to-Head'}
                </button>
              </div>
            </div>
          </div>

          {/* Comparison Output Display */}
          {comparisonResult && (
            <div className="space-y-4">
              {/* Header Badge */}
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center font-bold text-emerald-400 font-mono">
                    {comparisonResult.entity_1.code || '1'}
                  </div>
                  <div>
                    <h3 className="font-bold text-slate-100">{comparisonResult.entity_1.name}</h3>
                    <span className="text-xs text-slate-400">
                      {comparisonResult.entity_1.nationality || 'F1 Participant'}
                    </span>
                  </div>
                </div>

                <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-cyan-500/20 border border-cyan-500/40 flex items-center justify-center font-bold text-cyan-400 font-mono">
                    {comparisonResult.entity_2.code || '2'}
                  </div>
                  <div>
                    <h3 className="font-bold text-slate-100">{comparisonResult.entity_2.name}</h3>
                    <span className="text-xs text-slate-400">
                      {comparisonResult.entity_2.nationality || 'F1 Participant'}
                    </span>
                  </div>
                </div>
              </div>

              {/* Metric Cards Matrix */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {comparisonResult.metrics.map(card => (
                  <div
                    key={card.metric_name}
                    className={`bg-slate-900 border rounded-xl p-4 space-y-2.5 transition-all ${
                      card.winning_entity === 1
                        ? 'border-emerald-500/40 bg-emerald-500/5'
                        : card.winning_entity === 2
                        ? 'border-cyan-500/40 bg-cyan-500/5'
                        : 'border-slate-800'
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs text-slate-400 font-medium">
                      <span>{card.display_name}</span>
                      {card.winning_entity && (
                        <span
                          className={`text-[10px] px-1.5 py-0.5 rounded font-bold font-mono ${
                            card.winning_entity === 1
                              ? 'bg-emerald-500/20 text-emerald-300'
                              : 'bg-cyan-500/20 text-cyan-300'
                          }`}
                        >
                          ADVANTAGE: {card.winning_entity === 1 ? comparisonResult.entity_1.name.split(' ')[0] : comparisonResult.entity_2.name.split(' ')[0]}
                        </span>
                      )}
                    </div>

                    <div className="grid grid-cols-2 gap-2 pt-1 font-mono">
                      <div className="bg-slate-950/70 p-2.5 rounded-lg border border-slate-800">
                        <div className="text-[10px] text-slate-500 truncate">
                          {comparisonResult.entity_1.name}
                        </div>
                        <div className="text-base font-bold text-slate-100 mt-0.5">
                          {card.formatted_1}
                        </div>
                      </div>

                      <div className="bg-slate-950/70 p-2.5 rounded-lg border border-slate-800">
                        <div className="text-[10px] text-slate-500 truncate">
                          {comparisonResult.entity_2.name}
                        </div>
                        <div className="text-base font-bold text-slate-100 mt-0.5">
                          {card.formatted_2}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
