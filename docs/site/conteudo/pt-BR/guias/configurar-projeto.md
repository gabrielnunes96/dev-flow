---
titulo: Configurar um projeto
descricao: O que o /fluxo:iniciar detecta, o que pergunta e o que grava; como escrever e conferir o perfil.
secao: Guias
ordem: 1
tipo: guia
---
Abra o agente na pasta do projeto (pode estar vazia) e rode `/fluxo:iniciar`. Ele lê o que dá para ler e pergunta só o que é seu.

## O que ele detecta sozinho

- Stacks pelos arquivos: `*.csproj`, `package.json`, `pyproject.toml`, `pom.xml`, `*.xcodeproj`, `AndroidManifest.xml`, `go.mod`, `Dockerfile`, `*.tf`, manifestos Kubernetes, drivers de banco, scripts `*.sh` e `*.ps1`, repositório Git, units systemd e cloud-init.
- Comandos de build, teste, lint e vulnerabilidades.
- Provedor de CI pelos arquivos de pipeline.
- Nuvem e onde a aplicação roda.
- Branch padrão e código gerado (candidato a proteção).

## O que ele pergunta

- Rastreador: local ou Azure Boards.
- Onde guardar as especificações: versionadas ou locais.
- Como validar: URL, token, VPN, dados de teste.
- O que nunca pode ser tocado.
- Se novidade de tecnologia é só sugestão ou pode ser aplicada.

## O que ele grava

| Arquivo | Conteúdo |
| --- | --- |
| `.claude/projeto.json` | O perfil: contrato entre o processo genérico e o seu projeto. |
| `CLAUDE.md` | Só se não existir: arquitetura real e convenções, curto. Se existir, ele sugere o que mover para o perfil. |
| `docs/demandas/` | Pasta das especificações e das filas de tarefas. |
| Permissões | Ele mostra a lista dos comandos seguros e o bloqueio de `git push`; você aplica em `.claude/settings.local.json`. |

> [!TIP]
> Toda sessão começa com o hook de contexto dizendo o projeto, o caminho dos scripts e a demanda ativa com a próxima tarefa pronta. Você não precisa recapitular onde parou.

## O perfil do projeto

Tudo o que é específico de um projeto mora em `.claude/projeto.json`. As skills não têm nada fixo: trocar de projeto não exige mexer no plugin. A [referência do perfil](../perfil.md) explica cada campo; este é um exemplo completo, de uma API Node com Postgres no Kubernetes:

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
    "casos_obrigatorios": ["sucesso", "400 de validação", "401 sem token"]
  },
  "ci": { "provedor": "github-actions", "ambientes": ["dev", "hml", "prd"] },
  "infra": { "nuvem": "aws", "execucao": ["kubernetes"], "registro": "ghcr.io/minha-org" },
  "git": { "branch_base": "main", "push": "humano", "formato_commit": "{mensagem} (#{id})" },
  "protecao": { "segredos": { "arquivos": [".env"] } }
}
```

Mudou o perfil? Confira com o validador. O caminho dos scripts aparece no início de toda sessão:

```bash
python -I <scripts>/perfil.py validar
```

Ele também avisa incoerências, como `kubernetes` em `stacks` sem `infra.execucao`.

## O que a limpeza pode apagar (opcional)

Sem configuração, a limpeza apaga sozinha só o que o fluxo criou. Se o seu projeto gera relatórios a cada execução, declare os padrões:

```json
"limpeza": {
  "descartaveis": ["test-results/**", "**/*.trace"],
  "manter": ["test-results/referencia/**"],
  "dias_log": 7
}
```

Os padrões valem só para arquivos não versionados, e `manter` vence `descartaveis`. `dias_log` é a idade em que os logs de execuções anteriores saem. Veja o que ela nunca apaga em [Proteções](protecoes.md).

## Azure Boards (opcional)

Instale o plugin `azure-boards`, configure o MCP do Azure DevOps na máquina e declare o rastreador no perfil:

```json
"rastreador": {
  "tipo": "azure-boards",
  "org": "https://dev.azure.com/minha-organizacao",
  "projeto": "MeuProjeto",
  "item_raiz": null,
  "protegidos": []
}
```

Com `item_raiz` vazio, o item principal é criado a partir da funcional; com um número, o fluxo usa o item que já existe. Só esse item e as tasks filhas são tocados, e os listados em `protegidos`, nunca.

## Documentação por MCP (opcional)

Consultar a documentação *da versão em uso* fica melhor com um MCP de documentação. O [catálogo](https://github.com/gabrielnunes96/dev-flow/blob/main/plugins/fluxo/referencias/documentacao.md) diz qual serve cada stack, o custo e os cuidados. O `/fluxo:iniciar` gera a configuração e você grava.
