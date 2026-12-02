# Roteiro manual: dois clientes no jogo

Este roteiro serve para **repetir e ampliar** os ensaios locais de 29/11/2026. Dois processos trocaram pedestres e veículos pela ponte Python; a sessão foi local, curta e teve quedas posteriores de causa ainda não determinada. Os testes de `tests/bridge/` usam memória sintética e não substituem observação no jogo. Consulte [as evidências](reverse-engineering.md#dois-clientes-reais-29112026) e [as quedas](reverse-engineering.md#quedas-após-o-teste-29112026).

## Preparação

1. Confirmar o SHA-256 da build de ambos os clientes em [engenharia reversa](reverse-engineering.md). Conferir no jogo o ponto de entrada pretendido; o terminal `(-2238.23,-650.92,3.16)` foi usado nos ensaios, enquanto `(-2600.9,-122.9)` na pista gerou nível de procurado. Não usar a origem da simulação como coordenada de engine.
2. Preparar servidor v7 em sala privada, com banco descartável ou modo `memory` e perfis isolados. Definir `VITA_AIRPORT_ENGINE` para o ponto conferido. Registrar configuração sem incluir o token.
3. Preparar cada cliente com seed pós-prólogo isolado e sair da cena do parapeito por controle do jogo antes do teleporte. Com `VITA_STORY_COMPLETE=1` no servidor, `Start-TwoClients.ps1 -Story auto` (padrão) usa o seed com a história concluída (`tools/story_save.py`); ele também nasce no parapeito. O seed `seed-aeroporto` foi observado retornando ao parapeito e não serve para este roteiro.
4. Registrar os PIDs e a versão local de `tools/vita_bridge.py`; executar uma ponte por PID com `--engine-teleport`, nomes diferentes, mesma sala e token no ambiente local. `scripts/Start-TwoClients.ps1` prepara esse par. Guardar stdout/stderr separados.

## Passos e critérios

1. Conectar Alice. Verificar `welcome`, seis leituras estáveis dentro de 3 m do ponto configurado e só então `ready_sent`. Se a posição voltar, não deve haver `ready_sent` nessa sessão.
2. Conectar Bob. Verificar a mesma ordem. Cada ponte deve registrar `peer_seen` para o outro e receber `engine.pose` com sequência crescente. Conferir visualmente, nos dois clientes, se o clone próprio aparece e acompanha deslocamento e heading sem saltos indevidos.
3. Solicitar um respawn de Alice. Enquanto a confirmação ocorre, observar a continuidade de envio de `pose` e recebimento de snapshots. Confirmar `local_respawn` seguido de `respawn_confirmed`. Se houver `respawn_rejected`, a sessão deve cair e reconectar; não interpretar a pose anunciada pelo servidor como posição observada no jogo.
4. Encerrar apenas a ponte de Bob. Alice deve receber `peer_left` e liberar a marionete. Reiniciar a ponte de Bob e confirmar novo `welcome`, nova verificação de seis amostras e novo `ready_sent`.
5. Interromper somente a conexão de teste de Alice e restaurá-la. Conferir backoff nos logs e nova confirmação de posição antes de `ready_sent` após reconexão. Registrar se o clone antigo foi removido e se há apenas um clone novo. Repetir com entrada e saída de veículo e troca de motorista.

## Logs e recuperação

Coletar: logs das duas pontes (sem token), logs do servidor para a sala de teste, horários de `welcome`/`ready_sent`/`pose`/`local_respawn`/`respawn_confirmed` ou `respawn_rejected`/`peer_left`/`reconnecting`, sequência e epoch, posições observadas e um vídeo curto de cada cliente. Anotar build, versões de Python e `websockets`, PIDs, ponto configurado e critério usado para verificá-lo. Não copiar saves, assets nem dados de perfis para o repositório.

Se um cliente ficar no prólogo, a posição for revertida, `ready` aparecer antes da confirmação ou ocorrer crash, interromper o ensaio, preservar logs e registrar o último evento observado. Não repetir teleporte sem entender a falha. Se o clone sumir, verificar `puppet_released`, remoção e recriação; o jogo ainda pode matar ou deslocar o clone.
