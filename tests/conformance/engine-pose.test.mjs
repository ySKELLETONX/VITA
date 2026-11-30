// Protocol v5 conformance: engine pose relay and server-configured engine
// airport. v4 sessions in the same room keep receiving v4 snapshots.
//   VITA_SERVER=/path/to/vita-server node --test --test-concurrency=1 tests/conformance/*.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { startServer, join, sleep } from './harness.mjs';

const AIRPORT = { x: -1234.5, y: 2345.25, z: 12.5, heading: 90 };

async function welcome5(peer) {
  const message = await peer.receive();
  assert.equal(message.type, 'welcome', JSON.stringify(message));
  assert.equal(message.version, 5);
  assert.ok(Object.hasOwn(message, 'engine_respawn_point'));
  await peer.send({ type: 'ready' });
  return message;
}

const pose = (seq, x, y, z = 1, heading = 0) => ({ type: 'pose', seq, position: { x, y, z }, heading });

test('v5 peers relay engine poses; v4 peers do not see engine fields', async () => {
  const server = await startServer();
  try {
    const a = await join(server, 'one', 'Alice', { version: 5 });
    const wa = await welcome5(a);
    assert.equal(wa.engine_respawn_point, null);
    const b = await join(server, 'one', 'Bob', { version: 5 });
    const wb = await welcome5(b);
    const c = await join(server, 'one', 'Carol');
    const cw = await c.receive();
    assert.equal(cw.version, 4);
    assert.equal(Object.hasOwn(cw, 'engine_respawn_point'), false);
    await c.send({ type: 'ready' });

    await b.snapshotMatching(players => players.some(p => p.id === wa.player_id && p.engine === null));
    await a.send(pose(1, -1740.25, -4352.75, 1.5, 33));
    const seen = await b.snapshotMatching(players => players.some(p => p.id === wa.player_id && p.engine));
    const alice = seen.find(p => p.id === wa.player_id);
    assert.deepEqual(alice.engine, { pose_seq: 1, pose: { position: { x: -1740.25, y: -4352.75, z: 1.5 }, heading: 33 } });
    const v4 = await c.snapshotMatching(players => players.length === 3);
    assert.ok(v4.every(p => !Object.hasOwn(p, 'engine')));

    // An unconfigured airport must not rewrite the last reported pose.
    await a.send({ type: 'respawn', seq: 2, destination: 'airport' });
    const unconfigured = await b.snapshotMatching(players => players.some(p => p.id === wa.player_id && p.spawn_epoch === 2));
    assert.deepEqual(unconfigured.find(p => p.id === wa.player_id).engine, alice.engine);

    // The departing player is removed from the next v5 roster.
    c.close();
    await b.snapshotMatching(players => players.length === 2 && players.every(p => p.id !== cw.player_id));

    // Own sequence, independent of input; stale or out-of-bounds poses are fatal.
    await a.send({ type: 'input', seq: 3, movement: { x: 0, y: 0 } });
    await a.send(pose(2, 1, 2));
    await b.snapshotMatching(players => players.some(p => p.id === wa.player_id && p.engine?.pose_seq === 2));
    await a.send(pose(2, 1, 2));
    await a.expectError('stale_pose');
    await b.send(pose(1, 20001, 0));
    await b.expectError('invalid_pose');
    void wb;
  } finally { await server.stop(); }
});

test('v4 sessions cannot send poses and v5 validates pose shape', async () => {
  const server = await startServer();
  try {
    const v4 = await join(server, 'one', 'Old');
    await v4.receive(); await v4.send({ type: 'ready' });
    await v4.send(pose(1, 0, 0));
    await v4.expectError('invalid_message');

    const early = await join(server, 'one', 'Early', { version: 5 });
    await early.receive();
    await early.send(pose(1, 0, 0));
    await early.expectError('not_ready');

    const extra = await join(server, 'one', 'Extra', { version: 5 });
    await welcome5(extra);
    await extra.send({ ...pose(1, 0, 0), respawn: true });
    await extra.expectError('invalid_message');

    const forced = await join(server, 'one', 'Forced', { version: 5 });
    await welcome5(forced);
    await forced.send({ type: 'respawn', seq: 1, destination: 'airport', position: { x: 1, y: 2, z: 3 } });
    await forced.expectError('invalid_message');

    const nan = await join(server, 'one', 'Nan', { version: 5 });
    await welcome5(nan);
    await nan.send(pose(1, 0, 0, 6000));
    await nan.expectError('invalid_pose');
    const heading = await join(server, 'one', 'Heading', { version: 5 });
    await welcome5(heading);
    await heading.send(pose(1, 0, 0, 0, 400));
    await heading.expectError('invalid_pose');

    await (await join(server, 'one', 'Eight', { version: 8 })).expectError('protocol_mismatch');
  } finally { await server.stop(); }
});

test('configured engine airport is announced and applied by respawn', async () => {
  const server = await startServer({ env: { VITA_AIRPORT_ENGINE: `${AIRPORT.x},${AIRPORT.y},${AIRPORT.z},${AIRPORT.heading}` } });
  try {
    const status = await server.status();
    assert.equal(status.game.airport_engine_point_configured, true);
    assert.equal(status.game.airport_engine_coordinates_verified, false);
    const a = await join(server, 'one', 'Alice', { version: 5 });
    const wa = await welcome5(a);
    const expected = { position: { x: AIRPORT.x, y: AIRPORT.y, z: AIRPORT.z }, heading: AIRPORT.heading };
    assert.deepEqual(wa.engine_respawn_point, { destination: 'airport', coordinate_space: 'engine', pose: expected });
    const b = await join(server, 'one', 'Bob', { version: 5 });
    await welcome5(b);

    await a.send(pose(1, 500, 600));
    await b.snapshotMatching(players => players.some(p => p.id === wa.player_id && p.engine?.pose.position.x === 500));
    await a.send({ type: 'respawn', seq: 1, destination: 'airport' });
    const after = await b.snapshotMatching(players => players.some(p => p.id === wa.player_id && p.spawn_epoch === 2));
    assert.deepEqual(after.find(p => p.id === wa.player_id).engine.pose, expected);
  } finally { await server.stop(); }
});

