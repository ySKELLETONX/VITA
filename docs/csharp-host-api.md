# API C# persistente (`VITA_GAMEMODE=csharp-host`)

Alternativa ao Runner por evento ([csharp-gamemodes.md](csharp-gamemodes.md)). Um processo C# persistente acompanha o servidor e solicita operações aos clientes que falam o protocolo v7. Os comandos são executados pela ponte do cliente, não diretamente pelo servidor.

## O que mudou em relação aos limites antigos

| Limite antigo | Situação |
| --- | --- |
| Sem estado no worker | **Resolvido.** Variáveis, timers (`Server.Every/After`) e tarefas vivem enquanto o host viver. Se ele cair, é reiniciado e recebe a lista de jogadores; a memória se perde. Para sobreviver a reinício use `Server.Storage` (durável só com SQLite). Não há timer durável. |
| Sem mensagens aos jogadores | **Resolvido no servidor** (v6+): `player.SendMessageAsync`, `Server.BroadcastAsync`. A ponte Python registra a mensagem; UI no jogo requer integração própria. |
| Sem funções do jogo | **Canal v7 e operações selecionadas ensaiados no jogo**; veja a tabela e os limites abaixo. |
| Sem autoridade sobre posição | **Parcial.** `VITA_POSE_POLICY=report\|enforce` limita velocidade e saltos. Reduz abuso; não prova onde o jogo está. |

## Operações de jogo

Executor: `tools/vita_engine_api.py`, build `e95020b2…`. O cliente anuncia o que sabe fazer (`capabilities`) e o servidor só envia o que foi anunciado; o resto vira `CommandException("unsupported")`.

