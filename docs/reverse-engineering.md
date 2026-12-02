# Evidências locais e limite de integração

**Leitura em ordem cronológica.** As hipóteses e pendências de 27–28/11 foram superadas, quando indicado, pelos ensaios de 29/11 abaixo. A build de referência é a do SHA-256 registrado na tabela; os RVAs não são transferíveis. A ponte Python demonstrou clones de pedestres e veículos entre dois processos locais, mas houve quedas posteriores sem causa comprovada. A autenticidade do título continua não verificada.

Inspeção inicial de `E:\GTA\GTA` em 27/11/2026, então sem execução ou modificação do binário. A tabela abaixo contém conclusões estáticas; não comprova autenticidade, origem ou integridade contra uma referência oficial. Na continuação do mesmo dia, o título foi executado pelo VIctory no Windows, conforme a seção de runtime abaixo.

| Observação | Evidência | Implicação |
| --- | --- | --- |
| Nome declarado `Grand Theft Auto VI`, versão `1.0.2.1` | `appxmanifest.xml` e `MicrosoftGame.Config` lidos localmente | Declarações do pacote, não autenticação |
| Executável `game_scarlett_master.exe`, `TargetDeviceFamily=Scarlett` | `MicrosoftGame.Config` | Alvo declarado Xbox Series |
| PE32+, AMD64, 120181760 bytes | Parser PE REA e ferramenta local | Arquitetura x64 não implica suporte desktop |
| SHA-256 `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993` | Hash completo do executável por duas inspeções | Identidade local desta build |
| 68 DLLs, 587 imports, nenhum delay import declarado | `inspect_pe_imports` REA, cobertura completa das tabelas | Dependências declaradas; chamadas em runtime não observadas |
| `d3d12_xs.dll`: `D3D12XboxCreateDevice`, `D3D12ConfigureVirtualMemoryX` | Tabela de imports do executável | Dependências específicas do ambiente Xbox |
| `Bink2Scarlett.dll`, `XboxBvhBuilder.dll`, `amd_fidelityfx_loader_xbox.dll` | Imports e inventário | Corroboração do alvo console |
| `gameos.xvd`, arquivos `.rpf` e recursos Xbox | Inventário | Não estabelece que a engine ou arquivos sejam compatíveis com Windows |

