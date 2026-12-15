---
titulo: Get started
descricao: Install dev-flow in Claude Code or Cursor, choose your project's plugins and run the first request.
secao: Start here
ordem: 1
tipo: guia
---
dev-flow is a plugin marketplace. Install the core (`fluxo`) once, add one plugin per stack in your project and run `/fluxo:iniciar`. The commands and the documents the flow writes are in Portuguese.

## Installing in Claude Code

1. Add the marketplace and install the core. It brings the process skills, the agents, the hooks and the scripts.

```bash
claude plugin marketplace add gabrielnunes96/dev-flow
claude plugin install fluxo@dev-flow
```

Using a local clone or a fork? Replace `gabrielnunes96/dev-flow` with its path or URL.

2. Install one plugin for each stack, plus the one for your CI. The rule is simple: stack `X` in the profile needs the plugin `stack-X`. The [builder](#build-your-installation) below generates the commands.
3. In the project, run `/fluxo:iniciar` and follow [Setting up a project](guias/configurar-projeto.md).

To update later:

```bash
claude plugin marketplace update dev-flow
```

## Build your installation

Check what your project uses. The commands, the start of the profile and the team's configuration file show up ready to copy.

{{montador}}

Prefer to read before choosing? The [catalog](catalogo.md) describes each plugin.

## Installing in Cursor

There are three ways:

- **Team Marketplace** (Teams and Enterprise plans): in the dashboard, import the repository `https://github.com/gabrielnunes96/dev-flow`. The manifest is `.cursor-plugin/marketplace.json`.
- **Third-Party Imports**: install the plugins through Claude Code and, in Cursor's agent settings, keep on the option that includes third-party plugins, skills and configuration.
- **Copy in the project** (vendored), for cloud agents or any remote environment. In a clone of dev-flow:

```bash
python -I scripts/instalar_em_projeto.py --projeto /path/to/product --plugins fluxo,stack-python
```

The command writes the skills to `.agents/skills` and, if it does not exist yet, `.cursor/hooks.json`. Add `--azure` to include Boards and Pipelines.

## For the whole team

Version the `.claude/settings.json` the builder generates: whoever opens the project gets the marketplace and the plugins. In Cursor, the equivalent is the Team Marketplace.

## Your first request

1. `/fluxo:iniciar` creates the project profile.
2. `/fluxo:entregar` with the request in plain text goes through everything and stops only at the approvals. To go step by step, see [The path of a request](guias/ciclo-da-demanda.md).
3. You approve the functional spec, the technical spec and the plan, authorize each commit and do the push.
