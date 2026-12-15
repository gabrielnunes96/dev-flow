"""Conversor de um subconjunto de Markdown para HTML, com escape total (ADR 0001).

Construções aceitas (o resto sai como texto literal):
  blocos   ## a ####, parágrafo, lista com - ou 1. (um nível de aninhamento, 2 espaços; tab = 2 espaços;
           parágrafo indentado depois de linha em branco continua o item), tabela GFM, código cercado com ```,
           citação >, aviso > [!NOTE|TIP|WARNING], ---
  linha    `código`, **forte**, *ênfase*, ***os dois***, [texto](url), ![alt](src), escape com \\ de \\ ` * _ [ ] ( ) # ! |

Todo texto do autor é escapado antes da marcação: HTML escrito no Markdown aparece como texto.
Link: http(s):, mailto:, # ou caminho relativo (sem // nem \\ no início); relativo para .md vira .html.
Imagem: só caminho relativo (o site não carrega recurso externo).
O título da página (h1) vem do frontmatter; '# ' no corpo é erro.

Uso (biblioteca):
  from markdown_site import converter
  doc = converter(texto, idioma="pt-BR")
  doc.html, doc.titulos, doc.links, doc.erros
"""
import html
import re
import unicodedata
from dataclasses import dataclass, field

ESQUEMAS = {"http", "https", "mailto"}
PROFUNDIDADE_MAXIMA = 5  # citações aninhadas
TAMANHO_MAXIMO = 20000  # caracteres por parágrafo, item ou célula (evita custo descontrolado)
AVISOS = {
    "NOTE": {"pt-BR": "Nota", "en": "Note"},
    "TIP": {"pt-BR": "Dica", "en": "Tip"},
    "WARNING": {"pt-BR": "Atenção", "en": "Warning"},
}

