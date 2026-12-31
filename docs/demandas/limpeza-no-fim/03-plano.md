# Limpeza no fim do fluxo — Plano de desenvolvimento

> Demanda: `limpeza-no-fim` · Base: técnica v1 · 30/12/2026 · Situação: **aprovado em 31/12/2026**
> Fonte da verdade das tarefas: `tarefas.json`.

## Ordem
T1 → T2 → T3 e T4 → T5 → T6. Primeira das duas demandas. Branch `limpeza-no-fim`.

## Tarefas
| ID | Tarefa | Stack | Depende de | Estado | WI | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| T1 | Campo limpeza no perfil | python | — | a_fazer | — | — |
| T2 | Script de limpeza do projeto | python | T1 | a_fazer | — | — |
| T3 | Restos de depuração e sobras na branch | python | T2 | a_fazer | — | — |
| T4 | Pastas de sessão de IA e worktrees | python | T2 | a_fazer | — | — |
| T5 | Especialista limpador, skill limpar e etapas do fluxo | python | T3, T4 | a_fazer | — | — |
| T6 | Documentação e versão 0.7.0 | python | T5 | a_fazer | — | — |

## Definição de pronto
Critérios cobertos por teste, suíte verde, revisão sem achado grave, `claude plugin validate .` e um commit por tarefa, com permissão.
