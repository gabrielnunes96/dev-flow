---
titulo: Concepts
descricao: Skill, agent, hook, script, MCP, plugin and profile — which piece solves which problem — and how each agent picks its model.
secao: Guides
ordem: 10
tipo: guia
---
Each piece solves a different problem. Mixing them is what makes automation fragile: a process rule in `CLAUDE.md` costs context in every message, a prohibition written only in text is forgotten, and a mechanical procedure left to the model varies on every run.

| Piece | What it is | Use it for | Do not use it for |
| --- | --- | --- | --- |
| `CLAUDE.md` and rules | Context that is always loaded | Project facts: architecture, conventions, pitfalls | Step-by-step process (make it a skill); prohibitions (make it a hook) |
| Skill | Procedure loaded on demand | “How to do X”: specify, plan, debug | Project facts |
| Reference | Text that skills and agents read when needed | A common method, without repeating it in each skill | Procedures |
| Script | Deterministic code called by the skill | What needs no reasoning: task queue, starting the application, HTTP batch | Decisions |
| Agent | Isolated context, restricted tools, returns a summary | Noisy work or work that must be independent: review, analysis, security | Things that need the whole conversation |
| Hook | Run by the program, not by the model | What must never happen; context at the start of the session | Guidance that allows exceptions |
| MCP | Connection to an external system | Reading and writing Boards, databases, internal APIs | Process |
| Plugin | Versioned package of all this | Reuse across projects and with the team | — |
| Profile | Contract between the generic process and the project | Commands, tracker, validation, safeguards | Free text |

## Why plugins, and not an MCP

An MCP gives the model *access* to systems. The development flow is *procedural knowledge*: how to specify, split, implement and validate. That is a skill. A custom MCP is only justified when access to something is missing.

## Design decisions

- **Generic process, project in the profile.** A new project does not require touching the plugin.
- **Specs and queue as files.** The queue survives compaction, session changes and lack of connection; Boards is an optional mirror.
- **Explicit approval points.** Push, merge and production deploy belong to the human.
- **Done is verifiable.** Acceptance criterion, test, validation, commit and record.
- **Deterministic where possible.** What is mechanical is a tested script.
- **Learning is a step.** `/fluxo:aprender` takes each correction to the right place: profile, `CLAUDE.md`, stack skill or plugin.

## Cost and models

Each specialist declares its model by family. The choice comes from the [accuracy and cost measurement](https://github.com/gabrielnunes96/dev-flow/blob/main/docs/demandas/modelo-e-documentacao/medicao.md) (in Portuguese) made with the behavior suite:

| Specialist | Model | Why |
| --- | --- | --- |
| `analista` | `haiku` | Reading and surveying: about 15% of the cost of opus, without losing a case |
| `revisor`, `depurador`, `testador` | `sonnet` | About 54% of the cost of opus; the tester failed on haiku |
| `arquiteto`, `seguranca`, `validador`, `limpador`, `designer`, `analista-de-logs` | `inherit` (the session's model) | Decision expensive to undo, finding expensive to miss, or no measured case |

This applies to Claude Code; other hosts use the model they choose. To change a specialist in your project, create `.claude/agents/<name>.md` with the same name and require review on that file. Do not use `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` for this: it is a measurement feature and would downgrade `seguranca` and `arquiteto` too. The details are in [hosts.md](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/hosts.md) (in Portuguese).
