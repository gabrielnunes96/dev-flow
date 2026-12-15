"""Gerador do site (scripts/gerar_site.py) — site-e-guias T2 (CA-1, CA-2, CA-3, CA-5, CA-10) e T3 (CA-4, CA-6, CA-7)."""
import html
import io
import json
import re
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


CATALOGO_MINIMO = {
    "fluxo": "Core.", "fluxo/skill/task": "Runs a task.", "fluxo/agente/revisor": "Reviews.",
    "perfil/nome": "Project name.", "perfil/git": "Git policy.",
}


class ArvoreSite:
    """Raiz temporária com docs/site (tema real do repositório), páginas de teste e um marketplace mínimo."""

    def __init__(self):
        self.raiz = tempfile.mkdtemp(prefix="site-")
        shutil.copytree(os.path.join(RAIZ_REPO, "docs", "site", "tema"),
                        os.path.join(self.raiz, "docs", "site", "tema"))
        self.escrever("pt-BR", "index", pagina("Início", "Comece", 0, "pagina"))
        self.escrever("en", "index", pagina("Home", "Start", 0, "pagina"))
        self.json(".claude-plugin/marketplace.json", {"plugins": [
            {"name": "fluxo", "source": "./plugins/fluxo", "description": "Núcleo.", "version": "1.2.3"}]})
        self.arquivo("plugins/fluxo/skills/task/SKILL.md",
                     '---\nname: task\ndescription: Executa uma tarefa.\nargument-hint: "[id]"\n---\n')
        self.arquivo("plugins/fluxo/agents/revisor.md", "---\nname: revisor\ndescription: Revisa.\nmodel: sonnet\n---\n")
        self.json("plugins/fluxo/schema/projeto.schema.json", {"required": ["nome"], "properties": {
            "nome": {"type": "string", "description": "Nome."},
            "git": {"type": "object", "properties": {"push": {"enum": ["humano", "permitido"]}}}}})
        self.json("docs/site/grupos.json", {"fluxo": "nucleo"})
        self.json("docs/site/conteudo/en/catalogo.json", CATALOGO_MINIMO)

    def arquivo(self, rel, texto):
        destino = os.path.join(self.raiz, *rel.split("/"))
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with open(destino, "w", encoding="utf-8") as f:
            f.write(texto)

    def json(self, rel, dados):
        self.arquivo(rel, json.dumps(dados, ensure_ascii=False))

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


