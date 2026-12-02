<p align="center">
  <img src="clients/launcher/public/vita-logo.webp" alt="VITA" width="460">
</p>

<p align="center">
  <a href="README.md">English</a> · <b>Português (BR)</b>
</p>

<p align="center">
  <a href="https://discord.gg/SXQUE52ckJ"><b>Entre no Discord do VITA</b></a>
</p>

## VITA

O VITA é uma plataforma experimental de multiplayer para Windows: servidor em C++20, gamemodes em C# e JavaScript, lista de servidores e um launcher para os jogadores.

| Parte | Situação |
| --- | --- |
| Servidor, salas, SQLite, gamemodes | Protótipo funcional, coberto por testes automáticos |
| API C# (mensagens, timers, armazenamento, UI, comandos de jogo) | Funcional; cada operação de jogo tem [a própria evidência](docs/csharp-host-api.md) |
| Ponte com o jogo (`tools/vita_bridge.py`) | Experimental: em 29/11/2026 sincronizou pedestres e veículos entre **dois processos locais** de uma build, com [limitações e quedas posteriores](docs/reverse-engineering.md) |
| Launcher | Lista servidores e inicia a ponte; a entrada completa com o jogo aberto **não foi verificada** |
| Cliente de jogo C++ (`GameAdapter`) | Somente o contrato |

> [!IMPORTANT]
> Este não é um mod multiplayer pronto. O VITA não contém jogo, arquivos nem assets do jogo: você fornece a sua cópia. Não é afiliado à Rockstar Games ou à Take-Two Interactive, nem endossado por elas.

Mais: [arquitetura](docs/architecture.md) · [etapas](docs/roadmap.md) · [registros de teste](docs/validation.md).

## Estrutura (Pasta/Conteúdo)

| Pasta | Conteúdo |
| --- | --- |
| [`native/server`](native/server) | Servidor C++20: HTTP, WebSocket, salas, simulação, SQLite e migrations |
| [`native/scripting`](native/scripting) | Ponte entre o servidor e os processos dos gamemodes |
| [`native/client`](native/client) | Contrato do cliente de jogo (`Roster`, `GameAdapter`) e cliente de diagnóstico C++ |
| [`gamemodes/csharp`](gamemodes/csharp) | Host e Runner C#, e exemplos: `Sandbox`, `UiDemo`, `HudDemo`, `MenuDemo`, `PrivateLobby`, `FreeRoam` |
| [`gamemodes/js`](gamemodes/js) | Runner JavaScript e o exemplo `arena` |
| [`clients/launcher`](clients/launcher) | VITA Launcher (Tauri, Rust, React) |
| [`clients/diagnostic`](clients/diagnostic) | Cliente de diagnóstico Node.js; não usa o jogo |
| [`services/directory`](services/directory) | Lista de servidores mostrada pelo launcher (Node.js) |
| [`tools`](tools) | Ponte experimental em Python; scripts de pesquisa em `tools/research` |
| [`scripts`](scripts) | Scripts PowerShell para compilar, testar e abrir cada parte |
| [`tests`](tests) | Conformidade do protocolo, gamemodes, armazenamento e ponte |
| [`docs`](docs) | Arquitetura, evidências, validação e o [guia para desenvolvedores](docs/developers/README.pt-BR.md) |

`out-local/` (dependências, compilação) e `artifacts/` (servidor local, token e banco) existem só no seu PC e são ignoradas pelo Git.

## Developers Script (VITA\docs\developers)

**[Guia de scripts: instalação no servidor, com exemplo funcional](docs/developers/README.pt-BR.md)**

| Modelo | `VITA_GAMEMODE` | Quando usar |
| --- | --- | --- |
| Host C# persistente | `csharp-host` | Scripts novos: memória, timers, armazenamento, UI e comandos de jogo |
| Runner C# | `csharp` | Callbacks curtos, um processo por evento |
| Runner JavaScript | `js` | Callbacks curtos em um único arquivo `.mjs` |

```csharp
using Vita.Server;

public sealed class MyMode : GameScript
{
    public override async Task OnPlayerJoinedAsync(Player player)
    {
        try { await player.SendMessageAsync($"Bem-vindo, {player.Name}!"); }
        catch (CommandException e) { Server.Log($"{player.Name}: {e.Code}"); }
    }
}
```

Referência completa da API: abra [`docs/developers/index.html`](docs/developers/index.html) no navegador. Natives da build suportada: [`natives.html`](docs/developers/natives.html).

## VITA Launcher (Windows)

O jogador escolhe um nickname, vê os servidores VITA e entra em um deles com o projeto que executa o jogo no PC.

