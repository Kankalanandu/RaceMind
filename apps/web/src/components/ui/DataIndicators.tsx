import { Clock, Database } from 'lucide-react';
import { Badge } from './Badge';

interface DataFreshnessIndicatorProps {
  timestamp?: string;
  isLive?: boolean;
}

export function DataFreshnessIndicator({ timestamp, isLive }: DataFreshnessIndicatorProps) {
  if (isLive) {
    return (
      <div className="flex items-center gap-1.5 text-xs font-medium text-emerald-500">
        <span className="relative flex h-2 w-2">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
          <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
        </span>
        LIVE UPDATE
      </div>
    );
  }

  if (!timestamp) return null;

  const date = new Date(timestamp);
  return (
    <div className="flex items-center gap-1.5 text-xs text-slate-400" title={date.toLocaleString()}>
      <Clock className="h-3 w-3" />
      <span>Updated: {date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
    </div>
  );
}

interface ProvenanceIndicatorProps {
  source?: string;
  description?: string;
  type?: 'observed' | 'derived' | 'prediction' | 'simulation' | string;
}

export function ProvenanceIndicator({ source, description, type = 'observed' }: ProvenanceIndicatorProps) {
  const displaySource = description || source;
  const badgeType = ['observed', 'derived', 'prediction', 'simulation'].includes(type) ? type : 'observed';
  
  return (
    <div className="flex items-center gap-2">
      <Badge variant={badgeType as any}>
        {type.toUpperCase()}
      </Badge>
      {displaySource && (
        <div className="flex items-center gap-1 text-xs text-slate-500">
          <Database className="h-3 w-3" />
          {displaySource}
        </div>
      )}
    </div>
  );
}
