"""Montador de instalação (T7, CA-9): opções vindas do catálogo e textos gerados por montador.js (via node)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ_REPO, "scripts"))

import gerar_site  # noqa: E402

MONTADOR_JS = os.path.join(RAIZ_REPO, "docs", "site", "tema", "montador.js")
PERFIL = os.path.join(RAIZ_REPO, "plugins", "fluxo", "scripts", "perfil.py")
NODE = shutil.which("node")


class TestOpcoes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        g = gerar_site.Gerador(RAIZ_REPO)
        cls.arquivos = g.gerar()
        cls.plugins = {p["nome"] for p in g.plugins}

    def test_todo_plugin_do_catalogo_e_uma_opcao(self):
        for idioma in gerar_site.IDIOMAS:
            texto = self.arquivos[f"{idioma}/comece-aqui.html"].decode()
            self.assertNotIn(gerar_site.MARCA_MONTADOR, texto)
            stacks = {f"stack-{v}" for v in re.findall(r'name="stack" value="([^"]+)"', texto)}
            cis = set(re.findall(r'<option value="([^"]+)"', texto)) - {"nenhum"}
            extras = set(re.findall(r'name="extra" value="([^"]+)"', texto))
            self.assertEqual({"azure-pipelines", "github-actions", "gitlab-ci"}, cis)
            self.assertIn("azure-boards", extras)
            self.assertEqual(self.plugins, stacks | cis | extras | {"fluxo"}, idioma)
            self.assertIn('src="../tema/montador.js"', texto)
            self.assertNotIn("montador.js", self.arquivos[f"{idioma}/index.html"].decode())


@unittest.skipUnless(NODE, "node não está no PATH")
class TestMontadorJs(unittest.TestCase):
    def montar(self, stacks, ci, extras):
        codigo = (f"const M=require({json.dumps(MONTADOR_JS)});const E=JSON.parse(require('fs').readFileSync(0,'utf8'));"
                  "process.stdout.write(JSON.stringify(M.montar(...E)))")
        r = subprocess.run([NODE, "-e", codigo], input=json.dumps([stacks, ci, extras]), capture_output=True, text=True,
                           encoding="utf-8", timeout=30)
        self.assertEqual(0, r.returncode, r.stderr)
        return json.loads(r.stdout)

    def test_comandos_e_settings(self):
        s = self.montar(["node", "docker"], "github-actions", ["design"])
        esperados = ["fluxo", "stack-node", "stack-docker", "github-actions", "design"]
        self.assertEqual(["claude plugin marketplace add gabrielnunes96/dev-flow"]
                         + [f"claude plugin install {p}@dev-flow" for p in esperados], s["comandos"].split("\n"))
        self.assertEqual({f"{p}@dev-flow": True for p in esperados}, json.loads(s["settings"])["enabledPlugins"])

    def test_perfil_gerado_passa_no_validador(self):
        casos = [([], "nenhum", []), (["python", "postgres"], "gitlab-ci", []),
                 (["node", "docker", "kubernetes", "terraform", "db-deploy"], "azure-pipelines", ["azure-boards", "logs"]),
                 (["go", "docker"], "github-actions", [])]
        for caso in casos:
            with self.subTest(caso=caso), tempfile.TemporaryDirectory() as pasta:
                os.makedirs(os.path.join(pasta, ".claude"))
                with open(os.path.join(pasta, ".claude", "projeto.json"), "w", encoding="utf-8") as f:
                    f.write(self.montar(*caso)["perfil"])
                r = subprocess.run([sys.executable, "-I", PERFIL, "validar", pasta], capture_output=True, text=True,
                                   encoding="utf-8")
                self.assertEqual(0, r.returncode, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
