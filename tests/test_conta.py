"""Testes das classes Conta e Transacao."""
import unittest
from datetime import datetime
from decimal import Decimal

from banco.modelos.conta import Conta, ErroOperacao, SaldoInsuficiente
from banco.modelos.movimentacao import Transacao


class TestDeposito(unittest.TestCase):
    def setUp(self):
        self.conta = Conta(1001, "529.982.247-25")

    def test_conta_nova_comeca_zerada(self):
        self.assertEqual(self.conta.saldo, Decimal("0.00"))
        self.assertEqual(self.conta.extrato(), [])

    def test_depositar(self):
        self.conta.depositar(Decimal("100.50"))
        self.assertEqual(self.conta.saldo, Decimal("100.50"))

    def test_deposito_arredonda_centavos(self):
        self.conta.depositar("10.005")
        self.assertEqual(self.conta.saldo, Decimal("10.01"))

    def test_deposito_zero_ou_negativo(self):
        for valor in ("0", "-5", "0.001"):
            with self.subTest(valor=valor), self.assertRaises(ErroOperacao):
                self.conta.depositar(valor)
        self.assertEqual(self.conta.saldo, Decimal("0.00"))

    def test_deposito_registra_transacao(self):
        self.conta.depositar(50)
        t = self.conta.extrato()[0]
        self.assertEqual(t.tipo, "DEPÓSITO")
        self.assertEqual(t.valor, Decimal("50.00"))
        self.assertEqual(t.saldo_apos, Decimal("50.00"))


class TestSaque(unittest.TestCase):
    def setUp(self):
        self.conta = Conta(1001, "529.982.247-25")
        self.conta.depositar(100)

    def test_sacar(self):
        self.conta.sacar(30)
        self.assertEqual(self.conta.saldo, Decimal("70.00"))
        self.assertEqual(self.conta.extrato()[-1].tipo, "SAQUE")

    def test_sacar_todo_o_saldo(self):
        self.conta.sacar(100)
        self.assertEqual(self.conta.saldo, Decimal("0.00"))

    def test_saldo_insuficiente(self):
        with self.assertRaises(SaldoInsuficiente):
            self.conta.sacar("100.01")
        self.assertEqual(self.conta.saldo, Decimal("100.00"))
        self.assertEqual(len(self.conta.extrato()), 1)  # só o depósito

    def test_saldo_insuficiente_e_um_erro_de_operacao(self):
        self.assertTrue(issubclass(SaldoInsuficiente, ErroOperacao))


class TestTransferencia(unittest.TestCase):
    def setUp(self):
        self.origem = Conta(1001, "529.982.247-25")
        self.destino = Conta(1002, "111.444.777-35")
        self.origem.depositar(200)

    def test_transferir(self):
        self.origem.transferir(self.destino, 75)
        self.assertEqual(self.origem.saldo, Decimal("125.00"))
        self.assertEqual(self.destino.saldo, Decimal("75.00"))

    def test_transferencia_registra_nas_duas_contas(self):
        self.origem.transferir(self.destino, 75)
        enviada = self.origem.extrato()[-1]
        recebida = self.destino.extrato()[-1]
        self.assertEqual(enviada.tipo, "TRANSF. ENVIADA")
        self.assertEqual(enviada.descricao, "para conta 1002")
        self.assertEqual(recebida.tipo, "TRANSF. RECEBIDA")
        self.assertEqual(recebida.descricao, "da conta 1001")

    def test_transferir_para_a_mesma_conta(self):
        with self.assertRaises(ErroOperacao):
            self.origem.transferir(self.origem, 10)
        self.assertEqual(self.origem.saldo, Decimal("200.00"))

    def test_transferir_sem_saldo_nao_altera_nada(self):
        with self.assertRaises(SaldoInsuficiente):
            self.origem.transferir(self.destino, 500)
        self.assertEqual(self.origem.saldo, Decimal("200.00"))
        self.assertEqual(self.destino.saldo, Decimal("0.00"))
        self.assertEqual(self.destino.extrato(), [])

    def test_transferir_valor_invalido(self):
        with self.assertRaises(ErroOperacao):
            self.origem.transferir(self.destino, 0)


class TestExtrato(unittest.TestCase):
    def setUp(self):
        self.conta = Conta(1001, "529.982.247-25")
        for v in (10, 20, 30, 40):
            self.conta.depositar(v)

    def test_extrato_em_ordem_cronologica(self):
        valores = [t.valor for t in self.conta.extrato()]
        self.assertEqual(valores, [Decimal(v) for v in (10, 20, 30, 40)])

    def test_ultimas_transacoes(self):
        valores = [t.valor for t in self.conta.extrato(2)]
        self.assertEqual(valores, [Decimal(30), Decimal(40)])

    def test_extrato_e_uma_copia(self):
        self.conta.extrato().clear()
        self.assertEqual(len(self.conta.extrato()), 4)

    def test_saldo_apos_acumula(self):
        self.assertEqual([t.saldo_apos for t in self.conta.extrato()],
                         [Decimal(v) for v in (10, 30, 60, 100)])


class TestTransacao(unittest.TestCase):
    def test_data_preenchida_automaticamente(self):
        antes = datetime.now()
        t = Transacao("DEPÓSITO", Decimal("1"), Decimal("1"))
        self.assertGreaterEqual(t.data_hora, antes)

    def test_texto_da_transacao(self):
        t = Transacao("SAQUE", Decimal("5"), Decimal("95"),
                      data_hora=datetime(2026, 1, 2, 3, 4, 5))
        texto = str(t)
        self.assertIn("02/01/2026 03:04:05", texto)
        self.assertIn("SAQUE", texto)
        self.assertIn("5.00", texto)


if __name__ == "__main__":
    unittest.main()
