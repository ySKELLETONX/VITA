// SQLite behavior of the server: versioned migrations, session lifecycle, orphan
// reconciliation and durable gamemode state. Each test owns a temporary file.
import test from 'node:test';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import { startServer, join, welcome, sleep, stage, TOKEN } from '../conformance/harness.mjs';

async function withDatabase(fn, name = 'vita.db') {
  const folder = mkdtempSync(path.join(tmpdir(), 'vita-ação-'));
  try { return await fn(path.join(folder, name)); }
  finally { rmSync(folder, { recursive: true, force: true, maxRetries: 20, retryDelay: 100 }); }
}
function sql(file, text, ...values) {
  const db = new DatabaseSync(file, { timeout: 5000 });
  try { return db.prepare(text).all(...values).map(row => Object.values(row).join('|')).join('\n'); }
  finally { db.close(); }
}
const sqliteServer = (file, env = {}) => startServer({ env: { VITA_STORAGE: 'sqlite', VITA_DATABASE: file, ...env } });
const history = file => sql(file, 'SELECT version, source FROM vita_schema_migrations ORDER BY version');

test('a new file receives every migration once', async () => {
  await withDatabase(async file => {
    const server = await sqliteServer(file);
    try {
      assert.equal((await server.status()).storage, 'sqlite');
      assert.equal(history(file), '1|native\n2|native\n3|native\n4|native');
      assert.equal(sql(file, 'SELECT description FROM vita_schema_migrations ORDER BY version'),
        'sessions\nsession end reason\ngamemode state\naccounts');
      assert.equal(sql(file, "SELECT name FROM pragma_table_info('vita_sessions')"),
        'id\nroom\ndisplay_name\nconnected_at\ndisconnected_at\nfinal_x\nfinal_y\nend_reason');
      assert.throws(() => sql(file, "INSERT INTO vita_sessions (id, room, display_name, end_reason) VALUES ('x', 'x', 'x', 'teleported')"), /CHECK/);
      assert.throws(() => sql(file, "INSERT INTO vita_gamemode_state (mode, scope, key, value) VALUES ('a', 'b', 'c', '{')"), /CHECK/);
      for (const n of [1, 2, 3, 4]) assert.match(server.log(), new RegExp(`applied migration ${n}`));
    } finally { await server.stop(); }
    const again = await sqliteServer(file);
    try { assert.doesNotMatch(again.log(), /applied migration/); }
    finally { await again.stop(); }
  });
});

test('unknown or mismatched history, or a file that is no database, prevents startup', async () => {
  const refuses = async (file, pattern) => {
    const child = spawn(process.env.VITA_SERVER, [], { env: { PATH: process.env.PATH, VITA_CONFIG: 'none', VITA_STORAGE: 'sqlite',
      VITA_DATABASE: file, VITA_JOIN_TOKEN: TOKEN, VITA_BIND: '127.0.0.1:0' }, stdio: ['ignore', 'ignore', 'pipe'] });
    let log = '';
    child.stderr.on('data', d => { log += d; });
    const code = await new Promise(resolve => child.once('exit', resolve));
    assert.notEqual(code, 0);
    assert.match(log, pattern);
  };
  for (const [poison, pattern] of [
    ["INSERT INTO vita_schema_migrations (version, description, source) VALUES (99, 'future', 'native')", /unknown to this build/],
    ["UPDATE vita_schema_migrations SET description = 'renamed' WHERE version = 2", /description mismatch/],
  ]) await withDatabase(async file => {
    await (await sqliteServer(file)).stop();
    sql(file, poison);
    await refuses(file, pattern);
  });
  await withDatabase(file => refuses(path.join(path.dirname(file), 'missing', 'vita.db'), /could not open the database/));
});