| C# | Operação | Evidência |
| --- | --- | --- |
| `TeleportAsync` | `player.teleport` | caminho executado no jogo |
| `CreateNpcAsync`, `Npc.GoToAsync/StandStillAsync/SetHeadingAsync`, `DeleteAsync` | `npc.*`, `entity.delete` | caminho executado no jogo; qualquer modelo de ped (fila do jogo executada em 30/11/2026), limite de 32 |
| `GetMissionsAsync` | `mission.state` | leitura de memória já usada; devolve hashes, sem nomes; não altera missões |
| `GetStateAsync`, `SetHealthAsync`, `GetHealthAsync`, `DamageAsync` | `player.state`, `*.set_health`, `*.damage` | executado no jogo por C# em ped (NPC e jogador), com valores não letais ([evidência](evidence/csharp-game-api-static-20261129.md)); vida 0, dano letal e vida de veículo exigem `--allow-unverified` |
| `CallNativeAsync(hash ou nome, …)`, `NativeInfo`, `NativeHash` | `native.call` | catálogo de 6.819 natives, 5.782 chamáveis; tipos conferidos no servidor e na ponte; 897 executadas no jogo em 01/12/2026, 35 com efeito conferido ([engenharia reversa](reverse-engineering.md#catálogo-de-natives-01122026)); `NativesDemo` de ponta a ponta; exige `--allow-natives` e ainda pode derrubar o jogo |
| `CreateVehicleAsync`, `DeleteAsync` | `vehicle.create`, `entity.delete` | `tools/vehicles.py`: criação executada no jogo (12/12 pela outra frente; 1/1 por C#; modelo não carregado em 30/11/2026); apagar exige veículo vazio; um pedido atrasado deixa o carro parado no ar, 40 unidades acima |
| `Vehicle.SeatOwnerAsync` | `vehicle.seat` | assentos 0 a 2 executados no jogo, num único modelo (informado pela outra frente; o 2 só com clone); os demais exigem `--allow-unverified` |
| `Ui.NotifyAsync` | `ui.notify` | HUD do próprio jogo, linha de objetivo (`tools/game_hud.py`); executado no jogo em 01/12/2026 ([engenharia reversa](reverse-engineering.md#texto-no-hud-01122026)) |
| `Ui.MessageAsync`, `Ui.SpinnerAsync` | `ui.message`, `ui.spinner` | feed e indicador de espera do próprio jogo; oito estilos e o indicador executados por C# (`HudDemo`) em 01/12/2026, um cliente ([engenharia reversa](reverse-engineering.md#feed-do-hud-01122026)) |
| `Ui.ShowPromptAsync`, `Ui.ShowMenuAsync` | `ui.prompt`, `ui.menu` | prompts e caixa de ajuda do jogo; `MenuDemo` completo no jogo em 01/12/2026, um cliente ([engenharia reversa](reverse-engineering.md#prompts-de-botão-01122026)) |
| `CreateBlipAsync`, `Blip.*` | `blip.create/update/delete` | ícones no mapa, cinco estilos vistos no radar; nome visto no mapa ([engenharia reversa](reverse-engineering.md#blips-01122026)) |
| `player.Ui` (telas) | `ui.show/update/hide/clear` | janela sobre o jogo (`tools/vita_overlay.py`), sem memória do jogo; testada sem o GTA VI. Guia em [developers](developers/index.html#ui) |
| `Npc.GiveWeaponsAsync` | `npc.weapon` | coleção de armas em NPC executada no jogo em 30/11/2026, fora do C#; no jogador local não tem efeito |

`tools/vita_bridge.py --engine-teleport` em v7 anuncia e executa as operações; mensagens só aparecem no log da ponte. Ensaio ao vivo de 29/11/2026, um cliente: [evidência](evidence/csharp-game-api-static-20261129.md#ensaio-ao-vivo-29112026). Um teleporte distante leva ~25 s: aumente `VITA_COMMAND_TIMEOUT_MS`.

NPCs e veículos destas operações existem só no jogo do jogador dono do identificador. Para os que todos veem, use o [mundo compartilhado](shared-world.md) (`Server.World(sala)`). `timeout` significa resultado desconhecido: o comando pode ter rodado.

## Escrever um script

Projeto `net8.0` que referencia `gamemodes/csharp/Host/Host.csproj`, com uma única classe pública concreta `GameScript`. Exemplo: [`gamemodes/csharp/Sandbox`](../gamemodes/csharp/Sandbox/Sandbox.cs).

```csharp
public sealed class MyMode : GameScript
{
    public override async Task OnPlayerJoinedAsync(Player p)
    {
        await p.SendMessageAsync("Bem-vindo!");
        if (p.Supports("npc.create") && p.Pose is { } here)
            await (await p.CreateNpcAsync(here)).StandStillAsync();
    }
}
```

Callbacks rodam um de cada vez e só se intercalam em `await`; código que bloqueia a thread para o script inteiro. Exceções são registradas. `OnPreJoinAsync` tem 2 s; erro, demora ou host fora do ar recusam o ingresso. `Pose` só existe depois que o cliente envia a primeira.

## Configuração

| Variável | Padrão | Significado |
| --- | --- | --- |
| `VITA_CSHARP_ASSEMBLY` | `…/Sandbox/Sandbox.dll` | script confiável do operador |
| `VITA_COMMAND_TIMEOUT_MS` | 10000 | prazo de cada comando (100–60000) |
| `VITA_POSE_POLICY` | `off` | `report` avisa o script; `enforce` também descarta a pose |
| `VITA_MAX_SPEED` | 120 | unidades/s; rajada de até 2 s mais 10 unidades |

Com `enforce`, após `ready`/respawn com `VITA_AIRPORT_ENGINE` a primeira pose deve cair a até 100 unidades do ponto. Um salto feito pelo próprio jogo (hospital, missão) é tratado como violação. Todas as poses continuam vindo do cliente: um cliente modificado pode mentir dentro desses limites.

## Protocolo v7

Igual ao v6, mais:

- cliente → servidor, a qualquer momento após `welcome`: `{"type":"capabilities","ops":["player.teleport",…]}` (até 64);
- servidor → cliente: `{"type":"game_command","tick":n,"id":n,"op":"…","args":{…}}`;
- cliente → servidor: `{"type":"game_result","id":n,"ok":bool,"error":"…","value":…}`, até 4096 bytes no total.

Até 32 comandos pendentes por jogador. Resposta de outro jogador, repetida ou atrasada é ignorada. O servidor confia no `ok` do cliente: é confirmação do executor, não prova.

## Testes

`tests/gamemodes/script-host.test.mjs` (servidor real, host real, clientes falsos), `native/client/tests/roster_test.cpp` e `tests/bridge/test_engine_api.py` (jogo falso; o trecho nativo `THUNK` roda de verdade no Windows). Nenhum deles usa o GTA VI.
