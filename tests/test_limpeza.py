"""Limpeza do fim do fluxo (scripts/limpeza.py). Tudo em pastas temporárias; nada do usuário é tocado."""
import contextlib
import io
import json
import os
import subprocess
import time
import unittest

from apoio import ProjetoTemporario

import limpeza

DIA = 86400
PERFIL = {"nome": "X", "stacks": ["python"], "comandos": {"teste": "x"}}


def escrever(caminho, texto="x", dias=0):
    os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)
    envelhecer(caminho, dias)


def envelhecer(caminho, dias):
    quando = time.time() - dias * DIA
    os.utime(caminho, (quando, quando), follow_symlinks=False) if os.name != "nt" else os.utime(caminho, (quando, quando))


def git(*args, cwd="."):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                   cwd=cwd, check=True, capture_output=True)


def foto(raiz):
    return sorted((os.path.join(p, n), os.lstat(os.path.join(p, n)).st_mtime_ns)
                  for p, pastas, nomes in os.walk(raiz) if ".git" not in p for n in nomes)


class Base(unittest.TestCase):
    def iniciar(self, com_git=True, **extra):
        ctx = ProjetoTemporario({**PERFIL, **extra})
        self.raiz = os.path.realpath(ctx.__enter__())
        self.addCleanup(ctx.__exit__)
        if com_git:
            git("init", "-q", "-b", "main")
            escrever(".gitignore", ".claude/local/\nsaida/\n")
            escrever("app.py")
            git("add", "-A")
            git("commit", "-qm", "base")

    def projeto(self):
        return limpeza.Projeto(self.raiz, limpeza.perfil_mod.carregar(self.raiz)[1])

    def classes(self, *escopo):
        return {i["caminho"]: i["classe"] for i in self.projeto().itens(*escopo)}

    def cli(self, *args):
        saida, erro = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
            codigo = limpeza.main(list(args))
        return codigo, saida.getvalue(), erro.getvalue()


