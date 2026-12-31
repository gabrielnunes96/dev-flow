# Stacks mobile: iOS e Android — Plano de desenvolvimento

> Demanda: `stacks-mobile` · Base: técnica v1 · 30/12/2026 · Situação: **aprovado em 31/12/2026**
> Fonte da verdade das tarefas: `tarefas.json`.

## Ordem
T1 → T2 → T3 → T4 e T5. T2 e T3 alteram os mesmos catálogos, por isso ficam em sequência. Começa depois de `limpeza-no-fim`, porque as duas alteram o perfil, o README e os manifestos. Branch `stacks-mobile`.

## Tarefas
| ID | Tarefa | Stack | Depende de | Estado | WI | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| T1 | Citações de iOS, Android e Kotlin no levantamento | python | — | a_fazer | — | — |
| T2 | Plugin stack-ios | python | T1 | a_fazer | — | — |
| T3 | Plugin stack-android | python | T2 | a_fazer | — | — |
| T4 | Detecção na skill iniciar | python | T3 | a_fazer | — | — |
| T5 | Casos de avaliação e versões | python | T3 | a_fazer | — | — |

## Definição de pronto
Critérios cobertos por teste, suíte verde, revisão sem achado grave, `claude plugin validate .` e um commit por tarefa, com permissão.