test('sessions record end_reason and orphans become server_restart', async () => {
  await withDatabase(async file => {
    await (await sqliteServer(file)).stop();
    const orphan = crypto.randomUUID();
    sql(file, 'INSERT INTO vita_sessions (id, room, display_name) VALUES (?, ?, ?)', orphan, 'one', 'Ghost');
    let server = await sqliteServer(file);
    try {
      assert.match(server.log(), /1 session\(s\) left open/);
      assert.equal(sql(file, 'SELECT end_reason, disconnected_at IS NULL FROM vita_sessions WHERE id = ?', orphan), 'server_restart|1');
      const a = await join(server, 'one', 'Álice');
      const alice = await welcome(a);
      await a.send({ type: 'input', seq: 1, movement: { x: 1, y: 0 } });
      await a.snapshotMatching(ps => ps.some(p => p.id === alice && p.simulation.position.x > 0));
      a.close();
      const b = await join(server, 'one', 'Bob');
      const bob = await welcome(b);
      await b.send({ type: 'input', seq: 0, movement: { x: 0, y: 0 } });
      await b.expectError('stale_input');
      const pending = await join(server, 'one', 'Pending');
      const pendingId = (await pending.receive()).player_id;
      pending.close();
      await server.waitStatus(s => s.players === 0);
      await sleep(300);
      const row = id => sql(file, `SELECT room, display_name, end_reason, disconnected_at IS NOT NULL,
        final_x IS NOT NULL FROM vita_sessions WHERE id = ?`, id);
      assert.equal(row(alice), 'one|Álice|quit|1|1');
      assert.ok(Number(sql(file, 'SELECT final_x FROM vita_sessions WHERE id = ?', alice)) > 0);
      assert.match(sql(file, 'SELECT connected_at FROM vita_sessions WHERE id = ?', alice), /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/);
      assert.equal(row(bob), 'one|Bob|protocol_error|1|1');
      assert.equal(row(pendingId), 'one|Pending|quit|1|1');
      // A clean stop finalizes connected sessions before exiting.
      const c = await join(server, 'one', 'Carol');
      const carol = await welcome(c);
      server.requestStop();
      await c.expectError('server_shutdown');
      assert.equal((await server.exited).code, 0);
      assert.equal(row(carol), 'one|Carol|shutdown|1|1');
    } finally { await server.stop(); }
    server = await sqliteServer(file);
    try { assert.doesNotMatch(server.log(), /left open/); }
    finally { await server.stop(); }
  });
});

test('a server killed outright leaves a usable file and an orphan', async () => {
  await withDatabase(async file => {
    const server = await sqliteServer(file);
    const a = await join(server, 'one', 'Alice');
    const alice = await welcome(a);
    server.child.kill('SIGKILL');
    await server.exited;
    const again = await sqliteServer(file);
    try {
      assert.match(again.log(), /1 session\(s\) left open/);
      assert.equal(sql(file, 'SELECT end_reason FROM vita_sessions WHERE id = ?', alice), 'server_restart');
      assert.equal(sql(file, 'PRAGMA integrity_check'), 'ok');
    } finally { await again.stop(); }
  });
});

test('a stop during the session insert finalizes the committed row', async () => {
  await withDatabase(async file => {
    const server = await sqliteServer(file);
    // Another writer holds the file, so the insert is still waiting when the stop arrives.
    const lock = new DatabaseSync(file);
    try {
      lock.exec('BEGIN IMMEDIATE');
      const pending = await join(server, 'one', 'Pending');
      await server.waitStatus(s => s.players === 1);
      await sleep(300);
      server.requestStop();
      await sleep(700);
      lock.exec('COMMIT');
      assert.equal((await server.stop()).code, 0);
      assert.equal(sql(file, "SELECT count(*), min(end_reason), min(disconnected_at IS NOT NULL) FROM vita_sessions WHERE display_name = 'Pending'"), '1|shutdown|1');
      pending.close();
    } finally { lock.close(); await server.stop(); }
  });
});

test('a player is refused, not admitted unrecorded, when the file stays locked', { timeout: 30000 }, async () => {
  await withDatabase(async file => {
    const server = await sqliteServer(file);
    const lock = new DatabaseSync(file);
    try {
      lock.exec('BEGIN IMMEDIATE');
      const peer = await join(server, 'one', 'Alice');
      await peer.expectError('storage_unavailable', 9000);
      lock.exec('ROLLBACK');
      const later = await join(server, 'one', 'Bob');
      await welcome(later);
      later.close();
    } finally { lock.close(); await server.stop(); }
  });
});

