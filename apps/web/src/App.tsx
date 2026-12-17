import { lazy, Suspense } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import AppLayout from './components/layout/AppLayout';

const Login = lazy(() => import('./pages/Login'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Drivers = lazy(() => import('./pages/Drivers'));
const AIInsights = lazy(() => import('./pages/AIInsights'));
const Predictions = lazy(() => import('./pages/Predictions'));
const RaceExplorer = lazy(() => import('./pages/RaceExplorer'));
const Simulation = lazy(() => import('./pages/Simulation'));
const Telemetry = lazy(() => import('./pages/Telemetry'));
const Strategy = lazy(() => import('./pages/Strategy'));
const LiveRaceIntelligence = lazy(() => import('./pages/LiveRaceIntelligence'));
const ConstructorIntelligence = lazy(() => import('./pages/ConstructorIntelligence'));
const Circuits = lazy(() => import('./pages/Circuits'));
const Research = lazy(() => import('./pages/Research'));
const Admin = lazy(() => import('./pages/Admin'));

function PrivateRoute({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem('token');
  return token ? <>{children}</> : <Navigate to="/login" />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<div className="flex h-screen items-center justify-center">Loading...</div>}>
        <Routes>
          <Route path="/login" element={<Login />} />
          
          <Route path="/" element={<PrivateRoute><AppLayout /></PrivateRoute>}>
            <Route index element={<Dashboard />} />
            <Route path="live" element={<LiveRaceIntelligence />} />
            <Route path="races" element={<RaceExplorer />} />
            <Route path="drivers" element={<Drivers />} />
            <Route path="constructors" element={<ConstructorIntelligence />} />
            <Route path="circuits" element={<Circuits />} />
            <Route path="telemetry" element={<Telemetry />} />
            <Route path="strategy" element={<Strategy />} />
            <Route path="insights" element={<AIInsights />} />
            <Route path="predictions" element={<Predictions />} />
            <Route path="simulation" element={<Simulation />} />
            <Route path="research" element={<Research />} />
            <Route path="admin" element={<Admin />} />
          </Route>
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}

