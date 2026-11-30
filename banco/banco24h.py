"""Regras do Banco Fabrício: cada método é um caso de uso."""
import re
from decimal import Decimal, InvalidOperation
from typing import List, Optional, Tuple

from banco.modelos.cliente import Cliente
from banco.modelos.conta import Conta, ErroOperacao
from banco.modelos.movimentacao import Transacao
from banco.persistencia.repositorio import Persistencia


class ErroAutenticacao(ErroOperacao):
    pass


class Banco24H:
    LIMITE_OPERACAO = Decimal("1000000")

    def __init__(self, persistencia: Optional[Persistencia] = None):
        self.db = persistencia or Persistencia()

    # funções auxiliares
    @classmethod
    def parse_valor(cls, texto) -> Decimal:
        """Transforma o texto digitado em Decimal.
        Aceita '1.234,56', '10,5', '1.000' (mil) e '10.5'."""
        t = str(texto).strip().replace("R$", "").replace(" ", "")
        if not t:
            raise ErroOperacao("Informe o valor.")
        if "," in t:
            t = t.replace(".", "").replace(",", ".")
        elif re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", t):
            t = t.replace(".", "")  # '1.000' = mil reais
        try:
            v = Decimal(t)
        except InvalidOperation:
            raise ErroOperacao("Valor inválido.")
        if not v.is_finite():
            raise ErroOperacao("Valor inválido.")
        if v > cls.LIMITE_OPERACAO:
            raise ErroOperacao("Valor acima do limite por operação.")
        return v

    def obter_conta(self, numero: int) -> Conta:
        conta = self.db.contas.obter(numero)
        if conta is None:
            raise ErroOperacao("Conta não encontrada.")
        return conta

    def nome_titular(self, numero: int) -> Optional[str]:
        """Nome do dono da conta (usado para confirmar o destino de uma
        transferência), ou None se a conta não existir."""
        conta = self.db.contas.obter(numero)
        if conta is None:
            return None
        cliente = self.db.clientes.obter(conta.cpf_titular)
        return cliente.nome if cliente else None

    # caso de uso: cadastrar-se (abrir conta)
    def cadastrar_cliente(self, cpf: str, nome: str, senha: str,
                          telefone: str = "") -> Conta:
        if len(senha) < 4:
            raise ErroOperacao("A senha deve ter ao menos 4 caracteres.")
        try:
            cliente = Cliente(cpf, nome, senha, telefone)
        except ValueError as e:
            raise ErroOperacao(str(e))
        if self.db.clientes.existe(cliente.cpf):
            raise ErroOperacao("Já existe um cliente com este CPF.")
        conta = Conta(self.db.proximo_numero_conta(), cliente.cpf)
        cliente.adicionar_conta(conta.numero)
        self.db.contas.inserir(conta.numero, conta)
        self.db.clientes.inserir(cliente.cpf, cliente)
        return conta

    # caso de uso: autenticar
    def autenticar(self, cpf: str, senha: str) -> Tuple[Cliente, Conta]:
        cliente = self.db.clientes.obter(Cliente.normalizar_cpf(cpf))
        if cliente is None or not cliente.verificar_senha(senha):
            raise ErroAutenticacao("CPF ou senha inválidos.")
        return cliente, self.obter_conta(cliente.contas[0])

    # caso de uso: consultar saldo
    def saldo(self, numero: int) -> Decimal:
        return self.obter_conta(numero).saldo

    # caso de uso: depositar
    def depositar(self, numero: int, valor) -> None:
        conta = self.obter_conta(numero)
        conta.depositar(self.parse_valor(valor))
        self.db.contas.atualizar(conta.numero, conta)

    # caso de uso: sacar
    def sacar(self, numero: int, valor) -> None:
        conta = self.obter_conta(numero)
        conta.sacar(self.parse_valor(valor))
        self.db.contas.atualizar(conta.numero, conta)

    # caso de uso: transferir
    def transferir(self, numero_origem: int, numero_destino, valor) -> None:
        achados = re.findall(r"\d+", str(numero_destino))
        if not achados:
            raise ErroOperacao("Informe o número da conta de destino.")
        numero_destino = int(achados[-1])  # aceita '1002' ou '0001 1002'
        origem = self.obter_conta(numero_origem)
        destino = self.db.contas.obter(numero_destino)
        if destino is None:
            raise ErroOperacao("Conta de destino não encontrada.")
        origem.transferir(destino, self.parse_valor(valor))
        self.db.contas.atualizar(origem.numero, origem)
        self.db.contas.atualizar(destino.numero, destino)

    # caso de uso: consultar extrato
    def extrato(self, numero: int, ultimas: int = None) -> List[Transacao]:
        return self.obter_conta(numero).extrato(ultimas)

    # caso de uso: alterar senha
    def alterar_senha(self, cpf: str, senha_atual: str, nova_senha: str) -> None:
        cliente = self.db.clientes.obter(Cliente.normalizar_cpf(cpf))
        if cliente is None:
            raise ErroOperacao("Cliente não encontrado.")
        try:
            cliente.alterar_senha(senha_atual, nova_senha)
        except ValueError as e:
            raise ErroOperacao(str(e))
        self.db.clientes.atualizar(cliente.cpf, cliente)
