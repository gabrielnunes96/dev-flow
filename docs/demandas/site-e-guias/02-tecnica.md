# Site de documentação e guias de princípios — Especificação técnica

> Demanda: `site-e-guias` · Base: funcional v1 · 14/12/2026 · Situação: **aprovada em 14/12/2026**

## 1. Visão da solução
Um gerador só com biblioteca padrão lê conteúdo Markdown bilíngue e os manifestos do marketplace e grava um site estático em `_site/` (não versionado). O CI do GitHub verifica o site em todo PR; em `main`, um workflow gera de novo e envia à VM por rsync com chave restrita; o Caddy serve a pasta com HTTPS e cabeçalhos de segurança.

```text
docs/site/conteudo/{pt-BR,en}/**.md ─┐
docs/site/conteudo/en/catalogo.json ─┤
docs/site/grupos.json ───────────────┤
.claude-plugin/marketplace.json ─────┼─> scripts/gerar_site.py ──> _site/ ──rsync (rrsync -wo)──> VM /srv/dev-flow-site <── Caddy (HTTPS)
plugins/*/skills/*/SKILL.md, agents ─┤        │ usa scripts/markdown_site.py
plugins/fluxo/schema/projeto.schema ─┤        └─ --check: gera em memória, valida, sai ≠ 0
git log -- marketplace.json ─────────┘
docs/site/tema/ (pagina.html, estilo.css, fontes/, tema-inicial.js, site.js, busca.js, idioma.js)
```

## 2. Componentes afetados
| Componente | Stack | O que muda | Arquivos-chave (existentes) |
| --- | --- | --- | --- |
| `scripts/gerar_site.py` (novo) | python | CLI `--saida DIR` (padrão `_site`) e `--check`; lê fontes, monta catálogo, perfil, changelog, índice de busca; verifica; grava. Padrão de `sincronizar_hosts.py`. | `scripts/sincronizar_hosts.py:18-23,30,137,158` (docstring "Uso:", `RAIZ`, `argparse`, `sys.exit(main())`) |
| `scripts/markdown_site.py` (novo) | python | Conversor de subconjunto de Markdown com escape total (ADR 0001). Puro, sem I/O. | — |
| Frontmatter | python | Função própria em `gerar_site.py` (`chave: valor`, aspas, listas `[a, b]`), seguindo `scripts/avaliar_agentes.py:55-68`. Não se extrai módulo comum nesta demanda. | `tests/test_marketplace.py:20-31`, `scripts/avaliar_agentes.py:55-68` |
| `docs/site/conteudo/{pt-BR,en}/` (novo) | conteúdo | Páginas: `index`, `comece-aqui`, `guias/*` (migração das 18 seções do manual), `principios/*` (9 guias), `conhecimento`, `about`, `contribuir` (subconjunto de Markdown). Catálogo, perfil e changelog são gerados. | `docs/manual/index.html:305-661`, `README.md`, `docs/conceitos.md` |
| `docs/site/conteudo/en/catalogo.json` (novo) | conteúdo | Descrições em inglês, chaves planas: `<plugin>`, `<plugin>/skill/<nome>`, `<plugin>/agente/<nome>`, `perfil/<propriedade>`. | — |
| `docs/site/grupos.json` (novo) | conteúdo | Plugin → grupo (`nucleo`, `ci`, `linguagem`, `banco`, `infra`, `extra`); o `category` do marketplace não distingue esses grupos. | `docs/manual/index.html:718` (`CATS`) |
| `docs/site/tema/` (novo) | front | Modelo único `pagina.html` (`string.Template`), CSS a partir de `plugins/design/templates/tokens.css` (atributo `data-tema`), fontes woff2 locais (OFL), JS em arquivos. Direção visual pelo `design:designer`. | `plugins/design/templates/tokens.css`, `docs/manual/index.html:14-46,816-868` |
| `docs/site/servidor/` (novo) | infra | `Caddyfile` (variantes a/b/c da ADR 0007), `LEIAME.md` com o passo a passo da VM (usuário, chave, sshd, Caddy, DNS, segredos do GitHub). | — |
| `.github/workflows/ci.yml` (novo) | CI | Espelha `azure-pipelines.yml` + `gerar_site.py --check`. | `azure-pipelines.yml:11-37` |
| `.github/workflows/publicar.yml` (novo) | CI | Gera e publica em `main`. | — |
| `.github/workflows/conhecimento.yml` | CI | Actions fixadas por SHA (achado de segurança 6). | `.github/workflows/conhecimento.yml:19-24` |
| `.github/dependabot.yml` (novo) | CI | Atualização de `github-actions`. | — |
| `tests/test_markdown_site.py`, `tests/test_gerar_site.py`, `tests/test_workflows.py` (novos) | python | Ver seção 8. | `tests/apoio.py` |
| `tests/test_marketplace.py` | python | `test_readme_e_manual_listam_toda_stack` passa a conferir o catálogo gerado em memória. | `tests/test_marketplace.py:81-86` |
| Remoções | — | `docs/manual/index.html`, `docs/gerar_manual.py`, `docs/manual-dev-flow.pdf`. | — |
| `README.md`, `CLAUDE.md`, `.gitignore`, `.claude/projeto.json` | docs | Link do manual → site; seção Estrutura/Comandos; `_site/`; `ci.arquivos` inclui os workflows do GitHub. | `README.md:7`, `CLAUDE.md:13` |

