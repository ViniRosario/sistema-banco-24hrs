"""Persistência do UESC-Banco 24h: salva os dados em arquivos pickle."""
import os
import pickle
import tempfile
from typing import Any, Dict, List, Optional

_RAIZ_PROJETO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PASTA_DADOS = os.path.join(_RAIZ_PROJETO, "dados")


class RepositorioPickle:
    """Funciona como um dicionário (chave -> objeto) salvo em um arquivo .pkl.

    Toda alteração grava o arquivo. Primeiro escreve num arquivo temporário e
    depois troca pelo original, assim os dados não corrompem se o programa
    fechar no meio da gravação.
    """

    def __init__(self, caminho: str):
        self.caminho = caminho
        self._dados: Dict[Any, Any] = {}
        self._carregar()

    # leitura e gravação do arquivo
    def _carregar(self) -> None:
        if os.path.exists(self.caminho) and os.path.getsize(self.caminho) > 0:
            with open(self.caminho, "rb") as f:
                self._dados = pickle.load(f)
        else:
            self._dados = {}

    def _salvar(self) -> None:
        pasta = os.path.dirname(os.path.abspath(self.caminho))
        os.makedirs(pasta, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=pasta, suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as f:
                pickle.dump(self._dados, f, protocol=pickle.HIGHEST_PROTOCOL)
            os.replace(tmp, self.caminho)
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise

    # operações com os registros
    def inserir(self, chave: Any, objeto: Any) -> None:
        if chave in self._dados:
            raise KeyError(f"Já existe um registro com a chave {chave!r}.")
        self._dados[chave] = objeto
        self._salvar()

    def atualizar(self, chave: Any, objeto: Any) -> None:
        if chave not in self._dados:
            raise KeyError(f"Registro {chave!r} não encontrado.")
        self._dados[chave] = objeto
        self._salvar()

    def salvar(self, chave: Any, objeto: Any) -> None:
        """Insere se não existir, senão atualiza."""
        self._dados[chave] = objeto
        self._salvar()

    def obter(self, chave: Any) -> Optional[Any]:
        return self._dados.get(chave)

    def existe(self, chave: Any) -> bool:
        return chave in self._dados

    def remover(self, chave: Any) -> None:
        if chave not in self._dados:
            raise KeyError(f"Registro {chave!r} não encontrado.")
        del self._dados[chave]
        self._salvar()

    def listar(self) -> List[Any]:
        return list(self._dados.values())

    def chaves(self) -> List[Any]:
        return list(self._dados.keys())

    def __len__(self) -> int:
        return len(self._dados)


class Persistencia:
    """Junta os dois repositórios do sistema (clientes e contas)."""

    def __init__(self, pasta: str = PASTA_DADOS):
        self.clientes = RepositorioPickle(os.path.join(pasta, "clientes.pkl"))
        self.contas = RepositorioPickle(os.path.join(pasta, "contas.pkl"))

    def proximo_numero_conta(self) -> int:
        numeros = self.contas.chaves()
        return (max(numeros) + 1) if numeros else 1001
