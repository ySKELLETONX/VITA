# Mundo compartilhado da sala (protocolo v8)

O servidor guarda o mundo de cada sala: hora, clima, vento, densidade, polícia, objetos ocultos e entidades (NPCs, veículos, objetos). Cada cliente aplica o mesmo estado, inclusive quem entra depois. O servidor **não verifica** que o jogo aplicou. Código: `native/server/shared_world.*`, `tools/world_sync.py`, `tools/world_engine.py`, `tools/spawner.py`, `tools/combat.py`. Evidência: [engenharia reversa](reverse-engineering.md#mundo-compartilhado-30112026).

## Ajustes da sala

Definidos por script C# (`Server.World(sala)`), ou antes de abrir o servidor por `VITA_WORLD_FILE`:

```json
{"rooms": {"*": {"police": {"mode": "off", "max_level": 0},
                 "time": {"seconds": 43200, "scale": 30, "frozen": false}},
           "corrida": {"traffic": {"enabled": false, "density": 0, "parked": 0, "shared": false}}}}
```

`*` vale para as demais salas. Uma chave ausente ou nula fica com o jogo.

| Chave | Campos | Efeito no jogo |
| --- | --- | --- |
| `time` | `seconds` 0–86399, `scale` (segundos de jogo por segundo), `frozen` | relógio pausado no jogo e acertado pelo do servidor |
| `weather` | `type` (hash de 8 dígitos do nome), `transition_ms` | transição só pelo tempo que falta; depois fixado, e reposto se o jogo trocar |
| `wind` | `speed`, `direction` em graus | velocidade e de onde sopra; ajusta a ficha do clima ativo, medido por `GET_WIND_SPEED` |
| `traffic` | `enabled`, `density` e `parked` 0–1, `shared` | abaixo |
| `pedestrians` | `density`, `scenario` 0–1 | fatores de densidade; com 0, os que já existem são removidos |
| `police` | `mode` `game`/`off`/`capped`, `max_level` 0–6 | limite de nível regravado a cada quadro, porque o jogo o restaura |
| `hidden` | até 64 de `model`, `position`, `radius` | objetos do mapa ocultos para todos |
| `combat` | `pvp` | dano entre jogadores; sem ele, ninguém se fere |

Ajuste feito por script permanece mesmo com a sala vazia, até o servidor reiniciar.

## Entidades e posse

`npc`, `vehicle` e `object`, até 256 por sala. Ids nunca se repetem. Objetos não têm dono. Para os demais:

- o servidor dá a **posse** ao cliente capaz (`entity.sync`) mais próximo, até 300 m, 4 vezes por segundo;
- troca de dono se ele sair, passar de 350 m ou outro estiver bem mais perto (menos de 60% da distância e 30 m a menos);
- cada troca, ou movimento ordenado pelo servidor, aumenta `owner_epoch`: estado de época antiga é ignorado;
- sem ninguém por perto, a entidade fica parada onde estava.

O dono executa a tarefa (`stand`, `go_to`, `heading`, `follow`, `flee`, `drive_wander`) e envia posição a 10 Hz; os outros interpolam. Cada cliente recebe as entidades a até 400 m (saem a 450 m).

**Vida:** é do servidor. Cada jogo mantém a própria cópia com vida cheia e informa a que perdeu (`entity_damage`, até 300 m); o servidor desconta e todos veem o mesmo resultado. Morte e fuga (`reaction: flee`) são iguais em todos.

## Tráfego

- `enabled: false` ou `density: 0`: fatores zerados, e a ponte remove os carros de ambiente que já existem (cerca de um minuto num lugar cheio). Carros de missão, do jogador e do VITA ficam.
- `shared: false`: cada cliente tem os próprios carros, com a mesma densidade.
- `shared: true`: em cada grupo de jogadores próximos, **um** cliente (anfitrião) deixa o jogo criar tráfego e oferece até 24 carros com motorista; os outros ficam sem tráfego próprio e recebem cópias. Se o anfitrião sai, outro assume o papel e a posse dos carros, com um motorista novo dirigindo. Não há carros estacionados nesse modo.

`ClearAreaAsync` remove, uma vez, veículos e/ou pedestres de ambiente num raio.

## Combate

A pose leva a arma na mão; o clone recebe a coleção de armas do jogo que entrega essa arma (32 armas mapeadas em `tools/weapons_e95020b2.json`; as outras viram mãos vazias). Com `pvp`, a vida que o clone perde no jogo de quem atira vira `player_damage`; o servidor confere sala, distância (300 m) e limite (1000 por segundo por atacante), e o jogo do alvo aplica. O servidor confia no valor informado por quem atira. Enquanto o jogador atira, a pose leva `fire` e o clone dispara para a frente do personagem (a mira da câmera não é lida); o disparo só é reproduzido com `--clone-shots` na ponte, porque não está provado que nunca fere. A pose de mira não é reproduzida.

## Mensagens

Servidor → cliente: `world` (`revision`, `settings`, `ambient_host`), `entities` (`upsert`, `state`, `remove`), `area_clear`, `ambient_ack`, `player_damage`. Cliente → servidor: `entity_state`, `entity_damage`, `ambient`, `player_damage`; o ingresso aceita `identity` e a pose aceita `weapon` e `fire` (até 300 m). Versões 4 a 7 não mudaram e não veem nada disso.

`VITA_STREAM_RADIUS` (0 desliga): jogadores v8 mais distantes que isso continuam na lista, sem posição.

## Contas, administração e operação

| Variável | Padrão | Significado |
| --- | --- | --- |
| `VITA_ACCOUNTS` | `off` (`optional` se aberto) | `optional`: o primeiro launcher a usar um nickname fica dono dele; `required`: não há visitantes |
| `VITA_ROOMS_FILE` | — | `{"rooms":{"vip":{"token":"24+ caracteres"}}}`: esse token só abre essa sala |
| `VITA_ADMIN_TOKEN` | — | liga `/v1/admin/*` e `/v1/metrics`; use `scripts/Vita-Admin.ps1` |
| `VITA_MAX_PER_IP`, `VITA_JOINS_PER_MINUTE` | 16, 40 | por endereço; o próprio PC é isento |
| `VITA_BACKUP_DIR`, `_MINUTES`, `_KEEP` | —, 0, 7 | cópias consistentes do banco com o servidor aberto |
| `VITA_TRUST_PROXY` | 0 | 1 aceita `X-Forwarded-For` de um proxy neste PC |
| `VITA_STORY_COMPLETE` | 0 | 1: todos com a história concluída, sem missões e tudo liberado; a ponte aplica no jogo |
| `VITA_START_SAVE` | — | pasta de saves de onde todos começam (`tools/story_save.py`); o launcher não usa o save do jogador |

O jogador continua só digitando o nickname: o segredo fica em `%APPDATA%\VITA\identity` e cada servidor recebe um valor derivado do próprio endereço. O servidor guarda só o hash. Perdeu o arquivo? O operador libera o nickname (`release`). Banir um nickname também barra os outros nicknames do mesmo segredo, inclusive os já registrados. Com contas desligadas, banir por id bane o IP e banir por nickname é recusado (`accounts_off`); quem apaga o segredo volta como outra pessoa, então combine com o banimento por IP. Dez tokens errados por minuto bloqueiam o endereço.

**TLS:** `vita-tls.exe` (`services/tls`) recebe `wss://` e fala com o servidor em `127.0.0.1`, com `VITA_TRUST_PROXY=1`. Lê o certificado de novo quando o arquivo muda; não expõe administração. É preciso ter um domínio e um certificado. Sem TLS, o segredo do nickname passa em claro.

**Personagens:** `gamemodes/csharp/Characters` guarda lugar, vida e totais por nickname, só de jogadores identificados (`Player.Identified`, `Player.StorageKey`). Com `VITA_START_SAVE`, o launcher recria o perfil do jogo a cada entrada, então o progresso que precisa durar fica no servidor, num gamemode como esse. Detalhes do modo em [arquitetura](architecture.md#história-concluída-vita_story_complete).

**Recursos dos scripts (Windows):** `VITA_SCRIPT_MEMORY_MB` (1024, somando descendentes; 0 desliga), `VITA_SCRIPT_CPU_PERCENT` (desligado), prioridade abaixo do normal e até 16 processos. Script que estoura o limite cai e é reiniciado; o servidor continua. Isso contém vazamentos, não ataques: gamemode continua sendo código confiável do operador.

**Atualizar:** `scripts/Update-VitaServer.ps1` confere o SHA-256, recusa caminhos fora da pasta, guarda versão e banco e volta atrás se o servidor novo não responder. O hash precisa vir de fonte confiável: não há assinatura digital.

**Restaurar:** pare o servidor, copie o backup por cima de `vita.db`, apague `vita.db-wal` e `vita.db-shm`, inicie.

## Transporte medido

`tests/load/load.mjs` (clientes falsos, mesma máquina, com dois jogos abertos) em 30/11/2026:

| Cenário | p50 | p95 | p99 |
| --- | --- | --- | --- |
| 32 jogadores numa sala | 43 ms | 71 ms | 97 ms |
| 128 jogadores em 4 salas (104 Mbit/s) | 81 ms | 160 ms | 256 ms |
| 8 jogadores, 60±15 ms por sentido | 146 ms | 191 ms | 218 ms |
| idem com 1% de paradas | 157 ms | 282 ms | 416 ms |
| idem com 3% de paradas | 157 ms | 347 ms | 429 ms |

Tick médio de 0,03 ms, máximo de 1 ms. A perda sobre TCP acrescenta 90–160 ms ao p95, coberto em parte pelo buffer de 100 ms. Conclusão: datagramas (QUIC) reduziriam o p95 com perda, mas não são o gargalo atual; o uso de banda (100–127 KB/s por jogador com 32 na sala) pesa mais e cai com `VITA_STREAM_RADIUS`. Decisão: permanecer em WebSocket. A perda foi simulada como parada de 250 ms (`tools/netsim.py`), não medida numa rede real.
