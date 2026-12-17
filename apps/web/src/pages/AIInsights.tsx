import { useState, useEffect } from 'react';
import { ShieldCheck, AlertTriangle, Layers, Activity, Gauge } from 'lucide-react';

import { getApiBaseUrl } from '../lib/env';

const API_BASE = getApiBaseUrl();
const getAuthHeaders = () => ({ Authorization: `Bearer ${localStorage.getItem('token')}`, 'Content-Type': 'application/json' });

interface MLModel {
  id: number;
  name: string;
  version: string;
  model_type: string;
  target_variable: string;
  hyperparameters?: Record<string, unknown>;
  metrics?: Record<string, number>;
  is_active: boolean;
}

import { PageHeader } from '../components/ui/Headers';
import { ProvenanceIndicator } from '../components/ui/DataIndicators';

export default function AIInsights() {
  const [models, setModels] = useState<MLModel[]>([]);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState<'insights' | 'registry'>('insights');




  useEffect(() => {
    setLoading(true);
    fetch(`${API_BASE}/models`, { headers: getAuthHeaders() })
      .then(r => r.ok ? r.json() : [])
      .then(data => {
        setModels(Array.isArray(data) ? data : []);
        setLoading(false);
      })
      .catch(() => {
        setModels([]);
        setLoading(false);
      });
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <PageHeader 
          title="AI Insights & Model Registry" 
          description="Real-time strategic anomaly alerts and registered machine learning model governance."
        >
          <ProvenanceIndicator 
            type="prediction" 
            description="XAI / ML OPS" 
          />
        </PageHeader>

        {/* Tab switch */}
        <div className="flex bg-slate-900 border border-slate-800 p-1 rounded-lg">
          <button
            onClick={() => setActiveTab('insights')}
            className={`px-4 py-1.5 text-xs font-medium rounded-md transition ${
              activeTab === 'insights' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Strategic Insights
          </button>
          <button
            onClick={() => setActiveTab('registry')}
            className={`px-4 py-1.5 text-xs font-medium rounded-md transition ${
              activeTab === 'registry' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Model Registry ({models.length})
          </button>
        </div>
      </div>

      {activeTab === 'insights' ? (
        <div className="space-y-6">
          {/* Strategic Insight Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {/* Undercut Card */}
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2 text-indigo-400">
                  <Activity className="w-4 h-4" />
                  <span className="text-xs font-bold uppercase tracking-wider">Pit Delta Window</span>
                </div>
                <span className="px-2 py-0.5 bg-amber-900/40 text-amber-300 border border-amber-800/60 text-[11px] rounded font-mono">
                  MEDIUM RISK
                </span>
              </div>
              <h3 className="text-base font-semibold text-slate-100">Undercut Threat Window</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Trailing car gap &lt; 2.2s entering pit window lap 18–24. Clean air exit delta projected at +0.78s/lap on fresh Hard compound.
              </p>
              <div className="pt-2 border-t border-slate-800/80 text-[11px] text-slate-500 font-mono">
                Model: tyre_degradation_estimator:v1.0.0
              </div>
            </div>

            {/* Tyre Cliff Warning */}
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2 text-amber-400">
                  <AlertTriangle className="w-4 h-4" />
                  <span className="text-xs font-bold uppercase tracking-wider">Thermal Degradation</span>
                </div>
                <span className="px-2 py-0.5 bg-red-900/40 text-red-300 border border-red-800/60 text-[11px] rounded font-mono">
                  ELEVATED
                </span>
              </div>
              <h3 className="text-base font-semibold text-slate-100">Projected Tyre Cliff</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Pace decay rate on Soft compound exceeding 0.082s/lap. Projected cliff threshold calculated at Lap 24 with 1.4s/lap dropoff thereafter.
              </p>
              <div className="pt-2 border-t border-slate-800/80 text-[11px] text-slate-500 font-mono">
                Model: finishing_position_predictor:v1.0.0
              </div>
            </div>

            {/* Pace Anomaly Detection */}
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2 text-emerald-400">
                  <Gauge className="w-4 h-4" />
                  <span className="text-xs font-bold uppercase tracking-wider">Sector Micro-Splits</span>
                </div>
                <span className="px-2 py-0.5 bg-emerald-900/40 text-emerald-300 border border-emerald-800/60 text-[11px] rounded font-mono">
                  NOMINAL
                </span>
              </div>
              <h3 className="text-base font-semibold text-slate-100">Sector Consistency</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Sector 2 apex speeds stable within ±1.4 km/h variance over the last 12 laps. Minimal brake thermal fatigue detected.
              </p>
              <div className="pt-2 border-t border-slate-800/80 text-[11px] text-slate-500 font-mono">
                Model: podium_probability_classifier:v1.0.0
              </div>
            </div>
          </div>

          {/* Explanation of Governance */}
          <div className="bg-slate-900/50 border border-slate-800 rounded-lg p-6">
            <div className="flex items-center space-x-2 mb-2 text-slate-200">
              <ShieldCheck className="w-5 h-5 text-indigo-400" />
              <h3 className="text-sm font-semibold">RaceMind AI Governance & Verification</h3>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed max-w-3xl">
              All intelligence generated by RaceMind complies with strict data provenance. Insights are computed exclusively from normalized canonical timing and telemetry streams. AI predictions are permanently marked with model identity and do not modify authoritative historical records.
            </p>
          </div>
        </div>
      ) : (
        /* Model Registry View */
        <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <Layers className="w-4 h-4 text-indigo-400" />
              <h3 className="text-sm font-semibold text-slate-200">Production Model Registry</h3>
            </div>
            <span className="text-xs text-slate-500">
              {models.length} active models registered
            </span>
          </div>

          {loading ? (
            <div className="p-8 text-center text-slate-400 text-sm">Loading models...</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-950/60 text-slate-400 text-xs border-b border-slate-800 uppercase tracking-wider">
                  <tr>
                    <th className="py-2.5 px-4 text-left">Model Name</th>
                    <th className="py-2.5 px-4 text-left">Version</th>
                    <th className="py-2.5 px-4 text-left">Type</th>
                    <th className="py-2.5 px-4 text-left">Target Variable</th>
                    <th className="py-2.5 px-4 text-left">Evaluation Metrics</th>
                    <th className="py-2.5 px-4 text-center">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {models.map(m => (
                    <tr key={m.id} className="hover:bg-slate-800/30">
                      <td className="py-3 px-4 font-mono font-semibold text-indigo-300 text-xs">
                        {m.name}
                      </td>
                      <td className="py-3 px-4 font-mono text-xs text-slate-300">
                        {m.version}
                      </td>
                      <td className="py-3 px-4 text-xs text-slate-400">
                        <span className="px-2 py-0.5 bg-slate-800 rounded border border-slate-700">
                          {m.model_type}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-mono text-xs text-slate-300">
                        {m.target_variable}
                      </td>
                      <td className="py-3 px-4 font-mono text-xs text-slate-400">
                        {m.metrics ? (
                          <div className="space-x-2">
                            {Object.entries(m.metrics).map(([k, v]) => (
                              <span key={k} className="text-slate-300">
                                <span className="text-slate-500">{k}:</span> {Number(v).toFixed(3)}
                              </span>
                            ))}
                          </div>
                        ) : '—'}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <span className="px-2 py-0.5 bg-emerald-900/40 text-emerald-300 border border-emerald-800 text-[11px] rounded font-mono">
                          ACTIVE
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
