// API: onEvent(event) -> {reject_code?: string, logs?: string[], messages?: {player_id,text}[]}.
// The server validates recipients and sends only to protocol v6 clients.
export function onEvent(event) {
  if (event.type === 'pre_join') {
    if (event.room !== 'arena') return {reject_code: 'room_closed'};
    if (event.room_count >= Math.min(event.room_capacity, 8)) return {reject_code: 'room_full'};
  }
  if (event.type === 'player_joined') return {logs: [`${event.player_name} joined ${event.room}`],
    messages: [{player_id: event.player_id, text: `Welcome to ${event.room}, ${event.player_name}!`}]};
  if (event.type === 'player_left') return {logs: [`${event.player_name} left ${event.room}: ${event.leave_reason}`]};
  if (event.type === 'respawn') return {logs: [`${event.player_name} respawned: epoch ${event.spawn_epoch}, seq ${event.respawn_seq}`],
    messages: [{player_id: event.player_id, text: 'Respawned at the airport.'}]};
  return {};
}
