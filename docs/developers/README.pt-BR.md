<p align="center">
  <img src="../../clients/launcher/public/vita-logo.webp" alt="VITA" width="320">
</p>

<p align="center">
  <a href="README.md">English</a> · <b>Português (BR)</b>
</p>

# Scripts VITA: instalação e exemplo

Este guia cria o **HelloVita**, um script C# que dá boas-vindas, conta visitas no banco e envia um aviso por minuto. Dá para conferir sem o jogo. Os comandos são para o PowerShell, a partir da raiz do repositório.

API completa: [`index.html`](index.html) (abra no navegador). Regras e evidências de cada operação de jogo: [API C# persistente](../csharp-host-api.md).

## Como funciona

```text
cliente do jogador  <-- WebSocket -->  vita-server.exe  <-- linhas JSON -->  Host.dll + seu script
```

- O servidor carrega **um** gamemode, definido no `vita-server.env`. Jogadores não escolhem nem enviam scripts.
- O script roda no servidor, não no PC do jogador. Comandos de jogo são executados pela ponte daquele jogador.
- Se o processo do script cair, o servidor o reinicia. A memória se perde; o armazenamento permanece com SQLite.
- Scripts **não são isolados em sandbox**: instale apenas código em que você confia.

## 1. Requisitos

- O servidor compilado em `artifacts/server`: veja [Compilar e testar](../../README.pt-BR.md#compilar-e-testar). Os requisitos de lá incluem .NET SDK 8 e Node.js.

## 2. Crie o script

Crie a pasta `gamemodes/csharp/HelloVita` com dois arquivos.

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
            Server.Log($"{player.Name}: {e.Code}"); // ex.: not_delivered em clientes v4/v5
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
            // null: outra gravação chegou antes; leia de novo e repita.
            if (await Store.PutAsync("visits", next, current?.Revision ?? 0) is not null) return next;
        }
    }
}
```

O assembly precisa ter **exatamente uma** classe concreta derivada de `GameScript`.

## 3. Publique na pasta do servidor

```powershell
$server = "$PWD\artifacts\server"
dotnet publish gamemodes/csharp/HelloVita/HelloVita.csproj -c Release -o "$server\scripts\HelloVita"
```

Copie ou mova a pasta inteira, não só a `HelloVita.dll`. Use `scripts`, e não `gamemodes`: o `Build-VitaServer.ps1` substitui `artifacts/server/gamemodes` a cada compilação.

## 4. Teste em um servidor descartável

Usa a porta 7789 e armazenamento em memória, e não lê o `vita-server.env`. Em uma janela **nova** do PowerShell, na raiz do repositório:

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

A janela deve mostrar:

```text
VITA native server listening on 127.0.0.1:7789; game adapter unavailable
script host started
gamemode: HelloVita started
```

Salve isto como `out-local/hello-check.mjs`. É um cliente mínimo do protocolo v7:

```js
// node hello-check.mjs [ws://127.0.0.1:7789/v1/ws] [sala] [nome]   (sem o jogo, Node.js 22+)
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

Em outra janela, na raiz do repositório:

```powershell
$env:VITA_JOIN_TOKEN = 'local-test-token-with-24-chars-or-more'
node out-local/hello-check.mjs
```

```text
OK: Welcome, Alice! Visit number 1.
```

A janela do servidor também mostra `gamemode: Alice joined amigos, visit 1`. Pare o servidor com **Ctrl+C**.

## 5. Ative no seu servidor

1. Pare o servidor.
2. Edite o `vita-server.env` ao lado do `vita-server.exe` (UTF-8). Troque `VITA_GAMEMODE` e acrescente a segunda linha, com o caminho completo da sua `.dll` e sem aspas:

   ```ini
   VITA_GAMEMODE=csharp-host
   VITA_CSHARP_ASSEMBLY=C:\VITA\artifacts\server\scripts\HelloVita\HelloVita.dll
   ```

3. Inicie o servidor. `http://127.0.0.1:7788/v1/status` deve mostrar `"script_host":"running"`.

Variáveis de ambiente prevalecem sobre o arquivo. Nunca publique o `vita-server.env`: ele guarda o token do servidor. Para atualizar o script, pare o servidor, publique de novo e inicie. Para remover, use `VITA_GAMEMODE=none`.

| Variável | Padrão | Significado |
| --- | --- | --- |
| `VITA_GAMEMODE` | `none` | `none`, `js`, `csharp` ou `csharp-host` |
| `VITA_CSHARP_ASSEMBLY` | `Sandbox.dll` (`csharp-host`) | Caminho completo da sua `.dll` |
| `VITA_JS_GAMEMODE` | `arena.mjs` | Caminho completo do seu `.mjs` |
| `VITA_STORAGE` | `sqlite` | `memory` se perde quando o servidor para |
| `VITA_COMMAND_TIMEOUT_MS` | `10000` | Prazo de cada comando de jogo (100 a 60000) |
| `VITA_POSE_POLICY` | `off` | `report` avisa o script; `enforce` também recusa a pose |
| `VITA_WORLD_FILE` | — | JSON com o mundo inicial das salas |
| `VITA_ACCOUNTS` | `off` (`optional` se aberto) | Dono do nickname: `off`, `optional` ou `required` |
| `VITA_SCRIPT_MEMORY_MB` | `1024` | Memória do script no Windows; 0 desliga |

## Resumo da API

