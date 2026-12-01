// Persistent C# host and protocol v7 game commands, against a real server.
// Game clients here are fakes: this proves transport and correlation only.
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { startServer, join, sleep, stage } from '../conformance/harness.mjs';

const FIXTURE = stage('fixtures', 'host-fixture', 'CSharpHostFixture.dll');
const options = { skip: existsSync(FIXTURE) ? false : 'host fixture not installed here', timeout: 60000 };
const OPS = ['player.state', 'npc.create', 'npc.damage', 'native.call'];

async function host(env = {}) {
  const server = await startServer({ env: { VITA_GAMEMODE: 'csharp-host', VITA_CSHARP_ASSEMBLY: FIXTURE, ...env } });
  await server.waitStatus(s => s.script_host === 'running', 8000);
  return server;
}
// The host accepts events before .NET finishes starting, so the first admission may time out.
async function enter(server, name, { version = 7, ops, room = 'test', identity } = {}) {
  for (let attempt = 0; ; attempt++) {
    const peer = await join(server, room, name, { version, identity });
    const first = await peer.receive(8000);
    if (first.type === 'error' && first.code === 'gamemode_unavailable' && attempt < 5) { await sleep(300); continue; }
    assert.equal(first.type, 'welcome', JSON.stringify(first));
    peer.id = first.player_id;
    if (ops) await peer.send({ type: 'capabilities', ops });
    await peer.send({ type: 'ready' });
    return peer;
  }
}
async function next(peer, type, ms = 8000) {
  const deadline = Date.now() + ms;
  for (;;) {
    const m = await peer.receive(Math.max(1, deadline - Date.now()));
    if (m.type === type) return m;
    assert.ok(['snapshot', 'player_joined', 'player_left', 'world', 'entities'].includes(m.type), JSON.stringify(m));
  }
}
const text = async peer => (await next(peer, 'gamemode_message')).text;
const answer = (peer, command, value, error = '') =>
  peer.send({ type: 'game_result', id: command.id, ok: error === '', error, value });

test('memory, timers and storage live across events', options, async () => {
  const server = await host();
  try {
    const a = await enter(server, 'Memory');
    const n = Number((await text(a)).split('=')[1]);
    const b = await enter(server, 'Memory');
    assert.equal(await text(b), `joins=${n + 1}`);
    const t = await enter(server, 'Timer');
    assert.deepEqual([await text(t), await text(t), await text(t)], ['tick 1', 'tick 2', 'tick 3']);
    await sleep(250);
    assert.ok(!t.inbox.some(m => m.type === 'gamemode_message'), 'disposed timer must stop');
    assert.equal(await text(await enter(server, 'Storage')), '1 True 2 42 True False');
  } finally { assert.equal((await server.stop()).code, 0); }
});

test('admission is fail-closed and does not stall the host', options, async () => {
  const server = await host();
  try {
    await enter(server, 'Warm');
    await (await join(server, 'test', 'Banned', { version: 7 })).expectError('join_denied');
    await (await join(server, 'test', 'Throw', { version: 7 })).expectError('join_denied');
    const hung = await join(server, 'test', 'Hang', { version: 7 });
    await enter(server, 'Other'); // handled while Hang is still waiting
    await hung.expectError('gamemode_unavailable', 5000);
    await (await enter(server, 'Kick')).expectError('kicked');
  } finally { await server.stop(); }
});

