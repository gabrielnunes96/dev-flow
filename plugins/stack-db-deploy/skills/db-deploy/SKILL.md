---
name: db-deploy
description: Convenções para projetar, implementar, revisar e validar a esteira de deploy declarativo de banco (SQL Server com SqlPackage + Microsoft.Build.Sql e PostgreSQL com pgschema) — banco temporário no PR, diff contra o alvo, perda de dados, renames, drops, seeds idempotentes, guard de ambiente e armadilhas comprovadas em PoC. Use ao mexer em projeto de banco declarativo (.sqlproj SDK-style, pastas de schema PG com pgschema), em scripts de deploy/diff de banco, em pipelines que aplicam banco, ou ao revisar uma mudança de schema que vai passar por essa esteira.
---

# Deploy declarativo de banco em esteira

As convenções do **projeto** (CLAUDE.md, ADR de ferramenta, perfil) vencem estas quando conflitarem.

Versões, licenças e runtime: `../../referencias/atual.md` (veja a data de revisão). Achados da PoC com evidência: `../../referencias/achados-poc.md`. Antes de usar ferramenta ou parâmetro, siga o procedimento *projeto primeiro* do fluxo (`referencias/conhecimento.md` do plugin `fluxo`): padrão do projeto → versão em uso → documentação daquela versão → novidade como sugestão.

**Quando vale:** o projeto adota modelo **declarativo** (o Git guarda o estado final do schema e uma ferramenta calcula o diff). Projeto com migrations versionadas (Flyway, Liquibase, Alembic, EF Core, scripts numerados) segue as skills `stack-sql:sql` e `stack-postgres:postgres`; esta skill só entra nele se a demanda for justamente migrar para o declarativo. A escrita de T-SQL e SQL continua nessas skills; aqui fica o **caminho do Git até o banco**.

## Modelo
| Banco | Motor | Fonte da verdade | Relatório de diferença |
|---|---|---|---|
| SQL Server | SqlPackage + `Microsoft.Build.Sql` (`.sqlproj` SDK-style → dacpac) | pastas `Tables/`, `Views/`, `Stored Procedures/`… | `sqlpackage /Action:DeployReport` (XML com operações e alertas) |
| PostgreSQL | pgschema (`plan` → `apply`) | arquivo único gerado na ordem de dependência (ex.: `main.sql`) | plano do pgschema + filtro que destaca `DROP` e mudança de tipo |

Quatro camadas, sempre nesta ordem no deploy: **pré-deploy (única vez) → schema declarativo → seeds idempotentes → pós-deploy**. Nenhum motor declarativo carrega dados: o passo de seed é separado.

Como **motor de deploy declarativo**, não usar: **apgdiff** (perde identity em silêncio, rename vira DROP+ADD, quebra com o `pg_dump` atual) nem **pg-schema-diff** (plano inválido em mudança de retorno de function; serve só como *relatório* de risco). Flyway e grate são ferramentas de migração (outro paradigma): se o declarativo não servir ao projeto, grate foi a alternativa que convergiu na PoC — ver armadilhas em `achados-poc.md`. Recursos pagos (ex.: `dry-run` do Flyway) não entram na esteira sem decisão do projeto.

## Esteira
O YAML concreto vem do adaptador de CI do perfil (`ci.provedor`: modelo `db-deploy.yml` do plugin `azure-pipelines`, ou `db-deploy.yml` + `db-deploy-ambiente.yml` do plugin `github-actions`); aqui ficam as regras. Os passos são scripts prontos em `../../templates/esteira/`, iguais em qualquer CI:
- `banco_temporario.sh criar|dropar pr_<…>` — cria o temporário com o schema do alvo (sem dados; login só de leitura no alvo) ou dropa; recusa nome fora de `pr_*`.
- `aplicar.sh` — o deploy, **o mesmo** no PR (`MODO=prova`) e em cada ambiente (`MODO=deploy`): guard e backup (só no deploy) → `pre-deploy/` → relatório + bloqueio de perda → schema → `seeds/` → `pos-deploy/` → convergência (um novo diff tem que sair vazio). Recusa `prova` fora de `pr_*`, `deploy` em `pr_*` e deploy sem backup.
- `montar_schema_pg.py` — gera o arquivo único do PG na ordem de dependência, sem prefixo de schema em `nextval`.
- `resumir_diff.py` — Markdown do relatório (DeployReport ou plano do pgschema) com perda de dados destacada; é o comentário do PR.