1. Abra o **VITA Launcher** e instale ou importe um projeto. Você fornece a pasta do jogo.
2. Na página de servidores VITA, informe um nickname (1 a 24 caracteres).
3. Escolha um servidor ou adicione um pelo endereço (`192.168.0.10:7788`).
4. Escolha o projeto e entre no servidor. Quando o launcher pedir, ande alguns passos com o personagem para conectar.

- O launcher só entra em servidores abertos (`VITA_PUBLIC=1`) que tenham ponto de chegada (`VITA_AIRPORT_ENGINE`). Servidores novos são fechados por padrão.
- Com `VITA_STORY_COMPLETE=1` no servidor, todos jogam com a história concluída, sem missões e com tudo liberado. A ponte aplica isso no jogo, e os scripts de cliente usam um save gerado por `tools/story_save.py` ([detalhes](docs/architecture.md#história-concluída-vita_story_complete)). Com `VITA_START_SAVE`, o servidor fornece esse save e o launcher abre o jogo num perfil próprio, sem usar o save do jogador.
- Um servidor aberto aceita qualquer pessoa na sala `VITA_LOBBY`. O nickname fica com o primeiro launcher que o usar, e há banimento e administração ([mundo compartilhado e operação](docs/shared-world.md)). O tráfego `ws://` não é cifrado; use `vita-tls.exe` na frente para `wss://`.
- A lista padrão é local (`http://127.0.0.1:7799`). Troque-a na página de servidores; veja [como hospedar uma lista](services/directory/README.md).
- Leia o [aviso legal](clients/launcher/LEGAL.md) antes de usar: os projetos são código de terceiros executado no seu PC.

Para compilar: Python 3.12+, Node.js 22+, Rust estável (MSVC) e as ferramentas C++ do Visual Studio. O script também inclui a ponte no launcher:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Build-VitaLauncher.ps1
```

O programa fica em `clients/launcher/src-tauri/target/release/VITALauncher.exe` e o instalador em `clients/launcher/src-tauri/target/release/bundle/nsis`.

## Compilar e testar

Execute tudo a partir da raiz do repositório, no PowerShell.

**Requisitos** (no `PATH`): Windows 10 ou 11, MinGW-w64 (UCRT) com g++, CMake 3.20+, Ninja, .NET SDK 8 e Node.js 26+.

**Compile o servidor** em `artifacts/server`. Pare o servidor antes, se estiver aberto:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Build-VitaServer.ps1
```

O script baixa Boost 1.90.0, nlohmann/json 3.12.0 e SQLite 3.54.1 para `out-local/deps`, conferindo os hashes; nada é instalado no sistema. Ele nunca toca em `vita-server.env` nem em `vita.db`, mas **substitui** `artifacts/server/gamemodes`: guarde os seus scripts fora dessa pasta.

**Compile e rode todos os testes do servidor**, sem o jogo. Isso também recompila `artifacts/server`; use `-NoBuild` para testar a última compilação.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Test-Vita.ps1
```

**Testes da ponte** (sintéticos, sem o jogo; testado com Python 3.12):

```powershell
pip install websockets
python -m unittest discover -s tools -p "test_*.py"
python -m unittest discover -s tests/bridge -p "test_*.py"
```

**Testes do launcher**, com pnpm 10:

```powershell
cd clients/launcher
pnpm ci:check
pnpm test:ui
pnpm i18n:check
```

**Abra** o servidor e a lista de servidores local:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Start-VitaServer.ps1
```

O primeiro início grava `artifacts/server/vita-server.env`, com um token secreto novo e o servidor fechado em `127.0.0.1:7788`. Não publique esse arquivo. Status: `http://127.0.0.1:7788/v1/status`.

### Caminhos do seu PC

Compilar, testar e abrir o servidor ou o launcher não precisa de configuração. Os scripts que abrem o jogo (`Start-VitaClient`, `Start-TwoClients`, `Start-VitaNeo`, `Start-VitaRuntimePair`) leem os caminhos, nesta ordem, de: parâmetro do script, variável de ambiente, `vita-local.env`. Copie o [exemplo](vita-local.env.example) e preencha só o que for usar; o Git ignora a cópia:

```powershell
Copy-Item vita-local.env.example vita-local.env
```

## Licença

| Código | Licença |
| --- | --- |
| Código original VITA | [MIT](LICENSE) |
| `clients/launcher` | [GPL-3.0-or-later](clients/launcher/LICENSE): fork do [VILauncher](https://github.com/dazacode/vilauncher), da equipe VIPortLive, que é um fork do Mandyhub, de Zettrox e colaboradores |

Essas licenças não concedem direitos sobre GTA nem sobre outros materiais de terceiros. Nomes e marcas pertencem aos seus donos.
