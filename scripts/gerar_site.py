#!/usr/bin/env python3
"""Gera o site de documentação do dev-flow (estático, pt-BR e inglês) em _site/.

Fontes (ADR 0002, 0006):
  docs/site/conteudo/{pt-BR,en}/<caminho>.md   páginas com frontmatter (mesmo caminho nos dois idiomas)
  docs/site/tema/pagina.html                    modelo único (string.Template)
  docs/site/tema/*                              CSS, JS e fontes copiados para _site/tema/
  docs/site/midia/*                             vídeo, legenda e imagens copiados para _site/midia/

Frontmatter de página (entre linhas '---', uma 'chave: valor' por linha):
  titulo, descricao, secao, ordem (inteiro), tipo (pagina | guia | principio)
  tipo principio exige os H2 de PRINCIPIO_H2 no idioma e um link para arquivo do repositório (REPO_URL).

Saída (ADR 0003): _site/index.html (escolha de idioma), _site/<idioma>/<caminho>.html, links relativos,
nenhum script inline, nenhum style= nem on*=. O site não é versionado (.gitignore).

Uso:
  python -I scripts/gerar_site.py                 # grava em _site/
  python -I scripts/gerar_site.py --saida DIR     # grava em DIR
  python -I scripts/gerar_site.py --check         # gera em memória e só verifica; não grava

Códigos de saída: 0 ok; 1 erro de verificação (lista no stderr, com arquivo e motivo); 2 uso inválido.
"""
from __future__ import annotations

import argparse
import html
import os
import posixpath
import re
import shutil
import sys
import urllib.parse
from dataclasses import dataclass, field
from string import Template

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from markdown_site import converter  # noqa: E402

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IDIOMAS = ("pt-BR", "en")
REPO_URL = "https://github.com/gabrielnunes96/dev-flow/blob/main/"  # arquivo; pasta usa tree/main/
MARCADOR = ".gerado-por-gerar_site"  # gravar só apaga pasta de saída com este arquivo
TIPOS = {"pagina", "guia", "principio"}
CAMPOS = ("titulo", "descricao", "secao", "ordem", "tipo")
PRINCIPIO_H2 = {
    "pt-BR": ("O que é", "Por que no dev-flow", "Quando não aplicar", "Onde o fluxo garante"),
    "en": ("What it is", "Why dev-flow does it", "When not to apply", "Where the flow enforces it"),
}
TEXTOS = {
    "pt-BR": {"outro": "English", "nome": "Manual do dev-flow", "menu": "Navegação", "pular": "Pular para o conteúdo"},
    "en": {"outro": "Português", "nome": "dev-flow manual", "menu": "Navigation", "pular": "Skip to content"},
}
EXT_TEMA = {".css", ".js", ".woff2", ".svg", ".png", ".ico"}
EXT_MIDIA = {".mp4", ".vtt", ".jpg", ".jpeg", ".png", ".webp", ".svg"}

_FRONTMATTER = re.compile(r"\A---[ \t]*\r?\n(?:(.*?)\r?\n)?---[ \t]*(?:\r?\n|\Z)", re.S)
_INSEGURO = [
    (re.compile(r"<script\b[^>]*>(?!\s*</script>)", re.I), "script inline"),
    (re.compile(r"<[^>]*\sstyle\s*=", re.I), "atributo style="),
    (re.compile(r"<[^>]*\son[a-z]+\s*=", re.I), "atributo on*="),
    (re.compile(r"<style\b", re.I), "bloco <style>"),
    (re.compile(r"<[^>]*\ssrc\s*=\s*\"(?:https?:)?//", re.I), "recurso externo em src"),
    (re.compile(r"<link\b[^>]*href\s*=\s*\"(?:https?:)?//", re.I), "folha de estilo externa"),
]


@dataclass
class Pagina:
    idioma: str
    caminho: str  # relativo, sem extensão, com '/' (ex.: guias/ciclo-da-tarefa)
    arquivo: str  # caminho da fonte relativo à raiz (para mensagens)
    campos: dict
    corpo: str
    html: str = ""
    ids: set = field(default_factory=set)
    links: list = field(default_factory=list)

    @property
    def saida(self) -> str:
        return f"{self.idioma}/{self.caminho}.html"


def ler_frontmatter(texto: str):
    """(campos, corpo) ou (None, texto) se não houver frontmatter; ValueError com chave repetida."""
    m = _FRONTMATTER.match(texto)
    if not m:
        return None, texto
    campos = {}
    for linha in (m.group(1) or "").splitlines():
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        chave, sep, valor = linha.partition(":")
        if not sep:
            continue
        valor = valor.strip()
        if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
            valor = valor[1:-1]
        if chave.strip() in campos:
            raise ValueError(f"chave repetida no frontmatter: {chave.strip()}")
        campos[chave.strip()] = valor
    return campos, texto[m.end():]


