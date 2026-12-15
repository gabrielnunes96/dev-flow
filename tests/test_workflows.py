"""Workflows do GitHub (T10, CA-17): CI completo, só leitura, sem pull_request_target e com actions fixadas por SHA."""
import os
import re
import unittest

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PASTA = os.path.join(RAIZ, ".github", "workflows")
ESCRITA_PERMITIDA = {"conhecimento.yml": ["issues: write"]}  # todo o resto é só leitura
CLAUDE_CODE = r"@anthropic-ai/claude-code@(\S*)"


def ler(*partes):
    with open(os.path.join(RAIZ, *partes), encoding="utf-8") as f:
        return f.read()


def sem_comentarios(texto):
    return re.sub(r"(?m)(^|\s)#.*$", "", texto)


WORKFLOWS = {n: ler(".github", "workflows", n) for n in sorted(os.listdir(PASTA)) if n.endswith((".yml", ".yaml"))}


class TestTodosOsWorkflows(unittest.TestCase):
    def test_actions_fixadas_por_sha_com_a_versao_ao_lado(self):
        for nome, texto in WORKFLOWS.items():
            usos = re.findall(r"^\s*-?\s*uses:\s*(.+)$", texto, re.M)
            self.assertTrue(usos, nome)
            for uso in usos:
                self.assertRegex(uso, r"^[\w.-]+/[\w./-]+@[0-9a-f]{40} # v\d+\.\d+\.\d+$", nome)

    def test_sem_gatilho_perigoso_e_com_permissoes_declaradas(self):
        for nome, texto in WORKFLOWS.items():
            codigo = sem_comentarios(texto)
            self.assertNotIn("pull_request_target", codigo, nome)
            self.assertNotIn("workflow_run", codigo, nome)
            self.assertRegex(codigo, r"(?m)^permissions:\s*\n  contents: read\s*$", nome)
            self.assertNotIn("write-all", codigo, nome)
            self.assertEqual(ESCRITA_PERMITIDA.get(nome, []), re.findall(r"[\w-]+:\s*[\"']?write\b", codigo), nome)

    def test_checkout_nao_guarda_credencial(self):
        for nome, texto in WORKFLOWS.items():
            codigo = sem_comentarios(texto)
            self.assertEqual(codigo.count("actions/checkout@"), codigo.count("persist-credentials: false"), nome)

    def test_expressao_do_github_nunca_dentro_de_run(self):  # injeção de shell por título, branch ou corpo de PR
        for nome, texto in WORKFLOWS.items():
            for bloco in re.findall(r"(?m)^( *)(?:- )?run:\s*[|>][-+\d]*\s*?\n((?:\1 +.*\n|\n)+)", texto):
                self.assertNotIn("${{", bloco[1], nome)
            self.assertNotRegex(texto, r"(?m)^\s*(?:- )?run:\s*(?![|>]).*\$\{\{", nome)


class TestCi(unittest.TestCase):  # CA-17
    def setUp(self):
        self.ci = sem_comentarios(WORKFLOWS["ci.yml"])

    def test_roda_em_todo_pr_sem_segredo(self):
        self.assertRegex(self.ci, r"(?m)^  pull_request:\s*$")
        self.assertNotRegex(self.ci, r"\bsecrets\b")
        self.assertNotRegex(self.ci, r"continue-on-error|paths(?:-ignore)?:")
        self.assertIn("fetch-depth: 0", self.ci)

    def test_tem_os_passos_do_azure_pipelines(self):
        azure = ler("azure-pipelines.yml")
        for comando in re.findall(r"python (?:-I|-m) [^\n]+", azure):
            self.assertIn(comando, self.ci)
        for texto in (self.ci, azure):
            self.assertIn("python -I scripts/gerar_site.py --check", texto)
            self.assertIn("claude plugin validate . --strict", texto)
            self.assertIn('for p in plugins/*; do claude plugin validate "$p" --strict; done', texto)
            self.assertLess(texto.index("gerar_site.py --check"), texto.index("unittest discover"))  # mensagem direta
        self.assertRegex(azure, r"script: \|\n\s+set -e\n")  # no Azure o bash não para no primeiro erro

    def test_claude_code_em_versao_exata(self):
        versoes = {re.search(CLAUDE_CODE, t).group(1) for t in (self.ci, ler("azure-pipelines.yml"))}
        self.assertEqual(1, len(versoes), versoes)
        self.assertRegex(versoes.pop(), r"^\d+\.\d+\.\d+$")


class TestDependabot(unittest.TestCase):
    def test_atualiza_as_actions(self):
        self.assertIn("package-ecosystem: github-actions", ler(".github", "dependabot.yml"))


if __name__ == "__main__":
    unittest.main()