## 3. Contratos
| Contrato | Antes | Depois | Compatibilidade |
| --- | --- | --- | --- |
| `python -I scripts/gerar_site.py [--saida DIR]` | — | Grava o site; 0 ok, 1 erro de verificação (lista no stderr: arquivo e motivo), 2 uso inválido | novo |
| `python -I scripts/gerar_site.py --check` | — | Gera em memória, não grava; mesmos códigos | novo |
| Frontmatter de página | — | `titulo`, `descricao`, `secao`, `ordem` (int), `tipo` (`guia` \| `principio` \| `pagina`); `principio` exige H2 "O que é / Por que no dev-flow / Quando não aplicar / Onde o fluxo garante" (en: "What it is / Why dev-flow does it / When not to apply / Where the flow enforces it") | novo |
| Subconjunto de Markdown | — | `##`–`####`, parágrafo, listas `-`/`1.` (1 nível de aninhamento), tabela GFM, código cercado, `>` e `> [!NOTE\|TIP\|WARNING]`, `---`, `![alt](src)`, `` `código` ``, `**forte**`, `*ênfase*`, `[texto](url)`. HTML do autor sai como texto. URL: `http(s):`, `mailto:`, `#`, relativa; outra → erro. `.md` relativo → `.html` | novo; documentado em `contribuir.md` |
| Saída `_site/` | `docs/manual/index.html` | `index.html` (escolha de idioma), `{pt-BR,en}/<caminho>.html`, `{pt-BR,en}/busca-indice.js` (`window.BUSCA_INDICE=[{t,u,s,x}]`), `tema/`, `midia/`, `version.txt` (SHA) | links antigos ao manual: README aponta para o site |
| `catalogo.json` | — | Objeto plano, chaves ordenadas; chave faltando ou sobrando → erro nomeando o item | novo |
| Segredos do environment `producao` | — | `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_KEY`, `DEPLOY_KNOWN_HOSTS` | novo |

## 4. Dados
Sem banco. Fontes: arquivos do repositório e histórico git de `.claude-plugin/marketplace.json` (26 commits, clone local completo). Volume estimado: ~40 páginas por idioma, ~200 KB de texto; índice de busca ~100–200 KB por idioma, carregado só no primeiro foco da busca.

Mídia em `docs/site/midia/`: vídeo `.mp4` (720p, `+faststart`, sem metadados) e pôster; foto do about sem EXIF. O `--check` reprova JPEG com segmento `Exif`, PNG com `eXIf`/`tEXt` e vídeo acima do teto (ver D-5).

