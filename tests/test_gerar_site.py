"""Gerador do site (scripts/gerar_site.py) — site-e-guias T2: CA-1, CA-2, CA-3, CA-5, CA-10."""
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ_REPO, "scripts"))

import gerar_site  # noqa: E402

SCRIPT = os.path.join(RAIZ_REPO, "scripts", "gerar_site.py")


def pagina(titulo="T", secao="Guias", ordem=1, tipo="guia", corpo="Texto."):
    return (f"---\ntitulo: {titulo}\ndescricao: Descrição de {titulo}\nsecao: {secao}\n"
            f"ordem: {ordem}\ntipo: {tipo}\n---\n{corpo}\n")


PRINCIPIO_PT = ("## O que é\n\nx\n\n## Por que no dev-flow\n\nx\n\n## Quando não aplicar\n\nx\n\n"
                "## Onde o fluxo garante\n\nVer [guard](" + gerar_site.REPO_URL + "plugins/guard.py).\n")
PRINCIPIO_EN = ("## What it is\n\nx\n\n## Why dev-flow does it\n\nx\n\n## When not to apply\n\nx\n\n"
                "## Where the flow enforces it\n\nSee [guard](" + gerar_site.REPO_URL + "plugins/guard.py).\n")


class ArvoreSite:
    """Raiz temporária com docs/site (tema real do repositório) e páginas de teste."""

    def __init__(self):
        self.raiz = tempfile.mkdtemp(prefix="site-")
        shutil.copytree(os.path.join(RAIZ_REPO, "docs", "site", "tema"),
                        os.path.join(self.raiz, "docs", "site", "tema"))
        self.escrever("pt-BR", "index", pagina("Início", "Comece", 0, "pagina"))
        self.escrever("en", "index", pagina("Home", "Start", 0, "pagina"))

    def escrever(self, idioma, caminho, texto):
        destino = os.path.join(self.raiz, "docs", "site", "conteudo", idioma, *caminho.split("/")) + ".md"
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with open(destino, "w", encoding="utf-8") as f:
            f.write(texto)

    def par(self, caminho, pt, en):
        self.escrever("pt-BR", caminho, pt)
        self.escrever("en", caminho, en)

    def rodar(self, *args):
        """(código, stdout, stderr) chamando main() em processo."""
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            codigo = gerar_site.main(["--raiz", self.raiz, *args])
        return codigo, out.getvalue(), err.getvalue()

    def gerar(self):
        g = gerar_site.Gerador(self.raiz)
        return g, g.gerar()

    def limpar(self):
        shutil.rmtree(self.raiz, ignore_errors=True)


