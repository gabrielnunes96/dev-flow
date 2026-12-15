# 0004. Buscar no cliente com índice .js por idioma carregado sob demanda

> Situação: **aceita em 14/12/2026** · Demanda: `site-e-guias`

## Contexto
RF-10 e CA-14: busca sem servidor e sem `fetch`; home abaixo de 300 KB; ~40 páginas por idioma.

## Decisão
O gerador grava `_site/<idioma>/busca-indice.js` (`window.BUSCA_INDICE=[{t,u,s,x}]`, texto puro). `busca.js` injeta o script no primeiro foco da caixa. Normalização minúscula + NFD sem marcas, tokens `[a-z0-9]+`, todos os termos como prefixo; título pesa 10, texto 1; trecho inserido com `textContent`.

## Alternativas consideradas
| Opção | Prós | Contras |
| --- | --- | --- |
| Texto puro + varredura linear (escolhida) | ~60 linhas de JS; fora da home | O(n) por tecla (irrelevante no volume) |
| Índice invertido pré-computado | Consulta rápida | Mais código e arquivo maior sem volume que peça |
| Biblioteca (lunr etc.) | Ranking melhor | Dependência externa |

## Consequências
- **Positivas**: custo zero na home.
- **Negativas / custo**: sem radical (só prefixo).
- **Riscos e como monitorar**: teste alerta índice acima de 500 KB.
- **Reversão**: trocar `busca.js`.
