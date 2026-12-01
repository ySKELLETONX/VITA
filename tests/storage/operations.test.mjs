// Accounts, bans, room tokens, limits by origin, administration, metrics and backups,
// against a real server.
import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readdirSync, writeFileSync, copyFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { startServer, join, Peer, sleep, TOKEN } from '../conformance/harness.mjs';

const ADMIN = 'admin-token-for-tests-24-characters';
const secret = n => n.toString(16).padStart(64, '0');
const dir = () => mkdtempSync(path.join(tmpdir(), 'vita-ops-'));

async function enter(server, name, { identity, token = TOKEN, room = 'amigos', version = 8 } = {}) {
  const peer = new Peer(server.url);
  await peer.send({ type: 'join', version, token, room, name, ...(identity === undefined ? {} : { identity }) });
  const first = await peer.receive();
  if (first.type === 'error') return first.code;
  assert.equal(first.type, 'welcome');
  peer.id = first.player_id;
  await peer.send({ type: 'ready' });
  return peer;
}
async function admin(server, op, body, token = ADMIN) {
  const r = await fetch(`http://127.0.0.1:${server.port}/v1/${op}`, { method: body ? 'POST' : 'GET',
    headers: { authorization: `Bearer ${token}` }, body: body && JSON.stringify(body) });
  const text = await r.text();
  return { status: r.status, body: r.headers.get('content-type') === 'application/json' ? JSON.parse(text) : text };
}
async function ended(peer, code, ms = 3000) {
  const deadline = Date.now() + ms;
  for (;;) {
    const m = await peer.receive(Math.max(1, deadline - Date.now()));
    if (m.type === 'error') { assert.equal(m.code, code); return; }
  }
}

test('a nickname belongs to the launcher that used it first, also after a restart', async () => {
  const VITA_DATABASE = path.join(dir(), 'vita.db');
  const env = { VITA_STORAGE: 'sqlite', VITA_DATABASE, VITA_ACCOUNTS: 'optional' };
  let server = await startServer({ env });
  try {
    assert.equal((await server.status()).server.accounts, 'optional');
    const a = await enter(server, 'Alice', { identity: secret(1) });
    assert.ok(a.id);
    assert.equal(await enter(server, 'ALICE', { identity: secret(2) }), 'name_taken');
    assert.equal(await enter(server, ' alice '), 'name_taken');
    const guest = await enter(server, 'Visita');
    assert.ok(guest.id);
    assert.equal(await enter(server, 'visita'), 'name_in_use');
    // The owner coming back replaces the old session.
    const again = await enter(server, 'alice', { identity: secret(1) });
    assert.ok(again.id);
    await ended(a, 'replaced');
    for (const n of ['um', 'dois']) (await enter(server, n, { identity: secret(1) })).close();
    assert.equal(await enter(server, 'tres', { identity: secret(1) }), 'too_many_names');
    for (const bad of ['', 'xyz', secret(1).toUpperCase().replace(/0/g, 'A'), 5])
      assert.equal(await enter(server, 'Ruim', { identity: bad }), 'invalid_join');
    assert.equal(await enter(server, 'Sete', { identity: secret(9), version: 7 }), 'invalid_join');
  } finally { await server.stop(); }
  server = await startServer({ env });
  try {
    assert.equal(await enter(server, 'Alice'), 'name_taken');
    assert.ok((await enter(server, 'Alice', { identity: secret(1) })).id);
  } finally { await server.stop(); }
});

test('required accounts refuse guests; off changes nothing', async () => {
  const strict = await startServer({ env: { VITA_ACCOUNTS: 'required' } });
  try {
    assert.equal(await enter(strict, 'Ana'), 'identity_required');
    assert.equal(await enter(strict, 'Ana', { version: 7 }), 'identity_required');
    assert.ok((await enter(strict, 'Ana', { identity: secret(1) })).id);
  } finally { await strict.stop(); }
  const off = await startServer();
  try {
    assert.ok((await enter(off, 'Ana')).id);
    assert.ok((await enter(off, 'Ana', { identity: secret(1) })).id);
  } finally { await off.stop(); }
  const open = await startServer({ env: { VITA_PUBLIC: '1' } });
  try { assert.equal((await open.status()).server.accounts, 'optional'); } finally { await open.stop(); }
});

test('without accounts a ban by id is a ban by address', async () => {
  const server = await startServer({ env: { VITA_ADMIN_TOKEN: ADMIN } });
  try {
    const a = await enter(server, 'Ana', { identity: secret(1) });
    assert.equal((await admin(server, 'admin/players')).body[0].identified, false);
    assert.equal((await admin(server, 'admin/ban', { account: 'Ana' })).body.error, 'accounts_off');
    assert.equal((await admin(server, 'admin/ban', { id: a.id })).body.kicked, 1);
    await ended(a, 'kicked');
    assert.equal(await enter(server, 'Outra', { identity: secret(1) }), 'banned');
    assert.deepEqual((await admin(server, 'admin/bans')).body.map(b => [b.kind, b.value]), [['ip', '127.0.0.1']]);
  } finally { await server.stop(); }
});

