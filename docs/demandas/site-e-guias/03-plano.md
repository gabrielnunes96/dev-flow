# Site de documentação e guias de princípios — Plano de desenvolvimento

> Demanda: `site-e-guias` · Base: técnica v1 · 14/12/2026 · Situação: **aprovado em 14/12/2026**
> Fonte da verdade das tarefas: `tarefas.json` (este arquivo traz a tabela gerada por `plano.py tabela` e a narrativa).

## Ordem e paralelismo
- **Sequência obrigatória:** T1 → T2. Todo o resto depende do gerador.
- **Depois de T2, em paralelo:** T3, T4, T5, T8, T9 e T10. Cada uma mexe em arquivos diferentes; as funções novas entram em `gerar_site.py` em blocos separados.
- **Segunda rodada:**
  - T6 depois de T5: a caixa de busca fica no tema.
  - T7 depois de T3 e T5: o montador lê o catálogo e usa o tema.
  - T12 depois de T10: segue o padrão do `ci.yml`.
- **Por último:** T11. O legado só sai depois que o conteúdo estiver migrado (T7) e o CI do site existir (T10).
- **Sugestão de ordem sequencial:** T1, T2, T3, T5, T7, T6, T8, T9, T4, T10, T11, T12.

## Tarefas
| ID | Tarefa | Stack | Depende de | Estado | WI | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| T1 | Conversor de Markdown com escape total | python | — | a_fazer | — | — |
| T2 | Gerador de páginas de conteúdo com --check | python | T1 | a_fazer | — | — |
| T3 | Catálogo e referência do perfil gerados | python | T2 | a_fazer | — | — |
| T4 | Changelog a partir do git | python | T2 | a_fazer | — | — |
| T5 | Tema visual, home e vídeo opcional | python | T2 | a_fazer | — | — |
| T6 | Busca no cliente | python | T5 | a_fazer | — | — |
| T7 | Guias de uso migrados do manual e montador | python | T3, T5 | a_fazer | — | — |
| T8 | Guias de princípios e conhecimento sempre atual | python | T2 | a_fazer | — | — |
| T9 | About e guia de contribuição | python | T2 | a_fazer | — | — |
| T10 | CI no GitHub e actions fixadas | python | T2 | a_fazer | — | — |
| T11 | Remover o manual legado e apontar para o site | python | T7, T10 | a_fazer | — | — |
| T12 | Publicação na VM e documentação do servidor | python | T10 | a_fazer | — | — |
| T13 | Doação por Pix na página inicial e na Sobre (incluída em 15/12/2026) | python | T9 | a_fazer | — | — |

## Correspondência do manual (CA-9, conferida por teste na T7)
| Seção do manual (`docs/manual/index.html`) | Página do site |
| --- | --- |
| Visão geral (`inicio`) | `index` |
| Instalação (`instalar`) | `comece-aqui` |
| Monte sua instalação (`montador`) | `comece-aqui` (montador) |
| Configurar um projeto (`iniciar`) | `guias/configurar-projeto` |
| Ciclo de uma demanda (`demanda`) | `guias/ciclo-da-demanda` |
| Ciclo da tarefa (`tarefa`) | `guias/ciclo-da-tarefa` |
| Corrigir bugs (`bugs`) | `guias/corrigir-bugs` |
| Decisões de arquitetura (`arquitetura`) | `guias/arquitetura` |
| Dia a dia (`diaadia`) | `guias/dia-a-dia` |
| Agentes especialistas (`agentes`) | `catalogo` (agentes, gerado) |
| Catálogo de plugins (`catalogo`) | `catalogo` (gerado) |
| O perfil do projeto (`perfil`) | `perfil` (gerado) + `guias/configurar-projeto` |
| CI/CD (`cicd`) | `guias/ci-cd` |
| Proteções (`protecoes`) | `guias/protecoes` |
| Método de raciocínio (`raciocinio`) | `guias/metodo-de-raciocinio` |
| Conhecimento atual (`conhecimento`) | `principios/conhecimento-sempre-atual` + `guias/conceitos` (custo e modelos) |
| Problemas comuns (`problemas`) | `guias/problemas-comuns` |
| Glossário (`glossario`) | `guias/glossario` |

## Definição de pronto (vale para toda tarefa)
1. Critérios de aceite da tarefa cobertos por teste.
2. Suíte de testes verde (`python -m unittest discover -s tests`).
3. Revisão sem achado grave pendente.
4. Validação registrada: o `validacao` do perfil e o da tarefa (navegador na T5 e na T6). Se não validar, registrar o motivo.
5. Commit único da tarefa no formato do perfil.
6. `tarefas.json` atualizado.

## Riscos de execução
- **Volume de texto (T7, T8):** cerca de 30 páginas vezes 2 idiomas. Plano B: dividir T7 e T8 em pt-BR e en se não couberem numa sessão.
- **Playwright e axe-core (T5, T6) precisam de rede para instalar.** Plano B: validação manual no navegador, registrada no card.
- **Fontes woff2 (T5)** precisam ser baixadas das fontes oficiais (OFL). Plano B: a pilha de fontes do sistema, sem arquivo.
- **T12 depende da D-4 e da VM.** O CA-19 só fecha quando o mantenedor aplicar a configuração. A tarefa termina com os arquivos e o workflow prontos.
- **Conteúdo do mantenedor (D-1, D-2, D-3):** o about sai com marcador e a home sem vídeo até chegarem.
