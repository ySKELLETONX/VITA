# Interface de gamemodes VITA (bridge v1 e v2)

Este documento descreve os workers JS/C# executados por callback. O modo `csharp-host` usa um processo persistente e tem contrato próprio em [docs/csharp-host-api.md](../../docs/csharp-host-api.md). Os clientes de jogo usam WebSocket v4–v7, separado desta bridge interna.

Gamemodes are JavaScript (Node.js) or C# (.NET 8) code run by the C++ server as
child processes. This interface is internal and separate from the WebSocket
protocol v4 that clients speak. No GTA engine coordinates or natives are implied.

## Enabling a gamemode

The server reads `VITA_GAMEMODE`:

| Value | Worker argv (fixed, from server configuration) |
| --- | --- |
| `none` (default) | gamemodes disabled |
| `js` | `node gamemodes/js/runner.mjs gamemodes/js/arena.mjs` |
| `csharp` | `dotnet gamemodes/csharp/Runner/Runner.dll gamemodes/csharp/PrivateLobby/PrivateLobby.dll` |
| `csharp-host` | Host C# persistente; veja [API própria](../../docs/csharp-host-api.md) |

Paths are beside the server program, where `scripts/Build-VitaServer.ps1` publishes
them; `node` and `dotnet` come from `PATH` (or `VITA_NODE`/`VITA_DOTNET`). argv never comes
from a client message. Server administrators can set `VITA_CSHARP_ASSEMBLY` to
an alternate trusted assembly path; the default remains `PrivateLobby.dll`.

## Worker protocol

`Bridge` starts a fresh worker per call and writes one UTF-8 JSON event line.
Version 1 closes stdin immediately and expects one final response line; existing
workers and `IGamemode` assemblies remain supported. The bundled server uses
version 2, keeping stdin open for storage replies until the worker exits. Both
runners accept both versions. The event and final response are limited to 4096
bytes; storage frames are limited to 20000 bytes, with at most 16 calls per
callback. The default deadline covers the whole process and is 2000 ms. A
framing, schema, exit, or timeout problem fails admission closed.

Admission, before the player is reserved:

```json
{"bridge_version":1,"event":"pre_join","room":"arena","name":"Alice","visible_players":2}
{"bridge_version":1,"allow":false,"reason":"room_full"}
```

`visible_players` counts ready players in the room. A denial becomes the client
error `join_denied`; a bridge failure becomes `gamemode_unavailable`. The
gamemode's `reason` is logged, not sent to the client. The server still applies
its own authentication, capacity, persistence, rate and protocol checks; a
successful decision is advisory because joins may race.

Committed world events (`player_joined`, `player_left`, `respawn`):

```json
{"bridge_version":1,"event":{"type":"respawn","room":"arena","player_id":"…","player_name":"Alice","room_count":0,"room_capacity":32,"leave_reason":"","tick":9,"respawn_seq":3,"spawn_epoch":2}}
{"bridge_version":1,"decision":"allow","reject_code":"","logs":["Alice respawned: epoch 2, seq 3"]}
```

Events are notifications: the world state is already committed and cannot be
rejected or rolled back. The server dispatches them on a dedicated two-thread
pool with at most two in flight; excess notifications are dropped and the loss
is logged. `room_count`/`room_capacity` are meaningful only for `pre_join`.

## Room storage (bridge version 2)

`GamemodeContext.Storage.GetAsync<T>(key)` in C# returns `StoredValue<T>?` with
`Value` and `Revision`; `PutAsync(key, value, expectedRevision)` returns a new
revision or `null` on conflict. In JavaScript, `onEvent(event, context)` can
use `await context.storage.get(key)` and `await context.storage.put(key, value,
expectedRevision)` with the same semantics. Revision 0 creates only. A writer
must reread and retry after a conflict. Keys are 1–64 characters from
`A-Za-z0-9_.:-`; JSON values are capped at 16 KiB by `Storage`.
Each successful `put` commits immediately when the host replies. A later
callback failure, denial, or worker timeout does not roll that write back.

Workers send `storage_get` or `storage_put` frames and receive a
`storage_result` frame before the final callback response. The host supplies
the gamemode namespace (`js` or `csharp`) and scope (`room:<event room>`); the
worker frame cannot choose either. No client credentials are sent in bridge
frames. SQLite mode persists values across server
restarts; memory mode is transient. A failed storage operation returns
`storage_error` and fails the callback if the runner does not handle it.

## Writing a gamemode

- JavaScript: an ES module exporting `onEvent(event)` that returns
  `{reject_code?: string, logs?: string[]}`. See `gamemodes/js/arena.mjs`.
- C#: an assembly with one public class implementing `Vita.Scripting.IGamemode`
  (`ModeResult OnEvent(Event e)`), referencing `gamemodes/csharp/Runner`. See
  `gamemodes/csharp/PrivateLobby`.

`reject_code` must match `[a-z][a-z0-9_]{0,31}` and is valid only for
`pre_join`. Up to eight log strings of at most 256 UTF-8 bytes each. The runners
validate events and results and redirect accidental `console.log` output to
stderr. There is no API for positions, destinations, `ready`, input or respawn:
the airport spawn remains server-owned. Gamemodes are deployment-trusted code,
not a sandbox; OS-level isolation and quotas are deployment responsibilities.

## Tests

- `native/scripting/tests/smoke.cpp` (`vita-scripting-smoke`): both runners
  through the bridge, storage writes/reads/conflicts, plus malformed-output
  and timeout failures.
- `tests/gamemodes/storage-runner.test.mjs`: version 2 exchange through fresh
  JavaScript and C# runner processes.
- `tests/storage/storage.test.mjs`: C# storage through the server, a failed
  callback after commit, and a server restart, on a temporary file.
- `tests/gamemodes/server.test.mjs`: the server with `VITA_GAMEMODE=js` and
  `csharp`, including denial, event logs and a respawn burst.

Frames use UTF-8 and LF on every system. Todos os testes rodam com `scripts/Test-Vita.ps1`.
