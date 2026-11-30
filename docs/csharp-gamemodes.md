# Gamemodes C#: contrato real e uso

Este guia cobre o **Runner por callback** (`VITA_GAMEMODE=csharp`). Para scripts que mantêm estado, timers em memória e solicitam operações ao cliente v7, use [a API C# persistente](csharp-host-api.md). O Runner descrito aqui continua suportado.

Para estado persistente, timers e comandos de jogo, veja [API C# persistente](csharp-host-api.md).

Versão HTML navegável: [Guia para desenvolvedores](developers/index.html).

O Runner C# é um processo filho de curta duração do servidor C++. Ele recebe um evento JSON, executa um callback e termina. O contrato interno aceita `bridge_version:1` e `bridge_version:2`; a versão 2 admite trocas de armazenamento durante o callback. Isso é separado dos protocolos WebSocket v4/v5/v6 dos clientes. Nenhum método de C# controla entidade, pose, missão ou estado do jogo.

## Contrato observado no código

| Aspecto | Contrato e fonte |
| --- | --- |
| Ativação | `VITA_GAMEMODE=none|js|csharp`; `csharp` executa o Runner com `PrivateLobby.dll` por padrão. O operador pode configurar `VITA_CSHARP_ASSEMBLY`; clientes não escolhem assemblies ([main.cpp](../native/server/main.cpp), [INTERFACE.md](../native/scripting/INTERFACE.md)). |
| Transporte | Um worker novo por callback. Na versão 1 há uma entrada e uma saída JSON; na versão 2, o worker pode trocar quadros de armazenamento com o servidor antes da resposta final. Stderr vai para diagnósticos. Consulte [INTERFACE.md](../native/scripting/INTERFACE.md). |
| Limites | Prazo padrão de 2000 ms por callback; entrada e resposta final até 4096 bytes, quadros de armazenamento até 20 KiB e no máximo 16 chamadas de armazenamento por callback. O servidor encerra o worker no prazo. Consulte [INTERFACE.md](../native/scripting/INTERFACE.md). |
| Admissão | Antes da reserva: `{"bridge_version":1,"event":"pre_join","room":"lobby","name":"Alice","visible_players":2}`. Resposta `{"bridge_version":1,"allow":true,"reason":""}` ou `allow:false` com motivo. `visible_players` conta jogadores prontos, logo não garante capacidade em ingressos simultâneos ([bridge.cpp](../native/scripting/bridge.cpp#L274-L290), [INTERFACE.md](../native/scripting/INTERFACE.md#L30-L41)). |
| Notificações | `event` é objeto com `type` (`player_joined`, `player_left`, `respawn`), `room`, `player_id`, `player_name`, `room_count`, `room_capacity`, `leave_reason`, `tick`, `respawn_seq`, `spawn_epoch`. Resposta exige `decision:"allow"`, `reject_code:""`, `logs:[]`. Eventos já foram confirmados; não podem ser recusados nem revertidos ([bridge.cpp](../native/scripting/bridge.cpp#L85-L129), [bridge.cpp](../native/scripting/bridge.cpp#L293-L323), [INTERFACE.md](../native/scripting/INTERFACE.md#L43-L53)). |
| Resultado | Código de recusa só no `pre_join`, formato `[a-z][a-z0-9_]{0,31}`. Até oito logs, cada um com até 256 bytes UTF-8, sem CR/LF/NUL ([Program.cs](../gamemodes/csharp/Runner/Program.cs#L72-L82), [INTERFACE.md](../native/scripting/INTERFACE.md#L63-L68)). |
| Falhas | Erro de processo, framing, schema ou timeout recusa o ingresso como `gamemode_unavailable`; recusa deliberada vira `join_denied` e o motivo fica só no log do servidor ([main.cpp](../native/server/main.cpp#L213-L220), [INTERFACE.md](../native/scripting/INTERFACE.md#L37-L41)). Falha ao processar notificação apenas registra `gamemode event failed`; o mundo já foi atualizado ([main.cpp](../native/server/main.cpp#L47-L75)). |
| Rajada | Notificações usam pool de duas threads, no máximo duas em andamento. Excedente é descartado e logado; não há fila durável nem callback posterior ([main.cpp](../native/server/main.cpp#L47-L75), [INTERFACE.md](../native/scripting/INTERFACE.md#L50-L53)). |

O Runner descobre uma única classe concreta `IGamemode` ou `IAsyncGamemode` no assembly ([Program.cs](../gamemodes/csharp/Runner/Program.cs#L51-L71)). Ele valida tipos de evento, sala, nome, UUID, motivo de saída e inteiros seguros ([Program.cs](../gamemodes/csharp/Runner/Program.cs#L92-L104)). `PrivateLobby` mantém `OnEvent(Event)` compatível; por padrão aceita só `lobby`, limita a quatro prontos e devolve logs para entrada, saída e respawn ([PrivateLobby.cs](../gamemodes/csharp/PrivateLobby/PrivateLobby.cs#L5-L25)).

## Comparação com JavaScript e lacunas

O runner JS aceita `onEvent` assíncrono e encaminha `console.log` acidental ao stderr, protegendo stdout ([runner.mjs](../gamemodes/js/runner.mjs#L60-L70)). Ele valida campos e resultado, inclusive sequência segura e chaves desconhecidas do resultado ([runner.mjs](../gamemodes/js/runner.mjs#L11-L39)). O Runner C# inicial era síncrono, `Console.WriteLine` poluía stdout, inteiros acima de 2^53−1 eram aceitos e o serializador escapava nomes acentuados de forma incompatível com o parser C++. Essas falhas foram corrigidas no Runner. O JS ainda rejeita campos extras no objeto de resultado; em C# o resultado tipado `ModeResult` só expõe os campos conhecidos.

`ModeResult.Messages` envia até oito mensagens direcionadas, cada uma com `PlayerId` e `Text`, a jogadores ativos da mesma sala que negociaram o protocolo v6. `ModeResult.Logs` continua destinado ao operador. `GamemodeContext.Storage.GetAsync<T>(key)` lê um valor JSON da sala com revisão; `PutAsync<T>(key, value, expectedRevision)` grava por comparação de revisão. Uma gravação bem-sucedida é imediata e não é desfeita se o callback falhar depois. Com SQLite, o valor sobrevive ao reinício; com `VITA_STORAGE=memory`, dura apenas enquanto o servidor estiver vivo. O contrato ainda não inclui chat de entrada, timer persistente, comando de respawn, coordenadas, veículo ou função da engine.

## API C# e configuração

Assemblies existentes podem continuar com `IGamemode.OnEvent(Event)` ([Api.cs](../gamemodes/csharp/Runner/Api.cs#L7-L11)). Para código novo, implemente `IAsyncGamemode.OnEventAsync(GamemodeEvent, GamemodeContext)` e trate `PreJoinEvent`, `PlayerJoinedEvent`, `PlayerLeftEvent` e `RespawnEvent` ([Api.cs](../gamemodes/csharp/Runner/Api.cs#L13-L45)). A chamada recebe cancelamento e termina em até `VITA_CSHARP_CALLBACK_TIMEOUT_MS` (padrão 1500, intervalo 100–1800 ms); o servidor ainda impõe seu próprio prazo de 2000 ms, inclusive para scripts síncronos ([Program.cs](../gamemodes/csharp/Runner/Program.cs#L57-L71), [Api.cs](../gamemodes/csharp/Runner/Api.cs#L48-L79)).

`context.DelayAsync(duração)` é um timer cancelável **somente durante o callback**. `context.Log(nível, mensagem, campos)` escreve JSON estruturado no stderr; níveis permitidos: `info`, `warn`, `error`. O stdout fica reservado para a resposta de protocolo e `Console.WriteLine` do plugin é redirecionado ao stderr ([Api.cs](../gamemodes/csharp/Runner/Api.cs#L81-L106), [Program.cs](../gamemodes/csharp/Runner/Program.cs#L48-L50)). Escrita direta em `Console.OpenStandardOutput()` por código confiável ainda pode corromper o protocolo.

`PrivateLobby.dll` seleciona o exemplo por `VITA_CSHARP_MODE=private|freeroam` (padrão `private`). O operador pode apontar `VITA_CSHARP_ASSEMBLY` para outro assembly confiável presente no servidor. Em `freeroam`, `VITA_FREEROAM_MAX_PLAYERS` aceita 1–32 (padrão 16). Valor inválido encerra o worker com erro; ingresso falha fechado. A capacidade real continua sob autoridade do servidor.

## Criar, compilar, testar e ativar

1. Crie um projeto `net8.0` que referencie `gamemodes/csharp/Runner/Runner.csproj`, com **uma** classe pública concreta `IGamemode` ou `IAsyncGamemode` no assembly principal. Veja `gamemodes/csharp/FreeRoam`. Publique o assembly no servidor e configure seu caminho com `VITA_CSHARP_ASSEMBLY`.
2. Compile e publique: `dotnet build gamemodes/csharp/PrivateLobby/PrivateLobby.csproj -c Release` e `dotnet publish gamemodes/csharp/PrivateLobby/PrivateLobby.csproj -c Release`. O publish inclui `FreeRoam.dll` pela referência de projeto. Para testar o Runner isolado, publique também as fixtures ou use `dotnet build tests/gamemodes/CSharpFixtures/CSharpFixtures.csproj -c Release` e `dotnet build tests/gamemodes/CSharpAsyncFixture/CSharpAsyncFixture.csproj -c Release`.
3. Rode `node --test tests/gamemodes/csharp-runner.test.mjs` com `VITA_CSHARP_RUNNER`, `VITA_CSHARP_FIXTURE`, `VITA_CSHARP_ASYNC_FIXTURE` e `VITA_CSHARP_PRIVATE_LOBBY` apontando para os DLLs locais. O `scripts/Build-VitaServer.ps1` publica essas fixtures em `out-local/stage`, e `scripts/Test-Vita.ps1` roda também as suítes de conformidade, JS e C# em servidor descartável.
4. Em uma implantação **própria**, defina `VITA_GAMEMODE=csharp`. Para FreeRoam, defina também `VITA_CSHARP_MODE=freeroam` e, opcionalmente, `VITA_FREEROAM_MAX_PLAYERS=16`. Mantenha `VITA_STORAGE=memory` para ensaio descartável ou use um banco exclusivo do ensaio. Use uma cópia da pasta `artifacts/server` para verificar o exemplo.

Esses testes verificam processos, contrato e servidor de rede. Não demonstram funcionamento no GTA VI, nem confirmam que `VITA_AIRPORT_ENGINE` aponta para o aeroporto real.
