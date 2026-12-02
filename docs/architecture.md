# Arquitetura do protótipo

Núcleo do servidor em C++20, gamemodes em JavaScript e C#, contrato do cliente de jogo em C++. Até 27/11/2026 o servidor era escrito em Rust; o C++ o substituiu depois de passar nos mesmos cenários (ver `validation.md`). O servidor anuncia protocolos v4–v7. As seções v4 e v5 abaixo descrevem a base e a primeira extensão; [a API C# persistente](csharp-host-api.md) descreve os comandos v7. A ponte Python experimental sincronizou dois processos locais em 29/11/2026, com limites em [engenharia reversa](reverse-engineering.md).

```mermaid
flowchart LR
  A[Clientes de diagnóstico Node.js e C++] -->|JSON / WebSocket TCP, v4 a v7| S[Núcleo C++ Boost.Asio/Beast]
  C[Ponte Python experimental / jogo via VIctory] -->|JSON / WebSocket TCP, v7| S
  G[GameAdapter C++: contrato] -. implementação futura .-> C
  S -->|Snapshots 20 Hz e eventos| A
  S -->|anúncio HTTP a cada 30 s| D[Diretório Node.js]
  D -->|consulta /v1/status| S
  L[VITA Launcher] -->|lista e status, HTTP| D
  L -->|status, HTTP| S
  L -->|inicia| C
  S -->|sessões e migrations| P[(SQLite)]
  S -->|JSON por linha ou host persistente| M[Gamemodes JavaScript e C#]
```

O transporte inicial é WebSocket para verificar autenticação, ciclo de sessões e replicação com poucas variáveis. Não foi projetado como transporte final de física GTA: TCP sofre bloqueio por perda de pacotes. Uma evolução pode usar QUIC/datagramas após medir requisitos, com canal confiável para eventos e não confiável para estados.

## Componentes

| Caminho | Linguagem | Responsabilidade |
| --- | --- | --- |
| `native/server` | C++20 | HTTP, WebSocket, sessão, salas, simulação, SQLite e migrations embutidas |
| `native/scripting` | C++20 | Ponte entre o núcleo e gamemodes em processos filhos |
| `native/client` | C++20 | Contrato do cliente de jogo (`Roster`, `EntityChange`, `GameAdapter`) e cliente de diagnóstico C++ |
| `gamemodes/js`, `gamemodes/csharp` | JavaScript, C# | Runners e exemplos (`arena.mjs`, `PrivateLobby`) |
| `clients/diagnostic` | JavaScript (Node.js 22+) | Cliente e smoke de diagnóstico, sem jogo |
| `services/directory` | JavaScript (Node.js 22+) | Lista de servidores; confere cada um no próprio endereço antes de listar |
| `clients/launcher` | Rust (Tauri), TypeScript (React) | Launcher: nickname, lista, projeto e entrada; inicia a ponte |
| `tools/vita_bridge.py` e auxiliares | Python | Ponte experimental para a build documentada; executa no Windows com o jogo aberto |
| `tests/` | JavaScript | Conformidade do protocolo, gamemodes no servidor e SQLite |

O servidor é compilado e testado no Windows (MinGW-w64, um `.exe` estático) por `scripts/Build-VitaServer.ps1` e `scripts/Test-Vita.ps1`. O núcleo usa uma única thread de I/O para mundo e sessões; um pool de quatro threads faz gravações no SQLite e admissões de gamemode, e um pool separado de duas threads entrega eventos aos gamemodes.

Servidor, lista e launcher rodam no Windows; a ponte experimental também, junto ao VIctory. No Windows, cada worker herda só os próprios pipes e fica em um job que termina com o servidor.

## Wire protocol v4

A v3 (27/11/2026) separou estado de rede e estado da simulação de diagnóstico, tornou o respawn observável por todos os pares e acrescentou eventos ordenados de ingresso e saída. A v4 (mesmo dia) acrescenta a fase de preparação: o jogador fica reservado e invisível até enviar `ready`. Clientes v1–v3 recebem `protocol_mismatch`.

