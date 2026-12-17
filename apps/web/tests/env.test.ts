import assert from 'node:assert/strict';
import test from 'node:test';

import { resolveApiBaseUrl, resolveWebSocketUrl } from '../src/lib/env.ts';

test('defaults cleanly for local dev and same-origin Nginx deployments', () => {
  assert.equal(resolveApiBaseUrl({}, 'http:'), '/api/v1');
  assert.equal(resolveWebSocketUrl({}, 'http:', '127.0.0.1:8080'), 'ws://127.0.0.1:8080/ws/live');
  assert.equal(resolveWebSocketUrl({}, 'https:', 'racemind.pages.dev'), 'wss://racemind.pages.dev/ws/live');
});

test('uses configured HTTPS API and derives secure WSS WebSocket URL in decoupled production', () => {
  const env = {
    PROD: true,
    VITE_API_URL: 'https://racemind-api.onrender.com/api/v1/',
    VITE_REQUIRE_EXPLICIT_API: 'true',
  };
  assert.equal(resolveApiBaseUrl(env, 'https:'), 'https://racemind-api.onrender.com/api/v1');
  assert.equal(resolveWebSocketUrl(env, 'https:', 'racemind.pages.dev'), 'wss://racemind-api.onrender.com/ws/live');
});

test('respects independent VITE_WS_URL when configured', () => {
  const env = {
    PROD: true,
    VITE_API_URL: 'https://api.example.com/api/v1',
    VITE_WS_URL: 'wss://ws.example.com/ws/live/',
  };
  assert.equal(resolveWebSocketUrl(env, 'https:', 'app.example.com'), 'wss://ws.example.com/ws/live');
});

test('produces clear errors when decoupled production URL is missing or insecure over HTTPS', () => {
  assert.throws(
    () => resolveApiBaseUrl({ PROD: true, VITE_REQUIRE_EXPLICIT_API: 'true' }, 'https:'),
    /VITE_API_URL must be configured/
  );
  assert.throws(
    () => resolveApiBaseUrl({ PROD: true, VITE_API_URL: 'http://insecure.onrender.com/api/v1' }, 'https:'),
    /cannot target an insecure http:\/\//
  );
  assert.throws(
    () => resolveWebSocketUrl({ PROD: true, VITE_WS_URL: 'ws://insecure.onrender.com/ws/live' }, 'https:', 'app.pages.dev'),
    /requires secure wss:\/\//
  );
});
