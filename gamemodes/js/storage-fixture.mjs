// Bridge integration fixture: workers are new processes, so only host storage
// can retain this counter between callbacks.
export async function onEvent(event, context) {
  if (event.type === 'pre_join') {
    const current = await context.storage.get('counter');
    const next = await context.storage.put('counter', (current?.value ?? 0) + 1, current?.revision ?? 0);
    return {reject_code: next === null ? 'conflict' : ''};
  }
  if (event.type === 'player_joined') {
    const stale = await context.storage.put('counter', 99, 0);
    return {logs: [stale === null ? 'conflict' : 'unexpected_write']};
  }
  const current = await context.storage.get('counter');
  return {logs: [`counter:${current?.value}`]};
}
