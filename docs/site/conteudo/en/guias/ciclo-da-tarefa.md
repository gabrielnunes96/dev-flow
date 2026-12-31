---
titulo: The path of a task
descricao: The steps every task goes through — implement, test, review, validate, clean up and commit with permission — and when the cycle stops.
secao: Guides
ordem: 3
tipo: guia
---
`/fluxo:task` takes the next ready task and always goes through the same steps. Use `/fluxo:task T3` for a specific one and `/fluxo:task todas` to go on until the queue is empty.

## The steps

1. **Preconditions.** Valid profile, clean git tree, token renewed if there is one, skill of each stack loaded (stack `X` → `stack-X:X`).
2. **Open the task.** The `plano.py proxima` script picks the ready one: dependencies done and not protected. Its state becomes “andamento” (in progress), in Boards too.
3. **Think before coding.** Precondition, postcondition and invariant of each unit that changes, and the edge cases that apply. That is where the tests come from.
4. **Implement.** Following the stack skill and the project's conventions, copying the most similar existing operation. No rule the functional spec did not ask for.
5. **Test.** Each criterion with at least one test that would fail without the change. For a rule with many combinations, `testador` designs the matrix.
6. **Review.** `revisor` always; `seguranca` in parallel when the change touches authentication, personal data, payment, upload, secrets or infrastructure. A critical or high finding blocks the commit until it is fixed or you accept the risk in writing.
7. **Validate in the environment.** `validador` follows `validacao.tipo`: HTTP batch, SQL script applied and reverted, command or screen in the browser.
8. **Clean up.** The task's temporary files are deleted, and debugging leftovers in the code (`console.log`, `.only`) go away before the commit. If something failed, the logs stay: they are evidence.
9. **Commit with permission.** Only the task's files are staged, and the cycle stops. The commit comes after you say “pode commitar” (you may commit). The push is yours.
10. **Record and go on.** `tarefas.json` marked as done with the hash, card saved (and published to Boards) and next task.

## When the cycle stops and asks

- There is no access to the environment to validate.
- A failure has no clear cause.
- The rule is ambiguous.
- Something falls outside the scope of the request.
- An item in the profile's `pare_e_pergunte` happens.

## In a hurry: tasks in parallel

`plano.py prontas` lists the tasks that do not depend on each other. Ask to “do the ready ones in parallel” and each goes to an isolated agent, in its own worktree; the commits come back in plan order.

Why one commit per task? See [One commit per task](../principios/commits-por-tarefa.md).
