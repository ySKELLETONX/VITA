# Vida, dano e natives para a API C# — análise estática (29/11/2026)

Este registro combina análise estática da build identificada abaixo com um ensaio posterior em **um** processo do jogo. O resultado de cada operação está na seção “Ensaio ao vivo”; a enumeração estática sozinha não demonstra execução ou segurança de `native.call`.

Alvo: `game_scarlett_master.exe`, SHA-256 `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993`. Desmontagem local (`pefile` + Capstone) e as tabelas de `vita-runtime/analysis/anim1`. Na análise nenhuma foi executada; três delas (`0x3c09f50`, `0x3c13be0`, `0x4bd88b0`) foram depois, ver "Ensaio ao vivo". Os nomes são equivalentes de GTA V/RDR2; o nome real nesta build é desconhecido. Scripts: `vita-runtime/analysis/api1`.

| RVA | Equivalente provável | Observado na desmontagem |
| --- | --- | --- |
| `0x3c09f50` | GET_ENTITY_HEALTH (ref) → int | resolve CDynamicEntity (`0x7ba630`); `0x2ba4e0` lê um par de floats por tipo de entidade; devolve o primeiro, truncado, com mínimo 1 se positivo |
| `0x3c13be0` | SET_ENTITY_HEALTH | slots: 0–1 entidade, 2 vida int, 3–4 agressor (ref), 5 e 6 booleanos. Vem logo depois de SET_ENTITY_HEADING (`0x3c13b80`, confirmado em jogo). Vida negativa é ignorada. Para tipo 3 (ped) chama `0x4befae0`, que limita a `0x88b860` e, ao reduzir com o slot 6 ativo, aplica dano por `0x2b836f0` |
| `0x3c14790` | SET_ENTITY_MAX_HEALTH | (ref, int); não exposto |
| `0x4bd88b0` | aplicar dano a ped | slots: 0–1 ped, 2 dano int, 3 componente, 4–5 agressor (ref), 6 booleano, 7 tipo; chama `0x4be15b0` → `0x2b836f0`. Agressor nulo e tipo negativo têm ramo próprio (tipo padrão `0x4c9ef866`) |
| `0x2b836f0` | rotina comum de dano | (alvo, agressor, float, tipo, componente, bool) → `0x14fdaf0` |
| `0x4bc8e80` | CREATE_PED (candidato) | (modelo, vec3, heading, …); não exposto, pois há caminho já executado |

**Incerto:** significado dos booleanos (5/6 e 6), efeito de componente 0, diferença vida/vida máxima no par lido por `0x2ba4e0`.

**Armas:** não identificadas. `0x4c12ba0`/`0x4c12ca0` consultam a tabela de definições por hash (`0x17896e0`) e parecem criar objeto/disparo. As constantes `joaat` de armas conhecidas só apareceram em código interno. A busca cobriu handlers até 2 níveis de chamada e as constantes até 6; isso não prova ausência.

**Veículos:** RVAs da outra frente (fila `0x7920b0`, natives `0x4a801f0`/`0x4a80260`), a documentar por ela.

**Natives:** `tools/natives_e95020b2.json` traz 6.831 pares hash → RVA; 15 handlers com hash repetido foram omitidos. O hash é a constante embutida em cada handler; a correspondência com hashes usados pelo bytecode não foi demonstrada. Alguns handlers podem exigir um contexto de script que a fila do jogo não fornece.

**Proposta de ensaio (um cliente isolado, nesta ordem):** ler vida do jogador; criar NPC e ler sua vida; `SET_ENTITY_HEALTH` no NPC e reler; dano pequeno no NPC; só depois no jogador.

## Ensaio ao vivo (29/11/2026)

Jogo PID 31168, build `e95020b2…`, servidor temporário (`vita-api-test:e3f22c`, memória, `csharp-host`), `vita_bridge.py --engine-teleport`. Autorizado pelo usuário só para esse jogo. Script e registros em `vita-runtime/analysis/api1` (`ensaio`, `bridge1..3.txt`, `obs1..3.txt`). O observador lê a memória do jogo, separado da ponte.

| Comando C# | Resultado |
| --- | --- |
| `GetMissionsAsync` | 4 conteúdos, iguais aos lidos por `story_watch.py` antes do ensaio |
| `TeleportAsync` | ida de 5 m e volta, erro 0,0 m; também saindo do carro |
| `CreateNpcAsync`, `StandStillAsync`, `GoToAsync`, `DeleteAsync` | clone surgiu a 3 m, andou ~2,3 m em 6 s e sumiu. `SetHeadingAsync` devolveu ok; o heading não foi medido |
| `CreateVehicleAsync`, `SeatOwnerAsync`, `DeleteAsync` | carro surgiu (~1,4 s), jogador no assento 0, carro removido vazio |
| NPC: ler, definir, dano | 130 → definir 110 → 110 → definir 130 → 130 → dano 5 → 125 |
| Jogador: ler, definir, dano, restaurar | 85 → definir 75 → 75 → dano 5 → 70 → restaurar 85 → 85 |

Os dois jogos abertos seguiam vivos 20 s após o fim. **Limites:** um cliente, um modelo de ped e um de carro, uma passagem por operação; vida conferida pela própria native de leitura, sem comparação com o HUD. Não testados: morte, agressor não nulo, vida de veículo, `native.call`, modelo fora de circulação.
