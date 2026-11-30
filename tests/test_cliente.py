"""Testes da classe Cliente: validação de CPF, formatação e senha."""
import unittest

from banco.modelos.cliente import Cliente

CPF_VALIDO = "529.982.247-25"


class TestValidacaoCpf(unittest.TestCase):
    def test_cpf_valido_com_e_sem_mascara(self):
        self.assertTrue(Cliente.cpf_valido("529.982.247-25"))
        self.assertTrue(Cliente.cpf_valido("52998224725"))

    def test_digito_verificador_errado(self):
        self.assertFalse(Cliente.cpf_valido("529.982.247-26"))

    def test_cpf_com_todos_os_digitos_iguais(self):
        for d in "0123456789":
            with self.subTest(digito=d):
                self.assertFalse(Cliente.cpf_valido(d * 11))

    def test_cpf_com_tamanho_errado(self):
        self.assertFalse(Cliente.cpf_valido("123"))
        self.assertFalse(Cliente.cpf_valido(""))
        self.assertFalse(Cliente.cpf_valido("529982247251"))


class TestFormatacao(unittest.TestCase):
    def test_formatar_cpf_completo(self):
        self.assertEqual(Cliente.formatar_cpf("52998224725"), "529.982.247-25")

    def test_formatar_cpf_incompleto_para_mascara(self):
        self.assertEqual(Cliente.formatar_cpf("529"), "529")
        self.assertEqual(Cliente.formatar_cpf("5299"), "529.9")
        self.assertEqual(Cliente.formatar_cpf("5299822"), "529.982.2")
        self.assertEqual(Cliente.formatar_cpf("5299822472"), "529.982.247-2")

    def test_formatar_cpf_ignora_excesso_e_letras(self):
        self.assertEqual(Cliente.formatar_cpf("529a982b24725999"), "529.982.247-25")

    def test_formatar_telefone(self):
        self.assertEqual(Cliente.formatar_telefone(""), "")
        self.assertEqual(Cliente.formatar_telefone("73"), "(73")
        self.assertEqual(Cliente.formatar_telefone("7332211234"), "(73) 3221-1234")
        self.assertEqual(Cliente.formatar_telefone("73999991234"), "(73) 99999-1234")


class TestCriacao(unittest.TestCase):
    def test_cria_cliente_com_dados_formatados(self):
        c = Cliente("52998224725", "  Ana Clara  ", "1234", "73999991234")
        self.assertEqual(c.cpf, "529.982.247-25")
        self.assertEqual(c.nome, "Ana Clara")
        self.assertEqual(c.telefone, "(73) 99999-1234")
        self.assertEqual(c.contas, [])

    def test_telefone_opcional(self):
        self.assertEqual(Cliente(CPF_VALIDO, "Ana", "1234").telefone, "")

    def test_cpf_invalido(self):
        with self.assertRaises(ValueError):
            Cliente("111.111.111-11", "Ana", "1234")

    def test_nome_vazio(self):
        with self.assertRaises(ValueError):
            Cliente(CPF_VALIDO, "   ", "1234")

    def test_telefone_invalido(self):
        with self.assertRaises(ValueError):
            Cliente(CPF_VALIDO, "Ana", "1234", "12345")

    def test_adicionar_conta_sem_repetir(self):
        c = Cliente(CPF_VALIDO, "Ana", "1234")
        c.adicionar_conta(1001)
        c.adicionar_conta(1001)
        c.adicionar_conta(1002)
        self.assertEqual(c.contas, [1001, 1002])


class TestSenha(unittest.TestCase):
    def setUp(self):
        self.cliente = Cliente(CPF_VALIDO, "Ana", "1234")

    def test_senha_nao_fica_guardada_em_texto(self):
        self.assertNotIn(b"1234", self.cliente._hash)
        self.assertFalse(any(v == "1234" for v in vars(self.cliente).values()))

    def test_verificar_senha(self):
        self.assertTrue(self.cliente.verificar_senha("1234"))
        self.assertFalse(self.cliente.verificar_senha("4321"))
        self.assertFalse(self.cliente.verificar_senha(""))

    def test_mesma_senha_gera_hash_diferente_por_cliente(self):
        outro = Cliente("111.444.777-35", "Bia", "1234")
        self.assertNotEqual(self.cliente._hash, outro._hash)

    def test_alterar_senha(self):
        self.cliente.alterar_senha("1234", "nova123")
        self.assertTrue(self.cliente.verificar_senha("nova123"))
        self.assertFalse(self.cliente.verificar_senha("1234"))

    def test_alterar_senha_com_senha_atual_errada(self):
        with self.assertRaises(ValueError):
            self.cliente.alterar_senha("errada", "nova123")
        self.assertTrue(self.cliente.verificar_senha("1234"))

    def test_alterar_para_senha_curta(self):
        with self.assertRaises(ValueError):
            self.cliente.alterar_senha("1234", "12")


if __name__ == "__main__":
    unittest.main()
