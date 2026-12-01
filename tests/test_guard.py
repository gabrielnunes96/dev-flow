import json
import os
import subprocess
import sys
import unittest

from apoio import FLUXO, RAIZ_REPO, ProjetoTemporario

import guard

PERFIL = {
    "nome": "Teste",
    "stacks": ["dotnet"],
    "protecao": {
        "textos_proibidos": [{"regex": r"(?<![\w.])5-Projeto\.Excluido", "motivo": "diretório excluído"}],
        "diretorios_proibidos": ["../5-Excluido"],
        "gerados": [{"regex": r"[\\/]Sdk[\\/](Api|Model)[\\/]", "excecoes": ["ApiClient.Custom.cs"], "motivo": "SDK gerado"}],
        "segredos": {"arquivos": [".claude/local/token.txt"], "scripts_permitidos": r"(token_login|http_lote)\.py"},
    },
}

# Montado em tempo de execução: o literal faria o próprio guard barrar commits que mexam nesta linha.
JWT = ".".join(["eyJ" + "hbGciOiJIUzI1NiJ9a", "eyJ" + "zdWIiOiIxMjM0NTY3ODkwIn0b", "SflKxwRJSMeKKF2QT4fwpMeJf36"])


def chamada(ferramenta, **entrada):
    return {"tool_name": ferramenta, "tool_input": entrada}