## 5. Integrações externas
- **git** (local, subprocess em lista, sem variáveis `GIT_*` herdadas; data do commit convertida para UTC): changelog (ADR 0005). Sem git ou clone raso → changelog só com versões atuais e aviso; não reprova o `--check`. `publicar.yml` usa `fetch-depth: 0` e falha se o clone for raso.
- **GitHub Actions**: `ci.yml` (sem segredos) e `publicar.yml` (environment `producao`).
- **VM Oracle (SSH/rsync) e Caddy**: aplicados pelo humano (RN-10). Sem retry automático: falha do rsync falha o job; repetir é idempotente (`--delete-after --delay-updates`).
- Nenhum recurso externo no site: fontes locais, sem CDN, sem analytics (remove o Google Fonts atual de `docs/manual/index.html:8-10`).

## 6. Segurança
Modelo de ameaças do especialista `seguranca` (STRIDE, 14 itens). Mitigações adotadas:

**Gerador (XSS, achados 8, 9)**
- Escape por padrão em texto e atributo (`html.escape(..., quote=True)`), inclusive frontmatter de skills, traduções e assunto de commit.
- Esquemas de URL fora da lista → erro.
- Índice de busca com `json.dumps` e escape de `<`, U+2028 e U+2029; a busca renderiza com `textContent`.
- Só extensões em lista branca são copiadas para a saída; o gerador nunca cria symlink.
- HTML gerado sem `<script>` com corpo, sem `style=` e sem `on*=` (teste). O anti-flash de tema fica em `tema-inicial.js`.

**CSP e cabeçalhos no Caddy (achados 9, 10, 11)**
- `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; media-src 'self'; connect-src 'none'; manifest-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'; upgrade-insecure-requests`.
- HSTS 1 ano, sem `includeSubDomains`/`preload` até o mantenedor confirmar os subdomínios.
- `nosniff`, `Referrer-Policy strict-origin-when-cross-origin`, `Permissions-Policy` restritiva, COOP e CORP `same-origin` (CORP corta o hotlink do vídeo), `-Server`, `file_server` sem `browse`, `Cache-Control: no-cache` (guarda, mas confere pelo ETag) em tudo, menos `midia/` (1 dia): os arquivos do tema não têm hash no nome, e cache longo misturaria página nova com CSS antigo.

**Deploy (achados 1, 2, 3, 4, 7, 13, 14)**
- Usuário `site-deploy`: shell `/bin/sh` (o comando forçado roda pelo shell), sem `sudo`, `docker` ou `adm`, sem grupo da outra aplicação.
- Chave ed25519 dedicada: `restrict,command="/usr/bin/rrsync -wo -munge /srv/dev-flow-site"` (o `-munge` inutiliza links simbólicos), num `authorized_keys` do root fora da pasta.
- `Match User site-deploy` com `PermitTTY no`, `AllowTcpForwarding no`, `X11Forwarding no`, `AuthenticationMethods publickey`.
- `rsync --no-links`. `PasswordAuthentication no` e `PermitRootLogin no` na VM.
- `known_hosts` vem de segredo (nunca `ssh-keyscan`), com `StrictHostKeyChecking=yes` e `LogLevel=ERROR`, gravado com `umask 077` em `$RUNNER_TEMP` e apagado em `if: always()`.
- `::add-mask::` em host, usuário e destino; sem `set -x`. `version.txt` com o SHA publicado.
- `from=` na chave fica de fora: as faixas de IP dos runners do GitHub são largas demais.

