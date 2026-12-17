export interface FrontendEnvConfig {
  VITE_API_URL?: string;
  VITE_WS_URL?: string;
  VITE_REQUIRE_EXPLICIT_API?: string;
  PROD?: boolean;
  DEV?: boolean;
}

const DEFAULT_API_BASE = '/api/v1';

function readRuntimeProtocol(): string {
  return typeof window !== 'undefined' && window.location ? window.location.protocol : 'http:';
}

function readRuntimeHost(): string {
  return typeof window !== 'undefined' && window.location ? window.location.host : 'localhost:5173';
}

function isLoopbackHost(hostname: string): boolean {
  return hostname === 'localhost' || hostname === '127.0.0.1' || hostname === '[::1]';
}

export function resolveApiBaseUrl(
  env: FrontendEnvConfig,
  pageProtocol: string = readRuntimeProtocol()
): string {
  const raw = env.VITE_API_URL?.trim();
  const requireExplicit = env.VITE_REQUIRE_EXPLICIT_API === 'true';

  if (!raw) {
    if (env.PROD && requireExplicit) {
      throw new Error(
        'RaceMind configuration error: VITE_API_URL must be configured when VITE_REQUIRE_EXPLICIT_API=true.'
      );
    }
    return DEFAULT_API_BASE;
  }

  if (raw.startsWith('/')) {
    return raw.replace(/\/+$/, '') || '/';
  }

  let parsed: URL;
  try {
    parsed = new URL(raw);
  } catch {
    throw new Error(`RaceMind configuration error: Invalid VITE_API_URL "${raw}".`);
  }

  if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
    throw new Error(`RaceMind configuration error: VITE_API_URL must use http(s), got "${parsed.protocol}".`);
  }

  if (pageProtocol === 'https:' && parsed.protocol === 'http:' && !isLoopbackHost(parsed.hostname)) {
    throw new Error(
      'RaceMind security error: HTTPS deployment cannot target an insecure http:// VITE_API_URL.'
    );
  }

  return raw.replace(/\/+$/, '');
}

export function resolveWebSocketUrl(
  env: FrontendEnvConfig,
  pageProtocol: string = readRuntimeProtocol(),
  pageHost: string = readRuntimeHost()
): string {
  const rawWs = env.VITE_WS_URL?.trim();
  const requireExplicit = env.VITE_REQUIRE_EXPLICIT_API === 'true';

  if (rawWs) {
    let parsed: URL;
    try {
      parsed = new URL(rawWs);
    } catch {
      throw new Error(`RaceMind configuration error: Invalid VITE_WS_URL "${rawWs}".`);
    }
    if (parsed.protocol !== 'ws:' && parsed.protocol !== 'wss:') {
      throw new Error(`RaceMind configuration error: VITE_WS_URL must use ws(s), got "${parsed.protocol}".`);
    }
    if (pageProtocol === 'https:' && parsed.protocol === 'ws:' && !isLoopbackHost(parsed.hostname)) {
      throw new Error(
        'RaceMind security error: HTTPS deployment requires secure wss:// for VITE_WS_URL.'
      );
    }
    return rawWs.replace(/\/+$/, '');
  }

  const rawApi = env.VITE_API_URL?.trim();
  if (rawApi && (rawApi.startsWith('http://') || rawApi.startsWith('https://'))) {
    const apiUrl = new URL(rawApi);
    if (pageProtocol === 'https:' && apiUrl.protocol === 'http:' && !isLoopbackHost(apiUrl.hostname)) {
      throw new Error(
        'RaceMind security error: HTTPS deployment cannot derive an insecure ws:// endpoint.'
      );
    }
    const wsProtocol = apiUrl.protocol === 'https:' || pageProtocol === 'https:' ? 'wss:' : 'ws:';
    return `${wsProtocol}//${apiUrl.host}/ws/live`;
  }

  if (env.PROD && requireExplicit) {
    throw new Error(
      'RaceMind configuration error: VITE_WS_URL or absolute VITE_API_URL must be configured when VITE_REQUIRE_EXPLICIT_API=true.'
    );
  }

  const sameOriginProto = pageProtocol === 'https:' ? 'wss:' : 'ws:';
  return `${sameOriginProto}//${pageHost}/ws/live`;
}

export function getApiBaseUrl(): string {
  return resolveApiBaseUrl(import.meta.env);
}

export function getWebSocketUrl(): string {
  return resolveWebSocketUrl(import.meta.env);
}
