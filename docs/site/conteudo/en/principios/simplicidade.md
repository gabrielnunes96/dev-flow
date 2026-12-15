---
titulo: Simplicity (no overengineering)
descricao: Why dev-flow writes the smallest code that meets the acceptance criteria and refuses abstraction "for the future".
secao: Principles
ordem: 1
tipo: principio
---
## What it is

Simplicity is delivering **the smallest code that meets the acceptance criteria**, following the pattern the project already uses. It is what YAGNI ("you aren't gonna need it") and KISS stand for: complexity only comes in when a written requirement asks for it, **today**.

The flow's quick test: *if I delete this, which acceptance criterion fails?* If the answer is "none", don't create it.

## Why dev-flow does it

AI agents write code fast — including code nobody asked for. An interface with a single implementation, a factory, a configurable "engine" or a layer that only forwards calls look like organization, but they cost on every read, test and future change. With agents that cost grows unnoticed, because the abstraction arrives finished and well named.

That is why the flow's reasoning method lists what **not** to do without a requirement: speculative abstraction, a new layer, configuration instead of code, early infrastructure (queue, cache, microservice), a new dependency for what ten lines solve, and handling impossible cases. Small, obvious duplication beats the wrong abstraction: simple code is easy to generalize later; the wrong abstraction is expensive to undo.

## When not to apply

- When the requirement exists: the functional spec asks for three export formats, or an ADR chose a queue because volume was measured. Then complexity is the solution, not the excess.
- Simplicity is not a shortcut. Validation at the boundary, real error handling, tests, security and the stack's rules remain mandatory — "simple" means few things, done well.
- On the third repetition of the same code, extracting it becomes the simple choice.

## Where the flow enforces it

- Section 8 of the [reasoning method](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/raciocinio.md) defines the rule and the list of what not to do.
- The [task cycle](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/task/SKILL.md) implements only the task's criteria and points to the method in the implementation step.
- The [reviewer](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/revisor.md) reports overengineering as a finding before the commit.
- The [architect](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/arquiteto.md) prefers the simplest reversible option that meets the criteria.
