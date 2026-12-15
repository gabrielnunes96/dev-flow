---
titulo: SOLID
descricao: The five object-oriented design principles, how dev-flow uses them and when they get in the way.
secao: Principles
ordem: 2
tipo: principio
---
## What it is

SOLID gathers five code design principles:

- **S — single responsibility**: a unit has one reason to change.
- **O — open/closed**: behavior can be added without rewriting what already works.
- **L — Liskov substitution**: whatever implements a contract can take another's place without surprises.
- **I — interface segregation**: small contracts, the size of what each client uses.
- **D — dependency inversion**: the domain depends on abstractions it defines, not on infrastructure details.

## Why dev-flow does it

dev-flow **does not enforce SOLID** and has no check by that name. It asks for the ideas behind some of the principles in other ways, which hold in any language and paradigm:

- **Decompose before coding** (section 1 of the reasoning method): a step that decides **and** performs a side effect is split — the decision becomes a pure function, the effect stays at the edge. That is single responsibility applied to the data flow.
- **Each unit's contract** (section 2): precondition, postcondition and invariant written before changing the code — which, among other things, shows when an implementation would stop fulfilling the contract it claims to fulfil.
- **Readability in review**: the reviewer points out functions doing two things, names that lie and duplication that will diverge.
- **Coupling and cohesion in design**: the architect also compares alternatives by those criteria.

This matters more with agents: the model tends to put logic wherever the file is already open. Small units with a clear contract keep each change testable and easy to review — and that is what makes **one commit per task** possible.

## When not to apply

- When the principle turns into speculative abstraction. An interface with a single implementation, "so we can swap it later", breaks [simplicity](simplicidade.md); dependency inversion only pays off when there is a real second consumer or a test that needs the substitute.
- In small scripts, glue code and prototypes, a direct function beats five classes.
- When the project's pattern is different (functional, procedural, feature folders): the project's pattern wins.

## Where the flow enforces it

- Sections 1 and 2 of the [reasoning method](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/raciocinio.md): decomposition and each unit's contract; section 8 limits abstraction to what a requirement asks for.
- The readability item of the [reviewer](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/revisor.md), before every commit.
- The [architect](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/arquiteto.md), which weighs coupling and cohesion when comparing alternatives.
