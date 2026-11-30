// The C++ diagnostic client (native/client) consumes the server through the
// C++ Roster contract. Three real clients: two share a room, one checks isolation.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { startServer, TOKEN } from './harness.mjs';

const client = process.env.VITA_CLIENT;

function launch(server, room, name, flags) {
  const child = spawn(client, [server.url, room, name, ...flags], {
    env: { PATH: process.env.PATH, VITA_JOIN_TOKEN: TOKEN }, stdio: ['ignore', 'pipe', 'pipe'] });
  let out = '', err = '';
  child.stdout.on('data', d => { out += d; });
  child.stderr.on('data', d => { err += d; });
  return new Promise(resolve => child.once('exit', code => {
    assert.equal(code, 0, `${name} failed: ${err}\n${out}`);
    resolve(JSON.parse(out.trim().split('\n').at(-1)));
  }));
}

test('C++ clients observe peers, respawns, departures and isolation through Roster',
  { skip: client ? false : 'VITA_CLIENT not set', timeout: 30000 }, async () => {
    const server = await startServer();
    try {
      const done = [
        launch(server, 'airport-check', 'Alice', ['--duration', '6', '--respawn-after', '3', '--expect-peers', '2']),
        launch(server, 'airport-check', 'Bob', ['--duration', '8', '--respawn-after', '3', '--ready-after', '1',
          '--expect-peers', '2', '--expect-left', '1']),
        launch(server, 'isolation-check', 'Carol', ['--duration', '5', '--expect-peers', '1', '--max-peers', '1']),
      ];
      const active = await server.waitStatus(s => s.players === 3, 6000);
      assert.equal(active.rooms, 2);
      const [alice, bob, carol] = await Promise.all(done);
      for (const peer of [alice, bob, carol]) {
        assert.equal(peer.client, 'cpp');
        assert.equal(peer.diagnostic_only, true);
        assert.equal(peer.ready_sent, true);
        assert.equal(peer.engine_respawn_verified, false);
        assert.equal(peer.duration_reached, true);
      }
      for (const peer of [alice, bob]) {
        assert.equal(peer.max_peers, 2);
        assert.equal(peer.distinct_player_ids, 2);
        assert.equal(peer.respawn_confirmed, true);
        assert.ok(peer.peer_respawns_observed >= 1);
      }
      assert.equal(new Set([alice.player_id, bob.player_id, carol.player_id]).size, 3);
      assert.deepEqual(bob.departures, { quit: 1 });
      assert.equal(carol.max_peers, 1);
      assert.deepEqual(carol.departures, {});
      await server.waitStatus(s => s.players === 0 && s.rooms === 0, 4000);
    } finally { await server.stop(); }
  });
