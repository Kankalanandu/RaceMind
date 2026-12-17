import { Trophy } from 'lucide-react';
import { useChampionship } from '../../contexts/ChampionshipContext';

export default function ChampionshipSelector() {
  const { championships, selectedChampionship, setSelectedChampionshipId, isLoading } = useChampionship();

  if (isLoading) {
    return (
      <div className="h-9 px-3 py-1.5 flex items-center justify-center rounded-md bg-slate-800 animate-pulse w-32">
        <div className="h-2 w-16 bg-slate-700 rounded"></div>
      </div>
    );
  }

  if (championships.length === 0) {
    return null;
  }

  return (
    <div className="relative inline-flex items-center">
      <div className="absolute left-3 flex items-center pointer-events-none">
        <Trophy className="h-4 w-4 text-blue-500" />
      </div>
      <select
        value={selectedChampionship?.id || ''}
        onChange={(e) => setSelectedChampionshipId(Number(e.target.value))}
        className="h-9 pl-9 pr-8 py-1.5 bg-slate-900 border border-slate-700 text-slate-200 text-sm font-medium rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 appearance-none hover:bg-slate-800 transition-colors cursor-pointer"
        style={{
          backgroundImage: `url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 20 20'%3e%3cpath stroke='%236b7280' stroke-linecap='round' stroke-linejoin='round' stroke-width='1.5' d='M6 8l4 4 4-4'/%3e%3c/svg%3e")`,
          backgroundPosition: `right 0.5rem center`,
          backgroundRepeat: `no-repeat`,
          backgroundSize: `1.5em 1.5em`,
        }}
        aria-label="Select Championship"
      >
        {championships.map((champ) => (
          <option key={champ.id} value={champ.id}>
            {champ.name}
          </option>
        ))}
      </select>
    </div>
  );
}
