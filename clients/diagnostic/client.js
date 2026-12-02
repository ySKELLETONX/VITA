#!/usr/bin/env node
// Standalone v4/v5 diagnostic peer. Synthetic poses are not game coordinates.
'use strict';

const { performance } = require('node:perf_hooks');

function seconds(value, flag) {
  if (value === undefined) throw new Error(`missing value for ${flag}`);
  const n = Number(value);
  if (!Number.isFinite(n) || n <= 0 || n > 86400) throw new Error(`${flag}: use 0 < seconds <= 86400`);
  return n * 1000;
}

function count(value, flag) {
  if (value === undefined) throw new Error(`missing value for ${flag}`);
  const n = Number(value);
  if (!Number.isInteger(n) || n < 1 || n > 256) throw new Error(`${flag}: use 1..256`);
  return n;
}

function protocol(value) {
  const version = Number(value);
  if (version !== 4 && version !== 5) throw new Error('--protocol: use 4 or 5');
  return version;
}

function options(argv) {
  const args = [...argv];
  const result = {
    url: args.shift() || 'ws://127.0.0.1:7788/v1/ws',
    room: args.shift() || 'amigos', name: args.shift() || 'Jogador',
    duration: null, respawnAfter: null, readyAfter: 0,
    expectPeers: 0, maxPeers: null, expectLeft: 0,
    protocol: 4, fakePose: false,
  };
  const flags = {
    '--duration': ['duration', seconds], '--respawn-after': ['respawnAfter', seconds],
    '--ready-after': ['readyAfter', seconds], '--expect-peers': ['expectPeers', count],
    '--max-peers': ['maxPeers', count], '--expect-left': ['expectLeft', count],
    '--protocol': ['protocol', protocol],
  };
  while (args.length) {
    const flag = args.shift();
    if (flag === '--fake-pose') { result.fakePose = true; continue; }
    if (!Object.hasOwn(flags, flag)) throw new Error(`unknown option: ${flag}`);
    const [key, parser] = flags[flag];
    result[key] = parser(args.shift(), flag);
  }
  if (result.duration !== null && result.respawnAfter !== null && result.respawnAfter >= result.duration) {
    throw new Error('--respawn-after must be less than --duration');
  }
  if (result.fakePose && result.protocol !== 5) throw new Error('--fake-pose requires --protocol 5');
  return result;
}

function requireFields(value, fields, type) {
  if (!value || typeof value !== 'object' || Array.isArray(value) ||
      Object.keys(value).some(key => !fields.includes(key)) ||
      fields.some(key => !Object.hasOwn(value, key))) throw new Error(`invalid ${type} message`);
}

function safeInteger(value) { return Number.isSafeInteger(value) && value >= 0; }
function uuid(value) { return typeof value === 'string' && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value); }
function vec(value) {
  requireFields(value, ['x', 'y'], 'vector');
  if (!Number.isFinite(value.x) || !Number.isFinite(value.y)) throw new Error('invalid vector');
}

function enginePose(value) {
  requireFields(value, ['pose_seq', 'pose'], 'engine');
  if (!safeInteger(value.pose_seq)) throw new Error('invalid pose sequence');
  requireFields(value.pose, ['position', 'heading'], 'engine pose');
  requireFields(value.pose.position, ['x', 'y', 'z'], 'engine position');
  const { x, y, z } = value.pose.position;
  if (![x, y, z, value.pose.heading].every(Number.isFinite) ||
      Math.abs(x) > 20000 || Math.abs(y) > 20000 || Math.abs(z) > 5000 ||
      Math.abs(value.pose.heading) > 360) throw new Error('invalid engine pose');
}