const fixture = stage('fixtures', 'async-fixture', 'CSharpAsyncFixture.dll');
test('C# GetAsync/PutAsync commit through the server and survive a restart', { skip: existsSync(fixture) ? false : 'C# fixture unavailable', timeout: 60000 }, async () => {
  await withDatabase(async file => {
    const env = { VITA_GAMEMODE: 'csharp', VITA_CSHARP_ASSEMBLY: fixture };
    const state = () => sql(file, 'SELECT mode, scope, key, value, revision FROM vita_gamemode_state ORDER BY mode, scope, key');
    const first = await sqliteServer(file, env);
    try {
      for (let revision = 1; revision <= 2; ++revision) {
        const peer = await join(first, 'storage', 'Alice');
        assert.equal((await peer.receive(8000)).type, 'welcome');
        assert.equal(state(), `csharp|room:storage|counter|${revision}|${revision}`);
        peer.close();
        await first.waitStatus(s => s.players === 0, 8000);
      }
      const failed = await join(first, 'storage', 'FailsAfterPut');
      await failed.expectError('gamemode_unavailable', 8000);
      assert.equal(state(), 'csharp|room:storage|counter|3|3');
    } finally { await first.stop(); }
    const restarted = await sqliteServer(file, env);
    try {
      const peer = await join(restarted, 'storage', 'Bob');
      assert.equal((await peer.receive(8000)).type, 'welcome');
      assert.equal(state(), 'csharp|room:storage|counter|4|4');
      peer.close();
      await restarted.waitStatus(s => s.players === 0, 8000);
    } finally { await restarted.stop(); }
  });
});

test('the first start writes a closed, local configuration with its own token', async () => {
  // The program looks beside itself, so it runs from a copy.
  await withDatabase(async file => {
    const { copyFileSync, readFileSync } = await import('node:fs');
    const folder = path.dirname(file);
    const program = path.join(folder, path.basename(process.env.VITA_SERVER));
    copyFileSync(process.env.VITA_SERVER, program);
    const env = { PATH: process.env.PATH, VITA_BIND: '127.0.0.1:0', VITA_STOP_ON_STDIN: '1' };
    const run = () => new Promise(resolve => {
      const child = spawn(program, [], { env, stdio: ['pipe', 'ignore', 'pipe'] });
      let log = '';
      child.stderr.on('data', d => { log += d; if (/listening/.test(log)) child.stdin.end(); });
      child.once('exit', code => resolve({ code, log }));
    });
    const first = await run();
    assert.equal(first.code, 0, first.log);
    const config = readFileSync(path.join(folder, 'vita-server.env'), 'utf8');
    assert.match(config, /^VITA_JOIN_TOKEN=[0-9a-f]{64}\r$/m);
    assert.match(config, /^VITA_PUBLIC=0\r$/m);
    assert.match(config, /^VITA_STORY_COMPLETE=0\r$/m);
    assert.match(config, /^VITA_BIND=127\.0\.0\.1:7788\r$/m);
    assert.doesNotMatch(first.log, /[0-9a-f]{64}/);
    assert.ok(existsSync(path.join(folder, 'vita.db')));
    assert.equal((await run()).code, 0);
    assert.equal(readFileSync(path.join(folder, 'vita-server.env'), 'utf8'), config);
  });
});

test('the configuration file reaches the server and its gamemodes, but the environment wins', { timeout: 60000,
  skip: existsSync(stage('gamemodes', 'csharp', 'PrivateLobby', 'PrivateLobby.dll')) ? false : 'C# gamemode unavailable' }, async () => {
  await withDatabase(async file => {
    const { writeFileSync } = await import('node:fs');
    const config = path.join(path.dirname(file), 'configuração.env');
    writeFileSync(config, '\ufeff# comentário\r\n\r\nVITA_SERVER_NAME=Praia ção\r\nVITA_LOBBY=do-arquivo\r\nVITA_GAMEMODE=csharp\r\nVITA_CSHARP_MODE=freeroam\r\n');
    const server = await startServer({ env: { VITA_CONFIG: config, VITA_LOBBY: 'do-ambiente' } });
    try {
      const { server: info } = await server.status();
      assert.deepEqual([info.name, info.lobby], ['Praia ção', 'do-ambiente']);
      // Only FreeRoam takes this room; the default example refuses it.
      const peer = await join(server, 'freeroam', 'João');
      assert.equal((await peer.receive(8000)).type, 'welcome');
      peer.close();
    } finally { await server.stop(); }
  });
});
