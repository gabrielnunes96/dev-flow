# Site de documentação e guias de princípios — Especificação funcional

> Demanda: `site-e-guias` · Versão 1 · 14/12/2026 · Situação: **aprovada em 14/12/2026**

## 1. Objetivo
Dar ao dev-flow uma documentação pública, moderna e bilíngue (pt-BR e inglês), com uma única fonte de conteúdo que não diverge do código, guias que explicam **por que** o fluxo trabalha como trabalha e uma página sobre o autor, publicada automaticamente na VM do mantenedor.

## 2. Contexto
- Hoje o mesmo conteúdo vive em três lugares mantidos à mão: `README.md`, `docs/manual/index.html` (≈ 72 KB de HTML) e `docs/gerar_manual.py` (texto embutido no código que gera `docs/manual-dev-flow.pdf`). Cada plugin novo exige editar os três; eles já divergem.
- O catálogo (plugins, skills, agentes, versões) já existe em forma estruturada: `.claude-plugin/marketplace.json`, `plugin.json` e o frontmatter de `SKILL.md` e dos agentes.
- `plugins/fluxo/referencias/raciocinio.md` diz **como** os especialistas pensam; não há texto que explique **por que** SOLID, clean code, simplicidade, commit por tarefa, teste por critério, revisão antes do commit e conhecimento datado são as escolhas do fluxo, nem quando não aplicá-las.
- O repositório está no GitHub, mas testes e validação rodam só no Azure Pipelines (`azure-pipelines.yml`); `.github/workflows/` tem apenas a revisão mensal do conhecimento.
- O mantenedor tem uma VM na Oracle Cloud (6 GB) que já roda outra aplicação e pode servir o site.
- Há um vídeo de apresentação publicado no LinkedIn do mantenedor; o download exige login e o domínio não é acessível desta sessão.

## 3. Atores
| Ator | Papel |
| --- | --- |
| Visitante | Dev ou time avaliando o dev-flow; lê a home, o comece aqui e o about. |
| Usuário do fluxo | Consulta guias, catálogo, perfil e problemas comuns no dia a dia. |
| Mantenedor | Escreve conteúdo, publica plugins, aplica a configuração do servidor. |
| Pipeline (GitHub Actions) | Verifica o site em todo PR e publica na VM a cada mudança em `main`. |

## 4. Escopo
**Dentro:**
- Gerador de site estático a partir de arquivos de conteúdo (Markdown) e dos manifestos do marketplace.
- Páginas: home (com vídeo opcional e o fluxo de uma demanda), comece aqui, guias de uso, guias de princípios, catálogo, referência do perfil, como o conhecimento se mantém atual, problemas comuns, glossário, about e changelog.
- Conteúdo em pt-BR e inglês, com troca de idioma em qualquer página.
- Busca no site, tema claro/escuro, impressão legível.
- Guias de princípios: código (SOLID, clean code, simplicidade), Git (commits por tarefa e convencionais), qualidade (testes, revisão, segurança, ADR) e conhecimento sempre atual.
- Direção visual pelo agente `design:designer`, partindo do tema atual do manual.
- Workflow de CI no GitHub espelhando o Azure (testes, conhecimento, hosts, validação de plugins, site em dia).
- Workflow de publicação na VM e documentação da configuração do servidor (Caddy, usuário de deploy, chave restrita).
- Remoção de `docs/manual/index.html`, `docs/gerar_manual.py` e `docs/manual-dev-flow.pdf`; README, CLAUDE.md e testes apontando para a nova fonte.

**Fora (explícito):**
- Features novas do fluxo (`/fluxo:rapido`, `explicar`, `atualizar-dependencias`, `refatorar`, `release`, `incidente`, `stack-observabilidade`, `stack-nginx`) — outra demanda.
- Traduzir as skills, agentes e `atual.md` para inglês (o fluxo continua em pt-BR; só o site é bilíngue).
- Aplicar a configuração na VM (DNS, Caddy, usuário, firewall): feita pelo mantenedor, seguindo a documentação.
- Hospedar o vídeo em serviço externo, analytics, comentários, formulário de contato.
- PDF gerado.

