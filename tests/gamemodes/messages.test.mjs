import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { startServer, join, stage } from '../conformance/harness.mjs';

const modes = [
  { name: 'js', room: 'arena', files: [stage('gamemodes', 'js', 'arena.mjs')] },
  { name: 'csharp', room: 'lobby', files: [stage('gamemodes', 'csharp', 'PrivateLobby', 'PrivateLobby.dll')] },
];

async function ready(server, room, name, version) {
  const peer = await join(server, room, name, { version });
  const greeting = await peer.receive(8000);
  assert.equal(greeting.type, 'welcome');
  assert.equal(greeting.version, version);
  assert.equal(greeting.engine_respawn_point, version >= 5 ? null : undefined);
  await peer.send({ type: 'ready' });
  return peer;
}

async function message(peer, expected, ms = 8000) {
  const deadline = Date.now() + ms;
  for (;;) {
    const frame = await peer.receive(Math.max(1, deadline - Date.now()));
    if (frame.type === 'gamemode_message') {
      assert.deepEqual(Object.keys(frame).sort(), ['text', 'tick', 'type']);
      assert.equal(frame.text, expected);
      return frame;
    }
    assert.ok(['snapshot', 'player_joined', 'player_left'].includes(frame.type), JSON.stringify(frame));
  }
}

async function assertNoMessage(peer, ms = 400) {
  const deadline = Date.now() + ms;
  while (Date.now() < deadline) {
    let frame;
    try { frame = await peer.receive(Math.max(1, deadline - Date.now())); }
    catch (error) { if (error.message === 'message deadline' && Date.now() >= deadline) break; throw error; }
    assert.notEqual(frame.type, 'gamemode_message', JSON.stringify(frame));
    assert.ok(['snapshot', 'player_joined', 'player_left'].includes(frame.type), JSON.stringify(frame));
  }
}

for (const mode of modes) {
  test(`${mode.name} sends only to the targeted v6 player`,
    { skip: mode.files.every(existsSync) ? false : 'gamemode runtime not installed here', timeout: 60000 }, async () => {
      const server = await startServer({ env: { VITA_GAMEMODE: mode.name } });
      const peers = [];
      try {
        const alice = await ready(server, mode.room, 'Alice', 6); peers.push(alice);
        await message(alice, `Welcome to ${mode.room}, Alice!`);
        const legacy = await ready(server, mode.room, 'Legacy', 4); peers.push(legacy);
        const engine = await ready(server, mode.room, 'Engine', 5); peers.push(engine);
        const bob = await ready(server, mode.room, 'Bob', 6); peers.push(bob);
        await message(bob, `Welcome to ${mode.room}, Bob!`);
        await assertNoMessage(alice);
        await assertNoMessage(legacy);
        await assertNoMessage(engine);
        await alice.send({ type: 'respawn', seq: 1, destination: 'airport' });
        await message(alice, 'Respawned at the airport.');
        await assertNoMessage(legacy);
        await assertNoMessage(engine);
      } finally {
        for (const peer of peers) peer.close();
        await server.stop();
      }
    });
}
