# Conhecimento atual: deploy declarativo de banco
<!-- dev-flow:conhecimento revisado_em=2026-12-04 produtos=mssqlserver,postgresql -->

> Parte volátil da stack, separada do método (a skill). A tabela de versões dos bancos é gerada por `scripts/atualizar_conhecimento.py` no repositório do dev-flow; as ferramentas de deploy (SqlPackage, pgschema, grate) não têm ciclos publicados no endoflife.date e são revisadas à mão pela revisão periódica (skill `atualizar-conhecimento`), sempre com aprovação humana. Antes de usar qualquer item, siga o procedimento *projeto primeiro* (`referencias/conhecimento.md` do plugin `fluxo`): a versão do projeto manda.

## Fontes oficiais
- https://learn.microsoft.com/sql/tools/sqlpackage/sqlpackage
- https://learn.microsoft.com/sql/tools/sql-database-projects/sql-database-projects (Microsoft.Build.Sql)
- https://github.com/pgplex/pgschema
- https://endoflife.date/mssqlserver e https://endoflife.date/postgresql (suporte e fim de vida; fonte da tabela abaixo)

## Versões
<!-- versoes:inicio -->
Gerado em 2026-12-04 por `scripts/atualizar_conhecimento.py` a partir de endoflife.date (ciclos com suporte e os 2 últimos sem suporte). Não editar à mão.

| Produto | Ciclo | Situação | Lançado | Suporte ativo até | Fim de suporte | Última |
| --- | --- | --- | --- | --- | --- | --- |
| mssqlserver | 17.0 | suportado | 2025-11-18 | 2031-01-06 | 2036-01-06 | 17.0.5065.9 CU11 |
| mssqlserver | 16.0 | suportado | 2022-11-16 | 2028-01-11 | 2033-01-11 | 16.0.4325.4 CU28 |
| mssqlserver | 15.0 | suporte ativo encerrado | 2019-11-04 | 2025-02-28 | 2030-01-08 | 15.0.4510.2 CU32+GDR |
| mssqlserver | 14.0 | suporte ativo encerrado | 2017-09-29 | 2022-10-11 | 2027-10-12 | 14.0.3570.2 CU31+GDR |
| mssqlserver | 13.0-sp3-acp | sem suporte | 2022-05-19 | 2026-07-14 | 2026-07-14 | 13.0.7095.1 Azure Connect pack+GDR |
| mssqlserver | 13.0-sp3 | sem suporte | 2021-09-15 | 2026-07-14 | 2026-07-14 | 13.0.6500.1 GDR |
| postgresql | 19 | suportado | 2026-11-19 | — | 2031-11-19 | 19.0 |
| postgresql | 18 | suportado | 2025-09-25 | — | 2030-11-14 | 18.7 |
| postgresql | 17 | suportado | 2024-09-26 | — | 2029-11-08 | 17.12 |
| postgresql | 16 | suportado | 2023-09-14 | — | 2028-11-09 | 16.16 |
| postgresql | 15 | suportado | 2022-10-13 | — | 2027-11-11 | 15.20 |
| postgresql | 14 | sem suporte | 2021-09-30 | — | 2026-11-12 | 14.25 |
| postgresql | 13 | sem suporte | 2020-09-24 | — | 2025-11-13 | 13.23 |
<!-- versoes:fim -->

### Ferramentas validadas em PoC (revisão manual, 2026-12-03)
| Item | Versão | Runtime / instalação |
|---|---|---|
| SqlPackage | 170.6.60 | `dotnet tool install -g microsoft.sqlpackage`; .NET 10 |
| Microsoft.Build.Sql | 2.4.0 | SDK do .NET a partir do 8, com ICU |
| pgschema | 1.15.0 | binário Go único + banco de plano (`--plan-host`) ou Postgres embutido |
| grate | 2.3.0 | .NET (tool ou autocontido) |

### Licenças
| Ferramenta | Situação |
|---|---|
| DacFx / SqlPackage | MIT |
| pgschema | Apache-2.0 |
| grate | MIT |
| Flyway Community | Apache-2.0; `dry-run` e `undo` só nas edições pagas |
| Atlas | núcleo Apache-2.0, mas SQL Server só no plano Pro |
| Liquibase 5.x | FSL-1.1-ALv2 (não OSI); uso interno em CI/CD gratuito |

## O que acompanhar
- Versões novas de SqlPackage, Microsoft.Build.Sql e pgschema (notas de versão nas fontes acima): rename no pgschema, mudanças nos parâmetros de publicação, runtime .NET exigido.
- Mudança de licença das ferramentas de migração/diff.
- Formato do `pg_dump` (ferramentas que parseiam dump quebram a cada versão principal).

## Mudanças a observar
- 2026-12 (PoC; vale a partir do PostgreSQL 18): `pg_dump` emite `\restrict`/`\unrestrict` — ferramentas que parseiam dump (apgdiff) quebram; normalizar antes de comparar.
