# Etapas até multiplayer dentro do jogo

## 0. Identidade e runtime — execução inicial observada

Já existe inventário reproduzível, identidade SHA-256 e análise de imports. O alvo Scarlett executou no Windows pelo VIctory em 27/11/2026. Em 29/11/2026, dois processos locais trocaram clones de pedestres e veículos via ponte experimental. Consulte `reverse-engineering.md` para os ensaios e as quedas posteriores. A autenticidade do pacote e a estabilidade para uso prolongado continuam sem comprovação.

## 1. Fundação de rede — implementada como protótipo

Servidor, salas, inputs validados, snapshots a 20 Hz, cliente de diagnóstico e SQLite (até 29/11/2026, PostgreSQL em contêiner Linux). Critério: dois peers reais observarem movimento um do outro, salas não vazarem snapshots, desconexão limpar estado e sessões serem gravadas. Não inclui física GTA e ainda requer testes de carga e de condições adversas.

Protocolo v2: respawn autoritativo sequenciado com destino simbólico `airport`, movimento zerado e replicação para os peers da sala. A origem `(0,0)` continua sendo apenas da simulação; pontos do jogo são configurados separadamente.

Protocolo v3: estado de rede separado do estado da simulação, `spawn_epoch`/`respawn_seq` observáveis por todos os pares, eventos ordenados `player_joined`/`player_left` com motivo, ingresso visível só após gravar a sessão e contrato `Roster`/`GameAdapter` para a ponte. Capacidade de rede, não de jogo.

Protocolo v4: fase de preparação. Após o `welcome` o jogador fica reservado e invisível até `ready`; `preparation_timeout` recusa a entrada e libera a vaga. A ponte Python passou a observar posição estável antes de `ready` nos ensaios locais; o servidor não a verifica independentemente.

Protocolo v5: relay de pose 3D e heading reportados pelo cliente, com sequência própria, limites e isolamento por sala. O servidor oferece ponto de respawn de motor configurável pelo operador. Não valida que a pose veio do jogo nem que o ponto configurado corresponde ao local pretendido. A ponte Python e o seed pós-prólogo foram ensaiados depois; v6 e v7 acrescentaram mensagens, comandos e veículo.

## 1b. Migração da pilha para C++, JavaScript e C# — concluída em 27/11/2026

Decisão de 27/11/2026: núcleo do servidor em C++, gamemodes em JavaScript e C#, cliente em C++. Critério que foi exigido para remover o Rust: o servidor C++ reproduzir, com clientes reais e PostgreSQL de teste exclusivo, todos os cenários já verificados no Rust (salas, isolamento, IDs, fase de preparação, ordem evento→snapshot, respawn, queda abrupta, `MAX_SEQ`, fechamento após erro, `end_reason`/`server_restart`, encerramento), com um mecanismo versionado de migrations compatível com o banco existente e um único contrato de gamemodes. O contrato `Roster`/`GameAdapter` deve ser portado para a biblioteca do cliente C++ com os mesmos testes.

Resultado: todos os critérios cumpridos e registrados em `validation.md`; o Compose passou a executar o servidor C++ sobre o banco existente; o código Rust foi removido do repositório (cópia em `D:\SKELLETONX\vita-rust-backup-20261127.tar.gz`). O cliente de jogo C++ continua dependendo da etapa 2.

## 2. Ponte experimental de engine — demonstrada localmente, incompleta

**Critério de entrada:** o cliente deve sair do prólogo e chegar a um ponto de jogo conferido antes de ficar visível aos demais. O seed pós-prólogo e o teleporte foram demonstrados nesta build, mas a posição de entrada depende do seed, da cena e da configuração. A ponte deve observar posição estável antes de enviar `ready`; o `airport` em `(0,0)` pertence somente à simulação. Um `ready` informado pelo cliente não constitui prova independente para o servidor.

Andamento em 27/11/2026: `-skipToIIS` foi confirmado como flag de linha de comando, mas não sai do prólogo. As URIs `americas://.../startContent` não têm caminho de injeção demonstrado. O caminho recomendado é um seed de save pós-prólogo (detalhes em `reverse-engineering.md`, seção "Pular o prólogo").

**28/11/2026 — prólogo pulado:** seed pós-prólogo gravado pelo próprio jogo (`vita-runtime\seed-pos-prologo\saves`), carregado sem injeção direto no mundo livre. Mecanismo e limites em `reverse-engineering.md`, "Prólogo pulado por save". Pendente: coordenadas do aeroporto (usar `--position` do `edit_jsav.py`, salvar no jogo e adotar como seed), controle do personagem e dois clientes com esse seed.

