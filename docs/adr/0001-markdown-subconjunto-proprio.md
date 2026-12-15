# 0001. Converter Markdown com subconjunto próprio e escape total

> Situação: **aceita em 14/12/2026** · Demanda: `site-e-guias`

## Contexto
RN-5 proíbe pacotes fora da biblioteca padrão; o conteúdo vai para página pública com CSP estrita (sem script inline); CA-10 precisa reconhecer os H2. Na data da decisão, o manual era um HTML escrito à mão (`docs/manual/index.html`, 72 KB; removido na T11).

## Decisão
`scripts/markdown_site.py` converte um subconjunto fixo (títulos `##`–`####` com `id` sem acento, parágrafo, listas com um nível de aninhamento, tabela GFM, código cercado, citação e aviso `> [!NOTE|TIP|WARNING]`, `---`, imagem, código inline, forte, ênfase, link). Todo texto é escapado antes da marcação inline; HTML do autor sai como texto; URL só `http(s):`, `mailto:`, `#` ou relativa.

## Alternativas consideradas
| Opção | Prós | Contras |
| --- | --- | --- |
| Subconjunto próprio (escolhida) | ~250 linhas testáveis; segurança por construção | Sintaxe fora da lista sai literal |
| CommonMark completo à mão | Qualquer Markdown | Milhares de casos de borda sem requisito |
| Manter conteúdo em HTML | Sem parser | É o problema atual; abre injeção |

## Consequências
- **Positivas**: o único HTML que sai é o do gerador; fácil de auditar.
- **Negativas / custo**: o autor precisa conhecer o subconjunto (documentado em `contribuir.md`).
- **Riscos e como monitorar**: pedido de sintaxe nova entra só com teste em `tests/test_markdown_site.py`.
- **Reversão**: trocar o módulo.
