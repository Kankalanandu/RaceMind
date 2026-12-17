import { Card, CardContent } from './Card';
import { ProvenanceIndicator } from './DataIndicators';

interface MetricCardProps {
  title: string;
  value: React.ReactNode;
  subtitle?: string;
  icon?: React.ElementType;
  provenanceType?: 'observed' | 'derived' | 'prediction' | 'simulation';
  source?: string;
  className?: string;
}

export function MetricCard({ title, value, subtitle, icon: Icon, provenanceType, source, className }: MetricCardProps) {
  return (
    <Card className={className}>
      <CardContent className="p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-medium text-slate-400 tracking-tight">{title}</h3>
          {Icon && <Icon className="h-4 w-4 text-slate-500" />}
        </div>
        
        <div className="flex items-baseline gap-2">
          <div className="text-2xl font-semibold text-slate-100">{value}</div>
        </div>
        
        {subtitle && (
          <p className="mt-1 text-xs text-slate-500">{subtitle}</p>
        )}

        {(provenanceType || source) && (
          <div className="mt-4 pt-4 border-t border-slate-800/50">
            <ProvenanceIndicator type={provenanceType} source={source} />
          </div>
        )}
      </CardContent>
    </Card>
  );
}
