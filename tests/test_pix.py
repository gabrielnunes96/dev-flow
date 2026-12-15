"""Doação por Pix (T13, CA-21): código copia e cola válido, QR Code do mesmo código e bloco nas duas páginas e idiomas."""
import hashlib
import os
import sys
import unittest

RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ_REPO, "scripts"))

import gerar_site  # noqa: E402

# Par conferido com um leitor de QR. Mudou PIX? Gere a imagem de novo, leia com o app do banco e atualize os dois.
CODIGO_DO_QR = "00020126580014br.gov.bcb.pix01366d18abea-ab6b-4fce-a8be-87bd778718755204000053039865802BR5920GABRIEL NUNES CAMPOS6014BELO HORIZONTE62070503***630443EB"
SHA256_DO_QR = "94c88d284442cd01b90d72a623f5c439b2c4e327335a4a184b49b512fec97e6a"


def campos(texto):
    saida = {}
    while texto:
        n = int(texto[2:4])
        saida[texto[:2]] = texto[4:4 + n]
        texto = texto[4 + n:]
    return saida


class TestPix(unittest.TestCase):
    def test_crc_confere_com_o_exemplo_do_banco_central(self):  # manual do BR Code: valor de conferência 1D3D
        codigo = gerar_site.codigo_pix("123e4567-e12b-12d1-a456-426655440000", "Fulano de Tal", "BRASILIA")
        self.assertTrue(codigo.endswith("63041D3D"), codigo)

    def test_campos_obrigatorios_e_limites(self):
        c = campos(gerar_site.codigo_pix(**gerar_site.PIX))
        self.assertEqual({"00": "br.gov.bcb.pix", "01": gerar_site.PIX["chave"]}, campos(c["26"]))
        self.assertEqual(("0000", "986", "BR"), (c["52"], c["53"], c["58"]))
        self.assertNotIn("54", c)  # sem valor: quem doa escolhe
        self.assertLessEqual(len(c["59"]), 25)
        self.assertLessEqual(len(c["60"]), 15)

    def test_so_chave_aleatoria(self):  # CPF, telefone ou e-mail não entram no repositório público
        self.assertRegex(gerar_site.PIX["chave"], r"^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$")

    def test_qr_e_do_codigo_atual(self):
        with open(os.path.join(RAIZ_REPO, "docs", "site", *gerar_site.PIX_QR.split("/")), "rb") as f:
            self.assertEqual(SHA256_DO_QR, hashlib.sha256(f.read()).hexdigest(), "pix.png mudou")
        self.assertEqual(CODIGO_DO_QR, gerar_site.codigo_pix(**gerar_site.PIX), "pix.png é de outro código")

    def test_bloco_na_home_e_no_sobre(self):
        arquivos = gerar_site.Gerador(RAIZ_REPO).gerar()
        for idioma in gerar_site.IDIOMAS:
            for pagina in ("index", "about"):
                texto = arquivos[f"{idioma}/{pagina}.html"].decode()
                self.assertNotIn(gerar_site.MARCA_PIX, texto)
                self.assertEqual(1, texto.count('class="pix"'), pagina)
                self.assertIn(CODIGO_DO_QR, texto)
                self.assertRegex(texto, r'<img src="\.\./midia/pix\.png" alt="[^"]+"')
        self.assertIn(gerar_site.PIX_QR, arquivos)


if __name__ == "__main__":
    unittest.main()