test('invalid engine airport configuration stops the server', async () => {
  await assert.rejects(startServer({ env: { VITA_AIRPORT_ENGINE: '1,2,3' } }));
});

test('pose frames count as activity and share the 80-frame rate limit', async () => {
  const server = await startServer();
  try {
    const active = await join(server, 'one', 'Active', { version: 5 });
    await welcome5(active);
    // The normal idle deadline is 10 seconds. Poses alone keep the session alive.
    for (let seq = 1; seq <= 12; seq++) {
      await active.send(pose(seq, seq, 0));
      await sleep(900);
    }
    assert.equal((await server.status()).players, 1);
    await active.send(pose(13, 13, 0));
    await active.snapshotMatching(players => players.some(p => p.engine?.pose_seq === 13));

    const flood = await join(server, 'one', 'Flood', { version: 5 });
    await welcome5(flood);
    for (let seq = 1; seq <= 81; seq++) await flood.send(pose(seq, seq, 0));
    await flood.expectError('rate_limited');
  } finally { await server.stop(); }
});

const VEHICLE = {
  model: 'bf0a70c52349c98f', seat: 0, driver: null, position: { x: 1, y: 2, z: 3 },
  forward: { x: 0, y: 1, z: 0 }, up: { x: 0, y: 0, z: 1 },
};

async function welcome7(server, name) {
  const peer = await join(server, 'one', name, { version: 7 });
  const message = await peer.receive();
  assert.equal(message.version, 7, JSON.stringify(message));
  await peer.send({ type: 'ready' });
  return [peer, message.player_id];
}

test('v7 relays the reported vehicle to v7 peers only and drops it on foot', async () => {
  const server = await startServer();
  try {
    const [a, id] = await welcome7(server, 'Alice');
    const [b] = await welcome7(server, 'Bob');
    const v5 = await join(server, 'one', 'Five', { version: 5 });
    await welcome5(v5);
    const of = players => players.find(p => p.id === id)?.engine;
    await a.send({ ...pose(1, 1, 2, 3), vehicle: VEHICLE });
    const seen = of(await b.snapshotMatching(players => of(players)?.vehicle));
    assert.deepEqual(seen.vehicle, VEHICLE);
    const old = of(await v5.snapshotMatching(players => of(players)?.pose_seq === 1));
    assert.deepEqual(Object.keys(old).sort(), ['pose', 'pose_seq']);
    await b.send({ ...pose(1, 1, 2, 3), vehicle: { ...VEHICLE, seat: 1, driver: id } });
    await a.snapshotMatching(players => players.some(p => p.engine?.vehicle?.driver === id));
    assert.equal((await server.status()).network.vehicle_appearance, 'v7_client_reported');
    const spec = [0, 1, 2, 3, 4, 5, 6, 7, 8, 4294967295];
    await a.send({ ...pose(2, 1, 2, 3), vehicle: { ...VEHICLE, spec } });
    assert.deepEqual(of(await b.snapshotMatching(players => of(players)?.vehicle?.spec)).vehicle, { ...VEHICLE, spec });
    await a.send(pose(3, 1, 2, 3));
    await b.snapshotMatching(players => of(players)?.pose_seq === 3 && !Object.hasOwn(of(players), 'vehicle'));
  } finally { await server.stop(); }
});

test('vehicle reports are validated', async () => {
  const server = await startServer();
  try {
    const bad = [
      [{ ...VEHICLE, model: 'BF0A70C52349C98F' }, 'invalid_pose'], [{ ...VEHICLE, seat: 16 }, 'invalid_pose'],
      [{ ...VEHICLE, seat: -1 }, 'invalid_pose'], [{ ...VEHICLE, driver: 'x' }, 'invalid_pose'],
      [{ ...VEHICLE, position: { x: 100, y: 2, z: 3 } }, 'invalid_pose'], [{ ...VEHICLE, up: { x: 0, y: 0, z: 0 } }, 'invalid_pose'],
      [{ ...VEHICLE, up: { x: 0, y: 1, z: 0 } }, 'invalid_pose'], [{ ...VEHICLE, extra: 1 }, 'invalid_message'],
      [null, 'invalid_message'], [{ ...VEHICLE, seat: 0.5 }, 'invalid_message'],
      [{ ...VEHICLE, spec: [1] }, 'invalid_message'], [{ ...VEHICLE, spec: Array(10).fill(-1) }, 'invalid_message'],
      [{ ...VEHICLE, spec: Array(10).fill(4294967296) }, 'invalid_message'], [{ ...VEHICLE, spec: Array(10).fill(0.5) }, 'invalid_message'],
    ];
    for (const [index, [vehicle, code]] of bad.entries()) {
      const [peer] = await welcome7(server, `Bad${index}`);
      await peer.send({ ...pose(1, 1, 2, 3), vehicle });
      await peer.expectError(code);
    }
    const v5 = await join(server, 'one', 'Five', { version: 5 });
    await welcome5(v5);
    await v5.send({ ...pose(1, 1, 2, 3), vehicle: VEHICLE });
    await v5.expectError('invalid_message');
  } finally { await server.stop(); }
});
