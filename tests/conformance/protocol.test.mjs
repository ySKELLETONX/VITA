// VITA wire protocol v4 conformance, ported from the former Rust reference
// server network tests (archived). Run against any server binary with:
//   VITA_SERVER=/path/to/vita-server node --test --test-concurrency=1 tests/conformance/*.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { startServer, join, welcome, welcomePending, rawSession, Peer, TOKEN, PROTOCOL_VERSION, sleep } from './harness.mjs';

const MAX_SEQ_PLUS_ONE = '9007199254740992';

test('status separates network and game capabilities', async () => {
  const server = await startServer({ readyTimeoutMs: 1234 });
  try {
    const status = await server.status();
    assert.equal(status.project, 'VITA');
    assert.equal(status.protocol, PROTOCOL_VERSION);
    assert.deepEqual(status.protocols, [4, 5, 6, 7, 8]);
    assert.equal(status.tick_hz, 20);
    assert.equal(status.players, 0);
    assert.equal(status.rooms, 0);
    assert.equal(status.storage, 'memory');
    assert.equal(status.game_adapter, 'not_implemented');
    assert.deepEqual(status.network, { rooms: true, per_connection_ids: true, join_leave_events: true,
      ready_handshake: true, ready_timeout_ms: 1234, respawn: 'server_authoritative_simulation',
      position_authority: 'server_simulation_2d', session_resume: false, engine_pose_relay: 'v5_client_reported',
      gamemode_messages: 'v6_targeted', game_commands: 'v7_client_executed', vehicle_appearance: 'v7_client_reported',
      shared_world: 'v8', stream_radius: 0, pose_policy: 'off' });
    assert.equal(status.script_host, 'none');
    assert.deepEqual(status.game, { adapter: 'not_implemented', entity_sync: false, engine_respawn: false,
      engine_observed_ready: false, airport_engine_coordinates_verified: false, airport_engine_point_configured: false });
    assert.equal((await fetch(`http://127.0.0.1:${server.port}/healthz`)).status, 200);
    assert.equal((await fetch(`http://127.0.0.1:${server.port}/readyz`)).status, 200);
    assert.equal((await fetch(`http://127.0.0.1:${server.port}/nope`)).status, 404);
  } finally { await server.stop(); }
});

test('handshake rejects bad token, version, identity and non-join first messages', async () => {
  const server = await startServer();
  try {
    await (await join(server, 'one', 'A', { token: 'wrong' })).expectError('unauthorized');
    await (await join(server, 'one', 'A', { version: 3 })).expectError('protocol_mismatch');
    await (await join(server, '../admin', 'A')).expectError('invalid_identity');
    await (await join(server, 'one', '   ')).expectError('invalid_identity');
    await (await join(server, 'one', '\nadmin')).expectError('invalid_identity');
    const respawnFirst = new Peer(server.url);
    await respawnFirst.send({ type: 'respawn', seq: 1, destination: 'airport' });
    await respawnFirst.expectError('invalid_join');
    const extraField = new Peer(server.url);
    await extraField.send({ type: 'join', version: PROTOCOL_VERSION, token: TOKEN, room: 'one', name: 'A', admin: true });
    await extraField.expectError('invalid_join');
    const binary = new Peer(server.url);
    await binary.sendBinary(new Uint8Array([1, 2, 3]));
    await binary.expectError('join_required');
    await binary.waitClosed();
    await server.waitStatus(s => s.players === 0);
  } finally { await server.stop(); }
});

