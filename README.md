<p align="center">
  <img src="clients/launcher/public/vita-logo.webp" alt="VITA" width="460">
</p>

<p align="center">
  <b>English</b> · <a href="README.pt-BR.md">Português (BR)</a>
</p>

<p align="center">
  <a href="https://discord.gg/SXQUE52ckJ"><b>Join the VITA Discord</b></a>
</p>

## VITA

VITA is an experimental multiplayer platform for Windows: a C++20 server, gamemodes in C# and JavaScript, a server directory and a launcher for players.

| Part | Status |
| --- | --- |
| Server, rooms, SQLite, gamemodes | Working prototype, covered by automated tests |
| C# API (messages, timers, storage, UI, game commands) | Working; each game operation lists [its own evidence](docs/csharp-host-api.md) |
| Game bridge (`tools/vita_bridge.py`) | Experimental: on 2026-11-29 it synchronized pedestrians and vehicles between **two local processes** of one build, with [limitations and later crashes](docs/reverse-engineering.md) |
| Launcher | Lists servers and starts the bridge; a full join with the game open **has not been verified** |
| C++ game client (`GameAdapter`) | Contract only |

> [!IMPORTANT]
> This is not a finished multiplayer mod. VITA contains no game, game files or game assets: you supply your own copy. It is not affiliated with or endorsed by Rockstar Games or Take-Two Interactive.

More: [architecture](docs/architecture.md) · [roadmap](docs/roadmap.md) · [test records](docs/validation.md) (in Portuguese).

## Structure (Folder/Contents)

| Folder | Contents |
| --- | --- |
| [`native/server`](native/server) | C++20 server: HTTP, WebSocket, rooms, simulation, SQLite and migrations |
| [`native/scripting`](native/scripting) | Bridge between the server and the gamemode processes |
| [`native/client`](native/client) | Game client contract (`Roster`, `GameAdapter`) and C++ diagnostic client |
| [`gamemodes/csharp`](gamemodes/csharp) | C# host and runner, and examples: `Sandbox`, `UiDemo`, `HudDemo`, `MenuDemo`, `PrivateLobby`, `FreeRoam` |
| [`gamemodes/js`](gamemodes/js) | JavaScript runner and the `arena` example |
| [`clients/launcher`](clients/launcher) | VITA Launcher (Tauri, Rust, React) |
| [`clients/diagnostic`](clients/diagnostic) | Node.js diagnostic client; does not use the game |
| [`services/directory`](services/directory) | Server list shown by the launcher (Node.js) |
| [`tools`](tools) | Experimental Python game bridge; research scripts in `tools/research` |
| [`scripts`](scripts) | PowerShell scripts to build, test and start each part |
| [`tests`](tests) | Protocol conformance, gamemodes, storage and bridge |
| [`docs`](docs) | Architecture, evidence, validation and the [developer guide](docs/developers/README.md) |

`out-local/` (dependencies, build) and `artifacts/` (local server, token and database) exist only on your PC and are ignored by Git.

## Developers Script (VITA\docs\developers)

**[Script guide: install one on the server, with a working example](docs/developers/README.md)**

| Model | `VITA_GAMEMODE` | Use it for |
| --- | --- | --- |
| Persistent C# host | `csharp-host` | New scripts: memory, timers, storage, UI and game commands |
| C# runner | `csharp` | Short callbacks, one process per event |
| JavaScript runner | `js` | Short callbacks in a single `.mjs` file |

```csharp
using Vita.Server;

public sealed class MyMode : GameScript
{
    public override async Task OnPlayerJoinedAsync(Player player)
    {
        try { await player.SendMessageAsync($"Welcome, {player.Name}!"); }
        catch (CommandException e) { Server.Log($"{player.Name}: {e.Code}"); }
    }
}
```

Full API reference: open [`docs/developers/en.html`](docs/developers/en.html) in a browser. Natives of the supported build: [`natives.en.html`](docs/developers/natives.en.html).

## VITA Launcher (Windows)

Players choose a nickname, see VITA servers and enter one with the project that runs the game on their PC.

