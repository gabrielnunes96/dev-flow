---
titulo: CI/CD
descricao: Azure Pipelines, GitHub Actions and GitLab CI under the same rules — commands from the profile, secrets in the vault and production with approval.
secao: Guides
ordem: 7
tipo: guia
---
Set `ci.provedor` in the profile and install the matching plugin. All three follow the same rules:

- the pipeline uses the profile's `comandos`, the same ones you run on your machine;
- secrets only in the provider's vault;
- production with manual approval.

| | Azure Pipelines | GitHub Actions | GitLab CI |
| --- | --- | --- | --- |
| Skill | `/azure-pipelines:pipeline` | `/github-actions:actions` | `/gitlab-ci:gitlab` |
| Templates | dotnet, front and node, python, java, go, sql, docker, terraform, declarative database deploy, staged deploy | CI with a matrix per stack, docker image on GHCR scanned by Trivy, deploy per environment, declarative database deploy | one `.gitlab-ci.yml` with checks, tests, SAST, image and deploy |
| Secrets | Variable groups or Key Vault | Environment secrets and OIDC | Protected and masked variables and OIDC |
| Production approval | Approvals on the environment | Required reviewers on the environment | `when: manual` and a protected environment |
| Diagnosis | `az pipelines runs show` | `gh run view --log-failed` | `glab ci trace` |

> [!WARNING]
> Creating a pipeline, secret or environment and rerunning an execution are actions the team can see: the flow prepares everything and asks for your “yes”. Production approval is set up by you in the provider's interface, not in the YAML.

## When the pipeline breaks

Ask “the PR pipeline broke, find out why”. The skill reads the execution log and separates code problems from configuration problems. If it is code, the fix follows [the path of a task](ciclo-da-tarefa.md), with a test and a new commit.