**CI (achados 4, 5, 6)**
- Só `pull_request` (nunca `pull_request_target`); `permissions: contents: read`; `persist-credentials: false`.
- `publicar.yml`: `on: push: [main]` + `workflow_dispatch`, `if: github.ref == 'refs/heads/main'`, `concurrency: publicar` sem cancelar; gera a partir do checkout de `main`, sem artefato de PR; um job testa e gera sem segredo, e outro, com o environment, só baixa o artefato e envia.
- Toda action fixada por SHA de 40 caracteres com comentário da versão (teste). `@anthropic-ai/claude-code@<versão exata>` só no `ci.yml`; `publicar.yml` não instala nada de npm.

**Privacidade (achado 12)**
- About mínimo: nome de exibição, trajetória e links públicos; sem telefone, endereço, e-mail pessoal ou documento.
- Changelog sem e-mail de autor (teste).
- Fontes locais: o IP do visitante não vai ao Google.

**Configuração do repositório (humano, documentada em `docs/site/servidor/LEIAME.md`)**
- Environment `producao` restrito a `main`.
- Proteção de `main` com `ci.yml` obrigatório.
- Aprovação para workflows de colaboradores externos.
- CODEOWNERS em `.github/workflows/`.

## 7. Observabilidade
- **Gerador:** stderr lista cada erro com arquivo e motivo; aviso de changelog degradado.
- **`publicar.yml`:** no fim, `curl -sI https://<domínio>/version.txt` confere status 200, o SHA e a presença dos cabeçalhos; falha o job se não bater.
- **Vídeo:** alerta de egress e orçamento na OCI, a cargo do mantenedor.
- **VM:** journald com as autenticações SSH.

## 8. Estratégia de testes
| Critério de aceite | Teste unitário | Teste de contrato/integração | Validação no ambiente |
| --- | --- | --- | --- |
| CA-1 | — | `test_gerar_site`: gera em pasta temporária com `python -I`; confere páginas dos dois idiomas, `tema/`, `busca-indice.js`; código 0 | `python -I scripts/gerar_site.py` |
| CA-2 | — | `--check` sai 0 e não grava; `_site/` coberto pelo `.gitignore` (`git check-ignore`) | `git status` limpo após gerar |
| CA-3 | — | Fixture de conteúdo com página só em pt-BR → código 1 nomeando `en/...` | — |
| CA-4 | — | Marketplace de fixture com plugin sem chave em `catalogo.json` → código 1 nomeando o plugin; chave sobrando também | — |
| CA-5 | `markdown_site`: link `.md` → `.html` | Link interno quebrado → código 1 com origem e destino | — |
| CA-6 | — | Para cada plugin do marketplace real: presente nos dois catálogos com a versão; cada skill e agente com descrição (substitui `test_marketplace.py:81-86`) | — |
| CA-7 | — | Toda propriedade de primeiro nível do schema na referência do perfil, nos dois idiomas | — |
| CA-8 | — | Sem vídeo → home sem `<video>`; com vídeo de fixture → `preload="none"` e `poster` | — |
| CA-9 | — | Tabela de correspondência das 18 seções do manual (`docs/manual/index.html:305-661`) com as páginas, registrada em `03-plano.md` e conferida por teste (títulos presentes nos dois idiomas) | — |
| CA-10 | — | Toda página `tipo: principio` tem os 4 H2 do idioma e ao menos um link para arquivo do repositório que existe | — |
| CA-11 | — | Regex de versão (`\b\d+\.\d+(\.\d+)?\b` junto de nome de linguagem/framework) ausente em `principios/`; lista de exceções vazia | — |
| CA-12 | — | `about.html` nos dois idiomas e no menu | — |
| CA-13 | Parse de versões entre commits | Repositório git temporário com 3 commits de marketplace → changelog com versões, datas e assuntos; sem e-mail; clone raso → modo degradado | — |
| CA-14 | Normalização sem acento (casos fixos iguais em Python e JS) | — | Playwright em `file://` sem rede: buscar "guard" → resultados, clique abre a página |
| CA-15 | — | Link do outro idioma aponta para o mesmo caminho | Playwright por HTTP (`python -m http.server`) e no Chromium em `file://`: tema escuro persiste ao trocar idioma |
| CA-16 | — | Tamanho da home + CSS + JS + fontes da home < 300 KB (teste soma os bytes referenciados) | Playwright + axe-core nos dois temas, 360 px e 1440 px, sem violação séria/crítica |
| CA-17 | — | `test_workflows`: `ci.yml` com `pull_request`, sem `pull_request_target`, `permissions: contents: read`, passo do `gerar_site.py --check`; todo `uses:` com SHA de 40 caracteres | PR de teste com página sem `en` → falha no passo do site |
| CA-18 | — | `test_workflows`: `publicar.yml` só em `main`/`workflow_dispatch` com `if` de ref, environment `producao`, `--delete-after`, `--no-links`, `StrictHostKeyChecking=yes`, sem `ssh-keyscan`, sem `set -x` | Push em `main` → site atualizado; arquivo removido some; log sem host/caminho |
| CA-19 | — | — | Mantenedor segue `LEIAME.md`: `curl -sI` confere HTTPS e cabeçalhos; `ssh` interativo, `-L` e rsync fora da pasta recusados |
| CA-20 | — | Arquivos removidos não existem; README e CLAUDE.md sem `docs/manual`; suíte inteira passa | `python -m unittest discover -s tests` |
| CA-21 | `tests/test_pix.py`: CRC contra o exemplo do Banco Central, campos, par código/imagem, bloco nas duas páginas | Leitura do QR Code na tela, temas claro e escuro | `python -m unittest tests.test_pix` |