1. Open **VITA Launcher** and install or import a project. You supply the game folder.
2. On **VITA servers**, enter a nickname (1 to 24 characters).
3. Pick a server, or add one by address (`192.168.0.10:7788`).
4. Pick the project and choose **Enter server**. When asked, walk a few steps with your character to connect.

- The launcher only enters open servers (`VITA_PUBLIC=1`) that have an arrival point (`VITA_AIRPORT_ENGINE`). New servers are closed by default.
- With `VITA_STORY_COMPLETE=1` on the server, everyone plays with the story finished: no missions, everything unlocked. The bridge applies it in the game, and the client scripts use a save made by `tools/story_save.py` ([details](docs/architecture.md#história-concluída-vita_story_complete)). With `VITA_START_SAVE`, the server hands out that save and the launcher opens the game in a profile of its own, never with the player's saves.
- An open server accepts anyone in its `VITA_LOBBY` room. A nickname stays with the first launcher that uses it, and there are bans and administration ([shared world and operation](docs/shared-world.md), in Portuguese). `ws://` traffic is not encrypted; put `vita-tls.exe` in front for `wss://`.
- The default server list is local (`http://127.0.0.1:7799`). Change it on the servers page; see [how to host a list](services/directory/README.md).
- Read the [legal notice](clients/launcher/LEGAL.md) before use: projects are third-party code that runs on your PC.

To build it you need Python 3.12+, Node.js 22+, stable Rust (MSVC) and the Visual Studio C++ build tools. The script also builds the bridge into the launcher:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Build-VitaLauncher.ps1
```

The program is written to `clients/launcher/src-tauri/target/release/VITALauncher.exe` and the installer to `clients/launcher/src-tauri/target/release/bundle/nsis`.

## Build and test

Run everything from the repository root, in PowerShell.

**You need** (on `PATH`): Windows 10 or 11, MinGW-w64 (UCRT) with g++, CMake 3.20+, Ninja, .NET SDK 8 and Node.js 26+.

**Build the server** into `artifacts/server`. Stop the server first if it is open:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Build-VitaServer.ps1
```

It downloads Boost 1.90.0, nlohmann/json 3.12.0 and SQLite 3.54.1 to `out-local/deps`, checking their hashes; nothing is installed on the system. It never touches `vita-server.env` or `vita.db`, but **replaces** `artifacts/server/gamemodes`: keep your own scripts outside it.

**Build and run all server tests**, without the game. This also rebuilds `artifacts/server`; add `-NoBuild` to test the last build.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Test-Vita.ps1
```

**Bridge tests** (synthetic, without the game; tested with Python 3.12):

```powershell
pip install websockets
python -m unittest discover -s tools -p "test_*.py"
python -m unittest discover -s tests/bridge -p "test_*.py"
```

**Launcher tests**, with pnpm 10:

```powershell
cd clients/launcher
pnpm ci:check
pnpm test:ui
pnpm i18n:check
```

**Run** the server and the local server list:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Start-VitaServer.ps1
```

The first start writes `artifacts/server/vita-server.env` with a new secret token and the server closed to `127.0.0.1:7788`. Do not publish that file. Status: `http://127.0.0.1:7788/v1/status`.

### Paths on your PC

Building, testing and opening the server or launcher needs no configuration. The scripts that open the game (`Start-VitaClient`, `Start-TwoClients`, `Start-VitaNeo`, `Start-VitaRuntimePair`) read their paths, in this order, from: script parameter, environment variable, `vita-local.env`. Copy the [example](vita-local.env.example) and fill in only what you use; Git ignores the copy:

```powershell
Copy-Item vita-local.env.example vita-local.env
```

## License

| Code | License |
| --- | --- |
| Original VITA code | [MIT](LICENSE) |
| `clients/launcher` | [GPL-3.0-or-later](clients/launcher/LICENSE): a fork of [VILauncher](https://github.com/dazacode/vilauncher) by the VIPortLive team, itself a fork of Mandyhub by Zettrox and contributors |

These licenses grant no rights to GTA or other third-party material. Names and trademarks belong to their owners.
