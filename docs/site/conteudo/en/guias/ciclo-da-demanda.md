---
titulo: The path of a request
descricao: From a request in plain text to the pull request, step by step — what each step produces, who takes part and where you approve.
secao: Guides
ordem: 2
tipo: guia
---
Do it all at once with `/fluxo:entregar` and the request in plain text, or go step by step. Each step writes a file in `{docs}/{slug}/`, so the work survives new sessions.

| Step | Command | What it produces | Who takes part | You |
| --- | --- | --- | --- | --- |
| Functional spec | `/fluxo:demanda` | `01-funcional.md`: rules (RN), requirements (RF), acceptance criteria (CA) as Given/When/Then, out of scope and open questions | — | Answer up to 4 questions per round and approve |
| Technical spec | `/fluxo:tecnica` | `02-tecnica.md`: components, contracts before and after, data, security, tests per criterion, risks, rollout; ADRs | `analista` per repository; `arquiteto` if there is a structural decision; `seguranca` if there is attack surface | Decide cost, deadline and product; approve |
| Plan | `/fluxo:plano` | `tarefas.json` and `03-plano.md`: one task = one commit = one verifiable delivery | Cards in Boards, if configured | Approve the order and the split |
| Tasks | `/fluxo:task todas` | Code, tests, one card and one commit per task | `testador`, `revisor`, `seguranca`, `validador`, `depurador` | Authorize each commit |
| Cleanup | `/fluxo:limpar` | Temporary files and old logs deleted, local application stopped | `limpador` | Decide on the items in doubt |
| PR | `/fluxo:pr` | `pr.md` and the pull request, opened after your push | The CI skill, to follow the pipeline | Push and merge |

> [!WARNING]
> The approvals are yours. Nothing is implemented before the functional spec, the technical spec and the plan are approved. Each approval is recorded at the top of its document. Between one and the next, the flow goes on without asking for confirmation.

## How to write a good request

Explain the problem and who has it, not the solution. Say what success is, what stays out and any deadline or volume constraint. Example:

> Analysts need to export the month's chargebacks to CSV to reconcile with the bank. Today they copy from the screen. It must respect the store filter and cannot exceed 50 thousand lines per file.

The flow asks what is missing (columns, date format, permission) and turns it into verifiable criteria.

## Documents of a request

```text
{docs}/{slug}/
  00-demanda.md     original text of the request
  01-funcional.md   rules, requirements, acceptance criteria, out of scope, questions
  02-tecnica.md     components, contracts, data, security, tests, risks, rollout
  03-plano.md       order, parallelism, definition of done
  tarefas.json      queue (source of truth): criteria, dependencies, state, commit
  cards/{id}.html   final description of each task
  pr.md             pull request description
docs/adr/NNNN-*.md  architecture decisions
```

## Next step

With the plan approved, each task follows [The path of a task](ciclo-da-tarefa.md).
