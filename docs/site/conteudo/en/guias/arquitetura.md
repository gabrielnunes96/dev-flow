---
titulo: Architecture decisions
descricao: The three modes of /fluxo:arquitetura — record a decision, map the system as it is and review against quality requirements.
secao: Guides
ordem: 5
tipo: guia
---
`/fluxo:arquitetura` has three modes. The `arquiteto` agent only recommends complexity when a requirement demands it.

| Mode | What for | What it produces |
| --- | --- | --- |
| `adr <decision>` | Record a decision with alternatives and consequences | `docs/adr/NNNN-title.md`, from proposed to accepted |
| `mapa` | Document the system as it is | `docs/arquitetura.md`: context, containers, components, critical flows and operation |
| `revisar` | Audit against quality requirements | A report with findings by severity; each structural recommendation becomes an ADR or a request |

An accepted ADR is not edited: a new one replaces it, and the two point to each other. The reason is in [Recorded decisions](../principios/decisoes-registradas.md).

## When to use it

- A structural decision came up outside a request: queue or direct call, one database or two.
- The system has no documentation, or what exists does not match the code.
- A new volume, latency or availability requirement puts the design to the test.

Inside a request you do not need to call it: the technical step brings in `arquiteto` when there is a structural decision.
