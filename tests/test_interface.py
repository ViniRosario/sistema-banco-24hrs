"""Testes da interface: funções auxiliares e um teste de fumaça das telas.

O teste de fumaça abre a janela de verdade. Em computadores sem tela
(ex.: servidor de integração contínua) ele é pulado automaticamente.
"""
import os
import tempfile
import tkinter as tk
import unittest
from decimal import Decimal

from banco.banco24h import Banco24H
from banco.interface.componentes import (
    _posicao_apos_digitos, formatar_moeda_digitada, iniciais, nome_curto,
    valor_digitado)
from banco.interface.tema import misturar, moeda
from banco.persistencia.repositorio import Persistencia


class TestFormatacaoDinheiro(unittest.TestCase):
    def test_moeda_no_formato_brasileiro(self):
        self.assertEqual(moeda(Decimal("0")), "R$ 0,00")
        self.assertEqual(moeda(Decimal("1234.5")), "R$ 1.234,50")
        self.assertEqual(moeda(Decimal("1000000")), "R$ 1.000.000,00")

    def test_digitos_entram_pela_direita(self):
        self.assertEqual(formatar_moeda_digitada("1"), "R$ 0,01")
        self.assertEqual(formatar_moeda_digitada("12"), "R$ 0,12")
        self.assertEqual(formatar_moeda_digitada("123"), "R$ 1,23")
        self.assertEqual(formatar_moeda_digitada("123456"), "R$ 1.234,56")

    def test_reformatar_texto_ja_formatado(self):
        self.assertEqual(formatar_moeda_digitada("R$ 1,234"), "R$ 12,34")

    def test_campo_vazio_ou_so_zeros(self):
        self.assertEqual(formatar_moeda_digitada(""), "")
        self.assertEqual(formatar_moeda_digitada("000"), "")

    def test_valor_digitado(self):
        self.assertEqual(valor_digitado("R$ 1.234,56"), Decimal("1234.56"))
        self.assertIsNone(valor_digitado(""))
        self.assertIsNone(valor_digitado("R$ 0,00"))

    def test_texto_formatado_e_aceito_pelo_banco(self):
        texto = formatar_moeda_digitada("123456")
        self.assertEqual(Banco24H.parse_valor(texto), Decimal("1234.56"))


class TestAuxiliares(unittest.TestCase):
    def test_iniciais(self):
        self.assertEqual(iniciais("Ana Clara Ribeiro"), "AR")
        self.assertEqual(iniciais("ana"), "A")
        self.assertEqual(iniciais(""), "?")

    def test_nome_curto(self):
        self.assertEqual(nome_curto("Ana Clara Ribeiro"), "Ana Ribeiro")
        self.assertEqual(nome_curto("Ana"), "Ana")

    def test_misturar_cores(self):
        self.assertEqual(misturar("#000000", "#ffffff", 0), "#000000")
        self.assertEqual(misturar("#000000", "#ffffff", 1), "#ffffff")
        self.assertEqual(misturar("#000000", "#ffffff", 0.5), "#808080")
        self.assertEqual(misturar("#000000", "#ffffff", 7), "#ffffff")

    def test_posicao_do_cursor_na_mascara(self):
        self.assertEqual(_posicao_apos_digitos("529.982.247-25", 0), 0)
        self.assertEqual(_posicao_apos_digitos("529.982.247-25", 3), 3)
        self.assertEqual(_posicao_apos_digitos("529.982.247-25", 4), 5)
        self.assertEqual(_posicao_apos_digitos("529.982.247-25", 99), 14)


class TestLogo(unittest.TestCase):
    def test_camadas_dentro_do_quadro(self):
        from banco.interface import logo
        for papel, poligono in logo.camadas():
            self.assertIn(papel, ("traco", "fundo"))
            for x, y in poligono:
                self.assertTrue(0 <= x <= 100 and 0 <= y <= 100, (x, y))

    def test_versao_pequena_tem_menos_detalhes(self):
        from banco.interface import logo
        self.assertLess(len(logo.camadas(detalhes=False)), len(logo.camadas()))

    def test_rasterizar(self):
        from banco.interface import logo
        px = logo.rasterizar(32, "#FFFFFF", "#C8102E")
        self.assertEqual((len(px), len(px[0])), (32, 32))
        self.assertIsNone(px[0][0])                     # canto transparente
        self.assertEqual(px[16][2], (0xC8, 0x10, 0x2E))  # fundo vermelho
        self.assertIn((255, 255, 255), {c for linha in px for c in linha})  # cachorro

    def test_svg(self):
        from banco.interface import logo
        texto = logo.svg()
        self.assertTrue(texto.startswith("<svg") and texto.endswith("</svg>"))
        self.assertEqual(texto.count("<polygon"), len(logo.camadas()))