test('game commands are correlated and errors are reported', options, async () => {
  const server = await host();
  try {
    const p = await enter(server, 'Commander', { ops: OPS });
    const other = await enter(server, 'Bystander', { ops: OPS });
    const c1 = await next(p, 'game_command');
    assert.deepEqual(Object.keys(c1).sort(), ['args', 'id', 'op', 'tick', 'type']);
    assert.equal(c1.op, 'player.state');
    // Another player answering this id must not complete it.
    await answer(other, c1, { pose: { x: 9, y: 0, z: 0, heading: 0 }, health: 1 });
    await answer(p, c1, { pose: { x: 5, y: 0, z: 0, heading: 0 }, health: 80 });
    assert.equal(await text(p), 'health=80 x=5');
    const c2 = await next(p, 'game_command');
    assert.deepEqual([c2.op, c2.args], ['npc.create', { model: null, x: 1, y: 2, z: 3, heading: 90 }]);
    await answer(p, c2, { handle: 12 });
    const c3 = await next(p, 'game_command');
    assert.deepEqual([c3.op, c3.args], ['npc.damage', { handle: 12, amount: 5 }]);
    await answer(p, c3, null);
    const c4 = await next(p, 'game_command');
    assert.deepEqual(c4.args, { hash: '0x158c3f087dc97878', args: [{ t: 'entity', v: 12 }] });
    await answer(p, c4, { raw: '000000000000002a' });
    assert.equal(await text(p), 'npc=12 native=42');
    assert.equal(await text(p), 'error=unsupported'); // vehicle.create was never announced
    assert.ok(!other.inbox.some(m => m.type === 'game_command'));
  } finally { await server.stop(); }
});

test('rejections, timeouts and older protocols reach the script as errors', options, async () => {
  const server = await host({ VITA_COMMAND_TIMEOUT_MS: '300' });
  try {
    const p = await enter(server, 'Commander', { ops: OPS });
    await answer(p, await next(p, 'game_command'), null, 'game_rejected');
    assert.equal(await text(p), 'error=game_rejected');
    const silent = await enter(server, 'Silent', { ops: OPS });
    const late = await next(silent, 'game_command');
    assert.equal(await text(silent), 'error=timeout');
    await answer(silent, late, null); // ignored, connection survives
    await sleep(100);
    assert.equal(silent.closed, false);
    assert.equal(await text(await enter(server, 'Legacy', { version: 6 })), 'error=unsupported');
    await (async () => { const v6 = await enter(server, 'Old', { version: 6 });
      await v6.send({ type: 'capabilities', ops: OPS }); await v6.expectError('invalid_message'); })();
    for (const bad of [{ type: 'capabilities', ops: ['Bad Op'] }, { type: 'capabilities', ops: Array(65).fill('a') },
      { type: 'game_result', id: -1, ok: true, error: '', value: null }, { type: 'game_result', id: 1, ok: true, value: 1 }]) {
      const peer = await enter(server, 'Bad');
      await peer.send(bad);
      await peer.expectError('invalid_message');
    }
  } finally { await server.stop(); }
});