test('two peers replicate input, isolate rooms, remove replays and shut down', async () => {
  const server = await startServer();
  try {
    const a = await join(server, 'one', 'Alice');
    const alice = await welcome(a);
    const b = await join(server, 'one', 'Bob');
    const bob = await welcome(b);
    const c = await join(server, 'two', 'Carol');
    await welcome(c);
    assert.notEqual(alice, bob);
    await a.send({ type: 'input', seq: 1, movement: { x: 1, y: 0 } });
    const seen = await b.snapshotMatching(players => {
      assert.ok(players.every(p => p.name !== 'Carol'));
      return players.some(p => p.id === alice && p.simulation.position.x > 0 && p.ack_seq === 1);
    });
    assert.equal(seen.length, 2);
    assert.deepEqual(seen.map(p => p.id), [...seen.map(p => p.id)].sort(), 'snapshot sorted by id');
    const isolated = await c.snapshotMatching(() => true);
    assert.equal(isolated.length, 1);
    assert.equal(isolated[0].name, 'Carol');
    // A replay is fatal and removes the player.
    await a.send({ type: 'input', seq: 1, movement: { x: 0, y: 0 } });
    await a.expectError('stale_input');
    await a.waitClosed();
    const remaining = await b.snapshotMatching(players => players.length === 1);
    assert.equal(remaining[0].id, bob);
    b.close(); c.close();
    await server.waitStatus(s => s.players === 0 && s.rooms === 0);
    // Shutdown right after ready: the error must still arrive intact.
    const d = await join(server, 'one', 'Dave');
    await welcome(d);
    server.requestStop();
    await d.expectError('server_shutdown');
    const { code } = await server.exited;
    assert.equal(code, 0, server.log());
    assert.match(server.log(), /stopped/);
  } finally { await server.stop(); }
});

test('airport respawn replicates, clears held movement and rejects stale respawn', async () => {
  const server = await startServer();
  try {
    const a = await join(server, 'one', 'Alice');
    const alice = await welcome(a);
    const b = await join(server, 'one', 'Bob');
    const bob = await welcome(b);
    const c = await join(server, 'two', 'Carol');
    const carol = await welcome(c);
    for (const peer of [a, b]) await peer.send({ type: 'input', seq: 1, movement: { x: 1, y: 0 } });
    await b.snapshotMatching(ps => ps.length === 2 && ps.every(p => p.ack_seq === 1 && p.simulation.position.x > 0));
    await a.send({ type: 'respawn', seq: 2, destination: 'airport' });
    for (const peer of [a, b]) {
      const players = await peer.snapshotMatching(ps => ps.some(p => p.id === alice && p.ack_seq === 2));
      const me = players.find(p => p.id === alice);
      assert.deepEqual(me.simulation.position, { x: 0, y: 0 });
      assert.equal(me.spawn_epoch, 2);
      assert.equal(me.respawn_seq, 2);
      const other = players.find(p => p.id === bob);
      assert.equal(other.ack_seq, 1);
      assert.ok(other.simulation.position.x > 0);
    }
    for (let i = 0; i < 3; i++) {
      const players = await b.snapshotMatching(ps => ps.some(p => p.id === alice && p.ack_seq === 2));
      assert.deepEqual(players.find(p => p.id === alice).simulation.position, { x: 0, y: 0 });
    }
    const isolated = await c.snapshotMatching(ps => ps.length === 1);
    assert.equal(isolated[0].id, carol);
    assert.equal(isolated[0].ack_seq, 0);
    assert.equal(isolated[0].spawn_epoch, 1);
    await a.send({ type: 'input', seq: 3, movement: { x: -1, y: 0 } });
    for (const peer of [a, b]) {
      const players = await peer.snapshotMatching(ps => ps.some(p => p.id === alice && p.ack_seq === 3 && p.simulation.position.x < 0));
      assert.equal(players.find(p => p.id === alice).respawn_seq, 2, 'respawn_seq survives later input');
    }
    await a.send({ type: 'respawn', seq: 2, destination: 'airport' });
    await a.expectError('stale_respawn');
    const remaining = await b.snapshotMatching(ps => ps.length === 1);
    assert.equal(remaining[0].id, bob);
    b.close(); c.close();
  } finally { await server.stop(); }
});

test('respawn shares the input sequence', async () => {
  const server = await startServer();
  try {
    const a = await join(server, 'one', 'Alice');
    const alice = await welcome(a);
    const b = await join(server, 'one', 'Bob');
    await welcome(b);
    await a.send({ type: 'respawn', seq: 7, destination: 'airport' });
    for (const peer of [a, b]) await peer.snapshotMatching(ps => ps.some(p => p.id === alice && p.ack_seq === 7));
    await a.send({ type: 'input', seq: 7, movement: { x: 1, y: 0 } });
    await a.expectError('stale_input');
    await b.snapshotMatching(ps => ps.length === 1);
    b.close();
  } finally { await server.stop(); }
});