class LimpezaDoProjetoTests(Base):
    def test_registrado_sai_e_aparece_no_resumo(self):  # CA-1
        self.iniciar()
        self.assertEqual(self.cli("registrar", "saida/teste.log", "--demanda", "d", "--tarefa", "T1")[0], 0)
        escrever("saida/teste.log", "abc")
        codigo, saida, _ = self.cli("aplicar", "--demanda", "d")
        self.assertEqual(codigo, 0)
        self.assertIn("apagado: saida/teste.log", saida)
        self.assertFalse(os.path.exists("saida/teste.log"))
        self.assertEqual(self.projeto().registro, [])

    def test_registrar_recusa_existente_protegido_e_fora(self):
        self.iniciar()
        for caminho in ("app.py", "docs/demandas/x.log", ".env", "../fora.log", ".git/x"):
            self.assertEqual(self.cli("registrar", caminho, "--demanda", "d")[0], 2, caminho)
        self.assertEqual(self.projeto().registro, [])

    def test_listar_nao_altera_nada(self):  # CA-2
        self.iniciar(limpeza={"descartaveis": ["*.trace"]})
        escrever(".claude/local/tmp/d/T1/a.log", dias=30)
        escrever("x.trace")
        escrever("solto.txt")
        antes = foto(self.raiz)
        for args in ((), ("--json",), ("--demanda", "d"), ("--demanda", "d", "--tarefa", "T1")):
            self.assertEqual(self.cli("listar", *args)[0], 0)
        self.assertEqual(foto(self.raiz), antes)

    def test_desconhecido_fica_como_duvida(self):  # CA-3
        self.iniciar()
        escrever("rascunho.txt")
        escrever(".claude/local/video/voz.wav")
        self.assertEqual(self.classes(), {"rascunho.txt": "duvida", ".claude/local/video": "duvida"})
        self.assertEqual(self.cli("aplicar")[0], 0)
        self.assertTrue(os.path.exists("rascunho.txt") and os.path.exists(".claude/local/video/voz.wav"))
        codigo, _, _ = self.cli("aplicar", "--aprovar", "rascunho.txt")
        self.assertEqual((codigo, os.path.exists("rascunho.txt"), os.path.exists(".claude/local/video/voz.wav")), (0, False, True))

    def test_pasta_com_parte_classificada_mostra_o_resto(self):
        self.iniciar()
        self.cli("registrar", ".claude/local/logs/a.log", "--demanda", "d")
        escrever(".claude/local/logs/a.log")
        escrever(".claude/local/logs/b.log")
        self.assertEqual(self.classes("d"), {".claude/local/logs/a.log": "descartavel", ".claude/local/logs/b.log": "duvida"})

    def test_protegidos_sao_recusados(self):  # CA-4
        self.iniciar(protecao={"segredos": {"arquivos": ["segredo.txt"]}, "diretorios_proibidos": ["legado"]},
                     validacao={"tipo": "nenhuma", "dados": "dados/teste.md"})
        alvos = ["app.py", "segredo.txt", "docs/demandas/d/01.md", "dados/teste.md", "legado/x", ".env.local",
                 ".claude/settings.local.json", ".claude/projeto.json", ".git/config"]
        for a in alvos:
            if not os.path.exists(a):
                escrever(a)
        escrever("pasta/sub/.env")
        for a in alvos + [".", "docs", "dados", ".claude", ".git", "pasta", ".claude/local", "../x", os.path.dirname(self.raiz)]:
            codigo, _, erro = self.cli("aplicar", "--aprovar", a)
            self.assertEqual(codigo, 1, a)
            self.assertIn("recusado", erro)
        for a in alvos + ["pasta/sub/.env"]:
            self.assertTrue(os.path.exists(a), a)

    def test_maiusculas_nao_driblam_a_protecao(self):
        self.iniciar(protecao={"segredos": {"arquivos": ["Segredo.txt"]}})
        for a in ("APP.PY", "segredo.TXT", ".Env"):  # em disco que ignora maiúsculas seriam os próprios protegidos
            escrever(a)
            self.assertEqual(self.cli("aplicar", "--aprovar", a)[0], 1, a)

    def test_registro_nao_vale_para_arquivo_criado_depois(self):
        self.iniciar()
        self.cli("registrar", "saida/nota.txt", "--demanda", "d", "--tarefa", "T1")
        self.cli("registrar", "saida/outra.txt", "--demanda", "d", "--tarefa", "T2")
        self.assertEqual(self.cli("aplicar", "--demanda", "d", "--tarefa", "T1")[0], 0)
        self.assertEqual([i["caminho"] for i in self.projeto().registro], ["saida/outra.txt"])
        escrever("saida/nota.txt")
        self.cli("aplicar", "--demanda", "d")
        self.assertTrue(os.path.exists("saida/nota.txt"))

    def test_repositorio_aninhado_e_protegido(self):
        self.iniciar()
        escrever("outro/trabalho.py")
        git("init", "-q", cwd="outro")
        self.assertEqual(self.cli("aplicar", "--aprovar", "outro")[0], 1)
        self.assertEqual(self.cli("aplicar", "--aprovar", "outro/trabalho.py")[0], 1)
        self.assertTrue(os.path.exists("outro/trabalho.py"))

    @unittest.skipIf(os.name == "nt", "link simbólico exige privilégio no Windows")
    def test_link_para_fora_preserva_o_destino(self):  # CA-5
        self.iniciar()
        with ProjetoTemporario() as fora:
            escrever(os.path.join(fora, "sub", "valioso.txt"))
            os.chdir(self.raiz)
            os.makedirs(".claude/local/tmp/d/T1")
            os.symlink(fora, ".claude/local/tmp/d/T1/pasta")
            os.symlink(os.path.join(fora, "sub", "valioso.txt"), ".claude/local/tmp/d/T1/arquivo")
            os.symlink(fora, "atalho")
            self.assertEqual(self.cli("aplicar", "--demanda", "d", "--aprovar", "atalho/sub/valioso.txt")[0], 1)
            self.assertFalse(os.path.exists(".claude/local/tmp/d/T1"))
            self.assertTrue(os.path.exists(os.path.join(fora, "sub", "valioso.txt")))
            # a própria pasta de temporários como link: nada dentro dela é do projeto
            os.rmdir(".claude/local/tmp/d") if os.path.isdir(".claude/local/tmp/d") else None
            os.rmdir(".claude/local/tmp")
            os.symlink(fora, ".claude/local/tmp")
            self.assertEqual(self.cli("aplicar", "--demanda", "sub")[0], 0)
            self.assertTrue(os.path.exists(os.path.join(fora, "sub", "valioso.txt")))

    def test_prazo_dos_logs_de_outras_execucoes(self):  # CA-6
        self.iniciar()
        for nome in ("seis.log", "oito.log"):
            self.cli("registrar", f"saida/{nome}", "--demanda", "antiga")
        escrever("saida/seis.log", dias=6)
        escrever("saida/oito.log", dias=8)
        escrever(".claude/local/servico.log", dias=8)
        self.assertEqual(self.cli("aplicar", "--demanda", "nova")[0], 0)
        self.assertTrue(os.path.exists("saida/seis.log"))
        self.assertFalse(os.path.exists("saida/oito.log"))
        self.assertFalse(os.path.exists(".claude/local/servico.log"))

    def test_arquivo_antigo_em_temporario_recente_nao_sai(self):
        self.iniciar()
        escrever(".claude/local/tmp/outra/T1/extraido.txt", dias=900)
        self.cli("aplicar", "--demanda", "d")
        self.assertTrue(os.path.exists(".claude/local/tmp/outra/T1/extraido.txt"))

    def test_manter_vence_descartavel(self):  # CA-7
        self.iniciar(limpeza={"descartaveis": ["saida/**"], "manter": ["saida/base/**", "**/fica.txt"]})
        escrever("saida/a/b.log")
        escrever("saida/base/ref.png")
        escrever(".claude/local/tmp/d/T1/fica.txt")
        escrever(".claude/local/tmp/d/T1/sai.txt")
        self.assertEqual(self.cli("aplicar", "--demanda", "d")[0], 0)
        self.assertFalse(os.path.exists("saida/a/b.log") or os.path.exists(".claude/local/tmp/d/T1/sai.txt"))
        self.assertTrue(os.path.exists("saida/base/ref.png") and os.path.exists(".claude/local/tmp/d/T1/fica.txt"))
        self.assertEqual(self.cli("aplicar", "--aprovar", "saida")[0], 1)

    def test_tarefa_so_mexe_no_que_criou(self):  # RF-4
        self.iniciar(limpeza={"descartaveis": ["*.trace"]})
        for a in (".claude/local/tmp/d/T1/a", ".claude/local/tmp/d/T2/a", ".claude/local/tmp/velha/T1/a", "x.trace", "novo.py"):
            escrever(a, dias=30)
        for p in (".claude/local/tmp/velha/T1",):
            envelhecer(p, 30)
        self.assertEqual(self.classes("d", "T1"), {".claude/local/tmp/d/T1": "descartavel"})

    def test_sem_git_so_sai_o_que_o_fluxo_criou(self):
        self.iniciar(com_git=False, limpeza={"descartaveis": ["*.log"]})
        escrever("a.log")
        escrever(".claude/local/tmp/d/T1/a")
        self.assertEqual(self.cli("aplicar", "--demanda", "d", "--aprovar", "a.log")[0], 1)
        self.assertTrue(os.path.exists("a.log"))
        self.assertFalse(os.path.exists(".claude/local/tmp/d/T1"))

    def test_registro_corrompido_e_json(self):
        self.iniciar()
        escrever(".claude/local/limpeza.jsonl", '{"caminho": 1}\nlixo\n[]\n{"caminho":"saida/a","demanda":"d"}\n')
        escrever("saida/a")
        codigo, saida, erro = self.cli("listar", "--demanda", "d", "--json")
        self.assertEqual((codigo, erro.count("ilegível")), (0, 3))
        self.assertEqual([(i["caminho"], i["classe"]) for i in json.loads(saida)], [("saida/a", "descartavel")])

    def test_sem_perfil_e_perfil_invalido(self):
        with ProjetoTemporario():
            self.assertEqual(self.cli("aplicar")[0], 2)
        with ProjetoTemporario({**PERFIL, "limpeza": {"descartaveis": ["**"]}}):
            self.assertEqual(self.cli("aplicar")[0], 2)

    @unittest.skipIf(os.name == "nt", "permissão POSIX")
    def test_pasta_somente_leitura_e_falha_nao_interrompe(self):
        self.iniciar()
        escrever(".claude/local/tmp/d/T1/mod/a.go")
        os.chmod(".claude/local/tmp/d/T1/mod", 0o500)
        escrever(".claude/local/tmp/d/T2/b")
        self.assertEqual(self.cli("aplicar", "--demanda", "d")[0], 0)
        self.assertFalse(os.path.exists(".claude/local/tmp/d/T1") or os.path.exists(".claude/local/tmp/d/T2"))

    def test_padroes(self):
        for padrao, casa, nao in (("*.log", "a.log", "p/a.log"), ("**/*.log", "a.log", "a.logs"), ("**/*.log", "p/q/a.log", "p/a.txt"),
                                  ("p/**", "p/q/a", "pp/a"), ("a?.txt", "ab.txt", "a/.txt"), ("a+b", "a+b", "aab")):
            rx = limpeza.regex_do_padrao(padrao)
            self.assertTrue(rx.match(casa) and not rx.match(nao), padrao)


