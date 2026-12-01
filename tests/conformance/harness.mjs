// Test harness for VITA protocol v4 conformance. Starts an owned server binary
// (VITA_SERVER) in memory mode with a synthetic token; never reads .env.
import { spawn } from 'node:child_process';
import net from 'node:net';
import crypto from 'node:crypto';
import path from 'node:path';
import assert from 'node:assert/strict';

export const TOKEN = 'conformance-token-at-least-24-characters';
export const PROTOCOL_VERSION = 4;
// Published programs, gamemodes and fixtures (scripts/Test-Vita.ps1).
export const stage = (...parts) => path.join(process.env.VITA_STAGE ?? 'VITA_STAGE-not-set', ...parts);

async function freePort() {
  return new Promise((resolve, reject) => {
    const probe = net.createServer();
    probe.once('error', reject);
    probe.listen(0, '127.0.0.1', () => {
      const { port } = probe.address();
      probe.close(() => resolve(port));
    });
  });
}

export async function startServer({ readyTimeoutMs, env = {} } = {}) {
  const binary = process.env.VITA_SERVER;
  assert.ok(binary, 'set VITA_SERVER to the server executable');
  const port = await freePort();
  const childEnv = { PATH: process.env.PATH, VITA_CONFIG: 'none', VITA_STOP_ON_STDIN: '1',
    VITA_STORAGE: 'memory', VITA_JOIN_TOKEN: TOKEN,
    VITA_BIND: `127.0.0.1:${port}`, ...env };
  if (readyTimeoutMs !== undefined) childEnv.VITA_READY_TIMEOUT_MS = String(readyTimeoutMs);
  const child = spawn(binary, [], { env: childEnv, stdio: ['pipe', 'pipe', 'pipe'] });
  child.stdin.on('error', () => {});
  let log = '';
  child.stdout.on('data', d => { log += d; });
  child.stderr.on('data', d => { log += d; });
  const exited = new Promise(resolve => child.once('exit', (code, signal) => resolve({ code, signal })));
  const server = {
    port, child, exited,
    url: `ws://127.0.0.1:${port}/v1/ws`,
    log: () => log,
    async status() {
      const response = await fetch(`http://127.0.0.1:${port}/v1/status`);
      return response.json();
    },
    async waitStatus(predicate, ms = 3000) {
      const deadline = Date.now() + ms;
      let last;
      while (Date.now() < deadline && child.exitCode === null) {
        try { last = await server.status(); if (predicate(last)) return last; } catch { /* starting */ }
        await sleep(20);
      }
      throw new Error(`status deadline; last=${JSON.stringify(last)}`);
    },
    // Closing its input is the clean stop on every system (Windows has no SIGTERM).
    requestStop() { child.stdin.end(); },
    async stop() {
      server.requestStop();
      let timer;
      const result = await Promise.race([exited, new Promise(r => { timer = setTimeout(() => r(null), 20000); })]);
      clearTimeout(timer);
      if (!result) { child.kill('SIGKILL'); throw new Error('server did not stop after its input closed'); }
      return result;
    },
  };
  await server.waitStatus(s => s.protocol === PROTOCOL_VERSION, 8000).catch(error => {
    child.kill('SIGKILL');
    throw new Error(`${error.message}\n${log}`);
  });
  return server;
}

export const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

export class Peer {
  constructor(url) {
    this.inbox = [];
    this.waiters = [];
    this.closed = false;
    this.ws = new WebSocket(url);
    this.opened = new Promise((resolve, reject) => {
      this.ws.addEventListener('open', resolve, { once: true });
      this.ws.addEventListener('error', () => reject(new Error('websocket error')), { once: true });
    });
    this.ws.addEventListener('message', event => {
      assert.equal(typeof event.data, 'string', 'server frames must be text');
      this.inbox.push(JSON.parse(event.data));
      this.wake();
    });
    this.ws.addEventListener('close', () => { this.closed = true; this.wake(); });
  }
  wake() { const waiters = this.waiters; this.waiters = []; for (const w of waiters) w(); }
  // Wait for a message/close or the deadline, without leaving timers behind.
  pause(ms) {
    return new Promise(resolve => {
      const timer = setTimeout(done, ms);
      function done() { clearTimeout(timer); resolve(); }
      this.waiters.push(done);
    });
  }
  async send(message) {
    await this.opened;
    this.ws.send(typeof message === 'string' ? message : JSON.stringify(message));
  }
  async sendBinary(bytes) { await this.opened; this.ws.send(bytes); }
  close() { this.ws.close(); }
  async receive(ms = 3000) {
    const deadline = Date.now() + ms;
    while (this.inbox.length === 0) {
      if (this.closed) throw new Error('connection closed while waiting for a message');
      const left = deadline - Date.now();
      if (left <= 0) throw new Error('message deadline');
      await this.pause(left);
    }
    return this.inbox.shift();
  }
  // Like the Rust helpers: skip events/snapshots until a snapshot matches.
  async snapshotMatching(predicate, ms = 3000) {
    const deadline = Date.now() + ms;
    for (;;) {
      const message = await this.receive(Math.max(1, deadline - Date.now()));
      if (message.type === 'snapshot' && predicate(message.players)) return message.players;
      if (!['snapshot', 'player_joined', 'player_left'].includes(message.type))
        throw new Error(`unexpected message: ${JSON.stringify(message)}`);
    }
  }
  async expectError(code, ms = 3000) {
    const deadline = Date.now() + ms;
    for (;;) {
      const message = await this.receive(Math.max(1, deadline - Date.now()));
      if (message.type === 'error') { assert.equal(message.code, code); return; }
      if (!['snapshot', 'player_joined', 'player_left'].includes(message.type))
        throw new Error(`unexpected message: ${JSON.stringify(message)}`);
    }
  }
  // Next lifecycle event, skipping snapshots.
  async event(ms = 3000) {
    const deadline = Date.now() + ms;
    for (;;) {
      const message = await this.receive(Math.max(1, deadline - Date.now()));
      if (message.type !== 'snapshot') return message;
    }
  }
  async waitClosed(ms = 3000) {
    const deadline = Date.now() + ms;
    while (!this.closed) {
      if (Date.now() > deadline) throw new Error('close deadline');
      await this.pause(50);
    }
  }
}