**29/11/2026:** aeroporto (`-2600.9,-122.9,4.273`), teleporte/respawn pelo `SetPosition` e marionete humana demonstrados com um jogo e um participante sintético. Pendente: dois jogos reais (memória/paginação), atualizar a imagem do servidor para v5, heading e animação da marionete.

**29/11/2026 — dois jogos reais:** dois clientes locais (~25 GB privados e 6–7 FPS cada) entraram na sala `amigos` no terminal (`-2238.23,-650.92,3.16`), com marionete recíproca, movimento replicado nos dois sentidos e desconexão/reconexão sem crash (`scripts/Start-TwoClients.ps1`; evidência em `reverse-engineering.md`, "Dois clientes reais"). O servidor em execução já é v5. Pendente: heading/animação da marionete, seleção de ped (pode vir sentado), clientes em máquinas diferentes.

**29/11/2026 — marionete animada:** a marionete passou a ser movida por tarefas da engine (andar, correr, parar, heading), com animação, e a seleção pega só pedestres andando a pé. Detalhes em `reverse-engineering.md`, "Natives e marionete animada". Pendente: aparência igual à do jogador, atraso ao andar (1,3 m de média a 5–10 FPS), pulo/veículo/combate, clientes em máquinas diferentes.

**29/11/2026 — personagem próprio:** a ponte cria um ped com o modelo do jogador para cada participante e o destrói na saída; não usa mais pedestres de rua. Detalhes em `reverse-engineering.md`, "Criação e remoção de ped". Pendente: roupa atual do jogador (usa a padrão), pulo/veículo/combate, máquinas diferentes, atraso ao andar.

**29/11/2026 — veículos (motorista):** a ponte informa o veículo do jogador (protocolo v7, campo `vehicle` da pose) e o outro cliente cria um carro do mesmo modelo, senta o clone no volante e segue posição e orientação. Validado com dois jogos contra um servidor temporário. Detalhes em `reverse-engineering.md`, "Veículos". Pendente: cor/dano/rodas/luzes, velocidade alta, aviões/barcos/motos, pulo e combate.

**29/11/2026 — passageiro e servidor v7:** os dois jogadores andam no mesmo carro (frente e trás) e trocam de motorista. `vita-server-1` foi recriado com a árvore v7, com autorização do operador. Detalhes em `reverse-engineering.md`, "Passageiro", e `validation.md`.

**29/11/2026 — aparência do veículo e clone morto:** cor, peças e pintura do carro chegam iguais ao outro jogo (campo opcional `spec`); clone morto é recriado. Validado num servidor temporário; `vita-server-1` recriado com `spec` em 29/11/2026, ainda não exercitado nele com os jogos. Detalhes em `reverse-engineering.md`, "Aparência, motor e vida".

**Próximo critério:** repetir entrada, movimento, passageiro, saída e reconexão em duas máquinas; medir latência e perda; verificar limpeza e estabilidade por sessões longas. Investigar as duas quedas registradas após o ensaio de 29/11 antes de tratar a ponte como estável. Portar a integração comprovada para o `GameAdapter` C++ exige validar thread, ciclo de vida e identidade da build; a ponte atual permanece em Python.

## 3. Sincronização jogável — demonstrada num PC; falta repetir em dois

Endurecer a pose 3D, heading, interpolação e animação já experimentados; acrescentar combate, veículos e modelos variados, ownership e relevância espacial. Medir transporte e avaliar QUIC/datagramas. Critério: dois amigos completarem um cenário repetível a pé e de veículo com perda e latência simuladas.

