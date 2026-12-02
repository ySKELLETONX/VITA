# Diretório de servidores VITA

Lista que o VITA Launcher mostra. Node.js 22+, sem dependências; `vita-directory.exe` já inclui o Node.js.

1. O servidor com `VITA_DIRECTORY_URL` envia `POST /v1/announce` a cada 30 s, só com a porta.
2. O diretório chama de volta `http://<IP de quem chamou>:<porta>/v1/status` e guarda o que esse endereço responde. Nome e jogadores vêm daí, não do anúncio. O launcher usa a lista só para achar os endereços e consulta o `/v1/status` de cada servidor ele mesmo; por isso o modo de história (`server.story`) e o save inicial (`server.start_save`) vêm sempre do próprio servidor.
3. Sem anúncio válido por 90 s, o servidor sai da lista.

`scripts/Start-VitaServer.ps1` abre um diretório **local** em `127.0.0.1:7799`. `VITA_DIRECTORY_TRUST_ADDRESS=1` lista o `VITA_PUBLIC_ADDRESS` do servidor em vez do IP de quem chamou; só serve para rede privada.

## Lista pública

Para que servidores de outras pessoas apareçam, um único diretório precisa ficar acessível na internet, e todos apontam para ele. No Windows:

```powershell
$env:VITA_DIRECTORY_BIND = '0.0.0.0:7799'
.\vita-directory.exe
```

Em outro sistema: `VITA_DIRECTORY_BIND=0.0.0.0:7799 node server.mjs`.

- Não use `VITA_DIRECTORY_TRUST_ADDRESS` nele. Atrás de um proxy que grava `X-Forwarded-For`, use `VITA_DIRECTORY_PROXY=1`.
- Cada servidor define `VITA_DIRECTORY_URL=http://seu-dominio:7799` e precisa ter a porta (`VITA_PUBLIC_PORT`) acessível de fora.
- No launcher, troque `DIRECTORY` em `clients/launcher/src-tauri/src/brand.rs` antes de compilar, ou o jogador preenche **Endereço da lista de servidores**. O launcher aceita `https://`; o servidor anuncia somente por `http://`.

## Limites

Servidor aberto (`VITA_PUBLIC=1`) aceita qualquer pessoa na sala `VITA_LOBBY`. Desde a v8, o nickname tem dono (`VITA_ACCOUNTS`), e há banimento e administração ([mundo compartilhado](../../docs/shared-world.md#contas-administração-e-operação)); não há senha. O tráfego `ws://` não é cifrado. As demais salas seguem exigindo o token. Antes de abrir na internet, veja as pendências da etapa 5 em [roadmap](../../docs/roadmap.md).