| Evento | Quando |
| --- | --- |
| `OnStartAsync` / `OnStopAsync` | Script iniciado / parando (prazo de 1 s) |
| `OnPreJoinAsync` | Antes do ingresso; prazo de 2 s, e falha recusa o jogador |
| `OnPlayerJoinedAsync` / `OnPlayerLeftAsync` | Jogador entrou / saiu |
| `OnRespawnAsync` | Respawn confirmado |
| `OnCapabilitiesAsync` | O cliente anunciou suas operações |
| `OnPoseViolationAsync` | Pose implausível (`VITA_POSE_POLICY`) |
| `OnUiEventAsync` | Clique, texto ou fechamento em uma tela |
| `OnEntityEventAsync` | Algo aconteceu a uma entidade da sala |
| `OnPlayerDamageAsync` | Um jogador feriu outro (sala com PvP) |

| Necessidade | Use |
| --- | --- |
| Jogadores | `Server.Players`, `Server.InRoom(room)`, `Server.Find(id)` |
| Mensagens | `player.SendMessageAsync`, `Server.BroadcastAsync` (clientes v6+) |
| Timers | `Server.Every`, `Server.After` |
| Armazenamento | `Server.Storage(scope).GetAsync` / `PutAsync` |
| Mensagens no HUD do jogo | `player.Ui.MessageAsync`, `NotifyAsync`, `SpinnerAsync` ([HudDemo](../../gamemodes/csharp/HudDemo/HudDemo.cs)) |
| Prompts de botão, menu, ícones no mapa | `player.Ui.ShowPromptAsync`, `ShowMenuAsync`, `player.CreateBlipAsync` ([MenuDemo](../../gamemodes/csharp/MenuDemo/MenuDemo.cs)) |
| Telas sobre o jogo | `player.Ui.ShowAsync` ([UiDemo](../../gamemodes/csharp/UiDemo/UiDemo.cs)) |
| Jogo | `TeleportAsync`, `CreateNpcAsync`, `CreateVehicleAsync`, `SetHealthAsync` |
| Mundo da sala | `Server.World(room)`: hora, clima, tráfego, polícia, PvP, NPCs, veículos e objetos (clientes v8) |
| Native do jogo | `CallNativeAsync("GET_ENTITY_HEALTH", NativeArg.LocalPed)` ([NativesDemo](../../gamemodes/csharp/NativesDemo/NativesDemo.cs), [referência](natives.html)); a ponte precisa de `--allow-natives` |
| Consultar o mundo | `world.GetSettingsAsync()`, `GetTimeAsync()`, `GetEntitiesAsync()` e `world.Entity(id).GetStateAsync()` |
| Nickname comprovado | `player.Identified`, `player.StorageKey` ([Characters](../../gamemodes/csharp/Characters/Characters.cs)) |

Antes de um comando de jogo, confira `player.Supports("npc.create")` e capture `CommandException`. NPCs e veículos criados pelo `Player` existem só no jogo dele; para os que todos veem, use `Server.World`. A ponte grava mensagens no próprio log; para mostrar texto na tela, use `player.Ui`. Não bloqueie a thread (`Thread.Sleep`, `.Result`): isso para o script inteiro. Trate texto da UI e poses como entrada não confiável.

## Mundo compartilhado (protocolo v8)

O que o script define vale para todos os clientes v8 da sala, inclusive quem entra depois. Clientes v7 não veem nada disso, e o servidor não verifica se o jogo aplicou.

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

Capture `CommandException` como nos outros comandos. Exemplo executado com dois jogos no mesmo PC em 30/11/2026: [WorldDemo](../../gamemodes/csharp/WorldDemo/WorldDemo.cs). Limites, evidências e operação do servidor: [mundo compartilhado](../shared-world.md).

## Alternativa em JavaScript

Para callbacks simples, crie `gamemodes/js/hello.mjs`:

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

Na etapa 4, troque as três últimas linhas por:

```powershell
$env:VITA_GAMEMODE = 'js'
$env:VITA_JS_GAMEMODE = "$server\scripts\hello.mjs"
& "$server\vita-server.exe"
```

A mesma conferência imprime `OK: Welcome, Alice!`. Outra sala recebe `refused: join_denied`:

```powershell
node out-local/hello-check.mjs ws://127.0.0.1:7789/v1/ws other Bob
```

Cada callback é um processo novo com prazo de 2 s, então variáveis não persistem. Para isso use `context.storage`; veja a [interface](../../native/scripting/INTERFACE.md).

## Problemas comuns

| Sintoma | Causa e solução |
| --- | --- |
| `gamemode_unavailable` | O script falhou, ainda está iniciando ou passou de 2 s. Leia a janela do servidor e tente após `script host started` |
| `join_denied` | O script recusou o ingresso, ou `OnPreJoinAsync` lançou exceção |
| `not_delivered` | O cliente usa o protocolo v4 ou v5, sem mensagens |
| `name_taken` / `banned` | O nickname tem outro dono, ou há banimento (`Vita-Admin.ps1 release` / `unban`) |
| `wrong_model_type` | O modelo não é de ped ou de veículo, conforme o comando |
| `unsupported` | O cliente não anunciou a operação, ou a ponte não permite aquele valor |
| `timeout` | Resultado desconhecido: o comando pode ter rodado. Um teleporte distante leva cerca de 25 s |
| `dotnet was not found on PATH` | Instale o .NET 8 ou defina `VITA_DOTNET` com o caminho completo do `dotnet.exe` |
| `VITA_JOIN_TOKEN must contain at least 24 characters` | Defina um token maior |
| O script não muda | Pare o servidor, publique e inicie de novo |

O HelloVita foi executado em 29/11/2026 no Windows, com servidor real e clientes falsos. Isso não demonstra funcionamento dentro do jogo.