class TestCatalogoEPerfil(unittest.TestCase):
    def setUp(self):
        self.a = ArvoreSite()
        self.addCleanup(self.a.limpar)

    def test_catalogo_e_perfil_nos_dois_idiomas(self):  # CA-6, CA-7 (fixture)
        g, arquivos = self.a.gerar()
        self.assertEqual([], g.erros)
        pt, en = arquivos["pt-BR/catalogo.html"].decode(), arquivos["en/catalogo.html"].decode()
        self.assertIn('<h3 id="fluxo">fluxo <span class="versao">versão 1.2.3</span></h3>', pt)
        self.assertIn('<h3 id="fluxo">fluxo <span class="versao">version 1.2.3</span></h3>', en)
        self.assertIn('<code>/fluxo:task</code> <span class="dica">[id]</span></dt><dd>Executa uma tarefa.</dd>', pt)
        self.assertIn("<dd>Runs a task.</dd>", en)
        self.assertIn('<code>fluxo:revisor</code> <span class="modelo">model: sonnet</span></dt><dd>Reviews.</dd>', en)
        perfil_en = arquivos["en/perfil.html"].decode()
        self.assertIn('<h2 id="nome"><code>nome</code></h2><p class="tipo">Type: <code>string</code> · required</p>',
                      perfil_en)
        self.assertIn("<p>Git policy.</p>", perfil_en)
        self.assertIn('<td><code>push</code></td><td><code class="opcoes">humano | permitido</code></td>', perfil_en)
        self.assertIn('<a href="perfil.html">Profile reference</a>', arquivos["en/index.html"].decode())

    def test_plugin_sem_traducao_e_erro_nomeando_o_plugin(self):  # CA-4
        self.a.json(".claude-plugin/marketplace.json", {"plugins": [
            {"name": "fluxo", "source": "./plugins/fluxo", "description": "N.", "version": "1"},
            {"name": "novo", "source": "./plugins/novo", "description": "Novo.", "version": "0.1.0"}]})
        self.a.arquivo("plugins/novo/skills/x/SKILL.md", "---\nname: x\ndescription: X.\n---\n")
        self.a.json("docs/site/grupos.json", {"fluxo": "nucleo", "novo": "extra"})
        codigo, _, err = self.a.rodar("--check")
        self.assertEqual(1, codigo)
        self.assertIn("catalogo.json: falta a tradução de 'novo'", err)
        self.assertIn("falta a tradução de 'novo/skill/x'", err)

    def test_traducao_sobrando_ou_vazia_e_erro(self):  # CA-4
        self.a.json("docs/site/conteudo/en/catalogo.json", {**CATALOGO_MINIMO, "velho": "Gone.", "perfil/nome": " "})
        _, _, err = self.a.rodar("--check")
        self.assertIn("tradução sem item correspondente: 'velho'", err)
        self.assertIn("tradução vazia: 'perfil/nome'", err)

    def test_grupo_ausente_ou_sobrando_e_erro(self):
        self.a.json("docs/site/grupos.json", {"outro": "extra"})
        _, _, err = self.a.rodar("--check")
        self.assertIn("grupos.json: plugin fluxo sem grupo válido", err)
        self.assertIn("grupo para plugin que não está no marketplace: outro", err)

    def test_skill_sem_descricao_e_source_fora_de_plugins(self):
        self.a.arquivo("plugins/fluxo/skills/task/SKILL.md", "---\nname: task\n---\n")
        self.a.json(".claude-plugin/marketplace.json", {"plugins": [
            {"name": "fluxo", "source": "./plugins/fluxo", "description": "N.", "version": "1"},
            {"name": "fora", "source": "../fora", "description": "F.", "version": "1"}]})
        _, _, err = self.a.rodar("--check")
        self.assertIn("plugins/fluxo/skills/task/SKILL.md: frontmatter sem 'description'", err)
        self.assertIn("plugin fora: source fora de plugins/ ou inexistente", err)

    def test_descricao_com_html_e_escapada(self):
        self.a.json(".claude-plugin/marketplace.json", {"plugins": [
            {"name": "fluxo", "source": "./plugins/fluxo", "description": "<img src=x onerror=alert(1)>", "version": "1"}]})
        g, arquivos = self.a.gerar()
        self.assertEqual([], g.erros)
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", arquivos["pt-BR/catalogo.html"].decode())

    def test_conteudo_nao_pode_usar_caminho_gerado(self):
        self.a.par("catalogo", pagina(), pagina())
        _, _, err = self.a.rodar("--check")
        self.assertIn("pt-BR/catalogo.md: o caminho 'catalogo' é de página gerada", err)

    def test_marketplace_malformado_e_erro_sem_excecao(self):
        self.a.json(".claude-plugin/marketplace.json", {"plugins": [
            "texto", {"name": "fluxo", "source": "./plugins/fluxo", "description": "N.", "version": "1"},
            {"name": "fluxo", "source": "./plugins/fluxo", "description": "N.", "version": "1"}]})
        self.a.json("docs/site/grupos.json", {"fluxo": ["nucleo"]})
        codigo, _, err = self.a.rodar("--check")
        self.assertEqual(1, codigo)
        self.assertIn("item de plugins inválido", err)
        self.assertIn("plugin duplicado: fluxo", err)
        self.assertIn("plugin fluxo sem grupo válido", err)

    def test_marketplace_ausente_e_erro(self):
        os.remove(os.path.join(self.a.raiz, ".claude-plugin", "marketplace.json"))
        codigo, _, err = self.a.rodar("--check")
        self.assertEqual(1, codigo)
        self.assertIn(".claude-plugin/marketplace.json: arquivo ausente", err)


def caixa(tipo, corpo=b""):
    return (8 + len(corpo)).to_bytes(4, "big") + tipo + corpo


JPEG_LIMPO = bytes.fromhex("ffd8ffdb0004") + b"\x00" * 2 + bytes.fromhex("ffda000200ffd9")
JPEG_EXIF = bytes.fromhex("ffd8ffe1000a") + b"Exif\x00\x00\x00\x00" + bytes.fromhex("ffda000200ffd9")


