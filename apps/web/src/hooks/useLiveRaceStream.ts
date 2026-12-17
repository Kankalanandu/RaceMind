import { useEffect, useRef, useState, useCallback } from 'react';
import { api } from '../lib/api';
import { getWebSocketUrl } from '../lib/env';
import type {
  ConnectionStatus,
  LivePitWindowAlert,
  LiveRaceControlItem,
  LiveSessionState,
  LiveTelemetryComparison,
  TimingTowerEntry,
} from '../types/live';

interface UseLiveRaceStreamProps {
  sessionId: number;
  driver1: string;
  driver2: string;
  isPlaying: boolean;
}

export function useLiveRaceStream({
  sessionId,
  driver1,
  driver2,
  isPlaying,
}: UseLiveRaceStreamProps) {
  const [state, setState] = useState<LiveSessionState | null>(null);
  const [timingTower, setTimingTower] = useState<TimingTowerEntry[]>([]);
  const [raceControl, setRaceControl] = useState<LiveRaceControlItem[]>([]);
  const [pitAlerts, setPitAlerts] = useState<LivePitWindowAlert[]>([]);
  const [telemetry, setTelemetry] = useState<LiveTelemetryComparison | null>(null);

  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus>('CONNECTING');
  const [freshnessMs, setFreshnessMs] = useState<number | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectAttemptRef = useRef<number>(0);
  const reconnectTimerRef = useRef<any>(null);
  const heartbeatTimerRef = useRef<any>(null);
  const pollingTimerRef = useRef<any>(null);
  const lastSequenceRef = useRef<number>(0);
  const isComponentMounted = useRef<boolean>(true);
  const connectRef = useRef<() => void>(() => {});

  // 1. Controlled HTTP Polling Fallback
  const fetchLiveDataHTTP = useCallback((targetLap?: number) => {
    if (!sessionId) return;
    const lapQuery = targetLap ? `?lap=${targetLap}` : '';
    Promise.all([
      api.get(`/live/sessions/${sessionId}/state${lapQuery}`),
      api.get(`/live/sessions/${sessionId}/timing-tower${lapQuery}`),
      api.get(`/live/sessions/${sessionId}/race-control${lapQuery}`),
      api.get(`/live/sessions/${sessionId}/pit-alerts${lapQuery}`),
      api.get(
        `/live/sessions/${sessionId}/telemetry-comparison?driver_1=${driver1}&driver_2=${driver2}${
          lapQuery ? `&lap=${targetLap}` : ''
        }`
      ),
    ])
      .then(([stRes, ttRes, rcRes, paRes, telemRes]) => {
        if (!isComponentMounted.current) return;
        setState(stRes.data);
        setTimingTower(ttRes.data || []);
        setRaceControl(rcRes.data || []);
        setPitAlerts(paRes.data || []);
        setTelemetry(telemRes.data || null);
        setLoading(false);
        setFreshnessMs(250);
      })
      .catch((err) => {
        console.error('HTTP Polling Fallback Error:', err);
      });
  }, [sessionId, driver1, driver2]);

  // Handle Play/Pause Auto-Tick when in Polling Fallback mode
  useEffect(() => {
    if (connectionStatus === 'POLLING FALLBACK') {
      // Immediate initial load
      fetchLiveDataHTTP();

      if (isPlaying && sessionId) {
        pollingTimerRef.current = setInterval(() => {
          api.post(`/live/sessions/${sessionId}/tick?step=1`)
            .then((res) => {
              fetchLiveDataHTTP(res.data.current_lap);
            })
            .catch(console.error);
        }, 2500);
      } else {
        if (pollingTimerRef.current) clearInterval(pollingTimerRef.current);
      }
    } else {
      if (pollingTimerRef.current) clearInterval(pollingTimerRef.current);
    }

    return () => {
      if (pollingTimerRef.current) clearInterval(pollingTimerRef.current);
    };
  }, [connectionStatus, isPlaying, sessionId, fetchLiveDataHTTP]);

  // Handle Play/Pause Auto-Tick when in LIVE WebSocket mode
  useEffect(() => {
    let tickInterval: any = null;
    if (connectionStatus === 'LIVE' && isPlaying && sessionId) {
      tickInterval = setInterval(() => {
        // Post tick to backend, which advances and broadcasts to WebSocket subscribers
        api.post(`/live/sessions/${sessionId}/tick?step=1`).catch(console.error);
      }, 2500);
    }
    return () => {
      if (tickInterval) clearInterval(tickInterval);
    };
  }, [connectionStatus, isPlaying, sessionId]);

  // 2. WebSocket Connection and Stream Management
  const connectWebSocket = useCallback(() => {
    if (!sessionId) return;

    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }

    setConnectionStatus(reconnectAttemptRef.current > 0 ? 'RECONNECTING' : 'CONNECTING');

    const token = localStorage.getItem('token') || '';
    if (!token) {
      setConnectionStatus('POLLING FALLBACK');
      return;
    }

    const wsUrl = getWebSocketUrl();

    const socket = new WebSocket(wsUrl);
    wsRef.current = socket;

    socket.onopen = () => {
      if (!isComponentMounted.current) return;
      // Authenticate via post-connect envelope so JWTs are never exposed in URL query strings
      socket.send(
        JSON.stringify({
          type: 'authenticate',
          token,
        })
      );
    };

    socket.onmessage = (event) => {
      if (!isComponentMounted.current) return;
      try {
        const envelope = JSON.parse(event.data);
        if (envelope.timestamp) {
          const lag = Date.now() - new Date(envelope.timestamp).getTime();
          setFreshnessMs(Math.max(0, lag));
        }

        switch (envelope.type) {
          case 'connection_status': {
            if (envelope.payload?.authenticated) {
              reconnectAttemptRef.current = 0;
              setConnectionStatus('LIVE');

              socket.send(
                JSON.stringify({
                  type: 'subscribe',
                  session_id: sessionId,
                  driver_1: driver1,
                  driver_2: driver2,
                })
              );

              if (heartbeatTimerRef.current) clearInterval(heartbeatTimerRef.current);
              heartbeatTimerRef.current = setInterval(() => {
                if (socket.readyState === WebSocket.OPEN) {
                  socket.send(JSON.stringify({ type: 'ping', client_time: Date.now() }));
                }
              }, 15000);
            }
            break;
          }

          case 'initial_snapshot': {
            const p = envelope.payload;
            if (p) {
              if (p.session_state) setState(p.session_state);
              if (p.timing_tower) setTimingTower(p.timing_tower);
              if (p.race_control) setRaceControl(p.race_control);
              if (p.pit_alerts) setPitAlerts(p.pit_alerts);
              if (p.telemetry) setTelemetry(p.telemetry);
              setLoading(false);
              lastSequenceRef.current = envelope.sequence || 0;
            }
            break;
          }

          case 'timing_update': {
            // Sequence gap detection
            if (
              envelope.sequence &&
              lastSequenceRef.current &&
              envelope.sequence > lastSequenceRef.current + 1
            ) {
              // Gap detected: request fresh snapshot to prevent desync
              if (socket.readyState === WebSocket.OPEN) {
                socket.send(
                  JSON.stringify({
                    type: 'request_snapshot',
                    session_id: sessionId,
                    driver_1: driver1,
                    driver_2: driver2,
                  })
                );
              }
            }
            if (envelope.payload?.timing_tower) {
              setTimingTower(envelope.payload.timing_tower);
            }
            lastSequenceRef.current = envelope.sequence || lastSequenceRef.current;
            break;
          }

          case 'session_status': {
            if (envelope.payload?.session_state) {
              setState(envelope.payload.session_state);
            }
            break;
          }

          case 'race_control': {
            if (envelope.payload?.race_control) {
              setRaceControl(envelope.payload.race_control);
            }
            break;
          }

          case 'pit_alerts': {
            if (envelope.payload?.pit_alerts) {
              setPitAlerts(envelope.payload.pit_alerts);
            }
            break;
          }

          case 'telemetry_update': {
            if (envelope.payload) {
              setTelemetry(envelope.payload);
            }
            break;
          }

          case 'pong':
            // Heartbeat confirmed
            break;

          case 'error':
            console.warn('WebSocket Server Error Envelope:', envelope.payload);
            break;

          default:
            break;
        }
      } catch (err) {
        console.error('Error parsing WebSocket message:', err);
      }
    };

    socket.onerror = () => {
      if (!isComponentMounted.current) return;
      setConnectionStatus('POLLING FALLBACK');
    };

    socket.onclose = (event) => {
      if (!isComponentMounted.current) return;
      if (heartbeatTimerRef.current) clearInterval(heartbeatTimerRef.current);

      // Transition to fallback
      setConnectionStatus('POLLING FALLBACK');

      // Schedule reconnect with bounded exponential backoff + jitter
      const attempt = reconnectAttemptRef.current;
      const delay = Math.min(10000, 1000 * Math.pow(1.5, attempt)) + Math.random() * 500;
      reconnectAttemptRef.current = attempt + 1;

      console.log(`WebSocket closed (code ${event.code}). Retrying in ${Math.round(delay)}ms...`);
      reconnectTimerRef.current = setTimeout(() => {
        if (isComponentMounted.current) {
          connectRef.current();
        }
      }, delay);
    };
  }, [sessionId, driver1, driver2]);

  useEffect(() => {
    connectRef.current = connectWebSocket;
  }, [connectWebSocket]);

  // Connect on mount or session/driver change
  useEffect(() => {
    isComponentMounted.current = true;
    connectWebSocket();

    return () => {
      isComponentMounted.current = false;
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
      if (reconnectTimerRef.current) clearTimeout(reconnectTimerRef.current);
      if (heartbeatTimerRef.current) clearInterval(heartbeatTimerRef.current);
      if (pollingTimerRef.current) clearInterval(pollingTimerRef.current);
    };
  }, [connectWebSocket]);

  // Replay control helper actions
  const stepForward = useCallback(() => {
    if (!sessionId) return;
    api.post(`/live/sessions/${sessionId}/tick?step=1`).catch(console.error);
  }, [sessionId]);

  const seekLap = useCallback(
    (lap: number) => {
      if (!sessionId) return;
      api.post(`/live/sessions/${sessionId}/set-lap?lap=${lap}`).catch(console.error);
    },
    [sessionId]
  );

  const resetReplay = useCallback(() => {
    if (!sessionId) return;
    api.post(`/live/sessions/${sessionId}/reset`).catch(console.error);
  }, [sessionId]);

  const refreshSnapshot = useCallback(() => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: 'request_snapshot',
          session_id: sessionId,
          driver_1: driver1,
          driver_2: driver2,
        })
      );
    } else {
      fetchLiveDataHTTP();
    }
  }, [sessionId, driver1, driver2, fetchLiveDataHTTP]);

  return {
    state,
    timingTower,
    raceControl,
    pitAlerts,
    telemetry,
    connectionStatus,
    freshnessMs,
    loading,
    stepForward,
    seekLap,
    resetReplay,
    refreshSnapshot,
  };
}
