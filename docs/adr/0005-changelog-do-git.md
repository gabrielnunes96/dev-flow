# 0005. Derivar o changelog do histórico git do marketplace

> Situação: **aceita em 14/12/2026** · Demanda: `site-e-guias`

## Contexto
RF-9 e CA-13; RN-1 (fonte única); o `actions/checkout` padrão é raso; o `--check` roda sem rede. A regra do repositório é subir `version` ao publicar (CLAUDE.md).

## Decisão
`git log --reverse --topo-order --format=%H%x09%cs%x09%s -- .claude-plugin/marketplace.json` (com `TZ=UTC`) e `git show <h>:.claude-plugin/marketplace.json` por commit; cada mudança de `version` vira entrada (plugin, versão, data, assunto, hash curto), sem e-mail de autor. Sem git ou com clone raso, o changelog mostra só as versões atuais com aviso e o `--check` não reprova; `publicar.yml` usa `fetch-depth: 0` e falha se raso. Nada de data de geração nas páginas (saída determinística).

## Alternativas consideradas
| Opção | Prós | Contras |
| --- | --- | --- |
| `git log` + `git show` (escolhida) | Fonte única; ~26 chamadas | Precisa de histórico completo |
| `git log -p` com parse do diff | Uma chamada | Parse frágil de JSON fatiado |
| CHANGELOG.md à mão | Independe do git | Segunda fonte que diverge |

## Consequências
- **Positivas**: changelog nunca diverge das versões publicadas.
- **Negativas / custo**: mudança sem bump não aparece.
- **Riscos e como monitorar**: teste com repositório git temporário; passo do workflow que falha em clone raso.
- **Reversão**: barata.
