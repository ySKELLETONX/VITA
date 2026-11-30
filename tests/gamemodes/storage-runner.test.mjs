import test from 'node:test';
import assert from 'node:assert/strict';
import { stage } from '../conformance/harness.mjs';
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const jsRunner = fileURLToPath(new URL('../../gamemodes/js/runner.mjs', import.meta.url));
const jsFixture = fileURLToPath(new URL('../../gamemodes/js/storage-fixture.mjs', import.meta.url));
const csRunner = process.env.VITA_CSHARP_RUNNER ?? stage('gamemodes', 'csharp', 'Runner', 'Runner.dll');
const csFixture = process.env.VITA_CSHARP_ASYNC_FIXTURE ?? stage('fixtures', 'async-fixture', 'CSharpAsyncFixture.dll');
const player = '00000000-0000-4000-8000-000000000001';
const admission = {bridge_version: 2, event: 'pre_join', room: 'storage', name: 'Alice', visible_players: 0};
const notification = type => ({bridge_version: 2, event: {type, room: 'storage', player_id: player,
  player_name: 'Alice', room_count: 1, room_capacity: 32, leave_reason: type === 'player_left' ? 'quit' : '',
  tick: 2, respawn_seq: 0, spawn_epoch: 1}});

function invoke(argv, message, state) {
  return new Promise((resolve, reject) => {
    const child = spawn(argv[0], argv.slice(1), {stdio: ['pipe', 'pipe', 'pipe']});
    let stderr = '', pending = '', final;
    const timer = setTimeout(() => child.kill(), 3000);
    child.stderr.on('data', chunk => { stderr += chunk; });
    child.stdout.on('data', chunk => {
      pending += chunk;
      for (let newline; (newline = pending.indexOf('\n')) >= 0;) {
        const frame = JSON.parse(pending.slice(0, newline));
        pending = pending.slice(newline + 1);
        if (frame.kind?.startsWith('storage_')) {
          assert.equal(frame.bridge_version, 2);
          assert.equal(frame.key, 'counter');
          const current = state.get(frame.key);
          let found = false, revision = 0, value = null;
          if (frame.kind === 'storage_get') {
            found = !!current;
            revision = current?.revision ?? 0;
            value = current?.value ?? null;
          } else if (frame.kind === 'storage_put') {
            if ((current?.revision ?? 0) === frame.expected_revision) {
              found = true; revision = frame.expected_revision + 1;
              state.set(frame.key, {value: frame.value, revision});
            }
          } else throw new Error(`unexpected frame ${frame.kind}`);
          child.stdin.write(JSON.stringify({bridge_version: 2, kind: 'storage_result', found, revision, value}) + '\n');
        } else {
          final = frame;
          child.stdin.end();
        }
      }
    });
    child.on('error', reject);
    child.on('close', code => { clearTimeout(timer); resolve({code, final, stderr, pending}); });
    child.stdin.write(JSON.stringify(message) + '\n');
  });
}

for (const [name, argv, skip] of [
  ['JavaScript', ['node', jsRunner, jsFixture], false],
  ['C#', ['dotnet', csRunner, csFixture], !existsSync(csRunner) || !existsSync(csFixture)]
]) {
  test(`${name} storage survives fresh callbacks and rejects stale writes`, {skip}, async () => {
    const state = new Map();
    for (let i = 1; i <= 2; ++i) {
      const result = await invoke(argv, admission, state);
      assert.equal(result.code, 0, result.stderr);
      assert.deepEqual(result.final, {bridge_version: 2, allow: true, reason: ''});
      assert.deepEqual(state.get('counter'), {value: i, revision: i});
    }
    const stale = await invoke(argv, notification('player_joined'), state);
    assert.equal(stale.code, 0, stale.stderr);
    assert.deepEqual(stale.final.logs, ['conflict']);
    assert.deepEqual(state.get('counter'), {value: 2, revision: 2});
    const read = await invoke(argv, notification('player_left'), state);
    assert.equal(read.code, 0, read.stderr);
    assert.deepEqual(read.final.logs, ['counter:2']);
    assert.equal(read.pending, '');
  });
}
