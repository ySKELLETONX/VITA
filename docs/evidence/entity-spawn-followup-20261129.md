# Seguimento estático: liberação de um ped (29/11/2026)

**Escopo desta evidência:** o arquivo demonstra um caminho estático de liberação de slot. A criação e remoção observadas posteriormente no jogo estão registradas separadamente em [engenharia reversa](../reverse-engineering.md#criação-e-remoção-de-ped-29112026); não são prova adicional dos sites específicos abaixo.

**Alvo e escopo.** `E:\GTA\GTA\game_scarlett_master.exe`, PE x64, base preferida `0x140000000`, SHA-256 `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993`. A identidade e o formato foram conferidos pelo REA `inspect_with_objdump` (`file_headers`), Evidence `ev_969f0a541a3adc3c66560bdbc7c041213e035a5ebef6a0e1ce75dbf428656416`: digests antes/depois iguais, comando concluído sem truncamento. Autenticidade do pacote não verificada. RVAs abaixo valem apenas para esses bytes. A operação investigada foi **liberação/destruição de ped**, sem análise de spawn de veículo ou de outro tipo.

**Método.** Leitura do arquivo com `pefile` 2024.8.26 e Capstone 5.0.7, endereços calculados a partir da base PE, limites de funções conferidos na `.pdata`. O REA vinculou a identidade do artefato; as instruções abaixo foram decodificadas localmente dos bytes dessa mesma imagem. O método é estático: nenhum processo do jogo foi aberto, nenhuma função foi chamada e não houve importação Ghidra. A identificação do pool em RVA `0xabb6918` como pool de peds e da vtable `0x62f7170` como vtable do ped vem de [`docs/reverse-engineering.md`](../reverse-engineering.md), que registra observações anteriores; esta investigação não repetiu a confirmação em execução.

## Caminho comprovado nos bytes

| RVA | Observação estática |
| --- | --- |
| `0x1fae9d0` | Função no intervalo `.pdata` `0x1fae9d0–0x1fae9f8`. Em `0x1fae9e5`, `lea rax,[rip+0x4348784]` resolve a vtable `0x62f7170`; em `0x1fae9ec`, grava o endereço em `[rsi]`. Isto instala uma vtable, não demonstra por si só criação ou publicação de um ped. |
| `0x62f7170` | O primeiro ponteiro de 64 bits da vtable é VA `0x14282e230`, portanto RVA `0x282e230`. É uma aresta estática de despacho virtual; o site que faz a chamada indireta para esta entrada não foi identificado. |
| `0x282e230` | Função `0x282e230–0x282e300` na `.pdata`. Salva `this` de `rcx` em `rsi` e o valor de `edx` em `edi`; chama `0xe6d470` em `0x282e23c`. Somente se `edi != 0`, executa a liberação do slot abaixo. |
| `0xe6d470` | Chama `0xe6d4a0` com `rdx=this` para retirar associações em estruturas auxiliares (inclui `lock btr` em `0xe6d50a`), depois salta para `0x51f2bc0`; essa função substitui `[this]` por outra vtable e segue para limpeza adicional. O significado completo dessas associações não foi mapeado. |
| `0x282e249–0x282e2f0` | `mov rcx,[rip+0x83886c8]` lê o ponteiro global de pool em `0xabb6918`. A rotina calcula `(this − pool.base) / pool.stride`, usa o índice para atualizar o dword de flags em `pool.flags[index]` (`0x282e2db`), decrementa atomicamente `[pool+0x10]` (`0x282e2a2`) e atualiza `[pool+0x20]` por `lock cmpxchg` (`0x282e2de`). Se `[pool+0x18]` não for nulo, chama `0x189080` em `0x282e2f0`. |

Assim, há um **caminho de destruição e devolução de slot ao pool de peds**: entrada virtual da vtable → `0x282e230` → limpeza `0xe6d470`/`0xe6d4a0`/`0x51f2bc0` → atualização do pool em `0x282e230`. O vínculo com peds é sustentado pela vtable e pelo pool identificados anteriormente, mais a referência RIP exata ao pool nesta função. Os endereços são funções ou sites provados para esta build; não constituem assinatura de API pública.

## Limite da conclusão

Não foi identificado o chamador de alto nível que solicita o despawn, nem um site de `call [vtable]` resolvido para o primeiro slot. A varredura de `CALL rel32` do arquivo para `0x282e230` não encontrou chamada direta; não cobre despacho virtual ou outros caminhos indiretos. Não se sabe quem passa `edx != 0`, quando a remoção é segura, qual thread a executa, quem possui o objeto, nem se a liberação do slot coincide imediatamente com o desaparecimento visual ou físico. O construtor que instala a vtable **não** é uma função de spawn demonstrada. Nenhuma assinatura tipada, native ou caminho de criação foi inferido.
