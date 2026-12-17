import React, { createContext, useContext, useState, useEffect } from 'react';
import { getApiBaseUrl } from '../lib/env';

export interface Championship {
  id: number;
  name: string;
  short_name?: string | null;
  configuration: Record<string, any> | null;
  capabilities?: string[] | null;
}

interface ChampionshipContextType {
  championships: Championship[];
  selectedChampionship: Championship | null;
  setSelectedChampionshipId: (id: number) => void;
  isLoading: boolean;
}

const ChampionshipContext = createContext<ChampionshipContextType>({
  championships: [],
  selectedChampionship: null,
  setSelectedChampionshipId: () => {},
  isLoading: true,
});

export const useChampionship = () => useContext(ChampionshipContext);

export const ChampionshipProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [championships, setChampionships] = useState<Championship[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchChampionships = async () => {
      try {
        const token = localStorage.getItem('token');
        if (!token) return;
        
        const apiBase = getApiBaseUrl();
        const res = await fetch(`${apiBase}/championships`, {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });
        
        if (res.ok) {
          const data = await res.json();
          setChampionships(data);
          
          const savedId = localStorage.getItem('selectedChampionshipId');
          if (savedId && data.find((c: Championship) => c.id === parseInt(savedId))) {
            setSelectedId(parseInt(savedId));
          } else if (data.length > 0) {
            setSelectedId(data[0].id);
          }
        }
      } catch (err) {
        console.error("Failed to fetch championships", err);
      } finally {
        setIsLoading(false);
      }
    };
    
    fetchChampionships();
  }, []);

  const handleSelect = (id: number) => {
    setSelectedId(id);
    localStorage.setItem('selectedChampionshipId', id.toString());
  };

  const selectedChampionship = championships.find(c => c.id === selectedId) || null;

  return (
    <ChampionshipContext.Provider value={{
      championships,
      selectedChampionship,
      setSelectedChampionshipId: handleSelect,
      isLoading
    }}>
      {children}
    </ChampionshipContext.Provider>
  );
};
