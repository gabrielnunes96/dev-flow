# 0006. Organizar o gerador em dois módulos em scripts/ e o tema em docs/site/

> Situação: **aceita em 14/12/2026** · Demanda: `site-e-guias`

## Contexto
O padrão do repositório é um script por comando em `scripts/` com vizinhos por `sys.path.insert` (`scripts/sincronizar_hosts.py`); RN-12 pede página nova sem editar template.

## Decisão
`scripts/gerar_site.py` (CLI, leitura das fontes, catálogo, perfil, changelog, índice, verificação, escrita) e `scripts/markdown_site.py` (puro). Tema em `docs/site/tema/` com um modelo `pagina.html` (`string.Template`) e menu gerado de `secao`/`ordem`. Saída em `_site/` (gitignored). Changelog e busca só viram módulo próprio se `gerar_site.py` passar de ~600 linhas.

## Alternativas consideradas
| Opção | Prós | Contras |
| --- | --- | --- |
| Dois módulos (escolhida) | Segue o padrão; parser testável à parte | Arquivo principal médio |
| Pacote `scripts/site/` com N módulos | Separação fina | Camadas sem requisito |
| Arquivo único | Menos imports | Parser misturado com I/O |

## Consequências
- **Positivas**: fora de `plugins/`, não afeta `sincronizar_hosts.py` nem versões.
- **Negativas / custo**: nenhum relevante.
- **Riscos e como monitorar**: tamanho do arquivo principal.
- **Reversão**: trivial.
