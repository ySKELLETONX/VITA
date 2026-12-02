// VITA_STORY_COMPLETE: the server announces the story mode in /v1/status and in the v5+ welcome;
// the bridge applies it in the game (tools/game_story.py).
//   VITA_SERVER=/path/to/vita-server node --test --test-concurrency=1 tests/conformance/*.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { startServer, join, TOKEN } from './harness.mjs';

async function welcome(peer) {
  const message = await peer.receive();
  assert.equal(message.type, 'welcome', JSON.stringify(message));
  return message;
}

test('story mode is the game save by default', async () => {
  const server = await startServer();
  try {
    assert.equal((await server.status()).server.story, 'game');
    const a = await join(server, 'one', 'Alice', { version: 8 });
    assert.equal((await welcome(a)).story, 'game');
    a.close();
  } finally { await server.stop(); }
});

test('VITA_STORY_COMPLETE=1 announces a completed story to v5+ clients only', async () => {
  const server = await startServer({ env: { VITA_STORY_COMPLETE: '1' } });
  try {
    assert.equal((await server.status()).server.story, 'completed');
    const a = await join(server, 'one', 'Alice', { version: 8 });
    assert.equal((await welcome(a)).story, 'completed');
    const b = await join(server, 'one', 'Bob');
    const v4 = await welcome(b);
    assert.equal(v4.version, 4);
    assert.equal(Object.hasOwn(v4, 'story'), false);
    a.close(); b.close();
  } finally { await server.stop(); }
});

test('an invalid VITA_STORY_COMPLETE stops the server', async () => {
  const child = spawn(process.env.VITA_SERVER, [], {
    env: { PATH: process.env.PATH, VITA_CONFIG: 'none', VITA_STORAGE: 'memory', VITA_JOIN_TOKEN: TOKEN,
      VITA_BIND: '127.0.0.1:0', VITA_STORY_COMPLETE: 'yes' },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  let log = '';
  child.stderr.on('data', d => { log += d; });
  child.stdout.on('data', d => { log += d; });
  const code = await new Promise(resolve => child.once('exit', resolve));
  assert.notEqual(code, 0);
  assert.match(log, /VITA_STORY_COMPLETE must be 0 or 1/);
});

// VITA_START_SAVE: the saves every player starts from, packed and announced with its SHA-256.
function unpack(buffer) {
  assert.equal(buffer.subarray(0, 8).toString('latin1'), 'VITASAVE');
  assert.equal(buffer.readUInt32LE(8), 1);
  const count = buffer.readUInt32LE(12), files = {};
  let at = 16;
  for (let i = 0; i < count; i++) {
    const length = buffer.readUInt16LE(at); at += 2;
    const name = buffer.subarray(at, at + length).toString('utf8'); at += length;
    const size = buffer.readUInt32LE(at); at += 4;
    files[name] = buffer.subarray(at, at + size).toString('latin1'); at += size;
  }
  assert.equal(at, buffer.length);
  return files;
}

test('VITA_START_SAVE is served whole and announced with its SHA-256', async () => {
  const { mkdtempSync, mkdirSync, writeFileSync, rmSync } = await import('node:fs');
  const { tmpdir } = await import('node:os');
  const path = await import('node:path');
  const crypto = await import('node:crypto');
  const folder = mkdtempSync(path.join(tmpdir(), 'vita-start-save-'));
  try {
    const slot = path.join(folder, '0009000000000001', 'SARC0000~f3a9b4e1a0576c96', 'v1');
    mkdirSync(slot, { recursive: true });
    writeFileSync(path.join(slot, '0'), Buffer.from([0, 1, 2, 255]));
    writeFileSync(path.join(slot, 'manifest'), 'm');
    const none = await startServer();
    try {
      assert.equal((await none.status()).server.start_save, null);
      assert.equal((await fetch(`http://127.0.0.1:${none.port}/v1/start-save`)).status, 404);
    } finally { await none.stop(); }
    const server = await startServer({ env: { VITA_START_SAVE: folder } });
    try {
      const announced = (await server.status()).server.start_save;
      const body = Buffer.from(await (await fetch(`http://127.0.0.1:${server.port}/v1/start-save`)).arrayBuffer());
      assert.equal(announced.bytes, body.length);
      assert.equal(announced.sha256, crypto.createHash('sha256').update(body).digest('hex'));
      assert.deepEqual(unpack(body), {
        '0009000000000001/SARC0000~f3a9b4e1a0576c96/v1/0': '\x00\x01\x02\xff',
        '0009000000000001/SARC0000~f3a9b4e1a0576c96/v1/manifest': 'm',
      });
    } finally { await server.stop(); }
    writeFileSync(path.join(slot, 'bad name'), 'x');
    const child = spawn(process.env.VITA_SERVER, [], {
      env: { PATH: process.env.PATH, VITA_CONFIG: 'none', VITA_STORAGE: 'memory', VITA_JOIN_TOKEN: TOKEN,
        VITA_BIND: '127.0.0.1:0', VITA_START_SAVE: folder },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    let log = '';
    child.stderr.on('data', d => { log += d; });
    assert.notEqual(await new Promise(resolve => child.once('exit', resolve)), 0);
    assert.match(log, /VITA_START_SAVE: unexpected file name bad name/);
  } finally { rmSync(folder, { recursive: true, force: true }); }
});