export async function join(server, room, name, { token = TOKEN, version = PROTOCOL_VERSION, identity } = {}) {
  const peer = new Peer(server.url);
  await peer.send({ type: 'join', version, token, room, name, ...(identity ? { identity } : {}) });
  return peer;
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

export async function welcomePending(peer, readyTimeoutMs = 300000) {
  const message = await peer.receive();
  assert.equal(message.type, 'welcome', JSON.stringify(message));
  assert.deepEqual(Object.keys(message).sort(),
    ['player_id', 'ready_timeout_ms', 'respawn_point', 'room', 'tick_hz', 'type', 'version']);
  assert.equal(message.version, PROTOCOL_VERSION);
  assert.match(message.player_id, UUID);
  assert.equal(message.tick_hz, 20);
  assert.equal(message.ready_timeout_ms, readyTimeoutMs);
  assert.deepEqual(message.respawn_point, { destination: 'airport', position: { x: 0, y: 0 },
    coordinate_space: 'simulation', engine_coordinates_verified: false });
  return message.player_id;
}

export async function welcome(peer, readyTimeoutMs) {
  const id = await welcomePending(peer, readyTimeoutMs);
  await peer.send({ type: 'ready' });
  return id;
}

// Minimal raw WebSocket client used to drop TCP without a close frame.
export async function rawSession(server, room, name) {
  const socket = net.connect(server.port, '127.0.0.1');
  await new Promise((resolve, reject) => { socket.once('connect', resolve); socket.once('error', reject); });
  const key = crypto.randomBytes(16).toString('base64');
  socket.write(`GET /v1/ws HTTP/1.1\r\nHost: 127.0.0.1:${server.port}\r\nUpgrade: websocket\r\n` +
    `Connection: Upgrade\r\nSec-WebSocket-Key: ${key}\r\nSec-WebSocket-Version: 13\r\n\r\n`);
  let buffer = Buffer.alloc(0);
  const frames = [];
  let waiter = null;
  let upgraded = false;
  socket.on('data', chunk => {
    buffer = Buffer.concat([buffer, chunk]);
    if (!upgraded) {
      const end = buffer.indexOf('\r\n\r\n');
      if (end < 0) return;
      assert.match(buffer.subarray(0, end).toString(), /^HTTP\/1\.1 101/);
      buffer = buffer.subarray(end + 4);
      upgraded = true;
    }
    while (buffer.length >= 2) {
      let length = buffer[1] & 0x7f, offset = 2;
      if (length === 126) { if (buffer.length < 4) return; length = buffer.readUInt16BE(2); offset = 4; }
      if (buffer.length < offset + length) return;
      frames.push({ opcode: buffer[0] & 0x0f, payload: buffer.subarray(offset, offset + length).toString() });
      buffer = buffer.subarray(offset + length);
      if (waiter) { const w = waiter; waiter = null; w(); }
    }
  });
  const sendText = text => {
    const payload = Buffer.from(text);
    assert.ok(payload.length < 126);
    const mask = crypto.randomBytes(4);
    const masked = Buffer.from(payload.map((b, i) => b ^ mask[i % 4]));
    socket.write(Buffer.concat([Buffer.from([0x81, 0x80 | payload.length]), mask, masked]));
  };
  const nextFrame = async (ms = 3000) => {
    const deadline = Date.now() + ms;
    while (frames.length === 0) {
      if (Date.now() > deadline) throw new Error('raw frame deadline');
      await new Promise(resolve => { waiter = resolve; setTimeout(resolve, 50); });
    }
    return frames.shift();
  };
  sendText(JSON.stringify({ type: 'join', version: PROTOCOL_VERSION, token: TOKEN, room, name }));
  const welcomeFrame = JSON.parse((await nextFrame()).payload);
  assert.equal(welcomeFrame.type, 'welcome');
  sendText(JSON.stringify({ type: 'ready' }));
  return { id: welcomeFrame.player_id, drop: () => socket.destroy() };
}
