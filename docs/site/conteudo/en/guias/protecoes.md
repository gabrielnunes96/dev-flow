---
titulo: Safeguards
descricao: What the guard hook really blocks, where each block is configured and what to do when it stops you.
secao: Guides
ordem: 8
tipo: guia
---
A rule written in text can be forgotten by the model. The safeguards below are applied by the `guard` hook, which runs before every tool and really blocks.

| Blocks | Configured in |
| --- | --- |
| Every `git push` | `git.push = "humano"` (the default with a profile) |
| Force push (`-f`, `--force*`, `+refspec`, `--mirror`, `--all`) and pushes that update or delete the base branch | `git.push = "permitido"` and `git.branch_base` |
| Commit with a JWT, private key, AWS key or GitHub token in the added lines | Always, even without a profile |
| Reading, searching or editing inside forbidden directories | `protecao.diretorios_proibidos` |
| Forbidden text in the input of any tool | `protecao.textos_proibidos` |
| Editing generated code by hand (SDK, proxy, generated migration) | `protecao.gerados` |
| Reading a secrets file through the chat | `protecao.segredos` |

> [!NOTE]
> If the profile cannot be read, the guard warns and lets the tool go on. Keep the profile valid with `perfil.py validar`.

## Process rules

These do not depend on the hook, but the flow follows them at every step:

- commit only after you say “pode commitar” (you may commit);
- `terraform apply` and production deploys, never from the session;
- database validation only on a development database.

## What the cleanup never deletes

The cleanup script checks every item again right before deleting it. Deletion is permanent, so these limits hold even with your approval:

- versioned files, specs, secrets and the profile's validation data;
- Git and agent configuration, and everything outside the project;
- the history and memory of AI tools.

Temporary folders of AI sessions tend to take up a lot of space. `/fluxo:limpar` shows them with size and date, and only the ones you approve are deleted. The current session, folders in use and those changed in the last 24 hours are not offered. For now, this recognizes Claude Code on Linux and macOS.

Agent worktrees also need approval, and they stay if they have pending changes or a commit that exists only there.

## When it blocks you

The guard is applying the profile. If the rule is wrong, adjust `protecao` in `.claude/projeto.json`. If the block is on `git push`, do the push yourself in the terminal.

Security starts before the hook: see [Security from the technical spec](../principios/seguranca.md).