Layout do banco no repositório: `<pasta>/schema` (o `.sqlproj` SDK-style, ou as subpastas do PG), `<pasta>/pre-deploy`, `<pasta>/seeds`, `<pasta>/pos-deploy` (scripts em ordem de nome). O `.sqlproj` fica em `schema/` porque o SDK inclui todo `.sql` da pasta dele.

- **PR (validação obrigatória do PR, configurada na política de branch do provedor):** um pipeline por banco com filtro de caminho (se um pipeline cobrir vários bancos, detectar os alterados com `git diff --name-only <merge-base>...HEAD` e `core.quotePath=false`) → criar `pr_<PR>_<banco>_<build>` com o schema do alvo → `aplicar.sh` em modo prova → resumo comentado no PR (atualiza o mesmo comentário, não empilha) → **drop do temporário sempre, mesmo com falha** (passo com condição "sempre").
- **Merge:** job de deploy no ambiente protegido (aprovação, lock exclusivo e restrição de branch do provedor) → `aplicar.sh` em modo deploy. Perda de dados só passa com a liberação explícita do run (`LIBERAR_PERDA=true`), que o aprovador já viu na prévia do PR.
- O `pre-deploy/` roda antes do bloqueio de perda (o plano do PG só fica certo depois do rename): cada script dele tem que ser seguro sozinho e idempotente.
- O PR nunca altera banco de homologação, demonstração ou produção.

## Escrever / alterar schema
- **Tabela é declarativa**: o arquivo em `Tables/` é o `CREATE TABLE` final, não um `ALTER`. Nunca rodar com `psql`/`sqlcmd` os `.sql` alterados — quebra porque são declarativos.
- **Rename** (coluna ou tabela):
  - SQL Server: obrigatório `.refactorlog` (rename pelo designer ou registrado no refactorlog). Sem ele, o SqlPackage faz DROP+ADD e **perde os dados**.
  - PostgreSQL/pgschema: **não existe rename**. Script de única vez no pré-deploy (modelo `../../templates/postgres/pre-deploy.rename.sql`) antes do `apply`, senão DROP+ADD e perda de dados.
- **Remover objeto (SQL Server):** com `DropObjectsNotInSource=False` a tabela removida **não some e nada avisa**. Usar `DropObjectsNotInSource=True` + `DoNotDropObjectTypes` protegendo usuários, logins, papéis e permissões (lista em `../../templates/sqlserver/publish.parametros.txt`).
- **Perda de dados:** manter `BlockOnPossibleDataLoss=True`. Ele bloqueia remoção de coluna e estreitamento de tipo em qualquer tabela **com linhas**, mesmo que os dados caibam — isso é desejado; a liberação é explícita (parâmetro aprovado no deploy ou script pré-deploy), nunca `False` fixo na pipeline.
- **Coluna NOT NULL nova** em tabela com dados: com `DEFAULT` nomeado.
- **Programáveis:** views/procs/functions reaplicáveis usam `CREATE OR ALTER` (SQL Server) / `CREATE OR REPLACE` (PG). Mudança de **tipo de retorno** de function no PG exige `DROP` + `CREATE` (o `CREATE OR REPLACE` é recusado) — o pgschema trata; em ferramenta de migração é manual, junto das views dependentes.
- **Seeds** reexecutáveis: `MERGE` (SQL Server) / `INSERT … ON CONFLICT` (PG). `DELETE`+`INSERT` não serve. Modelos em `../../templates/`.
- **PG, ordem e literais:** o arquivo de schema é **gerado** por passo da esteira em ordem de dependência (types → tables → functions → views → triggers), nunca editado à mão. Literais `nextval('<schema>.x'::regclass)` sem o prefixo de schema — o pgschema aplica num schema temporário e falha. Um schema por execução.
- **Build SQL Server em Linux:** normalizar CRLF→LF antes do build (senão o `DeployReport` marca todos os programáveis como alterados); globalização do .NET ligada com ICU instalado (`DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=0`; com o modo invariante o build falha com `SqlBuildTask returned false but did not log an error`); runtimes exigidos pelo SDK e pelo `sqlpackage` conforme `atual.md`.