class TestHomeEMidia(unittest.TestCase):  # CA-8, CA-16 (peso)
    def setUp(self):
        self.a = ArvoreSite()
        self.addCleanup(self.a.limpar)

    def midia(self, nome, dados):
        destino = os.path.join(self.a.raiz, "docs", "site", "midia", nome)
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with open(destino, "wb") as f:
            f.write(dados)

    def test_sem_video_a_home_nao_tem_video(self):
        g, arquivos = self.a.gerar()
        self.assertEqual([], g.erros)
        for idioma in gerar_site.IDIOMAS:
            home = arquivos[f"{idioma}/index.html"].decode()
            self.assertIn('<div class="home">', home)
            self.assertNotIn("<video", home)
            self.assertNotIn("midia/", home)

    def test_com_video_tem_poster_preload_none_e_legenda(self):
        self.midia("apresentacao.mp4", b"\x00\x00\x00\x18ftypmp42")
        self.midia("apresentacao.jpg", JPEG_LIMPO)
        self.midia("apresentacao.pt-BR.vtt", b"WEBVTT\n")
        g, arquivos = self.a.gerar()
        self.assertEqual([], g.erros)
        home = arquivos["en/index.html"].decode()
        self.assertIn('preload="none"', home)
        self.assertIn('poster="../midia/apresentacao.jpg"', home)
        self.assertIn('<source src="../midia/apresentacao.mp4" type="video/mp4">', home)
        self.assertIn('srclang="pt-BR" label="Portuguese"', home)
        self.assertNotIn("<video", arquivos["en/catalogo.html"].decode())

    def test_midia_com_metadados_ou_grande_e_erro(self):
        self.midia("foto.jpg", JPEG_EXIF)
        self.midia("img.png", b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x05tEXtAutor")
        self.midia("gps.mp4", caixa(b"moov", caixa(b"udta", caixa(b"\xa9xyz", b"+12.3-45.6/"))))
        original = gerar_site.TETO_MIDIA
        gerar_site.TETO_MIDIA = 10
        self.addCleanup(setattr, gerar_site, "TETO_MIDIA", original)
        self.midia("grande.vtt", b"WEBVTT\n" + b"x" * 20)
        g, arquivos = self.a.gerar()
        erros = "\n".join(g.erros)
        self.assertIn("midia/foto.jpg: JPEG com metadados", erros)
        self.assertIn("midia/img.png: PNG com metadados", erros)
        self.assertIn("midia/gps.mp4: vídeo com metadados (©xyz)", erros)
        self.assertIn("midia/grande.vtt: mídia com", erros)
        self.assertNotIn("midia/foto.jpg", arquivos)

    def test_estrutura_da_home(self):  # RF-5
        corpo = ("Proposta.\n\n[Começar](a.md) [Plugins](b.md)\n\n## Fluxo\n\n1. **Funcional** — regras. **Você aprova.**\n"
                 "2. **PR** — pronto.\n\n## Atalhos\n\n- [A](a.md): primeiro.\n")
        self.a.par("index", pagina("Início", "Comece", 0, "pagina", corpo), pagina("Home", "Start", 0, "pagina"))
        self.a.par("a", pagina(), pagina())
        self.a.par("b", pagina(), pagina())
        g, arquivos = self.a.gerar()
        self.assertEqual([], g.erros)
        home = arquivos["pt-BR/index.html"].decode()
        self.assertIn('<section class="heroi"><p class="proposta">Proposta.</p><p class="acoes">'
                      '<a class="botao botao-primario" href="a.html">Começar</a> <a class="botao" href="b.html">Plugins</a>',
                      home)
        self.assertIn('<li class="passo aprovacao"><span class="passo-nome">Funcional</span><span class="passo-desc">'
                      'regras.</span><span class="selo">Você aprova.</span></li>', home)
        self.assertIn('<li class="passo"><span class="passo-nome">PR</span><span class="passo-desc">pronto.</span></li>', home)
        self.assertIn('<section class="fluxo" aria-labelledby="fluxo">', home)
        self.assertIn('<a href="a.html"><span class="atalho-titulo">A</span><span class="atalho-desc">primeiro.</span></a>',
                      home)

    def test_chamada_troca_o_titulo_grande_e_nao_o_menu(self):
        fonte = pagina("Início", "Comece", 0, "pagina").replace("---\n", "---\nchamada: Da demanda ao PR\n", 1)
        self.a.par("index", fonte, pagina("Home", "Start", 0, "pagina"))
        g, arquivos = self.a.gerar()
        self.assertEqual([], g.erros)
        home = arquivos["pt-BR/index.html"].decode()
        self.assertIn("<h1>Da demanda ao PR</h1>", home)
        self.assertIn("<title>Da demanda ao PR · ", home)
        self.assertIn(">Início</a>", home)
        self.assertIn("<h1>Home</h1>", arquivos["en/index.html"].decode())

    def test_jpeg_percorre_segmentos(self):
        self.assertFalse(gerar_site._jpeg_tem_metadados(JPEG_LIMPO))
        self.assertTrue(gerar_site._jpeg_tem_metadados(JPEG_EXIF))
        self.assertTrue(gerar_site._jpeg_tem_metadados(b"\xff\xd8\xff\xff\xe1\x00\x04Ex\xff\xda\x00\x02"))  # preenchimento
        self.assertTrue(gerar_site._jpeg_tem_metadados(b"\xff\xd8\xff\xfe\x00\x06nome\xff\xda\x00\x02"))  # comentário
        self.assertTrue(gerar_site._jpeg_tem_metadados(b"nao e jpeg"))
        self.assertTrue(gerar_site._jpeg_tem_metadados(b"\xff\xd8\xff\xdb\x00\x00"))  # tamanho 0: termina, suspeito

    def test_png_percorre_chunks(self):
        def chunk(tipo, dados=b""):
            return len(dados).to_bytes(4, "big") + tipo + dados + b"\x00" * 4
        assinatura = b"\x89PNG\r\n\x1a\n"
        limpo = assinatura + chunk(b"IHDR", b"x" * 13) + chunk(b"IDAT", b"..tEXt..eXIf..") + chunk(b"IEND")
        self.assertFalse(gerar_site._png_tem_metadados(limpo))
        self.assertTrue(gerar_site._png_tem_metadados(assinatura + chunk(b"tEXt", b"Autor") + chunk(b"IEND")))

    def test_mp4_olha_so_a_arvore_de_caixas(self):
        ferramenta = caixa(b"moov", caixa(b"udta", caixa(b"meta", b"\x00" * 4 + caixa(b"ilst", caixa(b"\xa9too", b"Lavf")))))
        self.assertEqual([], gerar_site._mp4_metadados(caixa(b"ftyp", b"isom") + ferramenta + caixa(b"mdat", b"\xa9xyz" * 50)))
        autor = caixa(b"moov", caixa(b"udta", caixa(b"meta", b"\x00" * 4 + caixa(b"ilst", caixa(b"\xa9ART", b"Fulano")))))
        self.assertEqual(["©ART"], gerar_site._mp4_metadados(autor))
        self.assertEqual(["XMP"], gerar_site._mp4_metadados(caixa(b"uuid", b"\x00" * 16 + b"<x:xmpmeta>")))
        self.assertEqual(["keys"], gerar_site._mp4_metadados(
            caixa(b"moov", caixa(b"meta", b"\x00" * 4 + caixa(b"keys", b"com.apple.quicktime.location.ISO6709")))))

    def test_home_fora_da_convencao_nao_perde_conteudo(self):
        corpo = ("Proposta.\n\nTexto com [link](a.md) no meio.\n\n- solto\n\n## Fluxo\n\n1. **A** — x\n   - sub\n"
                 "2. **B** — y\n")
        self.a.par("index", pagina("Início", "Comece", 0, "pagina", corpo), pagina("Home", "Start", 0, "pagina"))
        self.a.par("a", pagina(), pagina())
        g, arquivos = self.a.gerar()
        self.assertEqual([], g.erros)
        home = arquivos["pt-BR/index.html"].decode()
        self.assertIn("Texto com", home)
        self.assertIn("<li>solto</li>", home)
        self.assertIn("<li>sub</li>", home)
        self.assertNotIn("passos", home)  # lista aninhada fica como está
        self.assertNotIn('class="acoes"', home)


@unittest.skipUnless(shutil.which("git"), "sem git")
class TestChangelog(unittest.TestCase):  # CA-13
    EMAIL = "autora@exemplo.invalid"

    def setUp(self):
        self.a = ArvoreSite()
        self.addCleanup(self.a.limpar)
        self.git("init", "-q", "-b", "main")
        for data, versao, desc, assunto in [
                ("2026-01-02T23:30:00-03:00", "1.0.0", "N.", "Publica o fluxo 1.0.0"),
                ("2026-02-03T10:00:00+00:00", "1.0.0", "Núcleo.", "Ajusta a descrição sem subir versão"),
                ("2026-03-04T10:00:00+00:00", "1.1.0", "Núcleo.", "Publica o fluxo 1.1.0 <b>")]:
            self.a.json(".claude-plugin/marketplace.json", {"plugins": [
                {"name": "fluxo", "source": "./plugins/fluxo", "description": desc, "version": versao}]})
            self.git("add", "-A")
            self.git("commit", "-q", "-m", assunto, env={"GIT_AUTHOR_DATE": data, "GIT_COMMITTER_DATE": data})

    def git(self, *args, env=None, cwd=None):
        ambiente = {**os.environ, "GIT_AUTHOR_NAME": "Autora", "GIT_AUTHOR_EMAIL": self.EMAIL,
                    "GIT_COMMITTER_NAME": "Autora", "GIT_COMMITTER_EMAIL": self.EMAIL, "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_CONFIG_NOSYSTEM": "1", **(env or {})}
        subprocess.run(["git", *args], cwd=cwd or self.a.raiz, env=ambiente, check=True, capture_output=True)

    def test_lista_versoes_com_data_utc_e_assunto_sem_email(self):
        g, arquivos = self.a.gerar()
        self.assertEqual([], g.erros)
        self.assertEqual([], g.avisos)
        self.assertEqual(["1.1.0", "1.0.0"], [v[0] for v in g.historico()["fluxo"]])
        texto = arquivos["pt-BR/changelog.html"].decode()
        self.assertIn('<time datetime="2026-03-04">2026-03-04</time> · <span>Publica o fluxo 1.1.0 &lt;b&gt;</span>', texto)
        self.assertIn('<time datetime="2026-01-03">', texto)  # 23:30 em -03:00 é dia 3 em UTC
        self.assertNotIn("Ajusta a descrição", texto)  # sem mudança de versão não entra
        self.assertLess(texto.index("1.1.0"), texto.index("1.0.0"))
        for nome, dados in arquivos.items():
            self.assertNotIn(self.EMAIL, dados.decode("utf-8", "replace"), nome)
        self.assertIn('<span lang="pt-BR">Publica o fluxo 1.1.0', arquivos["en/changelog.html"].decode())

    def test_clone_raso_degrada_sem_reprovar(self):
        clone = os.path.join(self.a.raiz, "..", os.path.basename(self.a.raiz) + "-raso")
        self.addCleanup(shutil.rmtree, clone, True)
        self.git("clone", "-q", "--depth", "1", "file://" + self.a.raiz, clone, cwd=os.path.dirname(self.a.raiz))
        shutil.copytree(os.path.join(self.a.raiz, "docs"), os.path.join(clone, "docs"), dirs_exist_ok=True)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            codigo = gerar_site.main(["--raiz", clone, "--check"])
        self.assertEqual(0, codigo, err.getvalue())
        self.assertIn("aviso: changelog: histórico do git indisponível", err.getvalue())
        g = gerar_site.Gerador(clone)
        texto = g.gerar()["pt-BR/changelog.html"].decode()
        self.assertIn("só as versões atuais", texto)
        self.assertIn('<span class="versao">1.1.0</span> · versão atual', texto)

    def test_commit_com_json_estranho_e_determinismo(self):
        for conteudo, msg in [("{nao é json", "quebra"), ('{"plugins": null}', "nulo")]:
            self.a.arquivo(".claude-plugin/marketplace.json", conteudo)
            self.git("add", "-A")
            self.git("commit", "-q", "-m", msg)
        self.a.json(".claude-plugin/marketplace.json", {"plugins": [
            {"name": "fluxo", "source": "./plugins/fluxo", "description": "N.", "version": "1.2.0"}]})
        g, um = self.a.gerar()
        self.assertEqual([], g.erros)
        texto = um["pt-BR/changelog.html"].decode()
        self.assertIn('<span class="versao">1.2.0</span> · versão atual', texto)  # bump ainda sem commit
        self.assertIn("Publica o fluxo 1.1.0", texto)
        self.assertEqual(um, gerar_site.Gerador(self.a.raiz).gerar())

    def test_merge_conta_pelo_primeiro_pai(self):
        self.git("checkout", "-q", "-b", "paralela")
        self.a.json(".claude-plugin/marketplace.json", {"plugins": [
            {"name": "fluxo", "source": "./plugins/fluxo", "description": "N.", "version": "9.0.0-rascunho"}]})
        self.git("commit", "-q", "-am", "Rascunho na branch")
        self.a.json(".claude-plugin/marketplace.json", {"plugins": [
            {"name": "fluxo", "source": "./plugins/fluxo", "description": "N.", "version": "2.0.0"}]})
        self.git("commit", "-q", "-am", "Publica o fluxo 2.0.0")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-ff", "-m", "Merge da paralela", "paralela")
        g = gerar_site.Gerador(self.a.raiz)
        g.gerar()
        self.assertEqual(["2.0.0", "1.1.0", "1.0.0"], [v[0] for v in g.historico()["fluxo"]])
        self.assertEqual("Merge da paralela", g.historico()["fluxo"][0][2])

    def test_sem_git_degrada(self):
        original = gerar_site.GIT
        gerar_site.GIT = "git-que-nao-existe"
        self.addCleanup(setattr, gerar_site, "GIT", original)
        g, arquivos = self.a.gerar()
        self.assertEqual([], g.erros)
        self.assertTrue(g.avisos)
        self.assertIn("1.1.0</span> · current version", arquivos["en/changelog.html"].decode())


class TestSiteDoRepositorio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = gerar_site.Gerador(RAIZ_REPO)
        cls.arquivos = cls.g.gerar()

    def test_conteudo_real_passa_no_check(self):  # CA-1, CA-2
        self.assertEqual([], self.g.erros)

    def test_todo_plugin_skill_e_agente_no_catalogo(self):  # CA-6
        with open(os.path.join(RAIZ_REPO, ".claude-plugin", "marketplace.json"), encoding="utf-8") as f:
            marketplace = json.load(f)["plugins"]
        catalogo = {i: self.arquivos[f"{i}/catalogo.html"].decode() for i in gerar_site.IDIOMAS}
        for p in marketplace:
            pasta = os.path.join(RAIZ_REPO, p["source"])
            for idioma, texto in catalogo.items():
                rotulo = gerar_site.REFERENCIA[idioma]["versao"]
                self.assertRegex(texto, rf'<h3 id="{re.escape(p["name"])}">[^<]*<span class="versao">'
                                        rf'{rotulo} {re.escape(p["version"])}</span>', (idioma, p["name"]))
            for skill in sorted(os.listdir(os.path.join(pasta, "skills"))) if os.path.isdir(
                    os.path.join(pasta, "skills")) else []:
                for texto in catalogo.values():
                    self.assertRegex(texto, rf"<code>/{re.escape(p['name'])}:{re.escape(skill)}</code>[^\n]*?</dt><dd>[^<]+",
                                     (p["name"], skill))
            for agente in sorted(glob_md(os.path.join(pasta, "agents"))):
                for texto in catalogo.values():
                    self.assertRegex(texto, rf"<code>{re.escape(p['name'])}:{re.escape(agente)}</code>[^\n]*?</dt><dd>[^<]+",
                                     (p["name"], agente))
        with open(os.path.join(RAIZ_REPO, "plugins", "fluxo", "skills", "task", "SKILL.md"), encoding="utf-8") as f:
            descricao = gerar_site.ler_frontmatter(f.read())[0]["description"]
        self.assertIn(html.escape(descricao), catalogo["pt-BR"])
        with open(os.path.join(RAIZ_REPO, *gerar_site.CATALOGO_EN.split("/")), encoding="utf-8") as f:
            traducoes = json.load(f)
        for chave, texto in traducoes.items():  # no inglês, toda descrição é a tradução, não o original
            if not chave.startswith("perfil/"):
                self.assertIn(html.escape(texto), catalogo["en"], chave)

    def test_home_pesa_menos_de_300_kb_sem_video(self):  # CA-16
        for idioma in gerar_site.IDIOMAS:
            home = self.arquivos[f"{idioma}/index.html"]
            total = len(home)
            for ref in re.findall(r'(?:src|href)="\.\./(tema/[^"]+\.(?:css|js))"', home.decode()):
                total += len(self.arquivos[ref])
            self.assertLess(total, 300 * 1024, idioma)

    def test_midia_real_sem_metadados(self):  # D-5
        self.assertIn("midia/apresentacao.mp4", self.arquivos)
        self.assertIn("midia/apresentacao.jpg", self.arquivos)

    def test_principios_nos_dois_idiomas_com_secoes(self):  # CA-10 (as seções e o link são conferidos pelo gerador)
        esperados = {"simplicidade", "solid", "clean-code", "commits-por-tarefa", "testes-por-criterio", "revisao",
                     "seguranca", "decisoes-registradas", "conhecimento-sempre-atual"}
        for idioma in gerar_site.IDIOMAS:
            principios = {c.split("/", 1)[1] for c, p in self.g.paginas[idioma].items()
                          if p.campos["tipo"] == "principio"}
            self.assertEqual(esperados, principios, idioma)

    def test_about_e_contribuir_nos_dois_idiomas_e_no_menu(self):  # CA-12
        for idioma in gerar_site.IDIOMAS:
            home = self.arquivos[f"{idioma}/index.html"].decode()
            menu = re.search(r"<nav\b.*?</nav>", home, re.S).group(0)
            for pagina in ("about.html", "contribuir.html"):
                self.assertIn(f"{idioma}/{pagina}", self.arquivos)
                self.assertIn(f'href="{pagina}"', menu, (idioma, pagina))
            about = self.arquivos[f"{idioma}/about.html"].decode()
            self.assertIn("Gabriel Nunes Campos", about)
            self.assertIn('src="../midia/autor.jpg"', about)
            self.assertIn("gerar_site.py --check", self.arquivos[f"{idioma}/contribuir.html"].decode())
            self.assertNotRegex(about, r"[\w.+-]+@[\w-]+\.\w+|\(?\d{2}\)?\s?9?\d{4}-\d{4}")  # sem e-mail nem telefone

    def test_toda_secao_do_manual_antigo_tem_pagina(self):  # CA-9: tabela de correspondência do plano
        with open(os.path.join(RAIZ_REPO, "docs", "demandas", "site-e-guias", "03-plano.md"), encoding="utf-8") as f:
            tabela = f.read().split("## Correspondência do manual", 1)[1].split("\n## ", 1)[0]
        linhas = re.findall(r"^\| [^|]+ \(`(\w+)`\) \| ([^|]+) \|$", tabela, re.M)
        marcas = {  # um trecho de cada seção do manual que tem de estar nos dois idiomas
            "inicio": "Você|You", "instalar": "plugin install fluxo@dev-flow", "montador": 'class="montador"',
            "iniciar": "cloud-init", "demanda": "/fluxo:entregar", "tarefa": "plano.py proxima", "bugs": "git bisect",
            "arquitetura": "docs/arquitetura.md", "diaadia": "/fluxo:daily", "agentes": "fluxo:depurador",
            "catalogo": "stack-terraform", "perfil": "pare_e_pergunte", "cicd": "glab ci trace", "protecoes": "--mirror",
            "raciocinio": "overengineering", "conhecimento": "endoflife.date", "problemas": "jenkins", "glossario": "STRIDE"}
        self.assertEqual(list(marcas), [secao for secao, _ in linhas])
        for secao, destino in linhas:
            paginas = re.findall(r"`([\w/-]+)`", destino)
            self.assertTrue(paginas, secao)
            for idioma in gerar_site.IDIOMAS:
                juntas = "".join(self.arquivos[f"{idioma}/{x}.html"].decode() for x in paginas)
                self.assertRegex(juntas, "|".join(map(re.escape, marcas[secao].split("|"))), (secao, idioma))
                for pagina_do_site in paginas:
                    self.assertIn(pagina_do_site, self.g.paginas[idioma], (secao, idioma))
                    texto = re.sub(r"<[^>]+>", "", self.g.paginas[idioma][pagina_do_site].html)
                    self.assertGreater(len(texto), 500, (pagina_do_site, idioma))  # página com conteúdo, não marcador

    def test_manual_antigo_removido_e_docs_apontam_para_o_site(self):  # CA-20
        for legado in ("docs/manual", "docs/gerar_manual.py", "docs/manual-dev-flow.pdf"):
            self.assertFalse(os.path.exists(os.path.join(RAIZ_REPO, *legado.split("/"))), legado)
        for doc in ("README.md", "CLAUDE.md"):
            with open(os.path.join(RAIZ_REPO, doc), encoding="utf-8") as f:
                texto = f.read()
            self.assertNotRegex(texto, r"docs/manual|gerar_manual", doc)
            self.assertIn("https://devflow-docs.duckdns.org", texto, doc)
            self.assertIn("scripts/gerar_site.py", texto, doc)

    def test_rotulos_que_o_site_js_usa_estao_na_pagina(self):
        for idioma, copiar in (("pt-BR", "Copiar"), ("en", "Copy")):
            texto = self.arquivos[f"{idioma}/comece-aqui.html"].decode()
            principal = re.search(r"<main\b[^>]*>", texto).group(0)
            self.assertIn(f'data-copiar="{copiar}"', principal)
            self.assertRegex(principal, r'data-copiado="[^"]+" data-selecionado="[^"]+"')
            self.assertIn('<p id="aviso" class="so-leitor" role="status"></p>', texto)
            self.assertIn("<noscript><p>", texto)

    def test_guias_sem_numero_de_versao(self):  # CA-11, RN-8: versão fica no atual.md
        versao = re.compile(
            r"(?<![\w./-])v?\d+\.\d+(?:\.\d+)?(?![\w.]*\.(?:md|html|py|json|yml))(?!\d)"  # 3.12, v2.0
            r"|(?i:\.net\s*\d+\b)"
            r"|(?i:\b(?:python|node(?:\.js)?|java|kotlin|go|dotnet|php|ruby|rust|spring(?: boot)?|django|"
            r"fastapi|react|angular|vue|postgres(?:ql)?|mysql|mariadb|mongodb|redis|terraform|kubernetes|docker|"
            r"pydantic|typescript|ecmascript|es)\s*[v:]?\s*\d+\b)")  # Java 21, .NET 8, Pydantic v2, python:3
        for idioma in gerar_site.IDIOMAS:
            for caminho, p in self.g.paginas[idioma].items():
                if p.campos["tipo"] not in ("guia", "principio"):
                    continue
                texto = re.sub(r"```.*?```", "", p.corpo, flags=re.S)  # só blocos de exemplo ficam de fora
                texto = re.sub(r"\]\([^)]*\)", "]", texto)  # URL do link (o rótulo é conferido)
                self.assertIsNone(versao.search(texto), f"{p.arquivo}: {versao.search(texto)}")

    def test_codigo_em_tabela_nao_quebra_no_meio(self):
        css = self.arquivos["tema/estilo.css"].decode()
        tela = css.split("@media print", 1)[0]
        self.assertRegex(tela, r"\.tabela code \{[^}]*white-space: nowrap")
        self.assertRegex(tela, r"\.tabela code\.opcoes \{[^}]*white-space: normal")
        for idioma in ("pt-BR", "en"):  # lista de opções é longa: sem a classe, esticaria a tabela
            tabelas = re.findall(r'<div class="tabela">.*?</table>', self.arquivos[f"{idioma}/perfil.html"].decode(), re.S)
            codigos = re.findall(r"<code([^>]*)>([^<]*)</code>", "".join(tabelas))
            self.assertTrue(any(" | " in t for _, t in codigos))
            for attrs, texto in codigos:
                self.assertEqual(" | " in texto, 'class="opcoes"' in attrs, texto)

    def test_toda_propriedade_do_schema_na_referencia_do_perfil(self):  # CA-7
        with open(os.path.join(RAIZ_REPO, "plugins", "fluxo", "schema", "projeto.schema.json"), encoding="utf-8") as f:
            props = json.load(f)["properties"]
        for idioma in gerar_site.IDIOMAS:
            texto = self.arquivos[f"{idioma}/perfil.html"].decode()
            for prop in props:
                self.assertIn(f'<h2 id="{prop}"><code>{prop}</code></h2>', texto, (idioma, prop))


def glob_md(pasta):
    return [n[:-3] for n in os.listdir(pasta) if n.endswith(".md")] if os.path.isdir(pasta) else []


if __name__ == "__main__":
    unittest.main()