class Roster {
  constructor(expectedVersion = 4) {
    this.expectedVersion = expectedVersion;
    this.localId = null; this.known = new Map(); this.lastTick = 0;
  }
  apply(message) {
    if (message.type === 'welcome') {
      const fields = ['type', 'version', 'player_id', 'room', 'tick_hz', 'respawn_point', 'ready_timeout_ms'];
      if (this.expectedVersion === 5) fields.push('engine_respawn_point', 'story');
      requireFields(message, fields, 'welcome');
      if (this.localId !== null || message.version !== this.expectedVersion || !uuid(message.player_id) ||
          typeof message.room !== 'string' || !safeInteger(message.tick_hz) ||
          !safeInteger(message.ready_timeout_ms)) throw new Error('invalid welcome');
      requireFields(message.respawn_point, ['destination', 'position', 'coordinate_space', 'engine_coordinates_verified'], 'spawn point');
      vec(message.respawn_point.position);
      if (message.respawn_point.destination !== 'airport' || message.respawn_point.coordinate_space !== 'simulation' ||
          message.respawn_point.engine_coordinates_verified !== false) throw new Error('unexpected spawn point');
      if (this.expectedVersion === 5 && !['game', 'completed'].includes(message.story)) throw new Error('invalid story mode');
      if (this.expectedVersion === 5 && message.engine_respawn_point !== null) {
        requireFields(message.engine_respawn_point, ['destination', 'coordinate_space', 'pose'], 'engine respawn point');
        if (message.engine_respawn_point.destination !== 'airport' ||
            message.engine_respawn_point.coordinate_space !== 'engine') throw new Error('unexpected engine respawn point');
        enginePose({ pose_seq: 1, pose: message.engine_respawn_point.pose });
      }
      this.localId = message.player_id;
      return [];
    }
    if (message.type === 'error') {
      requireFields(message, ['type', 'code'], 'error');
      throw new Error(`server: ${message.code}`);
    }
    if (this.localId === null) throw new Error('message before welcome');
    if (!safeInteger(message.tick) || message.tick < this.lastTick) throw new Error('stale or invalid tick');
    this.lastTick = message.tick;
    if (message.type === 'player_joined') {
      requireFields(message, ['type', 'tick', 'id', 'name'], 'player_joined');
      if (!uuid(message.id) || typeof message.name !== 'string') throw new Error('invalid player_joined');
      return [];
    }
    if (message.type === 'player_left') {
      requireFields(message, ['type', 'tick', 'id', 'reason'], 'player_left');
      if (!uuid(message.id) || !['quit', 'timeout', 'connection_lost', 'protocol_error', 'shutdown'].includes(message.reason)) throw new Error('invalid player_left');
      const known = this.known.delete(message.id);
      return known ? [{ type: 'despawn', id: message.id, reason: message.reason }] : [];
    }
    if (message.type !== 'snapshot') throw new Error(`unknown server message: ${message.type}`);
    requireFields(message, ['type', 'tick', 'players'], 'snapshot');
    if (!Array.isArray(message.players)) throw new Error('invalid snapshot');
    const next = new Map();
    for (const player of message.players) {
      const fields = ['id', 'name', 'ack_seq', 'spawn_epoch', 'respawn_seq', 'simulation'];
      if (this.expectedVersion === 5) fields.push('engine');
      requireFields(player, fields, 'player');
      requireFields(player.simulation, ['position'], 'simulation');
      vec(player.simulation.position);
      if (this.expectedVersion === 5 && player.engine !== null) enginePose(player.engine);
      if (!uuid(player.id) || typeof player.name !== 'string' || !safeInteger(player.ack_seq) ||
          !safeInteger(player.respawn_seq) || !safeInteger(player.spawn_epoch) || player.spawn_epoch < 1 ||
          next.has(player.id)) throw new Error('invalid player');
      next.set(player.id, player);
    }
    if (!next.has(this.localId)) throw new Error('local player missing from snapshot');
    const changes = [];
    for (const id of this.known.keys()) if (!next.has(id)) changes.push({ type: 'despawn', id, reason: 'omitted_from_snapshot' });
    for (const [id, player] of next) {
      const old = this.known.get(id);
      if (old && player.spawn_epoch < old.spawn_epoch) throw new Error('spawn epoch regressed');
      if (old?.engine && player.engine && player.engine.pose_seq < old.engine.pose_seq)
        throw new Error('pose sequence regressed');
      if (!old) changes.push({ type: 'spawn', player });
      else if (player.spawn_epoch > old.spawn_epoch) changes.push({ type: 'respawn', player, local: id === this.localId });
    }
    this.known = next;
    return changes;
  }
}

