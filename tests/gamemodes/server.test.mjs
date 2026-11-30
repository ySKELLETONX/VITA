// Server-level gamemode checks: VITA_GAMEMODE=js|csharp wires the C++ server to
// the JavaScript (gamemodes/js/arena.mjs) and C# (PrivateLobby) examples. Runs in
// scripts/Test-Vita.ps1, with the gamemodes published beside the server.
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { startServer, join, welcome, sleep, stage } from '../conformance/harness.mjs';

const modes = [
  { name: 'js', allowed: 'arena', closed: 'lobby', files: [stage('gamemodes', 'js', 'arena.mjs')] },
  { name: 'csharp', allowed: 'lobby', closed: 'arena', files: [stage('gamemodes', 'csharp', 'PrivateLobby', 'PrivateLobby.dll')] },
];

async function logContains(server, pattern, ms = 8000) {
  const deadline = Date.now() + ms;
  while (!pattern.test(server.log())) {
    if (Date.now() > deadline) throw new Error(`log did not match ${pattern}:\n${server.log()}`);
    await sleep(50);
  }
}

for (const mode of modes) {
  const skip = mode.files.every(existsSync) ? false : 'gamemode runtime not installed here';
  test(`${mode.name} gamemode admits, denies and receives committed events`, { skip, timeout: 60000 }, async () => {
    const server = await startServer({ env: { VITA_GAMEMODE: mode.name } });
    try {
      const denied = await join(server, mode.closed, 'Mallory');
      await denied.expectError('join_denied', 8000);
      // Idle gamemode: every committed event reaches it.
      const a = await join(server, mode.allowed, 'Alice');
      await welcome(a);
      await logContains(server, new RegExp(`gamemode: Alice joined ${mode.allowed}`));
      await a.send({ type: 'respawn', seq: 1, destination: 'airport' });
      await logContains(server, /gamemode: Alice respawned: epoch 2, seq 1/);
      a.close();
      await logContains(server, new RegExp(`gamemode: Alice left ${mode.allowed}: quit`));
      assert.doesNotMatch(server.log(), /gamemode event failed/);
      // Burst: the world stays authoritative and responsive; notifications beyond
      // the in-flight bound are dropped and logged, never applied late.
      const b = await join(server, mode.allowed, 'Bob');
      const bob = await welcome(b);
      for (let seq = 1; seq <= 60; seq++) await b.send({ type: 'respawn', seq, destination: 'airport' });
      const players = await b.snapshotMatching(ps => ps.some(p => p.id === bob && p.respawn_seq === 60), 8000);
      assert.equal(players.find(p => p.id === bob).spawn_epoch, 61);
      assert.equal((await server.status()).players, 1);
      b.close();
      await server.waitStatus(s => s.players === 0, 8000);
    } finally { await server.stop(); }
  });
}

test('C# FreeRoam ativado por configuração admite, limita e observa respawn',
  { skip: modes[1].files.every(existsSync) ? false : 'gamemode C# não instalado', timeout: 60000 }, async () => {
    const server = await startServer({ env: {
      VITA_GAMEMODE: 'csharp', VITA_CSHARP_MODE: 'freeroam', VITA_FREEROAM_MAX_PLAYERS: '2',
    } });
    try {
      const denied = await join(server, 'lobby', 'Mallory');
      await denied.expectError('join_denied', 8000);
      const a = await join(server, 'freeroam', 'Alice');
      await welcome(a);
      const b = await join(server, 'freeroam', 'Bob');
      await welcome(b);
      const full = await join(server, 'freeroam', 'Carol');
      await full.expectError('join_denied', 8000);
      await a.send({ type: 'respawn', seq: 1, destination: 'airport' });
      await logContains(server, /gamemode: Alice respawned: epoch 2, seq 1/);
      a.close(); b.close();
      await server.waitStatus(s => s.players === 0, 8000);
    } finally { await server.stop(); }
  });
