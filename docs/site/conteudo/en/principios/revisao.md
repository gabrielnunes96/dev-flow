---
titulo: Review before the commit
descricao: A specialist who did not write the code checks criterion by criterion, simulates the execution and looks for real bugs before recording.
secao: Principles
ordem: 6
tipo: principio
---
## What it is

Before every commit, a reviewer who **did not write the code** checks the diff against the task's acceptance criteria, the project's conventions and the stack checklist. It simulates the execution (happy path, edge and error), looks for real bugs — N+1, concurrency, swallowed errors, broken contracts — and returns findings with `file:line`.

## Why dev-flow does it

Whoever writes the code sees what they meant to write, not what they wrote. With agents it gets worse: the same context that produced the mistake tends to confirm it. A separate specialist, with its own instructions and read-only access, breaks that loop.

Reviewing **before** the commit is also cheaper than reviewing in the pull request: the finding goes back to the same task, the tests run again and the commit is born fixed. When the diff touches authentication, personal data, payments, upload, secrets or infrastructure, the security agent reviews in parallel.

## When not to apply

- Automated review does not replace human review of the pull request; it makes it shorter and focused on decisions, not obvious bugs.
- A finding that does not hold is dismissed with the reason recorded at the close — it is not fixed out of obedience.
- In a purely mechanical, generated change (a file synced by a script), review the source and the generator, not the output.

## Where the flow enforces it

- Step 4 of the [task cycle](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/task/SKILL.md) runs the reviewer (and security, when it applies) before the commit.
- The [reviewer](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/revisor.md) defines the method: criterion by criterion, simulated execution, stack checklist.
- The [behavior suite](https://github.com/gabrielnunes96/dev-flow/tree/main/plugins/fluxo/evals/revisor) measures whether the reviewer finds real bugs and refrains from inventing demands (for example, migrating the project to a new technology).
