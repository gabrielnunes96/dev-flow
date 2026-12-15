# 0002. Manter conteúdo bilíngue em árvores paralelas e catálogo traduzido em JSON

> Situação: **aceita em 14/12/2026** · Demanda: `site-e-guias`

## Contexto
RN-2 e RN-3 tornam erro a falta de tradução; RF-11 exige trocar de idioma para a mesma página; a biblioteca padrão não lê YAML; as skills continuam só em pt-BR.

## Decisão
Conteúdo em `docs/site/conteudo/pt-BR/<caminho>.md` e `docs/site/conteudo/en/<caminho>.md`, mesmo caminho nos dois; frontmatter `chave: valor` (`titulo`, `descricao`, `secao`, `ordem`, `tipo`). Descrições em inglês do catálogo e do perfil em `docs/site/conteudo/en/catalogo.json` com chaves planas (`fluxo`, `fluxo/skill/demanda`, `fluxo/agente/arquiteto`, `perfil/stacks`). O `--check` faz a diferença simétrica dos caminhos e das chaves.

## Alternativas consideradas
| Opção | Prós | Contras |
| --- | --- | --- |
| Árvores paralelas + JSON (escolhida) | Verificação = diferença de conjuntos; troca de idioma trivial | Slug pt-BR na URL em inglês |
| Sufixo `.en.md` lado a lado | Par visível no diretório | Mistura idiomas; prefixo tratado em todo lugar |
| Tradução no frontmatter das skills | Perto da fonte | Contraria "skills só em pt-BR" |

## Consequências
- **Positivas**: plugin ou página sem tradução quebra o CI.
- **Negativas / custo**: toda mudança de texto é feita duas vezes.
- **Riscos e como monitorar**: tradução desatualizada não é detectada; revisão no PR.
- **Reversão**: renomear pastas.