test('commands are validated strictly and clients cannot choose coordinates', async () => {
  const server = await startServer();
  try {
    const cases = [
      ['{"type":"respawn","seq":1,"destination":"unknown"}', 'invalid_message'],
      ['{"type":"respawn","seq":1,"destination":"airport","position":{"x":10,"y":10}}', 'invalid_message'],
      ['{"type":"respawn","seq":1,"destination":"airport","engine_coordinates_verified":true}', 'invalid_message'],
      ['{"type":"respawn","seq":1}', 'invalid_message'],
      ['{"type":"respawn","seq":-1,"destination":"airport"}', 'invalid_message'],
      ['{"type":"respawn","seq":1.5,"destination":"airport"}', 'invalid_message'],
      ['{"type":"respawn","seq":0,"destination":"airport"}', 'stale_respawn'],
      [`{"type":"respawn","seq":${MAX_SEQ_PLUS_ONE},"destination":"airport"}`, 'invalid_sequence'],
      [`{"type":"input","seq":${MAX_SEQ_PLUS_ONE},"movement":{"x":0,"y":0}}`, 'invalid_sequence'],
      ['{"type":"input","seq":1,"movement":{"x":1.5,"y":0}}', 'invalid_input'],
      ['{"type":"input","seq":1,"movement":{"x":0,"y":0,"z":1}}', 'invalid_message'],
      ['{"type":"input","seq":1,"movement":{"x":0,"y":0},"position":{"x":1,"y":1}}', 'invalid_message'],
      ['{"type":"join","version":4,"token":"x","room":"one","name":"A"}', 'invalid_message'],
      ['{"type":"teleport","x":1}', 'invalid_message'],
      ['not json', 'invalid_message'],
      ['{"type":"ready","position":{"x":1,"y":1}}', 'invalid_message'],
    ];
    for (const [payload, expected] of cases) {
      const peer = await join(server, 'one', 'Alice');
      await welcome(peer);
      await peer.send(payload);
      await peer.expectError(expected);
    }
    const binary = await join(server, 'one', 'Alice');
    await welcome(binary);
    await binary.sendBinary(new Uint8Array([7]));
    await binary.expectError('invalid_message');
    await server.waitStatus(s => s.players === 0);
  } finally { await server.stop(); }
});

test('respawn uses the same connection rate limit as input', async () => {
  const server = await startServer();
  try {
    const peer = await join(server, 'one', 'Alice');
    await welcome(peer);
    for (let seq = 1; seq <= 81; seq++) {
      await peer.send(seq % 2 === 0 ? { type: 'input', seq, movement: { x: 0, y: 0 } }
        : { type: 'respawn', seq, destination: 'airport' });
    }
    await peer.expectError('rate_limited');
  } finally { await server.stop(); }
});

test('lifecycle events, per-connection identity, reconnect and no ghosts', async () => {
  const server = await startServer();
  try {
    const a = await join(server, 'one', 'Alice');
    const alice = await welcome(a);
    const c = await join(server, 'two', 'Carol');
    const carol = await welcome(c);
    const bobRaw = await rawSession(server, 'one', 'Bob');
    const bob = bobRaw.id;
    assert.equal(new Set([alice, bob, carol]).size, 3);
    // Alice learns about Bob before any snapshot containing him.
    let joined = false;
    for (;;) {
      const m = await a.receive();
      if (m.type === 'player_joined') {
        assert.deepEqual(m, { type: 'player_joined', tick: m.tick, id: bob, name: 'Bob' });
        joined = true;
      } else if (m.type === 'snapshot' && m.players.some(p => p.id === bob)) {
        assert.ok(joined, 'snapshot with Bob preceded player_joined');
        break;
      } else assert.equal(m.type, 'snapshot');
    }
    // Respawn without having moved: position unchanged, epoch is not.
    await a.send({ type: 'respawn', seq: 1, destination: 'airport' });
    const players = await a.snapshotMatching(ps => ps.some(p => p.id === alice && p.spawn_epoch === 2));
    const me = players.find(p => p.id === alice);
    assert.equal(me.respawn_seq, 1);
    assert.deepEqual(me.simulation.position, { x: 0, y: 0 });
    // Abrupt TCP loss without a close frame: removed, not left as a ghost.
    bobRaw.drop();
    const left = await a.event();
    assert.deepEqual(left, { type: 'player_left', tick: left.tick, id: bob, reason: 'connection_lost' });
    const alone = await a.snapshotMatching(() => true);
    assert.deepEqual(alone.map(p => p.id), [alice]);
    // Same name again is a new identity and a new entity.
    const b2 = await join(server, 'one', 'Bob');
    const bob2 = await welcome(b2);
    assert.ok(bob2 !== bob && bob2 !== alice);
    const j2 = await a.event();
    assert.equal(j2.type, 'player_joined');
    assert.equal(j2.id, bob2);
    const roster = await b2.snapshotMatching(ps => ps.length === 2);
    assert.ok(roster.every(p => p.id !== bob));
    b2.close();
    const quit = await a.event();
    assert.deepEqual(quit, { type: 'player_left', tick: quit.tick, id: bob2, reason: 'quit' });
    // Carol's protocol error is invisible to room one.
    await c.send({ type: 'input', seq: 0, movement: { x: 0, y: 0 } });
    await c.expectError('stale_input');
    await server.waitStatus(s => s.players === 1);
    for (let i = 0; i < 5; i++) {
      const m = await a.receive();
      assert.equal(m.type, 'snapshot', JSON.stringify(m));
      assert.deepEqual(m.players.map(p => p.id), [alice]);
    }
    server.requestStop();
    await a.expectError('server_shutdown');
    assert.equal((await server.exited).code, 0);
  } finally { await server.stop(); }
});