@unittest.skipIf(os.name == "nt", "formato conhecido só em Linux e macOS")
class SessoesDeIaTests(Base):
    def setUp(self):
        self.iniciar()
        ctx = ProjetoTemporario()
        self.tmp = os.path.realpath(ctx.__enter__())
        self.addCleanup(ctx.__exit__)
        os.chdir(self.raiz)
        self.claude = os.path.join(self.tmp, f"claude-{os.getuid()}")

    def sessao(self, nome="s/123456789012", dias=3, arquivo="a.txt"):
        pasta = os.path.join(self.claude, *nome.split("/"))
        os.makedirs(pasta, exist_ok=True)
        if arquivo:
            escrever(os.path.join(pasta, "scratchpad", arquivo), dias=dias)
            envelhecer(os.path.join(pasta, "scratchpad"), dias)
        envelhecer(pasta, dias)
        return pasta

    def itens(self, atual=None, em_uso=()):
        return limpeza.itens_ia(atual, [self.tmp], em_uso=em_uso)

    def aplicar(self, *aprovados, **kw):
        return limpeza.aplicar(self.projeto(), aprovados=aprovados, externos=self.itens(**kw))

    def test_recente_em_uso_ou_atual_e_recusada(self):  # CA-12
        recente, antiga = self.sessao("s/111111111111", dias=0.9), self.sessao()
        dentro = os.path.join(antiga, "scratchpad")
        for pasta, kw in ((recente, {}), (antiga, {"atual": dentro}), (antiga, {"em_uso": {dentro + "/a.txt"}})):
            _, apagados, problemas = self.aplicar(pasta, **kw)
            self.assertEqual((apagados, len(problemas)), ([], 1), kw)
            self.assertTrue(os.path.exists(pasta))

    def test_arquivo_novo_no_fundo_conta_como_recente(self):
        pasta = self.sessao()
        escrever(os.path.join(pasta, "scratchpad", "novo.txt"))
        envelhecer(os.path.join(pasta, "scratchpad"), 3)
        self.assertEqual([i["classe"] for i in self.itens()], ["protegido"])

    def test_so_a_aprovada_sai(self):  # CA-13
        a, b = self.sessao("s/111111111111"), self.sessao("-dados-repos-x/" + "0a1b2c3d-0000-1111-2222-333344445555")
        self.assertEqual([i["classe"] for i in self.itens()], ["duvida", "duvida"])
        self.assertEqual(self.aplicar()[1], [])
        self.assertEqual(self.aplicar(b)[1], [b])
        self.assertTrue(os.path.exists(a))

    def test_historico_memoria_e_formato_desconhecido_sao_recusados(self):  # CA-14
        casa = os.path.join(self.tmp, "casa", ".claude", "projects", "x", "memory")
        escrever(os.path.join(casa, "MEMORY.md"), dias=90)
        self.sessao()
        outro = self.sessao("bash-edit-diff/123456789012")
        for alvo in (casa, os.path.join(self.tmp, "casa", ".claude"), outro, self.claude, os.path.join(self.claude, "s")):
            _, apagados, problemas = self.aplicar(alvo)
            self.assertEqual((apagados, len(problemas)), ([], 1), alvo)
            self.assertTrue(os.path.exists(alvo))

    def test_sem_pasta_conhecida(self):  # CA-15
        self.assertEqual(self.itens(), [])

    def test_link_no_lugar_da_sessao_e_ignorado(self):
        alvo = os.path.join(self.tmp, "valioso")
        escrever(os.path.join(alvo, "x"), dias=9)
        os.makedirs(os.path.join(self.claude, "s"))
        os.symlink(alvo, os.path.join(self.claude, "s", "123456789012"))
        self.assertEqual(self.itens(), [])

    def test_destaca_copia_de_trabalho(self):
        self.sessao(arquivo="env.bak")
        self.assertTrue(any("confira antes" in d and "env.bak" in d for d in self.itens()[0]["detalhes"]))

    @unittest.skipUnless(os.path.isdir("/proc/self/fd"), "só Linux")
    def test_processo_com_arquivo_aberto_aparece_em_uso(self):
        pasta = self.sessao()
        with open(os.path.join(pasta, "scratchpad", "a.txt"), encoding="utf-8"):
            self.assertEqual(self.itens(em_uso=None)[0]["motivo"], "em uso por um processo")