**Testes de segurança adicionais (`test_gerar_site`)**
- Fixture com `<script>`, `<img onerror>`, `[x](JaVaScRiPt:...)` e `" onmouseover=` no frontmatter, e `</script>` num assunto de commit: a saída não tem nada executável.
- A saída não tem `style=`, `on\w+=` nem host externo.
- JPEG com EXIF reprova o `--check`.

## 9. Riscos e decisões
| # | Risco / decisão | Opções | Escolha e motivo |
| --- | --- | --- | --- |
| R-1 | Conversão de Markdown | Subconjunto próprio; CommonMark completo à mão; conteúdo em HTML | Subconjunto próprio com escape total ([ADR 0001](../../adr/0001-markdown-subconjunto-proprio.md)): RN-5 e segurança por construção |
| R-2 | Layout bilíngue | Árvores paralelas + JSON; sufixo `.en.md`; tradução no frontmatter das skills | Árvores paralelas ([ADR 0002](../../adr/0002-conteudo-bilingue-arvores-paralelas.md)); slug compartilhado (URL em inglês com slug pt-BR) |
| R-3 | URLs e `file://` | `.html` explícito relativo; URLs bonitas; absolutos | `.html` relativo ([ADR 0003](../../adr/0003-saida-html-relativa-sem-script-inline.md)) |
| R-4 | Busca | Varredura linear; índice invertido; biblioteca | Varredura linear com índice `.js` sob demanda ([ADR 0004](../../adr/0004-busca-no-cliente.md)) |
| R-5 | Changelog | git log + git show; parse de `-p`; CHANGELOG à mão | git log + git show ([ADR 0005](../../adr/0005-changelog-do-git.md)); só mudança de `version` entra (bump é a regra de publicação do CLAUDE.md) |
| R-6 | Organização do código | 2 módulos; pacote; arquivo único | 2 módulos ([ADR 0006](../../adr/0006-gerador-dois-modulos.md)) |
| R-7 | Publicação | rsync + rrsync; releases + symlink; scp com shell | rsync + rrsync ([ADR 0007](../../adr/0007-publicar-rsync-rrsync-caddy.md)) |
| R-8 | Tokens: o manual usa `data-theme`; o plugin `design` usa `data-tema` | Manter o do manual; usar os tokens do design | Tokens e `data-tema` do plugin `design`, com a paleta teal/âmbar atual como direção inicial do designer: uma convenção só |
| R-9 | Categorias do catálogo: `category` do marketplace (`development`/`design`/`productivity`) não separa linguagem, banco e infra | Novo campo no marketplace; arquivo do site | `docs/site/grupos.json`; plugin sem grupo → erro. Não muda manifesto consumido pelos hosts |
| R-10 | Descrições do catálogo: o manual tinha textos curados diferentes do marketplace | Manter textos curados; usar `description` do marketplace | `description` do marketplace (RN-1); o texto curado do manual que valer a pena vai para o `description` |
| R-11 | Montador de instalação (`docs/manual/index.html:346`, JS 767-807) não citado na funcional | Reimplementar; deixar de fora | Reimplementar em `site.js` lendo os dados do catálogo gerado: CA-9 exige toda seção do manual |
| R-12 | Tema em `file://` no Firefox: cada arquivo pode ser uma origem para `localStorage` | Aceitar; parâmetro na URL | Aceitar; CA-15 medido por HTTP e no Chromium em `file://` |
| R-13 | rrsync `-wo` depende do rsync ≥ 3.2.x na VM; o que ocupa 80/443 (D-4) | — | Decidido (D-4): 80/443 são de um Caddy em contêiner, então vale a variante b da ADR 0007 — bloco próprio nesse Caddy e a pasta montada só para leitura. `LEIAME.md` confere `rsync --version` antes e descreve as variantes a e c |
| R-14 | Mudança de plugin sem bump não aparece no changelog | Complementar com `git log -- plugins/<n>` | Não complementar: a regra do repositório é subir versão ao publicar |
| D-5 | Vídeo no git cresce o repositório a cada troca | Versionar `.mp4` com teto; manter fora do git e enviar à VM à parte (rsync exclui `midia/video/`) | Versionar em `docs/site/midia/` com teto de 15 MB checado pelo `--check` (aprovação sem escolha explícita; site autocontido e igual em `file://`). Trocar depois é barato: mover para fora e excluir `midia/video/` do rsync |
| D-6 | Referência do perfil em inglês | Traduzir as 17 propriedades em `catalogo.json`; mostrar a descrição em pt-BR | Traduzir (RN-2: toda página nos dois idiomas) |

