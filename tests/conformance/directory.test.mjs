// Open servers (VITA_PUBLIC) and the directory that lists them.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createDirectory, describe, validHost } from '../../services/directory/server.mjs';
import { startServer, Peer, TOKEN, PROTOCOL_VERSION, sleep } from './harness.mjs';

async function open(options) {
  const server = createDirectory(options);
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const base = `http://127.0.0.1:${server.address().port}`;
  return {
    base,
    list: async () => (await (await fetch(`${base}/v1/servers`)).json()).servers,
    announce: body => fetch(`${base}/v1/announce`, { method: 'POST', body: typeof body === 'string' ? body : JSON.stringify(body) }),
    close: () => new Promise(resolve => { server.close(resolve); server.closeAllConnections(); }),
  };
}
const STATUS = { project: 'VITA', protocols: [4, 7], players: 3, server: { name: 'A', open: true, lobby: 'amigos', lobby_players: 2, max_players: 32 } };

async function hello(server, room, token, name = 'Guest') {
  const peer = new Peer(server.url);
  await peer.send({ type: 'join', version: PROTOCOL_VERSION, token, room, name });
  return peer;
}

test('a closed server still needs the token', async () => {
  const server = await startServer();
  try {
    assert.equal((await server.status()).server.open, false);
    await (await hello(server, 'amigos', '')).expectError('unauthorized');
  } finally { await server.stop(); }
});

test('an open server takes a nickname alone, only in its lobby', async () => {
  const server = await startServer({ env: { VITA_PUBLIC: '1', VITA_SERVER_NAME: 'Praia ção', VITA_LOBBY: 'praia' } });
  try {
    const { server: info } = await server.status();
    assert.deepEqual([info.name, info.open, info.lobby, info.max_players], ['Praia ção', true, 'praia', 32]);
    const guest = await hello(server, 'praia', '');
    assert.equal((await guest.receive()).type, 'welcome');
    await (await hello(server, 'outra', '')).expectError('unauthorized');
    await (await hello(server, 'praia', 'wrong')).expectError('unauthorized');
    const owner = await hello(server, 'outra', TOKEN, 'Owner');
    assert.equal((await owner.receive()).type, 'welcome');
    guest.close(); owner.close();
  } finally { await server.stop(); }
});

test('a bad public setting stops the server from starting', async () => {
  for (const env of [{ VITA_PUBLIC: 'yes' }, { VITA_SERVER_NAME: 'x'.repeat(49) }, { VITA_LOBBY: '../a' },
    { VITA_DIRECTORY_URL: 'https://example.invalid' }, { VITA_DIRECTORY_URL: 'http://a b/' },
    { VITA_DIRECTORY_URL: 'http://127.0.0.1:1', VITA_PUBLIC_PORT: '0' }])
    await assert.rejects(startServer({ env }), undefined, JSON.stringify(env));
});

test('a real server announces itself and leaves the list after it stops', async () => {
  const directory = await open({ ttlMs: 1500 });
  const server = await startServer({ env: { VITA_PUBLIC: '1', VITA_SERVER_NAME: 'Anunciado', VITA_DIRECTORY_URL: directory.base,
    VITA_AIRPORT_ENGINE: '1,2,3,4' } });
  try {
    let list = [];
    for (let i = 0; i < 100 && !list.length; ++i) { await sleep(20); list = await directory.list(); }
    assert.equal(list.length, 1);
    assert.equal(list[0].url, server.url);
    assert.deepEqual([list[0].name, list[0].open, list[0].entry_point, list[0].players], ['Anunciado', true, true, 0]);
    await server.stop();
    await sleep(1600);
    assert.deepEqual(await directory.list(), []);
  } finally { await server.stop(); await directory.close(); }
});

test('a server runs and stops normally with no directory there', async () => {
  const server = await startServer({ env: { VITA_DIRECTORY_URL: 'http://127.0.0.1:1' } });
  // Windows retries a refused connection for about two seconds.
  for (let i = 0; i < 100 && !/directory: not listed/.test(server.log()); ++i) await sleep(50);
  assert.match(server.log(), /directory: not listed/);
  assert.equal((await server.stop()).code, 0);
});

test('only what answers as a VITA server is listed, at the caller\'s own address', async () => {
  const directory = await open({ check: async (_ip, port) => {
    if (port === 1) throw new Error('refused');
    return port === 2 ? { project: 'other' } : STATUS;
  } });
  try {
    for (const body of ['{', '{}', '[]', 'null', { port: 0 }, { port: 70000 }, { port: '80' }, 'x'.repeat(2000)])
      assert.equal((await directory.announce(body)).status, 400);
    assert.equal((await directory.announce({ port: 1 })).status, 422);
    assert.equal((await directory.announce({ port: 2 })).status, 422);
    assert.equal((await directory.announce({ port: 7788, address: 'evil.example' })).status, 200);
    assert.deepEqual((await directory.list()).map(s => s.url), ['ws://127.0.0.1:7788/v1/ws']);
  } finally { await directory.close(); }
});

test('a private directory may list the address a server gives', async () => {
  const directory = await open({ trustAddress: true, check: async () => STATUS });
  try {
    assert.equal((await directory.announce({ port: 7788, address: 'a/b' })).status, 400);
    assert.equal((await directory.announce({ port: 7788, address: 'vita.lan' })).status, 200);
    assert.deepEqual((await directory.list()).map(s => s.url), ['ws://vita.lan:7788/v1/ws']);
  } finally { await directory.close(); }
});

test('announcements are limited by caller', async () => {
  const many = await open({ perMinute: 100, check: async () => STATUS });
  const few = await open({ perMinute: 2, check: async () => STATUS });
  try {
    for (let port = 1; port <= 8; ++port) assert.equal((await many.announce({ port })).status, 200);
    assert.equal((await many.announce({ port: 9 })).status, 503);
    assert.equal((await many.announce({ port: 8 })).status, 200);
    await few.announce({ port: 1 }); await few.announce({ port: 1 });
    assert.equal((await few.announce({ port: 1 })).status, 429);
  } finally { await many.close(); await few.close(); }
});

test('listed text is cleaned and bounded', () => {
  const d = describe({ ...STATUS, server: { name: '‮evil\n' + 'x'.repeat(99), lobby: '../x', open: 'yes', max_players: -1 } });
  assert.equal(d.name.length, 48);
  assert.ok(d.name.startsWith('evilx'));
  assert.deepEqual([d.lobby, d.open, d.max_players], ['amigos', false, 0]);
  assert.equal(describe(null), null);
  for (const host of ['10.0.0.1', '::1', 'a.example']) assert.ok(validHost(host));
  for (const host of ['', 'a b', 'a/b', 'a:1', '-a', 5]) assert.ok(!validHost(host));
});
