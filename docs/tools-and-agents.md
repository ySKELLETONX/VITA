# Ferramentas e agentes para o VITA

Inventário histórico de ferramentas consultadas em 27/11/2026. Desde então, REA/Frida foi usado em processos do VIctory e a ponte experimental passou a usar auxiliares Python; veja [as evidências](reverse-engineering.md). A coluna “Situação nesta sessão” abaixo se refere à sessão inicial, não ao estado de 29/11.

| Ferramenta | Uso proposto | Situação nesta sessão |
| --- | --- | --- |
| [REA](https://github.com/morluto/rea) | Agente via MCP com evidências e análise estática/runtime | Conectado e usado para inventário e imports PE |
| [Ghidra](https://github.com/NationalSecurityAgency/ghidra) | Desassemblagem, referências e pseudocódigo das funções candidatas | Não utilizado nem validado como engine nesta sessão |
| [GhidraMCP](https://github.com/LaurieWired/GhidraMCP) | Integração alternativa entre agentes e Ghidra | Pesquisado; não instalado. REA já cobre a conexão atual |
| [x64dbg](https://github.com/x64dbg/x64dbg) | Observação de um futuro executável Windows compatível | Não anexado ao alvo; não substitui runtime Xbox |
| [Frida](https://github.com/frida/frida) | Instrumentação quando existir processo suportado e observável | Não executado ou validado para este pacote Scarlett |

O REA forneceu identidade e evidências do alvo; Ghidra foi tentado em funções selecionadas, com timeouts registrados em [engenharia reversa](reverse-engineering.md). Para afirmações novas sobre o binário, registrar build, ferramenta, cobertura e limites.

Foi usado um agente paralelo com escopo restrito para implementar `tools/inspect_game.py` e testes sintéticos. O primeiro servidor, em Rust, foi implementado pelo agente principal. A migração para C++/JavaScript/C# (27/11/2026) foi iniciada por outro agente e concluída pelo agente principal, que portou os testes, unificou os gamemodes e removeu o Rust após a verificação. Dois agentes no mesmo diretório produziram edições simultâneas nos mesmos documentos; cada frente deve ter arquivos de responsabilidade definidos. O repositório ainda não tinha commits na remoção; por isso foi feito um backup fora dele. Trabalho futuro pode ser dividido em frentes com arquivos separados:

1. **Investigação da engine:** cada afirmação deve trazer hash da build, endereço/offset, ferramenta, evidência, confiança e limitações. Primeiro localizar runtime e ciclo de vida, depois input e entidades.
2. **Rede:** núcleo C++, protocolo, simulação, reconciliação e testes de perda/latência, usando o cliente de diagnóstico até a integração existir.
3. **Persistência/operação:** contas, permissões, gamemodes JavaScript/C#, migrations, observabilidade, implantação Linux e recuperação de sessões.
4. **Validação:** reproduzir cenários com dois clientes e testar incompatibilidade de build, desconexão, reconexão e carga.

Não há serviço autônomo de agentes instalado nem configuração com chaves de provedores no repositório. As ferramentas usadas aqui já estão disponíveis nesta sessão; os arquivos de instruções do projeto permitem retomar o trabalho sem depender da memória da conversa.
