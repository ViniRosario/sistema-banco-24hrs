"""Testes dos casos de uso do Banco24H (regras de negócio + persistência)."""
import tempfile
import unittest
from decimal import Decimal

from banco.banco24h import Banco24H, ErroAutenticacao
from banco.modelos.conta import ErroOperacao, SaldoInsuficiente
from banco.persistencia.repositorio import Persistencia

CPF_ANA = "529.982.247-25"
CPF_BIA = "111.444.777-35"


class BaseBanco(unittest.TestCase):
    """Cria um banco novo, com dados numa pasta temporária, para cada teste."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.banco = self.novo_banco()

    def tearDown(self):
        self._tmp.cleanup()

    def novo_banco(self):
        """Abre o banco de novo a partir dos arquivos (simula reiniciar o programa)."""
        return Banco24H(Persistencia(self._tmp.name))


class TestParseValor(unittest.TestCase):
    def test_formatos_aceitos(self):
        casos = {
            "10": "10", "10,5": "10.5", "10.5": "10.5", "1.234,56": "1234.56",
            "1.000": "1000", "R$ 1.234,56": "1234.56", " 7,00 ": "7.00",
            "1.000.000": "1000000",
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(Banco24H.parse_valor(texto), Decimal(esperado))

    def test_valores_invalidos(self):
        for texto in ("", "   ", "abc", "1,2,3", "NaN", "Infinity"):
            with self.subTest(texto=texto), self.assertRaises(ErroOperacao):
                Banco24H.parse_valor(texto)

    def test_limite_por_operacao(self):
        self.assertEqual(Banco24H.parse_valor("1000000"), Decimal("1000000"))
        with self.assertRaises(ErroOperacao):
            Banco24H.parse_valor("1000000,01")


class TestCadastro(BaseBanco):
    def test_cadastrar_cria_conta_vinculada(self):
        conta = self.banco.cadastrar_cliente(CPF_ANA, "Ana Clara", "1234")
        self.assertEqual(conta.numero, 1001)
        self.assertEqual(conta.cpf_titular, CPF_ANA)
        cliente = self.banco.db.clientes.obter(CPF_ANA)
        self.assertEqual(cliente.contas, [1001])

    def test_numeros_de_conta_sequenciais(self):
        c1 = self.banco.cadastrar_cliente(CPF_ANA, "Ana", "1234")
        c2 = self.banco.cadastrar_cliente(CPF_BIA, "Bia", "1234")
        self.assertEqual((c1.numero, c2.numero), (1001, 1002))

    def test_cpf_sem_mascara_e_salvo_formatado(self):
        self.banco.cadastrar_cliente("52998224725", "Ana", "1234")
        self.assertTrue(self.banco.db.clientes.existe(CPF_ANA))

    def test_cpf_duplicado(self):
        self.banco.cadastrar_cliente(CPF_ANA, "Ana", "1234")
        with self.assertRaises(ErroOperacao):
            self.banco.cadastrar_cliente("52998224725", "Outra Ana", "9999")

    def test_senha_curta(self):
        with self.assertRaises(ErroOperacao):
            self.banco.cadastrar_cliente(CPF_ANA, "Ana", "123")

    def test_dados_invalidos_viram_erro_de_operacao(self):
        with self.assertRaises(ErroOperacao):
            self.banco.cadastrar_cliente("123.456.789-00", "Ana", "1234")
        with self.assertRaises(ErroOperacao):
            self.banco.cadastrar_cliente(CPF_ANA, "", "1234")
        self.assertEqual(len(self.banco.db.clientes), 0)
        self.assertEqual(len(self.banco.db.contas), 0)


class TestAutenticacao(BaseBanco):
    def setUp(self):
        super().setUp()
        self.conta = self.banco.cadastrar_cliente(CPF_ANA, "Ana", "1234")

    def test_login_correto(self):
        cliente, conta = self.banco.autenticar("52998224725", "1234")
        self.assertEqual(cliente.nome, "Ana")
        self.assertEqual(conta.numero, self.conta.numero)

    def test_senha_errada(self):
        with self.assertRaises(ErroAutenticacao):
            self.banco.autenticar(CPF_ANA, "0000")

    def test_cpf_inexistente(self):
        with self.assertRaises(ErroAutenticacao):
            self.banco.autenticar(CPF_BIA, "1234")

    def test_mesma_mensagem_para_cpf_e_senha_errados(self):
        """Não revela se o CPF existe."""
        with self.assertRaises(ErroAutenticacao) as e1:
            self.banco.autenticar(CPF_ANA, "0000")
        with self.assertRaises(ErroAutenticacao) as e2:
            self.banco.autenticar(CPF_BIA, "0000")
        self.assertEqual(str(e1.exception), str(e2.exception))

    def test_login_funciona_apos_reiniciar(self):
        cliente, _ = self.novo_banco().autenticar(CPF_ANA, "1234")
        self.assertEqual(cliente.cpf, CPF_ANA)


class TestOperacoes(BaseBanco):
    def setUp(self):
        super().setUp()
        self.ana = self.banco.cadastrar_cliente(CPF_ANA, "Ana Clara Ribeiro", "1234").numero
        self.bia = self.banco.cadastrar_cliente(CPF_BIA, "Bianca Souza", "4321").numero

    def test_depositar_e_consultar_saldo(self):
        self.banco.depositar(self.ana, "1.250,00")
        self.assertEqual(self.banco.saldo(self.ana), Decimal("1250.00"))

    def test_sacar(self):
        self.banco.depositar(self.ana, "100")
        self.banco.sacar(self.ana, "40,50")
        self.assertEqual(self.banco.saldo(self.ana), Decimal("59.50"))

    def test_sacar_sem_saldo(self):
        with self.assertRaises(SaldoInsuficiente):
            self.banco.sacar(self.ana, "1")

    def test_operacoes_ficam_salvas(self):
        self.banco.depositar(self.ana, "300")
        self.banco.sacar(self.ana, "100")
        reaberto = self.novo_banco()
        self.assertEqual(reaberto.saldo(self.ana), Decimal("200.00"))
        self.assertEqual([t.tipo for t in reaberto.extrato(self.ana)],
                         ["DEPÓSITO", "SAQUE"])

    def test_transferir(self):
        self.banco.depositar(self.ana, "500")
        self.banco.transferir(self.ana, str(self.bia), "150")
        self.assertEqual(self.banco.saldo(self.ana), Decimal("350.00"))
        self.assertEqual(self.banco.saldo(self.bia), Decimal("150.00"))

    def test_transferencia_fica_salva_nas_duas_contas(self):
        self.banco.depositar(self.ana, "500")
        self.banco.transferir(self.ana, self.bia, "150")
        reaberto = self.novo_banco()
        self.assertEqual(reaberto.saldo(self.ana), Decimal("350.00"))
        self.assertEqual(reaberto.saldo(self.bia), Decimal("150.00"))
        self.assertEqual(reaberto.extrato(self.bia)[-1].tipo, "TRANSF. RECEBIDA")

    def test_destino_com_agencia_na_frente(self):
        self.banco.depositar(self.ana, "100")
        self.banco.transferir(self.ana, f"0001 {self.bia}", "10")
        self.assertEqual(self.banco.saldo(self.bia), Decimal("10.00"))

    def test_destino_vazio_ou_inexistente(self):
        self.banco.depositar(self.ana, "100")
        for destino in ("", "abc", "9999"):
            with self.subTest(destino=destino), self.assertRaises(ErroOperacao):
                self.banco.transferir(self.ana, destino, "10")
        self.assertEqual(self.banco.saldo(self.ana), Decimal("100.00"))

    def test_transferir_para_si_mesmo(self):
        self.banco.depositar(self.ana, "100")
        with self.assertRaises(ErroOperacao):
            self.banco.transferir(self.ana, self.ana, "10")

    def test_conta_inexistente(self):
        with self.assertRaises(ErroOperacao):
            self.banco.saldo(9999)
        with self.assertRaises(ErroOperacao):
            self.banco.depositar(9999, "10")

    def test_extrato_ultimas(self):
        for v in ("10", "20", "30"):
            self.banco.depositar(self.ana, v)
        valores = [t.valor for t in self.banco.extrato(self.ana, 2)]
        self.assertEqual(valores, [Decimal("20"), Decimal("30")])

    def test_nome_titular(self):
        self.assertEqual(self.banco.nome_titular(self.bia), "Bianca Souza")
        self.assertIsNone(self.banco.nome_titular(9999))


class TestAlterarSenha(BaseBanco):
    def setUp(self):
        super().setUp()
        self.banco.cadastrar_cliente(CPF_ANA, "Ana", "1234")

    def test_alterar_senha(self):
        self.banco.alterar_senha(CPF_ANA, "1234", "nova123")
        reaberto = self.novo_banco()
        reaberto.autenticar(CPF_ANA, "nova123")
        with self.assertRaises(ErroAutenticacao):
            reaberto.autenticar(CPF_ANA, "1234")

    def test_senha_atual_errada(self):
        with self.assertRaises(ErroOperacao):
            self.banco.alterar_senha(CPF_ANA, "errada", "nova123")
        self.banco.autenticar(CPF_ANA, "1234")

    def test_cliente_inexistente(self):
        with self.assertRaises(ErroOperacao):
            self.banco.alterar_senha(CPF_BIA, "1234", "nova123")


if __name__ == "__main__":
    unittest.main()
