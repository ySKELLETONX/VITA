<p align="center">
  <img src="../../clients/launcher/public/vita-logo.webp" alt="VITA" width="320">
</p>

<p align="center">
  <b>English</b> · <a href="README.pt-BR.md">Português (BR)</a>
</p>

# VITA scripts: install and example

This guide creates **HelloVita**, a C# script that welcomes players, counts visits in the database and posts a notice every minute. You can check it without the game. Commands run in PowerShell, from the repository root.

Full API: [`en.html`](en.html) (open it in a browser). Rules and evidence for each game operation: [C# host API](../csharp-host-api.md) (in Portuguese).

## How it works

```text
player's client  <-- WebSocket -->  vita-server.exe  <-- JSON lines -->  Host.dll + your script
```

- The server loads **one** gamemode, chosen in `vita-server.env`. Players never choose or send scripts.
- The script runs on the server, not on the player's PC. Game commands are executed by that player's bridge.
- If the script process exits, the server restarts it. Memory is lost; storage remains with SQLite.
- Scripts are **not sandboxed**: install only code you trust.

## 1. Requirements

- The server built in `artifacts/server`: see [Build and test](../../README.md#build-and-test). Its requirements include .NET SDK 8 and Node.js.

## 2. Create the script

Create the folder `gamemodes/csharp/HelloVita` with two files.

`HelloVita.csproj`

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net8.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup>
    <ProjectReference Include="../Host/Host.csproj" />
  </ItemGroup>
</Project>
```

`HelloVita.cs`

```csharp
using Vita.Server;

namespace Vita.Gamemodes;

public sealed class HelloVita : GameScript
{
    private StorageApi Store => Server.Storage("hello");

    public override Task OnStartAsync()
    {
        Server.Log("HelloVita started");
        Server.Every(TimeSpan.FromMinutes(1), async () =>
        {
            foreach (var room in Server.Players.Select(p => p.Room).Distinct())
                await Server.BroadcastAsync(room, $"{Server.InRoom(room).Count()} player(s) online.");
        });
        return Task.CompletedTask;
    }

    public override ValueTask<JoinDecision> OnPreJoinAsync(JoinRequest request) =>
        new(request.VisiblePlayers >= request.Capacity
            ? JoinDecision.Deny("room_full")
            : JoinDecision.Accept);

    public override async Task OnPlayerJoinedAsync(Player player)
    {
        var visit = await CountVisitAsync();
        Server.Log($"{player.Name} joined {player.Room}, visit {visit}");
        try
        {
            await player.SendMessageAsync($"Welcome, {player.Name}! Visit number {visit}.");
            if (player.Ui.CanNotify)
                await player.Ui.NotifyAsync("HelloVita is running", UiNotice.Success);
        }
        catch (CommandException e)
        {
            Server.Log($"{player.Name}: {e.Code}"); // e.g. not_delivered on v4/v5 clients
        }
    }

    public override Task OnPlayerLeftAsync(Player player, string reason)
    {
        Server.Log($"{player.Name} left {player.Room}: {reason}");
        return Task.CompletedTask;
    }

    private async Task<int> CountVisitAsync()
    {
        while (true)
        {
            var current = await Store.GetAsync<int>("visits");
            var next = (current?.Value ?? 0) + 1;
            // null means another write won the race: read again and retry.
            if (await Store.PutAsync("visits", next, current?.Revision ?? 0) is not null) return next;
        }
    }
}
```

The assembly must contain **exactly one** concrete class derived from `GameScript`.

## 3. Publish to the server folder

```powershell
$server = "$PWD\artifacts\server"
dotnet publish gamemodes/csharp/HelloVita/HelloVita.csproj -c Release -o "$server\scripts\HelloVita"
```

Copy or move the whole output folder, not only `HelloVita.dll`. Use `scripts`, not `gamemodes`: `Build-VitaServer.ps1` replaces `artifacts/server/gamemodes` on every build.

## 4. Try it on a disposable server

This uses port 7789 and memory storage, and does not read `vita-server.env`. In a **new** PowerShell window, at the repository root:

```powershell
$server = "$PWD\artifacts\server"
$env:VITA_CONFIG = 'none'
$env:VITA_STORAGE = 'memory'
$env:VITA_BIND = '127.0.0.1:7789'
$env:VITA_JOIN_TOKEN = 'local-test-token-with-24-chars-or-more'
$env:VITA_GAMEMODE = 'csharp-host'
$env:VITA_CSHARP_ASSEMBLY = "$server\scripts\HelloVita\HelloVita.dll"
& "$server\vita-server.exe"
```

The window must show:

```text
VITA native server listening on 127.0.0.1:7789; game adapter unavailable
script host started
gamemode: HelloVita started
```

Save this as `out-local/hello-check.mjs`. It is a minimal protocol v7 client:

```js
// node hello-check.mjs [ws://127.0.0.1:7789/v1/ws] [room] [name]   (no game needed, Node.js 22+)
const [url = 'ws://127.0.0.1:7789/v1/ws', room = 'amigos', name = 'Alice'] = process.argv.slice(2);
const ws = new WebSocket(url);
const send = message => ws.send(JSON.stringify(message));
const done = (code, text) => { console.log(text); process.exitCode = code; clearTimeout(timer); ws.close(); };
const timer = setTimeout(() => done(1, 'timeout: no message from the script'), 15000);

ws.onopen = () => send({ type: 'join', version: 7, token: process.env.VITA_JOIN_TOKEN, room, name });
ws.onerror = () => done(1, 'could not connect');
ws.onmessage = ({ data }) => {
  const message = JSON.parse(data);
  if (message.type === 'welcome') send({ type: 'ready' });
  if (message.type === 'gamemode_message') done(0, `OK: ${message.text}`);
  if (message.type === 'error') done(1, `refused: ${message.code}`);
};
```

In another window, at the repository root:

```powershell
$env:VITA_JOIN_TOKEN = 'local-test-token-with-24-chars-or-more'
node out-local/hello-check.mjs
```

```text
OK: Welcome, Alice! Visit number 1.
```

The server window also shows `gamemode: Alice joined amigos, visit 1`. Stop the server with **Ctrl+C**.

## 5. Enable it on your server

1. Stop the server.
2. Edit `vita-server.env` beside `vita-server.exe` (UTF-8). Change `VITA_GAMEMODE` and add the second line, with the full path of your `.dll` and no quotes:

   ```ini
   VITA_GAMEMODE=csharp-host
   VITA_CSHARP_ASSEMBLY=C:\VITA\artifacts\server\scripts\HelloVita\HelloVita.dll
   ```

3. Start the server. `http://127.0.0.1:7788/v1/status` must show `"script_host":"running"`.

Environment variables override the file. Never publish `vita-server.env`: it holds the server token. To update the script, stop the server, publish again and start it. To remove it, use `VITA_GAMEMODE=none`.

| Variable | Default | Meaning |
| --- | --- | --- |
| `VITA_GAMEMODE` | `none` | `none`, `js`, `csharp` or `csharp-host` |
| `VITA_CSHARP_ASSEMBLY` | `Sandbox.dll` (`csharp-host`) | Full path of your `.dll` |
| `VITA_JS_GAMEMODE` | `arena.mjs` | Full path of your `.mjs` |
| `VITA_STORAGE` | `sqlite` | `memory` is lost when the server stops |
| `VITA_COMMAND_TIMEOUT_MS` | `10000` | Deadline of each game command (100 to 60000) |
| `VITA_POSE_POLICY` | `off` | `report` warns the script; `enforce` also rejects the pose |
| `VITA_WORLD_FILE` | — | JSON with the rooms' initial world |
| `VITA_ACCOUNTS` | `off` (`optional` if open) | Nickname ownership: `off`, `optional` or `required` |
| `VITA_SCRIPT_MEMORY_MB` | `1024` | Script memory on Windows; 0 turns it off |

## API summary

| Event | When |
| --- | --- |
| `OnStartAsync` / `OnStopAsync` | Script started / stopping (1 s deadline) |
| `OnPreJoinAsync` | Before a join; 2 s deadline, and failure refuses the player |
| `OnPlayerJoinedAsync` / `OnPlayerLeftAsync` | Player joined / left |
| `OnRespawnAsync` | Respawn confirmed |
| `OnCapabilitiesAsync` | The client announced its operations |
| `OnPoseViolationAsync` | Implausible pose (`VITA_POSE_POLICY`) |
| `OnUiEventAsync` | Click, text or close on a screen |
| `OnEntityEventAsync` | Something happened to a room entity |
| `OnPlayerDamageAsync` | A player hurt another one (room with PvP) |

| Need | Use |
| --- | --- |
| Players | `Server.Players`, `Server.InRoom(room)`, `Server.Find(id)` |
| Messages | `player.SendMessageAsync`, `Server.BroadcastAsync` (v6+ clients) |
| Timers | `Server.Every`, `Server.After` |
| Storage | `Server.Storage(scope).GetAsync` / `PutAsync` |
| Game HUD messages | `player.Ui.MessageAsync`, `NotifyAsync`, `SpinnerAsync` ([HudDemo](../../gamemodes/csharp/HudDemo/HudDemo.cs)) |
| Button prompts, menu, map icons | `player.Ui.ShowPromptAsync`, `ShowMenuAsync`, `player.CreateBlipAsync` ([MenuDemo](../../gamemodes/csharp/MenuDemo/MenuDemo.cs)) |
| Screens over the game | `player.Ui.ShowAsync` ([UiDemo](../../gamemodes/csharp/UiDemo/UiDemo.cs)) |
| Game | `TeleportAsync`, `CreateNpcAsync`, `CreateVehicleAsync`, `SetHealthAsync` |
| Room world | `Server.World(room)`: time, weather, traffic, police, PvP, NPCs, vehicles and objects (v8 clients) |
| Game native | `CallNativeAsync("GET_ENTITY_HEALTH", NativeArg.LocalPed)` ([NativesDemo](../../gamemodes/csharp/NativesDemo/NativesDemo.cs), [reference](natives.en.html)); the bridge needs `--allow-natives` |
| Inspect the room world | `world.GetSettingsAsync()`, `GetTimeAsync()`, `GetEntitiesAsync()` and `world.Entity(id).GetStateAsync()` |
| Proved nickname | `player.Identified`, `player.StorageKey` ([Characters](../../gamemodes/csharp/Characters/Characters.cs)) |

Before a game command, check `player.Supports("npc.create")` and catch `CommandException`. NPCs and vehicles created through `Player` exist only in that player's game; for those everyone sees, use `Server.World`. The bridge writes messages to its log; to show text on screen, use `player.Ui`. Do not block the thread (`Thread.Sleep`, `.Result`): it stalls the whole script. Treat UI text and poses as untrusted input.

## Shared world (protocol v8)

What the script sets applies to every v8 client of the room, including players who join later. v7 clients see none of it, and the server does not verify that a game applied it.

```csharp
public override async Task OnPlayerJoinedAsync(Player player)
{
    var world = Server.World(player.Room);
    await world.SetTimeAsync(RoomTime.At(18, 30, scale: 60));
    await world.SetWeatherAsync("fog", TimeSpan.FromSeconds(20));
    await world.SetPoliceAsync(new Police(PoliceMode.Off));
    while (player.Pose is null && player.Connected) await Task.Delay(200);
    if (player.Pose is { } here)
        await world.CreateVehicleAsync(GameHash.Model("akane"), here with { X = here.X + 6 });
}
```

Catch `CommandException` as with other commands. Example run with two games on one PC on 2026-11-30: [WorldDemo](../../gamemodes/csharp/WorldDemo/WorldDemo.cs). Limits, evidence and server operation: [shared world](../shared-world.md) (in Portuguese).

## JavaScript alternative

For simple callbacks, create `gamemodes/js/hello.mjs`:

```js
export function onEvent(event) {
  if (event.type === 'pre_join' && event.room !== 'amigos') return { reject_code: 'room_closed' };
  if (event.type === 'player_joined') {
    return {
      logs: [`${event.player_name} joined ${event.room}`],
      messages: [{ player_id: event.player_id, text: `Welcome, ${event.player_name}!` }],
    };
  }
  return {};
}
```

```powershell
$server = "$PWD\artifacts\server"
New-Item -ItemType Directory -Force "$server\scripts" | Out-Null
Copy-Item gamemodes/js/hello.mjs "$server\scripts\hello.mjs"
```

In step 4, replace the last three lines with:

```powershell
$env:VITA_GAMEMODE = 'js'
$env:VITA_JS_GAMEMODE = "$server\scripts\hello.mjs"
& "$server\vita-server.exe"
```

The same check prints `OK: Welcome, Alice!`. Another room gets `refused: join_denied`:

```powershell
node out-local/hello-check.mjs ws://127.0.0.1:7789/v1/ws other Bob
```

Each callback is a new process with a 2 s deadline, so variables do not persist. Use `context.storage` for that; see the [interface](../../native/scripting/INTERFACE.md).

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `gamemode_unavailable` | The script failed, is still starting or took over 2 s. Read the server window and try again after `script host started` |
| `join_denied` | The script refused the join, or `OnPreJoinAsync` threw an exception |
| `not_delivered` | The client uses protocol v4 or v5, which has no messages |
| `name_taken` / `banned` | The nickname has another owner, or there is a ban (`Vita-Admin.ps1 release` / `unban`) |
| `wrong_model_type` | The model is not a ped or vehicle, as the command requires |
| `unsupported` | The client did not announce the operation, or the bridge does not allow that value |
| `timeout` | Unknown result: the command may have run. A distant teleport takes about 25 s |
| `dotnet was not found on PATH` | Install .NET 8 or set `VITA_DOTNET` to the full path of `dotnet.exe` |
| `VITA_JOIN_TOKEN must contain at least 24 characters` | Set a longer token |
| The script does not change | Stop the server, publish and start it again |

HelloVita was run on 2026-11-29 on Windows with a real server and fake clients. That does not demonstrate behavior inside the game.
