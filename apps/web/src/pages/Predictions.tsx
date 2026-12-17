import { useState, useEffect } from 'react';
import { Brain, Sparkles, TrendingUp, AlertCircle, RefreshCw, ChevronRight } from 'lucide-react';

import { getApiBaseUrl } from '../lib/env';

const API_BASE = getApiBaseUrl();
const getAuthHeaders = () => ({ Authorization: `Bearer ${localStorage.getItem('token')}`, 'Content-Type': 'application/json' });

interface FeatureImpact {
  feature: string;
  impact: number;
  direction: 'positive' | 'negative' | 'neutral';
  description?: string;
}

interface DriverRacePrediction {
  driver_id: number;
  driver_code: string;
  driver_name: string;
  predicted_position: number;
  position_confidence: number;
  podium_probability: number;
  tyre_cliff_lap?: number;
  degradation_rate_sec_per_lap?: number;
  key_factors: FeatureImpact[];
  data_status: string;
}

interface SessionPredictionsSummary {
  session_id: number;
  predictions: DriverRacePrediction[];
  active_models: string[];
  generated_at: string;
  disclaimer: string;
}

interface SessionOption {
  id: number;
  name: string;
}

import { PageHeader } from '../components/ui/Headers';
import { ProvenanceIndicator } from '../components/ui/DataIndicators';

// ... other imports

