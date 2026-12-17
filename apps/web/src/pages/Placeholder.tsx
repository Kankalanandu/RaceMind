import EmptyState from '../components/ui/EmptyState';
import { Settings } from 'lucide-react';

interface PlaceholderProps {
  title: string;
}

export default function Placeholder({ title }: PlaceholderProps) {
  return (
    <EmptyState
      icon={Settings}
      title={`${title} - Coming Soon`}
      description="This module is planned for a future architecture phase. No mock data is presented to preserve system integrity."
    />
  );
}
