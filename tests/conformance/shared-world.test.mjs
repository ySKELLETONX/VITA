// Protocol v8: shared world of a room, against a real server with fake clients.
import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { startServer, join, sleep } from './harness.mjs';

const pose = (seq, x, y = 0, z = 0) => ({ type: 'pose', seq, position: { x, y, z }, heading: 0 });
const MODEL = '00112233445566ff';

async function enter(server, name, { version = 8, room = 'amigos', ops = ['entity.sync'], x = 0 } = {}) {
  const peer = await join(server, room, name, { version });
  const welcome = await peer.receive();
  assert.equal(welcome.type, 'welcome', JSON.stringify(welcome));
  assert.equal(welcome.version, version);
  peer.id = welcome.player_id;
  if (version >= 7) await peer.send({ type: 'capabilities', ops });
  await peer.send({ type: 'ready' });
  if (version >= 5) await peer.send(pose(1, x));
  return peer;
}
async function next(peer, type, predicate = () => true, ms = 4000) {
  const deadline = Date.now() + ms;
  for (;;) {
    const m = await peer.receive(Math.max(1, deadline - Date.now()));
    if (m.type === type && predicate(m)) return m;
    assert.notEqual(m.type, 'error', JSON.stringify(m));
  }
}
function worldFile(rooms) {
  const file = path.join(mkdtempSync(path.join(tmpdir(), 'vita-world-')), 'world.json');
  writeFileSync(file, JSON.stringify({ rooms }));
  return file;
}
const SETTINGS = {
  time: { seconds: 43200, scale: 60, frozen: false },
  weather: { type: '614a1f91', transition_ms: 60000 },
  police: { mode: 'off', max_level: 0 },
  traffic: { enabled: true, density: 0.5, parked: 0, shared: true },
};

test('v8 gets the room world first; older versions never see it', async () => {
  const server = await startServer({ env: { VITA_WORLD_FILE: worldFile({ '*': SETTINGS, vazia: { wind: { speed: 3, direction: 90 } } }) } });
  try {
    assert.equal((await server.status()).network.shared_world, 'v8');
    const a = await enter(server, 'Alice');
    const first = await a.receive();
    assert.equal(first.type, 'world');
    assert.deepEqual(Object.keys(first).sort(), ['ambient_host', 'revision', 'settings', 'tick', 'type']);
    assert.deepEqual(Object.keys(first.settings).sort(), ['combat', 'hidden', 'pedestrians', 'police', 'time', 'traffic', 'weather', 'wind']);
    assert.ok(Math.abs(first.settings.time.seconds - 43200) < 600);
    assert.deepEqual(first.settings.police, SETTINGS.police);
    assert.equal(first.settings.wind, null);
    const empty = await enter(server, 'Vera', { room: 'vazia' });
    const other = await next(empty, 'world');
    assert.deepEqual(other.settings.wind, { speed: 3, direction: 90 });
    assert.equal(other.settings.time, null);
    const old = await enter(server, 'Old', { version: 7 });
    for (let i = 0; i < 12; i++) assert.ok(['snapshot', 'player_joined'].includes((await old.receive()).type));
  } finally { await server.stop(); }
});

test('whoever joins later sees the same clock and weather transition', async () => {
  const server = await startServer({ env: { VITA_WORLD_FILE: worldFile({ '*': SETTINGS }) } });
  try {
    const a = await enter(server, 'Alice');
    const t0 = Date.now();
    const first = await next(a, 'world');
    await sleep(1200);
    const b = await enter(server, 'Bob');
    const second = await next(b, 'world');
    const expected = first.settings.time.seconds + (Date.now() - t0) / 1000 * 60;
    assert.ok(Math.abs(second.settings.time.seconds - expected) < 20, `${second.settings.time.seconds} vs ${expected}`);
    assert.ok(second.settings.weather.elapsed_ms >= 1000 && second.settings.weather.elapsed_ms < 10000);
  } finally { await server.stop(); }
});