## Segurança
- Logins de privilégio mínimo, nunca `sa`/`postgres`: um de validação (cria e dropa só o que criou; `CREATE ANY DATABASE` / role `CREATEDB`), um de leitura por ambiente (`VIEW DEFINITION` + leitura) e um de deploy por ambiente (dono só dos bancos daquele ambiente). Os nomes ficam no CLAUDE.md do projeto.
- Credencial de deploy só no grupo de variáveis/segredos do ambiente protegido, usado apenas pelo job de deploy — PR que edita o YAML não alcança.
- **Guard de ambiente:** tabela `__Environment` no alvo; o deploy falha se o nome do banco ou o marcador não baterem com o esperado (modelos `environment.guard.sql`).
- Script de drop só aceita nome com prefixo `pr_`. Nenhum segredo em log (`set +x` em volta de connection string).
- Lock exclusivo por banco/ambiente na pipeline; limitar concorrência de PRs se o servidor for pequeno.

## Validar (validacao.tipo = sql ou comando)
Só em container/base descartável ou banco temporário `pr_*`. Conexão que não é claramente de desenvolvimento → parar e perguntar.

Critério de aprovação: **o schema migrado é igual ao schema montado do zero a partir do Git.**
1. Montar `base` (estado anterior do Git) com dados de teste e `new` (estado novo) do zero.
2. Aplicar o deploy em `base`.
3. Comparar: SQL Server → `DeployReport` de `new.dacpac` contra `base` sem operações; PG → `pg_dump --schema-only` normalizado (ordenado, sem `\restrict`/`\unrestrict` e comentários) de `base` × `new` sem diferenças (posição de coluna é tolerável e deve ser dita).
4. Aplicar de novo → nenhuma operação (idempotência).
5. Conferir os dados das linhas afetadas por rename/mudança de tipo (não foram perdidos).
6. Registrar no card: ferramenta + versão, operações, alertas de perda de dados, residual.

## Checklist de revisão
1. Rename tem `.refactorlog` (SQL Server) ou script de única vez no pré-deploy (PG).
2. Remoção de tabela/coluna aparece no relatório e tem aprovação; `DropObjectsNotInSource` e `BlockOnPossibleDataLoss` com os valores acima.
3. Seeds idempotentes (`MERGE` / `ON CONFLICT`), rodando depois do schema.
4. Programáveis reaplicáveis; mudança de assinatura de function revisada junto das views dependentes.
5. PG: arquivo de schema gerado (não editado), sem prefixo de schema em literal `nextval`, um schema por execução.
6. Pipeline: validação obrigatória no PR, um pipeline por banco (ou diff contra o merge-base com `core.quotePath=false`), o mesmo `aplicar.sh` no PR e no deploy, drop do temporário mesmo com falha, guard de ambiente, backup antes do deploy, perda de dados só com liberação explícita do run, credencial só no job de deploy.
7. Nada aponta para banco real fora do job de deploy aprovado; nenhum segredo em log.
8. Se ferramenta de migração (grate/Flyway): arquivo de view dependente alterado junto (senão a view some com exit 0); script de única vez já aplicado não é editado.