_TITULO = re.compile(r"^(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
_CERCA = re.compile(r"^```\s*([A-Za-z0-9_+-]*)\s*$")
_ITEM = re.compile(r"^( *)(?:([-*])|(\d+)\.)\s+(.*)$")
_SEPARADOR_TABELA = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
_REGUA = re.compile(r"^\s*(-{3,}|\*{3,})\s*$")
_AVISO = re.compile(r"^\[!(NOTE|TIP|WARNING)\]\s*$")
_ESCAPE = re.compile(r"\\([\\`*_\[\]()#!|])")
_URL = r"([^()\s]{0,2048}(?:\([^()\s]{0,512}\)[^()\s]{0,512})?)"  # um nível de parênteses balanceados
_LINK = re.compile(r"(!?)\[([^\[\]]{0,500})\]\(\s*" + _URL + r"(?:\s+\"([^\"]{0,500})\")?\s*\)")
_FORTE_ENFASE = re.compile(r"\*\*\*(?!\s)([^*]{1,1000}?)(?<!\s)\*\*\*")
_FORTE = re.compile(r"\*\*(?![\s*])([^*]{1,1000}?)(?<![\s*])\*\*")
_ENFASE = re.compile(r"(?<![\w*])\*(?![\s*])([^*]{1,1000}?)(?<![\s*])\*(?![\w*])")
_ESQUEMA = re.compile(r"^([a-z][a-z0-9+.\-]*):")
_MARCA = re.compile(r"\x00(\d+)\x00")
_TAG = re.compile(r"<[^>]+>")


@dataclass
class Documento:
    html: str = ""
    titulos: list = field(default_factory=list)  # (nível, texto sem marcação, id)
    links: list = field(default_factory=list)  # hrefs relativos e âncoras (#id), já em .html
    erros: list = field(default_factory=list)


def slug(texto: str) -> str:
    """Minúsculas, sem acento, só [a-z0-9] separados por hífen."""
    sem_acento = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", sem_acento.lower()).strip("-") or "secao"


def _esc(texto: str) -> str:
    return html.escape(texto, quote=True)


def texto_puro(trecho_html: str) -> str:
    """Texto visível de um trecho HTML gerado por este módulo."""
    return html.unescape(_TAG.sub("", trecho_html))


def _codigo_inline(s: str, guarda) -> str:
    """Troca `código` por marcadores numa varredura linear (o regex equivalente é cúbico com crases soltas)."""
    saida, i, n = [], 0, len(s)
    while i < n:
        j = s.find("`", i)
        if j < 0:
            saida.append(s[i:])
            break
        k = j
        while k < n and s[k] == "`":
            k += 1
        abertura = k - j
        fim = k
        while True:
            fim = s.find("`" * abertura, fim)
            if fim < 0 or s[fim + abertura:fim + abertura + 1] != "`":
                break
            while fim < n and s[fim] == "`":  # sequência maior: não fecha
                fim += 1
        if fim < 0 or fim == k:
            saida.append(s[i:k])
            i = k
            continue
        saida.append(s[i:j])
        saida.append(guarda(f"<code>{_esc(s[k:fim].strip())}</code>"))
        i = fim + abertura
    return "".join(saida)


class _Conversor:
    def __init__(self, idioma: str):
        self.idioma = idioma if idioma in ("pt-BR", "en") else "pt-BR"
        self.doc = Documento()
        self._ids = set()

    # ---------- linha ----------
    def url(self, bruta: str, linha: int, imagem: bool = False):
        """Devolve o href seguro ou None (com erro registrado)."""
        limpa = "".join(c for c in bruta if not (c.isspace() or unicodedata.category(c) == "Cc"))
        if not limpa:
            self.doc.erros.append(f"linha {linha}: link vazio")
            return None
        m = _ESQUEMA.match(limpa.lower())
        if m:
            if m.group(1) not in ESQUEMAS:
                self.doc.erros.append(f"linha {linha}: esquema de URL não permitido: {m.group(1)}:")
                return None
            if imagem:
                self.doc.erros.append(f"linha {linha}: imagem externa não permitida (use caminho relativo)")
                return None
            return limpa
        if limpa.startswith(("//", "\\", "/\\")):
            self.doc.erros.append(f"linha {linha}: URL que aponta para outro host sem esquema: {limpa}")
            return None
        if limpa.startswith("#"):
            self.doc.links.append(limpa)  # âncora na própria página: o gerador confere o id
            return limpa
        partes = re.split(r"([?#])", limpa, maxsplit=1)
        caminho, resto = partes[0], "".join(partes[1:])
        if caminho.endswith(".md"):
            caminho = caminho[:-3] + ".html"
        href = caminho + resto
        if caminho:
            self.doc.links.append(href)
        return href

    def inline(self, texto: str, linha: int) -> str:
        """Escapa tudo e aplica código, links, imagens e ênfase. Trechos prontos viram marcadores opacos."""
        pedacos = []

        def guarda(trecho_html: str) -> str:
            pedacos.append(trecho_html)
            return f"\x00{len(pedacos) - 1}\x00"

        def restaura(s: str) -> str:
            while _MARCA.search(s):
                s = _MARCA.sub(lambda m: pedacos[int(m.group(1))], s)
            return s

        def cru(s: str) -> str:  # texto original de um trecho com marcadores (para URL)
            return texto_puro(restaura(s))

        def enfase(s: str) -> str:
            s = _esc(s)
            s = _FORTE_ENFASE.sub(r"<strong><em>\1</em></strong>", s)
            s = _FORTE.sub(r"<strong>\1</strong>", s)
            return _ENFASE.sub(r"<em>\1</em>", s)

        def link(m):
            imagem, rotulo, alvo, titulo = m.groups()
            href = self.url(cru(alvo), linha, imagem=bool(imagem))
            if href is None:
                return guarda(enfase(rotulo))
            if imagem:
                return guarda(f'<img src="{_esc(href)}" alt="{_esc(cru(rotulo))}" loading="lazy">')
            attr_titulo = f' title="{_esc(cru(titulo))}"' if titulo else ""
            return guarda(f'<a href="{_esc(href)}"{attr_titulo}>{enfase(rotulo)}</a>')

        s = texto.replace("\x00", "")
        if len(s) > TAMANHO_MAXIMO:
            self.doc.erros.append(f"linha {linha}: trecho com mais de {TAMANHO_MAXIMO} caracteres")
            return _esc(s)
        s = _codigo_inline(s, guarda)
        s = _ESCAPE.sub(lambda m: guarda(_esc(m.group(1))), s)
        s = _LINK.sub(link, s)
        return restaura(enfase(s))

    # ---------- blocos ----------
    def _id(self, texto: str) -> str:
        base, n = slug(texto), 1
        ident = base
        while ident in self._ids:
            n += 1
            ident = f"{base}-{n}"
        self._ids.add(ident)
        return ident

    def blocos(self, linhas, inicio: int = 1, profundidade: int = 0) -> str:
        """linhas: lista de str; inicio: número da primeira linha (para mensagens)."""
        saida, i = [], 0
        while i < len(linhas):
            linha, num = linhas[i], inicio + i
            if not linha.strip():
                i += 1
                continue
            m = _CERCA.match(linha)
            if m:
                fim = i + 1
                while fim < len(linhas) and linhas[fim].strip() != "```":
                    fim += 1
                if fim >= len(linhas):
                    self.doc.erros.append(f"linha {num}: bloco de código sem fechamento")
                corpo = _esc("\n".join(linhas[i + 1:fim]))
                classe = f' class="lang-{m.group(1).lower()}"' if m.group(1) else ""
                saida.append(f"<pre><code{classe}>{corpo}</code></pre>")
                i = fim + 1
                continue
            m = _TITULO.match(linha)
            if m:
                nivel = len(m.group(1))
                if nivel == 1:
                    self.doc.erros.append(f"linha {num}: use 'titulo' no frontmatter em vez de '# '")
                nivel = min(max(nivel, 2), 4)
                conteudo = self.inline(m.group(2), num)
                puro = texto_puro(conteudo)
                ident = self._id(puro)
                self.doc.titulos.append((nivel, puro, ident))
                saida.append(f'<h{nivel} id="{ident}">{conteudo}</h{nivel}>')
                i += 1
                continue
            if _REGUA.match(linha):
                saida.append("<hr>")
                i += 1
                continue
            if linha.lstrip().startswith(">"):
                fim = i
                while fim < len(linhas) and linhas[fim].lstrip().startswith(">"):
                    fim += 1
                internas = [re.sub(r"^\s*> ?", "", x) for x in linhas[i:fim]]
                saida.append(self._citacao(internas, num, profundidade))
                i = fim
                continue
            if self._e_tabela(linhas, i):
                fim = i + 2
                while fim < len(linhas) and "|" in linhas[fim] and linhas[fim].strip():
                    fim += 1
                saida.append(self._tabela(linhas[i:fim], num))
                i = fim
                continue
            m = _ITEM.match(linha)
            if m and not m.group(1):
                fim = self._fim_da_lista(linhas, i)
                saida.append(self._lista(linhas[i:fim], num))
                i = fim
                continue
            fim = i
            while fim < len(linhas) and linhas[fim].strip() and not self._inicia_bloco(linhas, fim):
                fim += 1
            fim = max(fim, i + 1)
            texto = " ".join(x.strip() for x in linhas[i:fim])
            saida.append(f"<p>{self.inline(texto, num)}</p>")
            i = fim
        return "\n".join(saida)

    @staticmethod
    def _e_tabela(linhas, i) -> bool:
        return ("|" in linhas[i] and i + 1 < len(linhas) and "|" in linhas[i + 1]
                and bool(_SEPARADOR_TABELA.match(linhas[i + 1].strip())))

    def _inicia_bloco(self, linhas, i) -> bool:
        linha = linhas[i]
        if _CERCA.match(linha) or _TITULO.match(linha) or _REGUA.match(linha):
            return True
        if linha.lstrip().startswith(">"):
            return True
        m = _ITEM.match(linha)
        return bool(m and not m.group(1)) or self._e_tabela(linhas, i)

    @staticmethod
    def _fim_da_lista(linhas, i) -> int:
        """Índice da primeira linha depois da lista que começa em i (mesmo tipo: marcador ou número)."""
        marcador = _ITEM.match(linhas[i]).group(3) is None
        fim = i
        while fim < len(linhas):
            atual = linhas[fim]
            if not atual.strip():
                j = fim
                while j < len(linhas) and not linhas[j].strip():
                    j += 1
                if j < len(linhas) and linhas[j].startswith("  "):
                    fim = j  # sub-item ou parágrafo de continuação
                    continue
                prox = _ITEM.match(linhas[j]) if j < len(linhas) else None
                if prox and not prox.group(1) and (prox.group(3) is None) == marcador:
                    fim = j
                    continue
                break
            m = _ITEM.match(atual)
            if m and not m.group(1):
                if (m.group(3) is None) != marcador:
                    break
            elif not atual.startswith("  "):
                break
            fim += 1
        return fim

    def _citacao(self, linhas, num, profundidade) -> str:
        if profundidade >= PROFUNDIDADE_MAXIMA:
            self.doc.erros.append(f"linha {num}: citação aninhada além de {PROFUNDIDADE_MAXIMA} níveis")
            return f"<p>{_esc(' '.join(linhas))}</p>"
        if linhas and _AVISO.match(linhas[0].strip()):
            tipo = _AVISO.match(linhas[0].strip()).group(1)
            rotulo = AVISOS[tipo][self.idioma]
            corpo = self.blocos(linhas[1:], num + 1, profundidade + 1)
            return (f'<aside class="aviso aviso-{tipo.lower()}" role="note">'
                    f'<p class="aviso-titulo">{rotulo}</p>\n{corpo}</aside>')
        return f"<blockquote>\n{self.blocos(linhas, num, profundidade + 1)}\n</blockquote>"

    @staticmethod
    def _celulas(linha: str):
        linha = linha.strip()
        if linha.startswith("|"):
            linha = linha[1:]
        if linha.endswith("|") and not linha.endswith("\\|"):
            linha = linha[:-1]
        celulas, atual, codigo = [], [], False
        for c in linha:  # '|' dentro de `código` ou escapado como \| não separa célula
            if c == "`":
                codigo = not codigo
            if c == "|" and not codigo and not (atual and atual[-1] == "\\"):
                celulas.append("".join(atual))
                atual = []
                continue
            atual.append(c)
        celulas.append("".join(atual))
        return [x.strip() for x in celulas]

    def _tabela(self, linhas, num) -> str:
        cab = self._celulas(linhas[0])
        alinhamentos = []
        for sep in self._celulas(linhas[1]):
            esquerda, direita = sep.startswith(":"), sep.endswith(":")
            alinhamentos.append("centro" if esquerda and direita else "dir" if direita else "")

        def attr(k):
            a = alinhamentos[k] if k < len(alinhamentos) else ""
            return f' class="al-{a}"' if a else ""

        def conteudo(celula, linha):  # \| some aqui; dentro de `código` o \ também é tirado
            return self.inline(celula.replace("\\|", "|") if "`" in celula else celula, linha)

        th = "".join(f"<th{attr(k)}>{conteudo(c, num)}</th>" for k, c in enumerate(cab))
        corpo = []
        for d, linha in enumerate(linhas[2:], start=2):
            celulas = self._celulas(linha)
            if len(celulas) != len(cab):
                self.doc.erros.append(f"linha {num + d}: tabela com {len(celulas)} células, cabeçalho tem {len(cab)}")
            celulas += [""] * (len(cab) - len(celulas))
            tds = "".join(f"<td{attr(k)}>{conteudo(c, num + d)}</td>" for k, c in enumerate(celulas[:len(cab)]))
            corpo.append(f"<tr>{tds}</tr>")
        return (f'<div class="tabela"><table>\n<thead><tr>{th}</tr></thead>\n'
                f'<tbody>\n' + "\n".join(corpo) + "\n</tbody>\n</table></div>")

    def _lista(self, linhas, num) -> str:
        """Lista com um nível de aninhamento (itens com 2+ espaços) e parágrafos de continuação."""
        itens = []  # {"partes": [(texto, linha)], "ordenada": bool, "sub": [...]}
        branco = False
        for k, linha in enumerate(linhas):
            n = num + k
            if not linha.strip():
                branco = True
                continue
            m = _ITEM.match(linha)
            if m and not m.group(1):
                itens.append({"partes": [[m.group(4), n]], "ordenada": m.group(3) is not None, "numero": m.group(3), "sub": []})
            elif m and itens:
                if len(m.group(1)) > 3:
                    self.doc.erros.append(f"linha {n}: lista com mais de um nível de aninhamento")
                itens[-1]["sub"].append([m.group(4), n, m.group(3) is not None])
            elif itens:
                alvo = itens[-1]["sub"][-1] if itens[-1]["sub"] and not branco else None
                if alvo:
                    alvo[0] += " " + linha.strip()
                elif branco:
                    itens[-1]["partes"].append([linha.strip(), n])  # novo parágrafo no item
                else:
                    itens[-1]["partes"][-1][0] += " " + linha.strip()
            branco = False

        def tag(ordenada):
            return "ol" if ordenada else "ul"

        externa = tag(itens[0]["ordenada"]) if itens else "ul"
        # lista numerada que continua depois de um bloco de código: começa no número escrito
        inicio = int(itens[0]["numero"]) if externa == "ol" else 1
        partes = [f"<{externa}>" if inicio == 1 else f'<{externa} start="{inicio}">']
        for item in itens:
            if len(item["partes"]) == 1:
                corpo = self.inline(*item["partes"][0])
            else:
                corpo = "".join(f"<p>{self.inline(t, n)}</p>" for t, n in item["partes"])
            sub = ""
            if item["sub"]:
                t_sub = tag(item["sub"][0][2])
                sub = (f"<{t_sub}>" + "".join(f"<li>{self.inline(t, n)}</li>" for t, n, _ in item["sub"])
                       + f"</{t_sub}>")
            partes.append(f"<li>{corpo}{sub}</li>")
        partes.append(f"</{externa}>")
        return "".join(partes)


def converter(texto: str, idioma: str = "pt-BR") -> Documento:
    """Converte o corpo Markdown (sem frontmatter) em HTML seguro."""
    c = _Conversor(idioma)
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    linhas = [re.sub(r"^\t+", lambda m: "  " * len(m.group(0)), x) for x in texto.split("\n")]
    c.doc.html = c.blocos(linhas)
    return c.doc
