# Limpeza no fim do fluxo — Especificação funcional

> Demanda: `limpeza-no-fim` · Versão 2 · 30/12/2026 · Situação: **aprovada em 31/12/2026** (v1 aprovada em 30/12/2026)

## 1. Objetivo
Terminar cada demanda sem sobras: logs de teste, arquivos temporários e mocks criados durante o trabalho saem do disco e não entram no PR, sem risco de apagar algo que ainda serve. Liberar também o espaço ocupado por arquivos temporários de ferramentas de IA.

## 2. Contexto
- Hoje só o especialista `depurador` tem instrução de apagar o que criou. As skills `task`, `entregar`, `depurar` e `pr` não têm etapa de limpeza.
- O fluxo grava em `.claude/local/` (log do serviço, relatórios de log, daily), que cresce sem ninguém apagar.
- "Ignorado pelo Git" não significa descartável: neste repositório, `.claude/local/` guarda também o material de um vídeo e anotações da VM. Arquivo não versionado apagado não volta.
- Ferramentas de IA deixam pastas de sessão no diretório temporário do sistema. Medição de 30/12/2026 na máquina do usuário: 1,6 GB, dos quais cerca de 1,4 GB numa única sessão. Essa pasta tem também cópias `.bak` de código e de arquivo de ambiente: o conteúdo é temporário, mas não é todo lixo.

## 3. Atores
| Ator | Papel |
| --- | --- |
| Usuário | Decide sobre os itens em dúvida |
| Especialista de limpeza (novo) | Levanta, classifica e propõe |
| Script de limpeza (novo) | Aplica as proteções e apaga |
| Skills `task`, `depurar`, `entregar` e `pr` | Chamam a limpeza |

## 4. Escopo
**Dentro:**
- Sobras no projeto e em `.claude/local/`: logs e relatórios de teste, scripts e dados temporários, capturas de tela de validação, saídas de cobertura e mocks avulsos.
- Restos no código da demanda: `console.log`/`print` de depuração, teste marcado para rodar sozinho (`.only`), mock que nenhum teste usa.
- Uso avulso, pela skill `limpar`.
- Pastas de sessão e worktrees deixados por ferramentas de IA, e a aplicação local que o fluxo deixou rodando (v2).

**Fora (explícito):**
- Remover testes da suíte, mesmo os criados na demanda.
- Histórico de conversas, memória e configuração das ferramentas de IA.
- Branches, containers, volumes, imagens, bancos e dados em ambientes remotos.
- Caches de dependência e de build (`node_modules`, `.venv`, `bin/obj`).
- Logs de aplicação em servidor.

## 5. Regras de negócio
| ID | Regra | Origem |
| --- | --- | --- |
| RN-1 | Cada item cai em uma classe: **descartável** (apaga), **dúvida** (pergunta) ou **protegido** (nunca apaga) | proposta |
| RN-2 | Só é descartável o arquivo não versionado que o próprio fluxo criou, com registro dessa criação, ou que casa com um padrão declarado no perfil | proposta |
| RN-3 | Arquivo não versionado de origem desconhecida é dúvida, mesmo parecendo temporário | proposta |
| RN-4 | São protegidos: arquivos versionados, a pasta de especificações, segredos e dados de validação do perfil, `projeto.json`, configurações do host e tudo fora da raiz do projeto, inclusive por link simbólico. Única exceção: as pastas da RN-8 | proposta |
| RN-5 | Teste e mock usados pela suíte ficam. Mock versionado sem uso é removido por edição normal, com revisão e testes, nunca pelo script | proposta |
| RN-6 | A limpeza só começa com a validação concluída. Com teste falhando ou bug aberto, os logs ficam, porque são evidência | proposta |
| RN-7 | Log de execução anterior é descartável após o prazo do perfil (padrão: 7 dias) | proposta |
| RN-8 | Pasta de sessão de IA é sempre **dúvida**: pode ser de outro projeto. Só entra na lista a de ferramenta conhecida, do próprio usuário, fora de uso e sem alteração há 24 horas ou mais; nunca a da sessão atual | pedido do usuário; trava proposta |
| RN-9 | Histórico, memória e configuração das ferramentas de IA nunca são apagados; a limpeza só informa que a retenção se ajusta na própria ferramenta | proposta |
| RN-10 | Worktree de agente só sai se estiver sem alteração pendente e com os commits já presentes em outra branch ou no remoto, e com aprovação | proposta |

