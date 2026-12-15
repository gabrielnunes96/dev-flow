"""Busca no cliente (T6, CA-14): índice gerado e normalização igual em Python (slug) e JS (busca.js, via node)."""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from unittest import mock

RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ_REPO, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import gerar_site  # noqa: E402
from markdown_site import slug  # noqa: E402
from test_gerar_site import ArvoreSite, pagina  # noqa: E402

BUSCA_JS = os.path.join(RAIZ_REPO, "docs", "site", "tema", "busca.js")
NODE = shutil.which("node")


def ler_indice(dados: bytes) -> list:
    texto = dados.decode("utf-8")
    m = re.fullmatch(r"window\.BUSCA_INDICE=(.*);\n", texto, re.S)
    assert m, texto[:80]
    return json.loads(m.group(1))


def node(expressao: str, entrada) -> object:
    """Avalia expressao em node com B = busca.js e E = entrada (JSON)."""
    codigo = (f"const B=require({json.dumps(BUSCA_JS)});const E=JSON.parse(require('fs').readFileSync(0,'utf8'));"
              f"process.stdout.write(JSON.stringify({expressao}))")
    r = subprocess.run([NODE, "-e", codigo], input=json.dumps(entrada), capture_output=True, text=True,
                       encoding="utf-8", timeout=30)
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


class TestIndice(unittest.TestCase):
    def setUp(self):
        self.a = ArvoreSite()
        self.addCleanup(self.a.limpar)

    def test_um_indice_por_idioma_com_texto_puro(self):
        corpo = "## O guard\n\nBloqueia **push**.\n\n- um\n- dois\n\n| a | b |\n| --- | --- |\n| c | d |\n"
        self.a.par("guias/guard", pagina("Guarda", corpo=corpo), pagina("Guard", corpo="English only."))
        g, arquivos = self.a.gerar()
        self.assertEqual([], g.erros)
        pt = {i["u"]: i for i in ler_indice(arquivos["pt-BR/busca-indice.js"])}
        self.assertEqual({"t": "Guarda", "u": "guias/guard.html", "s": "Guias",
                          "x": "O guard Bloqueia push. um dois a b c d"}, pt["guias/guard.html"])
        en = {i["u"]: i for i in ler_indice(arquivos["en/busca-indice.js"])}
        self.assertEqual("English only.", en["guias/guard.html"]["x"])
        for idioma, itens in (("pt-BR", pt), ("en", en)):  # toda página do idioma, inclusive as geradas
            self.assertEqual({f"{c}.html" for c in g.paginas[idioma]}, set(itens))

    def test_escapa_o_que_fecharia_o_script(self):
        corpo = "Texto `</script><b>` e separadores \u2028 e \u2029 aqui."
        self.a.par("guias/x", pagina("X", corpo=corpo), pagina("X", corpo=corpo))
        _, arquivos = self.a.gerar()
        bruto = arquivos["pt-BR/busca-indice.js"].decode("utf-8")
        for proibido in ("<", "\u2028", "\u2029"):
            self.assertNotIn(proibido, bruto)
        x = next(i for i in ler_indice(arquivos["pt-BR/busca-indice.js"]) if i["u"] == "guias/x.html")
        self.assertIn("</script><b>", x["x"])

    def test_indice_grande_avisa_sem_reprovar(self):
        with mock.patch.object(gerar_site, "TETO_INDICE", 10):
            codigo, _, err = self.a.rodar("--check")
        self.assertEqual(0, codigo)
        self.assertIn("aviso: pt-BR/busca-indice.js", err)

    def test_pagina_aponta_para_o_indice_do_idioma(self):
        self.a.par("guias/a/b", pagina("B"), pagina("B"))
        _, arquivos = self.a.gerar()
        texto = arquivos["en/guias/a/b.html"].decode()
        self.assertIn('data-indice="../../busca-indice.js"', texto)
        self.assertIn('data-base="../../"', texto)
        self.assertIn('data-base=""', arquivos["en/index.html"].decode())
        self.assertNotIn("<script src=\"../../busca-indice.js", texto)  # só sob demanda


@unittest.skipUnless(NODE, "node não está no PATH")
class TestBuscaJs(unittest.TestCase):
    INDICE = [
        {"t": "Início", "u": "index.html", "s": "Comece", "x": "O guard aparece uma vez."},
        {"t": "Proteções", "u": "g.html", "s": "Guias", "x": "guard guard Configuração do guard"},
        {"t": "Guard", "u": "h.html", "s": "Guias", "x": "Nada mais."},
        {"t": "Outra", "u": "o.html", "s": "Guias", "x": "salvaguarda"},
    ]

    def buscar(self, consulta):
        return node("B.buscar(B.preparar(E.i), E.q).itens", {"i": self.INDICE, "q": consulta})

    def test_normalizacao_igual_a_do_python(self):
        casos = ["Ação", "REVISÃO antes do commit", "c# e .NET", "não-funcional", "ÀÉÎÕÜ ç ñ", "a_b/c.d", "T12"]
        self.assertEqual([slug(c).split("-") for c in casos], node("E.map(B.termos)", casos))

    def test_titulo_pesa_mais_e_empate_por_ocorrencias(self):
        self.assertEqual(["h.html", "g.html", "index.html"], [r["u"] for r in self.buscar("guard")])

    def test_sem_acento_prefixo_e_todos_os_termos(self):
        self.assertEqual(["g.html"], [r["u"] for r in self.buscar("configuracao GUA")])
        self.assertEqual([], self.buscar("guard inexistente"))
        for vazia in ("", "   ", "!?"):
            self.assertEqual([], self.buscar(vazia))

    def test_conta_tudo_e_lista_os_primeiros(self):
        muitas = [{"t": f"P{i}", "u": f"{i}.html", "s": "Guias", "x": "guard"} for i in range(20)]
        r = node("B.buscar(B.preparar(E), 'guard')", muitas)
        self.assertEqual((20, 12), (r["total"], len(r["itens"])))

    def test_trecho_em_volta_do_termo(self):
        longo = " ".join(["antes"] * 50 + ["alvo"] + ["depois"] * 50)
        trecho = node("B.buscar(B.preparar(E), 'alvo').itens", [{"t": "Outra", "u": "o.html", "s": "Guias", "x": longo}])[0]["trecho"]
        self.assertRegex(trecho, r"^… .*\balvo\b.* …$")


if __name__ == "__main__":
    unittest.main()