## 5. Regras de negócio
| ID | Regra | Origem |
| --- | --- | --- |
| RN-1 | Cada informação tem uma só fonte: catálogo, versões e descrições vêm dos manifestos e frontmatter; textos vêm dos arquivos de conteúdo. Nada do site é editado à mão depois de gerado. | Diagnóstico (três fontes divergentes) |
| RN-2 | Toda página existe nos dois idiomas. Faltar a versão de um idioma é erro de verificação, não aviso. | Decisão do usuário (bilíngue) |
| RN-3 | Descrições do catálogo em inglês ficam num arquivo de tradução do site; plugin, skill ou agente sem tradução é erro de verificação. As skills continuam só em pt-BR. | RN-2 + convenção pt-BR do repositório |
| RN-4 | O site gerado **não é versionado**: é produzido no CI e localmente a partir das fontes, então não há cópia para ficar desatualizada. A verificação (`--check`) roda sem rede e reprova o PR com conteúdo inconsistente. | Convenção do repositório; changelog vem do git (gerar dentro do próprio commit seria circular) |
| RN-5 | O gerador segue a convenção dos scripts: só biblioteca padrão, `python -I`, código de saída significativo. | CLAUDE.md |
| RN-6 | O site funciona aberto direto do disco (`file://`) e servido por HTTP, sem servidor de aplicação; fontes e scripts externos são opcionais (há fallback local). | Uso atual do manual (abre no navegador) |
| RN-7 | Guia de princípio responde sempre: o que é, por que é a escolha do fluxo, quando **não** aplicar e onde o dev-flow garante (hook, agente, skill, teste), com link para o arquivo. | Pedido do usuário ("o porquê") |
| RN-8 | Versões, LTS e datas citadas nos guias seguem a regra do conhecimento volátil: apontam para `atual.md`, não são copiadas no texto. | CLAUDE.md |
| RN-9 | Publicação é automática só a partir de `main`; credenciais da VM ficam em segredos do GitHub e nunca aparecem em log ou no repositório. O usuário de deploy só escreve na pasta do site. | Regras do `stack-linux` e do guard |
| RN-10 | Mudança no servidor (Caddy, usuário, firewall, DNS) é do humano; o repositório só documenta e versiona a configuração. | `stack-linux` |
| RN-11 | Vídeo e about são conteúdo do mantenedor; sem o arquivo de vídeo a home continua completa (bloco do vídeo some). | Vídeo indisponível nesta sessão |
| RN-12 | Página nova, plugin novo ou skill nova aparecem no site sem editar template: basta o conteúdo ou o manifesto. | RN-1 |

## 6. Requisitos funcionais
| ID | Requisito | Regras |
| --- | --- | --- |
| RF-1 | Um comando gera o site completo (HTML, CSS, JS, índice de busca, mídia) numa pasta de saída a partir do conteúdo e dos manifestos. | RN-1, RN-5, RN-12 |
| RF-2 | O mesmo comando com `--check` gera em memória e sai com código ≠ 0 se houver página faltando em um idioma, tradução de catálogo faltando, link interno quebrado ou conteúdo sem as seções obrigatórias. | RN-2, RN-3, RN-4 |
| RF-3 | Catálogo gerado: todo plugin do `marketplace.json` com versão, categoria, descrição, skills (nome, descrição, comando) e agentes (nome, modelo, descrição), nos dois idiomas. | RN-1, RN-3 |
| RF-4 | Referência do perfil gerada do `projeto.schema.json`: seções, campos, tipos e descrições. | RN-1 |
| RF-5 | Home com: proposta de valor, o fluxo de uma demanda (passos e pontos de aprovação), vídeo de apresentação quando existir, atalhos para comece aqui, guias e catálogo. | RN-11 |
| RF-6 | Guias de uso migrados do manual atual (instalação, configurar projeto, ciclo da demanda, ciclo da tarefa, depurar, arquitetura, dia a dia, CI/CD, proteções, problemas comuns, glossário), sem perda de conteúdo. | RN-1 |
| RF-7 | Guias de princípios: SOLID; clean code; simplicidade (YAGNI, sem abstração sem requisito); commits por tarefa e convencionais; testes por critério de aceite; revisão antes do commit; segurança (STRIDE e OWASP); decisões registradas (ADR); conhecimento sempre atual (endoflife → `atual.md` → suíte de comportamento → PR com aprovação humana, e por que novidade vira sugestão). | RN-7, RN-8 |
| RF-8 | About: quem criou, trajetória, projetos e links, a partir de um arquivo de conteúdo do mantenedor. | RN-11 |
| RF-9 | Changelog por plugin gerado do histórico de versões disponível (versões do `marketplace.json` e commits que as alteraram). | RN-1 |
| RF-10 | Busca por título e texto de todas as páginas do idioma atual, no navegador, sem servidor. | RN-6 |
| RF-11 | Troca de idioma leva à mesma página no outro idioma; troca de tema (claro, escuro, sistema) persiste entre páginas. | RN-2 |
| RF-12 | Workflow `ci.yml` no GitHub em PR e push para `main`: testes, verificação do conhecimento, `sincronizar_hosts.py --check`, `claude plugin validate` e `gerar site --check`. | RN-4 |
| RF-13 | Workflow de publicação: em push para `main` (e manual), gera o site e envia para a VM por SSH/rsync usando segredos do repositório, apagando no destino o que saiu do site. | RN-9 |
| RF-14 | Documentação do servidor versionada: Caddyfile do site, criação do usuário de deploy sem `sudo`, chave SSH restrita à pasta do site, segredos a cadastrar no GitHub e passo a passo de DNS. | RN-9, RN-10 |
| RF-15 | Remoção do manual HTML manual, do gerador de PDF e do PDF; README e CLAUDE.md apontam para o site e para os arquivos de conteúdo; teste que hoje lê `docs/manual/index.html` passa a validar o site. | RN-1 |
| RF-16 | Doação opcional por Pix na página inicial e na Sobre, com QR Code e código para copiar (pedido do mantenedor em 15/12/2026). Só chave aleatória: CPF, telefone e e-mail não entram. | — |