class WorktreeTests(Base):
    def test_worktree_so_sai_sem_perda(self):  # CA-16
        self.iniciar()
        for nome in ("limpo", "sujo", "exclusivo"):
            git("worktree", "add", "-q", "-b", nome, f".claude/worktrees/{nome}")
        escrever(".claude/worktrees/sujo/novo.txt")
        escrever(".claude/worktrees/exclusivo/novo.txt")
        git("add", "-A", cwd=".claude/worktrees/exclusivo")
        git("commit", "-qm", "x", cwd=".claude/worktrees/exclusivo")
        itens = limpeza.itens_worktree(self.raiz, em_uso=())
        self.assertEqual({os.path.basename(i["caminho"]): i["motivo"] for i in itens},
                         {"limpo": "worktree de agente (a branch fica)", "sujo": "tem alteração pendente",
                          "exclusivo": "tem commit que só existe nele"})
        _, apagados, problemas = limpeza.aplicar(self.projeto(), aprovados=[i["caminho"] for i in itens], externos=itens)
        self.assertEqual(([os.path.basename(a) for a in apagados], len(problemas)), (["limpo"], 2))
        self.assertTrue(os.path.exists(".claude/worktrees/sujo/novo.txt"))
        git("rev-parse", "limpo")
        # sem --ia, worktree é configuração do host: recusado
        self.assertEqual(self.cli("aplicar", "--aprovar", ".claude/worktrees/sujo")[0], 1)


