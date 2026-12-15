"""Conversor de Markdown do site (scripts/markdown_site.py) — site-e-guias T1, CA-5 e segurança."""
import os
import re
import sys
import unittest

RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ_REPO, "scripts"))

from markdown_site import converter, slug  # noqa: E402


def h(texto, idioma="pt-BR"):
    return converter(texto, idioma).html


class TestBlocos(unittest.TestCase):
    def test_titulos_com_id_sem_acento_e_unicos(self):
        doc = converter("## Por que no dev-flow\n\n### Ação rápida\n\n## Por que no dev-flow")
        self.assertIn('<h2 id="por-que-no-dev-flow">', doc.html)
        self.assertIn('<h3 id="acao-rapida">Ação rápida</h3>', doc.html)
        self.assertIn('<h2 id="por-que-no-dev-flow-2">', doc.html)
        self.assertEqual([(2, "Por que no dev-flow", "por-que-no-dev-flow"),
                          (3, "Ação rápida", "acao-rapida"),
                          (2, "Por que no dev-flow", "por-que-no-dev-flow-2")], doc.titulos)

    def test_h1_no_corpo_e_erro(self):
        doc = converter("# Título")
        self.assertTrue(any("frontmatter" in e for e in doc.erros))
        self.assertIn("<h2", doc.html)

    def test_paragrafo_junta_linhas(self):
        self.assertEqual("<p>uma linha outra linha</p>", h("uma linha\noutra linha"))

    def test_lista_com_aninhamento(self):
        html = h("- um\n  - um.a\n  - um.b\n- dois\n\n1. primeiro\n2. segundo")
        self.assertIn("<ul><li>um<ul><li>um.a</li><li>um.b</li></ul></li><li>dois</li></ul>", html)
        self.assertIn("<ol><li>primeiro</li><li>segundo</li></ol>", html)

    def test_lista_numerada_continua_do_numero_escrito(self):
        html = h("1. um\n\n```\nx\n```\n\n2. dois\n3. tres")
        self.assertIn('<ol><li>um</li></ol>', html)
        self.assertIn('<ol start="2"><li>dois</li><li>tres</li></ol>', html)

    def test_lista_continua_linha(self):
        self.assertIn("<li>um texto longo</li>", h("- um texto\n  longo"))

    def test_tabela_com_alinhamento_e_pipe_em_codigo(self):
        html = h("| A | B | C |\n| --- | :---: | ---: |\n| `x \\| y` | **b** | 3 |")
        self.assertIn('<div class="tabela"><table>', html)
        self.assertIn('<th class="al-centro">B</th>', html)
        self.assertIn('<td class="al-dir">3</td>', html)
        self.assertIn("<td><code>x | y</code></td>", html)
        self.assertNotIn("style=", html)

    def test_codigo_cercado_escapa_e_rotula(self):
        html = h("```bash\necho '<b>' && ls\n```")
        self.assertEqual('<pre><code class="lang-bash">echo &#x27;&lt;b&gt;&#x27; &amp;&amp; ls</code></pre>', html)

    def test_codigo_sem_fechamento_e_erro(self):
        self.assertTrue(converter("```\nsem fim").erros)

    def test_citacao_e_aviso(self):
        self.assertIn("<blockquote>\n<p>citado</p>\n</blockquote>", h("> citado"))
        aviso = h("> [!WARNING]\n> cuidado", "en")
        self.assertIn('<aside class="aviso aviso-warning" role="note"><p class="aviso-titulo">Warning</p>', aviso)
        self.assertIn("<p>cuidado</p>", aviso)
        self.assertIn(">Dica<", h("> [!TIP]\n> x"))

    def test_regua(self):
        self.assertEqual("<hr>", h("---"))