test('a room with its own token opens only that room', async () => {
  const file = path.join(dir(), 'rooms.json');
  const vip = 'token-da-sala-vip-com-24-ou-mais';
  writeFileSync(file, JSON.stringify({ rooms: { vip: { token: vip } } }));
  const server = await startServer({ env: { VITA_ROOMS_FILE: file } });
  try {
    assert.ok((await enter(server, 'Ana', { token: vip, room: 'vip' })).id);
    assert.equal(await enter(server, 'Bia', { token: vip, room: 'amigos' }), 'unauthorized');
    assert.ok((await enter(server, 'Operador', { room: 'vip' })).id);
  } finally { await server.stop(); }
  writeFileSync(file, JSON.stringify({ rooms: { vip: { token: 'curto' } } }));
  await assert.rejects(startServer({ env: { VITA_ROOMS_FILE: file } }), /VITA_ROOMS_FILE/);
});

test('administration needs its own token and bans hold', async () => {
  const server = await startServer({ env: { VITA_ADMIN_TOKEN: ADMIN, VITA_ACCOUNTS: 'optional' } });
  try {
    assert.equal((await admin(server, 'admin/players', null, TOKEN)).status, 401);
    (await enter(server, 'Reserva', { identity: secret(1) })).close();
    await sleep(200);
    const a = await enter(server, 'Alice', { identity: secret(1) });
    const g = await enter(server, 'Guest');
    const { body: players } = await admin(server, 'admin/players');
    assert.deepEqual(players.map(p => [p.name, p.room, p.ip, p.identified]).sort(),
      [['Alice', 'amigos', '127.0.0.1', true], ['Guest', 'amigos', '127.0.0.1', false]]);
    assert.equal((await admin(server, 'admin/message', { text: 'Aviso' })).body.delivered, 2);
    assert.equal((await admin(server, 'admin/kick', { id: g.id })).status, 200);
    await ended(g, 'kicked');
    assert.equal((await admin(server, 'admin/kick', { id: g.id })).body.error, 'unknown_player');
    assert.equal((await admin(server, 'admin/ban', { id: a.id, reason: 'teste' })).body.kicked, 1);
    await ended(a, 'kicked');
    assert.equal(await enter(server, 'Alice', { identity: secret(1) }), 'banned');
    assert.equal(await enter(server, 'Outra', { identity: secret(1) }), 'banned'); // same launcher, new nickname
    assert.equal(await enter(server, 'Reserva', { identity: secret(1) }), 'banned'); // and one it already had
    const { body: bans } = await admin(server, 'admin/bans');
    assert.deepEqual(bans.map(b => [b.kind, b.value, b.reason, b.expires_at]), [['account', 'alice', 'teste', null]]);
    assert.equal((await admin(server, 'admin/unban', { account: 'ALICE' })).status, 200);
    assert.equal((await admin(server, 'admin/unban', { account: 'alice' })).body.error, 'not_banned');
    assert.ok((await enter(server, 'Alice', { identity: secret(1) })).id);
    // A lost secret: the operator frees the nickname.
    assert.equal(await enter(server, 'Alice', { identity: secret(5) }), 'name_taken');
    assert.equal((await admin(server, 'admin/release', { account: 'alice' })).status, 200);
    assert.ok((await enter(server, 'Alice', { identity: secret(5) })).id);
    // By address, for everybody, with a deadline.
    const b = await enter(server, 'Visita');
    assert.equal((await admin(server, 'admin/ban', { ip: '127.0.0.1', minutes: 60 })).body.kicked >= 2, true);
    await ended(b, 'kicked');
    assert.equal(await enter(server, 'Nova'), 'banned');
    assert.ok((await admin(server, 'admin/bans')).body[0].expires_at > Date.now() / 1000);
    for (const [op, body] of [['admin/ban', {}], ['admin/ban', { ip: '1.2.3.4', minutes: 'x' }], ['admin/ban', { ip: '1.2.3.4', minutes: -1 }]])
      assert.equal((await admin(server, op, body)).status, 400, JSON.stringify(body));
    assert.equal((await admin(server, 'admin/nada', {})).status, 404);
  } finally { await server.stop(); }
  const closed = await startServer();
  try { assert.equal((await admin(closed, 'admin/players')).status, 404); } finally { await closed.stop(); }
});

