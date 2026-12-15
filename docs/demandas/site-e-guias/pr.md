## Site de documentação e guias de princípios

Troca o manual em HTML e PDF por um site em português e inglês, gerado do próprio repositório, com guias que explicam o porquê de cada prática.

### O que muda
| Tarefa | O que muda | Commit |
| --- | --- | --- |
| T1 | Conversor de Markdown com escape total | 336e888 |
| T2 | Gerador do site com `--check` (idiomas, links, HTML seguro) | f75e748 |
| T3 | Catálogo e referência do perfil gerados dos manifestos e do schema | b996a69 |
| T4 | Histórico de versões de cada plugin, tirado do git | 1c606ca |
| T5 | Tema claro e escuro, home e vídeo; mídia com metadados é recusada | 0b56acc |
| T6 | Busca no navegador, sem servidor | 88a4c3a |
| T7 | Guias de uso migrados do manual, montador de instalação e botão de copiar | 013cdc5 |
| T8 | Nove guias de princípios: o porquê e onde o fluxo garante | 20697d0 |
| T9 | Páginas Sobre e Como contribuir | 8b606ed |
| T10 | CI no GitHub e actions fixadas por SHA | cc315eb |
| T11 | Manual HTML, gerador de PDF e PDF removidos | 67637d3 |
| T12 | Publicação por rsync com chave restrita e guia do servidor | 4432794 |

### Impacto em consumidores
- **Plugins:** nenhuma mudança de comportamento. O `fluxo` vai para 0.6.2 só por descrições novas no schema do perfil.
- **Links:** `docs/manual/index.html` e o PDF deixam de existir; links externos para eles quebram.
- **Quem contribui:** plugin, skill ou agente novo passa a exigir a descrição em inglês em `docs/site/conteudo/en/catalogo.json`, e plugin novo, o grupo em `docs/site/grupos.json`. O CI reprova sem isso.

### Como foi validado
- **Testes:** 292 passando (`python -m unittest discover -s tests`), além de `gerar_site.py --check`, `sincronizar_hosts.py --check` e `claude plugin validate`.
- **Navegador:** axe nas 56 páginas, em 360 px escuro e 1440 px claro, sem violação séria ou crítica, sem erro no console e sem rolagem horizontal. Busca conferida em `file://` sem rede.
- **Publicação:** ensaiada em contêineres, com os passos reais do workflow contra um Ubuntu 24.04 e o Caddyfile em `caddy:2`. Com a chave de deploy, shell, comando, túnel, leitura e saída da pasta são recusados.

### Pendências e decisões
- **Servidor (CA-18 e CA-19):** falta o mantenedor aplicar [`docs/site/servidor/LEIAME.md`](https://github.com/gabrielnunes96/dev-flow/blob/main/docs/site/servidor/LEIAME.md) na VM e criar o environment `producao`. **Até lá, o workflow "Publicar o site" falha a cada push em `main`**, dizendo qual segredo falta.
- **Atalho da busca:** é Ctrl+K, e não `/` como no plano. Atalho de tecla única viola a WCAG 2.1.4 e dispara com comando de voz.
- **Legenda do vídeo:** só em português.
- **Risco aceito:** a pasta do site na VM não tem limite de disco (descrito no LEIAME).

### Implantação
1. Criar o environment `producao` restrito a `main`, antes do merge.
2. Merge em `main`.
3. Preparar a VM pelo LEIAME e cadastrar os segredos.
4. Rodar "Publicar o site" à mão e conferir.

Volta: reverter o merge; no servidor, remover a chave e o bloco do Caddy.

Especificações: `docs/demandas/site-e-guias/`

🤖 Generated with [Claude Code](https://claude.com/claude-code)