class TestLinha(unittest.TestCase):
    def test_enfase_forte_e_codigo(self):
        self.assertEqual("<p><strong>a</strong> <em>b</em> <code>**c**</code></p>", h("**a** *b* `**c**`"))

    def test_asterisco_solto_nao_vira_enfase(self):
        self.assertEqual("<p>2 * 3 = 6</p>", h("2 * 3 = 6"))

    def test_link_relativo_md_vira_html_e_e_registrado(self):  # CA-5
        doc = converter("[SOLID](../principios/solid.md#por-que) e [topo](#topo)")
        self.assertIn('<a href="../principios/solid.html#por-que">SOLID</a>', doc.html)
        self.assertIn('<a href="#topo">topo</a>', doc.html)
        self.assertEqual(["../principios/solid.html#por-que", "#topo"], doc.links)

    def test_link_externo_nao_e_registrado(self):
        doc = converter("[site](https://exemplo.com/a?b=1&c=2) [mail](mailto:x@y.z)")
        self.assertIn('href="https://exemplo.com/a?b=1&amp;c=2"', doc.html)
        self.assertIn('href="mailto:x@y.z"', doc.html)
        self.assertEqual([], doc.links)

    def test_imagem(self):
        self.assertIn('<img src="../midia/foto.jpg" alt="Foto" loading="lazy">', h("![Foto](../midia/foto.jpg)"))

    def test_slug(self):
        self.assertEqual("conhecimento-sempre-atual", slug("Conhecimento  sempre atual!"))
        self.assertEqual("secao", slug("???"))


class TestSeguranca(unittest.TestCase):
    EXECUTAVEL = re.compile(r"<script|<img[^>]*onerror|\son\w+=|javascript:|vbscript:|data:", re.I)

    def test_html_do_autor_sai_como_texto(self):
        html = h('<script>alert(1)</script>\n\n<img src=x onerror="alert(1)">')
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<script", html)
        self.assertNotIn("<img", html)

    def test_esquemas_perigosos_viram_erro_e_texto(self):
        for alvo in ("javascript:alert(1)", "JaVaScRiPt:alert(1)", " javascript:alert(1)",
                     "vbscript:x", "data:text/html;base64,PHNjcmlwdD4="):
            with self.subTest(alvo=alvo):
                texto = f"[clique]({alvo}) ![img]({alvo})"
                doc = converter(texto)
                self.assertEqual(2, len(doc.erros), doc.erros)
                self.assertNotRegex(doc.html, self.EXECUTAVEL)
                self.assertIn("clique", doc.html)

    def test_alvo_com_espaco_interno_nao_vira_link(self):
        html = h("[x](java\tscript:alert(1))")
        self.assertNotIn("<a", html)

    def test_entidade_nao_engana_o_esquema(self):
        doc = converter("[x](javascript&colon;alert(1)) [y](java&#115;cript:alert(1))")
        self.assertNotIn("href", doc.html)
        self.assertEqual(2, len(doc.erros), doc.erros)

    def test_aspas_nao_fecham_atributo(self):
        html = h('[a](x.html "t\\" onmouseover=\\"alert(1)") ![b" onerror="x](y.png)')
        self.assertNotRegex(html, r'"\s+on\w+=')
        self.assertIn('alt="b&quot; onerror=&quot;x"', html)

    def test_saida_sem_style_nem_script(self):
        texto = "## T\n\n| a | b |\n| :-: | -: |\n| 1 | 2 |\n\n- x\n\n> [!NOTE]\n> y\n\n```js\n<script>\n```"
        html = h(texto)
        self.assertNotIn("style=", html)
        self.assertNotIn("<script", html)