class TestGerarSite(unittest.TestCase):
    def setUp(self):
        self.a = ArvoreSite()
        self.addCleanup(self.a.limpar)

    def test_gera_com_python_isolado(self):  # CA-1
        self.a.par("guias/ciclo", pagina("Ciclo"), pagina("Cycle"))
        saida = os.path.join(self.a.raiz, "out")
        r = subprocess.run([sys.executable, "-I", SCRIPT, "--raiz", self.a.raiz, "--saida", saida],
                           capture_output=True, text=True)
        self.assertEqual(0, r.returncode, r.stderr)
        for arq in ("index.html", "pt-BR/index.html", "en/index.html", "pt-BR/guias/ciclo.html",
                    "en/guias/ciclo.html", "tema/estilo.css", "tema/site.js", "tema/idioma.js"):
            self.assertTrue(os.path.isfile(os.path.join(saida, *arq.split("/"))), arq)
        self.assertFalse(os.path.exists(os.path.join(saida, "tema", "pagina.html")))

    def test_check_nao_grava(self):  # CA-2
        codigo, out, err = self.a.rodar("--check")
        self.assertEqual(0, codigo, err)
        self.assertIn("ok:", out)
        self.assertFalse(os.path.exists(os.path.join(self.a.raiz, "_site")))

    def test_pasta_de_saida_ignorada_pelo_git(self):  # CA-2
        if not shutil.which("git") or not os.path.isdir(os.path.join(RAIZ_REPO, ".git")):
            self.skipTest("sem git ou fora de um clone")
        r = subprocess.run(["git", "check-ignore", "-q", "_site/index.html"], cwd=RAIZ_REPO)
        self.assertEqual(0, r.returncode)

    def test_pagina_sem_traducao_e_erro(self):  # CA-3
        self.a.escrever("pt-BR", "principios/solid", pagina("SOLID"))
        codigo, _, err = self.a.rodar("--check")
        self.assertEqual(1, codigo)
        self.assertIn("docs/site/conteudo/en/principios/solid.md", err)
        self.a.escrever("en", "so-en", pagina("Only"))
        _, _, err = self.a.rodar("--check")
        self.assertIn("docs/site/conteudo/pt-BR/so-en.md", err)

    def test_link_interno_quebrado_nomeia_origem_e_destino(self):  # CA-5
        self.a.par("guias/a", pagina(corpo="[b](b.md) e [c](../index.md#nao-existe)"), pagina())
        codigo, _, err = self.a.rodar("--check")
        self.assertEqual(1, codigo)
        self.assertIn("docs/site/conteudo/pt-BR/guias/a.md: link quebrado: b.html", err)
        self.assertIn("pt-BR/guias/b.html", err)
        self.assertIn("link para seção inexistente: ../index.html#nao-existe", err)

    def test_link_interno_valido_com_secao(self):  # CA-5
        self.a.par("guias/a", pagina(corpo="## Passo um\n\n[aqui](#passo-um)"), pagina())
        self.a.par("guias/b", pagina(corpo="[a](a.md#passo-um)"), pagina())
        codigo, _, err = self.a.rodar("--check")
        self.assertEqual(0, codigo, err)

    def test_principio_exige_secoes_e_link_para_o_repositorio(self):  # CA-10
        self.a.par("principios/x", pagina(tipo="principio", corpo="## O que é\n\nx"),
                   pagina(tipo="principio", corpo=PRINCIPIO_EN))
        codigo, _, err = self.a.rodar("--check")
        self.assertEqual(1, codigo)
        self.assertIn("princípio sem a seção '## Quando não aplicar'", err)
        self.assertIn("princípio sem link para arquivo do repositório", err)
        self.assertIn("link para arquivo inexistente no repositório: plugins/guard.py", err)

    def test_principio_completo_passa(self):  # CA-10
        os.makedirs(os.path.join(self.a.raiz, "plugins"))
        open(os.path.join(self.a.raiz, "plugins", "guard.py"), "w").close()
        self.a.par("principios/x", pagina(tipo="principio", corpo=PRINCIPIO_PT),
                   pagina(tipo="principio", corpo=PRINCIPIO_EN))
        codigo, _, err = self.a.rodar("--check")
        self.assertEqual(0, codigo, err)

    def test_frontmatter_invalido(self):
        self.a.par("a", "sem frontmatter", "---\ntitulo: A\n---\nx")
        self.a.par("b", pagina().replace("ordem: 1", "ordem: um"), pagina().replace("tipo: guia", "tipo: blog"))
        _, _, err = self.a.rodar("--check")
        self.assertIn("pt-BR/a.md: sem frontmatter", err)
        self.assertIn("en/a.md: frontmatter sem 'descricao'", err)
        self.assertIn("'ordem' deve ser inteiro", err)
        self.assertIn("'tipo' deve ser um de", err)

    def test_menu_troca_de_idioma_e_raiz_relativa(self):  # RF-11
        self.a.par("guias/fundo/b", pagina("B", ordem=2), pagina("B-en", ordem=2))
        self.a.par("guias/a", pagina("A", ordem=1), pagina("A-en", ordem=1))
        _, arquivos = self.a.gerar()
        b = arquivos["pt-BR/guias/fundo/b.html"].decode()
        self.assertIn('href="../../../tema/estilo.css"', b)
        self.assertIn('href="../../../en/guias/fundo/b.html" hreflang="en"', b)
        self.assertIn('<a href="b.html" aria-current="page">B</a>', b)
        self.assertLess(b.index(">Comece<"), b.index(">Guias<"))
        self.assertLess(b.index(">A<"), b.index(">B<"))

    def test_saida_sem_script_inline_style_ou_on(self):
        _, arquivos = self.a.gerar()
        for nome, dados in arquivos.items():
            if nome.endswith(".html"):
                for regex, motivo in gerar_site._INSEGURO:
                    self.assertIsNone(regex.search(dados.decode()), f"{nome}: {motivo}")

    def test_modelo_inseguro_e_erro(self):
        modelo = os.path.join(self.a.raiz, "docs", "site", "tema", "pagina.html")
        with open(modelo, encoding="utf-8") as f:
            texto = f.read()
        with open(modelo, "w", encoding="utf-8") as f:
            f.write(texto.replace("</head>", '<script>alert(1)</script><p style="x"></p></head>'))
        _, _, err = self.a.rodar("--check")
        self.assertIn("HTML gerado com script inline", err)
        self.assertIn("HTML gerado com atributo style=", err)

    def test_so_extensoes_permitidas_e_sem_symlink(self):
        tema = os.path.join(self.a.raiz, "docs", "site", "tema")
        open(os.path.join(tema, "notas.md"), "w").close()
        try:
            os.symlink(os.path.join(tema, "estilo.css"), os.path.join(tema, "segredo.css"))
        except (OSError, NotImplementedError):
            self.skipTest("sistema sem link simbólico")
        g, arquivos = self.a.gerar()
        self.assertNotIn("tema/notas.md", arquivos)
        self.assertNotIn("tema/segredo.css", arquivos)
        self.assertTrue(any("link simbólico" in e for e in g.erros))

    def test_gravar_recusa_a_raiz_e_ancestral(self):
        with self.assertRaises(SystemExit):
            gerar_site.gravar({}, self.a.raiz, self.a.raiz)
        with self.assertRaises(SystemExit):
            gerar_site.gravar({}, os.path.dirname(self.a.raiz), self.a.raiz)

    def test_gravar_nao_apaga_pasta_com_dados(self):
        docs = os.path.join(self.a.raiz, "docs")
        with self.assertRaises(SystemExit):
            gerar_site.gravar({"a.html": b"x"}, docs, self.a.raiz)
        self.assertTrue(os.path.isdir(os.path.join(docs, "site", "conteudo")))

    def test_gravar_regrava_pasta_gerada_antes(self):
        saida = os.path.join(self.a.raiz, "out")
        gerar_site.gravar({"velho.html": b"v"}, saida, self.a.raiz)
        gerar_site.gravar({"novo.html": b"n"}, saida, self.a.raiz)
        self.assertEqual(sorted([gerar_site.MARCADOR, "novo.html"]), sorted(os.listdir(saida)))

    def test_saida_gravada_igual_ao_check_e_deterministica(self):
        _, um = self.a.gerar()
        _, dois = self.a.gerar()
        self.assertEqual(um, dois)
        saida = os.path.join(self.a.raiz, "out")
        self.assertEqual(0, self.a.rodar("--saida", saida)[0])
        for nome, dados in um.items():
            with open(os.path.join(saida, *nome.split("/")), "rb") as f:
                self.assertEqual(dados, f.read(), nome)

    def test_texto_com_style_e_on_nao_e_falso_positivo(self):
        self.a.par("a", pagina(corpo="onde = 1 e style = 2\n\n```ini\nonload = x\n```"), pagina())
        codigo, _, err = self.a.rodar("--check")
        self.assertEqual(0, codigo, err)

    def test_ancora_na_mesma_pagina_e_conferida(self):  # CA-5
        self.a.par("a", pagina(corpo="## O que é\n\n[ok](#o-que-e) [x](#nao-existe) [y](#o-que-é)"), pagina())
        _, _, err = self.a.rodar("--check")
        self.assertIn("link para seção inexistente: #nao-existe", err)
        self.assertIn("link para seção inexistente: #o-que-é", err)
        self.assertNotIn("#o-que-e)", err)
        self.assertEqual(2, err.count("seção inexistente"))

    def test_link_com_consulta(self):  # CA-5
        self.a.par("a", pagina(corpo="[b](b.md?x=1)"), pagina())
        self.a.par("b", pagina(), pagina())
        self.assertEqual(0, self.a.rodar("--check")[0])

    def test_link_quebrado_aparece_uma_vez(self):
        self.a.par("a", pagina(corpo="[b](b.md)"), pagina())
        _, _, err = self.a.rodar("--check")
        self.assertEqual(1, err.count("link quebrado"))
        self.assertNotIn("referência a arquivo que o site não tem", err)

    def test_principio_nao_aceita_caminho_fora_do_repositorio(self):  # CA-10
        corpo = PRINCIPIO_PT.replace("plugins/guard.py", "../../../../etc/hostname")
        self.a.par("principios/x", pagina(tipo="principio", corpo=corpo),
                   pagina(tipo="principio", corpo=PRINCIPIO_EN))
        _, _, err = self.a.rodar("--check")
        self.assertIn("arquivo inexistente no repositório: ../../../../etc/hostname", err)

    def test_principio_aceita_pasta_e_caminho_com_espaco(self):  # CA-10
        os.makedirs(os.path.join(self.a.raiz, "plugins", "com espaco"))
        pasta = gerar_site.REPO_URL.replace("/blob/", "/tree/") + "plugins/com%20espaco"
        self.a.par("principios/x",
                   pagina(tipo="principio", corpo=PRINCIPIO_PT.replace(gerar_site.REPO_URL + "plugins/guard.py", pasta)),
                   pagina(tipo="principio", corpo=PRINCIPIO_EN.replace(gerar_site.REPO_URL + "plugins/guard.py", pasta)))
        codigo, _, err = self.a.rodar("--check")
        self.assertEqual(0, codigo, err)

    def test_conteudo_por_link_simbolico_nao_e_lido(self):
        alvo = os.path.join(self.a.raiz, "fora.md")
        with open(alvo, "w", encoding="utf-8") as f:
            f.write(pagina())
        destino = os.path.join(self.a.raiz, "docs", "site", "conteudo", "pt-BR", "x.md")
        try:
            os.symlink(alvo, destino)
        except (OSError, NotImplementedError):
            self.skipTest("sistema sem link simbólico")
        self.a.escrever("en", "x", pagina())
        _, _, err = self.a.rodar("--check")
        self.assertIn("pt-BR/x.md: link simbólico não é lido", err)

    def test_modelo_com_marcador_desconhecido_e_erro(self):
        modelo = os.path.join(self.a.raiz, "docs", "site", "tema", "pagina.html")
        with open(modelo, "a", encoding="utf-8") as f:
            f.write("$desconhecido")
        codigo, _, err = self.a.rodar("--check")
        self.assertEqual(1, codigo)
        self.assertIn("pagina.html: marcador inválido no modelo", err)

    def test_pagina_inicial_ausente(self):
        os.remove(os.path.join(self.a.raiz, "docs", "site", "conteudo", "pt-BR", "index.md"))
        os.remove(os.path.join(self.a.raiz, "docs", "site", "conteudo", "en", "index.md"))
        _, _, err = self.a.rodar("--check")
        self.assertIn("pt-BR/index.md: página inicial ausente", err)

    def test_uso_invalido_sai_com_2(self):
        r = subprocess.run([sys.executable, "-I", SCRIPT, "--nao-existe"], capture_output=True, text=True)
        self.assertEqual(2, r.returncode)

    def test_frontmatter_com_aspas_e_comentario(self):
        campos, corpo = gerar_site.ler_frontmatter('---\n# nota\ntitulo: "A: b"\n---\ncorpo')
        self.assertEqual({"titulo": "A: b"}, campos)
        self.assertEqual("corpo", corpo)

    def test_frontmatter_vazio_fechamento_estrito_e_chave_repetida(self):
        self.assertEqual(({}, "x"), gerar_site.ler_frontmatter("---\n---\nx"))
        self.assertIsNone(gerar_site.ler_frontmatter("---\na: 1\n---abc\nx")[0])
        with self.assertRaises(ValueError):
            gerar_site.ler_frontmatter("---\na: 1\na: 2\n---\n")

    def test_arquivo_com_bom(self):
        self.a.par("a", "\ufeff" + pagina(), pagina())
        self.assertEqual(0, self.a.rodar("--check")[0])


class TestSiteDoRepositorio(unittest.TestCase):
    def test_conteudo_real_passa_no_check(self):  # CA-1, CA-2
        g = gerar_site.Gerador(RAIZ_REPO)
        g.gerar()
        self.assertEqual([], g.erros)


if __name__ == "__main__":
    unittest.main()
