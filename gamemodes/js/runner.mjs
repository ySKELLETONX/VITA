import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const MAX_INPUT = 4096;
const MAX_OUTPUT = 4096;
const safeCode = /^[a-z][a-z0-9_]{0,31}$/;
const roomPattern = /^[A-Za-z0-9_-]{1,32}$/;
const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

async function* protocolLines() {
  let pending = Buffer.alloc(0);
  for await (const chunk of process.stdin) {
    pending = Buffer.concat([pending, chunk]);
    if (pending.length > 20000) fail('input frame too large');
    let newline;
    while ((newline = pending.indexOf(10)) >= 0) {
      let bytes = pending.subarray(0, newline);
      if (bytes.length && bytes[bytes.length - 1] === 13) bytes = bytes.subarray(0, -1);
      const line = bytes.toString('utf8');
      if (!Buffer.from(line).equals(bytes) || line.includes('\r')) fail('invalid input encoding');
      yield line;
      pending = pending.subarray(newline + 1);
    }
  }
  if (pending.length) fail('unterminated input frame');
}

function fail(message) { throw new Error(message); }
function validEvent(input) {
  if (!input || ![1, 2].includes(input.bridge_version) || !input.event || typeof input.event !== 'object') fail('invalid envelope');
  const e = input.event;
  if (!['pre_join', 'player_joined', 'player_left', 'respawn'].includes(e.type) ||
      typeof e.room !== 'string' || !roomPattern.test(e.room) ||
      typeof e.player_name !== 'string' || !e.player_name.trim() ||
      [...e.player_name].length > 24 || /[\x00-\x1f\x7f]/.test(e.player_name) ||
      !Number.isInteger(e.room_count) || e.room_count < 0 || e.room_count > 256 ||
      !Number.isInteger(e.room_capacity) || e.room_capacity < 1 || e.room_capacity > 256 ||
      (e.type !== 'pre_join' && (typeof e.player_id !== 'string' || !uuidPattern.test(e.player_id))) ||
      (e.type === 'player_left' && !['quit','timeout','connection_lost','protocol_error','shutdown'].includes(e.leave_reason)) ||
      !Number.isSafeInteger(e.tick) || e.tick < 0 ||
      !Number.isSafeInteger(e.respawn_seq) || e.respawn_seq < 0 ||
      !Number.isInteger(e.spawn_epoch) || e.spawn_epoch < 0 || e.spawn_epoch > 0xffffffff ||
      (e.type === 'respawn' && (e.respawn_seq === 0 || e.spawn_epoch < 2))) fail('invalid event');
  return Object.freeze({...e});
}
function validResult(value, type, version) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) fail('invalid result');
  const keys = Object.keys(value);
  if (keys.some(k => !['reject_code', 'logs', 'messages'].includes(k))) fail('unknown result field');
  const reject = value.reject_code ?? '';
  if (typeof reject !== 'string' || (reject && (type !== 'pre_join' || !safeCode.test(reject)))) fail('invalid reject_code');
  const logs = value.logs ?? [];
  if (!Array.isArray(logs) || logs.length > 8 || logs.some(s => typeof s !== 'string' || Buffer.byteLength(s) > 256 || /[\r\n\x00]/.test(s))) fail('invalid logs');
  const messages = value.messages ?? [];
  if (!Array.isArray(messages) || messages.length > 8 || (type === 'pre_join' && messages.length) ||
      messages.some(m => !m || typeof m !== 'object' || Array.isArray(m) ||
        Object.keys(m).length !== 2 || !Object.hasOwn(m, 'player_id') || !Object.hasOwn(m, 'text') ||
        typeof m.player_id !== 'string' || !uuidPattern.test(m.player_id) ||
        typeof m.text !== 'string' || !m.text || Buffer.byteLength(m.text) > 256 ||
        /[\x00-\x1f\x7f-\x9f]/u.test(m.text) || Buffer.from(m.text, 'utf8').toString('utf8') !== m.text)) fail('invalid messages');
  const output = {bridge_version: version, decision: reject ? 'reject' : 'allow', reject_code: reject, logs, messages};
  const line = JSON.stringify(output);
  if (Buffer.byteLength(line) > MAX_OUTPUT - 1) fail('output too large');
  return line;
}

try {
  const lines = protocolLines();
  const first = await lines.next();
  if (first.done || Buffer.byteLength(first.value) + 1 > MAX_INPUT) fail('invalid input line');
  const input = JSON.parse(first.value);
  const version = input.bridge_version;
  if (![1, 2].includes(version)) fail('bridge version mismatch');
  if (version === 1 && !(await lines.next()).done) fail('expected one JSON line');
  const admission = typeof input.event === 'string' && input.event === 'pre_join';
  const event = admission ? validEvent({bridge_version: input.bridge_version, event: {
    type: 'pre_join', room: input.room, player_id: '', player_name: input.name,
    room_count: input.visible_players, room_capacity: 32, leave_reason: '',
    tick: 0, respawn_seq: 0, spawn_epoch: 0
  }}) : validEvent(input);
  if (process.argv.length !== 3) fail('expected gamemode path');
  // Gamemodes are deployment-trusted code. Redirect accidental output away from the protocol.
  console.log = (...args) => console.error(...args);
  const storage = Object.freeze({
    async get(key) { return storageCall('storage_get', key); },
    async put(key, value, expectedRevision) { return storageCall('storage_put', key, value, expectedRevision); }
  });
  async function storageCall(kind, key, value, expectedRevision) {
    if (version !== 2) fail('storage requires bridge version 2');
    if (typeof key !== 'string' || !/^[A-Za-z0-9_.:-]{1,64}$/.test(key)) fail('invalid storage key');
    const request = {bridge_version: 2, kind, key};
    if (kind === 'storage_put') {
      if (!Number.isSafeInteger(expectedRevision) || expectedRevision < 0 ||
          expectedRevision >= Number.MAX_SAFE_INTEGER) fail('invalid storage revision');
      request.expected_revision = expectedRevision;
      request.value = value;
    }
    const line = JSON.stringify(request);
    if (!line || Buffer.byteLength(line) + 1 > 20000) fail('storage request too large');
    process.stdout.write(line + '\n');
    const next = await lines.next();
    if (next.done || Buffer.byteLength(next.value) + 1 > 20000) fail('missing storage response');
    const response = JSON.parse(next.value);
    if (response.bridge_version !== 2 || response.kind === 'storage_error') fail('storage operation failed');
    if (response.kind !== 'storage_result' || typeof response.found !== 'boolean' ||
        !Number.isSafeInteger(response.revision) || response.revision < 0 || !Object.hasOwn(response, 'value'))
      fail('invalid storage response');
    return kind === 'storage_get' ? (response.found ? {value: response.value, revision: response.revision} : null)
      : (response.found ? response.revision : null);
  }
  const mode = await import(pathToFileURL(resolve(process.argv[2])).href);
  if (typeof mode.onEvent !== 'function') fail('gamemode must export onEvent');
  const result = await mode.onEvent(event, Object.freeze({storage}));
  if (admission) {
    const parsed = JSON.parse(validResult(result, event.type, version));
    process.stdout.write(JSON.stringify({bridge_version: version, allow: parsed.decision === 'allow', reason: parsed.reject_code}) + '\n');
  } else process.stdout.write(validResult(result, event.type, version) + '\n');
  process.stdin.destroy();
} catch (error) {
  process.stdin.destroy();
  console.error(`gamemode bridge: ${error.message}`);
  process.exitCode = 1;
}
