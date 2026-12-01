// TLS in front of a VITA server: wss:// and https:// outside, plain to the server on this PC.
// No dependencies. The certificate is read again when its file changes (renewals need no restart).
//
//   VITA_TLS_CERT, VITA_TLS_KEY   PEM files (full chain, private key)
//   VITA_TLS_BIND                 address:port (0.0.0.0:7443)
//   VITA_TLS_TO                   address:port of the server (127.0.0.1:7788)
//
// The server must run with VITA_TRUST_PROXY=1 to see the players' addresses, and bound to
// 127.0.0.1, so that nobody reaches it around this proxy.
import { readFileSync, watchFile, unwatchFile } from 'node:fs';
import https from 'node:https';
import http from 'node:http';
import net from 'node:net';
import { createSecureContext } from 'node:tls';
import { pathToFileURL } from 'node:url';

const MAX_BODY = 65536;
// Hop-by-hop headers, and whatever address a client claims for itself.
const DROPPED = new Set(['connection', 'keep-alive', 'proxy-connection', 'transfer-encoding', 'upgrade', 'x-forwarded-for', 'forwarded', 'x-real-ip']);

const endpoint = text => {
  const at = text.lastIndexOf(':');
  const port = Number(text.slice(at + 1));
  if (at < 1 || !Number.isInteger(port) || port < 0 || port > 65535) throw new Error(`invalid address: ${text}`);
  return { host: text.slice(0, at).replace(/^\[|\]$/g, ''), port };
};
const clean = (headers, ip) => {
  const out = {};
  for (const [k, v] of Object.entries(headers)) if (!DROPPED.has(k)) out[k] = v;
  out['x-forwarded-for'] = ip.replace(/^::ffff:/, '');
  return out;
};

export function createProxy({ cert, key, to, log = console.error }) {
  const target = endpoint(to);
  const load = () => ({ cert: readFileSync(cert), key: readFileSync(key) });
  const server = https.createServer({ ...load(), minVersion: 'TLSv1.2', headersTimeout: 5000, requestTimeout: 10000 }, (req, res) => {
    // Administration and metrics stay on the server's own PC.
    if (/^\/v1\/(admin|metrics)/.test(req.url)) { res.writeHead(404).end(); req.resume(); return; }
    let size = 0;
    const up = http.request({ ...target, method: req.method, path: req.url, headers: clean(req.headers, req.socket.remoteAddress ?? ''), timeout: 10000 }, answer => {
      res.writeHead(answer.statusCode, clean(answer.headers, ''));
      answer.pipe(res);
    });
    up.on('timeout', () => up.destroy());
    up.on('error', () => { if (!res.headersSent) res.writeHead(502); res.end(); });
    req.on('data', d => { if ((size += d.length) > MAX_BODY) { req.destroy(); up.destroy(); } });
    req.pipe(up);
  });
  server.on('upgrade', (req, socket, head) => {
    socket.on('error', () => socket.destroy());
    if (req.url !== '/v1/ws' || String(req.headers.upgrade).toLowerCase() !== 'websocket') { socket.end('HTTP/1.1 404 Not Found\r\n\r\n'); return; }
    const up = net.connect(target, () => {
      const headers = { ...clean(req.headers, socket.remoteAddress ?? ''), connection: 'Upgrade', upgrade: 'websocket' };
      up.write(`GET /v1/ws HTTP/1.1\r\n${Object.entries(headers).map(([k, v]) => `${k}: ${v}`).join('\r\n')}\r\n\r\n`);
      if (head.length) up.write(head);
      up.setNoDelay(true); socket.setNoDelay(true);
      up.pipe(socket); socket.pipe(up);
    });
    up.on('error', () => socket.destroy());
    up.on('close', () => socket.destroy());
    socket.on('close', () => up.destroy());
  });
  server.on('tlsClientError', () => {});
  const reload = () => {
    try { const pair = load(); createSecureContext(pair); server.setSecureContext({ ...pair, minVersion: 'TLSv1.2' }); log('certificate reloaded'); }
    catch (e) { log(`certificate not reloaded, the old one stays: ${e.message}`); }
  };
  for (const file of [cert, key]) watchFile(file, { interval: 5000 }, reload);
  server.on('close', () => { for (const file of [cert, key]) unwatchFile(file, reload); });
  server.reload = reload;
  return server;
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href || process.env.VITA_TLS_MAIN) {
  const { VITA_TLS_CERT: cert, VITA_TLS_KEY: key, VITA_TLS_TO: to = '127.0.0.1:7788', VITA_TLS_BIND: bind = '0.0.0.0:7443' } = process.env;
  if (!cert || !key) { console.error('VITA_TLS_CERT and VITA_TLS_KEY are required'); process.exit(1); }
  const at = endpoint(bind);
  createProxy({ cert, key, to }).listen(at.port, at.host, () => console.error(`VITA TLS on ${bind} -> ${to}`));
}
