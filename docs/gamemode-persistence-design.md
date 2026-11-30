# Persistência de gamemode: estado e timers

**Estado em 29/11/2026:** a migration `0003`, armazenamento com revisão e acesso por workers JS/C# e pelo host C# persistente foram implementados. As seções de integração abaixo preservam o plano original e devem ser lidas como histórico; timers duráveis e fila durável de eventos seguem propostos.

## Substrato implementado

`Storage::gamemode_get(mode, scope, key)` devolve um documento JSON e sua revisão,
ou ausência. `gamemode_put(..., value, expected_revision)` cria somente com revisão
esperada `0`; com revisão positiva, atualiza apenas se ela ainda corresponder à
linha. Conflitos devolvem ausência sem alterar o valor. A revisão cresce a cada
atualização. Uma chamada grava uma chave atomicamente; ainda não há transação
entre chaves ou exclusão de chaves. Scripts acessam a API por `context.storage` no JS, `GamemodeContext.Storage` no Runner C# e `Server.Storage` no host persistente.

A migration `0003_gamemode_state.sql` cria `vita_gamemode_state` com chave primária
`(mode, scope, key)`, valor `JSONB`, revisão e horário de atualização. Cada parte
da chave aceita 1–64 caracteres ASCII alfanuméricos, `_`, `-`, `.` ou `:`. O
documento serializado aceita até 16 KiB. O chamador deve fornecer um identificador
estável de modo, não o nome de um jogador nem um ID de conexão. Uma sala pode usar
`scope="room:<nome>"`; dados globais podem usar `scope="global"`. O modo
`memory` aplica as mesmas regras em RAM, mas perde tudo ao encerrar o processo.

O servidor atende `storage_get` e `storage_put` dos workers durante o callback. Cada gravação é imediata; uma falha posterior do callback não a desfaz. O host persistente usa a mesma camada de armazenamento. Os scripts não acessam o arquivo do banco.

## Plano original de integração e garantia de eventos

1. `mode` e `scope` são fixados pelo servidor, e o worker fornece apenas a chave validada. Este item foi implementado pela bridge v2.
2. A proposta original de adiar gravações até o fim do callback não foi adotada. `put` confirma imediatamente, inclusive em `pre_join`; scripts devem lidar com conflitos de revisão e com o fato de que um ingresso pode falhar depois da gravação.
3. Se o estado precisa refletir **todos** os eventos do mundo, substituir o fluxo
   atual de notificações descartáveis por uma fila durável. Hoje
   `ScriptEvents::on_world_event` descarta eventos acima de duas chamadas em
   andamento; `World::emit` ignora exceções do sink. Além disso, `activate`,
   `respawn` e `remove` alteram o mundo em memória antes de emitir o evento.
   Portanto, gravar na fila dentro do sink ainda deixa uma janela de perda em
   caso de queda ou falha do banco. A garantia forte exige reorganizar esse
   ponto de confirmação, ou declarar explicitamente que o estado derivado de
   eventos é de melhor esforço. Não usar a tabela de sessões como substituto:
   ela registra conexões, não identidade durável de personagem.

## Timers persistentes propostos

Adicionar uma migration posterior com `vita_gamemode_timers`:
`(mode, scope, timer_key)` como chave primária, `generation BIGINT`, `due_at
TIMESTAMPTZ`, `payload JSONB`, `claim_token UUID NULL`, `lease_until TIMESTAMPTZ
NULL`, `attempts INTEGER`, `last_error TEXT NULL`. Limitar tamanho do payload,
quantidade de timers por modo e intervalo admitido. Agendar, reagendar ou
cancelar deve ocorrer na mesma transação que a alteração de estado que causou o
timer. Incrementar `generation` ao reagendar; cancelar remove a linha ou a marca
como cancelada. O relógio de vencimento é o do banco, e o servidor
deve acordar por `due_at` mesmo sem clientes conectados.

Um despachante seleciona timers vencidos com `FOR UPDATE SKIP LOCKED`, grava um
token de claim e um lease curto, então libera a transação antes de iniciar o
worker. A resposta do callback só é aplicada se `generation` e `claim_token`
ainda coincidirem. Estado, novos timers e confirmação do timer atual entram na
mesma transação; uma falha devolve o timer à fila após backoff limitado. O
callback pode executar mais de uma vez após falha, então ele deve ser puro:
sem efeitos externos diretos. Não executar callback mantendo lock de banco.

## Testes de aceitação para a próxima etapa

- Migração em banco novo, SQLx legado e esquema nativo anterior; segunda
  inicialização sem reaplicação. `tests/storage/storage.test.mjs` cobre a
  compatibilidade atual, e `gamemode-storage.test.mjs` exercita a API com banco
  descartável via `PG_ADMIN_URL`.
- Concorrência: dois callbacks leem a mesma revisão; uma gravação vence, a
  outra recebe conflito e não sobrescreve. Isolamento entre modos e salas,
  documento acima de 16 KiB recusado e leitura após reiniciar `Storage`.
- Timers: vencimento após reinício e sem jogadores, reagendamento que invalida
  claim antigo, cancelamento durante worker, duas instâncias disputando o mesmo
  timer, falha/timeout e nova tentativa, e confirmação atômica com mudança de
  estado. Usar relógio controlado ou prazos curtos em banco descartável; nunca
  usar o banco de `artifacts/server` para esses testes.