## 7. Requisitos não funcionais
- **Desempenho:** página inicial abaixo de 300 KB transferidos sem o vídeo; vídeo com `preload="none"` e pôster.
- **Acessibilidade:** contraste AA nos dois temas, navegação por teclado, foco visível, `prefers-reduced-motion` respeitado, `lang` correto por idioma, vídeo com legenda quando houver.
- **Responsivo:** legível de 360 px a desktop largo; menu lateral recolhível no celular.
- **Segurança:** site sem formulários nem cookies; cabeçalhos de segurança (CSP, HSTS, `X-Content-Type-Options`, `Referrer-Policy`) no Caddyfile; nenhum segredo no log do workflow.
- **Manutenção:** gerador coberto por testes em `tests/`; só biblioteca padrão.
- **Compatibilidade:** quem abre o repositório e lê o README continua achando instalação e comandos; o README aponta para o site. Links externos para `docs/manual/index.html` deixam de funcionar, porque o arquivo é removido (RF-15).

## 8. Critérios de aceite
- **CA-1** (RF-1, RN-5) — Dado o repositório limpo e Python sem pacotes extras, quando rodo o gerador com `python -I`, então a pasta de saída tem `index.html` de cada idioma, as páginas de todos os guias, o catálogo, a referência do perfil, o about, o changelog, CSS, JS e o índice de busca, e o código de saída é 0.
- **CA-2** (RF-2, RN-4) — Dado o repositório atual, quando rodo `--check`, então sai com 0 sem gravar nada; dada a pasta de saída, quando confiro o `git status`, então ela é ignorada pelo git.
- **CA-3** (RF-2, RN-2) — Dada uma página de conteúdo só em pt-BR, quando rodo `--check`, então ele falha nomeando o arquivo em inglês que falta.
- **CA-4** (RF-2, RN-3) — Dado um plugin novo no `marketplace.json` sem tradução em inglês, quando rodo `--check`, então ele falha nomeando o plugin.
- **CA-5** (RF-2) — Dado um link interno para página inexistente, quando rodo `--check`, então ele falha nomeando a página de origem e o destino.
- **CA-6** (RF-3, RN-12) — Dado o marketplace atual, quando gero o site, então todo plugin aparece no catálogo dos dois idiomas com a versão do `marketplace.json`, e toda skill e todo agente dele aparecem com descrição; o teste confere contra os manifestos.
- **CA-7** (RF-4) — Dado o `projeto.schema.json`, quando gero o site, então toda propriedade de primeiro nível aparece na referência do perfil.
- **CA-8** (RF-5, RN-11) — Dado que não há arquivo de vídeo, quando gero o site, então a home não tem elemento de vídeo nem link quebrado; dado o arquivo de vídeo no lugar documentado, então a home tem o vídeo com pôster e `preload="none"`.
- **CA-9** (RF-6) — Dado o manual atual, quando comparo seus títulos de seção com o site gerado, então toda seção tem página ou seção correspondente nos dois idiomas (lista de correspondência registrada na demanda).
- **CA-10** (RF-7, RN-7) — Dado cada guia de princípio, quando leio, então ele tem as seções "O que é", "Por que no dev-flow", "Quando não aplicar" e "Onde o fluxo garante" com ao menos um link para arquivo do repositório; o teste confere as seções nos dois idiomas.
- **CA-11** (RF-7, RN-8) — Dado os guias, quando procuro número de versão de linguagem ou framework, então não há; referências de versão apontam para `atual.md`.
- **CA-12** (RF-8) — Dado o arquivo de conteúdo do about, quando gero o site, então a página about existe nos dois idiomas e está no menu.
- **CA-13** (RF-9) — Dado o histórico do git, quando gero o site, então o changelog lista, por plugin, as versões encontradas com data e mensagem do commit que as publicou.
- **CA-14** (RF-10, RN-6) — Dado o site aberto por `file://` sem rede, quando busco "guard", então aparecem as páginas que tratam do guard, e a página abre ao clicar.
- **CA-15** (RF-11) — Dado que estou em um guia em pt-BR com tema escuro, quando troco para inglês, então abre o mesmo guia em inglês, ainda no tema escuro.
- **CA-16** (NF) — Dada a home e um guia, quando passo uma verificação automática de acessibilidade (axe) nos dois temas e em 360 px e 1440 px, então não há violação séria ou crítica, e a home sem vídeo transfere menos de 300 KB.
- **CA-17** (RF-12) — Dado um PR no GitHub com página sem a versão em inglês, quando o `ci.yml` roda, então o job falha no passo do site; com tudo em dia, todos os passos passam.
- **CA-18** (RF-13, RN-9) — Dado um push em `main`, quando o workflow de publicação roda com os segredos cadastrados, então a pasta da VM recebe o site novo (arquivos removidos somem) e o log não mostra host, chave nem caminho privado; em branch que não é `main`, a publicação não roda.
- **CA-19** (RF-14, RN-10) — Dada a documentação do servidor, quando o mantenedor segue o passo a passo numa VM Ubuntu, então o site responde por HTTPS no domínio com os cabeçalhos de segurança, e o usuário de deploy não consegue escrever fora da pasta do site nem abrir shell interativo.
- **CA-20** (RF-15) — Dado o repositório após a demanda, quando procuro `docs/manual/index.html`, `gerar_manual.py` ou `manual-dev-flow.pdf`, então não existem; README e CLAUDE.md apontam para o site; `python -m unittest discover -s tests` passa.
- **CA-21** (RF-16) — Dado o site gerado, quando abro a página inicial ou a Sobre em qualquer idioma, então vejo o QR Code e o código Pix copia e cola, os dois com a mesma chave; trocar a chave sem trocar a imagem reprova os testes.