class GuardTests(unittest.TestCase):
    def bloqueia(self, dados, raiz, perfil=PERFIL, diff=""):
        with self.assertRaises(guard.Bloqueio) as ctx:
            guard.verificar(dados, raiz, perfil, obter_diff=lambda _: diff)
        return str(ctx.exception)

    def libera(self, dados, raiz, perfil=PERFIL, diff=""):
        guard.verificar(dados, raiz, perfil, obter_diff=lambda _: diff)

    def test_texto_proibido_bloqueia_mas_nome_parecido_passa(self):
        with ProjetoTemporario(PERFIL) as raiz:
            self.assertIn("excluído", self.bloqueia(chamada("Bash", command="ls ../5-Projeto.Excluido"), raiz))
            self.libera(chamada("Bash", command="ls ../5.1-Projeto.Excluido"), raiz)

    def test_diretorio_proibido_em_leitura_e_busca_acima(self):
        with ProjetoTemporario(PERFIL) as raiz:
            self.bloqueia(chamada("Read", file_path=os.path.join(raiz, "..", "5-Excluido", "a.cs")), raiz)
            self.bloqueia(chamada("Grep", pattern="x", path=os.path.dirname(raiz)), raiz)
            self.libera(chamada("Grep", pattern="x", path=raiz), raiz)
            self.libera(chamada("Read", file_path=os.path.join(raiz, "src", "a.cs")), raiz)

    def test_gerado_bloqueia_edicao_com_excecao(self):
        with ProjetoTemporario(PERFIL) as raiz:
            self.bloqueia(chamada("Edit", file_path=os.path.join(raiz, "Sdk", "Api", "X.cs")), raiz)
            self.libera(chamada("Edit", file_path=os.path.join(raiz, "Sdk", "Api", "ApiClient.Custom.cs")), raiz)
            self.libera(chamada("Read", file_path=os.path.join(raiz, "Sdk", "Api", "X.cs")), raiz)

    def test_segredo_nao_e_lido_pelo_chat(self):
        with ProjetoTemporario(PERFIL) as raiz:
            self.bloqueia(chamada("Read", file_path=os.path.join(raiz, ".claude", "local", "token.txt")), raiz)
            self.bloqueia(chamada("Bash", command="cat .claude/local/token.txt"), raiz)
            self.libera(chamada("Bash", command="python -I scripts/token_login.py # grava token.txt"), raiz)

    def test_segredo_casa_o_nome_inteiro_nao_substring(self):
        perfil = {"nome": "T", "stacks": ["node"], "protecao": {"segredos": {"arquivos": ["server/.env", "deploy/.env"]}}}
        with ProjetoTemporario(perfil) as raiz:
            self.bloqueia(chamada("Bash", command="cat server/.env"), raiz, perfil)
            self.bloqueia(chamada("Bash", command="cp exemplo.env .env && cat .env"), raiz, perfil)
            self.bloqueia(chamada("Bash", command="grep X '.env'"), raiz, perfil)
            self.libera(chamada("Bash", command="grep -n process.env.PORTA src/config.ts"), raiz, perfil)
            self.libera(chamada("Bash", command="cat deploy/exemplo.env"), raiz, perfil)
            self.libera(chamada("Bash", command="ls .env.example"), raiz, perfil)

    def test_push_bloqueado_so_quando_e_comando(self):
        with ProjetoTemporario(PERFIL) as raiz:
            self.bloqueia(chamada("Bash", command="git status && git push origin main"), raiz)
            self.bloqueia(chamada("PowerShell", command="git -C . push"), raiz)
            self.libera(chamada("Bash", command='echo "nunca rode git push aqui"'), raiz)
            self.libera(chamada("Bash", command="git push"), raiz, perfil={**PERFIL, "git": {"push": "permitido"}})

    def test_push_permitido_ainda_trava_forca_e_branch_base(self):
        perfil = {**PERFIL, "git": {"push": "permitido", "branch_base": "main"}}
        na = lambda branch: (lambda _pasta: branch)  # noqa: E731
        with ProjetoTemporario(PERFIL) as raiz:
            def bloqueia(cmd, branch="demanda/12-pdf"):
                with self.assertRaises(guard.Bloqueio) as ctx:
                    guard.verificar(chamada("Bash", command=cmd), raiz, perfil, obter_diff=lambda _: "", obter_branch=na(branch))
                return str(ctx.exception)

            def libera(cmd, branch="demanda/12-pdf"):
                guard.verificar(chamada("Bash", command=cmd), raiz, perfil, obter_diff=lambda _: "", obter_branch=na(branch))

            libera("git push -u origin demanda/12-pdf")
            libera("git push")
            libera("git push origin HEAD")
            libera("cd ../wt-12 && git push -u origin HEAD")
            libera("git push origin --delete demanda/12-pdf")
            libera("git push -o ci.skip origin demanda/12-pdf")
            libera('echo "git push --force origin main"')
            self.assertIn("forçado", bloqueia("git push --force origin demanda/12-pdf"))
            bloqueia("git push -f")
            bloqueia("git push --force-with-lease")
            bloqueia("git push origin +demanda/12-pdf")
            bloqueia("git push --all origin")
            bloqueia("git push --mirror")
            self.assertIn("branch base", bloqueia("git push origin main"))
            bloqueia("git push origin HEAD:main")
            bloqueia("git push origin demanda/12-pdf:refs/heads/main")
            bloqueia("git -C ../outro push origin main")
            self.assertIn("apagar", bloqueia("git push origin --delete main"))
            bloqueia("git push origin :main")
            bloqueia("git push", branch="main")
            bloqueia("git status && git push -u origin HEAD", branch="main")
        with ProjetoTemporario(PERFIL) as raiz:
            perfil_master = {**PERFIL, "git": {"push": "permitido", "branch_base": "master"}}
            guard.verificar(chamada("Bash", command="git push origin main"), raiz, perfil_master, obter_diff=lambda _: "", obter_branch=na("x"))
            with self.assertRaises(guard.Bloqueio):
                guard.verificar(chamada("Bash", command="git push origin master"), raiz, perfil_master, obter_diff=lambda _: "", obter_branch=na("x"))

    def test_push_permitido_usa_a_branch_da_pasta_do_comando(self):
        vistas = []
        perfil = {**PERFIL, "git": {"push": "permitido"}}
        with ProjetoTemporario(PERFIL) as raiz:
            guard.verificar({**chamada("Bash", command="cd wt && git push"), "cwd": raiz}, raiz, perfil,
                            obter_diff=lambda _: "", obter_branch=lambda p: vistas.append(p) or "feat")
            guard.verificar(chamada("Bash", command="git -C outra push"), raiz, perfil,
                            obter_diff=lambda _: "", obter_branch=lambda p: vistas.append(p) or "feat")
        self.assertEqual(os.path.normpath(vistas[0]), os.path.normpath(os.path.join(raiz, "wt")))
        self.assertEqual(os.path.normpath(vistas[1]), os.path.normpath(os.path.join(raiz, "outra")))

    def test_consulta_a_mcp_com_segredo_e_bloqueada(self):  # modelo-e-documentacao, segurança M1
        with ProjetoTemporario(PERFIL) as raiz:
            msg = self.bloqueia(chamada("mcp__context7__query-docs", libraryId="/x/y", query=f"por que falha com Bearer {JWT}"), raiz)
            self.assertIn("servidor externo", msg)
            self.libera(chamada("mcp__context7__query-docs", libraryId="/x/y", query="como configurar timeout"), raiz)
        with open(os.path.join(FLUXO, "hooks", "hooks.json"), encoding="utf-8") as f:
            self.assertIn("mcp__.*", json.load(f)["hooks"]["PreToolUse"][0]["matcher"])

    def test_commit_com_segredo_no_diff(self):
        with ProjetoTemporario(PERFIL) as raiz:
            self.assertIn("JWT", self.bloqueia(chamada("Bash", command='git commit -m "x"'), raiz, diff="+token = " + JWT))
            self.bloqueia(chamada("Bash", command="git commit -m x"), raiz, diff="+-----BEGIN RSA PRIVATE KEY-----")
            self.libera(chamada("Bash", command="git commit -m x"), raiz, diff="+var x = 1;")

    def test_sem_perfil_so_checa_segredo_no_commit(self):
        with ProjetoTemporario() as raiz:
            self.libera(chamada("Bash", command="git push"), raiz, perfil={})
            self.bloqueia(chamada("Bash", command="git commit -m x"), raiz, perfil={}, diff="+" + JWT)