const UI = ['ui.show', 'ui.update', 'ui.notify', 'ui.hide', 'ui.clear'];
const ui = (screen, element, kind, value = '') => ({ type: 'ui_event', screen, element, kind, value });
test('screens reach one client and only real events reach the script', options, async () => {
  const server = await host();
  try {
    const p = await enter(server, 'Ui', { ops: UI });
    const show = await next(p, 'game_command');
    assert.equal(show.op, 'ui.show');
    assert.deepEqual(show.args, { id: 'menu', anchor: 'Center', width: 360, interactive: true, title: 'Loja', elements: [
      { type: 'text', id: 'saldo', text: 'Saldo: 10', size: 20, color: '#ffcc00' }, { type: 'progress', id: 'vida', value: 80, max: 100 },
      { type: 'input', id: 'nome', placeholder: 'Nome', max_length: 5 }, { type: 'button', id: 'buy', text: 'Comprar' }] });
    await answer(p, show, null);
    for (const args of [{ screen: 'menu', element: 'saldo', text: 'Saldo: 5' }, { screen: 'menu', element: 'vida', value: 40 }]) {
      const c = await next(p, 'game_command');
      assert.deepEqual([c.op, c.args], ['ui.update', args]);
      await answer(p, c, null);
    }
    const notice = await next(p, 'game_command');
    assert.deepEqual([notice.op, notice.args], ['ui.notify', { text: 'Oi', kind: 'success', seconds: 2 }]);
    await answer(p, notice, null);
    assert.equal(await text(p), 'shown');
    assert.equal(await text(p), 'error=unknown_element open=True');
    // Forged: wrong screen, wrong element, wrong kind, too long, unknown kind.
    for (const e of [ui('other', 'buy', 'click'), ui('menu', 'nope', 'click'), ui('menu', 'saldo', 'click'), ui('menu', 'buy', 'submit', 'x'),
      ui('menu', 'nome', 'submit', 'abcdef'), ui('menu', 'buy', '7'), ui('menu', 'buy', 'click', 'x')]) await p.send(e);
    await p.send(ui('menu', 'buy', 'click'));
    assert.equal(await text(p), 'click buy');
    await p.send(ui('menu', 'nome', 'submit', 'ação!'));
    assert.equal(await text(p), 'submit ação!');
    await p.send(ui('menu', '', 'close'));
    assert.equal(await text(p), 'closed open=False');
    await p.send(ui('menu', 'buy', 'click')); // closed already
    await sleep(200);
    assert.ok(!p.inbox.some(m => m.type === 'gamemode_message'));
    const refused = await enter(server, 'Ui', { ops: UI });
    await answer(refused, await next(refused, 'game_command'), null, 'ui_unavailable');
    assert.equal(await text(refused), 'error=ui_unavailable open=False');
    for (const bad of [ui('menu', 'buy', 'click', 'x'.repeat(513)), ui('Bad Id', 'b', 'click'), { type: 'ui_event', screen: 'm' }]) {
      const peer = await enter(server, 'Bad');
      await peer.send(bad);
      await peer.expectError('invalid_message');
    }
    const old = await enter(server, 'Old', { version: 6 });
    await old.send(ui('menu', 'buy', 'click'));
    await old.expectError('invalid_message');
  } finally { await server.stop(); }
});

test('a crashed host restarts and learns the connected players', options, async () => {
  const server = await host();
  try {
    const stay = await enter(server, 'Stay');
    await enter(server, 'Crash');
    const deadline = Date.now() + 8000;
    while (!/fixture players=2/.test(server.log()) && Date.now() < deadline) await sleep(50);
    assert.match(server.log(), /script host exited; restarting/);
    assert.match(server.log(), /fixture players=2/);
    assert.equal(stay.closed, false);
    assert.match(await text(await enter(server, 'Memory')), /^joins=1$/);
  } finally { assert.equal((await server.stop()).code, 0); }
});

const pose = (seq, x) => ({ type: 'pose', seq, position: { x, y: 0, z: 0 }, heading: 0 });
const seen = async (peer, id) => {
  await sleep(150);
  peer.inbox.length = 0;
  return (await next(peer, 'snapshot')).players.find(q => q.id === id).engine?.pose.position.x ?? null;
};
for (const policy of ['report', 'enforce']) {
  test(`pose policy ${policy}`, options, async () => {
    const server = await host({ VITA_POSE_POLICY: policy });
    try {
      assert.equal((await server.status()).network.pose_policy, policy);
      const p = await enter(server, 'Runner');
      await p.send(pose(1, 0));
      await p.send(pose(2, 5));
      assert.equal(await seen(p, p.id), 5);
      await p.send(pose(3, 5000));
      assert.equal(await text(p), `violation rejected=${policy === 'enforce' ? 'True' : 'False'}`);
      assert.equal(await seen(p, p.id), policy === 'enforce' ? 5 : 5000);
    } finally { await server.stop(); }
  });
}

test('enforce requires the configured spawn and allows server-ordered respawn', options, async () => {
  const server = await host({ VITA_POSE_POLICY: 'enforce', VITA_AIRPORT_ENGINE: '1000,0,0,0' });
  try {
    const p = await enter(server, 'Runner');
    await p.send(pose(1, 0));
    assert.equal(await text(p), 'violation rejected=True');
    assert.equal(await seen(p, p.id), null);
    await p.send(pose(2, 1002));
    assert.equal(await seen(p, p.id), 1002);
    await p.send({ type: 'respawn', seq: 1, destination: 'airport' });
    await p.send(pose(3, 990));
    assert.equal(await seen(p, p.id), 990);
  } finally { await server.stop(); }
});