class TestAchadosDaRevisao(unittest.TestCase):
    def test_cerquilha_final_do_titulo_fica(self):
        doc = converter("## C#\n\n## Fechado ##")
        self.assertIn('<h2 id="c">C#</h2>', doc.html)
        self.assertEqual("Fechado", doc.titulos[1][1])

    def test_titulo_guarda_texto_sem_marcacao(self):
        self.assertEqual([(2, "Use o guard", "use-o-guard")], converter("## Use o `guard`").titulos)

    def test_ids_nao_colidem(self):
        ids = [t[2] for t in converter("## A\n\n## A 2\n\n## A").titulos]
        self.assertEqual(len(ids), len(set(ids)))

    def test_link_com_codigo_no_rotulo_e_registrado(self):
        doc = converter("[`guard.py`](../hooks.md)")
        self.assertIn('<a href="../hooks.html"><code>guard.py</code></a>', doc.html)
        self.assertEqual(["../hooks.html"], doc.links)

    def test_enfase_com_codigo_e_link_dentro(self):
        self.assertEqual("<p><strong><code>a</code></strong></p>", h("**`a`**"))
        self.assertEqual('<p><strong>uso de <a href="x.html">x</a> aqui</strong></p>', h("**uso de [x](x.md) aqui**"))
        self.assertEqual("<p><strong><em>x</em></strong></p>", h("***x***"))
        self.assertEqual("<p>2 ** 3 ** 4</p>", h("2 ** 3 ** 4"))

    def test_escape_com_barra(self):
        self.assertEqual("<p>*literal* [nao](link) <code>a\\*b</code></p>", h("\\*literal\\* \\[nao\\](link) `a\\*b`"))

    def test_url_com_consulta_e_parenteses(self):
        doc = converter("[a](x.md?q=1#f) [b](https://e.com/a_(b))")
        self.assertIn('href="x.html?q=1#f"', doc.html)
        self.assertIn('href="https://e.com/a_(b)"', doc.html)
        self.assertEqual(["x.html?q=1#f"], doc.links)

    def test_host_sem_esquema_e_erro(self):
        for alvo in ("//evil.com", "\\\\evil.com", "/\\evil.com"):
            with self.subTest(alvo=alvo):
                doc = converter(f"[a]({alvo})")
                self.assertNotIn("href", doc.html)
                self.assertEqual([], doc.links)
                self.assertTrue(doc.erros)

    def test_imagem_externa_e_erro(self):
        doc = converter("![x](https://e.com/p.png)")
        self.assertNotIn("<img", doc.html)
        self.assertTrue(doc.erros)

    def test_citacao_profunda_nao_estoura(self):
        doc = converter(">" * 600 + " x")
        self.assertTrue(any("aninhada" in e for e in doc.erros))

    def test_lista_com_paragrafo_de_continuacao_e_linhas_em_branco(self):
        self.assertEqual("<ol><li><p>a</p><p>continua</p></li><li>b</li></ol>", h("1. a\n\n   continua\n1. b"))
        self.assertEqual("<ul><li>1</li><li>2</li></ul>", h("- 1\n\n\n- 2"))
        self.assertEqual("<ul><li>a<ul><li>b</li></ul></li></ul>", h("- a\n\t- b"))

    def test_lista_troca_de_tipo_sem_linha_em_branco(self):
        self.assertEqual("<ol><li>a</li></ol>\n<ul><li>b</li></ul>", h("1. a\n- b"))

    def test_tabela_pipe_escapado_e_colunas_erradas(self):
        doc = converter("| a | b |\n| --- | --- |\n| x \\| y | z |\n| so um |")
        self.assertIn("<td>x | y</td>", doc.html)
        self.assertTrue(any("células" in e for e in doc.erros))

    def test_paragrafo_com_pipe_e_regua_nao_vira_tabela(self):
        self.assertEqual("<p>a | b</p>\n<hr>", h("a | b\n---"))

    def test_citacao_com_lista_e_codigo(self):
        html = h("> - item\n>\n> ```\n> x\n> ```")
        self.assertIn("<blockquote>\n<ul><li>item</li></ul>\n<pre><code>x</code></pre>", html)

    def test_numero_da_linha_do_erro_em_lista(self):
        doc = converter("- a\n- [x](javascript:1)")
        self.assertTrue(doc.erros[0].startswith("linha 2:"), doc.erros)


class TestCusto(unittest.TestCase):
    """Entradas patológicas não travam o build (revisão de segurança da T1)."""

    def test_entradas_grandes_em_tempo_linear(self):
        import time
        casos = {"crases": "`" * 19000, "links": "[a](" * 4900, "enfase": " *x" * 6500,
                 "tabela": "| a\n|" + " " * 50000 + "x", "citacao": ">" * 1000 + " x",
                 "trecho_enorme": "a" * 60000}
        for nome, texto in casos.items():
            with self.subTest(caso=nome):
                inicio = time.perf_counter()
                converter(texto)
                self.assertLess(time.perf_counter() - inicio, 1.0)

    def test_trecho_acima_do_teto_e_erro(self):
        doc = converter("a" * 20001)
        self.assertTrue(any("caracteres" in e for e in doc.erros))


if __name__ == "__main__":
    unittest.main()
