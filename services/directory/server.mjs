// VITA directory: the list of open servers that the launcher shows. No dependencies.
//
//   POST /v1/announce {"port":7788}   a server says it is up (native/server/announcer.hpp)
//   GET  /v1/servers                  the list for the launcher
//   GET  /healthz
//
// Nothing a server claims is listed: on each announcement the directory calls
// http://<caller's IP>:<port>/v1/status itself and keeps what that answers. An
// entry goes away 90 s after its last good announcement.
//
// Environment:
//   VITA_DIRECTORY_BIND     address:port (127.0.0.1:7799)
//   VITA_DIRECTORY_TRUST_ADDRESS=1  list the "address" a caller sends instead of its IP.
//                           Only for a private directory (LAN): the caller is
//                           still checked at its own IP.
//   VITA_DIRECTORY_PROXY=1  the caller's IP is the last X-Forwarded-For entry. Only
//                           behind a proxy that sets it.
import http from 'node:http';
import net from 'node:net';
import { pathToFileURL } from 'node:url';

const MAX_BODY = 1024, MAX_STATUS = 16384, MAX_SERVERS = 1000, MAX_PER_IP = 8, MAX_CHECKS = 32;

const text = (value, max) => typeof value === 'string'
  ? [...value.replace(/[\u0000-\u001f\u007f-\u009f‎‏‪-‮⁦-⁩]/g, '')].slice(0, max).join('') : '';
const count = (value, max) => Number.isInteger(value) && value >= 0 && value <= max ? value : 0;

export function validHost(value) {
  if (typeof value !== 'string' || value.length > 253) return false;
  return net.isIP(value) !== 0 ||
    /^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$/i.test(value);
}

/** What the list keeps of a /v1/status answer; null when it is not a VITA server. */
export function describe(status) {
  if (status?.project !== 'VITA' || !Array.isArray(status.protocols)) return null;
  const server = status.server ?? {};
  return {
    name: text(server.name, 48) || 'VITA',
    description: text(server.description, 160),
    open: server.open === true,
    lobby: /^[A-Za-z0-9_-]{1,32}$/.test(server.lobby ?? '') ? server.lobby : 'amigos',
    players: count(server.lobby_players ?? status.players, 4096),
    max_players: count(server.max_players, 4096),
    protocols: status.protocols.filter(n => Number.isInteger(n)).slice(0, 16),
    entry_point: status.game?.airport_engine_point_configured === true,
  };
}

async function fetchStatus(host, port, timeoutMs) {
  const response = await fetch(`http://${net.isIPv6(host) ? `[${host}]` : host}:${port}/v1/status`,
    { redirect: 'error', signal: AbortSignal.timeout(timeoutMs) });
  if (!response.ok || !response.body) throw new Error(`status ${response.status}`);
  const chunks = [];
  let size = 0;
  for await (const chunk of response.body) {
    size += chunk.length;
    if (size > MAX_STATUS) throw new Error('status too large');
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString('utf8'));
}

export function createDirectory({ trustAddress = false, proxy = false, ttlMs = 90_000, perMinute = 30,
  timeoutMs = 4000, now = Date.now, check = fetchStatus } = {}) {
  const servers = new Map();   // "ip port" -> { ip, seen, entry }
  const calls = new Map();     // ip -> { at, n }
  const checking = new Set();

  const prune = () => {
    for (const [key, s] of servers) if (now() - s.seen > ttlMs) servers.delete(key);
    for (const [ip, c] of calls) if (now() - c.at > 60_000) calls.delete(ip);
  };
  const reply = (res, code, body) => {
    const data = JSON.stringify(body);
    res.writeHead(code, { 'content-type': 'application/json', 'content-length': Buffer.byteLength(data), 'cache-control': 'no-store' });
    res.end(data);
  };
  const callerIp = req => {
    const raw = proxy ? String(req.headers['x-forwarded-for'] ?? '').split(',').pop().trim() : req.socket.remoteAddress ?? '';
    const ip = raw.replace(/^::ffff:/, '');
    return net.isIP(ip) ? ip : null;
  };
  const readBody = async req => {
    const chunks = [];
    let size = 0;
    for await (const chunk of req) {
      size += chunk.length;
      if (size > MAX_BODY) return null;
      chunks.push(chunk);
    }
    try { return JSON.parse(Buffer.concat(chunks).toString('utf8')); } catch { return null; }
  };

  async function announce(req, res) {
    prune();
    const ip = callerIp(req);
    if (!ip) return reply(res, 400, { error: 'unknown_caller' });
    const c = calls.get(ip) ?? { at: now(), n: 0 };
    calls.set(ip, c);
    if (++c.n > perMinute) return reply(res, 429, { error: 'rate_limited' });
    const body = await readBody(req);
    const port = body?.port;
    if (!Number.isInteger(port) || port < 1 || port > 65535) return reply(res, 400, { error: 'invalid_announcement' });
    let address = ip;
    if (trustAddress && body.address !== undefined) {
      if (!validHost(body.address)) return reply(res, 400, { error: 'invalid_address' });
      address = body.address;
    }
    const key = `${ip} ${port}`;
    const known = servers.has(key);
    if (!known && (servers.size >= MAX_SERVERS || [...servers.values()].filter(s => s.ip === ip).length >= MAX_PER_IP))
      return reply(res, 503, { error: 'directory_full' });
    if (checking.has(key) || checking.size >= MAX_CHECKS) return reply(res, 429, { error: 'busy' });
    checking.add(key);
    try {
      const found = describe(await check(ip, port, timeoutMs));
      if (!found) return reply(res, 422, { error: 'not_a_vita_server' });
      const host = net.isIPv6(address) ? `[${address}]` : address;
      servers.set(key, { ip, seen: now(), entry: { url: `ws://${host}:${port}/v1/ws`, ...found } });
      return reply(res, 200, { listed: true, ttl_ms: ttlMs });
    } catch {
      return reply(res, 422, { error: 'unreachable' });
    } finally {
      checking.delete(key);
    }
  }

  return http.createServer({ requestTimeout: 10_000, headersTimeout: 5_000 }, (req, res) => {
    const path = (req.url ?? '').split('?')[0];
    if (req.method === 'GET' && path === '/healthz') return reply(res, 200, { ok: true });
    if (req.method === 'GET' && path === '/v1/servers') {
      prune();
      const list = [...servers.values()].map(s => s.entry)
        .sort((a, b) => b.players - a.players || a.name.localeCompare(b.name) || a.url.localeCompare(b.url));
      return reply(res, 200, { project: 'VITA', servers: list });
    }
    if (req.method === 'POST' && path === '/v1/announce')
      return void announce(req, res).catch(() => { if (!res.headersSent) reply(res, 500, { error: 'internal' }); });
    return reply(res, 404, { error: 'not_found' });
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const bind = process.env.VITA_DIRECTORY_BIND ?? '127.0.0.1:7799';
  const at = bind.lastIndexOf(':');
  const port = Number(bind.slice(at + 1));
  if (at < 1 || !Number.isInteger(port) || port < 1 || port > 65535) {
    console.error('VITA_DIRECTORY_BIND must be address:port');
    process.exit(1);
  }
  const server = createDirectory({
    trustAddress: process.env.VITA_DIRECTORY_TRUST_ADDRESS === '1',
    proxy: process.env.VITA_DIRECTORY_PROXY === '1',
  });
  server.listen(port, bind.slice(0, at).replace(/^\[|\]$/g, ''), () => console.error(`VITA directory listening on ${bind}`));
  for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => { server.close(() => process.exit(0)); server.closeAllConnections(); });
}
