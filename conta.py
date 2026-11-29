"""Classes Conta e Transacao do UESC-Banco 24h."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import List


class ErroOperacao(Exception):
    """Erro nas regras das operações (valor inválido, etc.)."""


class SaldoInsuficiente(ErroOperacao):
    pass


def _dinheiro(valor) -> Decimal:
    v = Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if v <= 0:
        raise ErroOperacao("O valor deve ser maior que zero.")
    return v


@dataclass
class Transacao:
    tipo: str            # DEPÓSITO, SAQUE, TRANSF. ENVIADA, TRANSF. RECEBIDA
    valor: Decimal
    saldo_apos: Decimal
    descricao: str = ""
    data_hora: datetime = None

    def __post_init__(self):
        if self.data_hora is None:
            self.data_hora = datetime.now()

    def __str__(self) -> str:
        return (f"{self.data_hora:%d/%m/%Y %H:%M:%S}  {self.tipo:<16} "
                f"R$ {self.valor:>10.2f}  saldo R$ {self.saldo_apos:>10.2f}")


class Conta:
    AGENCIA = "0001"

    def __init__(self, numero: int, cpf_titular: str):
        self.numero = numero
        self.cpf_titular = cpf_titular
        self.saldo = Decimal("0.00")
        self.transacoes: List[Transacao] = []
        self.data_abertura = datetime.now()

    def _registrar(self, tipo: str, valor: Decimal, descricao: str = "") -> None:
        self.transacoes.append(Transacao(tipo, valor, self.saldo, descricao))

    def depositar(self, valor) -> None:
        v = _dinheiro(valor)
        self.saldo += v
        self._registrar("DEPÓSITO", v)

    def sacar(self, valor) -> None:
        v = _dinheiro(valor)
        if v > self.saldo:
            raise SaldoInsuficiente("Saldo insuficiente.")
        self.saldo -= v
        self._registrar("SAQUE", v)

    def transferir(self, destino: "Conta", valor) -> None:
        if destino.numero == self.numero:
            raise ErroOperacao("Não é possível transferir para a mesma conta.")
        v = _dinheiro(valor)
        if v > self.saldo:
            raise SaldoInsuficiente("Saldo insuficiente.")
        self.saldo -= v
        self._registrar("TRANSF. ENVIADA", v, f"para conta {destino.numero}")
        destino.saldo += v
        destino._registrar("TRANSF. RECEBIDA", v, f"da conta {self.numero}")

    def extrato(self, ultimas: int = None) -> List[Transacao]:
        return self.transacoes[-ultimas:] if ultimas else list(self.transacoes)

    def __str__(self) -> str:
        return f"Ag. {self.AGENCIA} / Conta {self.numero} - saldo R$ {self.saldo:.2f}"