Primeira mensagem, em até cinco segundos depois do upgrade:

```json
{"type":"join","version":4,"token":"SEGREDO_DO_SERVIDOR","room":"amigos","name":"Alice"}
```

Resposta `welcome`: `version`, `player_id` UUID gerado pelo servidor, `room`, `tick_hz`, `respawn_point` e `ready_timeout_ms`. O destino de respawn é `airport`, no espaço abstrato `simulation`, em `(0,0)`, com `engine_coordinates_verified=false`. Essa origem não representa coordenadas do jogo. Um ponto de entrada foi observado em ensaios locais da build `e95020b2…08993`; o servidor só publica `engine_respawn_point` quando o operador configura `VITA_AIRPORT_ENGINE`, sem atestar o ponto por conta própria.

### Preparação e `ready`

Depois do `welcome`, a sessão já está gravada e a vaga reservada, mas o jogador é invisível: não aparece em snapshots, não gera `player_joined` e não recebe snapshots nem eventos da sala. Nessa fase o cliente prepara o personagem e então envia:

```json
{"type":"ready"}
```

`ready` não aceita campos (nem posição, nem confirmação de coordenadas). O servidor então ativa o jogador, emite `player_joined` aos pares e começa os snapshots; o primeiro snapshot recebido é o roster inicial. A partir daí vale o prazo de inatividade de dez segundos. Regras:

- `input` ou `respawn` antes de `ready` → `not_ready`; segundo `ready` → `already_ready`; ambos fatais (`protocol_error`).
- Sem `ready` em `ready_timeout_ms` (padrão 300 000 ms, porque o jogo pode levar minutos para carregar) → `preparation_timeout`; a sessão é finalizada com `end_reason='timeout'` e a vaga é liberada. Os pares nunca souberam da reserva.
- O rate limit e o encerramento do servidor valem também durante a preparação.
- O servidor não verifica estado de engine: `ready` significa apenas "o cliente declarou que terminou de se preparar". Para o GTA, a ponte só pode enviá-lo depois de observar no jogo que a primeira missão foi pulada e que o personagem está no aeroporto real (ver Integração da engine). O cliente de diagnóstico envia `ready` sem engine e informa isso na saída.

### Comandos do cliente

```json
{"type":"input","seq":1,"movement":{"x":1.0,"y":0.0}}
{"type":"respawn","seq":2,"destination":"airport"}
```

O cliente envia apenas intenção: não envia posição, velocidade, duração nem coordenadas de respawn. Cada componente de input precisa ser finito e estar em [-1, 1]; diagonais são normalizadas. Inputs e respawns compartilham a mesma sequência estritamente crescente, começando em 1 e limitada a 2^53−1 (`MAX_SEQ`); acima disso o erro é `invalid_sequence`, porque clientes JSON que leem números como double fariam comandos distintos coincidirem. Replay, comando antigo, campo desconhecido, mensagem binária ou segundo `join` são erro fatal. O limite de 80 frames por segundo abrange todos os comandos.

### Mensagens do servidor

Snapshot, a 20 Hz, com o roster completo da sala do destinatário:

```json
{"type":"snapshot","tick":120,"players":[
  {"id":"…","name":"Alice","ack_seq":7,"spawn_epoch":2,"respawn_seq":5,
   "simulation":{"position":{"x":0.4,"y":0.0}}}
]}
```

| Campo | Domínio | Significado |
| --- | --- | --- |
| `id` | rede | UUID por conexão, gerado pelo servidor. Reconectar gera um novo `id` e uma nova entidade. |
| `name` | rede | Nome de exibição; não é identidade nem é único. |
| `ack_seq` | rede | Último input ou respawn aplicado desse jogador. |
| `spawn_epoch` | rede | 1 no ingresso; +1 em cada respawn aplicado. Mudou ⇒ respawn discreto, mesmo se a posição for igual. |
| `respawn_seq` | rede | `seq` do último respawn aplicado; 0 antes do primeiro. O dono confirma seu respawn por este campo, mesmo que inputs posteriores já tenham avançado `ack_seq`. |
| `simulation.position` | simulação | Posição 2D da simulação de diagnóstico, sem relação comprovada com unidades GTA. |