## 10. Implantação e rollback
Ordem:
1. Parser e gerador com testes.
2. Conteúdo migrado e traduzido.
3. Tema, busca e changelog.
4. `ci.yml` e pinning do `conhecimento.yml`.
5. Remoção do legado, README e CLAUDE.md.
6. `docs/site/servidor/` e `publicar.yml`.
7. O mantenedor aplica a VM, cria o environment e os segredos, aponta o DNS e dispara o `workflow_dispatch`.

Sem feature flag: o site só vai ao ar quando o environment existir.

Rollback:
- **Site:** `workflow_dispatch` num commit anterior de `main`, ou revert do merge.
- **Servidor:** remover a chave do `authorized_keys` e o bloco do Caddy.
- **Manual removido:** volta pelo revert.

Versão: nenhum `plugin.json` muda (o site está fora de `plugins/`), então não há bump; o marketplace fica igual.

## 11. CI/CD
- **`ci.yml` (novo)** roda em `pull_request` e em `push` para `main`. Passos:
  - Python 3.12;
  - `unittest`;
  - `atualizar_conhecimento.py --verificar --max-dias 0`;
  - `sincronizar_hosts.py --check`;
  - `gerar_site.py --check` com `fetch-depth: 0`, para o changelog real;
  - Node 22 e `claude plugin validate . --strict` em cada plugin.
- **`publicar.yml` (novo):** environment `producao` com aprovação opcional (o mantenedor decide nas configurações do GitHub).
- **`azure-pipelines.yml`:** ganha o passo `gerar_site.py --check`. O Azure continua sendo o `ci.provedor` do perfil, que passa a listar também os workflows do GitHub em `ci.arquivos`.

> Aprovação: o plano só começa com esta especificação aprovada (registrada no topo).
