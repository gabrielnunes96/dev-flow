---
titulo: Clean code
descricao: Names, small functions, handled errors and code that reads without its author around — and why that weighs more with agents.
secao: Principles
ordem: 3
tipo: principio
---
## What it is

Clean code is code someone else understands and changes without fear: **names** that say what the thing is, **functions** that do one thing, **errors** handled where they can be, no dead code and no comment that repeats the code. The criterion is not aesthetics; it is the cost of the next change.

## Why dev-flow does it

In dev-flow the writer is often an agent — and the maintainer is the team. Code that only makes sense with the conversation that produced it is debt: the conversation goes away, the code stays. The flow asks for part of this explicitly:

- **Follow the project's pattern**: new code copies the style of the most similar existing code; it does not introduce a second style, even a "more modern" one.
- **Read before writing**: before choosing an API, the agent reads the real code; it does not invent members or names.
- **Readability in review**: the reviewer points out names that lie about what they do, functions doing two things and duplication that will diverge.
- **Stack rules**: each stack skill carries its own checklist — the Python one, for example, asks for typing, no swallowed errors and no debug `print`.

The rest — comments that repeat the code, dead code, commented-out code — is good practice this guide recommends, not an automatic check of the flow.

## When not to apply

- Don't rewrite working code just to make it "cleaner" inside a task that did not ask for it: the diff grows, the review gets hard and risk goes up. Refactoring is its own task, with its own commit.
- Personal style rules are not worth more than the project's convention. If the project uses short names in a well-established domain, keep them.

## Where the flow enforces it

- The [project first](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/conhecimento.md) procedure says to follow the project's pattern before any preference.
- The readability and scope items of the [reviewer](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/revisor.md), before every commit.
- Each stack's review checklist — for example, the [Python](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/stack-python/skills/python/SKILL.md) one.