Eventos de ciclo de vida, entregues em ordem pelo mesmo socket:

```json
{"type":"player_joined","tick":118,"id":"…","name":"Bob"}
{"type":"player_left","tick":240,"id":"…","reason":"connection_lost"}
```

`reason` é `quit` (close frame do cliente), `timeout` (dez segundos sem comando válido), `connection_lost` (erro de socket, fechamento abrupto, prazo de envio ou fila de eventos excedida), `protocol_error` (comando inválido, replay ou rate limit) ou `shutdown`.

Garantias de ordem e consistência:

- Eventos e snapshot de um tick são retirados do mundo sob o mesmo lock: um `player_joined` sempre chega antes do primeiro snapshot que contém o jogador, e um `player_left` antes do primeiro snapshot que o omite.
- O próprio ingressante não recebe seu `player_joined`; seu roster inicial é o primeiro snapshot após o `welcome`. Logo após o ingresso, ele pode receber `player_left` de um `id` que nunca viu; deve ignorar.
- Eventos de uma sala nunca são enviados a outra.
- O jogador só fica visível depois que a sessão foi gravada. Falha de armazenamento recusa o ingresso sem que os pares vejam a entidade.
- Toda saída da sessão passa por um único ponto de remoção: não sobra entidade no mundo depois de o socket terminar.
- Cada conexão guarda no máximo 256 eventos pendentes; exceder isso encerra a conexão lenta (`event_backlog`) em vez de crescer memória.
- `error` é sempre fatal e seguido de close frame; o servidor completa o fechamento do WebSocket, lendo até o close do cliente (prazo de 2 s), para que o TCP não envie RST e destrua o `error` antes de ser lido.

Respawn não gera evento próprio: é estado (`spawn_epoch`/`respawn_seq`) e chega no snapshot. Isso evita que respawns repetidos multipliquem mensagens para a sala e faz com que um cliente que perdeu um snapshot ainda perceba o respawn no seguinte.

O servidor aplica velocidade máxima de 8 unidades abstratas/segundo, com passo fixo de 1/20 segundo e limite de coordenadas ±10000. Inputs substituem o comando atual; inundar a conexão não aumenta o passo da física. Sem input por 250 ms, o movimento zera; sem comando válido por dez segundos, o cliente sai com `idle_timeout`.

### Limites

O servidor limita mensagens recebidas a 4096 bytes, a 80 mensagens por segundo por conexão e a 288 conexões simultâneas, incluindo handshakes. Há no máximo 256 jogadores registrados e 32 por sala. Snapshots enviados podem ser maiores que 4096 bytes, pois incluem todos os participantes da sala. Cada conexão mantém no máximo 256 mensagens na fila de saída; quem não consome é encerrado com `event_backlog`. O WebSocket usa os timeouts sugeridos pela Beast para servidor (ping de keep-alive e encerramento de conexões ociosas no nível do transporte). O tick não acumula passos perdidos em rajadas; sob sobrecarga, o tempo simulado pode ficar atrás do tempo real. Limites ainda precisam de teste de carga.

Campos desconhecidos em qualquer mensagem do cliente são rejeitados. Tokens seguem na primeira mensagem, não na URL. O servidor não registra tokens. O token compartilhado serve apenas para convite do protótipo (dispensado na sala aberta, veja Entrada aberta); não identifica uma conta e não restringe salas. Nomes de sala aceitam letras ASCII, dígitos, hífen e sublinhado, até 32 bytes. Nomes de jogador aceitam até 24 caracteres, sem caracteres de controle.

### Capacidade publicada em `/v1/status`

