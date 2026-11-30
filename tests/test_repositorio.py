"""Testes da persistência em arquivos pickle."""
import os
import tempfile
import unittest

from banco.persistencia.repositorio import PASTA_DADOS, Persistencia, RepositorioPickle


class TestRepositorioPickle(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.caminho = os.path.join(self._tmp.name, "teste.pkl")
        self.repo = RepositorioPickle(self.caminho)

    def tearDown(self):
        self._tmp.cleanup()

    def test_comeca_vazio(self):
        self.assertEqual(len(self.repo), 0)
        self.assertIsNone(self.repo.obter("x"))
        self.assertFalse(self.repo.existe("x"))

    def test_inserir_e_obter(self):
        self.repo.inserir("a", {"valor": 1})
        self.assertTrue(self.repo.existe("a"))
        self.assertEqual(self.repo.obter("a"), {"valor": 1})

    def test_inserir_chave_repetida(self):
        self.repo.inserir("a", 1)
        with self.assertRaises(KeyError):
            self.repo.inserir("a", 2)

    def test_atualizar(self):
        self.repo.inserir("a", 1)
        self.repo.atualizar("a", 2)
        self.assertEqual(self.repo.obter("a"), 2)

    def test_atualizar_inexistente(self):
        with self.assertRaises(KeyError):
            self.repo.atualizar("nada", 1)

    def test_salvar_insere_ou_atualiza(self):
        self.repo.salvar("a", 1)
        self.repo.salvar("a", 2)
        self.assertEqual(self.repo.obter("a"), 2)
        self.assertEqual(len(self.repo), 1)

    def test_remover(self):
        self.repo.inserir("a", 1)
        self.repo.remover("a")
        self.assertFalse(self.repo.existe("a"))
        with self.assertRaises(KeyError):
            self.repo.remover("a")

    def test_listar_e_chaves(self):
        self.repo.inserir(1, "um")
        self.repo.inserir(2, "dois")
        self.assertEqual(sorted(self.repo.chaves()), [1, 2])
        self.assertEqual(sorted(self.repo.listar()), ["dois", "um"])

    def test_dados_sobrevivem_ao_reabrir(self):
        self.repo.inserir("a", [1, 2, 3])
        reaberto = RepositorioPickle(self.caminho)
        self.assertEqual(reaberto.obter("a"), [1, 2, 3])

    def test_arquivo_vazio_e_tratado_como_repositorio_vazio(self):
        open(self.caminho, "wb").close()
        self.assertEqual(len(RepositorioPickle(self.caminho)), 0)

    def test_nao_deixa_arquivos_temporarios(self):
        for i in range(5):
            self.repo.salvar(i, i)
        self.assertEqual(os.listdir(self._tmp.name), ["teste.pkl"])

    def test_cria_a_pasta_se_nao_existir(self):
        caminho = os.path.join(self._tmp.name, "sub", "pasta", "dados.pkl")
        RepositorioPickle(caminho).inserir("a", 1)
        self.assertTrue(os.path.exists(caminho))


class TestPersistencia(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db = Persistencia(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_cria_os_dois_arquivos(self):
        self.db.clientes.salvar("x", 1)
        self.db.contas.salvar(1001, 1)
        arquivos = sorted(os.listdir(self._tmp.name))
        self.assertEqual(arquivos, ["clientes.pkl", "contas.pkl"])

    def test_primeira_conta_e_1001(self):
        self.assertEqual(self.db.proximo_numero_conta(), 1001)

    def test_proximo_numero_conta(self):
        self.db.contas.inserir(1001, "a")
        self.db.contas.inserir(1005, "b")
        self.assertEqual(self.db.proximo_numero_conta(), 1006)

    def test_pasta_padrao_e_dados_na_raiz_do_projeto(self):
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.assertEqual(os.path.normcase(PASTA_DADOS),
                         os.path.normcase(os.path.join(raiz, "dados")))


if __name__ == "__main__":
    unittest.main()
