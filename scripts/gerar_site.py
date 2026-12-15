#!/usr/bin/env python3
"""Gera o site de documentação do dev-flow (estático, pt-BR e inglês) em _site/.

Fontes (ADR 0002, 0006):
  docs/site/conteudo/{pt-BR,en}/<caminho>.md   páginas com frontmatter (mesmo caminho nos dois idiomas)
  docs/site/tema/pagina.html                    modelo único (string.Template)
  docs/site/tema/*                              CSS, JS e fontes copiados para _site/tema/
  docs/site/midia/*                             vídeo, legenda e imagens copiados para _site/midia/
  .claude-plugin/marketplace.json + plugins/*   catálogo gerado (<idioma>/catalogo.html), grupos em docs/site/grupos.json
  plugins/fluxo/schema/projeto.schema.json      referência do perfil gerada (<idioma>/perfil.html)
  git log/show de .claude-plugin/marketplace.json  changelog por plugin (<idioma>/changelog.html, ADR 0005);
                                                sem git ou com clone raso: só as versões atuais, com aviso (não reprova)
  docs/site/conteudo/en/catalogo.json           descrições em inglês do catálogo e do perfil (falta ou sobra = erro)

Frontmatter de página (entre linhas '---', uma 'chave: valor' por linha):
  titulo, descricao, secao, ordem (inteiro), tipo (pagina | guia | principio)
  chamada (opcional): título grande e da aba, quando deve ser outro; o menu e a busca seguem com o titulo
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
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime, timezone
from string import Template

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from markdown_site import converter, texto_puro  # noqa: E402

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IDIOMAS = ("pt-BR", "en")
REPO_URL = "https://github.com/gabrielnunes96/dev-flow/blob/main/"  # arquivo; pasta usa tree/main/
GIT = "git"  # trocado nos testes para simular máquina sem git
MARCADOR = ".gerado-por-gerar_site"  # gravar só apaga pasta de saída com este arquivo
TIPOS = {"pagina", "guia", "principio"}
CAMPOS = ("titulo", "descricao", "secao", "ordem", "tipo")
MARCA_MONTADOR = "{{montador}}"  # parágrafo do Markdown trocado pelo montador de instalação (_montador)
TEXTOS_MONTADOR = {
    "pt-BR": {"ci": "CI/CD", "nenhum": "Nenhum por enquanto", "extra": "Rastreador e extras",
              "comandos": "1. Comandos de instalação", "perfil": "2. Começo do .claude/projeto.json",
              "settings": "3. .claude/settings.json do time (opcional)",
              "atualizado": "Comandos atualizados:",
              "sem_js": "O montador precisa de JavaScript. Sem ele, use os comandos acima e escolha os plugins no catálogo."},
    "en": {"ci": "CI/CD", "nenhum": "None for now", "extra": "Tracker and extras",
           "comandos": "1. Install commands", "perfil": "2. Start of .claude/projeto.json",
           "settings": "3. Team .claude/settings.json (optional)",
           "atualizado": "Commands updated:",
           "sem_js": "The builder needs JavaScript. Without it, use the commands above and pick the plugins in the catalog."},
}
MARCA_PIX = "{{pix}}"  # parágrafo do Markdown trocado pelo bloco de doação (_pix)
# Trocou a chave, o nome ou a cidade? Gere de novo docs/site/midia/pix.png com o novo codigo_pix() (tests/test_pix.py confere).
PIX = {"chave": "6d18abea-ab6b-4fce-a8be-87bd77871875", "nome": "GABRIEL NUNES CAMPOS", "cidade": "BELO HORIZONTE"}
PIX_QR = "midia/pix.png"
TEXTOS_PIX = {
    "pt-BR": {"alt": "QR Code do Pix para Gabriel Nunes Campos", "qr": "Aponte a câmera do aplicativo do seu banco.",
              "codigo": "No celular, copie o código e cole em Pix copia e cola:",
              "confira": "Antes de confirmar, veja se o nome no aplicativo é Gabriel Nunes Campos."},
    "en": {"alt": "Pix QR code for Gabriel Nunes Campos", "qr": "Scan it with your bank's app.",
           "codigo": "On your phone, copy the code and paste it into “Pix copia e cola”:",
           "confira": "Before confirming, check that the name shown in the app is Gabriel Nunes Campos."},
}
PRINCIPIO_H2 = {
    "pt-BR": ("O que é", "Por que no dev-flow", "Quando não aplicar", "Onde o fluxo garante"),
    "en": ("What it is", "Why dev-flow does it", "When not to apply", "Where the flow enforces it"),
}
TEXTOS = {
    "pt-BR": {"outro": "English", "nome": "Manual do dev-flow", "menu": "Navegação", "pular": "Pular para o conteúdo",
              "tema": "Tema escuro", "abrir_menu": "Menu", "copiar": "Copiar", "copiado": "Copiado",
              "copiar_selecionado": "Selecionado: use Ctrl+C", "busca": "Buscar", "busca_achados": "Páginas encontradas: {n}",
              "busca_achados_corte": "Páginas encontradas: {n}. Mostrando as {m} primeiras.",
              "busca_carregando": "Carregando a busca…",
              "busca_vazio": "Nada encontrado. Tente outra palavra ou só o começo dela.",
              "busca_erro": "Não foi possível carregar a busca. Use o menu para navegar."},
    "en": {"outro": "Português", "nome": "dev-flow manual", "menu": "Navigation", "pular": "Skip to content",
           "tema": "Dark theme", "abrir_menu": "Menu", "copiar": "Copy", "copiado": "Copied",
           "copiar_selecionado": "Selected: press Ctrl+C", "busca": "Search", "busca_achados": "Pages found: {n}",
           "busca_achados_corte": "Pages found: {n}. Showing the first {m}.",
           "busca_carregando": "Loading the search…",
           "busca_vazio": "Nothing found. Try another word or just the beginning of it.",
           "busca_erro": "The search could not be loaded. Use the menu to navigate."},
}
MARKETPLACE = ".claude-plugin/marketplace.json"
SCHEMA = "plugins/fluxo/schema/projeto.schema.json"
GRUPOS = "docs/site/grupos.json"
CATALOGO_EN = "docs/site/conteudo/en/catalogo.json"
ROTULOS_GRUPO = {  # ordem de exibição no catálogo
    "nucleo": {"pt-BR": "Núcleo", "en": "Core"},
    "ci": {"pt-BR": "Rastreador e CI/CD", "en": "Tracker and CI/CD"},
    "linguagem": {"pt-BR": "Linguagens", "en": "Languages"},
    "banco": {"pt-BR": "Bancos", "en": "Databases"},
    "infra": {"pt-BR": "Infraestrutura e sistema", "en": "Infrastructure and system"},
    "extra": {"pt-BR": "Extras", "en": "Extras"},
}
REFERENCIA = {
    "pt-BR": {
        "secao": "Referência", "versao": "versão", "modelo": "modelo", "skills": "Skills", "agentes": "Agentes",
        "catalogo": ("Catálogo de plugins", "Todos os plugins do marketplace dev-flow, com versão, skills e agentes."),
        "catalogo_intro": "Gerado do <code>marketplace.json</code> e do frontmatter de cada skill e agente.",
        "perfil": ("Referência do perfil", "Cada seção do .claude/projeto.json: campos, tipos e para que servem."),
        "perfil_intro": ("O perfil <code>.claude/projeto.json</code> guarda tudo o que é específico do projeto. "
                         "Gerado do <code>projeto.schema.json</code>; confira o seu com "
                         "<code>python -I plugins/fluxo/scripts/perfil.py validar</code>."),
        "tipo": "Tipo", "obrigatorio": "obrigatório", "campo": "Campo", "descricao": "Descrição",
        "changelog": ("Histórico de versões", "Versões publicadas de cada plugin, com data e mensagem do commit."),
        "changelog_intro": ("Gerado do histórico do git do <code>marketplace.json</code>: cada mudança de versão "
                            "de um plugin, com a data e a mensagem do commit que a publicou."),
        "degradado": "Histórico do git indisponível nesta geração (sem git ou clone raso): só as versões atuais.",
        "atual": "versão atual (ainda sem histórico)",
    },
    "en": {
        "secao": "Reference", "versao": "version", "modelo": "model", "skills": "Skills", "agentes": "Agents",
        "catalogo": ("Plugin catalog", "Every plugin in the dev-flow marketplace, with version, skills and agents."),
        "catalogo_intro": "Generated from <code>marketplace.json</code> and each skill's and agent's frontmatter.",
        "perfil": ("Profile reference", "Each section of .claude/projeto.json: fields, types and what they are for."),
        "perfil_intro": ("The profile <code>.claude/projeto.json</code> holds everything specific to the project. "
                         "Generated from <code>projeto.schema.json</code>; check yours with "
                         "<code>python -I plugins/fluxo/scripts/perfil.py validar</code>. "
                         "Field descriptions inside each section are kept in Portuguese, as in the schema."),
        "tipo": "Type", "obrigatorio": "required", "campo": "Field", "descricao": "Description",
        "changelog": ("Version history", "Published versions of each plugin, with the commit's date and message."),
        "changelog_intro": ("Generated from the git history of <code>marketplace.json</code>: each version change "
                            "of a plugin, with the date and message of the commit that published it. "
                            "Commit messages are in Portuguese."),
        "degradado": "Git history unavailable for this build (no git or shallow clone): current versions only.",
        "atual": "current version (no history yet)",
    },
}
EXT_TEMA = {".css", ".js", ".woff2", ".svg", ".png", ".ico"}
EXT_MIDIA = {".mp4", ".vtt", ".jpg", ".jpeg", ".png"}  # só formatos com checagem de metadados (_midia_valida)
TETO_INDICE = 500 * 1024  # ADR 0004: acima disso a varredura linear merece revisão (aviso, não erro)
TETO_MIDIA = 15 * 1024 * 1024  # D-5: mídia versionada no git, com teto por arquivo
VIDEO = {"mp4": "midia/apresentacao.mp4", "poster": "midia/apresentacao.jpg", "legenda": "midia/apresentacao.pt-BR.vtt"}
TEXTOS_VIDEO = {
    "pt-BR": {"rotulo": "Vídeo de apresentação do dev-flow (3 min, narrado em português)", "legenda": "Português",
              "sem": "Seu navegador não reproduz vídeo; baixe o arquivo", "baixar": "apresentacao.mp4"},
    "en": {"rotulo": "dev-flow presentation video (3 min, narrated in Portuguese)", "legenda": "Portuguese",
           "sem": "Your browser cannot play video; download the file", "baixar": "apresentacao.mp4"},
}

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


def _tipo(d: dict) -> str:
    """Tipo legível de uma propriedade do JSON Schema (enum, união, array<itens>)."""
    if "enum" in d:
        return " | ".join("null" if v is None else str(v) for v in d["enum"])
    t = d.get("type")
    if t == "array" and isinstance(d.get("items"), dict) and d["items"]:
        return f"array<{_tipo(d['items'])}>"
    if isinstance(t, list):
        return " | ".join(t)
    return t or "—"


def _campos(d: dict, prefixo: str = "", profundidade: int = 0) -> list:
    """[(caminho, tipo, obrigatório, descrição)] dos campos internos de uma propriedade, em profundidade."""
    if profundidade > 4:
        return []
    lista = d.get("type") == "array" and isinstance(d.get("items"), dict)
    alvo = d["items"] if lista else d
    linhas = []
    obrigatorios = set(alvo.get("required", []))
    for nome, sub in alvo.get("properties", {}).items():
        if lista:
            caminho = f"{prefixo}[].{nome}"
        else:
            caminho = f"{prefixo}.{nome}" if prefixo else nome
        linhas.append((caminho, _tipo(sub), nome in obrigatorios, sub.get("description", "")))
        linhas.extend(_campos(sub, caminho, profundidade + 1))
    return linhas


def codigo_pix(chave: str, nome: str, cidade: str) -> str:
    """Código "Pix copia e cola" estático e sem valor (BR Code, padrão EMV): campos id+tamanho+valor e CRC-16 no fim."""
    def campo(ident: str, valor: str) -> str:
        return f"{ident}{len(valor):02d}{valor}"

    codigo = (campo("00", "01") + campo("26", campo("00", "br.gov.bcb.pix") + campo("01", chave)) + campo("52", "0000")
              + campo("53", "986") + campo("58", "BR") + campo("59", nome) + campo("60", cidade)
              + campo("62", campo("05", "***")) + "6304")
    crc = 0xFFFF
    for byte in codigo.encode("ascii"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return f"{codigo}{crc:04X}"


def _estrutura_home(corpo: str) -> tuple[str, str]:
    """(herói, resto) da home. Convenções do index.md: 1º parágrafo = proposta; parágrafo seguinte só com links =
    botões (o 1º é o principal); seção (## ) com lista numerada plana = fluxo, cujo item é '**Nome** — descrição' e,
    terminando em '**texto**', vira ponto de aprovação com o texto no selo; seção com lista plana de links = atalhos
    ('[título](x): desc'). Lista aninhada ou com parágrafos fica como está.
    Fora da convenção, o trecho segue intacto (nada se perde)."""
    partes = re.split(r"(?=<h2 id=)", corpo)
    inicio, secoes = partes[0], partes[1:]
    heroi = ""
    m = re.match(r"\s*<p>(.*?)</p>\s*", inicio, re.S)
    if m:
        heroi = f'<p class="proposta">{m.group(1)}</p>'
        inicio = inicio[m.end():]
        b = re.match(r'<p>((?:\s*<a href="[^"]*">[^<]*</a>)+)\s*</p>\s*', inicio)
        if b:
            links = re.findall(r'<a href="[^"]*">[^<]*</a>', b.group(1))
            botoes = [l.replace("<a ", f'<a class="botao{" botao-primario" if i == 0 else ""}" ', 1)
                      for i, l in enumerate(links)]
            heroi += f'<p class="acoes">{" ".join(botoes)}</p>'
            inicio = inicio[b.end():]
        heroi = f'<section class="heroi">{heroi}</section>'
    resto = [inicio] if inicio.strip() else []
    for secao in secoes:
        m = re.match(r'<h2 id="([^"]+)"', secao)
        if not m:
            resto.append(secao)
            continue
        ident = m.group(1)
        if "<ol>" in secao:
            secao = re.sub(r"<ol>.*?</ol>", lambda m: _passos(m.group(0)), secao, count=1, flags=re.S)
            resto.append(f'<section class="fluxo" aria-labelledby="{ident}">{secao}</section>')
        elif "<ul>" in secao:
            secao = re.sub(r"<ul>.*?</ul>", lambda m: _atalhos(m.group(0)), secao, count=1, flags=re.S)
            resto.append(f'<section aria-labelledby="{ident}">{secao}</section>')
        else:
            resto.append(secao)
    return heroi, "".join(resto)


def _lista_plana(lista: str) -> bool:
    interno = lista[4:-5]
    return not re.search(r"<(?:ul|ol|p)>", interno)


def _passos(lista: str) -> str:
    if not _lista_plana(lista):
        return lista
    itens = []
    for item in re.findall(r"<li>(.*?)</li>", lista, re.S):
        m = re.match(r"\s*<strong>(.*?)</strong>\s*(?:—|-)\s*(.*?)\s*$", item, re.S)
        if not m:
            itens.append(f'<li class="passo"><span class="passo-desc">{item}</span></li>')
            continue
        nome, desc = m.groups()
        selo = re.search(r"\s*<strong>([^<]*)</strong>\s*$", desc)
        if selo:
            desc = desc[:selo.start()]
            itens.append(f'<li class="passo aprovacao"><span class="passo-nome">{nome}</span>'
                         f'<span class="passo-desc">{desc}</span><span class="selo">{selo.group(1)}</span></li>')
        else:
            itens.append(f'<li class="passo"><span class="passo-nome">{nome}</span>'
                         f'<span class="passo-desc">{desc}</span></li>')
    return f'<ol class="passos">{"".join(itens)}</ol>'


def _atalhos(lista: str) -> str:
    if not _lista_plana(lista):
        return lista
    itens = []
    for item in re.findall(r"<li>(.*?)</li>", lista, re.S):
        m = re.match(r'\s*<a href="([^"]*)">(.*?)</a>\s*:?\s*(.*?)\s*$', item, re.S)
        if not m:
            itens.append(f"<li>{item}</li>")
            continue
        href, titulo, desc = m.groups()
        itens.append(f'<li><a href="{href}"><span class="atalho-titulo">{titulo}</span>'
                     f'<span class="atalho-desc">{desc}</span></a></li>')
    return f'<ul class="atalhos">{"".join(itens)}</ul>'


def _jpeg_tem_metadados(dados: bytes) -> bool:
    """Percorre os segmentos do JPEG até o início da imagem. Metadados: APP1 (EXIF/XMP), APP13 (IPTC), COM
    (texto livre). Arquivo malformado (sem SOI, sem chegar ao SOS) conta como suspeito: True."""
    if dados[:2] != b"\xff\xd8":
        return True
    i = 2
    while i < len(dados):
        if dados[i] != 0xFF:
            return True
        while i < len(dados) and dados[i] == 0xFF:  # bytes de preenchimento antes do marcador
            i += 1
        if i >= len(dados):
            return True
        marcador = dados[i]
        i += 1
        if marcador == 0xDA:  # início dos dados da imagem: cabeçalho lido inteiro
            return False
        if marcador in (0x01,) or 0xD0 <= marcador <= 0xD7:  # marcadores sem comprimento
            continue
        if marcador in (0xE1, 0xED, 0xFE):
            return True
        if i + 2 > len(dados):
            return True
        i += int.from_bytes(dados[i:i + 2], "big")
    return True


def _png_tem_metadados(dados: bytes) -> bool:
    """Percorre os chunks do PNG (comprimento, tipo, dados, CRC); malformado conta como suspeito."""
    if dados[:8] != b"\x89PNG\r\n\x1a\n":
        return True
    i = 8
    while i + 8 <= len(dados):
        tamanho, tipo = int.from_bytes(dados[i:i + 4], "big"), dados[i + 4:i + 8]
        if tipo in (b"eXIf", b"tEXt", b"iTXt", b"zTXt"):
            return True
        if tipo == b"IEND":
            return False
        i += 12 + tamanho
    return True


_MP4_CONTEINERES = {b"moov", b"trak", b"mdia", b"minf", b"stbl", b"udta", b"meta", b"ilst", b"edts", b"dinf"}
_MP4_PERMITIDOS = {b"\xa9too"}  # ferramenta que codificou (Lavf/encoder): não identifica ninguém


def _mp4_metadados(dados: bytes, inicio: int = 0, fim: int | None = None, profundidade: int = 0) -> list[str]:
    """Caixas de metadados do MP4 que podem identificar pessoa ou lugar: tags © (exceto ©too), XMP em uuid/XMP_
    e chaves da Apple (location, author). Percorre só a árvore de caixas, sem olhar dentro do mdat."""
    fim = len(dados) if fim is None else fim
    achados, i = [], inicio
    while i + 8 <= fim and profundidade < 8:
        tamanho, tipo = int.from_bytes(dados[i:i + 4], "big"), dados[i + 4:i + 8]
        cabecalho = 8
        if tamanho == 1 and i + 16 <= fim:
            tamanho, cabecalho = int.from_bytes(dados[i + 8:i + 16], "big"), 16
        elif tamanho == 0:
            tamanho = fim - i
        if tamanho < cabecalho or i + tamanho > fim:
            break
        corpo = dados[i + cabecalho:i + tamanho]
        if tipo[:1] == b"\xa9" and tipo not in _MP4_PERMITIDOS:
            achados.append(tipo.decode("latin-1"))
        elif tipo in (b"uuid", b"XMP_") and b"xmpmeta" in corpo:
            achados.append("XMP")
        elif tipo == b"keys" and re.search(rb"com\.apple\.quicktime\.(location|author|make|model)", corpo):
            achados.append("keys")
        elif tipo in _MP4_CONTEINERES:
            desloc = 4 if tipo == b"meta" and corpo[4:8] != b"hdlr" else 0  # meta pode ser full box
            achados += _mp4_metadados(dados, i + cabecalho + desloc, i + tamanho, profundidade + 1)
        i += tamanho
    return achados



def _texto_busca(trecho_html: str) -> str:
    """Texto visível em uma linha; fim de bloco vira espaço para não juntar palavras vizinhas."""
    separado = re.sub(r"</(?:p|li|h[1-6]|t[dhr]|d[dt]|pre|div|blockquote)>|<br>", r" \g<0>", trecho_html)
    return " ".join(texto_puro(separado).split())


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
        self.plugins: list = []  # catálogo lido do marketplace (gerar_referencias)
        self.avisos: list[str] = []  # não reprovam o --check (ex.: changelog sem histórico)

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

    # ---------- páginas geradas: catálogo e perfil ----------
    def _ler_json(self, rel: str):
        try:
            with open(os.path.join(self.raiz, *rel.split("/")), encoding="utf-8-sig") as f:
                return json.load(f)
        except FileNotFoundError:
            self.erro(rel, "arquivo ausente")
        except (ValueError, UnicodeDecodeError) as e:
            self.erro(rel, f"JSON inválido: {e}")
        return None

    def _frontmatter_de(self, caminho: str) -> dict:
        rel = os.path.relpath(caminho, self.raiz).replace(os.sep, "/")
        try:
            with open(caminho, encoding="utf-8-sig") as f:
                campos, _ = ler_frontmatter(f.read())
        except ValueError as e:
            self.erro(rel, str(e))
            return {}
        if not campos or not campos.get("description"):
            self.erro(rel, "frontmatter sem 'description'")
            return {}
        return campos

    def _plugins(self, grupos: dict) -> list:
        marketplace = self._ler_json(MARKETPLACE)
        if not isinstance(marketplace, dict):
            return []
        raiz_plugins = os.path.realpath(os.path.join(self.raiz, "plugins"))
        plugins = []
        for item in marketplace.get("plugins", []):
            if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                self.erro(MARKETPLACE, f"item de plugins inválido: {item!r:.80}")
                continue
            nome = item["name"]
            if any(p["nome"] == nome for p in plugins):
                self.erro(MARKETPLACE, f"plugin duplicado: {nome}")
                continue
            pasta = os.path.realpath(os.path.join(self.raiz, str(item.get("source", ""))))
            try:
                dentro = os.path.commonpath([raiz_plugins, pasta]) == raiz_plugins
            except ValueError:  # discos diferentes no Windows
                dentro = False
            if not dentro or not os.path.isdir(pasta):
                self.erro(MARKETPLACE, f"plugin {nome}: source fora de plugins/ ou inexistente")
                continue
            grupo = grupos.get(nome)
            if not isinstance(grupo, str) or grupo not in ROTULOS_GRUPO:
                self.erro(GRUPOS, f"plugin {nome} sem grupo válido ({', '.join(ROTULOS_GRUPO)})")
            skills, agentes = [], []
            pasta_skills = os.path.join(pasta, "skills")
            for d in sorted(os.listdir(pasta_skills)) if os.path.isdir(pasta_skills) else []:
                arq = os.path.join(pasta_skills, d, "SKILL.md")
                if os.path.isfile(arq) and (c := self._frontmatter_de(arq)):
                    skills.append({"nome": c.get("name") or d, "descricao": c["description"],
                                   "dica": c.get("argument-hint", "")})
            pasta_agentes = os.path.join(pasta, "agents")
            for a in sorted(os.listdir(pasta_agentes)) if os.path.isdir(pasta_agentes) else []:
                if a.endswith(".md") and (c := self._frontmatter_de(os.path.join(pasta_agentes, a))):
                    agentes.append({"nome": c.get("name") or a[:-3], "descricao": c["description"],
                                    "modelo": c.get("model", "")})
            plugins.append({"nome": nome, "versao": item.get("version", ""), "descricao": item.get("description", ""),
                            "grupo": grupo, "skills": skills, "agentes": agentes})
        for sobra in sorted(set(grupos) - {p["nome"] for p in plugins}):
            self.erro(GRUPOS, f"grupo para plugin que não está no marketplace: {sobra}")
        return plugins

    def _traducoes(self, plugins: list, schema: dict) -> dict:
        en = self._ler_json(CATALOGO_EN)
        if not isinstance(en, dict):
            return {}
        esperadas = set()
        for p in plugins:
            esperadas.add(p["nome"])
            esperadas.update(f"{p['nome']}/skill/{s['nome']}" for s in p["skills"])
            esperadas.update(f"{p['nome']}/agente/{a['nome']}" for a in p["agentes"])
        esperadas.update(f"perfil/{k}" for k in schema.get("properties", {}))
        for falta in sorted(esperadas - set(en)):
            self.erro(CATALOGO_EN, f"falta a tradução de '{falta}'")
        for sobra in sorted(set(en) - esperadas):
            self.erro(CATALOGO_EN, f"tradução sem item correspondente: '{sobra}'")
        for chave in sorted(esperadas & set(en)):
            if not isinstance(en[chave], str) or not en[chave].strip():
                self.erro(CATALOGO_EN, f"tradução vazia: '{chave}'")
        return en

    def gerar_referencias(self):
        grupos = self._ler_json(GRUPOS)
        schema = self._ler_json(SCHEMA)
        grupos = grupos if isinstance(grupos, dict) else {}
        schema = schema if isinstance(schema, dict) else {}
        self.plugins = self._plugins(grupos)
        en = self._traducoes(self.plugins, schema)
        for idioma in IDIOMAS:
            def texto(chave, original):
                return original if idioma == "pt-BR" else en.get(chave, original)
            r = REFERENCIA[idioma]
            self._pagina_gerada(idioma, "catalogo", MARKETPLACE, r["catalogo"], 900,
                                *self._html_catalogo(idioma, texto))
            self._pagina_gerada(idioma, "perfil", SCHEMA, r["perfil"], 901,
                                *self._html_perfil(idioma, schema, texto))
        ci = schema.get("properties", {}).get("ci", {}).get("properties", {}).get("provedor", {}).get("enum", [])
        for idioma in IDIOMAS:
            for p in self.paginas[idioma].values():
                if f"<p>{MARCA_MONTADOR}</p>" in p.html:
                    p.html = p.html.replace(f"<p>{MARCA_MONTADOR}</p>", self._montador(p, ci), 1)
                p.html = p.html.replace(f"<p>{MARCA_PIX}</p>", self._pix(p), 1)
        historico = self.historico()
        for idioma in IDIOMAS:
            self._pagina_gerada(idioma, "changelog", MARKETPLACE, REFERENCIA[idioma]["changelog"], 902,
                                *self._html_changelog(idioma, historico))

    def _git(self, *args) -> str | None:
        """Saída de um comando git na raiz, ou None se o git faltar ou falhar. Ignora GIT_* herdadas (hooks, CI)."""
        ambiente = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        ambiente["LC_ALL"] = "C"
        try:
            r = subprocess.run([GIT, "-C", self.raiz, *args], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", env=ambiente, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return r.stdout if r.returncode == 0 else None

    def historico(self) -> dict | None:
        """{plugin: [(versão, data, assunto, hash curto)]} do mais novo ao mais antigo; None sem histórico."""
        topo = self._git("rev-parse", "--show-toplevel")
        raso = self._git("rev-parse", "--is-shallow-repository")
        if topo is None or os.path.realpath(topo.strip()) != os.path.realpath(self.raiz) or raso is None \
                or raso.strip() != "false":
            self.avisos.append("changelog: histórico do git indisponível (sem git, fora do repositório ou clone "
                               "raso); o site mostra só as versões atuais")
            return None
        # --first-parent: a versão vale pelo commit que a publicou na linha principal, não por branches paralelas
        log = self._git("log", "--first-parent", "--reverse", "--format=%H%x09%ct%x09%s", "--", MARKETPLACE) or ""
        vistos: dict[str, str] = {}
        historico: dict[str, list] = {}
        for linha in log.splitlines():
            commit, instante, assunto = (linha.split("\t", 2) + ["", ""])[:3]
            try:  # %cs sai no fuso do commit; a data publicada é sempre a do dia em UTC
                data = datetime.fromtimestamp(int(instante), timezone.utc).strftime("%Y-%m-%d")
            except ValueError:
                continue
            conteudo = self._git("show", f"{commit}:{MARKETPLACE}")
            try:
                plugins = json.loads(conteudo or "").get("plugins")
            except (ValueError, AttributeError):
                continue  # versão antiga ilegível não derruba o site
            if not isinstance(plugins, list):
                continue
            for item in plugins:
                if not isinstance(item, dict):
                    continue
                nome, versao = str(item.get("name", "")), str(item.get("version", ""))
                if nome and versao and vistos.get(nome) != versao:
                    vistos[nome] = versao
                    historico.setdefault(nome, []).append((versao, data, assunto, commit[:7]))
        return {nome: list(reversed(v)) for nome, v in historico.items()}

    def _html_changelog(self, idioma, historico):
        r, e = REFERENCIA[idioma], html.escape
        commits = REPO_URL.rsplit("/blob/", 1)[0] + "/commit/"
        partes, ids = [f"<p>{r['changelog_intro']}</p>"], set()
        if historico is None:
            partes.append(f'<aside class="aviso aviso-note" role="note"><p>{r["degradado"]}</p></aside>')
        lang = ' lang="pt-BR"' if idioma != "pt-BR" else ""
        for p in self.plugins:
            n = p["nome"]
            ids.add(n)
            partes.append(f'<h2 id="{e(n)}">{e(n)}</h2>')
            entradas = list((historico or {}).get(n) or [])
            if not entradas or entradas[0][0] != p["versao"]:  # versão do marketplace ainda sem commit
                entradas.insert(0, (p["versao"], "", "", ""))
            itens = []
            for versao, data, assunto, curto in entradas:
                if not data:
                    itens.append(f'<li><span class="versao">{e(versao)}</span> · {r["atual"]}</li>')
                    continue
                itens.append(f'<li><span class="versao">{e(versao)}</span> · <time datetime="{e(data)}">{e(data)}</time>'
                             f' · <span{lang}>{e(assunto)}</span> · <a href="{e(commits + curto)}">'
                             f'<code>{e(curto)}</code></a></li>')
            partes.append(f'<ul class="changelog">{"".join(itens)}</ul>')
        return "\n".join(partes), ids

    def _pagina_gerada(self, idioma, caminho, fonte, titulo_descricao, ordem, corpo, ids):
        if caminho in self.paginas[idioma]:
            self.erro(self.paginas[idioma][caminho].arquivo, f"o caminho '{caminho}' é de página gerada")
        titulo, descricao = titulo_descricao
        campos = {"titulo": titulo, "descricao": descricao, "secao": REFERENCIA[idioma]["secao"],
                  "ordem": str(ordem), "tipo": "pagina"}
        self.paginas[idioma][caminho] = Pagina(idioma, caminho, fonte, campos, "", corpo, ids, [])

    def _montador(self, p: Pagina, provedores: list) -> str:
        """Formulário com as stacks, o CI e os extras do catálogo; montador.js gera os textos para copiar."""
        t, e = TEXTOS_MONTADOR[p.idioma], html.escape

        def opcoes(legenda, nome, valores):
            itens = "".join(f'<label><input type="checkbox" name="{nome}" value="{e(v)}"> {e(v)}</label>' for v in valores)
            return f'<fieldset><legend>{e(legenda)}</legend><div class="opcoes">{itens}</div></fieldset>' if itens else ""

        partes = []
        for grupo in ("linguagem", "banco", "infra"):
            stacks = [x["nome"].removeprefix("stack-") for x in self.plugins
                      if x["grupo"] == grupo and x["nome"].startswith("stack-")]
            partes.append(opcoes(ROTULOS_GRUPO[grupo][p.idioma], "stack", stacks))
        cis = [x["nome"] for x in self.plugins if x["grupo"] == "ci" and x["nome"] in provedores]
        lista = "".join(f'<option value="{e(c)}">{e(c)}</option>' for c in cis)
        partes.append(f'<div class="campo"><label for="montador-ci">{t["ci"]}</label><select id="montador-ci" name="ci">'
                      f'<option value="nenhum">{e(t["nenhum"])}</option>{lista}</select></div>')
        partes.append(opcoes(t["extra"], "extra", [x["nome"] for x in self.plugins
                                                   if x["grupo"] in ("ci", "extra") and x["nome"] not in cis]))
        saidas = "".join(f'<h3>{e(t[k])}</h3><div id="montador-{k}"><pre><code></code></pre></div>'
                         for k in ("comandos", "perfil", "settings"))
        return (f'<noscript><p>{e(t["sem_js"])}</p></noscript>'
                f'<div class="montador"><form data-atualizado="{e(t["atualizado"])}">{"".join(partes)}</form><div class="montador-saida">{saidas}</div></div>'
                f'<script src="{_rel(p.saida, "tema/montador.js")}" defer></script>')

    def _pix(self, p: Pagina) -> str:
        t, e = TEXTOS_PIX[p.idioma], html.escape
        return (f'<div class="pix"><figure><img src="{_rel(p.saida, PIX_QR)}" alt="{e(t["alt"])}" width="232" height="232">'
                f'<figcaption>{e(t["qr"])}</figcaption></figure><div class="pix-codigo"><p>{e(t["codigo"])}</p>'
                f'<pre><code>{e(codigo_pix(**PIX))}</code></pre><p>{e(t["confira"])}</p></div></div>')

    def _html_catalogo(self, idioma, texto):
        r, e = REFERENCIA[idioma], html.escape
        partes, ids = [f"<p>{r['catalogo_intro']}</p>"], set()
        for grupo, rotulos in ROTULOS_GRUPO.items():
            do_grupo = [p for p in self.plugins if p["grupo"] == grupo]
            if not do_grupo:
                continue
            ids.add(f"grupo-{grupo}")
            partes.append(f'<h2 id="grupo-{grupo}">{e(rotulos[idioma])}</h2>')
            for p in do_grupo:
                n = p["nome"]
                ids.add(n)
                partes.append(f'<section class="plugin" aria-labelledby="{e(n)}">'
                              f'<h3 id="{e(n)}">{e(n)} <span class="versao">{r["versao"]} {e(p["versao"])}</span></h3>'
                              f'<p>{e(texto(n, p["descricao"]))}</p>')
                if p["skills"]:
                    itens = []
                    for s in p["skills"]:
                        dica = f' <span class="dica">{e(s["dica"])}</span>' if s["dica"] else ""
                        itens.append(f'<dt><code>/{e(n)}:{e(s["nome"])}</code>{dica}</dt>'
                                     f'<dd>{e(texto(f"{n}/skill/{s["nome"]}", s["descricao"]))}</dd>')
                    partes.append(f'<h4>{r["skills"]}</h4><dl class="itens">{"".join(itens)}</dl>')
                if p["agentes"]:
                    itens = []
                    for a in p["agentes"]:
                        modelo = f' <span class="modelo">{r["modelo"]}: {e(a["modelo"])}</span>' if a["modelo"] else ""
                        itens.append(f'<dt><code>{e(n)}:{e(a["nome"])}</code>{modelo}</dt>'
                                     f'<dd>{e(texto(f"{n}/agente/{a["nome"]}", a["descricao"]))}</dd>')
                    partes.append(f'<h4>{r["agentes"]}</h4><dl class="itens">{"".join(itens)}</dl>')
                partes.append("</section>")
        return "\n".join(partes), ids

    def _html_perfil(self, idioma, schema, texto):
        r, e = REFERENCIA[idioma], html.escape
        obrigatorios = set(schema.get("required", []))
        partes, ids = [f"<p>{r['perfil_intro']}</p>"], set()
        for nome, prop in schema.get("properties", {}).items():
            ids.add(nome)
            req = f" · {r['obrigatorio']}" if nome in obrigatorios else ""
            partes.append(f'<h2 id="{e(nome)}"><code>{e(nome)}</code></h2>'
                          f'<p class="tipo">{r["tipo"]}: <code>{e(_tipo(prop))}</code>{req}</p>')
            descricao = texto(f"perfil/{nome}", prop.get("description", ""))
            if descricao:
                partes.append(f"<p>{e(descricao)}</p>")
            linhas = _campos(prop)
            if linhas:
                lang = ' lang="pt-BR"' if idioma != "pt-BR" else ""
                corpo = "".join(
                    f'<tr><td><code>{e(c)}</code></td><td><code{' class="opcoes"' if " | " in t else ""}>{e(t)}</code>{" · " + r["obrigatorio"] if o else ""}</td>'
                    f"<td{lang if d else ''}>{e(d)}</td></tr>" for c, t, o, d in linhas)
                partes.append(f'<div class="tabela"><table><thead><tr><th>{r["campo"]}</th><th>{r["tipo"]}</th>'
                              f'<th>{r["descricao"]}</th></tr></thead><tbody>{corpo}</tbody></table></div>')
        return "\n".join(partes), ids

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
        self._copiar(self.tema, "tema", EXT_TEMA)
        self._copiar(self.midia, "midia", EXT_MIDIA)
        for idioma in IDIOMAS:
            outro = IDIOMAS[1 - IDIOMAS.index(idioma)]
            for p in self.paginas[idioma].values():
                par = self.paginas[outro].get(p.caminho)
                raiz_rel = _rel(p.saida, "x")[:-1]  # "../" * profundidade
                valores = {
                    "idioma": idioma,
                    "titulo": html.escape(p.campos.get("chamada") or p.campos["titulo"]),
                    "descricao": html.escape(p.campos["descricao"]),
                    "nome_site": html.escape(TEXTOS[idioma]["nome"]),
                    "raiz": raiz_rel,
                    "inicio": html.escape(_rel(p.saida, f"{idioma}/index.html")),
                    "menu": self._menu(p),
                    "rotulo_menu": TEXTOS[idioma]["menu"],
                    "rotulo_tema": TEXTOS[idioma]["tema"],
                    "rotulo_abrir_menu": TEXTOS[idioma]["abrir_menu"],
                    "pular": TEXTOS[idioma]["pular"],
                    "rotulo_busca": TEXTOS[idioma]["busca"],
                    **{k: html.escape(v) for k, v in TEXTOS[idioma].items() if k.startswith(("busca_", "copia"))},
                    "indice_busca": html.escape(_rel(p.saida, f"{idioma}/busca-indice.js")),
                    "base_idioma": html.escape(_rel(p.saida, f"{idioma}/x")[:-1]),
                    "conteudo": self._home(p) if p.caminho == "index" else p.html,
                    "outro_idioma": outro,
                    "outro_href": html.escape(_rel(p.saida, par.saida)) if par else "",
                    "outro_rotulo": TEXTOS[idioma]["outro"],
                }
                try:
                    self.arquivos[p.saida] = modelo.substitute(valores).encode("utf-8")
                except (KeyError, ValueError) as e:
                    self.erro("docs/site/tema/pagina.html", f"marcador inválido no modelo: {e}")
                    return
            self._indice_busca(idioma)
        self.arquivos["index.html"] = self._index_raiz().encode("utf-8")

    def _indice_busca(self, idioma: str):
        """<idioma>/busca-indice.js: título, endereço, seção e texto puro de cada página (ADR 0004)."""
        itens = [{"t": p.campos["titulo"], "u": f"{p.caminho}.html", "s": p.campos["secao"], "x": _texto_busca(p.html)}
                 for _, p in sorted(self.paginas[idioma].items())]
        dados = json.dumps(itens, ensure_ascii=False, separators=(",", ":"))
        for c in ("<", "\u2028", "\u2029"):  # nada que feche um <script> nem quebre linha em JS antigo
            dados = dados.replace(c, f"\\u{ord(c):04x}")
        saida = f"{idioma}/busca-indice.js"
        self.arquivos[saida] = f"window.BUSCA_INDICE={dados};\n".encode("utf-8")
        if len(self.arquivos[saida]) > TETO_INDICE:
            self.avisos.append(f"{saida}: índice de busca com {len(self.arquivos[saida]) // 1024} KB (teto de "
                               f"{TETO_INDICE // 1024} KB); reveja a ADR 0004")

    def _home(self, p: Pagina) -> str:
        """Página inicial: o Markdown do index ganha a estrutura do tema (_estrutura_home) e o vídeo, se houver o .mp4."""
        heroi, resto = _estrutura_home(p.html)
        return f'<div class="home">{heroi}{self._video(p)}{resto}</div>'

    def _video(self, p: Pagina) -> str:
        if VIDEO["mp4"] not in self.arquivos:
            return ""
        t, raiz = TEXTOS_VIDEO[p.idioma], _rel(p.saida, "x")[:-1]
        poster = f' poster="{raiz}{VIDEO["poster"]}"' if VIDEO["poster"] in self.arquivos else ""
        legenda = (f'<track kind="captions" src="{raiz}{VIDEO["legenda"]}" srclang="pt-BR" label="{t["legenda"]}" default>'
                   if VIDEO["legenda"] in self.arquivos else "")
        video = (f'<figure class="video"><video controls preload="none" width="1138" height="640"{poster} '
                 f'aria-label="{t["rotulo"]}"><source src="{raiz}{VIDEO["mp4"]}" type="video/mp4">{legenda}'
                 f'<p>{t["sem"]}: <a href="{raiz}{VIDEO["mp4"]}">{t["baixar"]}</a>.</p></video>'
                 f'<figcaption>{t["rotulo"]}</figcaption></figure>')
        return video

    def _index_raiz(self) -> str:
        links = "".join(
            f'<li><a href="{i}/index.html" hreflang="{i}" lang="{i}">{html.escape(TEXTOS[i]["nome"])}</a></li>'
            for i in IDIOMAS)
        return ('<!doctype html>\n<html lang="pt-BR">\n<head>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                '<title>dev-flow</title>\n<script src="tema/tema-inicial.js"></script>\n'
                '<link rel="icon" href="tema/favicon.svg" type="image/svg+xml">\n'
                '<link rel="stylesheet" href="tema/estilo.css">\n'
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
                    dados = f.read()
                fonte = os.path.relpath(caminho, self.raiz).replace(os.sep, "/")
                if not self._midia_valida(fonte, dados):  # tema e mídia: mesmo controle de metadados
                    continue
                self.arquivos[f"{destino}/{rel}"] = dados

    def _midia_valida(self, fonte: str, dados: bytes) -> bool:
        """Teto de tamanho e nada de metadados que vazem dados (EXIF/GPS em imagem, local em vídeo)."""
        ok = True
        if len(dados) > TETO_MIDIA:
            self.erro(fonte, f"mídia com {len(dados) / (1024 * 1024):.1f} MB passa do teto de 15 MB")
            ok = False
        ext = os.path.splitext(fonte)[1].lower()
        if ext in (".jpg", ".jpeg") and _jpeg_tem_metadados(dados):
            self.erro(fonte, "JPEG com metadados (EXIF/XMP/IPTC/comentário) ou malformado; limpe com "
                             "'exiftool -all=' antes de versionar")
            ok = False
        if ext == ".png" and _png_tem_metadados(dados):
            self.erro(fonte, "PNG com metadados (eXIf/tEXt/iTXt/zTXt) ou malformado; remova antes de versionar")
            ok = False
        if ext == ".mp4" and (achados := _mp4_metadados(dados)):
            self.erro(fonte, f"vídeo com metadados ({', '.join(sorted(set(achados)))}); limpe com "
                             "'ffmpeg -map_metadata -1' antes de versionar")
            ok = False
        if ext == ".svg" and re.search(rb"<metadata|<script|<foreignObject|\son[a-z]+\s*=|xlink:href=\"http", dados, re.I):
            self.erro(fonte, "SVG com metadados, script ou referência externa")
            ok = False
        return ok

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
            for alvo in re.findall(r'(?:src|href|poster)="([^"#?]+)', moldura):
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
        self.gerar_referencias()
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
    for aviso in g.avisos:
        print(f"aviso: {aviso}", file=sys.stderr)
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
