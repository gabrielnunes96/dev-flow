---
titulo: Setting up a project
descricao: What /fluxo:iniciar detects, what it asks and what it writes; how to write and check the profile.
secao: Guides
ordem: 1
tipo: guia
---
Open the agent in the project folder (it can be empty) and run `/fluxo:iniciar`. It reads whatever can be read and asks only what is yours to decide.

## What it detects on its own

- Stacks from files: `*.csproj`, `package.json`, `pyproject.toml`, `pom.xml`, `*.xcodeproj`, `AndroidManifest.xml`, `go.mod`, `Dockerfile`, `*.tf`, Kubernetes manifests, database drivers, `*.sh` and `*.ps1` scripts, a Git repository, systemd units and cloud-init.
- Build, test, lint and vulnerability commands.
- The CI provider, from the pipeline files.
- The cloud and where the application runs.
- The default branch and generated code (a candidate for protection).

## What it asks

- Tracker: local or Azure Boards.
- Where to keep the specs: versioned or local.
- How to validate: URL, token, VPN, test data.
- What must never be touched.
- Whether new technology is only suggested or may be applied.

## What it writes

| File | Content |
| --- | --- |
| `.claude/projeto.json` | The profile: the contract between the generic process and your project. |
| `CLAUDE.md` | Only if it does not exist: real architecture and conventions, kept short. If it exists, it suggests what to move to the profile. |
| `docs/demandas/` | Folder for the specs and the task queues. |
| Permissions | It shows the list of safe commands and the `git push` block; you apply them in `.claude/settings.local.json`. |

> [!TIP]
> Every session starts with the context hook naming the project, the path to the scripts and the active request with its next ready task. You do not need to recap where you stopped.

## The project profile

Everything specific to a project lives in `.claude/projeto.json`. The skills have nothing hard-coded: switching projects does not require touching the plugin. The [profile reference](../perfil.md) explains each field; this is a complete example, for a Node API with Postgres on Kubernetes:

```json
{
  "nome": "loja-api",
  "stacks": ["node", "postgres", "redis", "docker", "kubernetes"],
  "docs": "docs/demandas",
  "rastreador": { "tipo": "local" },
  "comandos": {
    "restaurar": "npm ci",
    "build": "npm run build",
    "teste": "npm test",
    "lint": "npm run lint",
    "vulnerabilidades": "npm audit --omit=dev --audit-level=high"
  },
  "servico": {
    "executar": "docker compose up -d --wait",
    "healthcheck": "http://localhost:3000/healthcheck"
  },
  "validacao": {
    "tipo": "http",
    "base_url": "http://localhost:3000",
    "casos_obrigatorios": ["success", "400 on validation", "401 without token"]
  },
  "ci": { "provedor": "github-actions", "ambientes": ["dev", "hml", "prd"] },
  "infra": { "nuvem": "aws", "execucao": ["kubernetes"], "registro": "ghcr.io/my-org" },
  "git": { "branch_base": "main", "push": "humano", "formato_commit": "{mensagem} (#{id})" },
  "protecao": { "segredos": { "arquivos": [".env"] } }
}
```

Changed the profile? Check it with the validator. The path to the scripts shows up at the start of every session:

```bash
python -I <scripts>/perfil.py validar
```

It also warns about inconsistencies, such as `kubernetes` in `stacks` without `infra.execucao`.

## What the cleanup may delete (optional)

Without configuration, the cleanup deletes on its own only what the flow created. If your project produces reports on every run, declare the patterns:

```json
"limpeza": {
  "descartaveis": ["test-results/**", "**/*.trace"],
  "manter": ["test-results/reference/**"],
  "dias_log": 7
}
```

The patterns apply only to unversioned files, and `manter` (keep) wins over `descartaveis` (disposable). `dias_log` is the age, in days, at which logs from earlier runs are deleted. See what it never deletes in [Safeguards](protecoes.md).

## Azure Boards (optional)

Install the `azure-boards` plugin, configure the Azure DevOps MCP on the machine and declare the tracker in the profile:

```json
"rastreador": {
  "tipo": "azure-boards",
  "org": "https://dev.azure.com/my-organization",
  "projeto": "MyProject",
  "item_raiz": null,
  "protegidos": []
}
```

With `item_raiz` empty, the main item is created from the functional spec; with a number, the flow uses the existing item. Only that item and its child tasks are touched, and those listed in `protegidos` never are.

## Documentation through MCP (optional)

Reading the documentation *of the version in use* works better with a documentation MCP. The [catalog](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/documentacao.md) says which one serves each stack, the cost and the precautions. `/fluxo:iniciar` generates the configuration and you save it.