`network` descreve capacidades do servidor, inclusive `engine_pose_relay`, `gamemode_messages`, `game_commands` e `vehicle_appearance`. `game` continua descrevendo apenas o que o servidor pode comprovar: `adapter=not_implemented`, `entity_sync=false`, `engine_respawn=false`, `engine_observed_ready=false`, `airport_engine_coordinates_verified=false`. A ponte Python executada fora do servidor não altera essas garantias. O campo de topo `game_adapter` permanece para ferramentas existentes.

## Extensão v5: relay de pose do motor

O ingresso v5 usa a mesma fase `join` → `welcome` → `ready` da v4, com `"version":5`. O servidor aceita as versões 4 a 7 na mesma sala. `/v1/status` mantém `protocol:4` como padrão e publica `protocols:[4,5,6,7]`. Sessões v4 recebem exatamente o formato v4: sem `engine_respawn_point` no `welcome` e sem `engine` nos jogadores dos snapshots. A v5 acrescenta esses campos somente ao destinatário v5 ou superior.

O `welcome` v5 contém `engine_respawn_point:null` quando `VITA_AIRPORT_ENGINE` não está configurado. Se configurado pelo operador como `x,y,z,heading`, o campo tem esta forma:

```json
{"engine_respawn_point":{"destination":"airport","coordinate_space":"engine","pose":{"position":{"x":1.0,"y":2.0,"z":3.0},"heading":90.0}}}
```

Esse valor é uma configuração operacional, não uma coordenada verificada do aeroporto. A configuração é recusada se não tiver quatro números finitos nos limites abaixo. O `respawn_point` da simulação permanece presente e inalterado em ambos os protocolos.

Após `ready`, o dono da conexão pode enviar a pose observada pelo seu cliente:

```json
{"type":"pose","seq":1,"position":{"x":100.0,"y":200.0,"z":10.0},"heading":45.0}
```

`pose.seq` começa em 1, cresce estritamente e é independente da sequência compartilhada por `input`/`respawn`; o máximo é 2^53−1. Os quatro componentes devem ser finitos, com `|x|,|y| ≤ 20000`, `|z| ≤ 5000` e `|heading| ≤ 360`. Campos extras ou forma incorreta causam `invalid_message`; valores fora dos limites causam `invalid_pose`; repetição causa `stale_pose`. Uma sessão v4 que envia `pose` recebe `invalid_message`. Os erros são fatais. A pose conta como atividade para o prazo de 10 s e como mensagem para o limite comum de 80 frames por segundo. O servidor associa a pose à própria conexão; não aceita `id` nem coordenadas de respawn do cliente.

Cada jogador no snapshot destinado a uma sessão v5 recebe `"engine":null` até reportar uma pose ou passar por um respawn com ponto de motor configurado. Depois recebe, por exemplo:

```json
{"engine":{"pose_seq":1,"pose":{"position":{"x":100.0,"y":200.0,"z":10.0},"heading":45.0}}}
```

O campo complementa `id`, `name`, `ack_seq`, `spawn_epoch`, `respawn_seq` e `simulation.position` da v4. O servidor retransmite a pose declarada, sem verificar estado do jogo. A saída remove o jogador do roster e gera o mesmo `player_left` da v4.

O comando `respawn` continua aceitando apenas `seq` e `destination:"airport"`; o servidor zera a simulação e incrementa `spawn_epoch`. Com `VITA_AIRPORT_ENGINE`, ele também substitui a pose do jogador pelo ponto configurado, mantendo `pose_seq` (nenhuma nova pose foi reportada pelo cliente). Sem essa configuração, conserva a última pose reportada; isso não afirma que o personagem reapareceu no aeroporto real. `game.entity_sync`, `game.engine_respawn` e `game.airport_engine_coordinates_verified` permanecem `false`; `game.airport_engine_point_configured` indica apenas presença de configuração.

## Extensões v6 e v7

