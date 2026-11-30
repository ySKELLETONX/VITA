# Pesquisa para ampliar a API C# do VITA

**Registro histórico da fase de pesquisa.** Depois deste levantamento, o host C# persistente e o protocolo v7 passaram a solicitar operações de jogo ao cliente; teleporte, NPC, veículo, vida e dano não letal foram ensaiados num processo em 29/11/2026. Consulte [API atual](csharp-host-api.md) e [ensaio](evidence/csharp-game-api-static-20261129.md). As propostas e lacunas abaixo descrevem o momento anterior e não revogam esses ensaios.

Data: 29/11/2026. Escopo: inspeção estática, sem anexar ao processo do jogo e sem alterar a instalação, a ponte Python, o protocolo v5 ou `native/`.

## Alvo e evidência nova

O alvo é `E:\GTA\GTA\game_scarlett_master.exe`, PE x64 de 120.181.760 bytes, SHA-256 `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993`. A identidade foi confirmada pela ferramenta REA `inspect_native_exports`, evidência completa `ev_bcc26be4c7a786dd9a72cb520355024f32f6acd7d307c6a4f58d6d4a480a0191`, preservada em [`docs/evidence/rea-csharp-api-exports-20261129.json`](evidence/rea-csharp-api-exports-20261129.json). A tabela de exportações PE foi percorrida por completo: **uma** entrada, `__XMemAllocationHooks__`, ordinal 1 (`ev_dcc0aba50904a9f7e0e752a78f6ac57a8dd08820cb243c20f9190df611261303`). Não há interface pública exportada para criar entidades, executar natives ou controlar o jogo nessa tabela. Isso **não** demonstra ausência de rotinas internas nem determina sua ABI ou segurança de chamada.

