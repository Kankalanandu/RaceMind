import { useEffect, useState } from 'react';
import { api } from '../lib/api';
import EmptyState from '../components/ui/EmptyState';
import { Loader2, Trophy, Flag, Factory } from 'lucide-react';
import { PageHeader } from '../components/ui/Headers';
import { ProvenanceIndicator } from '../components/ui/DataIndicators';
import { MetricCard } from '../components/ui/MetricCard';
import { Card, CardHeader, CardContent, CardTitle } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';

interface Season {
  id: number;
  year: number;
}

interface Constructor {
  id: number;
  name: string;
}

interface AnalyticsMetric {
  metric: string;
  value: any;
  unit: string;
  data_status: 'AVAILABLE' | 'PARTIAL' | 'INSUFFICIENT_DATA' | 'UNAVAILABLE';
}

interface ConstructorSeasonPerformance {
  constructor_id: number;
  season_id: number;
  total_points: AnalyticsMetric;
  average_finish: AnalyticsMetric;
}

export default function ConstructorIntelligence() {
  const [seasons, setSeasons] = useState<Season[]>([]);
  const [selectedSeasonId, setSelectedSeasonId] = useState<number | null>(null);
  
  const [constructors, setConstructors] = useState<Constructor[]>([]);
  const [selectedConstructorId, setSelectedConstructorId] = useState<number | null>(null);

  const [analytics, setAnalytics] = useState<ConstructorSeasonPerformance | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingAnalytics, setLoadingAnalytics] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    async function init() {
      try {
        const [seasonsRes, constructorsRes] = await Promise.all([
          api.get('/events/seasons'),
          api.get('/events/constructors')
        ]);
        setSeasons(seasonsRes.data.sort((a: Season, b: Season) => b.year - a.year));
        setConstructors(constructorsRes.data);
        if (seasonsRes.data.length > 0) setSelectedSeasonId(seasonsRes.data[0].id);
      } catch {
        setError('Failed to load initial data.');
      } finally {
        setLoading(false);
      }
    }
    init();
  }, []);

  useEffect(() => {
    if (!selectedSeasonId || !selectedConstructorId) return;
    
    async function fetchAnalytics() {
      setLoadingAnalytics(true);
      try {
        const response = await api.get(`/analytics/seasons/${selectedSeasonId}/constructors/${selectedConstructorId}`);
        setAnalytics(response.data);
      } catch {
        setAnalytics(null);
      } finally {
        setLoadingAnalytics(false);
      }
    }
    fetchAnalytics();
  }, [selectedSeasonId, selectedConstructorId]);

  if (loading) {
    return <div className="flex justify-center items-center h-64"><Loader2 className="h-8 w-8 text-blue-500 animate-spin" /></div>;
  }

  if (error) {
    return <div className="bg-red-900/20 border border-red-900/50 rounded-lg p-4 text-red-400">{error}</div>;
  }

  if (constructors.length === 0) {
    return <EmptyState icon={Factory} title="No Constructors Found" description="There are currently no constructors in the database." />;
  }

  return (
    <div className="space-y-6">
      <PageHeader 
        title="Constructor Intelligence" 
        description="Comprehensive season-long analytical profiles for constructors."
      >
        <ProvenanceIndicator 
          type="derived" 
          description="Deterministic Analytics" 
        />
      </PageHeader>

      <div className="flex flex-col md:flex-row gap-4 mb-6">
        <select
          className="bg-slate-900 border border-slate-700 text-slate-100 rounded-md px-4 py-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
          value={selectedSeasonId || ''}
          onChange={(e) => setSelectedSeasonId(Number(e.target.value))}
        >
          <option value="" disabled>Select Season</option>
          {seasons.map(s => <option key={s.id} value={s.id}>{s.year}</option>)}
        </select>
        
        <select
          className="bg-slate-900 border border-slate-700 text-slate-100 rounded-md px-4 py-2 focus:ring-blue-500 focus:border-blue-500 outline-none flex-1"
          value={selectedConstructorId || ''}
          onChange={(e) => setSelectedConstructorId(Number(e.target.value))}
        >
          <option value="" disabled>Select Constructor for Intelligence Report</option>
          {constructors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
      </div>

      {!selectedConstructorId ? (
         <EmptyState icon={Factory} title="Select a Constructor" description="Choose a constructor and season to view analytical intelligence." />
      ) : loadingAnalytics ? (
        <div className="flex justify-center items-center h-64"><Loader2 className="h-8 w-8 text-blue-500 animate-spin" /></div>
      ) : analytics ? (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <MetricCard 
              title="Constructor Season Points" 
              value={analytics.total_points.data_status === 'AVAILABLE' ? analytics.total_points.value : '--'} 
              icon={Trophy} 
              subtitle={analytics.total_points.data_status !== 'AVAILABLE' ? analytics.total_points.data_status : undefined}
            />
            <MetricCard 
              title="Classified Finish (Avg)" 
              value={analytics.average_finish.data_status === 'AVAILABLE' ? `P${analytics.average_finish.value}` : '--'} 
              icon={Flag} 
              subtitle={analytics.average_finish.data_status !== 'AVAILABLE' ? analytics.average_finish.data_status : undefined}
            />
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Constructor Advanced Analytics</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex justify-between items-center text-sm border-b border-slate-800 pb-2">
                  <span className="text-slate-400">Driver Pace Comparison</span>
                  <Badge variant="secondary" className="font-mono text-[10px]">UNAVAILABLE - REQUIRES TELEMETRY DATA</Badge>
                </div>
                <div className="flex justify-between items-center text-sm border-b border-slate-800 pb-2">
                  <span className="text-slate-400">Pit Stop Efficiency</span>
                  <Badge variant="secondary" className="font-mono text-[10px]">UNAVAILABLE - REQUIRES PIT DATA</Badge>
                </div>
              </div>
              <p className="text-xs text-slate-500 mt-4 italic">
                Note: Advanced constructor analytics require data ingestion phases 6-8 to complete.
              </p>
            </CardContent>
          </Card>
        </div>
      ) : (
        <EmptyState icon={Factory} title="Analysis Error" description="Could not compute analytics for the selected constructor." />
      )}
    </div>
  );
}