test('one ambient host per group; its cars are streamed and change owner when it leaves', async () => {
  const server = await startServer({ env: { VITA_WORLD_FILE: worldFile({ '*': SETTINGS }) } });
  try {
    const a = await enter(server, 'Alice');
    await next(a, 'world', m => m.ambient_host);
    const b = await enter(server, 'Bob', { x: 50 });
    const roleB = await next(b, 'world', m => m.ambient_host === false);
    assert.equal(roleB.ambient_host, false);
    const car = { key: 'c1', model: MODEL, position: { x: 10, y: 0, z: 0 }, rotation: [0, 0, 0, 1], spec: Array(10).fill(7) };
    await b.send({ type: 'ambient', add: [car], remove: [] });
    assert.deepEqual((await next(b, 'ambient_ack')).ids, {}); // not the host
    await a.send({ type: 'ambient', add: [car], remove: [] });
    const { ids } = await next(a, 'ambient_ack');
    const id = ids.c1;
    const seen = (await next(b, 'entities', m => m.upsert.length > 0)).upsert[0];
    assert.equal(seen.id, id);
    assert.equal(seen.owner, a.id);
    assert.equal(seen.ambient, true);
    assert.deepEqual(seen.spec, car.spec);
    const state = (x, epoch) => ({ id, epoch, position: { x, y: 0, z: 0 }, rotation: [0, 0, 0, 1], velocity: { x: 5, y: 0, z: 0 } });
    await b.send({ type: 'entity_state', states: [state(99, seen.owner_epoch)] }); // not the owner: ignored
    await a.send({ type: 'entity_state', states: [state(12, seen.owner_epoch)] });
    const moved = (await next(b, 'entities', m => m.state.length > 0)).state[0];
    assert.equal(moved.position.x, 12);
    assert.equal(moved.velocity.x, 5);
    a.close();
    const handed = (await next(b, 'entities', m => m.upsert.some(e => e.owner === b.id))).upsert.find(e => e.id === id);
    assert.ok(handed.owner_epoch > seen.owner_epoch);
    assert.equal(handed.position.x, 12); // continues from where it was
    await b.send({ type: 'entity_state', states: [state(13, handed.owner_epoch)] });
    await b.send({ type: 'ambient', add: [], remove: [id] });
    await next(b, 'entities', m => m.remove.includes(id));
  } finally { await server.stop(); }
});

test('malformed v8 messages end the session; v7 may not send them', async () => {
  const server = await startServer();
  try {
    const bad = [
      { type: 'entity_state', states: [{ id: 1 }] },
      { type: 'entity_state', states: {} },
      { type: 'entity_damage', id: 1, amount: 0 },
      { type: 'entity_damage', id: 1, amount: 5, extra: 1 },
      { type: 'ambient', add: [{ key: '', model: MODEL, position: { x: 0, y: 0, z: 0 }, rotation: [0, 0, 0, 1] }], remove: [] },
      { type: 'ambient', add: [], remove: ['1'] },
    ];
    for (const message of bad) {
      const p = await enter(server, 'Bad');
      await p.send(message);
      await assert.rejects(async () => { for (;;) { const m = await p.receive(); if (m.type === 'error') throw new Error(m.code); } },
        /invalid_message/, JSON.stringify(message));
    }
    const old = await enter(server, 'Old', { version: 7 });
    await old.send({ type: 'entity_state', states: [] });
    await old.expectError('invalid_message');
    const early = await join(server, 'amigos', 'Early', { version: 8 });
    await early.receive();
    await early.send({ type: 'entity_state', states: [] });
    await early.expectError('not_ready');
    const fine = await enter(server, 'Fine');
    await fine.send({ type: 'entity_damage', id: 424242, amount: 5 }); // just removed: not the client's fault
    await next(fine, 'snapshot');
    await sleep(200);
    assert.equal(fine.closed, false);
  } finally { await server.stop(); }
});