## 9. Impacto em consumidores
- Quem abria `docs/manual/index.html` passa a abrir o site gerado (no repositório e publicado); o README mostra os dois caminhos.
- Quem usava o PDF passa a imprimir pelo navegador.
- Mantenedor: plugin novo exige a tradução da descrição em inglês (o CI acusa).
- `tests/test_marketplace.py::test_readme_e_manual_listam_toda_stack` muda de alvo (site em vez do manual).

## 10. Dúvidas em aberto
| # | Dúvida | Para quem | Resposta |
| --- | --- | --- | --- |
| D-1 | Conteúdo do about: nome de exibição, trajetória, projetos, links e foto (opcional). | Mantenedor | **Respondida (14/12):** dados do portfólio e do LinkedIn, e foto; ver `insumos/README.md`. |
| D-2 | Arquivo do vídeo de apresentação (`.mp4`, idealmente com legenda `.vtt`): o LinkedIn exige login e não é acessível desta sessão. | Mantenedor | **Respondida (14/12):** `apresentacao.mp4` e `apresentacao.pt-BR.vtt` (legenda gerada com o vídeo), movidos para `docs/site/midia/` na T5. |
| D-3 | Domínio ou subdomínio que vai apontar para a VM. | Mantenedor | **Decidida (14/12):** subdomínio `devflow-docs.duckdns.org`, criado no DuckDNS em 14/12 e já resolvendo para a VM. Entra no Caddyfile como bloco próprio, fora do `DOMINIO` do ToFalany. |
| D-4 | Sistema operacional da VM e o que já escuta nas portas 80/443 (a aplicação atual usa proxy?). Define se o Caddy serve sozinho ou ganha um bloco no proxy existente. | Mantenedor | **Respondida (14/12):** Ubuntu 24.04 aarch64; já há um Caddy em contêiner nas portas 80/443, então o site entra como bloco nesse Caddy (variante b da ADR 0007). Ver `insumos/README.md`. |

> Aprovação: a especificação técnica só começa com esta seção vazia (ou com as dúvidas restantes marcadas como não bloqueantes) e com a aprovação registrada no topo.
