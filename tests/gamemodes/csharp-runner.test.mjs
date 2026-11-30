import test from 'node:test';
import assert from 'node:assert/strict';
import { stage } from '../conformance/harness.mjs';
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';

const runner = process.env.VITA_CSHARP_RUNNER ?? stage('gamemodes', 'csharp', 'Runner', 'Runner.dll');
const fixture = process.env.VITA_CSHARP_FIXTURE ?? stage('fixtures', 'fixture', 'CSharpFixtures.dll');
const asyncFixture = process.env.VITA_CSHARP_ASYNC_FIXTURE ?? stage('fixtures', 'async-fixture', 'CSharpAsyncFixture.dll');
const privateLobby = process.env.VITA_CSHARP_PRIVATE_LOBBY ?? stage('gamemodes', 'csharp', 'PrivateLobby', 'PrivateLobby.dll');
const skip = existsSync(runner) && existsSync(fixture) ? false : 'runner/fixture C# não publicados neste ambiente';
const skipAsync = existsSync(asyncFixture) && existsSync(privateLobby) && !skip ? false : 'plugins C# assíncronos não publicados neste ambiente';
const player = '00000000-0000-4000-8000-000000000001';
const admission = { bridge_version: 1, event: 'pre_join', room: 'lobby', name: 'Alice', visible_players: 0 };
const notification = (type, overrides = {}) => ({ bridge_version: 1, event: {
  type, room: 'lobby', player_id: player, player_name: 'Alice', room_count: 1,
  room_capacity: 32, leave_reason: type === 'player_left' ? 'quit' : '',
  tick: 2, respawn_seq: type === 'respawn' ? 1 : 0,
  spawn_epoch: type === 'respawn' ? 2 : 1, ...overrides,
} });

function invoke(message, { behavior = '', deadline = 2500, assembly = fixture, environment = {} } = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn('dotnet', [runner, assembly], { env: { ...process.env, VITA_TEST_BEHAVIOR: behavior, ...environment }, stdio: ['pipe', 'pipe', 'pipe'] });
    let stdout = '', stderr = '', timedOut = false;
    child.stdout.on('data', data => { stdout += data; });
    child.stderr.on('data', data => { stderr += data; });
    child.on('error', reject);
    const timer = setTimeout(() => { timedOut = true; child.kill(); }, deadline);
    child.on('close', (code, signal) => { clearTimeout(timer); resolve({ code, signal, stdout, stderr, timedOut }); });
    child.stdin.end(typeof message === 'string' ? message : JSON.stringify(message) + '\n');
  });
}

test('C# ciclo de vida, framing e encerramento limpo', { skip }, async () => {
  const joined = await invoke(notification('player_joined'));
  assert.equal(joined.code, 0);
  assert.equal(joined.timedOut, false);
  assert.equal(joined.stdout.split('\n').length, 2);
  assert.deepEqual(JSON.parse(joined.stdout).logs, ['handled:player_joined:Alice']);
  for (const input of [admission, notification('player_left'), notification('respawn')]) {
    const result = await invoke(input);
    assert.equal(result.code, 0, result.stderr);
    assert.equal(result.stdout.trim().split('\n').length, 1);
  }
});

test('C# exceção, entrada inválida e resultado inválido falham fechados', { skip }, async () => {
  for (const [input, behavior] of [[admission, 'throw'], ['{bad}\n', ''], [admission, 'invalid_reject'],
                                   [notification('player_joined'), 'too_many_logs'],
                                   [notification('player_joined'), 'large_output'],
                                   [notification('player_joined'), 'invalid_message'],
                                   [admission, 'admission_message']]) {
    const result = await invoke(input, { behavior });
    assert.notEqual(result.code, 0);
    assert.equal(result.stdout, '');
  }
});

test('C# player messages preserve recipient and text', { skip }, async () => {
  const result = await invoke(notification('player_joined'), { assembly: privateLobby });
  assert.equal(result.code, 0, result.stderr);
  assert.deepEqual(JSON.parse(result.stdout).messages,
    [{ player_id: player, text: 'Welcome to lobby, Alice!' }]);
});

test('C# script travado é encerrado pelo prazo do host de teste', { skip }, async () => {
  const result = await invoke(admission, { behavior: 'sleep', deadline: 500 });
  assert.equal(result.timedOut, true);
  assert.equal(result.stdout, '');
});

