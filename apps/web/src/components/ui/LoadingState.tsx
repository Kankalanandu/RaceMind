import { Loader2 } from 'lucide-react';

interface LoadingStateProps {
  message?: string;
  fullScreen?: boolean;
}

export default function LoadingState({ message = "Loading...", fullScreen = false }: LoadingStateProps) {
  const containerClasses = fullScreen 
    ? "flex flex-col items-center justify-center min-h-[50vh] p-8"
    : "flex flex-col items-center justify-center p-8";

  return (
    <div className={containerClasses}>
      <Loader2 className="h-8 w-8 text-blue-500 animate-spin mb-4" />
      <p className="text-sm text-slate-400">{message}</p>
    </div>
  );
}