test('scripts control the shared world and hear what happens to its entities', options, async () => {
  const server = await host();
  try {
    const p = await enter(server, 'World', { version: 8, ops: ['entity.sync'] });
    await p.send({ type: 'pose', seq: 1, position: { x: 0, y: 0, z: 0 }, heading: 0 });
    const seen = { npc: null, box: null, texts: [], world: null, cleared: null };
    const until = async (done, ms = 8000) => {
      const deadline = Date.now() + ms;
      while (!done()) {
        const m = await p.receive(Math.max(1, deadline - Date.now()));
        if (m.type === 'world') seen.world = m.settings;
        if (m.type === 'area_clear') seen.cleared = m;
        if (m.type === 'gamemode_message') seen.texts.push(m.text);
        if (m.type === 'entities') {
          for (const e of m.upsert) seen[e.kind === 'npc' ? 'npc' : 'box'] = e;
          for (const id of m.remove) if (seen.box?.id === id) seen.box = null;
        }
        assert.notEqual(m.type, 'error', JSON.stringify(m));
      }
    };
    await until(() => seen.texts.length >= 2);
    assert.deepEqual(seen.texts.splice(0), ['18:30 npc 100 90 1 2', 'error=invalid_position']);
    assert.deepEqual(seen.world.time, { seconds: 66600, scale: 30, frozen: true });
    assert.equal(seen.world.weather.type, '614a1f91'); // joaat("sunny")
    assert.deepEqual(seen.world.police, { mode: 'capped', max_level: 2 });
    assert.equal(seen.world.hidden[0].model, 'eebae6ad3830e800'); // model hash of "airbus"
    assert.deepEqual(seen.cleared.kinds, ['vehicles']);
    await until(() => seen.npc?.owner === p.id && !seen.box);
    assert.deepEqual(seen.npc.task, { type: 'go_to', to: { x: 9, y: 9, z: 9 }, speed: 1 });
    await p.send({ type: 'entity_state', states: [{ id: seen.npc.id, epoch: seen.npc.owner_epoch, position: { x: 9, y: 9, z: 9 },
      rotation: [0, 0, 0, 1], velocity: { x: 0, y: 0, z: 0 }, task_done: seen.npc.task_id }] });
    await until(() => seen.texts.length >= 1);
    await p.send({ type: 'entity_damage', id: seen.npc.id, amount: 40 });
    await until(() => seen.npc.health === 60);
    assert.equal(seen.npc.task.type, 'flee');
    await p.send({ type: 'entity_damage', id: seen.npc.id, amount: 900 });
    await until(() => seen.npc.dead && seen.texts.length >= 4);
    assert.deepEqual(seen.texts, ['task_done 0 by=World', 'damaged 40 by=World', 'damaged 900 by=World', 'died 900 by=World']);
    // State set by a script outlives an empty room.
    p.close();
    await sleep(300);
    const q = await enter(server, 'Later', { version: 8 });
    assert.equal((await next(q, 'world')).settings.time.seconds, 66600);
  } finally { await server.stop(); }
});