def _rel(de_saida: str, para_saida: str) -> str:
    """Link relativo do arquivo de_saida para para_saida (ambos relativos à raiz do site)."""
    return posixpath.relpath(para_saida, posixpath.dirname(de_saida) or ".")


class Gerador:
    def __init__(self, raiz: str):
        self.raiz = raiz
        self.conteudo = os.path.join(raiz, "docs", "site", "conteudo")
        self.tema = os.path.join(raiz, "docs", "site", "tema")
        self.midia = os.path.join(raiz, "docs", "site", "midia")
        self.erros: list[str] = []
        self.paginas: dict[str, dict[str, Pagina]] = {i: {} for i in IDIOMAS}
        self.arquivos: dict[str, bytes] = {}  # caminho de saída → conteúdo

    def erro(self, arquivo: str, motivo: str):
        self.erros.append(f"{arquivo}: {motivo}")

    # ---------- leitura ----------
    def carregar(self):
        for idioma in IDIOMAS:
            base = os.path.join(self.conteudo, idioma)
            for pasta, subpastas, nomes in os.walk(base):
                subpastas.sort()
                for nome in sorted(nomes):
                    if not nome.endswith(".md"):
                        continue
                    caminho_abs = os.path.join(pasta, nome)
                    rel = os.path.relpath(caminho_abs, base).replace(os.sep, "/")[:-3]
                    arquivo = os.path.relpath(caminho_abs, self.raiz).replace(os.sep, "/")
                    if os.path.islink(caminho_abs):
                        self.erro(arquivo, "link simbólico não é lido como conteúdo")
                        continue
                    with open(caminho_abs, encoding="utf-8-sig") as f:
                        try:
                            campos, corpo = ler_frontmatter(f.read())
                        except ValueError as e:
                            self.erro(arquivo, str(e))
                            continue
                    if campos is None:
                        self.erro(arquivo, "sem frontmatter")
                        continue
                    if not self._campos_validos(arquivo, campos):
                        continue
                    self.paginas[idioma][rel] = Pagina(idioma, rel, arquivo, campos, corpo)
        self._paridade()

    def _campos_validos(self, arquivo, campos) -> bool:
        ok = True
        for chave in CAMPOS:
            if not campos.get(chave):
                self.erro(arquivo, f"frontmatter sem '{chave}'")
                ok = False
        if campos.get("ordem") and not re.fullmatch(r"-?\d+", campos["ordem"]):
            self.erro(arquivo, "'ordem' deve ser inteiro")
            ok = False
        if campos.get("tipo") and campos["tipo"] not in TIPOS:
            self.erro(arquivo, f"'tipo' deve ser um de {sorted(TIPOS)}")
            ok = False
        return ok

    def _paridade(self):
        pt, en = set(self.paginas["pt-BR"]), set(self.paginas["en"])
        for falta in sorted(pt - en):
            self.erro(f"docs/site/conteudo/en/{falta}.md", f"falta a versão em inglês de pt-BR/{falta}.md")
        for falta in sorted(en - pt):
            self.erro(f"docs/site/conteudo/pt-BR/{falta}.md", f"falta a versão em pt-BR de en/{falta}.md")
        for idioma in IDIOMAS:
            if "index" not in self.paginas[idioma]:
                self.erro(f"docs/site/conteudo/{idioma}/index.md", "página inicial ausente")

    # ---------- conversão ----------
    def converter_paginas(self):
        for idioma in IDIOMAS:
            for p in self.paginas[idioma].values():
                doc = converter(p.corpo, idioma)
                for e in doc.erros:
                    self.erro(p.arquivo, e)
                p.html = doc.html
                p.ids = {t[2] for t in doc.titulos}
                p.links = doc.links
                if p.campos["tipo"] == "principio":
                    self._principio(p, doc)

    def _principio(self, p: Pagina, doc):
        h2 = {t[1] for t in doc.titulos if t[0] == 2}
        for exigido in PRINCIPIO_H2[p.idioma]:
            if exigido not in h2:
                self.erro(p.arquivo, f"princípio sem a seção '## {exigido}'")
        base = re.escape(REPO_URL.rsplit("/blob/", 1)[0])
        caminhos = re.findall(r'href="' + base + r'/(?:blob|tree)/main/([^"#?]+)', doc.html)
        if not caminhos:
            self.erro(p.arquivo, f"princípio sem link para arquivo do repositório ({REPO_URL}...)")
        raiz_real = os.path.realpath(self.raiz)
        for c in caminhos:
            rel = urllib.parse.unquote(html.unescape(c))
            alvo = os.path.realpath(os.path.join(self.raiz, rel))
            if os.path.commonpath([raiz_real, alvo]) != raiz_real or not os.path.exists(alvo):
                self.erro(p.arquivo, f"link para arquivo inexistente no repositório: {rel}")

    # ---------- montagem ----------
    def _menu(self, atual: Pagina) -> str:
        secoes: dict[str, list[Pagina]] = {}
        for p in self.paginas[atual.idioma].values():
            secoes.setdefault(p.campos["secao"], []).append(p)
        ordem = sorted(secoes.items(), key=lambda s: (min(int(x.campos["ordem"]) for x in s[1]), s[0]))
        partes = []
        for secao, paginas in ordem:
            itens = []
            for p in sorted(paginas, key=lambda x: (int(x.campos["ordem"]), x.caminho)):
                atributo = ' aria-current="page"' if p is atual else ""
                href = html.escape(_rel(atual.saida, p.saida))
                itens.append(f'<li><a href="{href}"{atributo}>{html.escape(p.campos["titulo"])}</a></li>')
            partes.append(f'<li><span class="menu-secao">{html.escape(secao)}</span><ul>{"".join(itens)}</ul></li>')
        return f'<ul class="menu">{"".join(partes)}</ul>'

    def montar(self):
        with open(os.path.join(self.tema, "pagina.html"), encoding="utf-8-sig") as f:
            modelo = Template(f.read())
        for idioma in IDIOMAS:
            outro = IDIOMAS[1 - IDIOMAS.index(idioma)]
            for p in self.paginas[idioma].values():
                par = self.paginas[outro].get(p.caminho)
                raiz_rel = _rel(p.saida, "x")[:-1]  # "../" * profundidade
                valores = {
                    "idioma": idioma,
                    "titulo": html.escape(p.campos["titulo"]),
                    "descricao": html.escape(p.campos["descricao"]),
                    "nome_site": html.escape(TEXTOS[idioma]["nome"]),
                    "raiz": raiz_rel,
                    "inicio": html.escape(_rel(p.saida, f"{idioma}/index.html")),
                    "menu": self._menu(p),
                    "rotulo_menu": TEXTOS[idioma]["menu"],
                    "pular": TEXTOS[idioma]["pular"],
                    "conteudo": p.html,
                    "outro_idioma": outro,
                    "outro_href": html.escape(_rel(p.saida, par.saida)) if par else "",
                    "outro_rotulo": TEXTOS[idioma]["outro"],
                }
                try:
                    self.arquivos[p.saida] = modelo.substitute(valores).encode("utf-8")
                except (KeyError, ValueError) as e:
                    self.erro("docs/site/tema/pagina.html", f"marcador inválido no modelo: {e}")
                    return
        self.arquivos["index.html"] = self._index_raiz().encode("utf-8")
        self._copiar(self.tema, "tema", EXT_TEMA)
        self._copiar(self.midia, "midia", EXT_MIDIA)

    def _index_raiz(self) -> str:
        links = "".join(
            f'<li><a href="{i}/index.html" hreflang="{i}" lang="{i}">{html.escape(TEXTOS[i]["nome"])}</a></li>'
            for i in IDIOMAS)
        return ('<!doctype html>\n<html lang="pt-BR">\n<head>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                '<title>dev-flow</title>\n<link rel="stylesheet" href="tema/estilo.css">\n'
                '<script src="tema/idioma.js"></script>\n</head>\n'
                f'<body class="escolha-idioma">\n<main>\n<h1>dev-flow</h1>\n<ul>{links}</ul>\n</main>\n</body>\n</html>\n')

    def _copiar(self, origem: str, destino: str, extensoes: set):
        if not os.path.isdir(origem):
            return
        for pasta, subpastas, nomes in os.walk(origem):
            subpastas.sort()
            for nome in sorted(nomes):
                caminho = os.path.join(pasta, nome)
                rel = os.path.relpath(caminho, origem).replace(os.sep, "/")
                if os.path.islink(caminho):
                    self.erro(os.path.relpath(caminho, self.raiz), "link simbólico não é copiado para o site")
                    continue
                if os.path.splitext(nome)[1].lower() not in extensoes:
                    continue
                with open(caminho, "rb") as f:
                    self.arquivos[f"{destino}/{rel}"] = f.read()

    # ---------- verificação ----------
    def verificar(self):
        for idioma in IDIOMAS:
            for p in self.paginas[idioma].values():
                for href in p.links:
                    self._link(p, href)
        for saida, dados in sorted(self.arquivos.items()):
            if not saida.endswith(".html"):
                continue
            texto = dados.decode("utf-8")
            pagina = self._pagina_por_saida(saida)
            moldura = texto.replace(pagina.html, "") if pagina else texto  # conteúdo já conferido por _link
            for regex, motivo in _INSEGURO:
                if regex.search(texto):
                    self.erro(f"_site/{saida}", f"HTML gerado com {motivo}")
            for alvo in re.findall(r'(?:src|href)="([^"#?]+)', moldura):
                if "//" in alvo or alvo.startswith(("mailto:", "http:", "https:")):
                    continue
                destino = posixpath.normpath(posixpath.join(posixpath.dirname(saida), alvo))
                if destino not in self.arquivos:
                    self.erro(f"_site/{saida}", f"referência a arquivo que o site não tem: {alvo}")

    def _link(self, p: Pagina, href: str):
        alvo = re.split(r"[?#]", href, maxsplit=1)[0]
        frag = href.partition("#")[2]
        destino = p.saida if not alvo else posixpath.normpath(posixpath.join(posixpath.dirname(p.saida), alvo))
        if destino not in self.arquivos:
            self.erro(p.arquivo, f"link quebrado: {href} (destino {destino} não existe)")
            return
        if frag and destino.endswith(".html"):
            pagina = self._pagina_por_saida(destino)
            if pagina and frag not in pagina.ids:
                self.erro(p.arquivo, f"link para seção inexistente: {href}")

    def _pagina_por_saida(self, saida: str):
        idioma, _, resto = saida.partition("/")
        return self.paginas.get(idioma, {}).get(resto[:-5]) if resto.endswith(".html") else None

    # ---------- execução ----------
    def gerar(self) -> dict[str, bytes]:
        self.carregar()
        self.converter_paginas()
        modelo = os.path.join(self.tema, "pagina.html")
        if not os.path.isfile(modelo) or os.path.islink(modelo):
            self.erro("docs/site/tema/pagina.html", "modelo da página ausente (ou link simbólico)")
            return {}
        self.montar()
        self.verificar()
        return self.arquivos


