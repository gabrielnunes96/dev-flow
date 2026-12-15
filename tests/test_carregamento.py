"""Carregamento do site (docs/site/tema): nada salta enquanto os scripts chegam e, se falharem, o menu fica aberto."""
import json
import os
import re
import shutil
import subprocess
import unittest

TEMA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "site", "tema"))
NODE = shutil.which("node")


def ler(nome: str) -> str:
    with open(os.path.join(TEMA, nome), encoding="utf-8") as f:
        return f.read()


class TestCarregamento(unittest.TestCase):
    @unittest.skipUnless(NODE, "node não está no PATH")
    def test_espera_comeca_antes_da_pintura_e_acaba_com_os_scripts(self):
        codigo = ("const c=new Set(),o={};const raiz={get className(){return [...c].join(' ')},"
                  "set className(v){v.split(' ').filter(Boolean).forEach(x=>c.add(x))},classList:{remove:x=>c.delete(x)},"
                  "setAttribute(){}};global.document={documentElement:raiz,addEventListener:(e,f)=>o[e]=f};"
                  "global.window={localStorage:{getItem:()=>null}};"
                  f"require({json.dumps(os.path.join(TEMA, 'tema-inicial.js'))});"
                  "const antes=[...c];o.DOMContentLoaded();process.stdout.write(JSON.stringify([antes,[...c]]))")
        r = subprocess.run([NODE, "-e", codigo], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertEqual([["js", "js-espera"], ["js"]], json.loads(r.stdout))  # sem js-pronto, o CSS reabre o menu

    def test_topo_e_menu_iguais_durante_a_espera_e_depois(self):
        css = ler("estilo.css")
        espera = ":is(.js-espera, .js-pronto) "
        self.assertIn(espera + ".lateral:not(.aberta) { display: none; }", css)
        self.assertIn(espera + ":is(.botao-menu, .botao-tema) { display: inline-flex; }", css)
        self.assertIn(espera + ".botao-menu { display: none; }", css)  # telas largas
        self.assertIn(".js-busca .busca, .js-espera .busca {", css)

    def test_busca_encolhe_em_tela_estreita(self):
        regra = re.search(r"\.js-espera \.busca \{([^}]*)\}", ler("estilo.css")).group(1)
        self.assertIn("min-width: 0", regra)

    def test_menu_vai_ate_a_pagina_atual_sem_rolar_a_pagina(self):
        js = ler("site.js")
        self.assertIn("menu.scrollTop +=", js)
        self.assertNotIn("scrollIntoView", js)


if __name__ == "__main__":
    unittest.main()