class RestosTests(Base):
    def test_sobra_commitada_na_branch(self):  # CA-8
        self.iniciar()
        git("checkout", "-qb", "d")
        escrever("execucao.log")
        escrever("tests/mock_solto.json")
        escrever("tests/mock_usado.json")
        escrever("tests/test_a.py", "abrir('mock_usado.json')\n")
        git("add", "-A")
        git("commit", "-qm", "x")
        codigo, saida, _ = self.cli("restos", "--base", "main")
        self.assertEqual(codigo, 1)
        self.assertIn("execucao.log sobra", saida)
        self.assertIn("mock_solto.json mock que nenhum", saida)
        self.assertNotIn("mock_usado", saida)
        self.assertEqual(self.cli("restos", "--base", "nao-existe")[0], 2)
        self.assertEqual(self.cli("restos", "--base=--output=x")[0], 2)

    def test_only_no_diff_com_linha(self):  # CA-9
        self.iniciar()
        escrever("a.test.ts", "it('antigo', () => {});\nit.only('ja existia', f);\n")
        git("add", "-A")
        git("commit", "-qm", "x")
        escrever("a.test.ts", "it('antigo', () => {});\nit.only('ja existia', f);\n\n  it.only('novo', f);\n")
        escrever("com espaço.js", "\nconsole.log(1)\n")
        escrever("util.py", "breakpoint()\nprint('resultado')\n")
        codigo, saida, _ = self.cli("restos")
        self.assertEqual(codigo, 1)
        self.assertEqual(sorted(saida.split("\n")[:-1]), ["a.test.ts:4 teste marcado para rodar sozinho",
                                                          "com espaço.js:2 console.log/debug", "util.py:1 ponto de parada"])

    def test_diff_limpo(self):
        self.iniciar()
        self.assertEqual(self.cli("restos")[0], 0)

    def test_linha_que_parece_cabecalho_de_diff(self):
        diff = "+++ b/a.js\n@@ -1 +1,2 @@\n--- x\n+++ b/falso.js\n+console.log(1)\n"
        self.assertEqual(list(limpeza.linhas_novas(diff)), [("a.js", 1, "++ b/falso.js"), ("a.js", 2, "console.log(1)")])


if __name__ == "__main__":
    unittest.main()