def _tem_tela():
    try:
        raiz = tk.Tk()
    except tk.TclError:
        return False
    raiz.destroy()
    return True


@unittest.skipUnless(_tem_tela(), "sem tela disponível para abrir a janela")
class TestTelas(unittest.TestCase):
    """Abre o app, percorre todas as telas e confere que nada quebra."""

    def setUp(self):
        from banco.interface import app as gui
        self.gui = gui
        self._tmp = tempfile.TemporaryDirectory()
        self.banco = Banco24H(Persistencia(self._tmp.name))
        self.bia = self.banco.cadastrar_cliente("111.444.777-35", "Bianca Souza", "4321")
        self.erros = []
        self.app = gui.App(self.banco)
        self.app.withdraw()
        self.app.report_callback_exception = lambda *e: self.erros.append(e)

    def tearDown(self):
        self.app.destroy()
        self._tmp.cleanup()

    def esperar(self, ms=600):
        """Deixa as animações rodarem."""
        fim = []
        self.app.after(ms, lambda: fim.append(True))
        while not fim:
            self.app.update()

    def tela(self):
        return self.app._tela

    def test_brasao_da_uesc_carrega_reduzido(self):
        from banco.interface.componentes import ARQUIVO_BRASAO, imagem_brasao
        if not os.path.exists(ARQUIVO_BRASAO):
            self.skipTest("arquivo do brasão não encontrado")
        img = imagem_brasao(self.app, 64, "#FFFFFF")
        self.assertIsNotNone(img)
        self.assertEqual(img.height(), 64)
        self.assertLess(img.width(), 64)  # o brasão é mais alto que largo

    def test_fluxo_completo(self):
        # login com campos vazios mostra erro e não entra
        self.tela().entrar()
        self.assertIsInstance(self.tela(), self.gui.TelaLogin)

        # cadastro
        self.app.mostrar(self.gui.TelaCadastro)
        self.esperar()
        t = self.tela()
        t.cpf.var.set("529.982.247-25")
        t.nome.var.set("Ana Clara Ribeiro")
        t.senha.var.set("1234")
        t.conf.var.set("1234")
        t.criar()
        self.assertIsNotNone(self.banco.nome_titular(1002))

        # login
        self.app.mostrar(self.gui.TelaLogin, cpf="529.982.247-25")
        self.esperar()
        self.tela().senha.var.set("1234")
        self.tela().entrar()
        self.esperar(300)
        self.assertIsInstance(self.tela(), self.gui.TelaPrincipal)
        principal = self.tela()
        conta = self.app.conta_num

        # depósito
        principal.navegar("depositar")
        principal._pagina.campo.var.set("R$ 500,00")
        principal._pagina._confirmar()
        self.assertEqual(self.banco.saldo(conta), Decimal("500.00"))

        # saque acima do saldo é bloqueado na própria tela
        principal.navegar("sacar")
        principal._pagina.campo.var.set("R$ 900,00")
        principal._pagina._confirmar()
        self.assertEqual(self.banco.saldo(conta), Decimal("500.00"))

        # transferência: preencher, revisar e confirmar
        principal.navegar("transferir")
        pg = principal._pagina
        pg.c_destino.var.set(str(self.bia.numero))
        pg.c_valor.var.set("R$ 120,00")
        pg._revisar()
        pg._confirmar()
        self.assertEqual(self.banco.saldo(conta), Decimal("380.00"))
        self.assertEqual(self.banco.saldo(self.bia.numero), Decimal("120.00"))

        # demais páginas abrem sem erro
        for chave in ("extrato", "perfil", "inicio"):
            principal.navegar(chave)
            self.esperar(200)

        # sair
        principal.sair()
        self.esperar()
        self.assertIsInstance(self.tela(), self.gui.TelaLogin)
        self.assertEqual(self.erros, [])


if __name__ == "__main__":
    unittest.main()
