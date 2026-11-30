# Cliente de diagnóstico VITA (Node.js)

Requer Node.js 22 ou mais recente com `WebSocket` nativo. Não há dependências npm. O cliente de linha de comando seleciona v4 (padrão) ou v5 para pose sintética; o servidor aceita até v7. Este cliente simula movimento 2D e não se conecta ao jogo.

Defina `VITA_JOIN_TOKEN` com o token do servidor e execute:

```powershell
$env:VITA_JOIN_TOKEN = '<token do servidor>'
node clients/diagnostic/client.js ws://127.0.0.1:7788/v1/ws amigos Alice --protocol 5 --fake-pose --duration 10 --expect-peers 2
```

`--protocol 5` seleciona o relay de pose. `--fake-pose` exige v5 e envia, a 10 Hz, uma pose **sintética** derivada da posição da simulação recebida no último snapshot (`z=0`, heading sintético). O cliente valida e imprime poses de motor recebidas dos pares. Essas poses não são coordenadas verificadas do GTA; o resumo final mantém `engine_respawn_verified=false` e `game_adapter=not_implemented`.

Os três argumentos posicionais opcionais são URL (padrão `ws://127.0.0.1:7788/v1/ws`), sala (`amigos`) e nome (`Jogador`). `--duration`, `--respawn-after` e `--ready-after` aceitam segundos em `(0, 86400]`; `--expect-peers`, `--max-peers` e `--expect-left` aceitam inteiros de 1 a 256. `--respawn-after` deve ser menor que `--duration`. A última linha da saída é um resumo JSON. Uma expectativa não atendida produz código de saída diferente de zero.

O smoke isolado roda em `scripts/Test-Vita.ps1` ou manualmente com:

```sh
node clients/diagnostic/smoke.js /caminho/para/vita-server
```

Sem argumento, ele usa `VITA_SERVER`. Inicia um servidor temporário em memória com token sintético, conecta dois clientes v5 com pose sintética e um v4 na mesma sala, além de um v4 em outra sala. Verifica identidades, relay, respawn, isolamento, saída e limpeza. Não lê `.env` nem altera arquivos do servidor.