test('C# Console.WriteLine acidental não polui o protocolo', { skip }, async () => {
  const result = await invoke(admission, { behavior: 'pollute' });
  assert.equal(result.code, 0, result.stderr);
  assert.equal(result.stdout.trim().split('\n').length, 1, result.stdout);
  assert.equal(JSON.parse(result.stdout).allow, true);
  assert.match(result.stderr, /accidental plugin output/);
});

test('C# muitos eventos terminam sem estado retido pelo worker', { skip, timeout: 30000 }, async () => {
  for (let i = 0; i < 16; i++) {
    const result = await invoke(notification('respawn', { tick: i + 1, respawn_seq: i + 1, spawn_epoch: i + 2 }));
    assert.equal(result.code, 0, result.stderr);
    assert.deepEqual(JSON.parse(result.stdout).logs, ['handled:respawn:Alice']);
  }
});

test('C# logs com acentos saem como UTF-8 compatível com a ponte nativa', { skip }, async () => {
  const result = await invoke(notification('player_joined', { player_name: 'João' }));
  assert.equal(result.code, 0, result.stderr);
  assert.match(result.stdout, /João/);
  assert.deepEqual(JSON.parse(result.stdout).logs, ['handled:player_joined:João']);
});

test('C# eventos tipados, timer e log estruturado ficam fora do stdout', { skip: skipAsync }, async () => {
  const admitted = await invoke(admission, { assembly: asyncFixture });
  assert.equal(admitted.code, 0, admitted.stderr);
  assert.equal(JSON.parse(admitted.stdout).allow, true);
  const log = JSON.parse(admitted.stderr.trim());
  assert.deepEqual({ kind: log.kind, level: log.level, type: log.fields.type },
                   { kind: 'gamemode_log', level: 'info', type: 'pre_join' });
  const respawn = await invoke(notification('respawn'), { assembly: asyncFixture });
  assert.equal(respawn.code, 0, respawn.stderr);
  assert.deepEqual(JSON.parse(respawn.stdout).logs, ['respawn:2']);
});

test('C# callback assíncrono cancela antes do prazo externo', { skip: skipAsync }, async () => {
  const started = Date.now();
  const result = await invoke(admission, { assembly: asyncFixture, behavior: 'delay', deadline: 2500,
    environment: { VITA_CSHARP_CALLBACK_TIMEOUT_MS: '150' } });
  assert.notEqual(result.code, 0);
  assert.equal(result.timedOut, false);
  assert.ok(Date.now() - started < 1500);
  assert.equal(result.stdout, '');
});

test('C# configuração inválida falha antes do callback', { skip: skipAsync }, async () => {
  for (const environment of [{ VITA_CSHARP_CALLBACK_TIMEOUT_MS: '5000' },
                             { VITA_CSHARP_MODE: 'unknown' },
                             { VITA_CSHARP_MODE: 'freeroam', VITA_FREEROAM_MAX_PLAYERS: '99' }]) {
    const assembly = environment.VITA_CSHARP_CALLBACK_TIMEOUT_MS ? asyncFixture : privateLobby;
    const result = await invoke(admission, { assembly, environment });
    assert.notEqual(result.code, 0);
    assert.equal(result.stdout, '');
  }
});

test('C# PrivateLobby padrão e FreeRoam selecionável respeitam limite', { skip: skipAsync }, async () => {
  const initial = await invoke(admission, { assembly: privateLobby });
  assert.equal(initial.code, 0, initial.stderr);
  assert.equal(JSON.parse(initial.stdout).allow, true);
  const environment = { VITA_CSHARP_MODE: 'freeroam', VITA_FREEROAM_MAX_PLAYERS: '2' };
  const open = await invoke({ ...admission, room: 'freeroam', visible_players: 1 }, { assembly: privateLobby, environment });
  assert.equal(JSON.parse(open.stdout).allow, true);
  const full = await invoke({ ...admission, room: 'freeroam', visible_players: 2 }, { assembly: privateLobby, environment });
  assert.deepEqual(JSON.parse(full.stdout), { bridge_version: 1, allow: false, reason: 'room_full' });
  const closed = await invoke(admission, { assembly: privateLobby, environment });
  assert.equal(JSON.parse(closed.stdout).reason, 'room_closed');
  const respawn = await invoke(notification('respawn', { room: 'freeroam' }), { assembly: privateLobby, environment });
  assert.equal(respawn.code, 0, respawn.stderr);
  assert.deepEqual(JSON.parse(respawn.stdout).logs, ['Alice respawned: epoch 2, seq 1']);
});
