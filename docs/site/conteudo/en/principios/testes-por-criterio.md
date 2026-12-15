---
titulo: Tests per acceptance criterion
descricao: Every acceptance criterion has a test that would fail if the criterion broke.
secao: Principles
ordem: 5
tipo: principio
---
## What it is

The functional spec ends in **verifiable acceptance criteria** ("given…, when…, then…"). Each one needs at least one test that **would fail if the criterion broke**. Line coverage is a consequence, not a goal.

## Why dev-flow does it

An agent can write many tests that pass without proving anything: tests that check the mock, that repeat the implementation or that never failed. Tying the test to the criterion changes the question from "is there a test?" to "**is this requested behavior protected?**".

The reasoning method completes it: the test covers the happy path, the edge cases that apply (empty, boundary, duplicate, concurrency, time zone, rounding) and at least one error. And the test must have failed at some point — by inverting the condition, mentally or for real — or it proves nothing.

## When not to apply

- Not every criterion is proven by a unit test: layout, accessibility and integration with the environment call for a browser check or validation in the environment, recorded on the card.
- A test that duplicates what the compiler or the type system already guarantees is noise.
- A criterion with combinatorial rules (many inputs, states, calculations) deserves a test matrix, not a single case — that is where the tester comes in.

## Where the flow enforces it

- The [technical spec](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/tecnica/SKILL.md) carries the test strategy per acceptance criterion.
- Step 3 of the [task cycle](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/task/SKILL.md): every criterion with at least one test, green suite before moving on.
- The [tester](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/testador.md) builds the matrix (partitions, boundaries, decision table, states, properties) when the rule is combinatorial.
- Section 9 of the [reasoning method](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/raciocinio.md): verify before saying it is done.
