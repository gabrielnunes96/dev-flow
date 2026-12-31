# dev-flow

Marketplace de plugins com o fluxo de desenvolvimento do time: **da demanda explicada em texto até o PR e a pipeline**, com especificação funcional e técnica, plano, implementação tarefa a tarefa, revisão, segurança, validação no ambiente e CI/CD — com pontos de aprovação humana e proteções que não dependem da memória do modelo.

Funciona no **Claude Code**, no **Cursor** (Team Marketplace / Third-Party Imports) e em qualquer agente que carregue **Agent Skills** (modo vendor). Fonte canônica dos manifests: `.claude-plugin/`; o espelho Cursor é gerado por `python -I scripts/sincronizar_hosts.py`.

> 📘 **Manual completo, em português e inglês, com busca:** [devflow-docs.duckdns.org](https://devflow-docs.duckdns.org). Para ler sem internet, rode `python -I scripts/gerar_site.py` e abra `_site/index.html`. O conteúdo fica em [`docs/site/conteudo/`](docs/site/conteudo/).

```text
você explica a demanda
  → /fluxo:demanda   01-funcional.md   (regras, critérios de aceite)        ◆ você aprova
  → /fluxo:tecnica   02-tecnica.md     (analista + arquiteto + segurança)   ◆ você aprova
  → /fluxo:plano     tarefas.json      (tarefas pequenas, em ordem)         ◆ você aprova
  → /fluxo:task todas  por tarefa: implementa → testa → revisor (+segurança) → validador → limpeza → commit
  → /fluxo:limpar    temporários e logs antigos fora; pergunta sobre o que estiver em dúvida
  → /fluxo:pr        pr.md  (+ PR aberto depois do seu push)
  → pipeline         CI verde; produção com aprovação no environment
/fluxo:entregar faz tudo isso em sequência, parando só nos ◆.
```

## Comece em 3 minutos

### Claude Code

**1. Adicione o marketplace e instale o núcleo** (uma vez por máquina):

```bash
claude plugin marketplace add <caminho-ou-url-do-dev-flow>
```

```bash
claude plugin install fluxo@dev-flow
```

**2. Instale as stacks do seu projeto** (exemplo: API Node com Postgres, Docker e GitHub Actions):

```bash
claude plugin install stack-node@dev-flow
```

```bash
claude plugin install stack-postgres@dev-flow
```

```bash
claude plugin install stack-docker@dev-flow
```

```bash
claude plugin install github-actions@dev-flow
```

**3. No projeto**, rode `/fluxo:iniciar` (ou “configurar o fluxo aqui”). Cria `.claude/projeto.json`.

**4. Demanda:** `/fluxo:entregar` ou “levar esta demanda até o PR”. Bug: `/fluxo:depurar <erro>`.

> Atualizar: `claude plugin marketplace update dev-flow`.

### Cursor

**Opção A — Team Marketplace** (Teams/Enterprise): em Dashboard → Plugins & MCPs → Import from Repo use `https://github.com/gabrielnunes96/dev-flow`. O manifesto é `.cursor-plugin/marketplace.json`. Instale `fluxo` e as stacks no Customize.

**Opção B — Third-Party Imports:** instale os plugins pelo Claude Code (acima) e deixe ligado *Settings → Agents → Third-Party Imports → Include Third-Party Plugins, Skills, and Other Configs*. O Cursor carrega skills/hooks do Claude.

**Opção C — Vendor no projeto** (Cloud Agents / Azure DevOps / qualquer remoto):

```bash
# na pasta do marketplace dev-flow — um comando por produto
python -I scripts/instalar_em_projeto.py --projeto /caminho/do/produto --azure --plugins fluxo,stack-dotnet
```

`--azure` inclui `azure-boards` e `azure-pipelines`. Se o produto já tem `.claude/projeto.json`, pode omitir `--plugins` (lê stacks/CI/rastreador).

Exemplo doublecheck:

```bash
python -I scripts/instalar_em_projeto.py \
  --projeto /caminho/doublecheck-v2-core \
  --azure \
  --plugins fluxo,stack-dotnet
# no produto: git add .agents/skills .cursor/hooks.json && commit && push
# Cursor Agents → New Agent nesse repo → "iniciar o fluxo"
```

Baixo nível (só export): `scripts/exportar_skills.py`. Perfil: `.claude/projeto.json`. Hosts/hooks: `plugins/fluxo/referencias/hosts.md`.

Depois de mudar manifests Claude, regenere o espelho Cursor:

```bash
python -I scripts/sincronizar_hosts.py
python -I scripts/sincronizar_hosts.py --check
```

## Catálogo de plugins

### Núcleo e processo
| Plugin | O que traz |
| --- | --- |
| **fluxo** | Skills `iniciar`, `demanda`, `tecnica`, `plano`, `task`, `entregar`, `pr`, `status`, `daily`, `aprender`, `depurar`, `arquitetura`, `limpar`. Agentes especialistas (abaixo). Hooks `guard` (bloqueios do perfil) e `contexto` (resumo do projeto ao abrir a sessão). Scripts determinísticos e modelos de documento. Método de raciocínio em `referencias/raciocinio.md`. |

### Rastreador e CI/CD
| Plugin | O que traz |
| --- | --- |
| **azure-boards** | Item raiz e tasks a partir de `tarefas.json`, estados, descrição do card — limitado ao item raiz do perfil. |
| **azure-pipelines** | YAML para dotnet, node/front, python, java, go, sql, Docker (ACR + Trivy), Terraform (plan em PR, apply com aprovação), deploy declarativo de banco (banco temporário no PR, deploy por ambiente com guard e bloqueio de perda de dados) e deploy por estágios; diagnóstico de execuções. |
| **github-actions** | Workflows de CI, imagem no GHCR com varredura, deploy por environment com OIDC e deploy declarativo de banco (temporário no PR, environments com guard e bloqueio de perda de dados); diagnóstico com `gh`. |
| **gitlab-ci** | `.gitlab-ci.yml` com verificação, testes, SAST/segredos, imagem e produção manual; diagnóstico com `glab`. |

### Linguagens
| Plugin | Cobre |
| --- | --- |
| **stack-dotnet** | ASP.NET Core, Nullable em DTOs, rotas, testes de contrato com a API em memória, SDKs gerados. |
| **stack-node** | Express, Fastify, NestJS, TypeScript estrito, zod, Prisma/TypeORM, supertest. |
| **stack-python** | FastAPI, Django, Flask, pydantic v2, SQLAlchemy/Alembic, pytest, ruff, uv/poetry. |
| **stack-java** | Spring Boot, JPA sem N+1, Bean Validation, JUnit 5, MockMvc, Testcontainers, Flyway. Kotlin incluso. |
| **stack-go** | Erros com wrap, `context`, goroutines sem vazamento, testes de tabela, `-race`, govulncheck. |
| **stack-front** | React, Angular, Vue: estados de tela, contrato com o back, verificação visual desktop e mobile. |
| **stack-ios** | iOS nativo: Swift, SwiftUI e UIKit, concorrência e `@MainActor`, ciclo de vida e memória, Keychain, rede instável, permissões, testes e acessibilidade; assinatura e App Store pelo humano. |
| **stack-android** | Android nativo: Kotlin, Compose e Views, corrotinas e Flow com ciclo de vida, morte de processo, Room, Keystore, permissões, R8, testes e acessibilidade; assinatura e Google Play pelo humano. |
| **stack-powershell** | PowerShell 7 e Windows PowerShell 5.1: modo estrito, `$LASTEXITCODE`, funções avançadas com `-WhatIf`, saída em objetos, codificação, segredos, PSScriptAnalyzer e Pester; modelo de script. |
| **stack-bash** | Scripts de shell (Bash e sh POSIX): modo estrito, aspas, `trap` e `mktemp`, `getopts`, portabilidade, ShellCheck e bats; modelo de script. |

### Bancos de dados
| Plugin | Cobre |
| --- | --- |
| **stack-sql** | SQL Server: idempotência, rollback pareado, transação com `XACT_ABORT`, lotes. |
| **stack-postgres** | Migrations, DDL sem travar (`CONCURRENTLY`, `NOT VALID`), `timestamptz`/`numeric`, `EXPLAIN`. |
| **stack-mysql** | MySQL/MariaDB: DDL online, `utf8mb4` e collation, deadlocks, índices compostos. |
| **stack-mongodb** | Modelagem por acesso, `$jsonSchema`, índices ESR, operadores atômicos, injeção de operador. |
| **stack-db-deploy** | Deploy declarativo de banco em esteira: SqlPackage (dacpac) e pgschema, banco temporário `pr_*` no PR, `BlockOnPossibleDataLoss`, renames sem perda, seeds idempotentes, guard de ambiente; armadilhas de PoC; scripts da esteira (aplicar, banco temporário, resumo do diff). |
| **stack-redis** | Cache-aside com TTL, invalidação, locks com token, rate limit, streams, comandos proibidos. |

### Infraestrutura e sistema
| Plugin | Cobre |
| --- | --- |
| **stack-docker** | Multi-stage, base fixada, não root, `.dockerignore`, compose de dev; modelos de Dockerfile para dotnet, node, python, java e go. |
| **stack-kubernetes** | Requests/limits, probes, `securityContext`, rollout sem indisponibilidade, PDB/HPA, segredos externos; manifesto base. |
| **stack-terraform** | Estado remoto, versões fixadas, plan revisado (nunca apply pela sessão), `prevent_destroy`, `moved`/`import`. |
| **stack-git** | Commits atômicos, conflitos com teste, histórico publicado intocável, `.gitattributes` de fim de linha, segredos e binários fora do histórico, `bisect`/`reflog`. |
| **stack-linux** | systemd endurecido, permissões mínimas, SSH só por chave, firewall, journald, timers; mudança em servidor pelo humano. Ubuntu, Debian, RHEL e Alpine. |

### Extras
| Plugin | O que traz |
| --- | --- |
| **design** | Designer de UX/UI: direção visual, tema claro/escuro com tokens, telas, animações, acessibilidade. |
| **video** | Vídeo-resumo narrado de uma entrega a partir de um roteiro JSON. |
| **logs** | Skill `logs` e agente `analista-de-logs`: interface no navegador (`gui.py`) ou script. Um arquivo, vários, ou vários zips e tars. Separa erro e aviso, conta os retornos HTTP e mostra o painel com todos os arquivos do achado. |

**Qual instalar?** Sempre `fluxo`. Depois, um plugin por item de `stacks` do perfil (stack `X` → `stack-X`) e o do seu `ci.provedor`. O ciclo da tarefa carrega a skill da stack sozinho.

## Agentes especialistas

Cada agente roda em contexto isolado, com ferramentas restritas, e devolve só o resultado. As skills chamam no momento certo; você também pode pedir direto ("chama o arquiteto para…").

| Agente | Quando entra | Devolve |
| --- | --- | --- |
| `analista` | Técnica, análise de impacto | Fluxo real do dado, arquivos com linha, padrão a copiar, raio de impacto |
| `arquiteto` | Técnica com decisão estrutural; `/fluxo:arquitetura` | Alternativas com trade-offs, recomendação, ADRs prontos |
| `seguranca` | Técnica (ameaças STRIDE) e tarefa que toca auth, dados, pagamento, upload ou infra | Ameaças e mitigações; achados OWASP por severidade |
| `testador` | Tarefa com regra combinatória, cálculo ou estados | Matriz de testes (partições, limites, decisão, estados) e, se pedido, os testes |
| `revisor` | Toda tarefa, antes do commit | Achados com `arquivo:linha`, execução simulada, N+1, concorrência |
| `depurador` | `/fluxo:depurar`; teste falhando sem causa clara | Causa raiz com evidência, hipóteses testadas, teste de regressão |
| `validador` | Toda tarefa, no ambiente | Tabela de resultados (HTTP, SQL, comando ou navegador) |
| `limpador` | Fim da demanda, antes do PR; `/fluxo:limpar` | Descartáveis, itens em dúvida com recomendação, restos de depuração com `arquivo:linha` |
| `design:designer` | Trabalho de UI à parte | Tema, telas, animações, revisão visual |

Todos seguem o **método de raciocínio** do plugin ([`plugins/fluxo/referencias/raciocinio.md`](plugins/fluxo/referencias/raciocinio.md)): modelar entrada/estado/fronteiras, contrato (pré/pós-condição e invariante), lista de casos de borda, custo (O() e I/O), execução simulada, **simplicidade sem overengineering** (nada de abstração, camada ou infraestrutura sem requisito), depuração por hipóteses e verificação antes de dizer "pronto".

## Conhecimento sempre atual (sem sair aplicando novidade)

Linguagens, frameworks e modelos mudam; o dev-flow separa o que envelhece do que dura e tem uma rotina para não ficar para trás. Funciona em qualquer host.

| Camada | Onde | O que faz |
| --- | --- | --- |
| Método × conhecimento volátil | skill `stack-*` (método) e `plugins/stack-*/referencias/atual.md` (fontes oficiais, versões com suporte/LTS/fim de suporte, mudanças a observar, data de revisão) | O que envelhece fica num arquivo datado, não no texto da skill. Modelo dos especialistas por família, escolhido por medição (ver "Custo e modelos"). |
| Projeto primeiro | [`plugins/fluxo/referencias/conhecimento.md`](plugins/fluxo/referencias/conhecimento.md), citado por todo especialista e skill de stack | Padrão do projeto → versão em uso → documentação **daquela versão** (MCP de documentação do host, busca web ou código do pacote instalado) → novidade só como sugestão, salvo `conhecimento.novidades = "aplicar"`. |
| Revisão periódica | `scripts/atualizar_conhecimento.py` + pipelines mensais (`azure-pipelines-conhecimento.yml`, `.github/workflows/conhecimento.yml`) + skill de manutenção `.claude/skills/atualizar-conhecimento` | Consulta endoflife.date, regenera as tabelas, aponta ciclo novo, LTS novo, fim de suporte e versão sem suporte citada nos plugins (arquivo:linha). A skill faz a curadoria pelas fontes oficiais e termina numa branch com `pr.md`: **quem aprova é humano**. |
| Testes de comportamento | `plugins/fluxo/evals/<agente>/<caso>/` | Casos com entrada e verificações (regex e critério para juiz). Rodam com `claude plugin eval plugins/fluxo` no Claude Code ou com `python -I scripts/avaliar_agentes.py --comando "<cli do agente>" [--juiz "<cli>"]` em qualquer host (Cursor, Codex…). Atualização que piora um caso não entra. |

A skill `aprender` fecha o ciclo: aprendizado de um projeto que vale para toda a stack vira proposta (PR) no `atual.md` ou na skill da stack.

### Custo e modelos
Cada especialista declara o modelo por família, escolhido pela suíte de comportamento medindo acerto e custo ([medição](docs/demandas/modelo-e-documentacao/medicao.md)):

| Especialista | Modelo | Por quê |
| --- | --- | --- |
| `analista` | `haiku` | Leitura e levantamento; ≈ 15% do custo do opus sem perder caso. |
| `revisor`, `depurador`, `testador` | `sonnet` | ≈ 54% do custo do opus; o `testador` falhou no haiku. |
| `arquiteto`, `seguranca`, `validador`, `limpador`, `designer`, `analista-de-logs` | `inherit` (modelo da sessão) | Decisão cara de desfazer, achado caro de perder, ou sem caso medido. |

Vale no Claude Code; outros hosts usam o modelo que escolherem. Para mudar um especialista no seu projeto, crie `.claude/agents/<nome>.md` com o mesmo nome (detalhes e cuidados em [`hosts.md`](plugins/fluxo/referencias/hosts.md)). A suíte mostra o custo do agente e do juiz quando o CLI devolve JSON (`claude -p --output-format json`).

### Documentação por MCP
O passo "documentação daquela versão" fica melhor com um MCP de documentação. O catálogo [`plugins/fluxo/referencias/documentacao.md`](plugins/fluxo/referencias/documentacao.md) diz qual serve cada stack (Microsoft Learn para .NET, SQL Server e PowerShell; Context7 para bibliotecas em geral), custo e cuidados. A skill `iniciar` gera a configuração para o perfil e você grava:

```bash
python -I plugins/fluxo/scripts/mcp_documentacao.py --host claude   # .mcp.json
python -I plugins/fluxo/scripts/mcp_documentacao.py --host cursor   # .cursor/mcp.json
```

## Comandos do dia a dia

| Você quer… | Comando |
| --- | --- |
| Configurar um projeto | `/fluxo:iniciar` |
| Levar uma demanda até o PR | `/fluxo:entregar <demanda>` |
| Só a especificação funcional | `/fluxo:demanda` |
| Só a técnica | `/fluxo:tecnica <slug>` |
| Quebrar em tarefas | `/fluxo:plano <slug>` |
| Próxima tarefa / uma específica / todas | `/fluxo:task` · `/fluxo:task T3` · `/fluxo:task todas` |
| Corrigir um bug pela causa raiz | `/fluxo:depurar <erro ou descrição>` |
| Registrar uma decisão de arquitetura | `/fluxo:arquitetura adr <decisão>` |
| Documentar ou revisar a arquitetura | `/fluxo:arquitetura mapa` · `/fluxo:arquitetura revisar` |
| Onde paramos? | `/fluxo:status` |
| Relatório da daily | `/fluxo:daily` |
| Limpar temporários e liberar espaço em disco | `/fluxo:limpar` |
| Descrição do PR | `/fluxo:pr` |
| Pipeline (criar, ajustar, diagnosticar) | `/azure-pipelines:pipeline` · `/github-actions:actions` · `/gitlab-ci:gitlab` |
| Transformar uma correção em regra | `/fluxo:aprender` |

## O perfil do projeto

Tudo o que é específico de um projeto fica em `.claude/projeto.json` ([schema](plugins/fluxo/schema/projeto.schema.json)); as skills não têm nada fixo. Exemplo real: [`exemplos/ponte/projeto.json`](exemplos/ponte/projeto.json).

| Seção | Para quê | Quem usa |
| --- | --- | --- |
| `stacks`, `convencoes` | Quais skills de stack e quais arquivos de convenção valem | task, técnica, revisor, testador |
| `docs` | Onde ficam especificações e `tarefas.json` | todas as skills, hook de contexto |
| `rastreador` | Local ou Azure Boards (org, item raiz, protegidos, estados) | plano, task, status, boards |
| `comandos` | restaurar, build, teste, lint, vulnerabilidades (e os que quiser) | task, pr, pipelines |
| `servico`, `validacao` | Subir a aplicação, token, URL, dados de teste, casos obrigatórios, máscaras | validador, scripts |
| `ci` | Provedor (`azure-pipelines`, `github-actions`, `gitlab-ci`), arquivos e ambientes | técnica, entregar, pr |
| `infra` | Nuvem, onde roda (kubernetes, compose, app-service…), pasta de IaC, registro, observabilidade | técnica, arquiteto, segurança |
| `git` | Branch base, formato do commit, coautor, push humano ou permitido | task, pr, guard |
| `protecao` | Textos/diretórios proibidos, arquivos gerados, segredos | guard (bloqueio real) |
| `limpeza` | `descartaveis` e `manter` (padrões de arquivos não versionados) e `dias_log` (padrão 7) | task, depurar, entregar, limpar |
| `pare_e_pergunte` | Situações do projeto em que o ciclo para | task |
| `design` | Tokens, design system, plataformas, referências | design |
| `conhecimento` | `novidades`: `sugerir` (padrão; novidade vira sugestão) ou `aplicar` (projeto novo usa a versão suportada mais recente) | todos os especialistas e skills de stack |

Valide sempre que mudar: `python -I <scripts>/perfil.py validar` (o hook de início de sessão mostra o caminho dos scripts).

## Regras fixas (garantidas por hook, não por memória)

- **Push, merge, deploy em produção e `terraform apply` são seus.** O guard bloqueia `git push` quando `git.push = humano`. Com `git.push = permitido` (ex.: bots que abrem o PR sozinhos), o agente envia a branch da demanda, mas o guard continua bloqueando push forçado (`-f`, `--force*`, `+refspec`, `--mirror`, `--all`) e qualquer push que atualize ou apague `git.branch_base`.
- Commit **só com o seu "pode commitar"**, uma tarefa por vez.
- Diretórios proibidos, arquivos gerados e arquivos de segredo declarados em `protecao` não são lidos nem editados.
- Commit com JWT, chave privada, chave AWS ou token do GitHub nas linhas adicionadas é bloqueado sempre.
- A limpeza passa por `limpeza.py`: apaga sozinha só o que o fluxo criou, pergunta sobre o resto e nunca toca em arquivo versionado, segredo, especificação ou histórico de ferramenta de IA.
- Nada é implementado antes das três aprovações (funcional, técnica, plano).

## Documentos de uma demanda

```text
{docs}/{slug}/
  00-demanda.md     texto original do pedido
  01-funcional.md   RN, RF, critérios de aceite (CA-n), fora de escopo, dúvidas
  02-tecnica.md     componentes, contratos, dados, segurança, testes por CA, riscos, implantação
  03-plano.md       ordem, paralelismo, definição de pronto
  tarefas.json      fila (fonte da verdade): id, critérios, dependências, estado, wi, commit
  cards/{id}.html   descrição final de cada tarefa
  pr.md             descrição do PR
{docs}/bug-{resumo}/bug.md   sintoma, hipóteses, causa raiz, correção e prova
docs/adr/NNNN-*.md            decisões de arquitetura
```

Como tudo é arquivo, o contexto sobrevive a compactações e a sessões novas: o hook de contexto mostra a demanda ativa e a próxima tarefa ao abrir a sessão.

## Azure Boards (opcional)

Pré-requisitos: plugin `azure-boards` e o MCP do Azure DevOps configurado na máquina:

```bash
claude mcp add azure-devops -- npx -y @azure-devops/mcp <org> -d core work work-items
```

No Windows: `-- cmd /c npx …`.

No perfil:

```json
"rastreador": {
  "tipo": "azure-boards",
  "org": "https://dev.azure.com/minha-organizacao",
  "projeto": "MeuProjeto",
  "area": "MeuProjeto\\Equipe",
  "iteracao": "MeuProjeto\\Sprint 12",
  "item_raiz": null,
  "protegidos": [],
  "estados": { "a_fazer": "To Do", "andamento": "In Progress", "feito": "Done" }
}
```

`item_raiz` vazio → o PBI é criado a partir da funcional; PBI existente → coloque o número ("importa o PBI 2000" traz as tasks dele). Plano aprovado cria as tasks (depois do seu "sim"); cada tarefa move para "In Progress" ao começar e para "Done" ao terminar, com a descrição do card. Só o PBI do perfil e as tasks filhas são tocados; itens em `protegidos` nunca.

## Para o time inteiro

Declare no `.claude/settings.json` versionado do projeto, e quem abrir o projeto recebe os plugins:

```json
{
  "extraKnownMarketplaces": { "dev-flow": { "source": { "source": "git", "url": "<url do repositório>" } } },
  "enabledPlugins": { "fluxo@dev-flow": true, "stack-node@dev-flow": true, "stack-postgres@dev-flow": true }
}
```

## Desenvolvimento deste repositório

```bash
python -m unittest discover -s tests
```

```bash
claude plugin validate .
```

- Mudança de comportamento de script ou hook → teste em `tests/`. Dado novo que uma skill precisa → schema + `perfil.py validar` + teste.
- Nova stack: [`docs/novo-plugin-de-stack.md`](docs/novo-plugin-de-stack.md) (o `test_marketplace.py` confere que toda stack do schema tem plugin com checklist).
- Site de documentação: conteúdo em `docs/site/conteudo/{pt-BR,en}/`; `python -I scripts/gerar_site.py --check` confere idiomas, links, catálogo e mídia. Plugin, skill ou agente novo pede a descrição em inglês em `docs/site/conteudo/en/catalogo.json`. Passo a passo: [como contribuir](docs/site/conteudo/pt-BR/contribuir.md).
- Publicar: subir `version` no `plugin.json` alterado e no `marketplace.json`.
- Conhecimento das stacks: `python -I scripts/atualizar_conhecimento.py` (levanta e regrava as tabelas; `--verificar` confere sem rede). Suíte de comportamento: `python -I scripts/avaliar_agentes.py --listar` / `--comando "<cli>"`. Revisão periódica: skill `atualizar-conhecimento` (em `.claude/skills/`).
- Conceitos (rules, skills, agentes, hooks, MCP, plugins e quando usar cada um): [`docs/conceitos.md`](docs/conceitos.md). Migração do projeto piloto: [`docs/migracao-projeto-piloto.md`](docs/migracao-projeto-piloto.md).

## Licença

[MIT](LICENSE): pode usar, modificar e distribuir, inclusive em produto pago, mantendo o aviso de autoria.
