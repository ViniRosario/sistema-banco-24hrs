"""Classe Transacao (movimentação de conta) do Banco Fabrício."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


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