A documentação da Microsoft define `TargetDeviceFamily` como a plataforma para a qual o executável foi construído; distingue `Scarlett`, `XboxOne` e `PC`: [Executable Element](https://learn.microsoft.com/en-us/gaming/gdk/docs/reference/system/microsoftgameconfig/elements/microsoftgameconfig-element-executable). A conclusão de que esta instalação é destinada a Xbox é uma inferência que combina essa documentação com os manifests e imports locais.

## Arquivos retidos

- [game-inspection.json](evidence/game-inspection.json): inventário de raiz, hashes de manifests/executável, seções PE e primeiros 16 bytes de cada RPF da raiz. Não contém assets extraídos.
- [rea-installation.json](evidence/rea-installation.json): projeção resumida REA, com parent evidence e limitações. A varredura examinou 150 entradas e 5780 bytes de probes em 17 arquivos; o digest de diretório não é hash de todo o jogo. Não identifica RAGE entre as famílias suportadas pelo detector e isso não determina a ausência de uma engine.
- [rea-pe-imports.json](evidence/rea-pe-imports.json): evidência completa de imports com identidade SHA-256, offsets de arquivo, cobertura e limitações. Esta análise não exige Ghidra e não decompila funções.

O `parent_evidence_id` da inspeção de instalação referencia estado retido na sessão REA original; o arquivo salvo é a projeção recebida, não uma exportação completa desse estado. A evidência de imports está completa no JSON local.

## O que permanece desconhecido

Continuam sem demonstração APIs de modding, compatibilidade com carregamento de plugins, layouts de entidades, natives, ABI de scripts, hooks de tick, funções de spawn/despawn e protocolo multiplayer original. Não há fundamento para copiar offsets de GTA V/FiveM ou MTA.

O runtime VIctory fornece agora um caminho observado de execução Windows para este alvo Scarlett. O próximo passo é identificar funções de tick e entidades para essa build e validar chamadas na thread correta. O servidor Linux continua independente da engine.

Na inspeção inicial não foram tentados alteração de assinaturas, bypass de DRM/anti-cheat, descriptografia ou patch de plataforma. Na execução posterior foi usado o VIctory existente, que cria imagens adaptadas em cache. O VITA não modificou os arquivos originais da instalação.

## Execução observada pelo VIctory — continuação em 27/11/2026

Comando autorizado: `powershell -ExecutionPolicy Bypass -File D:\SKELLETONX\victory-run.ps1 -Exe E:\GTA\GTA\game_scarlett_master.exe`. Runtime: `VIctory-7900XTX\target\diag\victory.exe`, perfil Series X. O SHA-256 do executável original foi recalculado e continua igual ao da tabela. O loader informou BLAKE3 `b99f876b74d4a77f03af5f878223b27bd647b5c35a79d5decd9f716504239e93` e zero imports ausentes.

Processo observado: `victory.exe`, PID 14292, início às 12:46:35 UTC, janela `Americas | VIctory`. A tela de jogador apareceu a 30 fps; após Enter houve carregamento e uma cena 3D com personagens. Durante a introdução foram observados cerca de 2–3 fps, tradução de pipelines e working set de aproximadamente 27 GiB. Isso demonstra execução e renderização, sem validar ainda controle livre ou multiplayer. O cliente foi encerrado normalmente; o log registrou `title suspended; ending the title` às 12:51:17 UTC.

REA/Frida anexou ao mesmo PID e leu os cabeçalhos e seções da imagem mapeada. Evidências: `ev_a06ac4dda6072ba717c9950a66d33e149700591bd1e31b04375480fdbb1499ac`, `ev_3fdcaec38eed756aa5d89b53b3432d19641ac6abe824668b08a089dea58e1a1d` e `ev_04aa0885ef6b62769a22cd0d09e3aebc23e9e8d63418f6309d2b03f9fecab088`. Foram encontrados candidatos de strings relacionados a scripts; nenhuma API de entidades foi identificada. As buscas negativas têm escopo limitado às seções/padrões examinados. A evidência Frida não inclui identidade de artefato própria: a associação com o hash original vem do PID, caminho e log do loader, não de autenticação pelo Frida.

Bundle completo: `D:\SKELLETONX\vita-runtime\analysis\rea-runtime-20261127.json`, fora do repositório. A sessão Frida foi fechada antes do encerramento do jogo. O probe reutilizável `tools/research/probe_runtime.js` seleciona o nome exato do módulo adaptado e só lê memória. Foi reutilizado com sucesso no PID 32760, evidência `ev_6c08907b802f58e9b0b8a100dcacba7ac3f08b8e82236fcb2b5c0aec8a5dbf23`.

O código-fonte local de `victory-hle/src/modules/xnetworking.rs` fornece conectividade offline e `xuser.rs` fornece um usuário local. O VITA não possui ponte com esse runtime. Iniciar o servidor ou abrir duas janelas não conecta personagens automaticamente.

Ghidra 12.1.2 foi encontrado e iniciado via REA CLI. A primeira importação excedeu o prazo de 330 segundos, sem resultado completo e sem OutOfMemoryError confirmado. A ferramenta recomendou ampliar `REA_GHIDRA_STARTUP_TIMEOUT_MS`; uma nova tentativa foi iniciada com 1.800.000 ms. Não se deve tratar essa análise pendente como identificação de natives.

## Candidatos de armazenamento de scripts

Build original SHA-256: `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993`. Os RVAs abaixo são observações/candidatos desta build, sem contrato de chamada validado.

| Candidato | Evidência e limite |
| --- | --- |
| String `ScriptStore`, RVA `0x67820c5` | Probe REA/Frida; uma ocorrência em `.rdata` |
| Referência RIP-relative em `0x5cd9bac`; função `0x5cd9ba0` | `ev_75b31ee9b5d4549655545042f737892c948243d71f54bee44636c57eb415b7d3` e `ev_553ecfb011106ccbcf73b6f6346c16d8b6a0e60b88093183b7adeb7d43d1da01`; busca cobre somente formas LEA com REX 48/4c, limites obtidos de `.pdata` |
| Estrutura global candidata em RVA `0x9dd7bc8` | Endereço derivado de LEA; contém o rótulo, metadados e ponteiros. A vtable observada depois da inicialização é `0x6309050` (`ev_5e32760be3a3b5f982d6d991fa8ac73eb8e6be2ecf7645d3c3f2755b3045af04`) |
| Métodos candidatos `0x2994200`, `0x2994320`, `0x2994aa0`, `0x2994b10` | Desmontagem limitada em `ev_7284b212133561f61f1eb542d67bf53554d95a5419adb10e3d41f62f434e1e55`. São candidatos relacionados ao armazenamento, sem identificação como VM, tick ou spawn |
| Pool candidato em estrutura +`0x38`, stride +`0x40`, capacidade +`0x44`, ocupação +`0x48` | Inferência baseada no método de alocação e leitura em runtime: stride 56, capacidade 1100, ocupação 746. Na amostra, nenhum slot tinha ponteiro não nulo em +8. Isso não demonstra ausência de scripts ativos; o layout de programas continua desconhecido (`ev_141c2d4824886d5627099cfe914328196d4ae695f1eb4d8f9124a5d3497ee109`, `ev_e501575e5de915959100218f5dc40090bf469120f576992120406bec4605e7cf`) |

Bundles externos: `rea-scriptstore-20261127.json` e `rea-scriptstore-extended-20261127.json`, em `D:\SKELLETONX\vita-runtime\analysis`. Nenhuma função candidata foi chamada, nem houve escrita de entidades.

Amostras de threads/backtrace localizaram a thread fornecida pelo runtime como `title-main` e endereços candidatos em seu caminho de espera/frame. Não estabelecem qual função é o game tick ou a thread correta para spawn. Bundle externo `rea-frame-candidates-20261127.json`, evidência `ev_63b804abd6ef0e1660cb3d4020ff74ee55cf6a920fbca8d347a417b267c8d901`. Contextos e pilhas podem mudar durante a observação.

Às 13:12 UTC a análise Ghidra estendida continuava viva e executava `DecompilerSwitchAnalyzer`, conforme thread dump do processo Java. Foi iniciada uma análise focada separada de `0x142994320`, desabilitando `Non-Returning Functions - Discovered` e `Decompiler Switch Analysis`, controles recomendados pela recuperação do REA. Seu resultado terá cobertura diferente da análise padrão; não substitui descoberta completa de switches ou funções sem retorno.

As duas importações terminaram por `provider_timeout`: 1.800 segundos na padrão e 600 na focada. Nenhum pseudocódigo foi retornado. O thread dump da focada mostrou custo em `EntryPointAnalyzer`, mesmo com os dois outros analyzers desabilitados. Nova tentativa usa sementes explícitas para os métodos já observados (`focused-seeds.tsv`) e desabilita também `Disassemble Entry Points`. A busca será parcial por construção. Resultados permanecem fora do repositório; as tentativas anteriores não devem ser repetidas sem mudança de estratégia.

## Atualização dos temporizadores — probe em runtime

O código local `VIctory-7900XTX/crates/victory-loader/src/frame_rate.rs` fornece a hipótese de que RVA `0x22264d0` atualiza os temporizadores. REA/Frida conferiu a entrada e os dados em `ev_bc681063fe9cb4b905a75d77f1c3516762d558ea72bdd61aef44e169bbf5a8fb`. O probe `tools/research/probe_simulation_tick.js` observou 20 entradas e 20 retornos em 6.038 ms no PID 7100, todos na thread 19800. O contador de frames do temporizador avançou de 1088 para 1104 entre a primeira e a última amostra; os tempos também avançaram. A pilha incluiu retorno em RVA `0x8126cb`.

Evidência `ev_eba288f2e99e76e98693e389bb8b301185819539f42e3ab97075d71339ced372`; bundle `D:\SKELLETONX\vita-runtime\analysis\rea-simulation-tick-20261127.json`. O probe instalou um trampoline temporário de observação e confirmou `hook_detached=true` ao terminar. Não chamou APIs da engine nem modificou entidades. Isso é evidência de chamadas/temporização, ainda insuficiente para afirmar segurança de spawn, leitura de jogador ou aplicação de snapshots nessa thread.

Uma busca heurística por constantes de 64 bits junto de ponteiros de código produziu candidatos de registro em RVAs `0x1bd51b0` e `0x1c9b050`. A desmontagem mostrou tabelas/containers, mas não identificou nomes, assinatura de natives ou relação com entidades. Não usar como API. Bundle externo `rea-registration-candidates-20261127.json`; evidências `ev_88b3caae5926905751a7bc4c0d247d68a23266d23f4a7b6a4e9d36c53f5378c6`, `ev_b4c0da1392f186cd23c25540e7ed97768701a203eaedebd633d0c21f95afe8ba` e `ev_f721db093b84200f4fec6aed76cfbb4b9a60dea0daf855f1ba943dd6a18602e0`.

Uma busca estática adicional por nomes encontrou `CEntity` e `CVehicle` apenas uma vez cada, como parte de strings maiores; `CPed`, `PedFactory`, `EntityPool`, `CreatePed` e `SpawnPed` não foram encontrados nesse recorte. Isso não demonstra ausência das rotinas. O próximo passo de engenharia reversa é identificar leitores das tabelas candidatas e provar se alguma resolve chamadas de script, antes de atribuir qualquer entrada a criação de entidade.

## Interface GameInput do runtime — controle independente observado

O import `GameInput.dll`, ordinal 1, usa IAT RVA `0x6793f10` na evidência de imports da build. Em runtime esse slot apontou para `victory.exe`, e não para uma função GTA desconhecida. Foram usadas as assinaturas do código-fonte local `victory-hle/src/modules/gameinput.rs`: factory `GameInputCreate`, `INPUT.current_reading` em vtable +`0x20`, `READING.gamepad_state` em +`0xb0` e `reading_release` em +`0x10`. `PadState` é `repr(C)`, com `u32 buttons` e seis `f32`, total de 28 bytes. São offsets dessa interface HLE fornecida pelo VIctory, sem hipótese de ABI de entidades GTA.

No PID 7100 a factory retornou sucesso, uma leitura de tipo `0x40000` foi obtida e seu estado foi lido; a referência foi liberada. Evidência `ev_a13319a53cd2b99e413016c2a6c14aff0aacc7554f694b02a3f87275d8fedf3d`.

`tools/research/probe_gamepad_control.js` modifica somente `right_x` no buffer de saída da função HLE, para `0.65` durante até 1.200 ms, e remove o hook após quatro segundos. Não altera a vtable nem a leitura armazenada, não chama natives GTA e não injeta teclas no Windows. A primeira execução modificou 10 de 32 leituras observadas; a segunda, 10 de 31. Em ambas foi confirmado `hook_detached=true`. A segunda execução já testa apenas o byte AL do retorno `bool`, conforme ABI.

Antes e depois do segundo pulso, foi observada rotação adicional da câmera no cliente alvo, enquanto o outro manteve a vista anterior. A cena do barco e o minimapa estavam visíveis nas duas janelas, em torno de 8 fps nessa amostra. Essa verificação demonstra resposta independente de câmera através do HLE; não demonstra leitura de posição, controle de personagem a pé, criação de entidades ou conexão ao servidor VITA.

Evidências `ev_a012ad4f12e13b5e0ec1f44abcbf30ebd3fb27ff21bf2ebbccc1b06486c19048` e `ev_b7f2def290564756f265666993adf584141fd982861923a6583c0300668a1987`. Bundle completo externo: `D:\SKELLETONX\vita-runtime\analysis\rea-gameinput-control-20261127.json`. Sessão de runtime: `20261127T131849580Z-c617d70a63664acdb0b216879da2b0a3`.

## Consulta de descritores e callback indireto

A inspeção estática focada em `docs/evidence/entity-api-static-codex-20261127.md` rastreou o registro no RVA `0x1bd51b0`, a consulta `0x15294f0` e um consumidor que copia o descritor de 32 bytes e chama seu campo +`0x10` em `0x1eddf9d`. Esse campo corresponde ao ponteiro inserido pelo produtor em objeto+`0x8838`+índice*32. Há uma cadeia de chamada indireta comprovada no código, mas a semântica do callback e sua relação com scripts ou entidades continuam desconhecidas.

Na sessão runtime-only `20261127T160925493Z-a6cd06b6422a42fab53b6484c001a196`, REA/Frida confirmou a instrução `call qword ptr [rcx + 0x10]` no RVA `0x1eddf9d` (`ev_b3f9ad44ba8809968bbb30a37d5d0524631ac08edd0e5a626aadde54ceb2c50b`). A instrumentação direta no meio da função falhou sem instalar hook (`ev_1f76ad1b019a162de1dedb7b9ad5472a3e266c1c184fe999f4dba6897ac71a13`). Em seguida, `tools/research/probe_descriptor_dispatch.js` observou por oito segundos as entradas de quatro callbacks de registro já identificadas nos RVAs `0x4488cb0`, `0x4488e30`, `0x4488fe0`, `0x4489190`: zero chamadas nessa janela, hooks removidos (`ev_976ebf397b0849a78a9f20f2cd0ef8fa759c80b4f8a8310b87e8069cfe9446fc`). Uma janela negativa e quatro entradas não demonstram ausência de despacho em outros momentos ou funções. Bundle externo completo: `D:\SKELLETONX\vita-runtime\analysis\rea-descriptor-callback-20261127.json`.

## Primeira missão e pacote de scripts

O diretório do título contém `pack/story000/story000_script.rpf` (78.023.728 bytes), candidato nominal para investigação da primeira etapa da história. REA recusou a abertura como formato binário suportado (`target_unavailable`), portanto não forneceu inventário de scripts. A ferramenta local preexistente `xcl rpf` examinou o pacote somente para leitura: reconheceu cinco cabeçalhos RPF9, não encontrou registros com nomes legíveis e informou indicador de tabela de conteúdo criptografada. Isso limita o inventário, não estabelece qual script implementa o tutorial nem autoriza inventar um comando de skip. O runtime VIctory apenas expõe armazenamento XGameSave em `victory-hle/src/modules/xgamesave.rs`; esse código descreve o contêiner de saves, não os campos de progresso do jogo. Nenhum save, pacote ou executável original foi modificado.

## Pular o prólogo — investigação inicial (27/11/2026, item 1 da etapa 2)

Build SHA-256 `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993`. RVAs desta build. Desmontagem estática local (`pefile` + Capstone, limites por `.pdata`), confirmada em runtime por REA/Frida onde indicado. Nenhum save, pacote ou executável original foi modificado.

**Saves seed.** Em `victory-data\data\7952987A\saves`, o contêiner `SARC0015` (26/11) tem cabeçalho `ASAV` com título UTF-16 `(Salvamento automático) Prólogo`; o corpo (256.752 bytes) tem entropia 7,999 bits/byte, portanto cifrado ou comprimido. `Player` (2.012 bytes) é perfil, não progresso. Não existe seed posterior ao prólogo; edição direta do progresso não é viável sem decifrar o formato.

**Parâmetro `-skipToIIS`.**
- `0x2216220` recebe `argc/argv`, guarda-os em `0x71b6358`/`0x71b6360` e, se `argc >= 2` e `strncmp(argv[1], "-skipToIIS", 10) == 0` (import `api-ms-win-crt-string-l1-1-0!strncmp`, IAT `0x6794840`), grava 1 no byte `0x74fc238`. Só `argv[1]` é examinado.
- Leitores únicos do byte: `0x2348f72` e `0x2348fd2`, na função `0x2348ed0` (slot 7 das vtables `0x61b42b0` e `0x61bd3c0`; sem RTTI). Com a flag e o bit `+0x7c` do objeto, chamam `0x198bb60(handle +0x70, 100.0f)` (constante `0x6159c58`). A semântica desse objeto/chamada não foi identificada.
- O VIctory repassa argumentos ao título após `--` (`victory run <exe> --execute -- -skipToIIS`, `victory-hle/src/modules/kernel.rs`). Os launchers `victory-run.ps1` e `Start-VitaRuntimePair.ps1` ainda não repassam.
- Execução de teste: um cliente, perfil isolado copiado do seed, Series S 1920×1080, `VICTORY_KEYS` de AutoStart, sessão `D:\SKELLETONX\vita-runtime\skiptoiis-20261127T233943Z`. O log registrou `the title's arguments args=["-skipToIIS"]`. REA/Frida (PID 5824, somente leitura) leu `argc=2`, `argv[1]="-skipToIIS"`, flag `0x74fc238 = 1` e os bytes do `lea` em `0x2216265` iguais aos do arquivo (`ev_456804a39c0d6b8888ce21e3c7c892f6e05cdab3dfa924aad0f5837cc5dd1b05`; associação ao hash via nome do módulo adaptado `victory-image-b99f876b74d4a77f`, não autenticada pelo Frida).
- Resultado observado: aos 240 s o cliente mostrava a mesma cena do barco com minimapa vista nas execuções sem a flag. **`-skipToIIS` não leva para fora do prólogo.** Sem uma linha de base cronometrada nas mesmas condições, não se pode afirmar se encurta alguma cinemática.

**URIs de ativação `americas://`.**
- `0x2afd3e0` monta `americas://%s/startContent?MODE=%s`, acrescentando `&NEWGAME` e `#Code`; o segundo `%s` é `Current` quando o 4º argumento é verdadeiro.
- `0x1b6b6b0` (inicialização de modo, string `DefaultGameMode`) monta `americas://Story000/startContent?MODE=Current`, com `&NEWGAME` quando o byte `+0x1b1` do objeto é 0, e o analisa em `0x2930890`. Esse parser aceita somente as seis URIs `Story000`/`Current` × `MODE=Story000|Current` × `NEWGAME` (comparação em `0x2930c9d`–`0x2930d1d`) e devolve um hash de modo que segue para `0x2afc890`.
- `0x2930890` tem outros chamadores (`0x2931829`, `0x2931d3b`, `0x323d962`, `0x323da50`), não rastreados. Nenhum import de convite/ativação do GDK aparece na IAT, e o VIctory não implementa ativação por protocolo. Não há caminho demonstrado para injetar `americas://Current/...`, nem prova de que `Current` signifique pós-prólogo.

**Conclusão.** Não há, até aqui, mecanismo verificado para pular o prólogo nesta build. O caminho de menor risco, sem patch nem escrita em memória, é baseado em save: concluir o prólogo uma vez num perfil isolado (manualmente ou com o controle HLE já demonstrado), guardar esse save como seed e copiá-lo para cada cliente pelo `Start-VitaRuntimePair.ps1`. A ponte continua obrigada a observar o estado do jogo antes de enviar `ready`.

## Ponte de jogo: leitura, marionete, conteúdo e VM de scripts (27/11/2026, noite)

Build SHA-256 `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993`; RVAs desta build. Desmontagem estática local (`pefile` + Capstone, limites por `.pdata`) e leitura/escrita externa (`ReadProcessMemory`/`WriteProcessMemory`) no perfil isolado `vita-runtime\prologue-profile`. Ferramentas: `tools/read_player.py`, `tools/research/puppet_test.py`, `tools/vita_bridge.py`.

**Relatório de falha do título.** Uma falha (causada por desanexar hooks Frida repetidamente durante `GameInputCreate`; `frida-agent.dll+0x133f56` chamou `0x0`) gerou `data\7952987A\temp\victory-*.crash.log` com seções SYSTEM/MISSION/SCRIPT/PLAYER/POOLS. O envio a `submit.backtrace.io` foi bloqueado pelo VIctory. As strings das seções são decifradas na pilha (XOR/adição com chave decrescente); `0x2228290` monta o corpo e cada seção lê blocos de cache estáticos.

**Posição do jogador (verificada).**
- `0x88b5e0` atualiza o cache PLAYER: lê o ponteiro global **RVA `0xab56e38`** (ped local), o vetor em **`ped+0x70`**, converte com `0x4dc3790` e grava em RVA `0x7446540` (x,y,z) e `0x7446530` (carimbo). O formato decifrado é `Position: <%f, %f, %f> [T:%I64u]`.
- `ped+0x70` guarda x, y, z locais em float e, no 4.º dword, dois int16 de setor; `mundo = local + setor × (32, 32, 0)` (constante RVA `0x6159c90`).
- Leitura externa conferida: a posição decodificada coincidiu exatamente com o cache do jogo em várias amostras, inclusive após movimento (`(-1739.3,-4256.4,2.5)` → `(-1740.267,-4352.854,1.719)`).
- Rotação em `ped+0x40/+0x50/+0x60` (o 4.º float de cada linha guarda outro dado e deve ser preservado).

**[CORRIGIDO 29/11/2026: este é o pool de VEÍCULOS (cap. 700); o de peds é `0xabb6918`, cap. 600.] Pool antes tido como de peds.** Global RVA `0xabbe8c8` (layout lido em `0x5404380`): `+0` base, `+8` stride, `+0xc` capacidade, `+0x28` flags u32 por slot, `+0x30` máscara; slot ocupado quando `(flags & máscara) == máscara`. Contagens coerentes com o relatório (56–89 peds).

**Marionete (verificado visualmente).** Escrever `ped+0x70` de um ped não-jogador o moveu na tela para a posição escrita (passageiro do barco arrastado para a água em frente ao jogador). Efeito colateral observado: o barco virou ao remover à força um ped preso a assento por script; a ponte escolhe peds a mais de 40 m do jogador. Limitações: modelo aleatório, IA do ped não é desativada, sem animação sincronizada.

**Jogador local não teleporta só por `+0x70`.** Para o jogador, `ped+0x70` é reescrito a cada quadro. Cópias encontradas: `[ped+0x38]+0x80` e `[ped+0x28]+0x190` (mesmo formato compactado), `[ped+0x38]+0x90` e `[ped+0xf0]+0` (coordenadas de mundo). Escrevê-las juntas também não fixou o teleporte enquanto o script da missão mantinha o jogador no barco. Teleporte do jogador continua não demonstrado.

**Gerenciador de conteúdo.** Global RVA `0xaae3b70`; `0x2afc890(this, hash, newgame, …)` seleciona conteúdo por hash numa tabela (grupos de 16, entradas 0x28 bytes, `[this+0x30]` grupos, `[this+0x38]` base, `[this+0x40]` atual). Em runtime há **dois** conteúdos: `DefaultGameMode` (`0x31b22b23`) e `Story000` (`0x5b5eeffe` = joaat). `0x1b6b6b0` substitui hashes desconhecidos por `basic` (`0xff2e93e0`), que não está registrado. Não há modo de mundo livre separado selecionável no boot: o prólogo é estado interno do Story000.

**Missões ativas.** Array global RVA `0x7bc47c0` (contagem `0x7bc47b8`, entradas 0x20). A entrada ativa continha a missão `0x03da4607` (mesmo hash do relatório) e o estágio atual; `0x553e600` a localiza e `0x1a3f8a0` copia para o cache MISSION.

**VM de scripts.** Registro de threads: tabela de endereçamento aberto com capacidade em RVA `0x98c1840` e base em `0x98c1848` (entradas 16 bytes `{id, …, thread*}`; `0x4f61f30`). `thread+0x270` → programa; `programa+0x10` = hash. Em runtime: thread 7 = `Story000`; thread 31 = `0x72e73a29` (script da missão); ~28 threads de `0xb407af85`. Cabeçalho do programa: `+0xb8` = (n.º de natives, tamanho do código) — 166/372060 no Story000, 656/544593 na missão; `+0xb0` = array de **hashes de 64 bits** das natives; `+0xe8` = código com aparência de alta entropia. Os hashes não aparecem como constantes no executável. Nenhum handler de native foi associado ainda.

**Conclusão parcial sobre pular o prólogo.** `-skipToIIS`, URIs `americas://` e seleção de conteúdo não pulam o prólogo. O progresso está no estado dos scripts do Story000, cujo bytecode parece protegido em memória. "Pular checkpoint" (após falha) é o único avanço nativo demonstrado. Próximo passo de engenharia reversa: o despachante da VM e o carregador que resolve os hashes de natives.

### Continuação: busca do interpretador e do formato do save (27/11/2026, noite)

- `MemoryAccessMonitor` (REA/Frida, sessão única, sem escrita) nas páginas do programa Story000 capturou apenas acessos do coletor/gerenciador de heap (`0x1c3760`, varredura de bits de marcação) e de um método do `ScriptStore` (`0x1fba200`, via `.rdata 0x63090e8`), não do interpretador.
- Candidatas estruturais a interpretador descartadas por inspeção: `0x1f128f0` (falso positivo de desalinhamento), `0x61d090` (switch de 167 eventos com cálculo de distância), tabela de 1.114 ponteiros em `0x678f688` (inicializadores estáticos C++).
- Fluxo `thread+0x270 → programa+{0xe8,0xb0,0xb8,0xa8}` não aparece em nenhuma função: o interpretador mantém contexto próprio. Os objetos de thread não mudaram durante a cinemática de abertura (scripts em espera); a observação precisa ocorrer em gameplay.
- Amostragem de PC: a versão com `Process.enumerateThreads` do Frida derrubou o jogo dentro de `frida-agent.dll` (`0xc0000409`); substituída por `tools/research/sample_pcs.py` (externa: `SuspendThread`/`GetThreadContext`/`ResumeThread`, sem injeção). Em cinemática, só 196 amostras caíram no título; insuficiente para localizar a VM.
- Save: cabeçalho `ASAV` v2 é criado em `0x5848280` (zera 0x168 bytes; chamadores `0x1a5e1c0`, `0x28d0f40`). A IAT só importa `BCryptGenRandom`/abrir/fechar provedor; não há instruções AES-NI (nem VEX) no executável. A cifragem do corpo é implementação própria, ainda não localizada.
- Falhas do jogo causadas pelas ferramentas nesta sessão: duas, ambas dentro do `frida-agent.dll`, ambas no perfil isolado. Prática adotada: uma sessão Frida longa e, quando possível, leitura externa sem injeção.

### Interpretador da VM de scripts localizado (27/11/2026, noite)

Método: `tools/research/watch_script_code.py` (REA/Frida `MemoryAccessMonitor` nas páginas de bytecode dos programas, sessão única) registrou, no primeiro ciclo, leituras de bytecode por `0x3de23b3`, `0x3de1082` e `0x3de9625`. O segundo ciclo derrubou o jogo (proteção de página em código muito acessado); o resultado foi confirmado estaticamente.

- **`0x3de2550` (30.299 bytes) é o interpretador.** `0x3de2390` empilha um quadro de chamada (`ip = [programa+0xe8] + deslocamento`; quadros de 0x38 bytes em `[ctx+0x48]`); `[ctx+0x90]` é o ponteiro da pilha de valores; `[ctx+0x10]` é flag de execução.
- **Opcode:** palavra de 16 bits em `ip`; despacho `jmp [0x6553900 + ((op * 0x3315) & 0xffff) * 8]`. A tabela (65.536 entradas, `.rdata`) contém 530 opcodes válidos apontando para **487 handlers** dentro do interpretador; as demais entradas são iscas (valores pequenos ou endereços de stubs).
- **Operandos:** 8 bytes em `ip+2`; `operando[i] = ((bruto[i] XOR K[i]) * 0x6d) mod 256`, `K = 85 94 a7 b6 c1 d0 e3 f2` (constantes `0x6178ee0`, `0x615957c`, `0x615c660`).
- **Chamada de native** (handler em `0x3de7411`): `handler = dword(operando[0..3]) + [RVA 0x98c1810]`; `operando[4]` = n.º de argumentos, `operando[5]` = n.º de retornos; contexto `{args = pilha − n*8, retorno, n_args, n_ret}` passado em `rcx`; o IP corrente é gravado em TLS antes da chamada. A base global é calculada condicionalmente durante a inicialização do programa em `0x1c18379`–`0x1c1839d` (reprodução em `tools/research/inspect_native_dispatch.py`). **Hipótese ainda não comprovada:** o carregador resolve os hashes de 64 bits (`programa+0xb0`) e grava os deslocamentos no bytecode. Não foi visto array de handlers no heap (varredura `tools/research/find_native_tables.py`: 0 sequências); isso não prova ausência de outra tabela ou mecanismo.
- **Globais dos scripts:** região de 2 MB em `[RVA 0xabce178]`; após cada escrita o interpretador confere o intervalo e marca o bitmap de páginas sujas `[RVA 0xabce1f8]` (1 byte por 512 bytes). Outra região de 16 MB em `[RVA 0xabce1e8]` tem verificação análoga (`0x53c7fe0`). Tabela de descritores de 136 bytes em RVA `0xabc3cb0`, indexada por operando.
- `[thread+0x240]` → `0x29d1600` é um callback de referência de objeto (repassa a `0x1fbae60`), não de escrita em globais.

Próximo passo em andamento: `tools/research/globals_watch.py` lê o bloco de globais externamente a cada 5 s (sem injeção) e correlaciona as alterações com o hash de missão/estágio ativo, para identificar as variáveis de progresso do prólogo.

### Save: autenticação e cifragem (27/11/2026, fim da sessão)

- Leitura rastreada pela HLE do VIctory (`tools/research/trace_save_load.py`; RVAs no `victory.exe` diag via PDB/dbghelp: `read_result` 0x1cb2e0, `read_blobs` 0x1ca460). O título lê "Save Game Header" (0x128 bytes) e "Save Game Data"; o save da história (256.752 bytes) foi lido ~6 min após a partida.
- Gerenciadores de save: array de slots RVA `0x79f7858` (passo 0x7f0); API por thunks `0x28d4910..0x28d49a0` (`0x28d4950` = carga num buffer do chamador). Leitura: `0x28d3410` valida cabeçalho (versão 6, tamanho, checksum `0x4dd1900`), interpreta os 0x170 bytes em claro (`0x28d0450`) e copia o blob para `[slot+0x650]`.
- **MAC**: objeto `[RVA 0x79f7530]`; método +0x38 (`0x28d4480`) assina e +0x40 (`0x28d4530`) verifica `dados[0:tamanho−0x20]` contra os 32 bytes finais, com biblioteca white-box (`0x56037a0/0x5603940/0x56039c0`, sucesso `0x21a4eec3`, chave 5). Confirmado por oráculo (`tools/research/save_oracle.py`): verificação aceita o autosave do Prólogo; nenhum byte é alterado (não é cifragem).
- **Cifragem do corpo**: não usa essa biblioteca. Há AES em software (Te0 RVA `0x5fc1b20`, S-box inversa `0x5fc3b50`; bloco cifra `0x21612ed`, decifra `0x216200a`), com chamadores atrás de fluxo ofuscado. Em andamento: `tools/research/trace_aes.py` registra chamadores e chaves de rodada da decifra de bloco durante a carga do save. Após a carga, os buffers do save em memória já estão reaproveitados pela desserialização (nomes parciais: `…leVariables`, `…erCharacter`, `…ptTutorials`, `…ptUGCPhotos`).
- Ferramentas que derrubaram o jogo: desanexar hooks do gamepad HLE durante uso (`frida-agent+0x133f56`) e `MemoryAccessMonitor` repetido em páginas de bytecode. `tools/pad_server.py` mantém uma sessão de gamepad única sem desanexar.

### Continuação do rastreador AES (28/11/2026)

`tools/research/trace_aes.py` encerrava logo depois de `ready` porque `os.kill(pid, 0)` não testa a existência de um processo no Windows. Foi substituído por `OpenProcess(SYNCHRONIZE)` e `WaitForSingleObject`; a compilação de sintaxe passou. No perfil isolado, o hook foi instalado no PID 10196 durante a inicialização e permaneceu por aproximadamente seis minutos, até o jogador aparecer no barco. Os relatórios periódicos de `D:\SKELLETONX\vita-runtime\analysis\aes-trace-10196.jsonl` registraram zero chamadas a `0x216200a`. A leitura externa encontrou o ped local, mas esta execução não registrou diretamente o instante em que o blob do save foi carregado. Portanto, a função continua sendo uma decifra AES de bloco identificada estaticamente, porém **não há evidência de que decifre o save**. Nenhuma chave foi capturada ou save modificado.

`tools/vita_bridge.py` agora exige que o jogador permaneça a menos de 3 m do destino por seis amostras espaçadas de 0,5 s antes de enviar `ready`, pois o script da missão já reverteu teleporte de uma única amostra. A verificação `python -m py_compile` passou; teleporte sustentado e teste com dois clientes permanecem pendentes.

### Caminho real da carga do progresso (28/11/2026)

Build original SHA-256 `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993`; perfil isolado `vita-runtime\prologue-profile`. Artefatos de runtime fora do repositório em `vita-runtime\analysis\save-path-30900.jsonl`, `save-access-16404b\trace.jsonl`, `save-consumer-4716.jsonl`, `save-consumer-8392.jsonl` e `save-transform-probe-body.bin`.

- `tools/research/trace_save_path.py` acompanhou duas cargas de `Save Game Data` (256.752 bytes) pela HLE `victory.exe` `read_result` (RVA `0x1cb2e0`). O título entrou em `0x28d3410`, validou o cabeçalho via `0x28d0450` e chamou `0x28d4530` para conferir o MAC. A rotina AES de bloco `0x216200a` registrou **zero** chamadas nas duas cargas. O MAC cobriu 256.720 bytes, deixando os 32 finais de fora, e retornou sucesso (`1`).
- A cópia para o slot é feita em `0x28d3410` após checksum e parsing do cabeçalho. `0x28d4950` é um thunk de leitura/registro de slot para `0x28d3310`, chamado do gerenciador em `0x289dd12`. A máquina de estados de carga chama o verificador do MAC por `0x289e070` e depois a rotina de transformação por `0x289ded0`.
- A vtable do objeto de save (`[RVA 0x79f7530]`) apontava em runtime para `0x28d42f0` no slot `+0x8`, `0x28d4360` em `+0x10` e `0x28d4530` em `+0x40`. `tools/research/trace_save_consumer.py` observou `0x28d42f0` recebendo exatamente `ASAV+0x170`, tamanho **256.352** (`tamanho total − 0x170 − 0x20`). O primeiro bloco cifrado `7bae148225e58d9d...` tornou-se `f2074a5341560300...` (`f2 07 JSAV`, versão 3). A rotina retornou `0x3f1ba101`. A chamada seguinte a `0x28d4360` preservou o início e retornou `4`; sua desmontagem mostra remoção de padding final por repetição do valor do último byte.
- `tools/research/trace_save_load.py` monitorou o blob original. Os primeiros acessos foram leitura do cabeçalho e checksum (`0x28d34e1`, `0x4dd1930`). Monitorando **depois** do MAC, a primeira leitura do corpo por outra rotina veio de `0x56450fb`. A desmontagem da função que contém esse endereço (`0x5644da0` com bloco encadeado em `0x5644ec9`) mostra XOR entre entrada e um fluxo de blocos de 16 bytes: um contador em `contexto+0x10f0` é incrementado, transformado em `0x5646250` (tabelas de substituição em software), e o resultado é combinado com os bytes do save. Isso caracteriza um modo de fluxo com contador, embora a implementação do bloco e sua chave embutida ainda não estejam completamente identificadas. O AES de bloco antes rastreado (`0x216200a`) não participa desse caminho observado.
- `tools/research/probe_save_transform.py` chamou `0x28d42f0` somente sobre uma **cópia** do autosave alocada na VM, com o mesmo span observado no jogo. Produziu o mesmo prefixo em claro que a carga real e um arquivo local `save-transform-probe-body.bin` (fora do repositório); a entropia do corpo caiu de ~7,999 para ~6,346 bits/byte. O original em disco não foi escrito. Uma segunda chamada sobre a saída não reverteu ao ciphertext; `0x28d42f0` deve ser tratado como rotina de leitura, não como cifrador simétrico testado.

O payload decifrado contém `JSAV` v3 e texto `CodeSaveBlocks`, além de dados binários/trechos de texto intercalados. Seu formato interno e os campos de progresso da história ainda não foram mapeados; nenhum save foi editado ou reassinado. O próximo passo é decodificar o contêiner `JSAV` e correlacionar blocos com as globais e estágios `Story000`, antes de alterar progresso.

### JSAV: descompactação e inventário (28/11/2026; pausa solicitada)

- `tools/research/trace_save_consumer.py` observou a leitura do corpo decifrado em `0x2220ade`/`0x2220b27`. A desmontagem de `0x2220a80` mostra o formato **LZ4 block**: nibble alto do token para literais, nibble baixo para match, offset de 16 bits. Os bytes aparentemente intercalados com texto eram controles LZ4.
- `tools/research/decode_jsav.py` descompactou a cópia decifrada: **256.348 bytes** de LZ4, mais quatro bytes de padding da cifra, produziram **941.568 bytes**. `ASAV+0x1c` registra 941.936, que inclui o cabeçalho de 0x170 bytes. Resultado local: `D:\SKELLETONX\vita-runtime\analysis\save-jsav-unpacked.bin`.
- O arquivo começa por `JSAV`, versão 3; `+8` contém 38 (`CodeSaveBlocks`) e `+0xc` contém 44 (`ScriptSaveBlocks`). A partir de `+0x10` há 82 descritores de 20 bytes `{hash, flags, extra, offset, tamanho}`. `tools/research/inspect_jsav.py` validou limites e decodificou **todos os 82 payloads como JSON**. Inventário local: `D:\SKELLETONX\vita-runtime\analysis\save-jsav-blocks.json`.
- O texto `CodeSaveBlocks` começa em 0x682 do JSAV e `ScriptSaveBlocks` em 0x940e3. O grupo de script tem 44 hashes; os blocos `0x557e6aef` e `0xd78473bf` são grandes (125.667 e 185.594 bytes), mas ainda não há prova de que sejam progresso de `Story000`. Os hashes conhecidos da missão e do conteúdo não aparecem literalmente como dwords no JSAV. Nenhum campo foi editado.
- Próximo passo: correlacionar os hashes de blocos com nomes do binário/rotinas de serialização e comparar os JSON de script com o estado vivo das globais e da missão. `tools/research/match_jsav_hashes.py` foi criado, **ainda não executado**. O cliente isolado foi solicitado a encerrar ao pausar.

### Prólogo pulado por save: mecanismo confirmado (28/11/2026)

Build SHA-256 `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993`; perfil isolado `vita-runtime\prologue-profile`. Artefatos em `vita-runtime\analysis\exp1…exp22`, `save1`, `noinject`; análise offline em `vita-runtime\analysis\re`. Backup dos saves anteriores: `vita-runtime\analysis\saves-backup-20261128`.

**Correções a registros anteriores.** A função LZ4 começa em `0x2220a50` (`.pdata`), não em `0x2220a80` (meio da função; instrumentá-la corromperia a pilha). Chamadores: `0x289de55` e `0x289f9ff`. Os hashes da missão e de `Story000` **estão** no JSAV, como texto/decimal, não como dwords. `tools/research/match_jsav_hashes.py` foi executado: nenhuma correspondência joaat em 37.223 palavras.

**Injeção sem tocar no save.** `tools/research/patch_jsav_live.py` troca o JSAV na saída do LZ4 (após MAC e decifra), só quando idêntico ao original e com o mesmo tamanho. O jogo faz duas cargas por boot. `tools/research/edit_jsav.py` edita e reconstrói o contêiner (reconstrução idêntica verificada). `tools/research/run_jsav_experiment.ps1`/`run_batch.ps1` automatizam boot (`VICTORY_KEYS`), observação (`story_watch.py`) e captura (`grab_game.py`).

**Blocos com significado verificado em execução.**
- `e528fe31/0c928991`: posição de spawn (o jogador nasceu exatamente no ponto gravado).
- `d9851844/b1c573d9/aabfe8db` (Story000): conjunto de nós ativos `{id, 1, 0}` do **grafo de história**, em ordem com sinal. Os 24 ids são nós do grafo; `8584206e` é o nó da missão `03da4607`.
- `749dffa7/948aee30`: lista int64 de conteúdo em andamento. `0x43EE5D18A0246E10` apareceu na pilha ao iniciar `03da4607`. Esvaziá-la, junto com a troca de nó, impede o relançamento; o significado exato dos demais campos do bloco não foi mapeado.
- `c99f0815/d1537274/3e00c071`: GUID usado como local de retomada (nascimento no marcador da missão indicada). Não escolhe a missão.

**Descartados por experimento** (não param nem iniciam a missão sozinhos): `940e954d` (gerente de conteúdo, vtable `0x62fab30`, salvar `0x2f6aa70`, carregar `0x2f6b420`), `5299e475`, estatísticas `0635cbd9`, blob `7e56d644`, flag `8ef931f5`, todos os 44 blocos de script esvaziados (exp14). Esvaziar certos grupos de blocos de código faz o jogo recusar a carga ("Não foi possível carregar"), sem crash.

**Grafo de história (dados vivos, somente leitura).** Nós de 64 bytes `{id, tipo u64, ptr, n}` → registros de 40 bytes `{relação, n, ptr→ids}`; tabela `{nó, GUID}` com 1.006 entradas; 13.339 nós decodificados (filtro estrutural, pode haver falsos positivos). O nó de missão tem tipo `774944e5` e saídas `bc3baa01`/`ce764e76`. Prólogo: `8584206e → b9fbf8f1 | ee93853d → 986f62ad → 1429fa42 → … → 7be3c8db` (leque de ~40 nós). Tabela de recursos por GUID em RVA `0xa922c08` (4.454 entradas; 104 do tipo missão `303b6e25`, com coordenadas em `+0x30`). Endereços de heap mudam a cada execução; só os RVAs são estáveis.

**Receita mínima (exp21):** `edit_jsav.py --deactivate 03da4607 --resume-mission none --position -2352.7 -5522.4 7.0 --swap-node 8584206e b9fbf8f1 --clear-active`. Resultado: nenhuma missão ativa, conteúdo `2d7d2164`/`5ae70594`/`5cb7db5c`, HUD, minimapa, mensagem de Donnie, menu de pausa.

**Seed do próprio jogo.** Com exp21 carregado, *Jogo → Salvar jogo* gravou `SARC0000` (2%, JSAV de 956.864 bytes), assinado e cifrado pelo título. Na execução `noinject` o hook ficou só em registro (`replaced=false` nas duas cargas) e o jogo carregou direto no mundo livre. Cópia: `vita-runtime\seed-pos-prologo\saves`.

**Limitações.** O rótulo do save continua "Prólogo (2%)". *Mapa* aparece desabilitado no menu de pausa; causa desconhecida. Andar/controlar o personagem ainda não foi exercitado após o pulo. Estado de história incompleto é possível, pois as ações dos nós entre `8584206e` e `b9fbf8f1` não rodaram. Teleporte externo por `ped+0x70` continua sem fixar (testado fora da missão); o spawn por `e528fe31` é o meio confirmado. **As coordenadas do aeroporto ainda não são conhecidas.**

### Aeroporto, teleporte e marionete humana (29/11/2026)

Build `e95020b2…`, perfil isolado. Artefatos em `vita-runtime\analysis\walk1…walk5`.

**Teleporte do jogador (resolvido).** Vtable do ped RVA `0x62f7170`, slot 47 = `0x52ae150`: `SetPosition(this, Vec3 alinhado a 16, mundo, física, warp)`. Grava `+0x70`, atualiza a física por `vt+0x1c0` e, com warp, reinicia o estado físico; a escrita externa só fazia o primeiro passo. `tools/player_teleport.py` clona a vtable apenas do ped local e usa o slot 104 (`0x4f621b0`, chamado uma vez por quadro em `0x3be2840`) para consumir uma caixa de mensagem. Sem Frida, sem alterar código. 8 de 8 viagens de 5,4 km sem queda; ao todo mais de 400 chamadas no mesmo processo. `tools/ped_vtable.py --pid` mede quais slots são chamados.

**Caminho descartado.** Chamar `SetPosition` por hook Frida travou o título uma vez (watchdog `0x2215c35`; o hook estava dentro do spinlock de `0x88adf0`) e o derrubou outra (falha em `frida-agent.dll+0x27dbc3`). Causas prováveis, não provadas: lock e troca de thread da fiber durante o callback.

**Aeroporto.** Ponto usado: `-2600.9, -122.9, 4.273` (pátio com jatos, hangares, pista e skyline, conferido na tela). Fonte inicial: câmeras "Airport"/"Hangar" de `rolux/gtamaplib`. O ponto de gta6map-seven.vercel.app (`-3740, -395`, sem Z) caiu num lago em canteiro de obras: não é o aeroporto. Configuração: `VITA_AIRPORT_ENGINE=-2600.9,-122.9,4.273,90`.

**Pool de peds.** RVA `0xabb6918` (também em `0xabbe7d8`), cap. 600, stride 0x100; contém o ped local. Todos os peds usam a mesma vtable do jogador. A marionete antiga movia veículos. Filtro humano (inferido): `+0x28` e `+0x38` não nulos e raio do modelo `[ped+0x20]+0x2c` a menos de 0,15 do jogador. Sem o filtro de raio, um animal foi escolhido.

**Ponte de ponta a ponta (walk5).** `vita_bridge.py --engine-teleport`: teleporte ao aeroporto, `ready`, marionete humana visível circulando em volta do jogador a partir das poses de um participante **sintético**, e respawn pedido a 5,4 km de distância com `respawn_confirmed` e erro 0,0 m. Servidor temporário `vita-native:test`; o container `vita-server-1` usa imagem anterior ao v5 e recusa a ponte (`protocol_mismatch`).

**Limitações.** Dois clientes do jogo não testados: cada um usa ~24 GB privados e, com um aberto, sobravam 11,6 GB de commit (paginação de 4 GB). Com o jogo em `walk3`, ao arrastar veículos (pool errado), o jogador foi levado a `(-2119, 98)`; causa não investigada. Heading não é aplicado pelo `SetPosition`. Aparência e animação da marionete são do ped escolhido. Teste de andar por `VICTORY_KEYS`: houve deslocamento perto das janelas de W/S, mas com entrada do usuário não excluída. O stub não tem dados de unwind. O autosave do perfil muda o spawn; o seed em `vita-runtime\seed-pos-prologo` não foi alterado.

## Dois clientes reais (29/11/2026)

**Cena do parapeito.** O seed pós-prólogo carrega o personagem apoiado no parapeito em `(-2352.7,-5522.4,7.0)`. Enquanto a cena dura, cada `SetPosition` pega, mas a posição volta em passos de ~20 m por quadro até a casa; por isso os teleportes anteriores falhavam (a interpretação "colisão não carregada" estava errada para esse caso). Segurar `W` por `VICTORY_KEYS` não encerrou a cena; o analógico esquerdo por `tools/pad_server.py` encerrou (andou >1 m). Depois disso o teleporte ao terminal ficou com erro 0,0 m. O save `vita-runtime/seed-aeroporto` carrega em `(-2352.7,-5522.4)` e não serve; usar `seed-pos-prologo`.

**Ponto.** `-2600.9,-122.9` fica na pista e gerou 3 estrelas; o terminal `-2238.23,-650.92,3.16` não gerou nas sessões observadas.

**Resolução.** 1280x720 derruba o título com divisão por zero em `0x28f03e8`; 1920x1080 sobe.

**Crash do stub (corrigido).** `0xc0000005` em `0x21b9c5c` via `SetPosition` (retorno `0x52ae3b9`): o ped marionete foi destruído entre o pedido da ponte e o quadro do jogo (vtable do objeto já era RVA `0x66c7160`). O stub agora confere, na thread do jogo, a flag do slot no pool e a vtable esperada antes de chamar; senão incrementa `SKIPS`. Coberto por `tests/bridge/test_teleport_stub.py` (stub executado nativamente). Na sessão validada `SKIPS` foi 0: a proteção ainda não foi exercitada no jogo. A ponte também passou a encerrar quando o jogo sai.

**Evidência (`vita-runtime/analysis/two5`).** Posição do jogador num jogo contra a da marionete na memória do outro, nos dois sentidos: 0,00 m parado; 0,01–0,18 m andando; uma leitura isolada de 19,99 m (a tarefa própria do ped puxando entre escritas, inferido). Captura do cliente 2 mostra a marionete; a do cliente 1 mostra um ped em pose sentada perto do jogador (identificação por proximidade, não confirmada por modelo). Ponte 2 derrubada à força: `peer_left`/`connection_lost`, marionete liberada; nova ponte voltou e ficou mais 110 s. Jogos vivos por 579 s e 466 s ao fim da medição.

**Limites.** Mesma máquina, ~1 GB de RAM livre; marionete de modelo aleatório; RAM insuficiente para sessões longas não testada.

## Natives e marionete animada (29/11/2026)

Artefatos em `vita-runtime/analysis/anim1` (enumeração) e `two6` (validação).

**Enumeração.** Todo handler de native começa com `cmp dword [rcx+0x10],0 ; js` e, no ramo negativo, grava um hash de 64 bits próprio (`movabs`). A busca achou **6.846 handlers** e cobre os 166 decodificados do bytecode de `5b5eeffe` (opcode `0xcd1f`). Os hashes de GTA V que testei não aparecem; identificação por assinatura, posição (namespace TASK em ordem quase alfabética, `0x44c42e0`–`0x44ca9f0`) e comportamento.

**ABI.** `ctx = {args*, ret*, n_args u32, n_ret u32}`; slots de 8 bytes; vetor = 3 floats em 2 slots (16 bytes); entidade = referência de 16 bytes em 2 slots, criada por `0x2a6520(ent, out, 2)` e resolvida por `0x4372d0`. A trava do handler (`0x4b40`) é um spinlock recursivo por thread.

**RTTI.** Slot 1 da vtable compara hashes `joaat` do nome da classe; slot 2 devolve o próprio. Confirmados: `CPed 94821659`, `CEntity b1389614`, `CDynamicEntity 291dd2f1`, `CVehicle f820aaa9`. Resolver: `0x526e340` CPed, `0xd35050` CVehicle, `0x350170` CEntity, `0x7ba630` CDynamicEntity. Tipo de tarefa = `[task+0xd0] & 0x7ff`; índice ECS = `[ped+0x9c]`; `0x1a5f680` dá a tarefa de script ao ped.

| Handler | Identificação | Evidência |
|---|---|---|
| `0x44c5be0` | TASK_GO_STRAIGHT_TO_COORD (ped, struct {vec3, velocidade +0x10, ms +0x14, raio +0x1c, heading +0x20 (40000 = nenhum), entidade +0x24, vec3 +0x40}) | estática + ped obedeceu |
| `0x44c84e0` | TASK_STAND_STILL (ped, ms; -1 segura) | ped ficou parado |
| `0x3c13b80` | SET_ENTITY_HEADING (ent, radianos anti-horários) | heading corrigido na validação; slot 48 do ped é o SetHeading virtual (`0x1a3a160`) |
| `0x44c42e0` | TASK_ACHIEVE_HEADING (ped, radianos, ms) | 1ª virada obedeceu; a 2ª, não |
| `0x44c5ef0` | TASK_GO_TO_COORD_ANY_MEANS | só estática |
| `0x4504480` | PLAYER_PED_ID | só estática |

Nomes são os equivalentes de GTA V; o nome real na build é desconhecido.

**Stub.** Fila de 8 entradas de 0x100 bytes, executada no slot 104 do ped local; cada pedido confere slot do pool + vtable antes de `SetPosition` ou native. Testado nativamente em `tests/bridge/test_teleport_stub.py`.

**Controlador.** `tools/puppet_ctl.py` (puro, testado em `test_puppet_ctl.py`). SetPosition só quando o erro passa de 4 m, o desnível passa de 1,5 m ou o ped não chega ao ponto em 2,5 s parado. Seleção: peds a 0,3–2,3 m/s; um ped em veículo obedeceu à native sem sair do carro.

**Validação com dois jogos.** Erro ao parar: 0,07–0,15 m; andando: média 1,3 m, máx. 3,4 m (o atraso vem da partida lenta a 5–10 FPS; o controlador acelera para alcançar, então a marionete pode correr quando o jogador anda). Heading parado: 0–13° de diferença. Capturas `two6/a.png` e `two6/v.png`: marionete em pé, virada, correndo e parando. Uma tarefa dada a um ped em outro andar ficou bloqueada no parapeito: GO_STRAIGHT não contorna obstáculos.

## Criação e remoção de ped (29/11/2026)

Artefatos em `vita-runtime/analysis/create1` e `two7`. Código em `tools/player_teleport.py` (`create_ped`, `destroy_ped`).

**Caminho.** Construtor de CPed (`0x1fae9d0`, grava a vtable) → `0x24a5cf0` → `0xdc3fb0` → `0xdc3f60` → `0x23639a0` → `0x3b6a750` → `0x4c0cc00` → native `0x4bf31a0` (equivale a CREATE_PED_INSIDE_VEHICLE). A rotina injetada repete `0x4c0cc00` sem veículo e sem o registro de script (`0xcb5900`): descritor `0x9ac2e0(desc, &modelo, matriz)` com `word+0=1`, `dword+4=7`, `word+8=6`, `+0x60=0`, `+0x64=1`, `+0x69=1`; fábrica `0x3b6a750(desc)`; inserção `0x128ac60(ped,0,0)`; limpeza de `desc+0x130` e `desc+0x110`.

**Aparência.** Sem variação o ped existe (posição, física, tarefa) mas é invisível. Preencher `desc+0x54` (12 bytes) com `0x5b56080(out, modelo, 0)` (reserva `0x75f0e0`) e pedir streaming com `0x5bafa20(obj, modelo, var, 1)`, liberado com `0x5da07d0`, resolveu. É a roupa padrão do modelo, não a atual do jogador.

**Modelo.** Id = `[[ped+0x20]+0x5c]` (Jason `0x0b00122e`, índice nos 22 bits baixos; tabela de arquétipos `[RVA 0x76d5c98]`, confirmada por ponteiro).

**Remoção.** `0xa0b590(ent)` (caminho de DELETE_ENTITY, `0x3c06f40`) marca para destruição. DELETE_PED parece ser `0x4bc9280`, mas exige dono de script; não usado.

**Identidade.** `ped+8` muda logo após a criação e **não** serve de identidade: usá-lo fez a ponte recriar sem destruir (73 clones por jogo). Agora: slot vivo + mesmo arquétipo, no máximo 8 criações/min, e limpeza de clones órfãos antes de conectar. Consequência: com `--engine-teleport`, qualquer outro ped com o modelo do jogador é tratado como órfão e removido. Testes em `tests/bridge/test_puppet_lifecycle.py`.

**Validação.** 19 ciclos criar/destruir em um jogo (sete no primeiro roteiro, 12 no segundo), terminando só com o jogador. Dois jogos: 146 de 146 órfãos removidos; uma marionete por jogo, sem recriação; erro parado/final médio 0,06–0,08 m, andando 1,0 m (máx. 4,0). Ponte morta à força: o outro jogo destruiu o clone; a ponte seguinte removeu o órfão. Saída limpa: clone destruído. Jogos vivos por 663 s e 551 s. A saída com o jogo fechado pelo usuário foi detectada (`game_exited`, código 0).

## Veículos (29/11/2026)

Artefatos em `vita-runtime/analysis/veh1`. Código: `tools/vehicles.py` (leitura e escrita), `tools/puppet_vehicle.py` (carros remotos), testes em `tests/bridge/test_puppet_vehicle.py`.

**Leitura.** Pool `0xabbe8c8` (cap. 700, stride 0x100, vtable `0x6510ac0`). Componente de veículo do ped: `0x4dd7540(ecs)`; `+0x898` veículo, bit 5 de `+0x10` dentro. Ocupantes: `0x4eb3780(ecs do veículo)+0x84`, u32 por assento, `0x1ffff` vazio, 17 bits baixos = índice no pool de peds, assento 0 = motorista. Conferido em 52 peds. Tabela hash de 64 bits → id de modelo: `0xbf810` (baldes em `0x76d5cd0`, 47.874 entradas). **O id de modelo difere entre processos** (mesmo carro: `0xb00aee6` e `0xb008e14`); a rede usa o hash.

**Criação.** Assíncrona, por fila: natives `0x4a801f0`/`0x4a80260`/`0x4465ad0` → `0x7920b0(cb, cb, descritor, cb)` → `0x12ba500`; a fila chama a fábrica `0x2363cb0` fora da native. Descritor de 0x738 bytes (`0x5285ab0`): `+0x630` modelo, `+0x634`=5, `+0x638`=7, word `+0x644`=6, `+0x6e0`=6, matriz `+0x650`, bytes `+0x277,+0x691,+0x695,+0x696,+0x6c6`=1, word `+0x730`=0x10, conforme `0x4abe250`/`0x4ab8920`. O pedido fica pendente se o ponto estiver ocupado (um caso) e o jogo reaproveita endereços; por isso o carro nasce 40 m acima, onde fica parado, e é reconhecido por modelo e posição. 12/12 criações em 0,43–0,64 s com um jogo; 1,4–1,6 s com dois. Só um modelo testado (`bf0a70c52349c98f`), já em circulação; modelo não carregado não foi testado.

| Rotina | Função | Evidência |
|---|---|---|
| `0x1628870(comp, veículo, assento, 0x10, -1.0f)` | senta o ped (comp = `0x1b61240(ped)`) | jogador e clones, só assento 0 |
| `0x78d050(ecs, 0x10, 0)` → `0x78d0c0` | tira do assento, em pé ao lado | jogador andou depois; clone seguiu a pé |
| `0x506de00` (slot 46) | SetMatrix(veículo, mat, mundo, física, warp) | carro movido e girado com ocupante |
| `0x9ea7e0(veículo, 0)` | remoção (DELETE_VEHICLE `0x4a80530` → `0x1d291e0`) | removeu em todos os testes; `0xa0b590` não removeu |

**Dentro do carro o SetPosition não vale**: o teleporte de reconexão falhava em laço; a ponte agora tira o jogador do assento antes.

**Protocolo.** v7, campo opcional `vehicle` em `pose` e no `engine` dos snapshots para v7: `{model (16 hex), seat 0–15, driver (uuid ou null), position, forward, up}`; o servidor exige carro a até 30 m do ped e eixos unitários e ortogonais. v4–v6 não recebem. `docker build --target test`: 44/44.

**Validação com dois jogos (servidor temporário em memória).** Parado: erro médio 0,12 m (máx. 0,22) e 0,6°; andando a até 4,8 m/s: 1,14 m (máx. 4,4) a 5–10 FPS; clone no assento em 221/221 amostras. Entrar, sair, reentrar (reusa o carro), queda forçada e saída limpa da ponte (clone e carro removidos), reconexão dentro do carro e queda para v5 no servidor antigo: passaram. Nenhum crash nos dois jogos durante os testes.

**Limites.** Cor, dano, rodas, luzes e motor não são sincronizados. Sem velocidade física: um carro atingido só é corrigido no quadro seguinte. Trânsito e carros estacionados são diferentes em cada jogo, e o carro remoto pode colidir com eles. Um carro remoto deixado por uma ponte derrubada à força fica no mundo local dela. Duas ferramentas escrevendo na fila do mesmo jogo ao mesmo tempo podem disputar uma entrada. Uma vez o jogador 2 foi levado pelo próprio jogo a `(-2158,8; -922,1)` depois de o carro nascer sobre outro veículo; causa não investigada.

### Passageiro (29/11/2026)

Dois jogos, `vita-server-1` em v7. O passageiro informa `seat > 0` e `driver` (id de quem dirige o carro no jogo dele); cada cliente senta o clone no carro correspondente. Entradas: botão normal do jogo (0x20) ou tecla G (`--passenger-key`) a até 6 m de um carro conduzido por outro jogador. G só foi exercitado pelo arquivo `--control`; a leitura do teclado não foi testada.

| Caso | Resultado |
|---|---|
| J2 dirige, J1 no assento 1, ~3,6 m/s | assentos corretos nos dois jogos em 124/124 amostras; diferença entre os carros 0,70 m (máx. 2,83) |
| passageiro sai e entra de novo | correto nos dois jogos |
| motorista sai primeiro | o jogo passa o passageiro ao volante; o carro muda de dono sem duplicar |
| J2 entra no carro agora dirigido por J1, carro movido por SetMatrix | 125/125 amostras |
| J2 aperta o botão do lado do passageiro | o jogo entra no assento 1, com animação |
| J2 aperta o botão do lado do motorista | o jogo entra atrás (assento 2); não tentou tirar o clone do volante |
| ponte do motorista derrubada com passageiro dentro | clone removido, passageiro segue sentado, sem crash |

**Carro duplicado (corrigido).** Na troca de motorista, o outro cliente criava um segundo carro sobre o primeiro. `puppet_vehicle.adopt` usa o carro do mesmo modelo a até 3 m sem outro motorista (nunca removido pela ponte), e `handover` entrega o carro a quem assumiu o volante com o dono a pé.

**Limites.** O desvio para passageiro quando o jogador local toma o volante do carro que o outro dirige (`board` em `ride`) tem código, mas não ocorreu ao vivo. Só um modelo de quatro portas. A condução por J1 foi simulada por SetMatrix. Adotar pode escolher um carro estacionado igual a até 3 m.

### Aparência, motor e vida (29/11/2026)

**Aparência.** Componente de veículo `0xd` (tabela `0xabbdfd0`), `+0xf8`: 10 pares de 8 bytes; a metade baixa é hash (cores/peças e pintura no índice 9) e a alta é id local, diferente por carro. Vem de `descritor+0xd8` (`0xf3ec60`/`0x5288b90`). O helper de criação grava só os hashes, como `0x4ab8920`. 6/6 carros criados com a especificação de outro ficaram com os mesmos hashes e cores diferentes entre si na captura (`veh1/col.png`); entre dois jogos, hashes iguais. Mudança de cor depois da criação não é propagada.

**Protocolo.** `vehicle.spec` opcional: 10 inteiros de 32 bits. O servidor v7 anterior recusa campo desconhecido; por isso `/v1/status` anuncia `network.vehicle_appearance` e a ponte só envia se ele existir. `docker build --target test`: 45/45.

**Motor e rodas.** Native `0x44c9430` (ped, veículo, velocidade, estilo 0x104083, opção): o clone dirige sozinho. Com SetMatrix por cima, o carro segue o remoto. Rotação das rodas: componente `0x32`, ponteiros em `+0xa0..+0xb8`, campos `+0x30`/`+0x50`; no carro real ~2,2–2,6 rad/s por m/s; no reproduzido, proporcional (correlação 0,9) mas ~0,2–0,4: **as rodas giram devagar demais**. SET_ENTITY_VELOCITY (`0x3c157c0`) foi testada e retirada: erro médio subiu para 2,1 m (pico 7,5) sem melhorar as rodas. Final: andando 0,97 m (máx. 3,3), parado 0,34 m (máx. 0,46), clone sentado em 154/154.

**Vida.** Um clone morreu durante o teste (causa não determinada): vida 0 por `0x3c09f50`, sem o componente de veículo, e `0x1628870` executa sem sentar. A ponte lê a vida a cada 3 s, cura abaixo de 120 (`0x3c13be0`) e recria após duas leituras de vida 0; verificado com dano letal no clone (recriado em ~8 s). Invencibilidade não obtida: `0x3c13df0` (0–3), `0x3c13ec0` (0–3) e `0x3c13b20` não impediram dano; `0x3c14790` limitou a vida a 200.

### Quedas após o teste (29/11/2026)

Os dois jogos caíram depois da validação acima; as pontes encerraram sozinhas.

- **Cliente 1 (PID 12172), 14:06:37, após 1h56:** 0xc0000005 em `0x4e9b578` (leitura de 0x1000001), numa thread de trabalho, dentro do alocador: `0x188430` pedia um nó de 0x18 bytes (`0x4d9f450` → `0x49b0` → `0x4e9b470` → `0x4e9b530`). O cabeçalho lido era inválido, o que sugere heap corrompido antes. **Causa não determinada.** O processo tinha recebido criação/remoção repetida de peds e carros, natives de teste (velocidade, invencibilidade, dano letal) e pontes derrubadas à força; a limpeza do descritor no helper CREATE (`0x4d9c130`, `0x5224170`, `0x52858a0`) é suspeita a verificar, não culpada comprovada. No momento só havia a ponte mantendo um carro parado com clone. Registro: `client1/data/7952987A/temp/victory-20261129-140637-12172.crash.log` e `.dmp`. O envio do título a `submit.backtrace.io` foi bloqueado pelo VIctory.
- **Cliente 2 (PID 31168), 14:45:40, após 2h12:** dispositivo de GPU removido (0x887A0005, "chamada inválida") no VIctory; sem crash de código do título.

## Nomes do ScriptHook VI, procurado e invencibilidade (29/11/2026)

Build SHA-256 `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993` (timestamp do PE 1794606036). Fonte externa: [ScriptHook VI](https://github.com/modpapi/scripthook-vi), commit `57b1946d1a72ef055766ac76f2145151ee53feb6`, apenas lido; nada dele foi executado. Os dados de `nativedb/db` são CC BY 4.0; o código não tem licença e não foi copiado.

**Correspondência.** Os 6.819 pares hash/RVA da nossa referência são iguais aos da tabela deles (6.829 entradas). Dos 13 natives que o projeto havia identificado e foram comparados, 11 têm o mesmo nome lá e 2 estão sem nome. São 2.053 nomes, com confiança declarada; só 62 são `verified-*`. Importação: `tools/build_native_names.py`, que recusa outra build ou par divergente.

**Procurado.** Desmontagem local com `pefile` + Capstone:

- `GET_PLAYER_WANTED_LEVEL` `0x3e885a0`: resolve o CPed (`0x526e340`), player info por `0x53c150` → `0x4f68b80`, e devolve `dword [info+0x5f2c]` (`0x53c127`). Devolve 0 sem player info ou se o objeto de `0x52fb8a0` responder verdadeiro no slot `+0x88`.
- `CLEAR_PLAYER_WANTED_LEVEL` `0x3e83400` → `0x3eb8530`: confere que o ped é de jogador (`0x4fd55e0`), obtém o componente (`0x20a0320`) e chama `0x5828b60(componente, 5, 0)`.
- `SET_MAX_WANTED_LEVEL` `0x3e90b70` → `0x3e960c0`: limita a 6 e segue para `0x582f070`.
- `SET_POLICE_IGNORE_PLAYER` `0x3e90ff0` → `0x3e95c70`: flag 6, dono `0x48391b87`, por `0x1a33b30`/`0x1171240`. O nome do efeito é de terceiros.

**Invencibilidade.** `SET_ENTITY_INVINCIBLE` `0x3c14370` → `0x3c26990`: em ped (tipo 3 em `+0x30`) com o componente de `0x51ccaf0`, liga a flag 1 pelo mesmo mecanismo; nos demais casos segue para `0x157b6a0`. É diferente das três funções tentadas antes em "Aparência, motor e vida".

**Ponte.** `--clear-wanted` (entrada e respawn) e `--invincible-clones` (criação do clone), desligadas por padrão e só com `--engine-teleport`. Testadas com engine falsa em `tests/bridge`; os resultados no jogo estão abaixo.

**Hipótese não testada.** `0x44c9430`, usada para girar as rodas, aparece lá como `TASK_VEHICLE_DRIVE_WANDER`; isso pode explicar a rotação baixa.

**Ensaio no jogo (29/11/2026, 19:12–19:21).** VIctory-Neo, perfil `vita-runtime\neo1`, PID 4448, operador jogando durante parte do ensaio. Scripts e registros em `vita-runtime\analysis\wanted1` (`ensaio.py`, `raw.py`, `log.txt`, capturas). O jogo não caiu nesta parte; caiu na segunda, abaixo.

- **Invencibilidade confirmada.** Clone (vida 130): dano 20 sem a flag → 110; com a flag → 130; desligada → 110; com a flag, dano 500 → 130. Jogador local, a pedido do operador: dano 10, vida 160 → 160. Só foi medido `APPLY_DAMAGE_TO_PED`; queda, explosão e fogo, não.
- **Campo do nível.** A pé, a native leu 0 sem estrelas e 2 com 2 estrelas. Num jato, com 4 estrelas no HUD, ela devolveu 0 e o campo cru `+0x5f2c` tinha 4 (score `+0x5f28` = 5250). Por isso `wanted_level` lê o campo.
- **Limpeza.** Com nível 4, a chamada ficou na fila com o mapa aberto (jogo pausado, o stub não roda); depois de o mapa fechar, score e nível foram a 0, com motivo `+0x5f34` = 5. No máximo 18 s depois o nível era 4 de novo, com o operador ainda no jato. Na primeira limpeza, com 2 estrelas, só a native foi lida (0) e o HUD ainda mostrava 2 estrelas segundos depois: inconclusiva.
- **Aeroporto.** Na pista, o nível estava em 0 nas duas chegadas pela ponte e em 2 cerca de 40 s após a segunda; a causa exata não foi isolada. A ponte, portanto, ainda não chegou a limpar um nível maior que zero.
- `Start-VitaNeo.ps1`: a abertura do jogo funcionou (66 s até o mundo); `Add-Content` falhou porque o jogo mantém `keys.txt` aberto. Corrigido com abertura compartilhada; a correção não foi exercitada com o jogo.

**Segunda parte do ensaio e queda (19:22–19:31).** Mesmo processo, a pedido do operador.

- `SET_MAX_WANTED_LEVEL(0)`: rodou e zerou o limite (`0xa0206cc`, de 5 para 0) e o score máximo (`0xa0206c8`, de 17010 para 0), mas o jogo restaurou os dois em menos de 0,25 s; o nível voltou a 4 em 7 s. Uma chamada única não serve.
- `GET_CURRENT_PED_WEAPON` `0x4a82950`: devolveu o hash (u32) no ponteiro do argumento: `5595784f` desarmado, `298d4e30` com o fuzil DUKE 556 na mão. Para o fuzil, `0x4a84fb0` deu o tipo `0d05319f` e `0x4a84280` deu pente 30.
- `_GIVE_WEAPON_COLLECTION_TO_PED` `0x4a87ea0`: 28 coleções chamadas sem mudança duradoura no conjunto lido por `0x4a881d0`; não deu arma. Não se sabe se o fuzil veio das chamadas ou do jogo.
- `SET_PED_AMMO_BY_TYPE`, `_REFILL_AMMO_IN_CURRENT_PED_WEAPON` e `SET_PED_INFINITE_AMMO_CLIP` foram chamadas sem efeito comprovado.
- **Queda causada pelo ensaio:** `SET_AMMO_IN_CLIP` `0x4a8e1c0` recebeu o hash da arma no segundo argumento, que é um ponteiro. 0xc0000005 em `0x10ff7b0`, leitura de `0x298d4e30`, pilha `0x4aa3fb2` ← `0x4a8e218` ← stub do VITA. A tabela do ScriptHook VI dá `uint` a esse argumento; a nossa referência já indicava `q`. **Conferir a desmontagem antes de chamar native com nome de terceiros.**
- Dinheiro: não encontrado. A busca por pares (407, 2480) deu 160 ocorrências sem confirmação; nada foi escrito.

## Mundo compartilhado (30/11/2026)

Build `e95020b2…`, VIctory-Neo, perfis `neo1` e `neo2`. Nomes de natives do ScriptHook VI (`505c54a`), conferidos por desmontagem antes de chamar (`tools/research/disasm_native.py`). Scripts e registros em `vita-runtime\analysis\world1`.

**Natives que exigem thread de script.** `PAUSE_CLOCK` `0x3cd53c0` derrubou o jogo (0xc0000005 em `0x29974e8`, leitura de `0x123`): `0xa54d90` devolve a thread corrente, nula fora da VM. Erro do ensaio: o `call` estava visível na desmontagem e não foi resolvido. `tools/research/script_context_check.py` procura esse alcance por calls diretos; `native.call` recusa esse handler. `0x4f61e80` (id do script) tolera ausência e devolve 0.

**Hora.** `0x3cd69a0(h,m,s,avisar)` gravou 21:15 e 9:40; relógio em `0xab5cdd0` (3 int32). O byte `0x92e0031`, que `PAUSE_CLOCK` grava, pausa e solta o relógio.

**Clima.** `0x3e920d0(tipo, fixar, aplicar, transição, segundos, 0, 1)`: na hora e por transição de 20 s (concluída em 20–25 s). Índices atual/seguinte em `0xab46190`/`0xab46194`, lista `0xab45eb8` (0x38 por tipo, hash em +0). `sunny` e `fog` são apelidos (tabela de `0x1cd5210`): o jogo passa a indicar `57f53c65` e `9033ff87`. 168 tipos na lista.

**Densidade.** Os globais das natives `*_THIS_FRAME` voltam a 1 antes da leitura, mesmo gravados a cada quadro pelo método do ped. Os leitores (`0x513f300`, `0x4f566a0`, `0x4ed4f00`, `0xe9f40`, `0x4ea85a0`) multiplicam outros fatores que o jogo não repõe: `0xa4a7d40`, `0xa4a7d3c`, `0x6dd5870`, `0x6dd5878`, `0x6dd58a0`. Com 0, pedestres caíram de 204 para 160 e voltaram a 200; o que já existia permanece, daí a remoção por varredura.

**Tipo de população.** Bits 18–21 de `entidade+0xe8` (`0x3c2fd10`). Observado: 3 e 4 cenário, 5 ambiente, 6/7 permanente/missão (as nossas criações), 0 nos objetos criados. A varredura só remove 3 a 5. Remover ocupantes e depois o carro funciona; os de cenário são repostos em cerca de 2 s.

**Classes de veículo.** Seis vtables: carro `0x6510ac0`, moto `0x6510f50`, helicóptero `0x65118d0`, avião `0x65121d0`, vagão `0x6512660`, trem/especial `0x6512b00`; o slot 46 (SetMatrix) é `0x506de00` em todas. A fila só aceitava carros; agora aceita as seis. Num jogo, carro, moto (`esskey`), helicóptero (`swift`), avião (`duster`) e aerobarco (`airgator`, vtable da moto) foram criados, movidos (erro de 0 a 0,23 m) e removidos; o jogador sentou e saiu de todos (na moto, na segunda tentativa). Com participantes sintéticos, clone de moto e de avião seguiu a rede por 45 s: a moto com o piloto caindo e sendo recolocado nove vezes; o avião com a altura oscilando até 6 m. Entre dois jogos, não ensaiado.

**Objetos.** Fila assíncrona `0x1276fa0(descritor, criado, falhou, válido, 0)`, descritor por `0x86e840`; pool `0xabbe2e8`, vtable `0x633e180`, SetMatrix `0x5270110`. Barril e banco criados (modelo não carregado antes), movidos, ocultados, com colisão desligada e religada e removidos, tudo conferido por leitura (`IS_ENTITY_VISIBLE`, `GET_ENTITY_COLLISION_DISABLED`).

**Peds de qualquer modelo.** Fila `0xc4ff40`, descritor `0x9ac2e0`: segundo protagonista, pombo, tatu, raposa e cão criados, com andar e perambular. A aparência usa a variação padrão.

**Veículo não carregado.** O pedido da fila `0x7920b0` carrega o modelo: `akane`, ausente do mundo, foi criado. O limite `model_not_loaded` deixou de existir; `IS_MODEL_A_VEHICLE` `0x4460540` confere o tipo.

**Ocultar modelo.** `CREATE_MODEL_HIDE` `0x3c06bc0` e `REMOVE_MODEL_HIDE` `0x3c11140`: visível 1 → 0 → 1 em dois objetos do mapa.

**Polícia.** `_SET_DISABLE_PLAYER_WANTED_LEVEL` não segurou (nível 3 voltou em 25 s). O limite `0xa0206cc` e o score `0xa0206c8` gravados a cada quadro seguraram: com 0, `VI_RAISE` `0x3e91db0` pedindo 3 ficou em 0 por 40 s; com 2, pedindo 5 ficou em 2; devolvidos ao jogo no fim.

**Armas.** `_GIVE_WEAPON_COLLECTION_TO_PED` funciona em NPC e clone: 157 coleções lidas, 32 armas distintas na mão. No jogador local não teve efeito (29/11). `SET_CURRENT_PED_WEAPON` `0x4a8eca0` pôs o clone de mãos vazias. Dano 25 no jogador local: 170 → 145. `SET_ENTITY_HEALTH` 0 matou NPC nos dois jogos.

**Pulo.** `TASK_JUMP` `0x44c6ef0` rodou em NPC duas vezes sem efeito: a altura não mudou. Pulo do clone continua sem solução.

**Tiro.** `_SHOOT_TRIGGER_AT_COORDS` `0x4bdbe60(ped, alvo, 1, 1.0, 0, 1.0)` pôs `IS_PED_SHOOTING` em 1 num NPC armado. Quatro séries a 6 m não mudaram a vida de outro NPC e uma a 5 m não mudou a do jogador (145): nesses ensaios o disparo não feriu. Ligado à ponte (`fire` na pose) e opcional (`--clone-shots`): num ensaio com participantes sintéticos a vida do jogador foi de 145 a 85 sem causa identificada (o operador jogava; havia moto e avião por perto). O efeito na tela não foi conferido. Um ensaio anterior foi interrompido quando o jogo parou de processar quadros (recarregamento, causa não isolada). `TASK_GO_TO_COORD_WHILE_AIMING_AT_COORD` `0x44c5f80` não moveu o NPC.

**Pulo, de novo.** `_TASK_JUMP_2` `0x44c6e60`, com alvo e com velocidade, e `TASK_JUMP` correndo: `IS_PED_JUMPING` 0 e altura igual.

**Vida e luzes de veículo.** Motor e lataria vão de 0 a 1. Pedir 0,3 no motor leu 0; pedir 0,4 na lataria leu 0,52: semântica desconhecida, não sincronizado. `SET_VEHICLE_LIGHTS` rodou, sem leitura do efeito.

**Vento.** `SET_WIND_SPEED` não teve efeito. A velocidade sai da ficha do clima ativo (ponteiro em `+0x28` do tipo): `+8` mínimo, `+0xc` máximo, `+0x10` graus de onde sopra (`0x6e7820`, `0x1d90740`), e vai para `0x9feffc0` (direção) e `0x9feffcc`. Com 10 e 3 gravados nos dois climas ativos, `GET_WIND_SPEED` leu 10,0 e 3,0 por 8 s cada, direção (-1,0) e (0,-1) para 90 e 0 graus; devolvido, 1,32. Gravar os globais a cada quadro valeu só 7,5% do tempo.

**Dois jogos.** `WorldDemo` com um cliente entrando 19 s depois: mesmos relógio, clima, limite de polícia e densidade nos dois; posição do cão, do NPC, do carro e do barril com até 0,5 m de diferença; morte (vida 0) nos dois; tudo devolvido no fim. Tráfego compartilhado: 12–20 cópias a 0–2,5 m do original (as leituras dos dois jogos não são simultâneas); anfitrião saiu e o outro assumiu os carros em menos de 1 s; carros próprios do não anfitrião de 33 para 0–2 em cerca de 60 s. PvP: 40 no clone, 170 → 130 no alvo.

**Rede ruim** (80±30 ms por sentido, 2% de paradas, `tools/netsim.py`), 6–10 FPS: a pé, erro mediano de 0,8–2,5 m e p95 de 1,3–5,2 m; de carro, 0,02–0,3 m e 0,6–0,7 m. Nenhuma sessão caiu. O personagem do segundo jogo foi movido por tarefas da engine, não pelo teclado.

## Catálogo de natives (01/12/2026)

Build `e95020b2…`. Fonte externa: NativeDB do [ScriptHook VI](https://github.com/modpapi/scripthook-vi), commit `505c54a` (CC BY 4.0, só lido): nomes, parâmetros tipados, células de argumento e retorno e uso pelos scripts das 6.819 natives da nossa tabela, com hash e RVA iguais nas 6.819. `tools/build_native_catalog.py` gera `tools/native_catalog_e95020b2.json` (ponte e host C#), `Natives.g.cs` e `docs/developers/natives-catalog.js`. Análise própria: `tools/research/native_facts.py`. Registros dos ensaios em `vita-runtime\analysis\natives1`; resumo em `tools/native_trials_e95020b2.json`.

**Forma do handler.** Trava um mutex (`0x4b40`), separa os argumentos, chama a função de comando, grava o retorno e solta o mutex (`0x4d9dab0`). Referência de entidade = 16 bytes; o resolvedor `0x4372d0` os procura numa tabela, então bytes inválidos viram nulo.

**Grupos da tabela.** São blocos de endereços, e cada um reúne vários namespaces, pelos nomes de terceiros: `0x3c04080` ENTITY, GRAPHICS, FIRE, EVENT; `0x3ccd530` CAM, PED, CLOCK, DECORATOR; `0x3e82440` MISC, ITEMDATABASE, PLAYER, INTERIOR, INVENTORY, LAW; `0x445c500` STREAMING, SCRIPT, TASK, PATHFIND, PED; `0x44bbcb0` TASK, MAP, HUD, DATABINDING; `0x44fba00` PLAYER, HUD, POPULATION; `0x4a7e1c0` VEHICLE, WEAPON, TASK, VOLUME; `0x4bc60c0` PED, PATHFIND, PERSCHAR, PAD; `0x4bf0670` AUDIO, PED, AITRANSPORT, TASK; `0x4c12450` OBJECT, NETWORK. 4.766 natives seguem sem nome.

**Thread de script.** Além de `0xa54d90`, `0x4f61f30` (thread pelo id do script corrente) devolve nulo fora da VM: `0x4bf2500` caiu em `0x4c0e6c9` lendo `0x3a8`. A busca por calls diretos até 3 níveis marca 516 natives; 5 delas rodaram sem cair e foram liberadas, restam 511 recusadas. Ausência de marca não prova que a native dispensa a thread.

**Dois ponteiros lidos como uma entidade.** `0x3e858b0` caiu em `0x3eb1bd7`: o handler copia 16 bytes para `[rsp+0x20]`, que são o 5º e o 6º argumentos da função, e não uma referência. A fonte externa dá "Entity". O mesmo padrão (cópia de 16 bytes cujo endereço nunca é tomado) existe em 19 natives, entre elas `GET_POSIX_TIME`; todas são recusadas.

**Ensaio.** Um jogo, pelo mesmo caminho de `native.call`, com o ped do jogador, um NPC e um Akane criados: 543 consultas com nome, 302 sem nome (só entidade ou nada, sem gravação detectada), 23 pares SET→GET e cerca de 30 ações. 897 natives distintas executaram; 35 tiveram o efeito conferido por leitura independente (entre outras: posição, direção, transparência, visibilidade, colisão, congelar, velocidade, força, precisão, dinheiro do NPC, trancar, estourar e consertar pneu, consertar carro, entrar e sair do carro, dirigir, perambular, ir até uma entidade, virar). Seis mudaram, mas não para o pedido (vida máxima limitada a 200; vida de motor, lataria e tanque vão de 0 a 1), e seis não mostraram mudança (abrir e fechar porta, alarme, chuva e dois ajustes de ped). Duas derrubaram o jogo, nas causas acima. Retorno observado não prova o nome.

**Natives sem nome.** `tools/research/native_infer.py` deduz, sem executar, e mede cada método escondendo nomes conhecidos: (1) prefixo do nome interno, pela ordem alfabética dos handlers, em 1.924 (acerto independente, nos nomes "guide": 166 de 173 com uma palavra, 93 de 94 com duas); (2) comportamento exato de funções curtas, isto é, qual campo, bit ou global é lido ou gravado, em 201, das quais 19 devolvem um valor fixo e 25 são vazias: só travam e soltam o mutex (verbo coerente em 50 de 51 com nome); (3) mesmo campo ou global que uma native com nome, em 186 (mesmo namespace em 149 de 174); (4) assunto pelas funções internas em comum, provável em 1.544 (1.165 de 1.306) e possível em outras 1.080 (166 de 323); (5) textos que os scripts passam perto, em 376 (tabela `script_hashes.tsv` do ScriptHook VI); (6) textos e hashes com nome dentro do código, em 90; (7) função interna que poucas outras natives chamam, em 1.376; (8) `native_math.py` executa fora do jogo, num processo à parte, os handlers puros de `0x4d01ee0` com valores conhecidos: 24 identificados por bater em todas as entradas (produto vetorial e escalar, distância, normalizar, interpolação, `slerp`/`nlerp`, Euler ↔ quaternion em radianos, produto e conjugado de quaternions, ponto local ↔ mundo). Exemplos: `ac6fa54338a21472` devolve o global que `SET_TIME_SCALE` grava; `0d0b08d30a857c71` lê o campo de `_SET_PED_WETNESS_AMOUNT`. Os campos ficam em componentes: `entidade+0x9c` é o identificador, e cada componente sai de uma função própria (`0x4ec2d10`, `0xf7490`…). (9) assunto por três sinais de posição (seção do bloco, código vizinho do comando, globais e funções quase exclusivos de um namespace), em 1.228 que o método 4 não alcançou: acertou 369 de 370 com três sinais, 656 de 715 com dois e 434 de 587 com um. Em 455 nenhum método respondeu; delas só se sabe a assinatura, se consultam ou agem e os vizinhos. Dedução não é nome nem efeito observado.

**De ponta a ponta.** `NativesDemo` (C# → servidor → WebSocket → ponte → jogo): vida 170, posição, hora, chão a 5,99 com normal para cima, transparência 128, NPC sentado no carro, `GET_VEHICLE_PED_IS_USING` devolvido como `NativeRef` e lido por `GET_ENTITY_MODEL` como `81c17fd1616d25f4` (o Akane pedido). Limites: `IS_PED_WALKING` deu falso 4 s após `TASK_WANDER_STANDARD` nessa execução (deu verdadeiro no ensaio direto); um jogo só.

## Texto no HUD (01/12/2026)

Build `e95020b2…`. `ui.notify` deixou de usar a janela sobreposta e escreve na linha de objetivo do HUD do jogo (`tools/game_hud.py`).

- **Definir.** `0xbb8c275af34a2e1e` (`0x44cd4f0`, 800 usos em 133 scripts segundo a fonte externa) resolve um texto do jogo (`0x2055010`) e chama `0x1504870(gerente, UTF-8)`, que copia até 511 bytes para `gerente+0x130`. A ponte chama `0x1504870` direto, com texto livre. O gerente vem de `0x5809fc0`.
- **Exibir.** `_UILOG_PRINT_CACHED_OBJECTIVE` (`0x44ccca0`) chama `0x1503450(gerente, ms)`: grava o tempo em `+0x530` e liga `+0x535`. `_UILOG_CLEAR_CACHED_OBJECTIVE` zera texto e tempo (`0x1a309e0`).
- **Execução.** Um só pedido da fila do Teleporter, com o mutex dos handlers (`0xaad44e0`). `script_context_check.py` não achou dependência da thread de script.
- **Medido.** Perfil Neo1, um jogo: texto na captura da janela; tempo de 8000 a 0 em 8,15 s, depois `+0x535` = 0 e o texto some. Acentos, `€`, quebra automática em quatro linhas e troca por um segundo texto conferidos na captura; 20 chamadas seguidas sem queda.
- **Limites.** É a linha de objetivo: um aviso por vez, e durante uma missão ele substitui o objetivo em cache. Com o jogo pausado a fila não roda. `~`, `<` e `>` são trocados por precaução; cor por tipo não foi pesquisada. Cartões de celular são montados por scripts e não foram usados.

## Feed do HUD (01/12/2026)

Build `e95020b2…`. `0x1ca1cd0(feed, tipo, item)` é a entrada única do feed: filtra pelas condições de `uiFeedConditions` (`0x225c3b0`, usa `item+0x34`), dá um id (`item+0x30`), enfileira e assume a posse do item (recusado = destruído, retorno 0). Feed: `0x1390610`. Achado a partir do texto `HUD_Toast_Soundset`, pelos toasts que a engine publica (`0x2957d10`, `0x2957e50`). As natives `0x44c1670` a `0x44c1d30` fazem o mesmo a partir de objetos de script.

Base do item (`0x587b240`): `+0x34` estilo, `+0x3c` som (conjunto e som), `+0x48` tipo, `+0x4c` duração em segundos (float). Textos são `char*` do jogo, copiados por `0xc1b970`.

| Tipo | Tamanho | Construtor | Textos | Visto no jogo |
| --- | --- | --- | --- | --- |
| 0 | `0xd8` | `0x587b1a0` | `+0xd0` | etiqueta escura, alto ao centro |
| 1 | `0x70` | `0x237e6e0` | `+0x68` acima, `+0x60` grande, `+0x58` abaixo | mensagem grande, alto ao centro |
| 3 | `0x80` | `0x237f7d0` | `+0x60`; estilo em `+0x68` | etiqueta; `gameupdate_styleprimary` (branca), `_stylenegative` (vermelha), `_stylethumbnail`; sem estilo o texto some |
| 4 | `0x68` | `0x237ea50` | `+0x60` | caixa de ajuda, alto à esquerda |
| 6 | `0x70` | `0x237f6f0` | `+0x60` | linha rosa, canto inferior direito |
| 7 | `0xf8` | `0x237f610` | `+0x60` título, `+0x70` texto | painel no terço inferior, escurece o jogo |
| 8 | `0x88` | `0x237e7d0` | `+0x58`, `+0x60`, `+0x68` | contador: `+0x80` quantidade, byte `+0x84` mostra o número, `+0x85` deixa a 1ª linha rosa |
| 10 | `0x80` | `0x237f250` | `+0x60`, `+0x70` | aceito, nada apareceu |
| 11 | `0x68` | `0x5a7a130` | `+0x60` | linha à direita (a de "Crime denunciado") |
| 12 | `0xc8` | `0x237f0e0` | `+0x98` título, `+0xa8` texto; ícone em `+0x58` (mm3 do nome da textura) | toast, alto à direita; estilos `toast_feedcat_general` e `toast_feedcat_skinny` (só a linha) |
| 13 | `0xc0` | `0x237ec60` | `+0x98`, `+0xa8` | aceito, nada apareceu; nem a engine nem as natives publicam 10 e 13 |

- **Execução.** Mesmo mutex dos handlers; `script_context_check.py` sem dependência da thread de script. Três toasts e três linhas seguidas: as linhas empilharam e os toasts saíram um por vez. Nenhuma queda em cerca de 35 itens num jogo.
- **Indicador de espera.** `0x44f8020(char*)` (`_BUSYSPINNER_SET_TEXT`, até 127 bytes) liga o indicador 8 com texto; `0x44f8070` (`BUSYSPINNER_OFF`) desliga. Os dois conferidos na captura.
- **Cancelar.** `0x225d290(feed, tipo, id)` retira o item; conferido na captura.
- **Marcação.** `<b>`, `<font color="#rrggbb">`, `<br>` e quebra de linha funcionam nos tipos 4, 6, 8, 11, 12 e no texto do 7; os tipos 0, 1, 3 e o título do 7 mostram a marcação. Cores com nome: `0x47e790`, por exemplo `color_objective` `#ff74a6`.
- **Objetivo.** O tempo só esconde o texto de `0x1504870`: ele continua em cache e aparece no mapa. A ponte o limpa (`0x1a309e0`) se ainda for o dela.

## Prompts de botão (01/12/2026)

Build `e95020b2…`, `tools/game_prompts.py`. `_UI_PROMPT_REGISTER_BEGIN` exige a thread de script. A engine cria o prompt direto (`0x22531f0`): objeto de `0xd00` bytes, descritor `0x5a74910`, construtor `0x50ada0`, registro `0x50a080(gerente, prompt)`, retirada `0x6ac820`; gerente no global `0x9e25800`.

- **Campos.** Ações em `+0x30` (id u16, tipo u8; quantas em `+0x40`), prioridade `+0xb8`, ligado bit 0 de `+0xc0`, texto `+0xb50` (string do jogo, `0x79e350`) com hash em `+0xb60`, motivo de não aparecer `+0xbd8` (3 = perdeu a disputa do botão, 12 = ação inativa), apertado `+0xc18`, modo segurar `+0xc40` (completo: bit 0 de `+0x11` do manipulador).
- **Ações.** Tabela de 698 no global `0xab77b90` (hash, id, tipo; `0xb1b050`). Nomes por joaat: `INPUT_CONTEXT_A/B/X/Y/LT/RT`; direcionais `INPUT_INTERACT_OPTION1` (↑), `INPUT_INTERACT_OPTION2` (↓), `INPUT_CONTEXT` (→) e `INPUT_CONTEXT_SECONDARY` (←), de toque, a pé e em veículo. Outras ações dos mesmos direcionais só respondem depois de cerca de 0,3 s ou só em veículo.
- **Botões do jogo.** A pé, ↑ abre o celular. Com `SET_INPUT_EXCLUSIVE` (`0x4bd72c0`) nas ações do menu, a cada quadro, o celular não abriu.
- **Medido.** Oito prompts ao mesmo tempo, a pé e num veículo: toques de 0,2 s contados certos (↑1 ↓2 →2 ←1 B1). Segurar 1500 ms completou em 1,5 s. `MenuDemo` de ponta a ponta: abrir, navegar, pontos, moto, mover ícone, fechar, sair e limpeza no fim da sessão.
- **Limites.** Objetos não são liberados: até 8 por tipo ficam guardados para reuso. Um jogo, uma sessão.

## Blips (01/12/2026)

`tools/game_blips.py`. `0xc1c150(gerente 0xc1a840, joaat do estilo, posição)`, com posição de `0x20` bytes (vtable `0x66e0090`, `0x168` em `+8`, vetor em `+0x10`); id em `+0x140`; ícone `0xc1ba00`, nome `0xc1b770` com objeto de `0x375e010`, retirada `0x1f13d0(gerente, id)`. Mover e escala pelos handlers `0x44c28c0` e `0x44bce30`. `BLIP_ADD_*` exige a thread de script.

- **Medido.** No radar: `friendly`, `objective`, `companion`, `mission`, `neutral`; `enemy` não apareceu; `cop` e `personal_vehicle` não foram vistos. Ícones `blip_car`, `blip_taxi`, `blip_helicopter`; nome inexistente não derrubou. Nome livre lido no mapa de pausa; mover e remover conferidos. A escala foi chamada, mas não medida.

## História concluída (02/12/2026)

Pedido do operador: todos os jogadores com o jogo "zerado", sem missões e com tudo liberado, ligado por `VITA_STORY_COMPLETE=1` no servidor. Build `e95020b2…08993`, cliente VIctory-Neo, perfil isolado `vita-runtime\neo-story`. Artefatos em `vita-runtime\analysis\story-*`.

**Código de terceiros usado.** O codec dos saves é do ViceForge ([jessy-lua/gta_vi_save_editor](https://github.com/jessy-lua/gta_vi_save_editor), MIT, commit `68fa682`): proteção, LZ4, JSAV e assinatura de 32 bytes. Ele fica clonado fora do repositório (`VITA_SAVE_CODEC`), porque as tabelas dele derivam do executável. O dicionário `hash-names.json` do mesmo projeto deu nome aos blocos (`ScriptFlow`, `ScriptGameCompletion`, `Discovery`, `FlagState` e outros). O `script_hashes.tsv` do [scripthook-vi](https://github.com/modpapi/scripthook-vi) (CC BY 4.0, `505c54a`) nomeou `unlock_flow_story000_story_complete` (`0xca39875f`, joaat conferido). O NeonTide (GPL-3.0) só foi lido: as 837 células de névoa do mapa não têm nomes publicados, e nada dele foi copiado.

**Ida e volta offline.** O seed pós-prólogo foi decifrado e verificado pelo trailer, depois lacrado de novo sem mudança. O lacre usa outra compressão (255.472 contra 262.640 bytes) e o jogo carregou o resultado direto no mundo livre. Com isso, os saves são editados offline, sem o gancho Frida do LZ4 (`patch_jsav_live.py`).

**Liberações (unlocks).** As natives `UNLOCK_IS_UNLOCKED` (`0x44cb870`), `UNLOCK_IS_VISIBLE`, `_UNLOCK_IS_NEW` e `_UNLOCK_IS_LOOTABLE` chamam `0x93e920(gerente, hash, bit)`. Essa função testa um bit do byte de estado achado por `0x93e950`. Gerente: ponteiro em RVA `0xa922f90`; `+0` capacidade (potência de 2); `+8` entradas de 16 bytes `{u32 hash, _, u64 → estado}`; trava em `+0x28`. Bits: 1 novo, 2 liberado, 4 visível, 0x10 coletável; o 8 aparece em itens já obtidos e não foi identificado. O save guarda 1.608 itens em `6df5d2cf` (`UnlockItemHashArray` + `UnlockItemPackedDataArray`, 4 bits por item). Em memória há 28.028 entradas, 24.893 delas liberadas no seed.

**Estado dos conteúdos em memória.** A carga do bloco `Discovery` (`0x2f6b420`) procura cada `FlagState` com `0x1522d20` e faz OR em `objeto+0x10`. Tabela no estilo Swiss table: grupos em RVA `0x9e25078`, quantidade de grupos em `0x9e25070`; grupo de `0xd10` bytes = 16 de controle (bit 7 = livre) + 16 slots de `0xd0`; hash em `slot+0`, flags em `slot+0x18`. Há 3.569 conteúdos, 291 deles de missão. Flags no seed: 321 em andamento (Gear Up, com_kbos_colat, com_kbos_shop), 256 disponível (Just a Scratch), 128 concluída (int_chase) e 0 nunca vista.

**Tipos de conteúdo.** O tipo é o `u32` em registro+`0x1c` da tabela de recursos `0xa922c08`. Missão: `303b6e25` história (104), `cbde051f` objetivos (102), `98eb7fe1` contato (37), `9258e032` histórias paralelas (120), `042879f4` eventos de rua (1.212), `aef8ab2c` tarefas de chegada (46). Atividades (`3e163046`), corridas, imóveis e colecionáveis não são desativados. Os ids e os nós do grafo ficam em `tools/story_data_e95020b2.json`.

**Edição do save, por variante** (5 boots; `story-A` a `story-D` e `story-final`):

| Variante | Mudança | Resultado |
|---|---|---|
| A | `ScriptFlow.IsRunning=false` + 104 missões em `ScriptGameCompletion` | Carregou e o personagem anda. As duas threads `71bd9cf7` sumiram, mas os 3 conteúdos seguiram ativos. |
| B | A + sem nós de missão (`774944e5`) no fluxo + liberações + sem objetivos ativos | `story_complete`=6; 26.287 liberadas. Os 3 conteúdos seguiram ativos. |
| C | B + conteúdos de missão fora de `Discovered`/`DiscoveryOrder`, `FlagState` 128 e `948aee30` vazio | Restou `com_kbos_colat`, mantido pelo nó de fluxo `be16ef50`. |
| D (`tools/story_save.py`) | C + sem os nós de fluxo ligados a conteúdo de missão | Nenhuma missão e nenhum conteúdo ativo. Em `story-final`, durante 5 minutos: `running` e `active` vazios, flags de missão só 0/128, `story_complete`=6. |

**No jogo aberto** (`tools/game_story.py`, usado pela ponte). Com o seed normal, `--complete` passou as flags 321→129 e 256→128, tirou os 3 conteúdos da lista ativa (`0x9e25444`) e liberou 3.145 entradas. Em 60 s nada voltou, e o jogo seguiu estável. Ponta a ponta (`story-e2e`): um servidor temporário com `VITA_STORY_COMPLETE=1` publicou `server.story` e `welcome.story`. A ponte registrou `story_applied`, com 4 desativados, 3 tirados da lista e 3.145 liberados.

**Limites.**
- O grafo de história continua rodando no jogo aberto. O fluxo é estrutura nativa: os nós ativos não estão nas globais de script, e o ponto em memória de `IsRunning` não foi achado. Por isso a ponte repete a desativação a cada 5 s, e o que garante que nada começa é o save.
- Uma missão já iniciada não é interrompida: a ponte só registra `story_mission_running`.
- Não foi observado se a flag 128 sozinha impede o marcador de missão no mapa. Também não foi visto o que acontece ao chegar ao local de uma missão com o save normal.
- O título do save no menu é texto livre ("VITA - Historia concluida", 100%). A porcentagem calculada pelo jogo após salvar não foi conferida.
- Névoa do mapa: as 837 células são hashes sem nome publicado, e a busca na memória não terminou. O mapa continua com a névoa do seed.
- O bit 8 das liberações e as flags 512/1024 não foram identificados.
- **Nascer no aeroporto pelo save não funcionou** (3 boots, `seed-vita-aeroporto` e `seed-spawn-test`). Foram gravados `PlayerPed.Position`, `ScriptInitialSpawn.LastSavePosition`, `SourceContent`/`TargetContent` zerados e a flag `6bc7b5af` de `InitialSpawnSaveData`; mesmo assim, o personagem nasceu no parapeito (`-2355.6, -5523.9`). São os únicos blocos com essa coordenada. O ponto provavelmente vem da casa onde o seed foi salvo, mas a causa não foi achada. A chegada continua pelo teleporte da ponte. O experimento antigo `exp16`, que nasceu em `(0,0,1)`, partia do save do prólogo, e não deste seed.
