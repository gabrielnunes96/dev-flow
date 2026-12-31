---
titulo: Day to day
descricao: The most used dev-flow commands and natural language requests that work.
secao: Guides
ordem: 6
tipo: guia
---
## Commands

| You want to… | Command |
| --- | --- |
| Set up a project | `/fluxo:iniciar` |
| Take a request to the pull request | `/fluxo:entregar <request>` |
| Only the functional spec, the technical spec or the plan | `/fluxo:demanda` · `/fluxo:tecnica` · `/fluxo:plano` |
| Know where you stopped | `/fluxo:status` |
| Next task, a specific one, or until done | `/fluxo:task` · `/fluxo:task T3` · `/fluxo:task todas` |
| Fix a bug at its root cause | `/fluxo:depurar <error>` |
| Record an architecture decision | `/fluxo:arquitetura adr <decision>` |
| What to say at the daily | `/fluxo:daily` |
| Clean up temporary files and free disk space | `/fluxo:limpar` |
| Pull request description | `/fluxo:pr` |
| Turn a correction of yours into a rule | `/fluxo:aprender` |
| Create, adjust or diagnose the pipeline | `/azure-pipelines:pipeline` · `/github-actions:actions` · `/gitlab-ci:gitlab` |
| Theme or interface review | `/design:design` |

The full list, with the description of each skill and agent, is in the [catalog](../catalogo.md).

## Requests in natural language

You do not need to memorize commands, and you can call any agent by name. Requests like these work:

- “Call the architect: is a queue or a direct call better to notify the stock system?” You get alternatives, pros and cons and a ready ADR.
- “Run the security agent on the diff before I commit.” You get OWASP findings by severity, with file and line.
- “Build the test matrix for the discount rule in T4.” The tester crosses partitions, limits and combinations.
- “The PR pipeline broke, find out why.” Your CI skill reads the log and separates code problems from configuration problems.
