---
titulo: Common problems
descricao: Frequent messages and situations in dev-flow and how to solve each one.
secao: Guides
ordem: 11
tipo: guia
---
The messages appear in Portuguese, so they are quoted as they show up.

## The hook says “Projeto sem .claude/projeto.json”

The project has no profile. Run `/fluxo:iniciar` at the project root. Without a profile, only the protection against secrets in commits applies.

## The profile validator reports an error

The message names the field and the accepted values (for example, `ci.provedor: 'jenkins' inválido`). A warning does not block; an error blocks the task cycle. Compare with the [profile reference](../perfil.md).

## The guard blocked an action I wanted

It is applying the profile. If the rule is wrong, adjust `protecao` in `.claude/projeto.json`. If the block is on `git push`, do the push yourself in the terminal. See [Safeguards](protecoes.md).

## The stack skill did not load

Check that the plugin is installed (`claude plugin install stack-X@dev-flow`) and that `X` is in the profile's `stacks`. Without the plugin, the cycle goes on with the project's conventions and says so at the end.

## Validation says “SEM ACESSO: token não gerado (VPN?)”

No access: the token script could not reach the environment. Connect the VPN and ask to validate the task again. Until then, the task stays recorded as not validated.

## I changed the marketplace and the project did not see it

Skills and hooks load at the start of the session, so open a new session after updating:

- **Claude Code:** `claude plugin marketplace update dev-flow`.
- **Cursor with Team Marketplace:** use Refresh.
- **Copy in the project:** run `instalar_em_projeto.py` again.

## I want a stack that does not exist

Use `"outra"` (other) in `stacks` for now. Creating one takes a small plugin with a three-part skill: see [how to create a stack plugin](https://github.com/gabrielnunes96/dev-flow/blob/main/docs/novo-plugin-de-stack.md) (in Portuguese).
