---
titulo: Como contribuir com o site
descricao: Como adicionar uma página, traduzir, incluir mídia e conferir o site antes do pull request.
secao: Sobre
ordem: 101
tipo: pagina
---
O site é gerado por `scripts/gerar_site.py` a partir de arquivos de conteúdo e dos manifestos dos plugins. Nada em `_site/` é editado à mão: a pasta nem é versionada.

## Adicionar uma página

1. Crie o arquivo em `docs/site/conteudo/pt-BR/<caminho>.md` **e** em `docs/site/conteudo/en/<caminho>.md`, com o mesmo caminho. Página em um idioma só é erro.
2. Comece com o frontmatter:

```
---
titulo: Título da página
descricao: Uma frase que resume a página (vai no <meta name="description">).
secao: Guias
ordem: 10
tipo: guia
---
```

- `secao` agrupa a página no menu; `ordem` (inteiro) ordena dentro da seção e define a ordem das seções.
- `tipo` é `pagina`, `guia` ou `principio`. Princípio exige as seções `## O que é`, `## Por que no dev-flow`, `## Quando não aplicar` e `## Onde o fluxo garante` (em inglês: `What it is`, `Why dev-flow does it`, `When not to apply`, `Where the flow enforces it`) e ao menos um link para um arquivo que exista no repositório.
- O título da página vem do frontmatter; não use `# ` no corpo. Para um título grande diferente do nome no menu, acrescente `chamada:` (a página inicial usa).

## O Markdown aceito

Um subconjunto, com escape total (HTML escrito no texto aparece como texto):

- títulos `##` a `####`, parágrafos, listas com `-` ou `1.` (um nível de aninhamento, dois espaços), tabelas, código entre três crases, citação `>` e avisos `> [!NOTE]`, `> [!TIP]`, `> [!WARNING]`;
- na linha: código entre crases, **negrito**, *itálico*, links e imagens.

Link para outra página aponta para o `.md` (`[Simplicidade](principios/simplicidade.md)`): o gerador troca por `.html` e confere se a página e a seção (`#ancora`) existem. Imagem só com caminho relativo.

Versão de linguagem ou framework não vai no texto dos guias: aponte para o `atual.md` da stack.

## Catálogo e traduções

Um parágrafo só com `{{montador}}` vira o montador de instalação, com as opções tiradas do catálogo.

Catálogo, referência do perfil e histórico de versões são gerados. Plugin, skill ou agente novo exige:

- a descrição em inglês em `docs/site/conteudo/en/catalogo.json` (chave `<plugin>`, `<plugin>/skill/<nome>` ou `<plugin>/agente/<nome>`);
- o grupo do plugin em `docs/site/grupos.json`.

Campo novo de primeiro nível no schema do perfil pede a chave `perfil/<campo>`. Faltando ou sobrando, o `--check` falha e diz qual item.

## Mídia

Vídeo, legenda e imagens ficam em `docs/site/midia/`, com teto de 15 MB por arquivo. **Limpe os metadados antes do `git add`** — o repositório é público e o que entra no histórico não sai:

```
exiftool -all= foto.jpg
ffmpeg -i entrada.mp4 -map_metadata -1 -c copy saida.mp4
```

Formatos aceitos: `.jpg`, `.png`, `.mp4` e `.vtt`; os demais não são copiados. Na página, o caminho é relativo ao site gerado: `![descrição da imagem](../midia/foto.jpg)`, com um `../` a mais por subpasta.

O gerador recusa JPEG com EXIF, XMP, IPTC ou comentário, PNG com chunks de texto e vídeo com autor, localização ou XMP.

## Conferir antes do pull request

```
python -I scripts/gerar_site.py --check
python -m unittest discover -s tests
python -I scripts/gerar_site.py
```

O primeiro verifica tudo sem gravar; o último grava em `_site/`, que abre direto no navegador (`_site/index.html`). O CI roda o `--check` em todo pull request.