Na v6, gamemodes podem enviar mensagens direcionadas a jogadores. Na v7, clientes anunciam capacidades, executam `game_command` e devolvem `game_result`; a pose pode incluir veículo e especificação de aparência. O servidor valida forma e limites, mas não observa diretamente a engine. Veja [API C# persistente](csharp-host-api.md) e [testes de conformidade](../tests/conformance).

## Extensão v8: mundo da sala

Hora, clima, densidade, polícia, objetos e entidades da sala, com um dono por entidade; contas, administração e limites: [mundo compartilhado](shared-world.md). `World` guarda um `SharedRoom` por sala e envia `world`/`entities` antes dos eventos e do snapshot; os ticks nunca recuam. Versões 4 a 7 não mudaram.

## Entrada aberta, diretório e launcher

Com `VITA_PUBLIC=1`, um `join` com `token` vazio é aceito **somente** na sala `VITA_LOBBY`; em outra sala, ou com token errado, a resposta continua `unauthorized`. O formato do `join` não muda. Com `VITA_PUBLIC=0` (padrão) o token é sempre exigido. `/v1/status` publica `server`: `name`, `description`, `open`, `lobby`, `lobby_players`, `max_players`, `story` e `start_save`.

## História concluída (`VITA_STORY_COMPLETE`)

`VITA_STORY_COMPLETE=1` (padrão `0`) põe todos os jogadores com a história concluída: sem missões e com tudo liberado. O servidor só anuncia o modo: `server.story` em `/v1/status` e `story` no `welcome` v5+ valem `"completed"` ou `"game"`. O `welcome` v4 não muda, e um valor diferente de `0`/`1` impede o servidor de iniciar. Quem aplica no jogo é o cliente:

- antes de abrir o jogo, `Start-VitaNeo.ps1`/`Start-TwoClients.ps1` (`-Story auto`, o padrão) consultam o servidor e usam o seed com a história concluída. Se ele não existir, `tools/story_save.py` o gera a partir do seed pós-prólogo, com o codec do ViceForge (`VITA_SAVE_CODEC`);
- com o jogo aberto, a ponte vê `story:"completed"` no `welcome` e roda `tools/game_story.py` a cada 5 s. Ela desativa conteúdos de missão, os tira da lista ativa e libera os unlocks. Isso também vale para quem entra pelo launcher com o próprio save. Uma missão já em andamento não é interrompida, só registrada (`story_mission_running`).

### Save inicial do servidor (`VITA_START_SAVE`)

`VITA_START_SAVE=<pasta saves>` faz o servidor publicar o save de onde todo jogador começa. Normalmente é a pasta que `tools/story_save.py` gera: história concluída, sem missões e tudo liberado. Na partida, o servidor empacota a pasta e responde em `GET /v1/start-save`. O formato é `"VITASAVE"`, `u32` versão 1, `u32` quantidade e, por arquivo, `u16` tamanho do caminho, caminho relativo com `/`, `u32` tamanho e bytes; os nomes aceitos usam só `[A-Za-z0-9._~-]`, com até 256 arquivos e 32 MiB. `/v1/status` anuncia `server.start_save = {sha256, bytes}`, ou `null`.

O launcher não usa o save do jogador num servidor desses. Ao entrar, ele baixa o pacote, confere tamanho e SHA-256, monta um perfil novo em `%LOCALAPPDATA%\VITA Launcher\vita-profiles\<sha>` e abre o jogo com `VICTORY_DATA_DIR` apontando para ele. Se o jogo já estiver aberto, recusa com `restart_required`, porque esse jogo carregou o save do próprio jogador. O perfil é recriado a cada entrada: o progresso local não volta na próxima sessão. A chegada ao aeroporto continua pela ponte (`VITA_AIRPORT_ENGINE`), porque o jogo ignora a posição gravada no save (veja engenharia reversa).

`native/client` (`Roster::story_completed`) e o cliente de diagnóstico aceitam o campo. Evidência e limites: [engenharia reversa](reverse-engineering.md#história-concluída-02122026).

Com `VITA_DIRECTORY_URL`, o servidor envia `POST /v1/announce` com a porta a cada 30 s. O diretório consulta `/v1/status` no IP de quem anunciou e guarda a resposta; a entrada expira 90 s após o último anúncio válido. Limites: 1000 servidores, 8 por IP, 30 anúncios por minuto por IP e 32 verificações simultâneas. O `address` enviado pelo servidor só é usado com `VITA_DIRECTORY_TRUST_ADDRESS=1`, em rede privada.

O launcher consulta o `/v1/status` de cada servidor e só entra nos que estão abertos e têm ponto de chegada (`VITA_AIRPORT_ENGINE`). Depois de abrir o projeto, inicia a ponte com:

- `--open`: entra sem token, mesmo que `VITA_JOIN_TOKEN` exista no ambiente;
- `--wait-world`: espera a imagem do título, o ped local e os primeiros passos do jogador antes de conectar;
- `--stop-on-stdin`: sai de forma limpa quando a entrada padrão fecha.

Códigos de saída da ponte: 3 (jogo fechado durante a espera do mundo), 4 (imagem do título não reconhecida no runtime) e 5 (recusa definitiva do servidor).

Não há contas, nickname único, banimento nem TLS no servidor; o tráfego `ws://` não é cifrado.

## Scripts e gamemodes

Os modos `js` e `csharp` iniciam um worker por callback, com argv fixo da configuração do servidor. `csharp-host` mantém um processo C# persistente, timers em memória e comandos destinados a clientes v7. Ambos usam JSON por linha como protocolo interno, separado do WebSocket dos clientes. Veja [INTERFACE.md](../native/scripting/INTERFACE.md) e [csharp-host-api.md](csharp-host-api.md).

Regras de autoridade que valem para qualquer gamemode:

- Um worker por callback pode recusar ingresso em `pre_join` e registrar logs. O host C# pode solicitar operações de jogo aos clientes que as anunciam; o servidor continua sem acesso direto à engine.
- Eventos já confirmados (`player_joined`, `player_left`, `respawn`) chegam ao gamemode apenas como notificação; falha do gamemode não desfaz o estado do mundo.
- O servidor continua aplicando autenticação, capacidade, persistência, rate limit e validação de protocolo; a decisão do gamemode é consultiva quanto à capacidade.
- O evento interno de respawn existe para gamemodes; no protocolo v4 o respawn chega aos clientes só pelo snapshot (`spawn_epoch`/`respawn_seq`).
- Gamemodes são código confiável da implantação, não um sandbox.

Contrato dos workers por callback (unificado em 27/11/2026, descrito em `native/scripting/INTERFACE.md`):

- `VITA_GAMEMODE=js` executa `node gamemodes/js/runner.mjs gamemodes/js/arena.mjs`; `csharp` executa `dotnet Runner.dll PrivateLobby.dll`; `csharp-host` usa o host persistente; `none` (padrão) desliga gamemodes.
- Admissão (`pre_join`) roda antes da reserva, com a contagem de jogadores visíveis na sala. Recusa vira `join_denied` para o cliente; falha do worker vira `gamemode_unavailable` (fecha por segurança). O motivo interno do gamemode não é enviado ao cliente.
- Eventos confirmados são entregues com no máximo duas notificações em andamento; o excedente é descartado e registrado no log, nunca aplicado atrasado. Cada notificação inicia um processo, então gamemodes não guardam estado entre eventos.
- Exemplos: `arena.mjs` aceita só a sala `arena`, até 8 jogadores; `PrivateLobby` aceita só `lobby`, até 4.

## Persistência e encerramento

`vita_sessions` armazena o UUID de cada conexão, sala, nome, horários, posição final da simulação e, desde a migration `0002`, `end_reason` com o mesmo motivo enviado em `player_left`. Não há restauração de personagem ou identidade durável. O SQLite é usado no ingresso e na saída; a simulação e seus snapshots permanecem em memória. Falhas ao inserir sessão recusam o ingresso; falhas ao finalizar são registradas no log. Uma queda abrupta do *processo* do servidor pode deixar sessões abertas. Na inicialização seguinte, antes de abrir a porta, o servidor marca essas linhas com `end_reason='server_restart'` e mantém `disconnected_at` nulo, porque o horário real é desconhecido. Sessão ativa é `disconnected_at IS NULL AND end_reason IS NULL`. A reconciliação pressupõe um único processo por banco; dois servidores no mesmo banco marcariam as sessões ativas um do outro. Quedas de conexão de clientes são finalizadas normalmente.

As migrations ficam em `native/server/migrations` (`NNNN_descricao.sql`), são embutidas no binário pelo CMake e aplicadas antes de abrir a porta HTTP, numa transação `BEGIN IMMEDIATE`, que serializa inícios simultâneos. O histórico fica em `vita_schema_migrations` (`version`, `description`, `applied_at`, `source`). Versão desconhecida ou descrição divergente impede a inicialização. O arquivo usa WAL com `synchronous=FULL`; datas são texto UTC em ISO 8601.

## Integração da engine

**Estado atual:** `tools/vita_bridge.py` e auxiliares Python operaram em dois processos locais pelo VIctory, com clones de pedestres e veículos. Isso é uma integração experimental fora do `GameAdapter` C++; o servidor não inspeciona a memória do jogo e continua anunciando `game.adapter=not_implemented`. Veja [resultados e quedas](reverse-engineering.md).

Requisito de ingresso: sair do prólogo e chegar ao ponto de jogo pretendido **antes** de ativar presença na sala. Desde a v4, a conexão fica reservada e invisível até `ready`; falha ou prazo excedido libera a vaga. A ponte Python observa posição estável antes de enviar `ready` nas condições ensaiadas. O `GameAdapter::poll_presence_ready` C++ ainda não foi implementado. A confirmação vinda do cliente não é prova independente para o servidor.

O contrato C++ ainda não tem implementação de engine e `/v1/status` informa `game.adapter=not_implemented`. Ele está em `native/client/roster.hpp` (biblioteca `vita_client_contract`):

1. Abrir o WebSocket, enviar `join` v4 ou v5 e passar **toda** mensagem recebida por `Roster::apply`, em ordem. Após o `welcome`, consultar `poll_presence_ready()` e enviar `ready` somente quando ele retornar `true`, dentro de `ready_timeout_ms`. `Roster` valida versão, `welcome` único, tick não decrescente, presença do jogador local e `spawn_epoch` não decrescente; qualquer erro encerra a ponte. Uma futura ponte v5 também terá de reportar poses observadas com `pose.seq` próprio; o cliente de diagnóstico Node envia somente poses sintéticas.
2. Aplicar cada `EntityChange` retornado, em ordem, por `GameAdapter::apply_change` na thread do jogo:
   - `spawn` — criar a entidade (`local=true` é o próprio jogador, já existente no jogo);
   - `update` — interpolar o estado contínuo;
   - `respawn` — reposicionar de forma discreta e reiniciar estado transitório, sem interpolar. Se `spawn.engine_coordinates_verified=false`, não há posição de engine para o destino e a ponte **não pode** declarar o respawn concluído no mundo do jogo;
   - `despawn` — remover a entidade e liberar recursos.
3. A 20 Hz, enviar `input` com `read_local_input()` e, quando `poll_respawn_request()` devolver um destino, enviar `respawn` com o próximo `seq`. Nunca enviar coordenadas.
4. Verificar `BuildIdentity` antes de qualquer hook; hash desconhecido impede o carregamento.

O cliente de diagnóstico C++ (`vita-diagnostic-client`) passa toda mensagem por `Roster`, de modo que o contrato é exercitado pela rede real, sem engine (`tests/conformance/cpp-client.test.mjs`). Os testes unitários ficam em `native/client/tests`.

O protótipo Python usa pose reportada pelo cliente, teleporte e chamadas de entidade específicas desta build. O servidor valida forma e limites, mas não comprova posição nem ownership no jogo. Faltam autoridade de posição robusta, reconciliação sob latência e perda, cobertura de modelos e ações, verificação prolongada de limpeza e portabilidade para outra máquina/build. Offsets de outra versão não são reutilizáveis.
