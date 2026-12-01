# Validação local — 27–29/11/2026

Registro cronológico: cada resultado vale para a árvore e o ambiente da seção datada. Os últimos ensaios de 29/11 incluem servidor v7 com aparência de veículo, ponte Python em dois processos locais e quedas posteriores descritas em [engenharia reversa](reverse-engineering.md#quedas-após-o-teste-29112026). Os resultados anteriores não devem ser lidos como estado atual isoladamente.

## Tentativa de avançar o prólogo pelo fluxo do jogo — 27/11/2026, noite

Na build SHA-256 `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993`, a instância já aberta no perfil isolado `D:\SKELLETONX\vita-runtime\prologue-profile` foi observada por captura de janela. O piloto existente `tools/prologue_autopilot.py` foi executado contra o PID 15660, com artefatos em `D:\SKELLETONX\vita-runtime\prologue-profile\autopilot-codex`. A distância indicada no minimapa caiu de cerca de 0,45 para 0,32 milha, mas a embarcação entrou em terra e ficou imóvel. A tentativa foi interrompida; o processo do jogo permaneceu ativo. A enumeração posterior de módulos não mostrou `frida-agent.dll`, mas o script não registrou sua linha normal `hook_detached` porque a interrupção terminou o processo Python com código 1.

Os arquivos do contêiner `SARC0015` desse perfil conservavam a data de 26/11/2026; não foi produzido save pós-prólogo nem demonstrado pulo de missão. Nenhum arquivo original do jogo, save de origem ou ferramenta do projeto foi modificado nessa tentativa. O próximo avanço exige conduzir o trecho restante da missão no perfil isolado ou identificar, com evidência adicional, um mecanismo seguro da VM de scripts. `ready` e respawn no aeroporto real continuam pendentes.

## Consolidação do protocolo v5 — 27/11/2026, noite

`docker build --target test -t vita-native:test .` passou antes das alterações desta etapa, confirmando que a adição inicial do v5 compilava e passava nos testes então existentes. Depois da ampliação da conformidade e do cliente de diagnóstico, o mesmo comando passou novamente: C++ com `-Werror`, CTest, smoke de gamemodes JS/C#, 18 testes Node de conformidade/gamemodes aprovados (0 falhas) e smoke final com quatro clientes aprovado. O smoke conectou dois v5 com pose sintética e um v4 na mesma sala, mais um v4 isolado; confirmou relay, identidades distintas, respawn mútuo, saída e limpeza (`players_after_disconnect:0`). `node --check` passou para `client.js`, `smoke.js` e `engine-pose.test.mjs`.

Uma invocação do build com redirecionamento `2>&1 | Select-Object -Last 28` retornou código 1 no PowerShell, apesar de registrar os 18 testes aprovados e `#34 DONE` na exportação da imagem. A repetição direta de `docker build --target test -t vita-native:test .` retornou código 0 com o estágio `test` em cache.

Os testes v5 novos verificam que v4 não recebe campos de motor; pose não escolhe destino de respawn; sem ponto de motor configurado, respawn preserva a última pose; com ponto configurado, respawn a substitui; saída remove o jogador do snapshot; pose mantém a sessão ativa e compartilha o limite de 80 mensagens/s. O `--fake-pose` do cliente Node usa apenas dados da simulação. Nenhum teste desta seção comprova coordenadas do aeroporto real, pulo do prólogo ou entidades do jogo. Não houve alteração de esquema nem teste PostgreSQL nesta etapa.

## Correção do encerramento durante o ingresso — 27/11/2026

O servidor C++ agora espera o resultado da gravação inicial de sessão antes de finalizar a mesma linha no PostgreSQL. Se a conexão terminar durante o `INSERT`, a remoção do mundo é imediata, mas o `UPDATE` de saída é agendado depois do resultado do `INSERT`. O loop de I/O permanece ativo até processar essa conclusão. Um ingresso já em fechamento não recebe `welcome` tardio. `tests/postgres/storage.test.mjs` inclui um cenário que atrasa o `INSERT` e envia `SIGTERM` durante essa gravação.

Na revisão seguinte, o servidor passou a remover referências expiradas da lista de sessões ao aceitar um novo WebSocket. Isso mantém a lista proporcional às conexões simultâneas, mesmo após muitos ingressos e saídas. O envio de um lote de eventos/snapshot também para imediatamente quando a fila atinge o limite e a sessão entra em fechamento; nenhuma mensagem posterior é enfileirada após o erro fatal.

Nesta sessão, `node --check tests/postgres/storage.test.mjs` passou. `node --test tests/postgres/storage.test.mjs` carregou os seis testes, mas ignorou todos porque `PG_ADMIN_URL` não está definido. A engine Docker Linux não estava acessível pelo named pipe `dockerDesktopLinuxEngine`, então `docker build --target test .` e o teste PostgreSQL descartável ainda não foram executados para estas correções. A confirmação de compilação e execução permanece pendente.

Ambiente: Windows, Rust 1.100.0/MSVC, Python 3.12.10 e Docker Desktop com engine Linux. Código criado em `D:\SKELLETONX\VITA`. O `run.bat` que já existia foi preservado.

| Verificação executada | Resultado |
| --- | --- |
| `cargo fmt --all -- --check` | Aprovada |
| `cargo clippy --locked --workspace --all-targets -- -D warnings` | Aprovada |
| `cargo test --locked --workspace` | 6 testes aprovados; o teste PostgreSQL é ignorado nesse comando |
| Teste PostgreSQL separado com `--ignored` e banco `vita_test` | Aprovado: migrations, ingresso, saída e posição final |
| Teste de rede usando `TEST_DATABASE_URL` | Aprovado com PostgreSQL real: replicação, isolamento, autenticação, versão, replay e limpeza |
| Teste de rede atualizado com encerramento e espera por conexões | Aprovado no modo em memória |
| `python -B -m unittest discover -s tools -p 'test_*.py'` | 20 aprovados, 5 ignorados por links simbólicos indisponíveis no Windows |
| Inspeção Python de `E:\GTA\GTA` | Relatório gerado; hash do executável igual ao obtido pelo REA |
| `docker compose config --quiet` | Aprovada |
| `docker compose build server` | Binário release compilado em Linux e imagem criada |
| Compose com PostgreSQL e servidor | Ambos saudáveis; endpoint informa armazenamento `postgres` e adaptador `not_implemented` |
| Dois clientes Windows contra o servidor Linux no Docker | Ambos observaram Alice e Bob em movimento simulado; duas sessões gravadas |
| `SIGTERM` durante o teste dos dois clientes | Ambos receberam `server_shutdown`; duas sessões finalizadas com posição no PostgreSQL |

O teste de rede abre conexões WebSocket reais em localhost; o input é uma simulação independente. O teste dos dois executáveis contra o contêiner está resumido em [container-smoke.json](evidence/container-smoke.json). A tabela acima registra a etapa inicial, antes dos testes do runtime descritos abaixo.

Foi criado `.env` local com segredos aleatórios e confirmado que o Git o ignora. O PostgreSQL de testes foi publicado temporariamente apenas em `127.0.0.1:55432`; a configuração normal não publica essa porta. O volume de dados foi preservado.

O CI contém jobs para Windows, Ubuntu, PostgreSQL e build/saúde do contêiner. Esses jobs ainda não foram executados por um provedor GitHub Actions nesta sessão. Não há teste de carga, perda/latência de rede ou validação da engine GTA.

## Continuação com protocolo v2 e runtime VIctory

- `cargo fmt --all -- --check`, clippy com `-D warnings` e testes do workspace passaram: 11 testes, incluindo respawn sequenciado, replay, isolamento de salas e rate limit. O teste PostgreSQL separado não foi repetido nessa continuação.
- Dois executáveis `vita-client` contra um servidor nativo temporário em memória observaram dois peers e confirmaram respawn. Ambos encerraram com código zero, e o servidor ficou sem jogadores após desconectar. Relatório: [respawn-smoke.json](evidence/respawn-smoke.json). Credenciais sintéticas, sem leitura de `.env`.
- A imagem Linux do servidor foi recompilada e recriada no Compose. `/v1/status` informou protocolo 2, armazenamento `postgres` e `game_adapter=not_implemented`.
- `scripts/Test-VitaRuntimePair.ps1` passou em 93 verificações sintéticas após correções de gravação do status no PowerShell 5.1, saída textual dos logs, restrição FSR4, seeds privados de pipelines, controle de memória e início roteirizado opcional. Esses testes verificam o launcher com um substituto sintético, sem executar o jogo.
- O jogo real iniciou pelo comando original e chegou a uma cena 3D. Depois, duas instâncias reais foram observadas simultaneamente. A primeira tentativa em 720p falhou em ambas com `FSR_API_DEBUG_ERROR`, que exige `maxUpscaleSize=1920x1080` na configuração Series S examinada. Corrigido o padrão para 1080p e adicionada rejeição antecipada de outras saídas Series S.
- A tentativa seguinte em 1080p avançou à renderização com dois processos vivos, mas apresentou pressão severa de memória e cerca de 0–4 fps durante o carregamento. As duas instâncias foram encerradas pelo agente para repetir com `VICTORY_RESIDENCY=1`, `VICTORY_RESIDENCY_LIMITED=1` e cópias privadas dos caches de pipelines. Esse novo perfil ainda requer validação real.
- O perfil com controle de memória e `-AutoStart` avançou nas duas instâncias até a cena do barco, com minimapa e cerca de 8 fps na amostra posterior ao carregamento. Os processos 7100 e 8040 foram observados vivos; logs confirmaram aplicação da limitação de prefetch sob pressão de commit. Não há teste prolongado ou garantia de desempenho.
- Foi validado controle independente de câmera no PID 7100 pela interface GameInput HLE do VIctory: dois pulsos limitados ao eixo direito X produziram rotação da câmera do alvo; a outra janela preservou a vista anterior. Nenhuma entidade remota foi criada ou sincronizada. Os hooks temporários confirmaram remoção ao terminar. Consulte as evidências em `reverse-engineering.md`.

O respawn `airport` continua simbólico no espaço `simulation`; não foi verificado no mundo do jogo. Duas janelas abertas não comprovam multiplayer. A sincronização de entidades, controle livre e respawn real no aeroporto permanecem pendentes. Evidências e limitações de Frida/Ghidra estão em [reverse-engineering.md](reverse-engineering.md).

Na sessão `20261127T131849580Z-c617d70a63664acdb0b216879da2b0a3`, os dois lançadores encerraram normalmente às 15:51:24 e 15:51:32 UTC, com código 0, após cerca de duas horas e meia. A observação durante a sessão mostrou duas cenas independentes. Ela não validou personagens compartilhados. Uma terceira tentativa REA/Ghidra, com funções alvo semeadas e analisadores caros específicos desativados, também excedeu o prazo de 600.000 ms; resultado em `D:\SKELLETONX\vita-runtime\analysis\scriptstore-seeded.json`. O thread dump desta tentativa apontou `OperandReferenceAnalyzer` durante a importação; nenhuma decompilação de entidade foi obtida.

Nova sessão runtime-only `20261127T160925493Z-a6cd06b6422a42fab53b6484c001a196`, lançada com `-AutoStart`, seeds privados, Series S 1920×1080, controle de memória e portas de renderização já usadas. Às 16:13 UTC, processos `victory.exe` 2908 e 33952 estavam ativos, cada um com working set aproximado de 22–23 GiB. A janela de ambos mostrava renderização a cerca de 3 fps nessa fase. Sessão REA/Frida `a95355bf-4dcb-43bc-b268-62a241c53f65` anexada ao PID 2908, ainda sem novo hook. Nenhum resultado desta sessão prova conexão ao servidor ou entidade remota.

## Auditoria do servidor e protocolo v3 — 27/11/2026

Escopo: servidor, protocolo e persistência para dois clientes na mesma sala. Nenhuma integração com a engine foi feita ou presumida.

Defeitos encontrados e corrigidos:

| Defeito (v2) | Efeito para a ponte futura | Correção (v3) |
| --- | --- | --- |
| Snapshot só tinha `position` e `ack_seq` | Respawn em `(0,0)` sem ter se movido, ou seguido logo de input, era indistinguível de movimento para pares e para o próprio dono | `spawn_epoch` e `respawn_seq` por jogador |
| Jogador inserido no mundo antes do `INSERT` da sessão | Falha do banco podia mostrar aos pares uma entidade que aparecia e sumia | Reserva invisível; ativação só após gravar a sessão |
| Saída inferível apenas por diferença de snapshots | Sem motivo nem sinal explícito de despawn | `player_joined`/`player_left` ordenados antes do snapshot correspondente, com motivo |
| Posição de simulação misturada ao estado de rede | Ponte poderia confundir unidades da simulação com coordenadas de engine | `simulation.position` separado dos campos de rede |
| Erro fatal fechava TCP sem close frame | Clientes não distinguiam erro de queda | `error` seguido de close frame |
| Smoke verificava só a contagem de peers | Isolamento de salas e IDs distintos não eram verificados com executáveis | Terceiro cliente em outra sala; IDs, respawn mútuo e saída verificados |

Já atendido na v2 e mantido com evidência nos testes: IDs gerados pelo servidor por conexão, isolamento de snapshots por sala, sequência estrita compartilhada por input/respawn, rejeição de coordenadas do cliente, rate limit único, remoção após replay e após `shutdown`.

| Verificação executada | Resultado |
| --- | --- |
| `cargo fmt --all -- --check` | Aprovada |
| `cargo clippy --locked --workspace --all-targets -- -D warnings` | Aprovada |
| `cargo test --locked --workspace` | 20 testes aprovados (3 protocolo, 3 contrato `Roster`, 8 mundo, 6 rede com WebSocket real); PostgreSQL ignorado nesse comando |
| Teste `network` repetido 5 vezes | 5/5 aprovados |
| `python -B tools/smoke_network.py --output docs/evidence/respawn-smoke.json` | Aprovado: Alice e Bob na mesma sala com IDs distintos, respawn confirmado por cada um e observado pelo outro, Bob observou saída `quit` de Alice; Carol, em outra sala, nunca viu outro jogador; 0 jogadores e 0 salas após saída |
| `python -B -m unittest discover -s tools -p 'test_*.py'` | 25 executados, 5 ignorados (links simbólicos no Windows) |

O teste de rede novo cobre queda TCP sem close frame (`connection_lost`, sem jogador fantasma), reconexão com o mesmo nome (novo `id` e nova entidade), saída limpa (`quit`), respawn sem mudança de posição observado pelo par, ordem evento→snapshot, isolamento de eventos entre salas e `shutdown`.

Inicialmente não executado: `crates/server/tests/postgres.rs`. O esquema e as instruções SQL não mudaram; apenas a origem Rust da posição final passou a ser `simulation.position`. O PostgreSQL do Compose estava em uso sem porta publicada, e publicá-lo exigiria recriar o contêiner. Após a revisão, a imagem Docker foi recompilada; o endpoint `/v1/status` respondeu `protocol=3` e o contêiner ficou `healthy`. O Compose exibiu um conflito transitório de nome durante a recriação, mas a instância final `vita-server-1` está ativa. Isso não substitui o teste PostgreSQL exclusivo.

Continuação com autorização do usuário:

| Verificação executada | Resultado |
| --- | --- |
| `docker compose up --build -d --wait` | Imagem recompilada; servidor e PostgreSQL saudáveis; `/v1/status` informou protocolo 3, armazenamento `postgres`, `network` e `game` separados, `game.adapter=not_implemented` |
| `cargo test --locked -p vita-server --test postgres -- --ignored` com `TEST_DATABASE_URL` no banco exclusivo `vita_test` (porta publicada temporariamente em `127.0.0.1:55432`) | Aprovado: migrations, ingresso, saída e posição final |
| `cargo test --locked -p vita-server --test network` com o mesmo `TEST_DATABASE_URL` | 6/6 aprovados com PostgreSQL real |
| Dois `vita-client` Windows contra o contêiner Linux, sala `container-v3c`, token lido do `.env` sem exibição | Ambos com código 0, IDs distintos, respawn confirmado por cada um e observado pelo outro, Bob observou saída `quit` de Alice; servidor voltou a 0 jogadores; duas sessões finalizadas no banco `vita` com posição final |
| `docker compose up -d --wait` | Compose restaurado sem publicar o PostgreSQL |

Duas tentativas anteriores contra o contêiner rodaram só Alice, por erro no script de shell, nas salas `container-v3` e `container-v3b`. Essas sessões ficaram gravadas e finalizadas no banco `vita`.

`docs/evidence/respawn-smoke.json` foi substituído pelo relatório v3 (três clientes). O respawn confirmado continua sendo apenas da simulação: `engine_respawn_verified=false` e `airport_engine_coordinates_verified=false`.

## Requisito de pular o tutorial antes do ingresso

O usuário exige que cada cliente do jogo pule o tutorial/primeira missão e apareça no aeroporto antes de ficar visível na sala. A v3 ainda ativa o jogador após persistir a sessão; não espera preparação da engine. Assim, o requisito **não está implementado**. O contrato de ingresso e o critério de aceitação foram acrescentados em `docs/architecture.md` e `docs/roadmap.md`.

Na inspeção somente leitura de 27/11/2026, o arquivo principal `SARC0015…/v2/0` nas duas cópias privadas do par `20261127T160925493Z-a6cd06b6422a42fab53b6484c001a196` tinha o mesmo SHA-256 `45b4423baa264f5bef7197b12491b6a838ecacfc8eae510da14b21a4b7982b26` da origem. Isso demonstra igualdade desses bytes, não interpreta progresso de missão. REA recusou abrir o arquivo como formato binário suportado (`target_unavailable`); não há base para editar flags do save. Falta identificar, com evidência da build, como concluir/pular a missão e como posicionar e confirmar o personagem no aeroporto real.

## Servidor: motivo de saída persistido e limite de sequência — 27/11/2026

- Nova migration `0002_session_end_reason.sql` (LF): coluna `end_reason` com `CHECK`; `0001` intacta. O servidor grava o motivo de cada saída e, na inicialização com PostgreSQL, marca sessões abertas por processo anterior como `server_restart`.
- `seq` limitado a 2^53−1; acima disso o erro é `invalid_sequence` para input e respawn.
- `cargo fmt --all -- --check`, clippy com `-D warnings` e `cargo test --locked --workspace`: aprovados (20 testes; PostgreSQL ignorado nesse comando).
- `postgres.rs` em `vita_test` (porta publicada temporariamente e depois removida): aprovado. Cobre migrations 1 e 2 aplicadas, motivo `connection_lost` gravado, órfã marcada `server_restart` com `disconnected_at` nulo, reconciliação idempotente e rejeição de motivo desconhecido pelo `CHECK`. Testes de rede com o mesmo banco: 6/6.
- `tools/smoke_network.py`: aprovado novamente; relatório regravado.
- A imagem Docker em execução e o banco `vita` do Compose **não** receberam esta alteração: a migration `0002` só será aplicada ao volume de produção quando a imagem for recompilada.

## Servidor: fase de preparação (protocolo v4) — 27/11/2026

Atende ao lado de rede do requisito "pular o tutorial antes do ingresso" registrado acima: depois do `welcome`, o jogador fica reservado e invisível até enviar `ready`. Sem `ready` em `ready_timeout_ms` (padrão 300 s), o servidor recusa com `preparation_timeout`, finaliza a sessão e libera a vaga. O lado do jogo continua **não implementado**: nenhuma ponte observa a engine, e o `ready` do cliente de diagnóstico não indica preparação no GTA (`engine_observed_ready=false` no status e na saída do cliente).

Também foi corrigido um defeito exposto pelo novo fluxo: ao encerrar por erro com dados do cliente ainda não lidos, o Windows enviava RST e o cliente podia perder a mensagem `error`. O servidor agora completa o fechamento do WebSocket, drenando a entrada até o close do cliente por no máximo 1 s.

| Verificação executada | Resultado |
| --- | --- |
| `cargo fmt --all -- --check` | Aprovada |
| `cargo clippy --locked --workspace --all-targets -- -D warnings` | Aprovada |
| `cargo test --locked --workspace` | 21 testes aprovados; o novo teste de rede cobre invisibilidade durante a preparação (sem snapshots nem eventos), `player_joined` após `ready`, `not_ready`, `already_ready`, `preparation_timeout` com vaga liberada e troca do prazo de preparação pelo de inatividade |
| Teste `network` repetido 5 vezes | 5/5 aprovados |
| `postgres.rs` e `network` com `TEST_DATABASE_URL` em `vita_test` (porta publicada temporariamente e depois removida) | Aprovados |
| `python -B tools/smoke_network.py --output docs/evidence/respawn-smoke.json` | Aprovado com protocolo 4; Bob envia `ready` 1 s após o `welcome` |
| `python -B -m unittest discover -s tools -p 'test_*.py'` | Aprovado, 5 ignorados |

A imagem Docker em execução continua na v3 e o banco `vita` não recebeu a migration `0002`; ambos só mudam quando a imagem for recompilada.

## Documentação migrada para a pilha C++/JavaScript/C# — 27/11/2026

`README.md`, `AGENTS.md`, `docs/architecture.md`, `docs/roadmap.md` e `docs/tools-and-agents.md` passaram a descrever o núcleo do servidor em C++, os gamemodes em JavaScript e C# e o cliente em C++, com o Rust como referência em produção até a remoção. Esta etapa alterou só documentação: nenhum build, teste ou execução do servidor C++ foi feito ou registrado aqui. O estado de cada componente ficou como encontrado no repositório: núcleo C++ em construção; `bridge.cpp` ainda fora do `CMakeLists.txt`; dois contratos de gamemode coexistindo; cliente de jogo C++ não iniciado. Os documentos em `native/scripting/` e `clients/diagnostic/`, mantidos pela frente de migração, não foram alterados. O histórico desta página permanece como registro das verificações feitas no servidor Rust.

## Migração concluída: servidor C++, gamemodes JS/C#, remoção do Rust — 27/11/2026

O servidor C++ substituiu o Rust em produção depois de passar nos cenários que o Rust verificava. Toda a verificação usou credenciais sintéticas, exceto a validação final em produção, que leu o token do `.env` sem exibi-lo.

Defeitos encontrados e corrigidos no C++ herdado da outra frente:

| Defeito | Efeito | Correção |
| --- | --- | --- |
| O prazo de 5 s da leitura HTTP continuava no `tcp_stream` após o upgrade | Toda sessão caía cerca de 5 s depois de conectar ("socket was closed due to a timeout"); o smoke de três clientes falhava | `expires_never()` antes de entregar os timeouts ao WebSocket |
| `thread_pool` destruído sem `join()` | Gravações finais de sessão podiam se perder no encerramento | `workers.join()` (e do pool de scripts) antes de sair |
| Prazo de `ready` fixo em 300 s | `preparation_timeout` não testável; status e `welcome` não refletiam configuração | `VITA_READY_TIMEOUT_MS` (100–3 600 000 ms) |
| Mensagem malformada antes de `ready` dava `not_ready` | Divergência do contrato v4 | Valida a forma primeiro (`invalid_message`), depois `not_ready` |
| DDL idempotente sem histórico de migrations | Conflito com bancos criados pelo Rust (SQLx) | Migrations versionadas embutidas, `vita_schema_migrations`, importação de `_sqlx_migrations`, adoção do esquema antigo, bloqueio para versão desconhecida |
| Descrição da migration vazia na geração pelo CMake | Divergência com o histórico SQLx (`description mismatch`) | Grupos da regex copiados antes do próximo `string(REGEX ...)`; build falha com descrição vazia |
| Cada evento de mundo iniciava um processo de gamemode sem limite, no mesmo pool do PostgreSQL | Rajada de respawns podia multiplicar processos e atrasar gravações de sessão | Pool próprio de 2 threads, no máximo 2 notificações em andamento, excedente descartado com log |
| Logs de workers concorrentes intercalados; NOTICE da libpq no stderr; código morto | Ruído e warnings | Uma escrita por linha, notice processor silencioso, remoção (com `-Werror`) |
| Dois contratos de gamemode coexistindo | Ambiguidade | Unificado nos runners (`gamemodes/js`, `gamemodes/csharp/Runner`); exemplos da "bridge v1" removidos |

Testes portados e novos:

| Verificação executada | Resultado |
| --- | --- |
| `docker build --target test .` sem cache das etapas C++ e de teste | Compilação com `-Wall -Wextra -Wpedantic -Werror` |
| CTest: `world` (9 testes portados do mundo Rust) e `roster` (3 testes portados do contrato) | 2/2 aprovados |
| `vita-scripting-smoke`: runners JS e C# reais, falha de saída malformada e timeout | Aprovado |
| `tests/conformance` (11 testes, portados de `network.rs` mais status, handshake, inatividade e cliente C++) | 11/11 aprovados |
| `tests/gamemodes` (`VITA_GAMEMODE=js` e `csharp`: admissão, `join_denied`, eventos no log, rajada de 60 respawns) | 2/2 aprovados |
| `clients/diagnostic/smoke.js` (três clientes Node) | Aprovado |
| `tests/postgres` num PostgreSQL 17 descartável (tmpfs, rede própria) | 5/5: banco novo, histórico SQLx com `0001` e com `0001`+`0002`, esquema antigo sem histórico, versão desconhecida/descrição divergente impede início, `end_reason` (`quit`, `protocol_error`, `shutdown`) e `server_restart` |
| Servidor C++ contra `vita_test` (histórico SQLx real) | `0001` e `0002` importadas como `sqlx`; nada reaplicado |
| `python -B -m unittest discover -s tools -p 'test_*.py'` | Aprovado, 5 ignorados |

Produção (Compose, banco `vita`): antes da troca, histórico SQLx só com `0001`, sem `end_reason`, 6 sessões e nenhuma aberta. Após `docker compose up --build -d --wait` com o `Dockerfile` C++: `/v1/status` com protocolo 4 e `storage=postgres`; log `applied migration 2`; `vita_schema_migrations` com `1|sessions|sqlx` e `2|session end reason|native`. Dois clientes Node no Windows e, depois, dois clientes C++ (rede do Compose) com um cliente Node na mesma sala terminaram com código 0, IDs distintos, respawns confirmados e observados, saídas `quit` observadas; sessões gravadas com `end_reason='quit'`. `docker compose restart server` registrou `VITA native server stopped` e voltou saudável.

Remoção: `crates/`, `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml`, `target/`, `tools/smoke_network.py` e o `Dockerfile` Rust saíram do repositório. O repositório não tinha commits; antes da remoção foi criada a cópia `D:\SKELLETONX\vita-rust-backup-20261127.tar.gz` (32 entradas). Também foram removidos `native/server/smoke.py` (coberto pela conformidade), `compose.native.yaml` (apontava para o `Dockerfile.native`, incorporado ao `Dockerfile`) e o cache `build-native/`.

Limitações: não há teste de carga, perda ou latência; o servidor é construído e testado apenas em Linux; o cliente de jogo C++ tem contrato e cliente de diagnóstico, mas nenhuma ponte com a engine. O respawn continua só na simulação (`engine_coordinates_verified=false`). Os resultados históricos acima desta seção referem-se ao servidor Rust.

## Protocolo v5: retransmissão de pose do motor — 27/11/2026

Aditivo ao v4: `join` aceita `version` 4 ou 5; sessões v5 podem enviar `pose` (`seq` próprio, `position{x,y,z}`, `heading`), validada (finitos, |x|,|y| ≤ 20000, |z| ≤ 5000, |heading| ≤ 360) e contada como atividade; snapshots para v5 incluem `engine` (null ou `{pose_seq, pose}`). `VITA_AIRPORT_ENGINE="x,y,z,heading"` (configuração do operador) é anunciado em `welcome.engine_respawn_point` e aplicado pelo servidor no respawn. Status: `protocols: [4,5]`, `network.engine_pose_relay`, `game.airport_engine_point_configured`; `airport_engine_coordinates_verified` continua false. `Roster` C++ aceita v5.

| Verificação | Resultado |
| --- | --- |
| `docker build --target test .` (C++ `-Werror`, CTest `world` e `roster` com teste v5, smoke de gamemodes, conformidade, gamemodes, smoke de três clientes) | Aprovado; 17/17 testes Node |
| `tests/conformance/engine-pose.test.mjs` isolado no contêiner | 4/4 na versão inicial; a outra frente acrescentou casos (respawn sem aeroporto, saída, atividade, limite de taxa) |

Não houve mudança de persistência; `tests/postgres` não foi executado nesta etapa. A ponte `tools/vita_bridge.py` (protótipo Python, não o `GameAdapter` C++) ainda não foi executada contra dois jogos.

## API C# persistente e protocolo v7 — 29/11/2026

| Verificação | Resultado |
| --- | --- |
| `docker build --target test .` | Aprovado; 42/42 testes Node, CTest 3/3 |
| Gamemode `Sandbox` padrão em `csharp-host`, `VITA_STORAGE=memory` | Entrada, mensagem e encerramento conferidos no contêiner de teste |
| `python -m unittest discover -s tests/bridge` | 41 executados, 1 ignorado, sem falhas |

Atualização do mesmo dia: a ponte passou a v7; host com PostgreSQL 17 descartável conferido (gravação, conflito e contador que continua após reiniciar o servidor). Comandos C# executados num jogo real (teleporte, NPC, veículo, vida, dano não letal): `docs/evidence/csharp-game-api-static-20261129.md`. Não verificado: `native.call` no jogo, dano letal e carga.

## Servidor v7 em produção — 29/11/2026

Autorizado pelo operador. Antes: `pg_dump` em `vita-runtime/backup`, imagem anterior em `vita-server:rollback-20261129`, `docker build --target test` (44/44 na mesma árvore; a nova execução veio do cache), `tests/postgres` 8/8 depois de corrigir `storage.test.mjs:93` (exigia nenhuma migration aplicada; a 0003 é) e ensaio com cópia do banco real em PostgreSQL descartável. Depois de `docker compose up --build -d --wait server`: `protocols [4,5,6,7]`, `storage=postgres`, `applied migration 3`, 55 sessões preservadas, saudável. `VITA_GAMEMODE` e `VITA_POSE_POLICY` nos padrões (none/off).

## UI por script C# — 29/11/2026

| Verificação | Resultado |
| --- | --- |
| `docker build --target test .` | Aprovado; 45/45 testes Node, inclui eventos de UI forjados |
| `python -m unittest discover -s tests/bridge` | 81 executados, 1 ignorado, sem falhas; inclui a sobreposição real fora da tela |
| `UiDemo` → servidor → WebSocket → executor → sobreposição | Telas, atualização, avisos e fechamento sem falhas; motor falso e eventos injetados |

Não verificado: sobreposição acima do GTA VI, clique e teclado físicos, disputa de foco e mouse com o jogo.

## Servidor v7 com aparência de veículo — 29/11/2026

Autorizado pelo operador. `pg_dump` em `vita-runtime/backup/vita-20261129-145316.dump`, imagem anterior em `vita-server:rollback-20261129b`. Árvore conjunta: `docker build --target test` 45/45, `tests/postgres` 8/8. O primeiro `docker compose build` falhou por DNS e um ensaio feito logo depois usou a imagem antiga; foi refeito com a nova (`d51edfbf…`) sobre cópia do banco: nenhuma migration, 63 sessões. Depois de `docker compose up -d --no-build --wait server`: saudável, `network.vehicle_appearance` anunciado, 63 sessões, gamemode none.

## Cliente pelo VIctory-Neo — 29/11/2026

Um cliente aberto pelo VIctory-Neo do VILauncher (`652ec6d`, `play --series-s --dlss off`), RX 7600 XT, perfil isolado `D:\SKELLETONX\vita-runtime\neo1`, seed pós-prólogo. A imagem do título tem o mesmo prefixo `victory-image-b99f876b74d4a77f`; nenhuma ferramenta foi alterada.

| Verificação | Resultado |
| --- | --- |
| `read_player.py` | Leu o ped local no mundo |
| `vita_bridge.py --engine-teleport`, 75 s | `welcome`, teleporte ao aeroporto com erro 0,0 m, `ready_sent`, 1 jogador no servidor |
| `scripts/Start-VitaNeo.ps1 -AttachPid` | Conectou; a segunda chamada foi recusada; posição estável por 80 s |
| Desempenho | 14–23 fps, cerca de 30 GB privados |

Na primeira sessão a posição mudou uns 4 m após o teleporte; causa não determinada (movimento do operador ou do jogo).

Não verificado: a abertura do jogo pelo `Start-VitaNeo.ps1` (a abertura testada usou um script temporário equivalente), segundo cliente, marionetes, veículos, `pad_server`, interface C# e sessão longa.

### Ponto de respawn na pista — 29/11/2026

A pedido do operador, `VITA_AIRPORT_ENGINE=-2600.9,-122.9,4.27,0` no `.env` (antes `-2238.23,-650.92,3.16,0`). Só o serviço `server` foi recriado, com a mesma imagem. A ponte do cliente Neo reconectou sozinha, recebeu o ponto novo e teleportou com erro 0,0 m. Esse ponto já gerou 3 estrelas em ensaio anterior; o terminal, não. Não verificado: pedido de respawn após morte.

## Launcher, entrada aberta e diretório — 29/11/2026

| Verificação | Resultado |
| --- | --- |
| `docker build --target test .` | Aprovado; 54/54 testes Node, com servidor aberto, anúncio e diretório (`tests/conformance/directory.test.mjs`) |
| `python -m unittest discover -s tests/bridge` | 91 executados, 1 ignorado, sem falhas; inclui espera do mundo, entrada sem token e recusas |
| Launcher: `cargo test --locked`, `cargo clippy -D warnings`, `pnpm test:ui`, `pnpm i18n:check` | 196 aprovados e 1 ignorado; sem avisos; 39 aprovados; sem problemas |
| Contêineres descartáveis | Servidor aberto anunciou-se e apareceu no diretório |
| `VITALauncher.exe` em perfil isolado | Listou esse servidor; recusou nickname, endereço e servidor inválidos; abriu e encerrou uma sessão de entrada, sem jogo |
| `vita_bridge.exe` empacotado | PID inexistente: saída 3; processo que não é o jogo: saiu ao fechar a entrada; sobreposição respondeu |
| Compose recriado com `VITA_PUBLIC=1`, autorizado pelo operador | Saudável; entrada sem token aceita em `amigos` e recusada em outra sala; token errado recusado |

Backup do banco e do `.env` em `D:\SKELLETONX\vita-backup-20261129-launcher`; imagem anterior em `vita-server:antes-do-launcher`.

Tentativa do operador com o VIctory-Neo pelo launcher, às 20:00: o preparo de pipelines (`victory warm`) passou de dez minutos, quatro processos `victory.exe` caíram em `amdxc64.dll` e o jogo não abriu. A ponte não chegou a ser iniciada. O launcher passou a mostrar a etapa do preparo.

Não verificado: entrada completa pelo launcher com o jogo aberto, outros projetos além do VIctory-Neo, o instalador, duas máquinas, diretório público e `tests/postgres` nesta árvore.

## Servidor `.exe` com SQLite, sem Docker — 29/11/2026

Decisão do operador. Os registros anteriores deste arquivo que citam Docker e PostgreSQL valem para a árvore da época.

| Verificação | Resultado |
| --- | --- |
| Compilação | MinGW-w64 g++ 16.2, `-Wall -Wextra -Wpedantic -Werror`, Boost 1.90.0, nlohmann/json 3.12.0, SQLite 3.54.1; `vita-server.exe` importa só DLLs do Windows |
| `scripts/Test-Vita.ps1` | CTest 5/5, smoke dos gamemodes, 63/63 testes Node sem nenhum ignorado e smoke de quatro clientes; três execuções completas aprovadas |
| `tests/bridge` | 91 executados, nenhum ignorado; inclui duas pontes sintéticas contra o `vita-server.exe` |
| Host C# persistente no Windows | Coberto pelos mesmos testes (`script-host.test.mjs`); antes só rodava em contêiner |
| Queda abrupta do processo | Banco íntegro e sessão marcada `server_restart` |
| Importação | 70 sessões lidas de uma cópia do volume `vita_postgres_data` (original montado só para leitura); mesmas contagens por `end_reason`; `integrity_check` ok; nenhum estado de gamemode existia |
| `Start-VitaServer.ps1` + `VITALauncher.exe` | Servidor listado pelo diretório e pelo launcher; entrada sem token aceita só em `amigos` |

Defeitos achados e corrigidos na migração: worker Node não encerrava com a entrada aberta; Runner C# escrevia CRLF e na codificação do console; parada pela entrada padrão deixava a espera por sinais pendente; `IsStorageDurable` comparava com `postgres`.

Dump final em `D:\SKELLETONX\vita-backup-20261129-launcher\vita-final.dump`.

Não verificado: outro PC sem as ferramentas de desenvolvimento, Linux, o jogo com este servidor e a execução do CI.

## Protocolo v8, operação e ensaio com dois jogos — 30/11/2026

| Verificação | Resultado |
| --- | --- |
| `scripts/Test-Vita.ps1` | CTest 6/6, smoke dos gamemodes, 83/83 testes Node e smoke de quatro clientes |
| `tests/bridge` | 118 executados; o código nativo de criação e por quadro roda no próprio teste, com funções falsas |
| Launcher | `i18n:check` (730 mensagens, 7 idiomas), `tsc -b` e 39 testes de interface |
| Migration 4 | Aplicada numa cópia do banco real (74 sessões preservadas) |
| Backup e restauração | Cópia feita com jogadores dentro; restaurada com contas e banimentos |
| TLS | Ingresso completo por `wss`, certificado conferido, troca sem reinício, administração não exposta |
| Carga | 128 jogadores falsos em 4 salas: nenhum tick acima de 50 ms, nenhuma queda |
| Atualizador | Aceita o certo; recusa hash errado, caminho malicioso e volta atrás com servidor que não sobe |
| Ponte empacotada | PyInstaller com os módulos novos abre; não ensaiada com o jogo |
| Jogo | [Engenharia reversa](reverse-engineering.md#mundo-compartilhado-30112026) |

**Sessão longa:** dois jogos no mesmo PC, tráfego compartilhado, 58,4 min após `ready`, nenhuma queda, erro ou reconexão; 181 cópias criadas no cliente que não era anfitrião. Encerrada a pedido do operador antes de 1 h. Os personagens ficaram parados, e a ponte era a cópia anterior às últimas correções.

Defeitos achados e corrigidos: `PAUSE_CLOCK` derrubou o jogo; a fila só aceitava carros; a varredura gastava o orçamento nos mesmos carros; `IS_MODEL_A_VEHICLE` sem resposta era tratado como modelo inválido; a ponte saía como `timeout`; mensagens de script chegavam antes do estado a que se referiam; espera de 10 s no fechamento do websocket tornava um teste instável.

Não verificado: duas máquinas, rede real, Linux, CI desta árvore, launcher completo com o jogo, motos/aviões/barcos, efeito visual do vento e jogadores de verdade em quantidade.

## Revisão do v8 e launcher — 01/12/2026

| Verificação | Resultado |
| --- | --- |
| `scripts/Test-Vita.ps1` | CTest 6/6, 85/85 testes Node e smoke de quatro clientes |
| `tests/bridge` | 120/120 |
| `pnpm ci:check` do launcher | Aprovado (tipos, traduções, interface, rustfmt, clippy e testes Rust) |
| `scripts/Build-VitaLauncher.ps1` | `VITALauncher.exe` e instalador sem assinatura; a ponte embutida é a v8 (a anterior era a de 29/11, v7). A ponte abre com `--help`; não ensaiada com o jogo |
| `docs/developers` | Âncoras, links locais e marcação conferidos; três páginas geradas no Edge sem janela |

Defeitos achados na revisão e corrigidos, com teste: outro nickname já registrado do mesmo segredo entrava apesar do banimento; com contas desligadas, banir por id gravava um banimento nunca consultado; dois ingressos simultâneos com o mesmo nickname passavam durante a admissão do script; morte por `SetHealthAsync(0)` mantinha a tarefa da entidade. Corrigido sem teste próprio: a sessão antiga do dono caía antes de o script aceitar a nova.

Não verificado: o jogo, duas máquinas e o CI desta árvore.

## Catálogo de natives — 01/12/2026

| Verificação | Resultado |
| --- | --- |
| Exemplos C# da referência | Os 5.782 gerados compilam e passam pela conferência de tipos do `NativeInfo` |
| Ponte | Codificação, recusas, referências, saídas e trechos nativos cobertos em `tests/bridge/test_engine_api.py` |
| Servidor | `tests/gamemodes/script-host.test.mjs`: argumentos, saídas, `NativeRef`, recusas e resposta de outra forma |
| Jogo | 897 natives executadas, 35 com efeito conferido, 2 quedas explicadas; `NativesDemo` de ponta a ponta ([engenharia reversa](reverse-engineering.md#catálogo-de-natives-01122026)) |
| Páginas | `natives*.html` renderizadas no Edge sem janela, sem erro de script |
| Natives sem nome | Deduções de `native_infer.py` com precisão medida por nomes escondidos; 4.311 das 4.766 receberam ao menos uma; 24 cálculos identificados pelo resultado e 25 funções vazias |

Não verificado: as demais natives, dois jogos e o launcher com natives. O efeito exato da maioria das 4.766 sem nome não foi determinado.
