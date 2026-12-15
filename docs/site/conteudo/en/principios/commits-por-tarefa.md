---
titulo: One commit per task
descricao: One task, one commit, one verifiable delivery — with a message that explains why and human permission before recording it.
secao: Principles
ordem: 4
tipo: principio
---
## What it is

Each plan task ends in **one commit**: small, atomic (it builds and passes the tests on its own) and with a message that says what changes and why. The format comes from the project profile (the default is `{mensagem} (#{id})`), and conventions such as Conventional Commits can be adopted through the same field.

## Why dev-flow does it

- **Reviewable**: one task's diff fits in the reviewer's head. A commit with three tasks and a refactoring does not.
- **Cheap to revert**: if a task broke something, `git revert` undoes just that task.
- **Traceable**: the message cites the task or work item id; the task card cites the hash. From requirement to code and back.
- **Diagnosable**: `git bisect` only helps when each commit is a coherent change that builds.
- **Human control**: the agent prepares the stage and **stops**. The commit only happens with the repository owner's permission. With a profile, pushing is the human's job; if the profile allows pushes, force pushes and pushes that hit the base branch are still blocked.

## When not to apply

- A fix after the commit becomes a new commit with the same id; published history is not rewritten.
- A cross-cutting change (rename, package update) is its own task with its own commit — not a ride-along in a functional task.
- In a throwaway spike or proof of concept, commit freely on a branch that will not be merged.

## Where the flow enforces it

- Step 6 of the [task cycle](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/task/SKILL.md): `git add` only the task's files, stop and ask for permission; one permission does not carry over to the next task.
- The [plan](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/plano/SKILL.md) cuts tasks by the rule "one task = one commit = one verifiable delivery".
- The [guard](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/hooks/guard.py) blocks every push when the profile leaves pushing to the human (the default) and, when it allows pushes, still blocks force pushes and pushes that hit the base branch.
- The [Git skill](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/stack-git/skills/git/SKILL.md) holds the method: atomic commits, conflicts resolved with tests, published history left untouched.
