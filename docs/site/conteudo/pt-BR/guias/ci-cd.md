---
titulo: CI/CD
descricao: Azure Pipelines, GitHub Actions e GitLab CI com as mesmas regras — comandos do perfil, segredo no cofre e produção com aprovação.
secao: Guias
ordem: 7
tipo: guia
---
Defina `ci.provedor` no perfil e instale o plugin correspondente. Os três seguem as mesmas regras:

- o pipeline usa os `comandos` do perfil, os mesmos que você roda na sua máquina;
- segredo só no cofre do provedor;
- produção com aprovação manual.

| | Azure Pipelines | GitHub Actions | GitLab CI |
| --- | --- | --- | --- |
| Skill | `/azure-pipelines:pipeline` | `/github-actions:actions` | `/gitlab-ci:gitlab` |
| Modelos | dotnet, front e node, python, java, go, sql, docker, terraform, deploy de banco declarativo, deploy por estágios | CI com matriz por stack, imagem docker no GHCR com varredura do Trivy, deploy por environment, deploy de banco declarativo | um `.gitlab-ci.yml` com verificação, testes, SAST, imagem e deploy |
| Segredos | Variable groups ou Key Vault | Secrets do environment e OIDC | Variáveis protegidas e mascaradas e OIDC |
| Aprovação em produção | Approvals no environment | Required reviewers no environment | `when: manual` e ambiente protegido |
| Diagnóstico | `az pipelines runs show` | `gh run view --log-failed` | `glab ci trace` |

> [!WARNING]
> Criar pipeline, secret ou environment e reexecutar uma execução são ações visíveis para o time: o fluxo prepara tudo e pede o seu “sim”. A aprovação de produção é configurada por você na interface do provedor, não no YAML.

## Quando a pipeline quebra

Peça “a pipeline do PR quebrou, descobre por quê”. A skill lê o log da execução e separa problema de código de problema de configuração. Se for código, a correção segue o [ciclo da tarefa](ciclo-da-tarefa.md), com teste e um commit novo.