async function run(config) {
  const token = process.env.VITA_JOIN_TOKEN;
  if (!token) throw new Error('set VITA_JOIN_TOKEN to match the server');
  const socket = new WebSocket(config.url);
  const roster = new Roster(config.protocol);
  const start = performance.now();
  let welcomedAt = null, readySent = false, sequence = 0, respawnSeq = null;
  let poseSeq = 0, lastPoseAt = 0, localSimulation = null;
  let respawnConfirmed = false, peerRespawns = 0, maxPeers = 0, durationReached = false;
  const seenIds = new Set(), departures = {};
  const peerPoseIds = new Set(), printedPoseSeq = new Map();
  const send = value => {
    if (socket.readyState !== WebSocket.OPEN) throw new Error('socket is not open');
    socket.send(JSON.stringify(value));
  };

  await new Promise((resolve, reject) => {
    let settled = false;
    let timer;
    const fail = error => {
      if (settled) return;
      settled = true;
      clearInterval(timer);
      socket.close();
      reject(error);
    };
    socket.addEventListener('open', () => {
      try {
        send({ type: 'join', version: config.protocol, token, room: config.room, name: config.name });
        console.log(`VITA: protocol v${config.protocol} diagnostic client; simulated movement, no GTA integration. Ctrl+C to exit.`);
      } catch (error) { fail(error); }
    });
    socket.addEventListener('message', event => {
      try {
        if (typeof event.data !== 'string') throw new Error('non-text server message');
        const message = JSON.parse(event.data);
        const changes = roster.apply(message);
        if (message.type === 'welcome') {
          welcomedAt = performance.now();
          console.log(`Connected: ${message.player_id}, room ${message.room}, respawn=airport, engine_coordinates_verified=false`);
        }
        for (const change of changes) {
          if (change.type === 'spawn') seenIds.add(change.player.id);
          if (change.type === 'respawn' && !change.local) {
            peerRespawns++;
            console.log(`Peer respawn: ${change.player.name} epoch=${change.player.spawn_epoch}`);
          }
          if (change.type === 'despawn') {
            departures[change.reason] = (departures[change.reason] || 0) + 1;
            console.log(`Left: ${change.id} reason=${change.reason}`);
          }
        }
        if (message.type === 'snapshot') {
          maxPeers = Math.max(maxPeers, message.players.length);
          if (config.maxPeers !== null && message.players.length > config.maxPeers) throw new Error('room isolation violated');
          const local = message.players.find(player => player.id === roster.localId);
          localSimulation = local.simulation.position;
          if (config.protocol === 5) for (const player of message.players) {
            if (player.id === roster.localId || player.engine === null) continue;
            const previous = printedPoseSeq.get(player.id);
            if (previous === player.engine.pose_seq) continue;
            printedPoseSeq.set(player.id, player.engine.pose_seq);
            peerPoseIds.add(player.id);
            console.log(`Peer engine pose: ${player.name} seq=${player.engine.pose_seq} ` +
              JSON.stringify(player.engine.pose));
          }
          if (!respawnConfirmed && respawnSeq !== null && local.respawn_seq === respawnSeq) {
            if (local.simulation.position.x !== 0 || local.simulation.position.y !== 0 || local.spawn_epoch < 2) {
              throw new Error('respawn did not return to simulation origin');
            }
            respawnConfirmed = true;
            console.log(`Server confirmed simulation respawn: airport seq=${respawnSeq}`);
          }
        }
      } catch (error) { fail(error); }
    });
    socket.addEventListener('error', event => {
      // Node may emit an error while a locally initiated close is in flight.
      if (!durationReached) fail(new Error(`WebSocket error: ${event.message || event.error?.message || 'unknown'}`));
    });
    socket.addEventListener('close', () => {
      if (settled) return;
      settled = true;
      clearInterval(timer);
      try {
        if (config.duration !== null && !durationReached) throw new Error('connection ended before duration');
        if (roster.localId === null) throw new Error('welcome not received');
        if (maxPeers < config.expectPeers) throw new Error(`observed ${maxPeers} peers; expected ${config.expectPeers}`);
        if (config.respawnAfter !== null && !respawnConfirmed) throw new Error('respawn not confirmed');
        if (Object.values(departures).reduce((a, b) => a + b, 0) < config.expectLeft) throw new Error('expected departures not observed');
        console.log(JSON.stringify({ diagnostic_only: true, game_adapter: 'not_implemented',
          protocol: config.protocol, fake_pose: config.fakePose, peer_poses_observed: peerPoseIds.size,
          engine_respawn_verified: false, engine_observed_ready: false, ready_sent: readySent,
          player_id: roster.localId, max_peers: maxPeers, distinct_player_ids: seenIds.size,
          respawn_confirmed: respawnConfirmed, peer_respawns_observed: peerRespawns,
          departures, duration_reached: durationReached }));
        resolve();
      } catch (error) { reject(error); }
    });
    timer = setInterval(() => {
      try {
        const elapsed = performance.now() - start;
        if (config.duration !== null && elapsed >= config.duration) {
          durationReached = true;
          socket.close();
          return;
        }
        if (socket.readyState !== WebSocket.OPEN) {
          if (elapsed >= 5000) throw new Error('connection deadline exceeded');
          return;
        }
        if (welcomedAt === null) {
          if (elapsed >= 5000) throw new Error('welcome deadline exceeded');
          return;
        }
        if (!readySent) {
          if (performance.now() - welcomedAt >= config.readyAfter) {
            send({ type: 'ready' });
            readySent = true;
            console.log('Ready sent (diagnostic only, no engine preparation)');
          }
          return;
        }
        if (config.fakePose && localSimulation && elapsed - lastPoseAt >= 100) {
          lastPoseAt = elapsed;
          poseSeq++;
          const heading = ((elapsed / 1000) * 45) % 360;
          send({ type: 'pose', seq: poseSeq,
            position: { x: localSimulation.x, y: localSimulation.y, z: 0 }, heading });
        }
        if (respawnSeq !== null && !respawnConfirmed) return;
        if (!Number.isSafeInteger(sequence + 1)) throw new Error('sequence limit reached');
        sequence++;
        if (respawnSeq === null && config.respawnAfter !== null && elapsed >= config.respawnAfter) {
          send({ type: 'respawn', seq: sequence, destination: 'airport' });
          respawnSeq = sequence;
        } else {
          const t = elapsed / 1000;
          send({ type: 'input', seq: sequence, movement: { x: Math.cos(t), y: Math.sin(t) } });
        }
      } catch (error) { fail(error); }
    }, 50);
    process.once('SIGINT', () => socket.close());
  });
}

if (require.main === module) run(options(process.argv.slice(2))).catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});

module.exports = { options, Roster, run };
