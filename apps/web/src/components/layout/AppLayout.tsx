import { useState } from 'react';
import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import { 
  Activity, BarChart2, Calendar, Car, Cpu, Database, Flag, LayoutDashboard, Map, Settings, TrendingUp, Users, Zap, LogOut, Menu, X
} from 'lucide-react';
import { ChampionshipProvider, useChampionship } from '../../contexts/ChampionshipContext';
import ChampionshipSelector from './ChampionshipSelector';
import { cn } from '../../lib/utils';
import { Button } from '../ui/Button';

const ALL_NAVIGATION = [
  { name: 'Dashboard', href: '/', icon: LayoutDashboard, requiredCapability: null },
  { name: 'Live Race', href: '/live', icon: Zap, requiredCapability: 'live' },
  { name: 'Race Explorer', href: '/races', icon: Flag, requiredCapability: 'results' },
  { name: 'Driver Intelligence', href: '/drivers', icon: Users, requiredCapability: null },
  { name: 'Constructor Intelligence', href: '/constructors', icon: Car, requiredCapability: null },
  { name: 'Circuit Intelligence', href: '/circuits', icon: Map, requiredCapability: null },
  { name: 'Telemetry', href: '/telemetry', icon: Activity, requiredCapability: 'telemetry' },
  { name: 'Strategy', href: '/strategy', icon: Calendar, requiredCapability: 'strategy' },
  { name: 'AI Insights', href: '/insights', icon: Cpu, requiredCapability: 'ai' },
  { name: 'Predictions', href: '/predictions', icon: TrendingUp, requiredCapability: 'ml' },
  { name: 'Simulation', href: '/simulation', icon: BarChart2, requiredCapability: 'simulation' },
  { name: 'Research / Data', href: '/research', icon: Database, requiredCapability: null },
  { name: 'Administration', href: '/admin', icon: Settings, requiredCapability: null },
];

function AppLayoutInner() {
  const location = useLocation();
  const navigate = useNavigate();
  const { selectedChampionship } = useChampionship();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLogout = () => {
    localStorage.removeItem('token');
    navigate('/login');
  };

  const closeMobileMenu = () => setMobileMenuOpen(false);

  // Filter navigation based on selected championship's capabilities
  const navigation = ALL_NAVIGATION.filter(item => {
    if (!item.requiredCapability) return true;
    if (!selectedChampionship) return true;
    const caps = selectedChampionship.configuration?.capabilities || [];
    return caps.includes(item.requiredCapability);
  });

  return (
    <div className="min-h-screen bg-slate-950 text-slate-200 font-sans flex flex-col md:flex-row">
      {/* Mobile Top Bar */}
      <div className="md:hidden flex items-center justify-between h-16 px-4 border-b border-slate-800 bg-slate-900 shrink-0">
        <div className="flex items-center gap-2 text-white font-bold text-lg tracking-tight">
          <Zap className="h-5 w-5 text-blue-500" />
          RaceMind
        </div>
        <div className="flex items-center gap-2">
          <ChampionshipSelector />
          <Button variant="ghost" size="icon" onClick={() => setMobileMenuOpen(!mobileMenuOpen)}>
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </Button>
        </div>
      </div>

      {/* Sidebar */}
      <aside className={cn(
        "fixed inset-y-0 left-0 z-50 w-64 border-r border-slate-800 bg-slate-900 flex flex-col transition-transform duration-200 ease-in-out md:static md:translate-x-0",
        mobileMenuOpen ? "translate-x-0" : "-translate-x-full"
      )}>
        <div className="h-16 hidden md:flex items-center px-6 border-b border-slate-800 shrink-0">
          <div className="flex items-center gap-2 text-white font-bold text-xl tracking-tight">
            <Zap className="h-6 w-6 text-blue-500" />
            RaceMind
          </div>
        </div>
        
        <nav className="flex-1 overflow-y-auto py-4 px-3 space-y-1" aria-label="Sidebar Navigation">
          {navigation.map((item) => {
            const isActive = location.pathname === item.href;
            return (
              <Link
                key={item.name}
                to={item.href}
                onClick={closeMobileMenu}
                className={cn(
                  "flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium transition-colors",
                  isActive
                    ? "bg-blue-600/10 text-blue-400"
                    : "text-slate-400 hover:bg-slate-800 hover:text-slate-200"
                )}
                aria-current={isActive ? "page" : undefined}
              >
                <item.icon className={cn("h-5 w-5", isActive ? "text-blue-400" : "text-slate-500")} aria-hidden="true" />
                {item.name}
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800">
          <button 
            onClick={handleLogout}
            className="flex items-center gap-3 px-3 py-2 w-full rounded-md text-sm font-medium text-slate-400 hover:bg-slate-800 hover:text-slate-200 transition-colors"
          >
            <LogOut className="h-5 w-5 text-slate-500" aria-hidden="true" />
            Sign out
          </button>
        </div>
      </aside>

      {/* Mobile backdrop overlay */}
      {mobileMenuOpen && (
        <div 
          className="fixed inset-0 bg-slate-950/80 z-40 md:hidden" 
          onClick={closeMobileMenu} 
          aria-hidden="true"
        />
      )}

      {/* Main Content */}
      <main className="flex-1 flex flex-col min-h-0 overflow-hidden w-full relative">
        <header className="hidden md:flex h-16 border-b border-slate-800 bg-slate-900/50 items-center justify-between px-8 shrink-0">
          <h1 className="text-lg font-semibold text-slate-100">
            {navigation.find(n => n.href === location.pathname)?.name || 'RaceMind'}
          </h1>
          <ChampionshipSelector />
        </header>
        <div className="flex-1 overflow-auto p-4 md:p-8">
          <div className="max-w-7xl mx-auto w-full">
            <Outlet />
          </div>
        </div>
      </main>
    </div>
  );
}

export default function AppLayout() {
  return (
    <ChampionshipProvider>
      <AppLayoutInner />
    </ChampionshipProvider>
  );
}