## 6. Requisitos funcionais
| ID | Requisito | Regras |
| --- | --- | --- |
| RF-1 | Registrar os arquivos temporários que o fluxo cria, para reconhecê-los depois | RN-2 |
| RF-2 | Listar os itens com caminho, tamanho, idade, classe e motivo, sem apagar nada (modo padrão) | RN-1, RN-3 |
| RF-3 | Apagar, com opção explícita, os descartáveis e os itens em dúvida que o usuário aprovou um a um | RN-1, RN-4 |
| RF-4 | Na `task` e na `depurar`: limpar depois da validação e antes do commit, só o que aquela tarefa criou | RN-6 |
| RF-5 | Na `entregar`: etapa própria entre as tarefas e o PR, cobrindo a demanda inteira e os logs vencidos | RN-6, RN-7 |
| RF-6 | Na `pr`: apontar sobras que entraram nos commits da branch | RN-5 |
| RF-7 | Apontar restos de depuração no diff, para correção antes do commit | RN-5 |
| RF-8 | Aceitar no perfil padrões descartáveis, padrões a manter e prazo dos logs | RN-2, RN-7 |
| RF-9 | Informar no fechamento o que saiu, o espaço liberado e o que ficou em dúvida | RN-1 |
| RF-10 | Listar as pastas de sessão de IA com tamanho, última alteração e maiores itens, e apagar as aprovadas uma a uma | RN-8, RN-9 |
| RF-11 | Listar os worktrees de agente do projeto e remover os aprovados pelo Git, sem forçar | RN-10 |
| RF-12 | Encerrar a aplicação local que o fluxo subiu, para liberar memória | RN-6 |
| RF-13 | Procurar arquivos de IA na skill `limpar` e no fim da `entregar`; na `task`, não | RN-8 |

## 7. Requisitos não funcionais
- Só biblioteca padrão do Python; funciona em Linux, macOS e Windows e nos hosts já suportados.
- Falha ao apagar um item é relatada e não interrompe os demais.
- Projeto sem a configuração nova no perfil continua funcionando, com os padrões.

## 8. Critérios de aceite
- **CA-1** (RF-1, RF-3) — Dado um log registrado pelo fluxo, quando a limpeza é aplicada, então ele é apagado e aparece no resumo.
- **CA-2** (RF-2) — Dado qualquer projeto, quando a limpeza roda sem a opção de aplicar, então nenhum arquivo muda.
- **CA-3** (RF-2) — Dado um arquivo não versionado sem registro nem padrão no perfil, quando a limpeza é aplicada, então ele continua no disco e é listado como dúvida.
- **CA-4** (RF-3) — Dado um arquivo versionado, um segredo do perfil ou um item da pasta de especificações, quando ele é pedido explicitamente para remoção, então o script recusa e devolve erro.
- **CA-5** (RF-3) — Dado um link simbólico que aponta para fora do projeto, quando a limpeza é aplicada, então o destino permanece intacto.
- **CA-6** (RF-5, RF-8) — Dado prazo de 7 dias, quando há logs registrados de 6 e de 8 dias de execuções anteriores, então só o de 8 dias é apagado.
- **CA-7** (RF-8) — Dado um arquivo que casa com padrão descartável e com padrão a manter, quando a limpeza é aplicada, então ele fica.
- **CA-8** (RF-6) — Dado um arquivo `.log` adicionado nos commits da branch, quando a skill `pr` confere a entrega, então ele é apontado antes da descrição do PR.
- **CA-9** (RF-7) — Dado um diff que acrescenta `.only` num teste, quando o levantamento roda, então a linha é apontada com `arquivo:linha`.
- **CA-10** (RF-4, RF-5) — As skills `task`, `depurar` e `entregar` citam a etapa na posição definida, conferido por teste do repositório.
- **CA-11** (RF-8) — Dado um valor inválido na configuração de limpeza, quando `perfil.py validar` roda, então ele aponta o campo com erro.
- **CA-12** (RF-10) — Dada uma pasta de sessão alterada há menos de 24 horas, em uso por um processo ou da sessão atual, quando ela é aprovada para remoção, então o script recusa.
- **CA-13** (RF-10) — Dadas duas pastas de sessão antigas e só uma aprovada, quando a limpeza é aplicada, então só a aprovada sai.
- **CA-14** (RF-10) — Dado um caminho de histórico, memória ou configuração da ferramenta de IA, quando ele é pedido para remoção, então o script recusa.
- **CA-15** (RF-10) — Dado um sistema sem nenhuma pasta de IA conhecida, quando a busca roda, então termina com sucesso e lista vazia.
- **CA-16** (RF-11) — Dado um worktree com alteração pendente ou commit que só existe nele, quando ele é aprovado para remoção, então o script recusa e diz o motivo.
- **CA-17** (RF-12) — A skill `entregar` manda encerrar a aplicação local antes do PR, conferido por teste do repositório.

## 9. Impacto em consumidores
Projetos que já usam o `fluxo` ganham a etapa ao atualizar o plugin. O campo novo do perfil é opcional. README, guias do site (pt-BR e en) e catálogo precisam ser atualizados.

## 10. Dúvidas em aberto
| # | Dúvida | Para quem | Resposta |
| --- | --- | --- | --- |
| D-1 | Apagar os descartáveis sem perguntar e só confirmar os itens em dúvida? (recomendado: sim) | Usuário | Sim, em 30/12/2026 |