test('limits by origin: connections, joins per minute and wrong tokens', async () => {
  const server = await startServer({ env: { VITA_LIMIT_LOOPBACK: '1', VITA_MAX_PER_IP: '2', VITA_JOINS_PER_MINUTE: '50', VITA_ADMIN_TOKEN: ADMIN } });
  try {
    const a = await enter(server, 'A');
    const b = await enter(server, 'B');
    assert.ok(a.id && b.id);
    const c = new Peer(server.url);
    await assert.rejects(c.opened);
    a.close();
    await a.waitClosed();
    await sleep(200);
    const d = await enter(server, 'D'); // the place came back
    assert.ok(d.id);
    b.close(); d.close();
    await sleep(200);
    for (let i = 0; i < 10; i++) assert.equal(await enter(server, 'X', { token: 'errado' }), 'unauthorized');
    await assert.rejects(new Peer(server.url).opened); // guessing tokens closes the door
    assert.equal((await admin(server, 'admin/players')).status, 429);
  } finally { await server.stop(); }
  const few = await startServer({ env: { VITA_LIMIT_LOOPBACK: '1', VITA_JOINS_PER_MINUTE: '3' } });
  try {
    for (let i = 0; i < 3; i++) { const p = await enter(few, `P${i}`); p.close(); await p.waitClosed(); }
    await assert.rejects(new Peer(few.url).opened);
    assert.equal((await few.status()).project, 'VITA'); // status stays readable
  } finally { await few.stop(); }
});

test('the address of a local proxy is taken only when trusted', async () => {
  for (const [trust, expected] of [['1', '203.0.113.7'], ['0', '127.0.0.1']]) {
    const server = await startServer({ env: { VITA_ADMIN_TOKEN: ADMIN, VITA_TRUST_PROXY: trust } });
    try {
      const { default: net } = await import('node:net');
      const s = net.connect(server.port, '127.0.0.1');
      s.write(`GET /v1/ws HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nX-Forwarded-For: 10.0.0.1, 203.0.113.7\r\n` +
        `Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n`);
      await new Promise(r => s.once('data', r));
      const text = JSON.stringify({ type: 'join', version: 8, token: TOKEN, room: 'amigos', name: 'P' });
      assert.ok(text.length < 126);
      const head = Buffer.from([0x81, 0x80 | text.length, 0, 0, 0, 0]);
      s.write(Buffer.concat([head, Buffer.from(text)]));
      await new Promise(r => s.once('data', r));
      assert.equal((await admin(server, 'admin/players')).body[0].ip, expected);
      s.destroy();
    } finally { await server.stop(); }
  }
});

test('metrics count what happened', async () => {
  const server = await startServer({ env: { VITA_ADMIN_TOKEN: ADMIN } });
  try {
    const a = await enter(server, 'A');
    assert.equal(await enter(server, 'B', { token: 'x' }), 'unauthorized');
    await sleep(300);
    const { status, body } = await admin(server, 'metrics');
    assert.equal(status, 200);
    const value = name => Number(new RegExp(`^${name} (\\S+)$`, 'm').exec(body)?.[1]);
    assert.equal(value('vita_players'), 1);
    assert.equal(value('vita_joins_total'), 1);
    assert.equal(value('vita_session_ends_total{code="unauthorized"}'.replace(/[{}"]/g, '\\$&')), 1);
    assert.ok(value('vita_ticks_total') >= 5 && value('vita_bytes_out_total') > 500 && value('vita_tick_seconds_max') < 0.05);
    assert.equal((await admin(server, 'metrics', null, 'x')).status, 401);
    a.close();
  } finally { await server.stop(); }
});

test('a backup taken while players are in restores everything', async () => {
  const folder = dir(), copies = path.join(folder, 'copias');
  const env = { VITA_STORAGE: 'sqlite', VITA_DATABASE: path.join(folder, 'vita.db'), VITA_ACCOUNTS: 'optional',
    VITA_ADMIN_TOKEN: ADMIN, VITA_BACKUP_DIR: copies, VITA_BACKUP_KEEP: '2' };
  const server = await startServer({ env });
  let name;
  try {
    const a = await enter(server, 'Alice', { identity: secret(1) });
    await admin(server, 'admin/ban', { account: 'Malvado' });
    for (let i = 0; i < 3; i++) {
      const r = await admin(server, 'admin/backup', {});
      assert.equal(r.status, 200, JSON.stringify(r.body));
      name = r.body.file;
      await sleep(1100);
    }
    assert.equal(readdirSync(copies).length, 2); // the oldest went away
    assert.ok(!readdirSync(copies).some(f => /part|wal|shm/.test(f)));
    a.close();
  } finally { await server.stop(); }
  const restored = path.join(folder, 'restaurado.db');
  copyFileSync(path.join(copies, name), restored);
  const again = await startServer({ env: { ...env, VITA_DATABASE: restored } });
  try {
    assert.equal(await enter(again, 'Alice', { identity: secret(2) }), 'name_taken');
    assert.ok((await enter(again, 'Alice', { identity: secret(1) })).id);
    assert.deepEqual((await admin(again, 'admin/bans')).body.map(b => b.value), ['malvado']);
    assert.match(again.log(), /1 session\(s\) left open/); // Alice was online in that copy
  } finally { await again.stop(); }
});

test('settings that make no sense stop the server', async () => {
  for (const env of [{ VITA_ADMIN_TOKEN: 'curto' }, { VITA_ACCOUNTS: 'talvez' }, { VITA_BACKUP_MINUTES: '5' }])
    await assert.rejects(startServer({ env }), /VITA_/);
});
