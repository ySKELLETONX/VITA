# Relatório da frente paralela — ponte VITA

**Registro histórico da ponte v5.** As pendências abaixo refletem a data dessa frente. Em 29/11/2026 houve seed pós-prólogo, teleporte sustentado, clones próprios de pedestres e veículos e ensaio com dois processos locais, com limitações e quedas posteriores em [engenharia reversa](../reverse-engineering.md). O roteiro atualizado está em [dois clientes](../two-client-test.md).

## Mudanças

- `tests/bridge/test_bridge.py`: simulação de Game e Writer em memória, incluindo ped local, pool e coordenadas locais com setor × 32; servidor WebSocket próprio em porta efêmera e banco SQLite em memória descartável. Exercita dois clientes, pose, entrada/saída, seis amostras, reversão horizontal ou vertical, respawn, desaparecimento da marionete, peer sem pose, queda, reconexão e epochs próximos. O fechamento dos sockets de teste ocorre fora do lock do servidor para evitar espera na finalização.
- `tests/bridge/test_native_server.py`: integração opcional de duas pontes com o servidor C++ v5 em um contêiner criado pelo teste, porta efêmera e `VITA_STORAGE=memory`. Confere ingresso, troca de pose, respawn e saída. Requer `VITA_BRIDGE_NATIVE_IMAGE`; sem essa variável, o teste é ignorado.
- `tests/bridge/test_writer.py`: exercita o `Writer.place` real em memória, incluindo conversão de setor, heading e preservação do quarto float nas linhas da matriz.
- `tests/bridge/test_pad_server.py`: simula Win32 e Frida para conferir espera, saída e falha da espera sem anexar a processo real.
- `tools/vita_interp.py` e `tests/bridge/test_interp.py`: buffer com atraso, extrapolação limitada, heading pelo menor arco, snap em saltos grandes e descarte de sequência antiga. A revisão corrigiu a seleção do intervalo quando há três ou mais amostras.
- `tools/vita_bridge.py`: integra interpolação; respawn agenda teleporte em worker para manter o fluxo de rede ativo, verifica o resultado e reconecta quando a posição não se sustenta. Respawns próximos são confirmados em sequência, sem duas rotinas escrevendo ao mesmo tempo. Limpa peers ao reconectar e exige nova confirmação antes de `ready`. A estabilidade agora considera x, y e z; a parada durante o ingresso impede `ready` posterior.
- `tools/pad_server.py`: substitui `os.kill(pid, 0)` por `OpenProcess(SYNCHRONIZE)` e `WaitForSingleObject`, como em `trace_aes.py`. Configura `argtypes`/`restype` para preservar handles de 64 bits, diferencia saída normal de falha de espera e fecha o handle mesmo se a anexação falhar.
- `docs/two-client-test.md`: roteiro de validação futura em dois clientes.

Antes da edição, `tools/vita_bridge.py` tinha última modificação UTC em **28/11/2026 01:55:20** e `tools/pad_server.py` em **28/11/2026 01:23:52**. Nenhum arquivo da frente do prólogo foi editado.

## Validação

| Comando | Saída |
| --- | --- |
| `python -m unittest discover -s tests/bridge -p 'test_*.py' -q` | 14 testes encontrados: 13 aprovados e 1 integração opcional ignorada (`OK (skipped=1)`, 2,184 s) |
| `$env:VITA_BRIDGE_NATIVE_IMAGE='vita-native:test'; python -m unittest discover -s tests/bridge -p 'test_*.py' -q` | 14 testes, `OK` (5,515 s); integração com servidor C++ v5 aprovada |
| `python -m py_compile tools/vita_bridge.py tools/vita_interp.py tools/pad_server.py tests/bridge/test_bridge.py tests/bridge/test_interp.py tests/bridge/test_native_server.py tests/bridge/test_pad_server.py tests/bridge/test_writer.py` | Código de saída 0, sem mensagens |

Nenhum C++ ou protocolo foi alterado; `docker build --target test .` não é exigido por esta frente. A suíte básica usa servidor simulado, banco descartável, coordenadas sintéticas e intervalos de amostragem abreviados. A integração opcional valida o transporte da ponte contra a imagem C++ v5 já disponível, com armazenamento em memória. Nenhum desses testes valida o jogo.

A imagem local `vita-server:latest` respondeu apenas com protocolo v4 e foi descartada para o teste de integração. A imagem `vita-native:test` anunciou `[4,5]` e passou. Ambas as instâncias descartáveis criadas durante a verificação foram encerradas.

## Pendências e sugestões

- O pulo do prólogo e a confirmação de controle livre permanecem na outra frente. Para a ponte, basta uma evidência clara de que ambos os clientes chegaram ao estado jogável; não derivar `ready` apenas de configuração ou pose retransmitida.
- Coordenadas reais do aeroporto e teleporte sustentado continuam sem demonstração. Só testar `VITA_AIRPORT_ENGINE` depois de verificar o ponto no jogo.
- Executar `docs/two-client-test.md` quando a frente do prólogo estiver pronta. A marionete usa ped existente e mantém IA própria; o teste sintético não prevê o comportamento visual ou físico.
