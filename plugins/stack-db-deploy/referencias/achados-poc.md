# Achados comprovados em PoC (dez/2026)

Origem: PoC de escolha de ferramenta para uma esteira de deploy de banco num projeto real. Execuções locais em Docker com SQL Server 2022 e PostgreSQL 18.6, contra dois bancos reais: um SQL Server com ~100 objetos e um PostgreSQL com 43 tabelas, 9 functions, 3 procedures e 4 views. Fase 1 = mudanças comuns; fase 2 = mudanças que quebram ferramentas ingênuas (rename, mudança de tipo e de retorno de function, remoção). Critério: schema migrado igual ao montado do zero. Versões exatas das ferramentas: `atual.md`.

## Resultado por ferramenta
| Ferramenta | Banco | Fase 1 | Fase 2 | ALTER à mão |
|---|---|---|---|---|
| SqlPackage + Microsoft.Build.Sql | SQL Server | convergiu | convergiu | não (só `.refactorlog`) |
| pgschema | PG | convergiu | convergiu | não |
| grate | ambos | convergiu | convergiu após correção (PG) | sim (22 e 14 linhas PG; 31 SQL) |
| Flyway Community | ambos | convergiu | convergiu após correção (PG) | sim |
| pg-schema-diff | PG | convergiu | **falhou** | não |
| apgdiff | PG | perdeu identity | **falhou** | não |

## Armadilhas
- **apgdiff:** quebra com o `pg_dump` do PostgreSQL 18 (`\restrict`/`\unrestrict` → "Cannot find ending semicolon"); omite `ADD GENERATED … AS IDENTITY` de toda tabela nova (44/44 no banco PG) sem listar em `--output-ignored-statements`; rename = DROP+ADD com perda de dados; mudança de retorno de function gera `CREATE OR REPLACE` recusado; reformata corpo de function.
- **pg-schema-diff:** a validação do plano aplica functions antes das tabelas e falha; sem validação, gera `CREATE OR REPLACE` inválido; exige ordem total de dependência dos arquivos. Bom só como relatório de risco (`DELETES_DATA`, lock).
- **pgschema:** aplica o arquivo na ordem em que vem; `nextval('public.x'::regclass)` falha (tirar o prefixo de schema); um schema por execução; rename = DROP+ADD; `DROP TABLE … CASCADE` não é marcado como destrutivo. Não testado: fingerprint sob concorrência, `dump --multi-file`, Postgres embutido (a PoC usou `--plan-host`).
- **grate/Flyway:** mudança de assinatura de function exige `DROP FUNCTION`/`DROP VIEW` em script de única vez; se o arquivo da view não mudou, ela **não é recriada** e some com exit 0. `up/` roda antes de `functions/`. Scripts `CREATE VIEW/PROCEDURE` precisam virar `CREATE OR ALTER/REPLACE`.
- **Flyway:** `-dryRunOutput` → "Flyway Redgate Edition Required"; remover repetível já aplicado reprova a validação (`-ignoreMigrationPatterns=*:missing`).
- **SqlPackage:** `DropObjectsNotInSource=False` omite o drop de tabela sem erro; `BlockOnPossibleDataLoss=True` bloqueia toda tabela com linhas em remoção de coluna/estreitamento; refresh de dependentes automático (grate/Flyway não fazem — `SELECT *` fica com metadado velho após `sp_rename`). `DeployReport` da fase 1: 32 objetos, 2 alertas de perda de dados.
- **Build SDK-style em Linux:** 0 erros, 73 avisos `SQL71558` (caixa diferente entre referência e definição); exige SDK do .NET a partir do 8 com ICU; CRLF do Windows × LF do Git marca tudo como alterado.
- **Repositório:** pastas PG sem ordem de dependência (o carregador precisou de 3 rodadas para 59 arquivos); projeto PG que não monta pelas pastas (objetos faltando) → completar as pastas ou assumir o schema completo como fonte; seeds `DELETE`+`INSERT` não são reexecutáveis.

## Não coberto pela PoC
Agente Linux real e logins de privilégio mínimo (tudo rodou como `sa`/`postgres`); volume de dados e duração de locks; fase 2 do SQL Server com grate/Flyway; agente Windows.
