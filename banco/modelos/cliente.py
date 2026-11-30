"""Classe Cliente do UESC-Banco 24h."""
import hashlib
import hmac
import os
import re
from typing import List


class Cliente:
    def __init__(self, cpf: str, nome: str, senha: str, telefone: str = ""):
        if not self.cpf_valido(cpf):
            raise ValueError("CPF inválido. Confira os dígitos.")
        if not nome.strip():
            raise ValueError("O nome é obrigatório.")
        if telefone.strip() and len(self.somente_digitos(telefone)) not in (10, 11):
            raise ValueError("Telefone inválido. Informe DDD + número.")
        self.cpf = self.formatar_cpf(cpf)              # 000.000.000-00
        self.nome = nome.strip()
        self.telefone = self.formatar_telefone(telefone)  # (00) 00000-0000
        self._salt = os.urandom(16)
        self._hash = self._gerar_hash(senha, self._salt)
        self.contas: List[int] = []  # guarda só os números das contas

    # formatação de cpf e telefone
    @staticmethod
    def somente_digitos(texto: str) -> str:
        return re.sub(r"\D", "", texto)

    @staticmethod
    def formatar_cpf(texto: str) -> str:
        """Coloca pontos e hífen no CPF. Funciona com CPF incompleto (usado na máscara)."""
        d = Cliente.somente_digitos(texto)[:11]
        r = d[:3]
        if len(d) > 3:
            r += "." + d[3:6]
        if len(d) > 6:
            r += "." + d[6:9]
        if len(d) > 9:
            r += "-" + d[9:11]
        return r

    @staticmethod
    def normalizar_cpf(cpf: str) -> str:
        """Devolve o CPF formatado, que é a chave usada para guardar o cliente."""
        return Cliente.formatar_cpf(cpf)

    @staticmethod
    def formatar_telefone(texto: str) -> str:
        """Formata como (00) 0000-0000 ou (00) 00000-0000, mesmo incompleto."""
        d = Cliente.somente_digitos(texto)[:11]
        if not d:
            return ""
        if len(d) <= 2:
            return "(" + d
        resto = d[2:]
        corte = 5 if len(d) == 11 else 4
        if len(resto) > corte:
            resto = resto[:corte] + "-" + resto[corte:]
        return f"({d[:2]}) {resto}"

    # validação do cpf
    @staticmethod
    def cpf_valido(cpf: str) -> bool:
        cpf = Cliente.somente_digitos(cpf)
        if len(cpf) != 11 or cpf == cpf[0] * 11:
            return False
        for n in (9, 10):
            soma = sum(int(cpf[i]) * (n + 1 - i) for i in range(n))
            dv = (soma * 10) % 11 % 10
            if dv != int(cpf[n]):
                return False
        return True

    # senha
    @staticmethod
    def _gerar_hash(senha: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt, 100_000)

    def verificar_senha(self, senha: str) -> bool:
        return hmac.compare_digest(self._hash, self._gerar_hash(senha, self._salt))

    def alterar_senha(self, senha_atual: str, nova_senha: str) -> None:
        if not self.verificar_senha(senha_atual):
            raise ValueError("Senha atual incorreta.")
        if len(nova_senha) < 4:
            raise ValueError("A nova senha deve ter ao menos 4 caracteres.")
        self._salt = os.urandom(16)
        self._hash = self._gerar_hash(nova_senha, self._salt)

    # contas do cliente
    def adicionar_conta(self, numero: int) -> None:
        if numero not in self.contas:
            self.contas.append(numero)

    def __str__(self) -> str:
        return f"{self.nome} (CPF {self.cpf})"
