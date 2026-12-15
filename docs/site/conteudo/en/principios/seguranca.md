---
titulo: Security from the technical spec
descricao: STRIDE threat modeling in the technical spec, OWASP review of the diff and a guard that blocks what the profile forbids.
secao: Principles
ordem: 7
tipo: principio
---
## What it is

Security in dev-flow happens at three moments:

- **In the technical spec**, threat modeling with **STRIDE** (spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege) at each trust boundary, with the mitigation and the test that proves it.
- **In the diff**, review against the **OWASP Top 10** and the **OWASP API Top 10**: injection, authentication, per-resource authorization, sensitive data, configuration, dependencies and infrastructure as code.
- **Always**, a **guard** that blocks dangerous actions without relying on the model's memory.

## Why dev-flow does it

An agent with terminal access can read a `.env`, paste a token into a message or push to the wrong branch — not out of malice, out of haste. Rules written in the prompt get forgotten; a hook that blocks does not. That is why the project profile declares secret files, forbidden text and off-limits folders, and the guard enforces them before every tool call.

Modeling threats in the technical spec, not afterwards, is what makes mitigation cheap: it goes into the design and becomes an acceptance criterion, instead of a patch in the pull request.

## When not to apply

- There is no "don't apply" for security, but there is proportionality: a task that only changes documentation text does not need STRIDE modeling; the security agent comes in when the diff touches authentication, personal data, payments, upload, secrets or infrastructure.
- A risk accepted by the person responsible is recorded in writing; the flow does not decide business risk on its own.

## Where the flow enforces it

- The [security agent](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/agents/seguranca.md): threat mode (technical spec) and review mode (diff).
- The [guard](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/hooks/guard.py) blocks reading secrets, forbidden text, editing generated files and dangerous pushes; the [guard tests](https://github.com/gabrielnunes96/dev-flow/blob/main/tests/test_guard.py) prove each rule.
- The [task cycle](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/skills/task/SKILL.md): a critical or high finding blocks the commit.
