"""Workflows do GitHub (T10, CA-17; T12, CA-18) e arquivos do servidor: só leitura, sem pull_request_target, actions por SHA,
publicação só de main com host conferido, cabeçalhos de segurança e nenhum IP público no repositório."""
import ipaddress
import os
import re
import subprocess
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


class TestPublicar(unittest.TestCase):  # CA-18
    def setUp(self):
        self.wf = sem_comentarios(WORKFLOWS["publicar.yml"])

    def test_so_publica_de_main_no_environment(self):
        gatilhos = self.wf.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
        self.assertEqual("push:\n    branches: [main]\n  workflow_dispatch:", gatilhos.strip())
        self.assertIn("if: github.ref == 'refs/heads/main'", self.wf)
        self.assertRegex(self.wf, r"environment:\n\s+name: producao")
        self.assertRegex(self.wf, r"group: publicar\n\s+cancel-in-progress: false")
        self.assertIn("fetch-depth: 0", self.wf)
        self.assertNotIn("npm ", self.wf)

    def test_rsync_e_ssh_restritos(self):
        for exigido in ("--no-links", "--delete-after", "--delay-updates", "StrictHostKeyChecking=yes",
                        "UserKnownHostsFile=$RUNNER_TEMP/ssh/known_hosts", "IdentitiesOnly=yes", "umask 077"):
            self.assertIn(exigido, self.wf)
        self.assertNotRegex(self.wf, r"rsync [^\n]*(?:-\w*v|--verbose)|\bssh -v|bash -x|set -\w*x|xtrace")  # log sem host
        for proibido in ("ssh-keyscan", "StrictHostKeyChecking=no", "StrictHostKeyChecking=accept-new"):
            self.assertNotIn(proibido, self.wf)

    def test_chave_apagada_sempre_e_segredos_so_no_passo_de_envio(self):
        self.assertRegex(self.wf, r'if: always\(\)\n\s+run: rm -rf "\$RUNNER_TEMP/ssh"')
        passos = re.split(r"\n      - ", self.wf)
        com_segredo = [p for p in passos if re.search(r"\bsecrets\b", p)]
        self.assertEqual(1, len(com_segredo))
        self.assertTrue(com_segredo[0].startswith("name: Enviar para o servidor"))
        self.assertEqual(["DEPLOY_HOST", "DEPLOY_KEY", "DEPLOY_KNOWN_HOSTS", "DEPLOY_USER"],
                         sorted(re.findall(r"secrets\.(\w+)", self.wf)))

    def test_codigo_do_repositorio_nao_roda_junto_da_chave(self):
        gerar, enviar = self.wf.split("\n  enviar:\n")
        self.assertNotRegex(gerar, r"\bsecrets\b|environment:")
        self.assertIn("unittest discover -s tests", gerar)
        self.assertIn("needs: gerar", enviar)
        self.assertNotRegex(enviar, r"checkout@|python|scripts/")
        nomes = re.findall(r"- name: (.+)", enviar)
        self.assertEqual(nomes.index("Enviar para o servidor") + 1, nomes.index("Apagar a chave"))

    def test_confere_versao_e_cabecalhos_no_ar(self):
        for trecho in ("version.txt", "content-security-policy", "strict-transport-security"):
            self.assertIn(trecho, self.wf)


class TestServidor(unittest.TestCase):  # CA-19 (a aplicação na VM é do mantenedor)
    def test_caddyfile_com_csp_sem_brecha_e_cabecalhos(self):
        caddy = ler("docs", "site", "servidor", "Caddyfile")
        csp = re.search(r'Content-Security-Policy "([^"]+)"', caddy).group(1)
        self.assertTrue(csp.startswith("default-src 'none'; "))
        self.assertNotRegex(csp, r"unsafe|\*|https?:|data:|blob:")
        for diretiva in ("script-src 'self'", "style-src 'self'", "frame-ancestors 'none'", "base-uri 'none'"):
            self.assertIn(diretiva, csp)
        for cabecalho in ("Strict-Transport-Security", "X-Content-Type-Options", "Referrer-Policy", "Permissions-Policy",
                          "Cross-Origin-Opener-Policy", "Cross-Origin-Resource-Policy", "-Server"):
            self.assertIn(cabecalho, caddy)
        self.assertNotIn("browse", caddy)

    def test_leiame_restringe_o_usuario_de_deploy(self):
        leiame = ler("docs", "site", "servidor", "LEIAME.md")
        for trecho in ('restrict,command="/usr/bin/rrsync -wo -munge /srv/dev-flow-site"', "Match User site-deploy", "PermitTTY no",
                       "AllowTcpForwarding no", "AuthenticationMethods publickey", "somente `main`"):
            self.assertIn(trecho, leiame)
        for segredo in re.findall(r"secrets\.(\w+)", WORKFLOWS["publicar.yml"]):
            self.assertIn(f"`{segredo}`", leiame)

    def test_nenhum_ip_publico_no_repositorio(self):  # o repositório é público; o IP da VM não entra
        r = subprocess.run(["git", "ls-files", "-z"],
                           cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            self.skipTest("fora de um repositório git")
        for arq in filter(None, r.stdout.split("\0")):
            try:
                texto = ler(arq)
            except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):  # mídia ou arquivo removido
                continue
            if arq.endswith("referencias/atual.md"):  # tabelas de versão têm números de quatro partes
                continue
            self.assertNotRegex(texto, r"\d+[.-]\d+[.-]\d+[.-]\d+\.(?:sslip|nip)\.io", arq)
            for achado in re.findall(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.]*\w)", texto):
                try:
                    publico = ipaddress.ip_address(achado).is_global
                except ValueError:
                    continue
                self.assertFalse(publico, f"{arq}: IP público {achado}")


class TestDependabot(unittest.TestCase):
    def test_atualiza_as_actions(self):
        self.assertIn("package-ecosystem: github-actions", ler(".github", "dependabot.yml"))


if __name__ == "__main__":
    unittest.main()
