"""Esteira de deploy declarativo de banco: scripts de stack-db-deploy/templates/esteira e os modelos do Azure Pipelines e do GitHub Actions.

O caminho com banco de verdade (SQL Server 2022 e PostgreSQL 18 em Docker) é validado à mão; aqui ficam as regras
que não dependem de banco: montagem do schema PG, leitura dos relatórios, bloqueios de configuração e o comentário no PR.
"""
import contextlib
import http.server
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

from apoio import RAIZ_REPO

ESTEIRA = os.path.join(RAIZ_REPO, "plugins", "stack-db-deploy", "templates", "esteira")
AZURE = os.path.join(RAIZ_REPO, "plugins", "azure-pipelines", "templates")
GITHUB = os.path.join(RAIZ_REPO, "plugins", "github-actions", "templates")
sys.path.insert(0, ESTEIRA)
import montar_schema_pg as msp  # noqa: E402
import resumir_diff as rd  # noqa: E402


def _carregar(nome, caminho):  # os dois comentar_pr.py têm o mesmo nome de módulo
    spec = importlib.util.spec_from_file_location(nome, caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


comentar_pr = _carregar("comentar_pr_azure", os.path.join(AZURE, "db-deploy", "comentar_pr.py"))
comentar_pr_gh = _carregar("comentar_pr_github", os.path.join(GITHUB, "db-deploy", "comentar_pr.py"))

DEPLOY_REPORT = """﻿<?xml version="1.0" encoding="utf-8"?><DeploymentReport xmlns="http://schemas.microsoft.com/sqlserver/dac/DeployReport/2012/02"><Alerts><Alert Name="DataIssue"><Issue Value="The column [dbo].[Cliente].[Apelido] is being dropped, data loss could occur." Id="1" /></Alert></Alerts><Operations><Operation Name="Alter"><Item Value="[dbo].[Cliente]" Type="SqlTable"><Issue Id="1" /></Item><Item Value="[dbo].[VCliente]" Type="SqlView" /></Operation><Operation Name="Drop"><Item Value="[dbo].[Velha]" Type="SqlTable" /></Operation></Operations></DeploymentReport>"""
DEPLOY_REPORT_VAZIO = """<?xml version="1.0" encoding="utf-8"?><DeploymentReport xmlns="http://schemas.microsoft.com/sqlserver/dac/DeployReport/2012/02"><Alerts /></DeploymentReport>"""
PLANO_PG = {"groups": [{"steps": [
    {"sql": "DROP VIEW IF EXISTS v_cliente RESTRICT;", "type": "view", "operation": "recreate", "path": "public.v_cliente"},
    {"sql": "ALTER TABLE cliente DROP COLUMN apelido;", "type": "table.column", "operation": "drop", "path": "public.cliente.apelido"},
    {"sql": "ALTER TABLE cliente ADD COLUMN email text;", "type": "table.column", "operation": "create", "path": "public.cliente.email"},
    {"sql": "ALTER TABLE cliente ALTER COLUMN nome TYPE varchar(50);", "type": "table.column", "operation": "alter", "path": "public.cliente.nome"},
    {"sql": "DROP TABLE velha CASCADE;", "type": "table", "operation": "alter", "path": "public.velha"},
]}]}


def _ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def _rodar(func, *args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = func(list(args))
    return rc, out.getvalue(), err.getvalue()


class MontarSchemaPgTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dbdeploy-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.schema = os.path.join(self.dir, "schema")

    def _arq(self, rel, texto, modo="w"):
        caminho = os.path.join(self.schema, rel)
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, modo, encoding="utf-8-sig" if rel.endswith("bom.sql") else "utf-8", newline="") as f:
            f.write(texto)

    def test_ordem_de_dependencia_e_nextval_sem_prefixo(self):
        self._arq("views/v.sql", "CREATE VIEW v AS SELECT 1;")
        self._arq("tables/b.sql", "CREATE TABLE b (id int DEFAULT nextval('public.b_seq'::regclass));\r\n")
        self._arq("tables/a_bom.sql", "CREATE TABLE a (id int DEFAULT nextval('\"public\".a_seq'::regclass));")
        self._arq("types/t.sql", "CREATE TYPE t AS ENUM ('x');")
        saida = os.path.join(self.dir, "out", "main.sql")
        rc, out, _ = _rodar(msp.main, "--pasta", self.schema, "--saida", saida)
        self.assertEqual(rc, 0)
        self.assertIn("4 arquivo(s)", out)
        self.assertIn("removido de 2 nextval", out)
        texto = _ler(saida)
        posicoes = [texto.index(m) for m in ("-- types/t.sql", "-- tables/a_bom.sql", "-- tables/b.sql", "-- views/v.sql")]
        self.assertEqual(posicoes, sorted(posicoes))
        self.assertNotIn("public", texto)
        self.assertNotIn("\r", texto)
        self.assertNotIn("﻿", texto)

    def test_subpasta_fora_da_ordem_e_arquivo_solto_sao_erro(self):
        self._arq("tables/a.sql", "CREATE TABLE a (id int);")
        self._arq("procedures/p.sql", "CREATE PROCEDURE p() LANGUAGE sql AS $$ SELECT 1 $$;")
        rc, _, err = _rodar(msp.main, "--pasta", self.schema, "--saida", os.path.join(self.dir, "m.sql"))
        self.assertEqual(rc, 1)
        self.assertIn("procedures", err)
        shutil.rmtree(os.path.join(self.schema, "procedures"))
        self._arq("solto.sql", "SELECT 1;")
        rc, _, err = _rodar(msp.main, "--pasta", self.schema, "--saida", os.path.join(self.dir, "m.sql"))
        self.assertEqual(rc, 1)
        self.assertIn("solto.sql", err)

    def test_pasta_vazia_ou_ausente_e_erro(self):
        os.makedirs(os.path.join(self.schema, "tables"))
        self.assertEqual(_rodar(msp.main, "--pasta", self.schema, "--saida", os.path.join(self.dir, "m.sql"))[0], 1)
        self.assertEqual(_rodar(msp.main, "--pasta", os.path.join(self.dir, "nada"), "--saida", os.path.join(self.dir, "m.sql"))[0], 1)


class ResumirDiffTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dbdeploy-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def _arq(self, nome, texto):
        caminho = os.path.join(self.dir, nome)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(texto)
        return caminho

    def test_sqlserver_alerta_e_drop_de_tabela_sao_perda(self):
        rel = self._arq("r.xml", DEPLOY_REPORT)
        saida = os.path.join(self.dir, "resumo.md")
        rc, out, _ = _rodar(rd.main, "--motor", "sqlserver", "--relatorio", rel, "--banco", "Vendas", "--saida", saida)
        self.assertEqual(rc, 0)
        self.assertTrue(out.startswith("<!-- db-deploy:Vendas -->\n"))
        self.assertIn("**3 operação(ões).**", out)
        self.assertIn("Perda de dados possível (2)", out)
        self.assertIn("[Apelido] is being dropped", out)
        self.assertIn("Tabela [dbo].[Velha] removida.", out)
        self.assertEqual(_ler(saida), out)
        rc, _, err = _rodar(rd.main, "--motor", "sqlserver", "--relatorio", rel, "--bloquear-perda")
        self.assertEqual(rc, 3)
        self.assertIn("liberação não foi aprovada", err)

    def test_postgres_drop_tipo_e_cascade_sao_perda_view_recriada_nao(self):
        rel = self._arq("p.json", json.dumps(PLANO_PG))
        ops, perdas = rd.ler_postgres(rel)
        self.assertEqual(len(ops), 5)
        self.assertEqual(len(perdas), 3)
        self.assertTrue(any("apelido" in p for p in perdas))
        self.assertTrue(any("mudança de tipo" in p and "nome" in p for p in perdas))
        self.assertTrue(any("CASCADE" in p for p in perdas))  # o pgschema não marca como drop
        self.assertFalse(any("v_cliente" in p for p in perdas))

    def test_exigir_vazio_prova_convergencia(self):
        vazio = self._arq("v.xml", DEPLOY_REPORT_VAZIO)
        rc, out, _ = _rodar(rd.main, "--motor", "sqlserver", "--relatorio", vazio, "--exigir-vazio", "--bloquear-perda")
        self.assertEqual(rc, 0)
        self.assertIn("Nenhuma operação", out)
        rc, _, _ = _rodar(rd.main, "--motor", "postgres", "--relatorio", self._arq("p.json", json.dumps(PLANO_PG)), "--exigir-vazio")
        self.assertEqual(rc, 4)
        rc, _, _ = _rodar(rd.main, "--motor", "postgres", "--relatorio", self._arq("vazio.json", '{"groups": null}'), "--exigir-vazio")
        self.assertEqual(rc, 0)

    def test_relatorio_ilegivel_sai_com_1(self):
        self.assertEqual(_rodar(rd.main, "--motor", "sqlserver", "--relatorio", self._arq("x.xml", "<quebrado"))[0], 1)
        self.assertEqual(_rodar(rd.main, "--motor", "postgres", "--relatorio", os.path.join(self.dir, "nao.json"))[0], 1)


@unittest.skipUnless(shutil.which("bash"), "precisa de bash")
class BloqueiosDosScriptsShellTests(unittest.TestCase):
    """Recusas que acontecem antes de qualquer conexão — nenhuma ferramenta de banco é chamada."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="dbdeploy-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.artefato = os.path.join(self.dir, "main.sql")
        open(self.artefato, "w").close()

    def _bash(self, script, *args, **env):
        base = {"PATH": os.environ.get("PATH", ""), "HOME": self.dir}
        r = subprocess.run(["bash", os.path.join(ESTEIRA, script), *args], env={**base, **env},
                           capture_output=True, text=True, cwd=self.dir, timeout=60)
        return r.returncode, r.stderr

    def _aplicar(self, **env):
        padrao = dict(MOTOR="postgres", MODO="prova", DB_HOST="h", DB_PORTA="5432", DB_BANCO="pr_1_x_2", DB_USUARIO="u",
                      DB_SENHA="segredo-que-nao-aparece", PASTA=self.dir, ARTEFATO=self.artefato, PLANO_BANCO="p")
        return self._bash("aplicar.sh", **{**padrao, **env})

    def test_banco_temporario_so_aceita_pr(self):
        val = dict(MOTOR="postgres", VAL_HOST="h", VAL_PORTA="5432", VAL_USUARIO="u", VAL_SENHA="s")
        for nome in ("producao", "pr_", "PR_1_X", "pr_1;drop", "pr_1 x", ""):
            rc, err = self._bash("banco_temporario.sh", "dropar", nome, **val)
            self.assertEqual(rc, 2, nome)
        rc, err = self._bash("banco_temporario.sh", "apagar", "pr_1_x_2", **val)
        self.assertEqual(rc, 2)

    def test_aplicar_recusa_configuracao_perigosa(self):
        casos = [
            (dict(DB_BANCO="vendas"), "MODO=prova só em banco temporário"),
            (dict(MODO="deploy", AMBIENTE="prd", BACKUP_DIR="/b"), "não aponta para banco pr_"),
            (dict(MODO="deploy", DB_BANCO="vendas", AMBIENTE="prd"), "deploy sem BACKUP_DIR"),
            (dict(MODO="deploy", DB_BANCO="vendas", BACKUP_DIR="/b"), "AMBIENTE obrigatória"),
            (dict(LIBERAR_PERDA="sim"), "LIBERAR_PERDA deve ser"),
            (dict(MOTOR="oracle"), "MOTOR deve ser"),
            (dict(ARTEFATO=os.path.join(self.dir, "nao.dacpac")), "artefato não encontrado"),
            (dict(DB_SENHA=""), "DB_SENHA obrigatória"),
        ]
        for env, msg in casos:
            rc, err = self._aplicar(**env)
            self.assertEqual(rc, 2, env)
            self.assertIn(msg, err, env)
            self.assertNotIn("segredo-que-nao-aparece", err)


class _Falso(http.server.BaseHTTPRequestHandler):
    threads = []
    chamadas = []
    status = 200
    get = None  # função(caminho) → corpo; padrão: formato do Azure DevOps ({"value": threads})

    def log_message(self, *a):
        pass

    def _responder(self, corpo):
        dados = json.dumps(corpo).encode()
        self.send_response(self.status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def _registrar(self):
        n = int(self.headers.get("Content-Length") or 0)
        corpo = json.loads(self.rfile.read(n)) if n else None
        _Falso.chamadas.append((self.command, self.path, corpo, self.headers.get("Authorization")))
        return corpo

    def do_GET(self):
        self._registrar()
        self._responder(_Falso.get(self.path) if _Falso.get else {"value": _Falso.threads})

    def do_PATCH(self):
        self._registrar()
        self._responder({})

    def do_POST(self):
        self._registrar()
        self._responder({"id": 99})


class ComentarPrTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), _Falso)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}/org/"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        _Falso.threads, _Falso.chamadas, _Falso.status, _Falso.get = [], [], 200, None
        self.dir = tempfile.mkdtemp(prefix="dbdeploy-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.resumo = os.path.join(self.dir, "resumo.md")
        with open(self.resumo, "w", encoding="utf-8") as f:
            f.write("<!-- db-deploy:vendas -->\n### Prévia\n")
        self.env = {"SYSTEM_ACCESSTOKEN": "tok-secreto", "SYSTEM_COLLECTIONURI": self.url,
                    "SYSTEM_TEAMPROJECT": "Meu Projeto", "BUILD_REPOSITORY_ID": "repo-1",
                    "SYSTEM_PULLREQUEST_PULLREQUESTID": "42"}

    def _rodar(self, env):
        with mock.patch.dict(os.environ, env, clear=True):
            return _rodar(comentar_pr.main, "--arquivo", self.resumo)

    def test_atualiza_a_thread_do_mesmo_banco(self):
        _Falso.threads = [
            {"id": 1, "comments": [{"id": 1, "content": "<!-- db-deploy:outro -->"}]},
            {"id": 7, "isDeleted": True, "comments": [{"id": 1, "content": "<!-- db-deploy:vendas --> velho"}]},
            {"id": 8, "comments": [{"id": 3, "content": "<!-- db-deploy:vendas -->\nantigo"}]},
        ]
        rc, out, _ = self._rodar(self.env)
        self.assertEqual(rc, 0)
        self.assertIn("thread 8", out)
        metodo, caminho, corpo, auth = _Falso.chamadas[-1]
        self.assertEqual(metodo, "PATCH")
        self.assertIn("/org/Meu%20Projeto/_apis/git/repositories/repo-1/pullRequests/42/threads/8/comments/3?", caminho)
        self.assertEqual(corpo, {"content": "<!-- db-deploy:vendas -->\n### Prévia\n"})
        self.assertEqual(auth, "Bearer tok-secreto")

    def test_cria_thread_fechada_quando_nao_ha(self):
        rc, out, _ = self._rodar(self.env)
        self.assertEqual(rc, 0)
        metodo, caminho, corpo, _ = _Falso.chamadas[-1]
        self.assertEqual(metodo, "POST")
        self.assertEqual(corpo["status"], "closed")
        self.assertEqual(corpo["comments"][0]["parentCommentId"], 0)

    def test_fora_de_pr_nao_faz_nada(self):
        env = dict(self.env)
        del env["SYSTEM_PULLREQUEST_PULLREQUESTID"]
        self.assertEqual(self._rodar(env)[0], 0)
        self.assertEqual(_Falso.chamadas, [])

    def test_configuracao_faltando_ou_marcador_errado_sai_com_2(self):
        env = dict(self.env)
        del env["SYSTEM_ACCESSTOKEN"]
        rc, _, err = self._rodar(env)
        self.assertEqual(rc, 2)
        self.assertIn("SYSTEM_ACCESSTOKEN", err)
        with open(self.resumo, "w", encoding="utf-8") as f:
            f.write("sem marcador\n")
        self.assertEqual(self._rodar(self.env)[0], 2)

    def test_erro_da_api_sai_com_1_sem_vazar_token(self):
        _Falso.status = 401
        rc, out, err = self._rodar(self.env)
        self.assertEqual(rc, 1)
        self.assertIn("HTTP 401", err)
        self.assertNotIn("tok-secreto", out + err)


class ComentarPrGithubTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), _Falso)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        _Falso.chamadas, _Falso.status, _Falso.get = [], 200, lambda caminho: []
        self.dir = tempfile.mkdtemp(prefix="dbdeploy-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.resumo = os.path.join(self.dir, "resumo.md")
        with open(self.resumo, "w", encoding="utf-8") as f:
            f.write("<!-- db-deploy:vendas -->\n### Prévia\n")
        self.env = {"GITHUB_TOKEN": "tok-secreto", "GITHUB_API_URL": self.url, "GITHUB_REPOSITORY": "org/repo", "PR_NUMERO": "12"}

    def _rodar(self, env):
        with mock.patch.dict(os.environ, env, clear=True):
            return _rodar(comentar_pr_gh.main, "--arquivo", self.resumo)

    def test_procura_o_marcador_em_todas_as_paginas_e_edita(self):
        pagina1 = [{"id": i, "body": "outro"} for i in range(100)]
        pagina2 = [{"id": 500, "body": "<!-- db-deploy:outro -->"}, {"id": 501, "body": "<!-- db-deploy:vendas -->\nvelho"}]
        _Falso.get = lambda caminho: pagina1 if caminho.endswith("&page=1") else pagina2
        rc, out, _ = self._rodar(self.env)
        self.assertEqual(rc, 0)
        self.assertIn("comentário 501", out)
        metodo, caminho, corpo, auth = _Falso.chamadas[-1]
        self.assertEqual((metodo, caminho), ("PATCH", "/repos/org/repo/issues/comments/501"))
        self.assertEqual(corpo, {"body": "<!-- db-deploy:vendas -->\n### Prévia\n"})
        self.assertEqual(auth, "Bearer tok-secreto")

    def test_cria_comentario_quando_nao_ha(self):
        rc, _, _ = self._rodar(self.env)
        self.assertEqual(rc, 0)
        self.assertEqual(_Falso.chamadas[-1][:2], ("POST", "/repos/org/repo/issues/12/comments"))

    def test_fora_de_pr_configuracao_e_erro_da_api(self):
        env = dict(self.env)
        del env["PR_NUMERO"]
        self.assertEqual(self._rodar(env)[0], 0)
        self.assertEqual(_Falso.chamadas, [])
        self.assertEqual(self._rodar({**self.env, "PR_NUMERO": "12; rm"})[0], 2)
        env = dict(self.env)
        del env["GITHUB_TOKEN"]
        self.assertEqual(self._rodar(env)[0], 2)
        _Falso.status = 403
        rc, out, err = self._rodar(self.env)
        self.assertEqual(rc, 1)
        self.assertIn("HTTP 403", err)
        self.assertNotIn("tok-secreto", out + err)


class ModeloAzurePipelinesTests(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(AZURE, "db-deploy.yml"), encoding="utf-8") as f:
            self.yml = f.read()

    def test_regras_da_esteira_no_modelo(self):
        for trecho in (
            "lockBehavior: sequential",
            "name: liberarPerdaDeDados",
            "LIBERAR_PERDA: ${{ parameters.liberarPerdaDeDados }}",
            "ne(variables['Build.Reason'], 'PullRequest')",  # deploy nunca em PR
            "eq(variables['Build.Reason'], 'PullRequest')",  # temporário só em PR
            "group: db-meubanco-pr",
            "- group: db-meubanco-${{ ambiente }}",  # credencial de deploy só no deployment job
            "MODO: prova",
            "MODO: deploy",
            "SYSTEM_ACCESSTOKEN: $(System.AccessToken)",
        ):
            self.assertIn(trecho, self.yml, trecho)
        self.assertNotIn("BlockOnPossibleDataLoss=False", self.yml)
        dropar = self.yml[self.yml.index("banco_temporario.sh\" dropar"):]
        self.assertIn("condition: always()", dropar.split("- script:")[0] if "- script:" in dropar else dropar)

    def test_mesmo_aplicar_no_pr_e_no_deploy_e_scripts_existem(self):
        self.assertEqual(self.yml.count('bash "$(Pipeline.Workspace)/banco/aplicar.sh"'), 2)
        for nome in ("aplicar.sh", "banco_temporario.sh", "montar_schema_pg.py", "resumir_diff.py"):
            self.assertTrue(os.path.isfile(os.path.join(ESTEIRA, nome)), nome)
        self.assertTrue(os.path.isfile(os.path.join(AZURE, "db-deploy", "comentar_pr.py")))

    def test_senhas_so_por_env_mapeado(self):
        for segredo in ("DB_SENHA", "VAL_SENHA", "ALVO_SENHA"):
            for linha in (l for l in self.yml.splitlines() if f"$({segredo})" in l):
                self.assertRegex(linha.strip(), rf"^[A-Z_]+: \$\({segredo}\)", linha)



class ModeloGithubActionsTests(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(GITHUB, "db-deploy.yml"), encoding="utf-8") as f:
            self.yml = f.read()
        with open(os.path.join(GITHUB, "db-deploy-ambiente.yml"), encoding="utf-8") as f:
            self.amb = f.read()

    def test_regras_da_esteira_no_modelo(self):
        for trecho in (
            "github.event.pull_request.head.repo.full_name == github.repository",  # fork não recebe segredos
            "pull-requests: write",
            "if: always() && env.TEMPORARIO != ''",  # drop sempre
            "MODO: prova",
            "liberar_perda: ${{ github.event_name == 'workflow_dispatch' && inputs.liberar_perda_de_dados }}",
            "if: github.ref == 'refs/heads/main' && github.event_name != 'pull_request'",
            "uses: ./.github/workflows/db-deploy-ambiente.yml",
        ):
            self.assertIn(trecho, self.yml, trecho)
        for trecho in ("workflow_call:", "environment: ${{ inputs.environment }}", "cancel-in-progress: false",
                       "MODO: deploy", "LIBERAR_PERDA: ${{ inputs.liberar_perda }}", "DB_SENHA: ${{ secrets.DB_SENHA }}"):
            self.assertIn(trecho, self.amb, trecho)
        self.assertNotIn("pull_request_target", self.yml)
        self.assertEqual(self.yml.count("needs: dev"), 1)
        self.assertEqual(self.yml.count("needs: hml"), 1)

    def test_mesmo_aplicar_e_nada_de_evento_interpolado_em_run(self):
        self.assertIn("bash banco/aplicar.sh", self.yml)
        self.assertIn("bash banco/aplicar.sh", self.amb)
        for texto in (self.yml, self.amb):
            for linha in texto.splitlines():
                if linha.strip().startswith("run:"):
                    self.assertNotIn("${{", linha, linha)  # injeção: contexto só por env


if __name__ == "__main__":
    unittest.main()
