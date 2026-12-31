import json
import os
import unittest

from apoio import FLUXO, RAIZ_REPO, ProjetoTemporario

import perfil


def _ler(arq):
    with open(arq, encoding="utf-8") as f:
        return json.load(f)


class PerfilTests(unittest.TestCase):
    def test_encontra_raiz_subindo_diretorios(self):
        with ProjetoTemporario({"nome": "X", "stacks": ["sql"]}) as raiz:
            sub = os.path.join(raiz, "a", "b")
            os.makedirs(sub)
            self.assertEqual(os.path.normcase(perfil.encontrar_raiz(sub)), os.path.normcase(raiz))
            self.assertEqual(perfil.carregar(sub)[1]["nome"], "X")

    def test_sem_perfil(self):
        with ProjetoTemporario() as raiz:
            self.assertEqual(perfil.carregar(raiz), (None, {}))

    def test_json_invalido(self):
        with ProjetoTemporario({"nome": "X"}) as raiz:
            with open(os.path.join(raiz, ".claude", "projeto.json"), "w") as f:
                f.write("{nome:")
            with self.assertRaises(ValueError):
                perfil.carregar(raiz)

    def test_limpeza_aponta_cada_campo_invalido(self):  # limpeza-no-fim CA-11
        base = {"nome": "X", "stacks": ["python"], "comandos": {"teste": "x"}}
        ok = {"descartaveis": ["test-results/**", "*.trace"], "manter": ["test-results/base/**"], "dias_log": 1}
        self.assertEqual(perfil.validar({**base, "limpeza": ok}), [])
        self.assertEqual(perfil.validar({**base, "limpeza": {}}), [])
        casos = [([], "limpeza:"), ({"descartaveis": "x"}, "limpeza.descartaveis:"), ({"dias_log": 0}, "limpeza.dias_log"),
                 ({"dias_log": True}, "limpeza.dias_log"), ({"dias_log": "7"}, "limpeza.dias_log")]
        casos += [({"descartaveis": [p]}, "limpeza.descartaveis[0]")
                  for p in ("/tmp/x", "~/x", "C:/x", "a\\b", "../x", "a/../b", "*", "**", "**/*", "./", "", 3)]
        casos.append(({"manter": ["ok", "/x"]}, "limpeza.manter[1]"))
        for valor, trecho in casos:
            erros = [m for n, m in perfil.validar({**base, "limpeza": valor}) if n == "erro"]
            self.assertTrue(len(erros) == 1 and trecho in erros[0], (valor, erros))

    def test_validar_erros_e_avisos(self):
        problemas = perfil.validar(
            {
                "stacks": ["cobol"],
                "rastreador": {"tipo": "azure-boards"},
                "validacao": {"tipo": "http"},
                "git": {"push": "sempre"},
                "protecao": {"gerados": [{"regex": "("}]},
            }
        )
        erros = [m for n, m in problemas if n == "erro"]
        avisos = [m for n, m in problemas if n == "aviso"]
        for trecho in ("nome", "rastreador.org", "rastreador.projeto", "base_url", "git.push", "gerados[0].regex"):
            self.assertTrue(any(trecho in e for e in erros), trecho)
        self.assertTrue(any("cobol" in a for a in avisos))
        self.assertTrue(any("comandos.teste" in a for a in avisos))

    def test_validar_conhecimento_novidades(self):
        base = {"nome": "x", "stacks": ["python"]}
        erros = lambda p: [m for n, m in perfil.validar(p) if n == "erro"]  # noqa: E731
        self.assertEqual(erros(base), [])
        self.assertEqual(erros({**base, "conhecimento": {"novidades": "aplicar"}}), [])
        self.assertEqual(erros({**base, "conhecimento": {"novidades": "sugerir"}}), [])
        self.assertTrue(any("conhecimento.novidades" in e for e in erros({**base, "conhecimento": {"novidades": "sempre"}})))
        self.assertTrue(any("conhecimento:" in e for e in erros({**base, "conhecimento": "aplicar"})))
        self.assertTrue(any("conhecimento.novidades" in e for e in erros({**base, "conhecimento": {"novidades": ["aplicar"]}})))
        avisos = [m for n, m in perfil.validar({**base, "conhecimento": {"novidade": "aplicar"}}) if n == "aviso"]
        self.assertTrue(any("conhecimento.novidade" in a for a in avisos))

    def test_validar_secao_design(self):
        ok = perfil.validar({"nome": "x", "stacks": ["front"], "comandos": {"teste": "t"},
                             "design": {"tokens": "src/tokens.css", "plataformas": ["web", "ios"]}})
        self.assertEqual([m for n, m in ok if n == "erro"], [])
        erros = [m for n, m in perfil.validar({"nome": "x", "stacks": ["front"], "design": {"tokens": 1, "plataformas": ["tv"]}}) if n == "erro"]
        self.assertTrue(any("design.tokens" in e for e in erros))
        self.assertTrue(any("'tv'" in e for e in erros))
        erros = [m for n, m in perfil.validar({"nome": "x", "stacks": ["front"], "design": []}) if n == "erro"]
        self.assertTrue(any(e.startswith("design:") for e in erros))

    def test_stacks_novas_sem_aviso(self):
        perfil_ok = {"nome": "x", "comandos": {"teste": "t"},
                     "stacks": ["java", "go", "postgres", "mysql", "mongodb", "redis", "docker", "kubernetes", "terraform"],
                     "infra": {"nuvem": "aws", "execucao": ["kubernetes"], "iac": "infra/terraform"}}
        self.assertEqual(perfil.validar(perfil_ok), [])

    def test_stack_db_deploy_sem_aviso(self):  # deploy declarativo de banco junto da stack do banco
        perfil_ok = {"nome": "x", "comandos": {"teste": "t"}, "stacks": ["sql", "postgres", "db-deploy"]}
        self.assertEqual(perfil.validar(perfil_ok), [])

    def test_validar_secoes_ci_e_infra(self):
        erros = [m for n, m in perfil.validar({
            "nome": "x", "stacks": ["go"],
            "ci": {"provedor": "jenkins", "ambientes": ["dev", "dev"], "arquivos": "ci.yml"},
            "infra": {"nuvem": "marte", "execucao": ["mainframe"], "iac": 3},
        }) if n == "erro"]
        for trecho in ("ci.provedor", "ci.ambientes", "ci.arquivos", "infra.nuvem", "'mainframe'", "infra.iac"):
            self.assertTrue(any(trecho in e for e in erros), trecho)
        self.assertTrue(any(e.startswith("ci:") for n, e in perfil.validar({"nome": "x", "stacks": ["go"], "ci": "github"}) if n == "erro"))

    def test_avisa_stack_de_infra_sem_declaracao(self):
        avisos = [m for n, m in perfil.validar({"nome": "x", "stacks": ["kubernetes", "terraform"], "comandos": {"teste": "t"}}) if n == "aviso"]
        self.assertTrue(any("infra.execucao" in a for a in avisos))
        self.assertTrue(any("infra.iac" in a for a in avisos))

    def test_obter_campo_aninhado(self):
        p = {"git": {"push": "humano"}}
        self.assertEqual(perfil.obter(p, "git.push"), "humano")
        self.assertIsNone(perfil.obter(p, "git.base"))
        self.assertEqual(perfil.obter(p, "x.y", 1), 1)

    def test_modelos_e_exemplos_sao_validos(self):
        arquivos = [os.path.join(FLUXO, "templates", "projeto.json")]
        exemplos = os.path.join(RAIZ_REPO, "exemplos")
        for raiz, _, nomes in os.walk(exemplos):
            arquivos += [os.path.join(raiz, n) for n in nomes if n == "projeto.json"]
        for arq in arquivos:
            dados = _ler(arq)
            erros = [m for n, m in perfil.validar(dados) if n == "erro"]
            self.assertEqual(erros, [], arq)


if __name__ == "__main__":
    unittest.main()