test('characters of identified players survive a restart; guests leave nothing', options, async () => {
  const { mkdtempSync } = await import('node:fs');
  const { tmpdir } = await import('node:os');
  const path = await import('node:path');
  const env = { VITA_STORAGE: 'sqlite', VITA_DATABASE: path.join(mkdtempSync(path.join(tmpdir(), 'vita-char-')), 'vita.db'),
    VITA_ACCOUNTS: 'optional', VITA_CSHARP_ASSEMBLY: stage('gamemodes', 'csharp', 'Characters', 'Characters.dll') };
  const owner = { version: 8, ops: ['player.teleport', 'player.set_health', 'player.state'], identity: 'a'.repeat(64) };
  const at = (seq, x) => ({ type: 'pose', seq, position: { x, y: 2, z: 3 }, heading: 45 });
  let server = await host(env);
  try {
    const p = await enter(server, 'Ana', owner);
    assert.equal(await text(p), 'Visit 1, 0 m so far.');
    for (let i = 1; i <= 30; i++) { await p.send(at(i, i)); await sleep(60); }
    await sleep(700);
    p.close();
    const g = await enter(server, 'Visita', { version: 8, ops: owner.ops });
    assert.equal(await text(g), 'Guest: nothing will be saved.');
    g.close();
    await sleep(500);
  } finally { await server.stop(); }
  server = await host(env);
  try {
    const p = await enter(server, ' ANA ', owner);
    const m = await text(p);
    assert.match(m, /^Visit 2, (2\d|30) m so far\.$/);
    const tp = await next(p, 'game_command');
    assert.deepEqual([tp.op, tp.args], ['player.teleport', { x: 30, y: 2, z: 3, heading: 45 }]);
  } finally { await server.stop(); }
});

test('a script that eats memory is stopped by its limit and the server goes on', { ...options, skip: process.platform === 'win32' ? options.skip : 'Windows job limit' }, async () => {
  const server = await host({ VITA_SCRIPT_MEMORY_MB: '256' });
  try {
    const a = await enter(server, 'Memory');
    await text(a);
    await enter(server, 'Hog');
    await server.waitStatus(s => s.script_host === 'down', 20000);
    await server.waitStatus(s => s.script_host === 'running', 15000);
    assert.equal(a.closed, false);
    assert.equal(await text(await enter(server, 'Memory')), 'joins=1'); // a fresh host
  } finally { await server.stop(); }
});

test('two joins with one nickname, at once: the script may accept both, the server takes one', options, async () => {
  const server = await host({ VITA_ACCOUNTS: 'optional' });
  try {
    (await enter(server, 'Warm')).close(); // the host is answering from here on
    const firsts = await Promise.all(['Dupla', 'dupla', 'DUPLA'].map(async name => {
      const peer = await join(server, 'test', name, { version: 8 });
      return peer.receive(8000);
    }));
    assert.deepEqual(firsts.map(m => m.code ?? m.type).sort(), ['name_in_use', 'name_in_use', 'welcome']);
  } finally { await server.stop(); }
});

test('natives: the catalog checks types before anything reaches the game', options, async () => {
  const server = await host();
  try {
    const p = await enter(server, 'Natives', { ops: OPS });
    const reply = async (args, value) => {
      const c = await next(p, 'game_command');
      assert.deepEqual([c.op, c.args.args], ['native.call', args]);
      await answer(p, c, value);
    };
    await reply([{ t: 'local_ped', v: 0 }, { t: 'int', v: 1 }], { vec: [1.5, 2, 3] });
    await reply([{ t: 'local_ped', v: 0 }, { t: 'int', v: 0 }], { ref: 7 });
    await reply([{ t: 'vec3', v: [1.5, 2, 3] }, { t: 'out', v: 0 }, { t: 'out', v: 0 }], { raw: '0000000000000001', out: [[0, 0, 4], [0, 0, 1]] });
    await reply([{ t: 'ref', v: 7 }, { t: 'float', v: 8 }, { t: 'int', v: 0 }], {});
    assert.equal(await text(p), '1 7 True 2');
    assert.equal(await text(p), 'needs_script_thread,unknown_native,unsupported_native,argument,argument,argument,argument');
    const q = await enter(server, 'Natives', { ops: OPS });
    const c = await next(q, 'game_command');
    await answer(q, c, '000000000000002a'); // an answer of another shape
    assert.equal(await text(q), 'error=invalid_result');
  } finally { await server.stop(); }
});
