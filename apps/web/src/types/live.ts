export interface TimingTowerEntry {
  position: number;
  driver_id: number;
  driver_code: string;
  driver_name: string;
  constructor_name: string;
  gap_to_leader: number | null;
  interval_to_ahead: number | null;
  last_lap_time: number | null;
  best_lap_time: number | null;
  current_lap: number;
  current_compound: string;
  tyre_age: number;
  pit_stops: number;
  s1_status: string;
  s2_status: string;
  s3_status: string;
  status: string;
}

export interface LiveSessionState {
  session_id: number;
  session_name: string;
  race_name: string;
  circuit_name: string;
  current_lap: number;
  total_laps: number;
  track_status: string;
  safety_car: string;
  air_temp: number;
  track_temp: number;
  session_time_seconds: number;
  is_replay: boolean;
  total_drivers: number;
}

export interface LiveRaceControlItem {
  id: number;
  timestamp: string;
  lap_number: number | null;
  category: string;
  message: string;
}

export interface UndercutThreat {
  driver_code: string;
  gap_seconds: number;
  threat_level: string;
  projected_gain_seconds: number;
}

export interface LivePitWindowAlert {
  driver_code: string;
  pit_window_status: string;
  recommended_lap: number;
  estimated_pit_loss: number;
  undercut_threats: UndercutThreat[];
}

export interface TelemetryPoint {
  distance: number;
  driver_1_speed: number | null;
  driver_2_speed: number | null;
  driver_1_throttle: number | null;
  driver_2_throttle: number | null;
  driver_1_brake: number | null;
  driver_2_brake: number | null;
  speed_delta: number | null;
}

export interface LiveTelemetryComparison {
  session_id: number;
  lap_number: number;
  driver_1: string;
  driver_2: string;
  samples: TelemetryPoint[];
}

export type ConnectionStatus =
  | 'LIVE'
  | 'CONNECTING'
  | 'RECONNECTING'
  | 'POLLING FALLBACK'
  | 'OFFLINE';
