"""Movimento do site (docs/site/tema): curto, contínuo só no sinal da marca, desligado em prefers-reduced-motion e sem esconder conteúdo."""
import os
import re
import unittest

TEMA = os.path.join(os.path.dirname(__file__), "..", "docs", "site", "tema")


def ler(nome: str) -> str:
    with open(os.path.join(TEMA, nome), encoding="utf-8") as f:
        return f.read()


def blocos(css: str, pai: str = "") -> list:
    """[(condições, seletor, declarações)] de cada regra, com as @regras que a envolvem em condições."""
    saida, pos = [], 0
    while (abre := css.find("{", pos)) >= 0:
        seletor = css[pos:abre].split(";")[-1].strip()
        nivel, fim = 1, abre + 1
        while nivel:
            nivel += {"{": 1, "}": -1}.get(css[fim], 0)
            fim += 1
        corpo = css[abre + 1:fim - 1]
        if "{" in corpo:
            saida += blocos(corpo, f"{pai} {seletor}".strip())
        else:
            saida.append((pai, seletor, corpo))
        pos = fim
    return saida


class TestMovimento(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = re.sub(r"/\*.*?\*/", "", ler("estilo.css"), flags=re.S)
        cls.regras = blocos(cls.css)

    def test_movimento_reduzido_desliga_animacao_e_transicao(self):
        geral = [c for pai, s, c in self.regras
                 if pai == "@media (prefers-reduced-motion: reduce)" and s == "*, *::before, *::after"]
        self.assertEqual(1, len(geral))
        self.assertIn("animation: none !important", geral[0])
        self.assertRegex(geral[0], r"transition-duration: 0\.01ms !important")

    def test_passagem_entre_paginas_so_com_suporte_e_sem_movimento_reduzido(self):  # o seletor * não alcança ::view-transition
        achadas = [(pai, s) for pai, s, _ in self.regras if "view-transition" in s]
        achadas += [(pai, s) for pai, s, c in self.regras if "view-transition-name" in c]
        self.assertEqual(5, len(achadas))
        for pai, seletor in achadas:
            self.assertTrue(pai.startswith(
                "@supports (view-transition-name: none) @media (prefers-reduced-motion: no-preference)"), seletor)

    def test_so_a_linha_do_trilho_espera_pela_rolagem(self):
        espera = [(pai, s) for pai, s, _ in self.regras if "a-percorrer" in s]
        self.assertEqual([("@media screen and (prefers-reduced-motion: no-preference)", ".passos.a-percorrer .passo::before")], espera)
        self.assertNotIn("a-percorrer", ler("pagina.html"))  # quem põe a classe é o script: sem JS, tudo aparece
        for pai, seletor, corpo in self.regras:  # opacity: 0 só em quadro de animação
            if "@keyframes" not in pai:
                self.assertNotRegex(corpo, r"opacity:\s*0\s*(;|$)", seletor)

    def test_curto_com_tokens_e_laco_so_na_marca(self):
        duracoes = {n: int(v) for n, v in re.findall(r"(--dur-[\w-]+): (\d+)ms", self.css)}
        self.assertEqual(600, duracoes.pop("--dur-realce"))
        self.assertEqual(320, duracoes.pop("--dur-pagina"))
        self.assertEqual(4000, duracoes.pop("--dur-marca"))
        self.assertLessEqual(max(duracoes.values()), 220)
        self.assertEqual([".marca-sinal::before"], [s for _, s, c in self.regras if "infinite" in c])
        self.assertNotIn("transition: all", self.css)
        for _, seletor, corpo in self.regras:
            for valor in re.findall(r"(?:animation|transition):\s*([^;]+)", corpo):
                if "none" not in valor:
                    self.assertIn("var(--dur-", valor, seletor)
                    self.assertNotRegex(valor, r"\d+m?s\b", seletor)

    def test_animacoes_usadas_existem_e_nao_mexem_em_layout(self):
        definidas = {pai.split()[-1] for pai, _, _ in self.regras if "@keyframes" in pai}
        usadas = {v.split()[0] for _, _, c in self.regras for v in re.findall(r"animation:\s*([^;]+)", c)} - {"none"}
        self.assertEqual(definidas, usadas)
        for pai, _, corpo in self.regras:
            if "@keyframes" in pai:
                self.assertLessEqual(set(re.findall(r"([\w-]+)\s*:", corpo)), {"opacity", "transform", "background-color"}, pai)

    def test_script_consulta_movimento_reduzido(self):
        js = ler("site.js")
        self.assertIn('matchMedia("(prefers-reduced-motion: reduce)")', js)
        self.assertRegex(js, r"window\.IntersectionObserver && reduzido && !reduzido\.matches")


if __name__ == "__main__":
    unittest.main()