O servidor ainda informa `game.adapter=not_implemented`, `entity_sync=false`, `engine_respawn=false` e `engine_observed_ready=false` em [`native/server/main.cpp`](../native/server/main.cpp#L139-L146). A interface [`GameAdapter`](../native/client/roster.hpp#L94-L115) é um contrato C++ para um cliente futuro, sem implementação de integração com a engine nesse arquivo.

Nesta sessão, `binary_session` do REA informou que não há provedor de decompilação Ghidra configurado (`GHIDRA_INSTALL_DIR` ausente). A pesquisa nova, portanto, limita-se à tabela de exportações; as observações de funções internas abaixo vêm dos registros anteriores do projeto, não de uma nova decompilação nesta sessão.

## Matriz de capacidades

| Capacidade pedida | Evidência atual | O que falta antes de oferecer API C# funcional |
| --- | --- | --- |
| Teleportar o ped local | A build identificada tem um caminho `SetPosition` usado pela ferramenta local; 8/8 deslocamentos de 5,4 km foram observados no perfil isolado, conforme [`docs/reverse-engineering.md`](reverse-engineering.md#aeroporto-teleporte-e-marionete-humana-29112026). | Transformar a ferramenta em um adaptador de cliente com contrato de segurança, descoberta do ped, fila na thread adequada, falhas e confirmação observada; testar em jogo. O C# do servidor não deve chamar endereço de processo remoto diretamente. |
| Mover ped remoto | Uma marionete humana visível foi movida com poses de participante **sintético**, no ensaio `walk5` citado no mesmo registro. | Criar/destruir uma entidade própria por peer, identidade e ciclo de vida, animação, heading, colisão e ensaio com dois clientes reais. Mover um ped preexistente não equivale a spawn de NPC. |
| Criar veículos, armas e NPCs; aplicar dano | Nenhuma rotina de criação, equipagem ou dano foi comprovada para esta build. A exportação PE não fornece uma API pública para isso. | Localizar chamadas internas e ABI por análise estática, demonstrar ciclo de vida e thread correta, testar cada operação em ambiente isolado e definir propriedade da entidade. Não reutilizar offsets de GTA V/FiveM. |
| Ler missões ou chamar natives | Há investigação de VM no registro de engenharia reversa, mas ela ocorre em paralelo e não estabelece uma ABI pública estável para gamemodes. | Obter evidência específica do despachante, tipos, argumentos, retorno, restrições de thread e versão da build. Separar leitura de estado de execução de natives. Nenhum método C# deve prometer essas operações antes dessa prova. |
| Enviar mensagens a jogadores | Implementado no protocolo v6: `ModeResult.Messages` passa pela ponte, valida destino e conteúdo, e `World::gamemode_message` entrega ao jogador ativo da mesma sala. Testes de JS, C#, cliente e isolamento passaram. | O cliente de jogo precisa usar v6 e renderizar o evento; a ponte Python atual ainda não representa chat no jogo. Notificações de gamemode continuam sujeitas ao descarte por sobrecarga. |
| Estado e timers persistentes | `GamemodeContext.Storage.GetAsync<T>` e `PutAsync<T>` usam o contrato interno v2 e armazenamento por sala com revisão. SQLite persiste o valor; `memory` é transitório. O worker continua novo por callback. | Ainda não há timers persistentes nem fila durável de eventos. Gravações `PutAsync` confirmadas não são revertidas se o callback falhar depois. Ver [plano de persistência](gamemode-persistence-design.md). |
| Autoridade sobre posição | A pose v5 é validada em forma e limites e associada ao socket, mas vem do cliente ([`native/server/main.cpp`](../native/server/main.cpp#L244-L257)); [`World::pose`](../native/server/world.cpp#L96-L102) guarda a declaração. | Para autoridade real, definir simulação do lado do servidor ou verificações contra observações confiáveis, política de reconciliação e provas em jogo. Verificação de velocidade sobre dados declarados reduz abuso, mas não comprova a posição do GTA VI. |

## Decisão de arquitetura

### Complemento estático: base do despacho de natives (29/11/2026)

Reinspecionei o mesmo `game_scarlett_master.exe` no disco. `REA open_binary` confirmou novamente o SHA-256 `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993` e o formato PE x64. A desmontagem abaixo foi feita localmente com `pefile` e Capstone 5.0.7 a partir dos bytes do arquivo, usando a base PE `0x140000000`; portanto é **evidência estática**, não observação de uma chamada em execução. A reprodução está em [`tools/research/inspect_native_dispatch.py`](../tools/research/inspect_native_dispatch.py): `python tools/research/inspect_native_dispatch.py E:\GTA\GTA\game_scarlett_master.exe`. O REA desta sessão não oferece decompilador nativo: `binary_session` indica Ghidra sem `GHIDRA_INSTALL_DIR`, e `inspect_native_load_image` retornou `provider_unavailable`. Nenhum processo do jogo estava aberto.

- Em RVA `0x1c18379`–`0x1c1839d`, a inicialização lê campos de um objeto de programa (`[rbx+0x24]`, `[rbx+0x10]`), calcula `rorx32(campo_24, 12) xor campo_10` e, sob duas condições, grava em `[RVA 0x98c1810]` o endereço `RVA 0x1d109b0` menos esse valor. Os bytes de `0x1c18379` a `0x1c183aa` começam por `c4e37bf040240c8b6b1039e8741d48833d8194ca0700751331e8488d0d16860f004829c148890d6c94ca07`.
- Em RVA `0x3de7411`–`0x3de750e`, o interpretador retira do operando decodificado um `dword` e as contagens de argumentos/retornos, soma o `dword` à base global `[RVA 0x98c1810]`, monta o contexto na pilha, registra o IP corrente em TLS e executa `call r15`. Os bytes do trecho final, a partir de `0x3de7503`, são `488d8c24a8000000c5f87741ffd7`.

**Inferência delimitada:** a VM chama um ponteiro derivado do operando e de uma base inicializada pelo título; o endereço de um handler não pode ser obtido apenas do hash de native do programa. A relação entre hashes, reescrita de bytecode e esse operando ainda precisa ser demonstrada no carregador. A função em RVA `0x3debbd0`, chamada logo após a inicialização, faz uma validação curta de objeto/programa e não prova essa resolução. Também não estão determinados assinatura tipada, permissões, thread segura, nomes de natives ou semântica de criação de entidades. Por isso o `CallNative` genérico e os métodos de spawn continuam fora da API pública.

Próxima investigação focada: seguir quem escreve os operandos de chamada no bytecode após a carga, correlacionar hash de 64 bits → operando → handler nesta build e observar uma chamada conhecida em perfil isolado. Para cada operação de entidade, identificar também ciclo de vida, ownership e thread antes de ligar o resultado a um comando C#.

Uma análise estática separada localizou o caminho de **liberação de slot de ped** pela vtable e pelo pool desta build; consulte [`docs/evidence/entity-spawn-followup-20261129.md`](evidence/entity-spawn-followup-20261129.md). Ela não localizou o chamador seguro nem a criação do ped, portanto ainda não sustenta `SpawnNpc` ou `DespawnNpc` na API.

Uma API C# viável teria duas fronteiras explícitas: comandos de **servidor** (mensagem, estado, agendamento e regras de sala), executados pelo núcleo C++, e comandos de **jogo** (entidades e natives), solicitados a um adaptador de cliente da build exata e confirmados de volta ao servidor. A segunda fronteira precisa de permissões por operação, correlação de pedido/resposta, timeout, estado de entidade e execução na thread correta. Um comando recebido pela ponte não prova que o jogo o aplicou.

Não adicionei métodos como `SpawnVehicle` ou `CallNative` ao Runner: hoje seriam interfaces sem implementação. Em seguida, a fronteira de **servidor** foi ampliada em `native/` e no protocolo v6 para mensagens; o contrato interno v2 passou a oferecer armazenamento. O protocolo v5 continua aceito.

## Próximo trabalho verificável

1. Concluir o adaptador do ped local usando o caminho já demonstrado e confirmar teleporte e movimento em dois clientes do jogo. Registrar build, thread, chamadas e efeitos observados.
2. Investigar estaticamente uma operação de entidade de cada vez (criação, propriedade, remoção) e só então fazer ensaio controlado. Não tratar o ped marionete como criação.
3. Implementar timers persistentes e fila durável de eventos, com recuperação, cancelamento e limites; ver [plano de persistência](gamemode-persistence-design.md).
4. Definir modelo de autoridade de posição antes de expor mutação de posição a scripts: quem decide, quem confirma e como o servidor reage a divergências.

**Validação da pesquisa estática inicial:** REA percorreu a tabela de exportações com cobertura completa, sem executar o título; o bundle JSON foi exportado com 3 registros e 7.497 bytes e passou por `ConvertFrom-Json`. A análise estática e os ensaios anteriores com participante sintético não provam capacidades de jogo com dois clientes GTA VI. As alterações posteriores do servidor têm testes próprios; esses testes não mudam o limite da evidência sobre a engine.