**30/11/2026:** cenário a pé e de carro completado com dois jogos e rede simulada (80±30 ms, 2% de paradas). Combate: arma na mão (32 armas) e dano entre jogadores. Qualquer modelo de ped e de veículo. Posse e relevância por distância. Transporte medido; decisão de ficar em WebSocket. Números em [shared-world.md](shared-world.md#transporte-medido) e [engenharia reversa](reverse-engineering.md#mundo-compartilhado-30112026). Pendente: duas máquinas e dois amigos de verdade, mira e pulo do clone (o disparo é enviado; reproduzi-lo é opcional, sem prova de que nunca fere), roupa atual do jogador, dano visual e luzes do veículo, motos/aviões/barcos entre dois jogos (em um, com participantes sintéticos: piloto da moto cai, altura do avião oscila).

## 3b. Mundo compartilhado — implementado e ensaiado com dois jogos

Pedido do operador em 30/11/2026. Protocolo v8; contrato em [shared-world.md](shared-world.md).

- **Tráfego NPC:** feito — ligar/desligar, densidade e estacionados por sala, limpeza de área; um cliente simula cada veículo e a posse passa a outro se ele sair. Limite: desligar leva cerca de um minuto num lugar cheio; carros de cenário são repostos pelo jogo e removidos de novo; no modo compartilhado não há estacionados.
- **NPCs (pedestres):** feito — densidade; criar, remover, mover e dar tarefas pelo servidor; vida, morte e fuga iguais em todos. Limite: roupa padrão do modelo; pedestres de ambiente do jogo não são sincronizados, só os do servidor.
- **Polícia e nível de procurado:** feito — `game`, `off` e `capped` por sala, seguros contra a restauração do jogo. Limite: policiais já em perseguição não são removidos.
- **Clima:** feito — tipo e transição, medidos. Vento: velocidade e direção, lidas de volta no jogo (10 e 3 pedidos, 10,0 e 3,0 lidos).
- **Hora:** feito — relógio, velocidade e congelamento, iguais para quem entra depois.
- **Objetos no mapa:** feito — criar, mover, remover, ocultar e colisão, conferidos por leitura. Limite: objeto criado é fixo (sem física sincronizada).
- **História concluída (02/12/2026):** feito — `VITA_STORY_COMPLETE=1` no servidor; save gerado por `tools/story_save.py` (codec do ViceForge) e aplicação no jogo aberto pela ponte (`tools/game_story.py`). Com o save: nenhuma missão nem conteúdo de missão ativo durante 5 minutos, 104 missões concluídas e todos os unlocks liberados. Limites: no jogo aberto o grafo de história continua rodando, e a ponte desativa de novo a cada 5 s; uma missão já iniciada não é interrompida; a névoa do mapa não é revelada. Com `VITA_START_SAVE`, o servidor publica o save inicial e o launcher joga sempre por um perfil isolado com ele, nunca pelo save do jogador; com o jogo já aberto, a entrada é recusada (`restart_required`). Nascer no aeroporto pelo save não funcionou; a chegada é pelo teleporte da ponte. Evidência em [engenharia reversa](reverse-engineering.md#história-concluída-02122026).

## 4. Plataforma semelhante ao MTA — quase completa

Contas, autorização por sala, lista de servidores, recursos/gamemodes com isolamento, persistência de personagens, administração e atualizações por build. Critério: criar um gamemode pequeno usando APIs estáveis sem modificar o servidor.

**29/11/2026 — launcher e lista de servidores:** servidor aberto por opção (`VITA_PUBLIC`), diretório que verifica cada servidor (`services/directory`) e launcher com nickname, lista e escolha de projeto. Testado com servidor e diretório reais em contêineres e com testes sintéticos da ponte; a entrada completa pelo launcher com o jogo aberto ainda não foi ensaiada. Pendente: contas, nickname único, banimento, TLS e um diretório público hospedado.

**29/11/2026 — sem Docker:** servidor e diretório passaram a `.exe` para Windows, com SQLite no lugar do PostgreSQL e as sessões importadas. O host C# persistente passou a funcionar no Windows. Pendente: assinatura digital dos programas e atualização automática do servidor.

**30/11/2026:** nickname com dono (segredo por PC, sem senha), nomes em uso, banimento por nickname e por IP, salas com token próprio, administração por HTTP local e `Vita-Admin.ps1`, TLS por `vita-tls.exe`. Gamemode pequeno sobre APIs estáveis: `gamemodes/csharp/WorldDemo`, sem mudar o servidor. Persistência de personagem em `gamemodes/csharp/Characters`. Pendente: diretório público hospedado, assinatura digital, isolamento forte dos gamemodes (são código confiável do operador) e a entrada completa pelo launcher com o jogo aberto.

## 5. Operação pública — parcial

TLS, recuperação de falhas, limites por origem, métricas, backups e restauração, testes de carga, política de recursos e atualização segura. SQLite guarda dados duráveis; snapshots transitórios não devem virar gravações por tick. Critério: teste prolongado com a quantidade de jogadores alvo e recuperação comprovada de falha.

**30/11/2026:** feitos e testados TLS, limites por origem, métricas (`/v1/metrics`), backup consistente com o servidor aberto e restauração, carga com clientes falsos (128 jogadores em 4 salas, sem tick lento nem queda). Sessão contínua com dois jogos e tráfego compartilhado: 58 minutos sem queda nem reconexão, encerrada a pedido do operador (jogadores parados). Também: limites de memória, CPU e processos dos scripts (Windows) e atualização com conferência de hash e volta automática. Pendente: certificado e domínio reais e teste com a quantidade alvo de jogadores de verdade.