def gravar(arquivos: dict[str, bytes], saida: str, raiz: str):
    """Grava o site em saida. Só apaga pasta vazia ou gerada antes por este script (arquivo MARCADOR)."""
    saida = os.path.abspath(saida)
    raiz = os.path.abspath(raiz)
    if saida == raiz or raiz.startswith(saida + os.sep):
        raise SystemExit(f"recuso gravar em {saida}: é a raiz do repositório ou a contém")
    if os.path.islink(saida) or (os.path.exists(saida) and not os.path.isdir(saida)):
        raise SystemExit(f"recuso gravar em {saida}: não é uma pasta comum")
    if os.path.isdir(saida) and os.listdir(saida):
        if not os.path.isfile(os.path.join(saida, MARCADOR)):
            raise SystemExit(f"recuso apagar {saida}: não está vazia e não foi gerada por este script")
        shutil.rmtree(saida)
    os.makedirs(saida, exist_ok=True)
    with open(os.path.join(saida, MARCADOR), "w", encoding="utf-8") as f:
        f.write("Pasta gerada por scripts/gerar_site.py; é apagada e recriada a cada geração.\n")
    for caminho, dados in arquivos.items():
        destino = os.path.join(saida, *caminho.split("/"))
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with open(destino, "wb") as f:
            f.write(dados)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Gera o site de documentação do dev-flow.")
    p.add_argument("--saida", default=None, help="pasta de saída (padrão: _site na raiz)")
    p.add_argument("--check", action="store_true", help="gera em memória e só verifica; não grava")
    p.add_argument("--raiz", default=RAIZ, help=argparse.SUPPRESS)  # testes usam uma árvore temporária
    args = p.parse_args(argv)
    g = Gerador(os.path.abspath(args.raiz))
    arquivos = g.gerar()
    if g.erros:
        print(f"site com {len(g.erros)} erro(s):", file=sys.stderr)
        for e in g.erros:
            print(f"  {e}", file=sys.stderr)
        return 1
    paginas = sum(len(v) for v in g.paginas.values())
    if args.check:
        print(f"ok: {paginas} página(s), {len(arquivos)} arquivo(s) no site")
        return 0
    saida = args.saida or os.path.join(g.raiz, "_site")
    gravar(arquivos, saida, g.raiz)
    print(f"site gerado em {os.path.abspath(saida)}: {paginas} página(s), {len(arquivos)} arquivo(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
