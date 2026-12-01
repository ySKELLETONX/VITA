// Load test with fake v8 clients: node tests/load/load.mjs [--players 128] [--per-room 32] [--seconds 60] [--entities 64]
// Starts its own server (VITA_SERVER) in memory. Walks every player at 20 poses/s, simulates the
// entities the server assigns, and fails when latency, tick time or any session breaks the limits.
import assert from 'node:assert/strict';
import { writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { startServer, sleep, TOKEN } from '../conformance/harness.mjs';

const arg = (name, fallback) => {
  const i = process.argv.indexOf(`--${name}`);
  return i < 0 ? fallback : Number(process.argv[i + 1]);
};
const delay = arg('delay', 0), loss = arg('loss', 0);
const players = arg('players', 128), perRoom = arg('per-room', 32), seconds = arg('seconds', 60), entities = arg('entities', 32);
const ADMIN = 'admin-token-for-tests-24-characters';
const file = path.join(mkdtempSync(path.join(tmpdir(), 'vita-load-')), 'world.json');
writeFileSync(file, JSON.stringify({ rooms: { '*': { traffic: { enabled: true, density: 1, parked: 0, shared: true } } } }));
const server = await startServer({ env: { VITA_ADMIN_TOKEN: ADMIN, VITA_WORLD_FILE: file } });
// A bad network in front of the server (tools/netsim.py), for everybody.
let url = server.url, sim;
if (delay || loss) {
  const { spawn } = await import('node:child_process');
  sim = spawn('python', [path.join(import.meta.dirname, '../../tools/netsim.py'), '--listen', String(server.port + 1), '--to', `127.0.0.1:${server.port}`,
    '--delay', String(delay), '--jitter', String(delay / 4), '--loss', String(loss), '--seed', '1'], { stdio: 'ignore' });
  url = `ws://127.0.0.1:${server.port + 1}/v1/ws`;
  await sleep(1500);
}
const latencies = [];
const ends = [];
let bytes = 0, frames = 0;
const pct = (list, p) => list.length ? list.sort((a, b) => a - b)[Math.min(list.length - 1, Math.floor(list.length * p))] : NaN;

class Client {
  constructor(n) {
    this.n = n; this.room = `r${Math.floor(n / perRoom)}`; this.seq = 0; this.owned = new Map(); this.x = (n % perRoom) * 4; this.sentAt = new Map();
    this.ws = new WebSocket(url);
    this.ws.onopen = () => this.ws.send(JSON.stringify({ type: 'join', version: 8, token: TOKEN, room: this.room, name: `P${n}` }));
    this.ws.onmessage = e => this.on(e.data);
    this.ws.onclose = () => { if (!this.done) ends.push(`${n} closed`); };
    this.ready = new Promise(r => { this.go = r; });
  }
  send(m) { if (this.ws.readyState === 1) this.ws.send(JSON.stringify(m)); }
  on(data) {
    bytes += data.length; frames++;
    const m = JSON.parse(data);
    if (m.type === 'error') ends.push(`${this.n} ${m.code}`);
    if (m.type === 'welcome') {
      this.id = m.player_id;
      this.send({ type: 'capabilities', ops: ['entity.sync'] });
      this.send({ type: 'ready' });
      this.go();
    }
    if (m.type === 'world') this.host = m.ambient_host;
    if (m.type === 'entities') {
      for (const e of m.upsert) { if (e.owner === this.id) this.owned.set(e.id, e); else this.owned.delete(e.id); }
      for (const id of m.remove) this.owned.delete(id);
    }
    if (m.type === 'snapshot') {
      const peer = m.players.find(p => p.id === this.watch);
      const at = peer?.engine && clients[this.n ^ 1]?.sentAt.get(peer.engine.pose_seq);
      if (at) { latencies.push(performance.now() - at); clients[this.n ^ 1].sentAt.delete(peer.engine.pose_seq); }
    }
  }
  pose() {
    this.seq++;
    this.x += 0.1;
    if (this.seq % 10 === 0) this.sentAt.set(this.seq, performance.now());
    if (this.sentAt.size > 50) this.sentAt.clear();
    this.send({ type: 'pose', seq: this.seq, position: { x: this.x, y: (this.n % 8) * 3, z: 0 }, heading: 90 });
    if (this.seq % 2 === 0 && this.owned.size) {
      const states = [...this.owned.values()].slice(0, 12).map(e => ({ id: e.id, epoch: e.owner_epoch,
        position: { x: this.x + e.id % 20, y: 5, z: 0 }, rotation: [0, 0, 0, 1], velocity: { x: 2, y: 0, z: 0 } }));
      this.send({ type: 'entity_state', states });
    }
    if (this.host && !this.offered && this.seq > 20) {
      this.offered = true;
      for (let k = 0; k < Math.min(entities, 32); k += 8)
        this.send({ type: 'ambient', remove: [], add: Array.from({ length: 8 }, (_, i) => ({ key: `c${k + i}`, model: '00112233445566ff',
          position: { x: this.x + i, y: 0, z: 0 }, rotation: [0, 0, 0, 1] })) });
    }
  }
}
const clients = [];
for (let n = 0; n < players; n++) {
  clients.push(new Client(n));
  if (n % 8 === 7) await sleep(40);
}
await Promise.race([Promise.all(clients.map(c => c.ready)), sleep(15000).then(() => { throw new Error('not everybody entered'); })]);
for (const c of clients) c.watch = clients[c.n ^ 1]?.id;
const began = performance.now();
bytes = frames = 0;
// Spread over the 50 ms so that the test machine does not send everything at once.
const timers = clients.map((c, i) => { const start = setTimeout(() => { timers[i] = setInterval(() => c.pose(), 50); }, (i * 7) % 50); return start; });
await sleep(seconds * 1000);
const metrics = await (await fetch(`http://127.0.0.1:${server.port}/v1/metrics`, { headers: { authorization: `Bearer ${ADMIN}` } })).text();
timers.forEach(clearInterval);
const value = name => Number(new RegExp(`^${name} (\\S+)$`, 'm').exec(metrics)?.[1]);
const took = (performance.now() - began) / 1000;
const report = { players, rooms: Math.ceil(players / perRoom), seconds: Math.round(took), entities: value('vita_entities'),
  frames_per_second: Math.round(frames / took), megabits_per_second: +(bytes * 8 / took / 1e6).toFixed(1),
  kilobytes_per_second_per_player: +(bytes / took / players / 1024).toFixed(1),
  relay_ms: { p50: +pct(latencies, 0.5).toFixed(1), p95: +pct(latencies, 0.95).toFixed(1), p99: +pct(latencies, 0.99).toFixed(1), samples: latencies.length },
  tick_ms: { mean: +(value('vita_tick_seconds_total') / value('vita_ticks_total') * 1000).toFixed(3), max: +(value('vita_tick_seconds_max') * 1000).toFixed(2) },
  slow_ticks: value('vita_slow_ticks_total'), ended: ends.length };
console.log(JSON.stringify(report, null, 1));
for (const c of clients) { c.done = true; c.ws.close(); }
await sleep(300);
sim?.kill();
await server.stop();
assert.equal(ends.length, 0, ends.slice(0, 5).join('; '));
assert.ok(report.relay_ms.p95 < 200 + delay * 2 + (loss ? 400 : 0), 'relay p95 over 200 ms');
assert.ok(report.slow_ticks === 0, 'a tick took more than 50 ms');
