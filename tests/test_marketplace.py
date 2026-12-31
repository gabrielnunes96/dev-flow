"""Consistência do marketplace: manifestos, skills, agentes e stacks declaradas no perfil."""
import glob
import json
import os
import re
import sys
import unittest

from apoio import FLUXO, RAIZ_REPO

import perfil

sys.path.insert(0, os.path.join(RAIZ_REPO, "scripts"))
import gerar_site  # noqa: E402

PLUGINS = os.path.join(RAIZ_REPO, "plugins")


def _ler(arq):
    with open(arq, encoding="utf-8") as f:
        return f.read()


def _frontmatter(texto):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", texto, re.S)
    if not m:
        return None
    campos = {}
    for linha in m.group(1).splitlines():
        if ":" in linha and not linha.startswith(" "):
            chave, valor = linha.split(":", 1)
            campos[chave.strip()] = valor.strip()
    return campos


class MarketplaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.marketplace = json.loads(_ler(os.path.join(RAIZ_REPO, ".claude-plugin", "marketplace.json")))

    def test_todo_plugin_registrado_com_versao_igual(self):
        registrados = {p["name"]: p for p in self.marketplace["plugins"]}
        pastas = {os.path.basename(p) for p in glob.glob(os.path.join(PLUGINS, "*")) if os.path.isdir(p)}
        self.assertEqual(set(registrados), pastas)
        for nome, item in registrados.items():
            manifesto = json.loads(_ler(os.path.join(PLUGINS, nome, ".claude-plugin", "plugin.json")))
            self.assertEqual(manifesto["name"], nome)
            self.assertEqual(manifesto["version"], item["version"], nome)
            self.assertEqual(item["source"], f"./plugins/{nome}")

    def test_skills_e_agentes_tem_frontmatter(self):
        arquivos = glob.glob(os.path.join(PLUGINS, "*", "skills", "*", "SKILL.md"))
        agentes = glob.glob(os.path.join(PLUGINS, "*", "agents", "*.md"))
        self.assertTrue(arquivos and agentes)
        for arq in arquivos + agentes:
            campos = _frontmatter(_ler(arq))
            self.assertIsNotNone(campos, arq)
            self.assertTrue(campos.get("name"), arq)
            self.assertGreater(len(campos.get("description", "")), 60, arq)
        for arq in arquivos:
            self.assertEqual(_frontmatter(_ler(arq))["name"], os.path.basename(os.path.dirname(arq)), arq)

    def test_toda_stack_do_perfil_tem_plugin_com_as_tres_secoes(self):
        for stack in sorted(perfil.STACKS - {"outra"}):
            arq = os.path.join(PLUGINS, f"stack-{stack}", "skills", stack, "SKILL.md")
            self.assertTrue(os.path.isfile(arq), f"falta plugin da stack {stack}")
            texto = _ler(arq)
            titulos = re.findall(r"^## (.+?)\s*$", texto, re.M)
            self.assertTrue(any(t in ("Testar", "Validar") or t.startswith("Validar") for t in titulos), arq)
            self.assertEqual(titulos[-1], "Checklist de revisão", arq)
            self.assertGreaterEqual(len(re.findall(r"^\d+\. ", texto.split("## Checklist de revisão")[1], re.M)), 5, arq)

    def test_todo_especialista_declara_modelo_por_familia(self):  # modelo-e-documentacao CA-4
        for arq in glob.glob(os.path.join(PLUGINS, "*", "agents", "*.md")):
            modelo = _frontmatter(_ler(arq)).get("model")
            self.assertIn(modelo, {"haiku", "sonnet", "opus", "inherit"}, arq)
        medicao = _ler(os.path.join(RAIZ_REPO, "docs", "demandas", "modelo-e-documentacao", "medicao.md"))
        self.assertRegex(medicao, r"^# Medição por modelo — \d{2}/\d{2}/\d{4}")
        self.assertIn("scripts/avaliar_agentes.py", medicao)
        self.assertIn("CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1", medicao)
        self.assertIn("| Caso | haiku | sonnet | opus |", medicao)
        for agente in glob.glob(os.path.join(PLUGINS, "fluxo", "agents", "*.md")):
            self.assertIn(f"`{os.path.splitext(os.path.basename(agente))[0]}`", medicao, agente)

    def test_readme_e_catalogo_do_site_listam_toda_stack(self):  # stacks-bash-git-linux CA-6, site-e-guias CA-6
        readme = _ler(os.path.join(RAIZ_REPO, "README.md"))
        site = gerar_site.Gerador(RAIZ_REPO)
        arquivos = site.gerar()
        self.assertEqual([], site.erros)
        for stack in sorted(perfil.STACKS - {"outra"}):
            self.assertIn(f"**stack-{stack}**", readme, stack)
            for idioma in gerar_site.IDIOMAS:
                self.assertIn(f'id="stack-{stack}"', arquivos[f"{idioma}/catalogo.html"].decode(), (idioma, stack))

    def test_schema_e_perfil_concordam(self):
        schema = json.loads(_ler(os.path.join(FLUXO, "schema", "projeto.schema.json")))
        props = schema["properties"]
        self.assertEqual(set(props["stacks"]["items"]["enum"]), perfil.STACKS)
        self.assertEqual(set(props["ci"]["properties"]["provedor"]["enum"]), perfil.PROVEDORES_CI)
        self.assertEqual(set(props["conhecimento"]["properties"]["novidades"]["enum"]), perfil.NOVIDADES)
        self.assertEqual(set(props["infra"]["properties"]["nuvem"]["enum"]), perfil.NUVENS)
        self.assertEqual(set(props["infra"]["properties"]["execucao"]["items"]["enum"]), perfil.EXECUCOES)

    def test_iniciar_detecta_mobile_sem_confundir_com_java(self):  # stacks-mobile CA-5
        linhas = re.findall(r"^  \| (.+) \| ([\w-]+) \|$", _ler(os.path.join(FLUXO, "skills", "iniciar", "SKILL.md")), re.M)
        sinais = {stack: sinal for sinal, stack in linhas}
        self.assertEqual(perfil.STACKS - {"outra"} - set(sinais), set())
        for trecho in (".xcodeproj", ".xcworkspace", "Podfile"):
            self.assertIn(trecho, sinais["ios"])
        for trecho in ("com.android.application", "com.android.library", "AndroidManifest.xml"):
            self.assertIn(trecho, sinais["android"])
        self.assertIn("sem plugin Android", sinais["java"])

    def test_limpeza_tem_lugar_certo_no_fluxo(self):  # limpeza-no-fim CA-10 e CA-17
        skill = lambda nome: _ler(os.path.join(FLUXO, "skills", nome, "SKILL.md"))  # noqa: E731
        titulos = re.findall(r"^## \d+\. (\w+)", skill("task"), re.M)
        i = titulos.index("Limpeza")
        self.assertEqual(titulos[i - 1:i + 2], ["Validação", "Limpeza", "Commit"])
        depurar = skill("depurar")
        self.assertLess(depurar.index("- Validação no ambiente"), depurar.index("- Limpeza como"))
        self.assertLess(depurar.index("- Limpeza como"), depurar.index("- Commit como"))
        etapas = dict(re.findall(r"^\| \d+\. (\w+) \| (.+)$", skill("entregar"), re.M))
        nomes = list(etapas)
        self.assertEqual(nomes[nomes.index("Limpeza") - 1:nomes.index("Limpeza") + 2], ["Tarefas", "Limpeza", "PR"])
        self.assertIn("servico.py derrubar", etapas["Limpeza"])
        self.assertIn("fluxo:limpar", etapas["Limpeza"])
        self.assertIn("limpeza.py restos --base", skill("pr"))
        limpador = _frontmatter(_ler(os.path.join(FLUXO, "agents", "limpador.md")))
        self.assertFalse({"Edit", "Write"} & set(limpador["tools"].split(", ")))

    def test_provedor_de_ci_tem_plugin(self):
        mapa = {"azure-pipelines": "azure-pipelines", "github-actions": "github-actions", "gitlab-ci": "gitlab-ci"}
        for provedor in perfil.PROVEDORES_CI - {"nenhum"}:
            self.assertTrue(os.path.isdir(os.path.join(PLUGINS, mapa[provedor], "skills")), provedor)

    def test_referencias_relativas_das_skills_existem(self):
        for arq in glob.glob(os.path.join(PLUGINS, "*", "skills", "*", "SKILL.md")):
            base = os.path.dirname(arq)
            for ref in re.findall(r"`(\.\./\.\./[^`\s]+)`", _ler(arq)):
                if "<" in ref or "{" in ref:
                    continue
                self.assertTrue(os.path.exists(os.path.normpath(os.path.join(base, ref))), f"{arq}: {ref}")


if __name__ == "__main__":
    unittest.main()