test('preparation keeps players invisible until ready and expires', async () => {
  const server = await startServer({ readyTimeoutMs: 600 });
  try {
    const a = await join(server, 'one', 'Alice');
    const alice = await welcome(a, 600);
    const b = await join(server, 'one', 'Bob');
    const bob = await welcomePending(b, 600);
    for (let i = 0; i < 4; i++) {
      const m = await a.receive();
      assert.equal(m.type, 'snapshot', `pending player leaked: ${JSON.stringify(m)}`);
      assert.deepEqual(m.players.map(p => p.id), [alice]);
    }
    await sleep(200);
    assert.equal(b.inbox.length, 0, 'pending player must not receive room state');
    await b.send({ type: 'ready' });
    const joined = await a.event();
    assert.equal(joined.type, 'player_joined');
    assert.equal(joined.id, bob);
    const roster = await b.snapshotMatching(ps => ps.length === 2);
    assert.ok(roster.some(p => p.id === alice));
    // The idle deadline replaced the preparation deadline.
    await sleep(800);
    await b.send({ type: 'input', seq: 1, movement: { x: 0, y: 0 } });
    await b.snapshotMatching(ps => ps.some(p => p.id === bob && p.ack_seq === 1));
    await b.send({ type: 'ready' });
    await b.expectError('already_ready');
    const left = await a.event();
    assert.deepEqual(left, { type: 'player_left', tick: left.tick, id: bob, reason: 'protocol_error' });
    for (const command of [{ type: 'input', seq: 1, movement: { x: 0, y: 0 } },
      { type: 'respawn', seq: 1, destination: 'airport' }]) {
      const early = await join(server, 'one', 'Early');
      await welcomePending(early, 600);
      await early.send(command);
      await early.expectError('not_ready');
    }
    const slow = await join(server, 'one', 'Slow');
    await welcomePending(slow, 600);
    await slow.expectError('preparation_timeout', 3000);
    await server.waitStatus(s => s.players === 1);
    for (let i = 0; i < 3; i++) {
      const m = await a.receive();
      assert.equal(m.type, 'snapshot', `reserved player leaked: ${JSON.stringify(m)}`);
      assert.equal(m.players.length, 1);
    }
    a.close();
  } finally { await server.stop(); }
});

test('idle players are removed with idle_timeout', { timeout: 20000 }, async () => {
  const server = await startServer();
  try {
    const a = await join(server, 'one', 'Alice');
    await welcome(a);
    const b = await join(server, 'one', 'Bob');
    const bob = await welcome(b);
    const joined = await a.event();
    assert.equal(joined.type, 'player_joined');
    assert.equal(joined.id, bob);
    const keepAlive = setInterval(() => { a.send({ type: 'input', seq: Date.now(), movement: { x: 0, y: 0 } }); }, 500);
    try {
      await b.expectError('idle_timeout', 13000);
      const left = await a.event(3000);
      assert.deepEqual(left, { type: 'player_left', tick: left.tick, id: bob, reason: 'timeout' });
    } finally { clearInterval(keepAlive); }
  } finally { await server.stop(); }
});
