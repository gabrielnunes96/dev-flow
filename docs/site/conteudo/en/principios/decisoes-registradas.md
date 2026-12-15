---
titulo: Recorded decisions (ADR)
descricao: Every structural decision becomes an ADR with context, alternatives, trade-offs and consequences — for whoever comes later.
secao: Principles
ordem: 8
tipo: principio
---
## What it is

An **ADR** (Architecture Decision Record) is a short text that records an architecture decision: the context, the alternatives considered (at least two), the criterion, the choice and the consequences — positive, negative, risks and how to revert.

## Why dev-flow does it

Six months later, nobody remembers why the queue was not used, why the cache has that lifetime or why the site is not versioned. Without a record, the decision is made again (sometimes the other way around) or becomes a taboo nobody dares touch.

With agents there is one more reason: the model has no memory between sessions. The ADR is the project's memory, read by the architect before proposing something new. And it forces a real comparison of alternatives, which keeps the first idea from becoming the design by inertia.

## When not to apply

- A small, reversible decision (variable name, local log format) does not need an ADR; the commit and the review are enough.
- An ADR is not a specification: what the system does lives in the functional and technical specs; the ADR only keeps the why of a structural choice.
- Product, cost or deadline decisions belong to the responsible human; the ADR records them, it does not decide.

## Where the flow enforces it

- The [architecture](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/arquitetura/SKILL.md) skill writes ADRs from the flow's [template](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/templates/adr.md).
- The [architect](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/arquiteto.md) compares alternatives by consistency, failures, scale, security, cost and reversibility and returns ready ADRs.
- Section 7 of the [reasoning method](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/raciocinio.md): real options, criterion, choice and reason.
- dev-flow's own ADRs live in [docs/adr](https://github.com/gabrielnunes96/dev-flow/tree/main/docs/adr).
