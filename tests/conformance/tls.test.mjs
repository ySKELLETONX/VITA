// TLS front (services/tls) with a throw-away certificate. Needs openssl to make it.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import https from 'node:https';
import path from 'node:path';
import tls from 'node:tls';
import { startServer, sleep, TOKEN } from './harness.mjs';
import { createProxy } from '../../services/tls/proxy.mjs';

const openssl = ['openssl', 'C:/Program Files/Git/usr/bin/openssl.exe'].find(p => {
  try { execFileSync(p, ['version'], { stdio: 'ignore' }); return true; } catch { return false; }
});
function certificate(name) {
  const dir = mkdtempSync(path.join(tmpdir(), 'vita-tls-'));
  const cert = path.join(dir, 'cert.pem'), key = path.join(dir, 'key.pem');
  execFileSync(openssl, ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', key, '-out', cert, '-days', '2',
    '-subj', `/CN=${name}`, '-addext', 'subjectAltName=DNS:localhost,IP:127.0.0.1'], { stdio: 'ignore', env: { ...process.env, MSYS_NO_PATHCONV: '1' } });
  assert.ok(existsSync(cert));
  return { cert, key };
}
const get = (port, url, ca, headers = {}) => new Promise((resolve, reject) => https.get({ host: '127.0.0.1', port, path: url, ca, headers, agent: false }, res => {
  let text = '';
  res.on('data', d => { text += d; });
  res.on('end', () => resolve({ status: res.statusCode, text }));
}).on('error', reject));

test('players reach the server through TLS, with their own address', { skip: openssl ? false : 'openssl not found' }, async () => {
  const ADMIN = 'admin-token-for-tests-24-characters';
  const server = await startServer({ env: { VITA_TRUST_PROXY: '1', VITA_ADMIN_TOKEN: ADMIN } });
  const pair = certificate('um');
  const ca = readFileSync(pair.cert);
  const logs = [];
  const proxy = createProxy({ ...pair, to: `127.0.0.1:${server.port}`, log: l => logs.push(l) });
  await new Promise(r => proxy.listen(0, '127.0.0.1', r));
  const { port } = proxy.address();
  try {
    assert.equal(JSON.parse((await get(port, '/v1/status', ca)).text).project, 'VITA');
    await assert.rejects(get(port, '/v1/status', undefined), /self.signed|unable to verify|DEPTH/i); // the certificate is really checked
    for (const url of ['/v1/admin/players', '/v1/metrics']) assert.equal((await get(port, url, ca, { authorization: `Bearer ${ADMIN}` })).status, 404);
    // A raw websocket through TLS: the whole join, not only the upgrade.
    const s = tls.connect({ host: '127.0.0.1', port, ca, servername: 'localhost' });
    await new Promise((r, j) => { s.once('secureConnect', r); s.once('error', j); });
    s.write('GET /v1/ws HTTP/1.1\r\nHost: localhost\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nX-Forwarded-For: 6.6.6.6\r\n' +
      'Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n');
    let got = Buffer.alloc(0);
    s.on('data', d => { got = Buffer.concat([got, d]); });
    const until = async what => { for (let i = 0; i < 100 && !got.includes(what); i++) await sleep(20); assert.ok(got.includes(what), got.toString()); };
    await until('101 Switching');
    const text = JSON.stringify({ type: 'join', version: 8, token: TOKEN, room: 'amigos', name: 'Tls' });
    s.write(Buffer.concat([Buffer.from([0x81, 0x80 | text.length, 0, 0, 0, 0]), Buffer.from(text)]));
    await until('"welcome"');
    const players = await (await fetch(`http://127.0.0.1:${server.port}/v1/admin/players`, { headers: { authorization: `Bearer ${ADMIN}` } })).json();
    assert.deepEqual(players.map(p => [p.name, p.ip]), [['Tls', '127.0.0.1']]); // not the address the client claimed
    s.destroy();
    // A renewed certificate is served without a restart; a broken one keeps the old.
    const other = certificate('dois');
    const { copyFileSync, writeFileSync } = await import('node:fs');
    copyFileSync(other.cert, pair.cert); copyFileSync(other.key, pair.key);
    proxy.reload();
    const subject = () => new Promise(r => { const c = tls.connect({ host: '127.0.0.1', port, rejectUnauthorized: false }, () => { r(c.getPeerCertificate().subject.CN); c.destroy(); }); });
    assert.equal(await subject(), 'dois');
    writeFileSync(pair.cert, 'quebrado');
    proxy.reload();
    assert.equal(await subject(), 'dois');
    assert.match(logs.at(-1), /not reloaded/);
  } finally {
    proxy.closeAllConnections?.();
    proxy.close();
    await server.stop();
  }
});