class HookProcessoTests(unittest.TestCase):
    """O hook como o Claude Code o chama: JSON no stdin, código 2 e motivo no stderr quando bloqueia."""

    def rodar(self, dados):
        return subprocess.run(
            [sys.executable, "-I", os.path.join(FLUXO, "hooks", "guard.py")],
            input=json.dumps(dados), capture_output=True, text=True, encoding="utf-8",
        )

    def test_bloqueia_com_codigo_2_e_libera_com_0(self):
        with ProjetoTemporario(PERFIL) as raiz:
            r = self.rodar({**chamada("Bash", command="git push"), "cwd": raiz})
            self.assertEqual(r.returncode, 2)
            self.assertIn("git push", r.stderr)
            self.assertEqual(self.rodar({**chamada("Bash", command="git status"), "cwd": raiz}).returncode, 0)

    def test_perfil_invalido_nao_bloqueia(self):
        with ProjetoTemporario({"nome": "X"}) as raiz:
            with open(os.path.join(raiz, ".claude", "projeto.json"), "w") as f:
                f.write("{")
            r = self.rodar({**chamada("Bash", command="git push"), "cwd": raiz})
            self.assertEqual(r.returncode, 0)
            self.assertIn("inválido", r.stderr)


class PerfilPonteTests(unittest.TestCase):
    """O guard genérico com exemplos/ponte/projeto.json bloqueia o mesmo que o guard.py original da Ponte."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(RAIZ_REPO, "exemplos", "ponte", "projeto.json"), encoding="utf-8") as f:
            cls.perfil = json.load(f)
        cls.excluido = "5" + "-Acme.API.Ponte"  # montado em tempo de execução: o nome literal é bloqueado no editor

    def bloqueado(self, dados, raiz):
        try:
            guard.verificar(dados, raiz, self.perfil, obter_diff=lambda _: "")
            return False
        except guard.Bloqueio:
            return True

    def test_equivalente_ao_guard_original(self):
        with ProjetoTemporario(self.perfil) as raiz:
            pai = os.path.dirname(raiz)
            casos = [
                (chamada("Read", file_path=os.path.join(pai, self.excluido, "x.cs")), True),
                (chamada("Bash", command=f"ls ../{self.excluido}"), True),
                (chamada("Grep", pattern="x", path=pai), True),
                (chamada("Grep", pattern="x", path=raiz), False),
                (chamada("Edit", file_path=os.path.join(raiz, "4-infrastructure", "Master", "Acme.ProvedorAExtended", "Api", "ClaimsApi.cs")), True),
                (chamada("Edit", file_path=os.path.join(raiz, "4-infrastructure", "Master", "Acme.ProvedorA", "Client", "ApiClient.cs")), True),
                (chamada("Edit", file_path=os.path.join(raiz, "4-infrastructure", "Master", "Acme.ProvedorAExtended", "Client", "ApiClient.Custom.cs")), False),
                (chamada("Edit", file_path=os.path.join(raiz, "3-core", "Acme.Ponte.Service", "X.cs")), False),
                (chamada("Read", file_path=os.path.join(raiz, ".claude", "local", "token" + ".txt")), True),
                (chamada("Bash", command="python -I .claude/skills/proxima-task/scripts/chamar.py < lote.json"), False),
                (chamada("Bash", command="git push"), True),
                (chamada("Bash", command="git log --oneline master..HEAD"), False),
            ]
            for dados, esperado in casos:
                with self.subTest(dados=dados):
                    self.assertEqual(self.bloqueado(dados, raiz), esperado)


if __name__ == "__main__":
    unittest.main()
