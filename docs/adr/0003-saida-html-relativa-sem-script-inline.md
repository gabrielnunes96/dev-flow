# 0003. Gerar arquivos .html com links relativos e sem script inline

> Situação: **aceita em 14/12/2026** · Demanda: `site-e-guias`

## Contexto
RN-6: o site abre de `file://`, onde não há `index.html` implícito nem `fetch`. A CSP do servidor não tem `unsafe-inline`.

## Decisão
Saída `_site/index.html` (escolha de idioma), `_site/{pt-BR,en}/<caminho>.html`, `_site/tema/`; todo link é relativo e aponta para arquivo; o link do outro idioma é gerado no HTML; o tema é aplicado por `tema/tema-inicial.js` bloqueante no `<head>`; nenhum `<script>` com corpo, `style=` ou `on*=`.

## Alternativas consideradas
| Opção | Prós | Contras |
| --- | --- | --- |
| `.html` explícito e relativo (escolhida) | Igual em `file://` e HTTP | URL com `.html` |
| URLs sem extensão (`/guias/solid/`) | URL limpa | Quebra em `file://` |
| Links absolutos | Simples | Quebra em `file://` |

## Consequências
- **Positivas**: mesma árvore no disco e no servidor; CSP `script-src 'self'`.
- **Negativas / custo**: no Firefox em `file://` o tema pode não persistir entre páginas.
- **Riscos e como monitorar**: teste falha se o HTML gerado tiver script inline, `style=` ou `on*=`.
- **Reversão**: barata.
