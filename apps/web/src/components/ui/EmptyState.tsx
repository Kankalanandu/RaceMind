import { AlertCircle } from 'lucide-react';

interface EmptyStateProps {
  title: string;
  description: string;
  icon?: React.ElementType;
}

export default function EmptyState({ title, description, icon: Icon = AlertCircle }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center py-20 px-4 text-center rounded-lg border border-dashed border-slate-800 bg-slate-900/20">
      <div className="h-12 w-12 rounded-full bg-slate-800 flex items-center justify-center mb-4">
        <Icon className="h-6 w-6 text-slate-400" />
      </div>
      <h3 className="text-lg font-medium text-slate-200 mb-2">{title}</h3>
      <p className="text-sm text-slate-400 max-w-md">
        {description}
      </p>
    </div>
  );
}
