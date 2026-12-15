---
titulo: Always-current knowledge
descricao: How dev-flow keeps stack versions and news up to date without copying numbers into skill text — and why news becomes a suggestion.
secao: Principles
ordem: 9
tipo: principio
---
## What it is

What a model knows about a technology may be old — or too new for the project. dev-flow separates **method** (how to work with a stack, which changes little) from **volatile knowledge** (versions, LTS, end of support, news, which change every month):

- The method lives in the skills and agents, with neutral examples and no version numbers.
- The volatile part lives in one file per stack, `referencias/atual.md`, with a review date and a source.
- Before recommending anything, every specialist follows **project first**: the project's pattern, the version in use, the documentation of *that* version and only then the news.

## Why dev-flow does it

Writing "use version X" into a skill's text goes stale in months and nobody notices. And applying the latest release to a project on an earlier version breaks the build. The update cycle solves both sides:

1. **Survey**: a script queries endoflife.date and flags what changed in the version tables of each `atual.md`. Every month a workflow runs that survey only to warn: with findings, it opens an issue — it writes nothing.
2. **Curation**: a person (or agent) runs the update skill, which writes the tables, reads the official sources for the flagged changes and proposes the text.
3. **Behavior suite**: the specialists' evaluation cases run again, to prove the change did not make behavior worse.
4. **Pull request with human approval**: nothing reaches the main branch without someone approving it.

News the project does not use becomes a **suggestion** at the close, with gain, cost and risk — because changing the stack is the team's decision, not a side effect of a task.

## When not to apply

- A new project, or one that asked to follow news, can switch `sugerir` to `aplicar` in the profile (`conhecimento.novidades`): then the agent uses the latest supported version and records the choice.
- When the request explicitly asks for the new thing, it is applied — following the same steps.

## Where the flow enforces it

- The [project first](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/conhecimento.md) procedure, read by every specialist.
- The [version survey](https://github.com/gabrielnunes96/dev-flow/blob/main/scripts/atualizar_conhecimento.py) and the [behavior suite](https://github.com/gabrielnunes96/dev-flow/blob/main/scripts/avaliar_agentes.py).
- The [update skill](https://github.com/gabrielnunes96/dev-flow/blob/main/.claude/skills/atualizar-conhecimento/SKILL.md) and the [monthly workflow, which only warns](https://github.com/gabrielnunes96/dev-flow/blob/main/.github/workflows/conhecimento.yml).
- An example of a volatile knowledge file: the [Python atual.md](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/stack-python/referencias/atual.md).
