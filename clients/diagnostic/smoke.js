#!/usr/bin/env node
// Owns a temporary server and uses a synthetic token; never reads the project's .env.
'use strict';

const assert = require('node:assert/strict');
const { randomBytes } = require('node:crypto');
const { spawn } = require('node:child_process');
const net = require('node:net');
const path = require('node:path');

// The C++ server binary: argument or VITA_SERVER.
const serverPath = path.resolve(process.argv[2] || process.env.VITA_SERVER || 'vita-server');
const clientPath = path.join(__dirname, 'client.js');
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));

async function freePort() {
  const probe = net.createServer();
  await new Promise((resolve, reject) => probe.once('error', reject).listen(0, '127.0.0.1', resolve));
  const port = probe.address().port;
  await new Promise(resolve => probe.close(resolve));
  return port;
}

async function status(port, predicate, timeout) {
  const end = Date.now() + timeout;
  while (Date.now() < end) {
    try {
      const response = await fetch(`http://127.0.0.1:${port}/v1/status`, { signal: AbortSignal.timeout(1000) });
      const value = await response.json();
      if (predicate(value)) return value;
    } catch { /* server may still be starting */ }
    await delay(50);
  }
  throw new Error('server status deadline exceeded');
}

function launch(name, room, flags, port, env) {
  const child = spawn(process.execPath, [clientPath, `ws://127.0.0.1:${port}/v1/ws`, room, name, ...flags],
    { env, windowsHide: true });
  let stdout = '', stderr = '';
  child.stdout.setEncoding('utf8').on('data', chunk => { stdout += chunk; });
  child.stderr.setEncoding('utf8').on('data', chunk => { stderr += chunk; });
  const done = new Promise((resolve, reject) => {
    child.once('error', reject);
    child.once('close', code => {
      if (code !== 0) return reject(new Error(`${name} exited ${code}: ${stderr || stdout}`));
      try { resolve(JSON.parse(stdout.trim().split(/\r?\n/).at(-1))); }
      catch (error) { reject(new Error(`${name} missing JSON summary: ${error.message}`)); }
    });
  });
  return { child, done };
}

async function main() {
  const port = await freePort();
  const env = { ...process.env, VITA_CONFIG: 'none', VITA_STORAGE: 'memory', VITA_JOIN_TOKEN: randomBytes(32).toString('hex'),
    VITA_BIND: `127.0.0.1:${port}` };
  const server = spawn(serverPath, [], { env, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] });
  let serverLog = '';
  server.stdout.setEncoding('utf8').on('data', chunk => { serverLog += chunk; });
  server.stderr.setEncoding('utf8').on('data', chunk => { serverLog += chunk; });
  const peers = [];
  try {
    const initial = await status(port, value => value.players === 0, 8000);
    assert.equal(initial.protocol, 4);
    assert.deepEqual(initial.protocols, [4, 5, 6, 7, 8]);
    assert.equal(initial.storage, 'memory');
    assert.equal(initial.network.ready_handshake, true);
    peers.push(launch('Alice', 'airport-check', ['--protocol', '5', '--fake-pose', '--duration', '10', '--respawn-after', '4', '--expect-peers', '3'], port, env));
    peers.push(launch('Bob', 'airport-check', ['--protocol', '5', '--fake-pose', '--duration', '13', '--respawn-after', '4', '--ready-after', '1', '--expect-peers', '3', '--expect-left', '2'], port, env));
    peers.push(launch('Carol', 'airport-check', ['--protocol', '4', '--duration', '8', '--expect-peers', '3', '--max-peers', '3'], port, env));
    peers.push(launch('Dave', 'isolation-check', ['--duration', '8', '--expect-peers', '1', '--max-peers', '1'], port, env));
    const active = await status(port, value => value.players === 4, 6000);
    assert.equal(active.rooms, 2);
    const [alice, bob, carol, dave] = await Promise.all(peers.map(peer => peer.done));
    for (const peer of [alice, bob, carol, dave]) {
      assert.equal(peer.diagnostic_only, true);
      assert.equal(peer.ready_sent, true);
      assert.equal(peer.engine_respawn_verified, false);
      assert.equal(peer.duration_reached, true);
    }
    for (const peer of [alice, bob]) {
      assert.equal(peer.protocol, 5);
      assert.equal(peer.fake_pose, true);
      assert.ok(peer.peer_poses_observed >= 1);
      assert.equal(peer.max_peers, 3);
      assert.equal(peer.distinct_player_ids, 3);
      assert.equal(peer.respawn_confirmed, true);
      assert.ok(peer.peer_respawns_observed >= 1);
    }
    assert.equal(new Set([alice.player_id, bob.player_id, carol.player_id, dave.player_id]).size, 4);
    assert.deepEqual(bob.departures, { quit: 2 });
    assert.equal(carol.protocol, 4);
    assert.equal(carol.peer_poses_observed, 0);
    assert.equal(carol.max_peers, 3);
    assert.equal(dave.max_peers, 1);
    assert.equal(dave.distinct_player_ids, 1);
    assert.equal(dave.peer_respawns_observed, 0);
    assert.deepEqual(dave.departures, {});
    const final = await status(port, value => value.players === 0, 4000);
    assert.equal(final.rooms, 0);
    console.log(JSON.stringify({ ok: true, protocols: [4, 5, 6], clients: 4, distinct_player_ids: 4,
      mutual_respawn: true, engine_pose_relay: true, mixed_version_room: true,
      room_isolation: true, departure_observed: true, players_after_disconnect: 0 }));
  } catch (error) {
    if (server.exitCode !== null) console.error(`server exited ${server.exitCode}: ${serverLog}`);
    throw error;
  } finally {
    for (const peer of peers) if (peer.child.exitCode === null) peer.child.kill();
    if (server.exitCode === null) server.kill();
  }
}

main().catch(error => { console.error(error.stack || error.message); process.exitCode = 1; });