export default function Predictions() {
  const [sessions, setSessions] = useState<SessionOption[]>([]);
  const [selectedSession, setSelectedSession] = useState<number | null>(null);
  const [summary, setSummary] = useState<SessionPredictionsSummary | null>(null);
  const [selectedDriver, setSelectedDriver] = useState<DriverRacePrediction | null>(null);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);




  // Fetch available sessions
  useEffect(() => {
    fetch(`${API_BASE}/events/sessions`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : [])
      .then(data => {
        const list = Array.isArray(data) ? data : [];
        setSessions(list);
        if (list.length > 0) { setSelectedSession((prev) => prev ?? list[0].id);

        }
      })
      .catch(() => setSessions([]));
  }, []);

  // Fetch predictions for selected session
  useEffect(() => {
    if (!selectedSession) return;
    setLoading(true);
    fetch(`${API_BASE}/predictions/sessions/${selectedSession}`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        setSummary(data);
        if (data?.predictions?.length) {
          setSelectedDriver(data.predictions[0]);
        } else {
          setSelectedDriver(null);
        }
        setLoading(false);
      })
      .catch(() => {
        setSummary(null);
        setSelectedDriver(null);
        setLoading(false);
      });
  }, [selectedSession]);

  const handleGenerate = () => {
    if (!selectedSession) return;
    setGenerating(true);
    fetch(`${API_BASE}/predictions/sessions/${selectedSession}/generate`, {
      method: 'POST',
      headers: getAuthHeaders(),
    })
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        setSummary(data);
        if (data?.predictions?.length) {
          setSelectedDriver(data.predictions[0]);
        }
        setGenerating(false);
      })
      .catch(() => setGenerating(false));
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <PageHeader 
          title="Race Outcome Predictions" 
          description="Statistical finish projection, podium probability, and explainable feature attributions."
        >
          <ProvenanceIndicator 
            type="prediction" 
            description="AI / ML INFERENCE" 
          />
        </PageHeader>

        {/* Session selector & Generate button */}
        <div className="flex items-center space-x-3 mt-4 sm:mt-0">
          <select
            className="bg-slate-800 border border-slate-700 text-slate-200 text-sm rounded-lg px-3 py-2 focus:ring-1 focus:ring-purple-500"
            value={selectedSession ?? ''}
            onChange={(e) => setSelectedSession(e.target.value ? Number(e.target.value) : null)}
          >
            {sessions.map(s => (
              <option key={s.id} value={s.id}>{s.name} (ID: {s.id})</option>
            ))}
          </select>
          <button
            onClick={handleGenerate}
            disabled={generating || !selectedSession}
            className="flex items-center space-x-2 bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white text-sm font-medium px-4 py-2 rounded-lg transition"
          >
            <RefreshCw className={`w-4 h-4 ${generating ? 'animate-spin' : ''}`} />
            <span>{generating ? 'Calculating...' : 'Run Inference'}</span>
          </button>
        </div>
      </div>

      {/* Mandatory Statistical Disclaimer Banner */}
      <div className="bg-purple-950/40 border border-purple-800/60 rounded-lg p-3.5 flex items-start space-x-3 text-purple-200 text-xs">
        <AlertCircle className="w-4 h-4 text-purple-400 flex-shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold uppercase tracking-wider">Semantic Distinction: </span>
          <span>{summary?.disclaimer || "PREDICTION (AI/ML) — Statistical model estimation. Not an observed race result."}</span>
        </div>
      </div>

      {/* Content Layout */}
      {loading ? (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-12 text-center text-slate-400">
          <RefreshCw className="w-8 h-8 animate-spin mx-auto mb-3 text-purple-400" />
          <p>Evaluating models and generating explainable predictions...</p>
        </div>
      ) : !summary || summary.predictions.length === 0 ? (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-12 text-center">
          <Brain className="w-12 h-12 text-slate-700 mx-auto mb-3" />
          <h3 className="text-lg font-medium text-slate-300">No Predictions Generated Yet</h3>
          <p className="text-sm text-slate-500 max-w-md mx-auto mt-1 mb-4">
            Click &quot;Run Inference&quot; to execute the predictive models on the current session&apos;s timing and telemetry.
          </p>
          <button
            onClick={handleGenerate}
            className="bg-purple-600 hover:bg-purple-500 text-white text-sm px-4 py-2 rounded-lg font-medium"
          >
            Generate Now
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Predicted Leaderboard (2 Cols) */}
          <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-lg overflow-hidden">
            <div className="px-4 py-3 border-b border-slate-800 flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <TrendingUp className="w-4 h-4 text-purple-400" />
                <h3 className="text-sm font-semibold text-slate-200">Predicted Finishing Grid</h3>
              </div>
              <span className="text-xs text-slate-500">
                {summary.predictions.length} drivers evaluated
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-950/60 text-slate-400 text-xs border-b border-slate-800 uppercase tracking-wider">
                  <tr>
                    <th className="py-2.5 px-4 text-left">Pred. Pos</th>
                    <th className="py-2.5 px-4 text-left">Driver</th>
                    <th className="py-2.5 px-4 text-left">Confidence</th>
                    <th className="py-2.5 px-4 text-left">Podium Prob</th>
                    <th className="py-2.5 px-4 text-left">Tyre Cliff</th>
                    <th className="py-2.5 px-4 text-center">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {summary.predictions.map((p) => {
                    const isSelected = selectedDriver?.driver_id === p.driver_id;
                    return (
                      <tr
                        key={p.driver_id}
                        onClick={() => setSelectedDriver(p)}
                        className={`cursor-pointer transition ${
                          isSelected ? 'bg-purple-900/20' : 'hover:bg-slate-800/40'
                        }`}
                      >
                        <td className="py-3 px-4 font-mono font-bold">
                          <span className={`inline-flex items-center justify-center w-7 h-7 rounded ${
                            p.predicted_position === 1 ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40' :
                            p.predicted_position === 2 ? 'bg-slate-400/20 text-slate-300 border border-slate-400/40' :
                            p.predicted_position === 3 ? 'bg-amber-700/20 text-amber-500 border border-amber-700/40' :
                            'bg-slate-800 text-slate-400'
                          }`}>
                            P{p.predicted_position}
                          </span>
                        </td>
                        <td className="py-3 px-4">
                          <div className="font-semibold text-slate-200">{p.driver_code}</div>
                          <div className="text-xs text-slate-400">{p.driver_name}</div>
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex items-center space-x-2">
                            <div className="w-16 bg-slate-800 rounded-full h-1.5 overflow-hidden">
                              <div
                                className="bg-purple-500 h-1.5 rounded-full"
                                style={{ width: `${Math.round(p.position_confidence * 100)}%` }}
                              />
                            </div>
                            <span className="font-mono text-xs text-slate-300">
                              {Math.round(p.position_confidence * 100)}%
                            </span>
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          <span className={`font-mono text-xs px-2 py-0.5 rounded ${
                            p.podium_probability >= 0.5 ? 'bg-emerald-900/40 text-emerald-300 border border-emerald-800' :
                            p.podium_probability >= 0.2 ? 'bg-amber-900/40 text-amber-300 border border-amber-800' :
                            'text-slate-500'
                          }`}>
                            {(p.podium_probability * 100).toFixed(1)}%
                          </span>
                        </td>
                        <td className="py-3 px-4 font-mono text-xs text-slate-400">
                          {p.tyre_cliff_lap ? `Lap ${p.tyre_cliff_lap}` : '—'}
                        </td>
                        <td className="py-3 px-4 text-center">
                          <ChevronRight className={`w-4 h-4 mx-auto ${isSelected ? 'text-purple-400' : 'text-slate-600'}`} />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Explainable AI Breakdown Pane (1 Col) */}
          <div className="space-y-4">
            {selectedDriver ? (
              <div className="bg-slate-900 border border-slate-800 rounded-lg p-5">
                <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                  <div>
                    <span className="text-xs text-slate-500 uppercase font-mono">XAI Feature Attribution</span>
                    <h3 className="text-lg font-bold text-slate-100">
                      {selectedDriver.driver_code} — P{selectedDriver.predicted_position}
                    </h3>
                  </div>
                  <span className="px-2 py-0.5 bg-slate-800 text-slate-300 text-xs rounded font-mono">
                    {(selectedDriver.position_confidence * 100).toFixed(0)}% Conf
                  </span>
                </div>

                <div className="mt-4 space-y-3">
                  <h4 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                    Primary Predictive Drivers
                  </h4>
                  {selectedDriver.key_factors.map((factor, idx) => (
                    <div
                      key={idx}
                      className="bg-slate-950/60 border border-slate-800/80 rounded-lg p-3 text-xs space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-slate-200">{factor.feature}</span>
                        <span
                          className={`font-mono font-bold ${
                            factor.direction === 'positive'
                              ? 'text-emerald-400'
                              : factor.direction === 'negative'
                              ? 'text-red-400'
                              : 'text-slate-400'
                          }`}
                        >
                          {factor.direction === 'positive' ? '+' : factor.direction === 'negative' ? '-' : ''}
                          {factor.impact.toFixed(2)}
                        </span>
                      </div>
                      {factor.description && (
                        <p className="text-slate-400 text-xs leading-relaxed">
                          {factor.description}
                        </p>
                      )}
                    </div>
                  ))}
                </div>

                {/* Stint Degradation Metric */}
                <div className="mt-5 pt-4 border-t border-slate-800 text-xs text-slate-400 space-y-2">
                  <div className="flex justify-between">
                    <span>Stint Pace Decay:</span>
                    <span className="font-mono text-slate-200">
                      {selectedDriver.degradation_rate_sec_per_lap != null
                        ? `+${selectedDriver.degradation_rate_sec_per_lap.toFixed(3)}s / lap`
                        : 'Standard'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span>Projected Tyre Cliff:</span>
                    <span className="font-mono text-purple-400 font-semibold">
                      {selectedDriver.tyre_cliff_lap ? `Lap ${selectedDriver.tyre_cliff_lap}` : 'N/A'}
                    </span>
                  </div>
                </div>
              </div>
            ) : null}

            {/* Model Registry Metadata */}
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 text-xs text-slate-400 space-y-2">
              <div className="flex items-center space-x-2 text-slate-300 font-medium mb-1">
                <Sparkles className="w-3.5 h-3.5 text-purple-400" />
                <span>Active Inference Pipeline</span>
              </div>
              <ul className="space-y-1 font-mono text-[11px] text-slate-500">
                {summary.active_models.map((m, i) => (
                  <li key={i} className="truncate">• {m}</li>
                ))}
              </ul>
              <p className="text-[10px] text-slate-600 pt-2 border-t border-slate-800">
                Generated at {new Date(summary.generated_at).toLocaleTimeString()}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