test('the stream radius withholds far engine poses without removing players', async () => {
  const server = await startServer({ env: { VITA_STREAM_RADIUS: '200' } });
  try {
    const a = await enter(server, 'Alice');
    const b = await enter(server, 'Bob', { x: 1000 });
    const old = await enter(server, 'Old', { version: 7 });
    const find = (m, id) => m.players.find(p => p.id === id);
    const far = await next(a, 'snapshot', m => find(m, b.id) && find(m, a.id)?.engine && find(m, old.id)?.engine);
    await sleep(300);
    const later = await next(a, 'snapshot', m => find(m, b.id));
    assert.equal(find(later, b.id).engine, null);
    assert.ok(far);
    await next(old, 'snapshot', m => find(m, b.id)?.engine); // v7 is unchanged
    await b.send(pose(2, 100));
    await next(a, 'snapshot', m => find(m, b.id)?.engine?.pose.position.x === 100);
  } finally { await server.stop(); }
});

test('a wrong world file or radius stops the server before it listens', async () => {
  for (const env of [{ VITA_WORLD_FILE: worldFile({ '*': { time: 5 } }) }, { VITA_WORLD_FILE: 'nao-existe.json' }, { VITA_STREAM_RADIUS: '3' }])
    await assert.rejects(startServer({ env }), /VITA_WORLD_FILE|VITA_STREAM_RADIUS/);
});

test('damage between players needs PvP, distance and a budget; weapons are relayed to v8', async () => {
  const server = await startServer({ env: { VITA_WORLD_FILE: worldFile({ '*': { combat: { pvp: true } }, paz: { combat: { pvp: false } } }) } });
  try {
    const a = await enter(server, 'Alice');
    const b = await enter(server, 'Bob', { x: 20 });
    const old = await enter(server, 'Old', { version: 7, x: 5 });
    await next(a, 'snapshot', m => m.players.length === 3 && m.players.every(p => p.engine));
    await a.send({ ...pose(2, 0), weapon: '5875b5dc' });
    const seen = m => m.players.find(p => p.id === a.id)?.engine;
    await next(b, 'snapshot', m => seen(m)?.weapon === '5875b5dc');
    assert.equal('weapon' in seen(await next(old, 'snapshot', m => seen(m))), false);
    await a.send({ ...pose(3, 0), weapon: '5875b5dc', fire: { x: 10, y: 1, z: 2 } });
    await next(b, 'snapshot', m => seen(m)?.fire?.x === 10);
    await a.send({ ...pose(4, 0), weapon: '5875b5dc' });
    await next(b, 'snapshot', m => seen(m) && !('fire' in seen(m)));
    await a.send({ type: 'player_damage', id: b.id, amount: 30 });
    const hit = await next(b, 'player_damage');
    assert.deepEqual([hit.from, hit.amount, Object.keys(hit).length], [a.id, 30, 4]);
    for (let i = 0; i < 3; i++) await a.send({ type: 'player_damage', id: b.id, amount: 900 });
    assert.equal((await next(b, 'player_damage')).amount, 900);
    assert.equal((await next(b, 'player_damage')).amount, 70); // 1000 per second
    await b.send(pose(2, 5000));
    await next(a, 'snapshot', m => m.players.find(p => p.id === b.id).engine.pose.position.x === 5000);
    await sleep(1100);
    await a.send({ type: 'player_damage', id: b.id, amount: 5 }); // too far
    await a.send({ type: 'player_damage', id: a.id, amount: 5 });
    await a.send({ type: 'player_damage', id: 'ninguem', amount: 5 });
    const c = await enter(server, 'Carl', { room: 'paz' });
    const d = await enter(server, 'Dora', { room: 'paz' });
    await next(c, 'snapshot', m => m.players.length === 2 && m.players.every(p => p.engine));
    await c.send({ type: 'player_damage', id: d.id, amount: 5 });
    await sleep(400);
    for (const p of [b, d]) assert.ok(!p.inbox.some(m => m.type === 'player_damage'));
    assert.equal(a.closed || c.closed, false);
    await d.send({ ...pose(2, 0), fire: { x: 5000, y: 0, z: 0 } });
    await assert.rejects(async () => { for (;;) { const m = await d.receive(); if (m.type === 'error') throw new Error(m.code); } }, /invalid_pose/);
    await c.send({ ...pose(2, 0), weapon: 'XYZ' });
    await assert.rejects(async () => { for (;;) { const m = await c.receive(); if (m.type === 'error') throw new Error(m.code); } }, /invalid_message/);
  } finally { await server.stop(); }
});
