"""Interface gráfica (Tkinter) do UESC-Banco 24h."""
import tkinter as tk
from tkinter import messagebox, ttk

from banco import Banco24H
from cliente import Cliente
from conta import Conta, ErroOperacao

VERMELHO = "#C62828"
VERMELHO_ESCURO = "#8E0000"
VERMELHO_CLARO = "#FDECEA"
BRANCO = "#FFFFFF"
FONTE = "Helvetica"


def moeda(valor) -> str:
    texto = f"{valor:,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _posicao_apos_digitos(texto: str, quantidade: int) -> int:
    """Posição do cursor logo depois do n-ésimo dígito de `texto`."""
    if quantidade <= 0:
        return 0
    cont = 0
    for i, c in enumerate(texto):
        if c.isdigit():
            cont += 1
            if cont == quantidade:
                return i + 1
    return len(texto)


def aplicar_mascara(entrada: tk.Entry, var: tk.StringVar, formatador):
    """Aplica a máscara (ex.: CPF -> 000.000.000-00) depois de cada tecla
    e deixa o cursor logo depois do último dígito digitado."""
    def reformatar(*_):
        try:
            atual = var.get()
            novo = formatador(atual)
            if novo == atual:
                return
            pos = entrada.index("insert")
            digitos_antes = sum(c.isdigit() for c in atual[:pos])
            var.set(novo)
            entrada.icursor(_posicao_apos_digitos(novo, digitos_antes))
        except tk.TclError:
            pass  # janela já fechada

    entrada.bind("<KeyRelease>", reformatar, add="+")
    entrada.bind("<<Paste>>", lambda ev: entrada.after_idle(reformatar), add="+")
    entrada.bind("<<Cut>>", lambda ev: entrada.after_idle(reformatar), add="+")


class BotaoCor(tk.Label):
    """Botão colorido feito com Label (o botão comum não aceita cor no Mac)."""

    def __init__(self, master, texto, comando, preenchido=True):
        if preenchido:
            bg, fg, hover = VERMELHO, BRANCO, VERMELHO_ESCURO
        else:
            bg, fg, hover = BRANCO, VERMELHO, VERMELHO_CLARO
        super().__init__(master, text=texto, bg=bg, fg=fg, cursor="hand2",
                         font=(FONTE, 11, "bold"), pady=9,
                         highlightthickness=2, highlightbackground=VERMELHO)
        self.bind("<Enter>", lambda e: self.config(bg=hover))
        self.bind("<Leave>", lambda e: self.config(bg=bg))
        self.bind("<Button-1>", lambda e: comando())


def cabecalho(master, titulo, subtitulo=""):
    faixa = tk.Frame(master, bg=VERMELHO)
    faixa.pack(fill="x")
    tk.Label(faixa, text=titulo, bg=VERMELHO, fg=BRANCO,
             font=(FONTE, 24, "bold")).pack(pady=(24, 2))
    tk.Label(faixa, text=subtitulo, bg=VERMELHO, fg="#FFCDD2",
             font=(FONTE, 10)).pack(pady=(0, 22))


def campo(master, rotulo, var, oculto=False):
    tk.Label(master, text=rotulo, bg=BRANCO, fg="#444444", anchor="w",
             font=(FONTE, 9, "bold")).pack(fill="x", pady=(8, 2))
    entrada = tk.Entry(master, textvariable=var, show="*" if oculto else "",
                       relief="flat", bg=BRANCO, fg="#222222",
                       insertbackground=VERMELHO, font=(FONTE, 12),
                       highlightthickness=1, highlightbackground="#BDBDBD",
                       highlightcolor=VERMELHO)
    entrada.pack(fill="x", ipady=6)
    return entrada


class Formulario(tk.Toplevel):
    """Janela pequena para pedir dados (valor, conta de destino, senhas...).
    campos = lista de (rótulo, chave, oculto). Se o usuário cancelar,
    `resultado` fica None; senão, é um dicionário com o que foi digitado."""

    def __init__(self, master, titulo, campos, texto_ok="Confirmar"):
        super().__init__(master)
        self.title(titulo)
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        self.resultado = None
        self._vars = {}

        quadro = ttk.Frame(self, padding=15)
        quadro.grid()
        entradas = []
        for i, (rotulo, chave, oculto) in enumerate(campos):
            ttk.Label(quadro, text=rotulo).grid(row=i, column=0, sticky="w",
                                                pady=4, padx=(0, 10))
            var = tk.StringVar()
            self._vars[chave] = var
            entrada = ttk.Entry(quadro, textvariable=var, width=28,
                                show="*" if oculto else "")
            entrada.grid(row=i, column=1, pady=4)
            entradas.append(entrada)
            if i == 0:
                entrada.focus_set()
        # Enter vai para o próximo campo; no último campo, confirma.
        for i, entrada in enumerate(entradas):
            if i < len(entradas) - 1:
                entrada.bind("<Return>",
                             lambda ev, prox=entradas[i + 1]: prox.focus_set())
            else:
                entrada.bind("<Return>", lambda ev: self._ok())

        botoes = ttk.Frame(quadro)
        botoes.grid(row=len(campos), column=0, columnspan=2, sticky="e",
                    pady=(10, 0))
        ttk.Button(botoes, text="Cancelar", command=self.destroy).pack(
            side="right", padx=(6, 0))
        ttk.Button(botoes, text=texto_ok, command=self._ok).pack(side="right")
        self.bind("<Escape>", lambda ev: self.destroy())

        self.wait_visibility()
        self.grab_set()
        self.wait_window(self)

    def _ok(self):
        self.resultado = {k: v.get() for k, v in self._vars.items()}
        self.destroy()


class TelaLogin(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=BRANCO)
        self.app = app
        self.cpf = tk.StringVar()
        self.senha = tk.StringVar()

        cabecalho(self, "UESC-Banco 24h", "Atendimento 24 horas, todos os dias")
        corpo = tk.Frame(self, bg=BRANCO)
        corpo.pack(fill="both", expand=True, padx=34, pady=(10, 20))

        e_cpf = campo(corpo, "CPF", self.cpf)
        aplicar_mascara(e_cpf, self.cpf, Cliente.formatar_cpf)
        e_senha = campo(corpo, "Senha", self.senha, oculto=True)
        BotaoCor(corpo, "Entrar", self.entrar).pack(fill="x", pady=(22, 0))
        BotaoCor(corpo, "Abrir conta", lambda: app.mostrar(TelaCadastro),
                 preenchido=False).pack(fill="x", pady=(10, 0))
        e_cpf.bind("<Return>", lambda ev: self.entrar())
        e_senha.bind("<Return>", lambda ev: self.entrar())
        e_cpf.focus_set()

    def entrar(self):
        try:
            cliente, conta = self.app.banco.autenticar(self.cpf.get(),
                                                       self.senha.get())
        except ErroOperacao as e:
            messagebox.showerror("Não foi possível entrar", str(e))
            return
        self.app.cliente = cliente
        self.app.conta_num = conta.numero
        self.app.mostrar(TelaPrincipal)


class TelaCadastro(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=BRANCO)
        self.app = app
        cabecalho(self, "Abrir conta", "Preencha seus dados")
        corpo = tk.Frame(self, bg=BRANCO)
        corpo.pack(fill="both", expand=True, padx=34, pady=(4, 16))

        self.vars = {k: tk.StringVar() for k in
                     ("cpf", "nome", "telefone", "senha", "confirmar")}
        e_cpf = campo(corpo, "CPF", self.vars["cpf"])
        aplicar_mascara(e_cpf, self.vars["cpf"], Cliente.formatar_cpf)
        campo(corpo, "Nome completo", self.vars["nome"])
        e_tel = campo(corpo, "Telefone (opcional)", self.vars["telefone"])
        aplicar_mascara(e_tel, self.vars["telefone"], Cliente.formatar_telefone)
        campo(corpo, "Senha", self.vars["senha"], oculto=True)
        campo(corpo, "Confirmar senha", self.vars["confirmar"], oculto=True)

        BotaoCor(corpo, "Criar conta", self.criar).pack(fill="x", pady=(18, 0))
        BotaoCor(corpo, "Voltar", lambda: app.mostrar(TelaLogin),
                 preenchido=False).pack(fill="x", pady=(8, 0))
        e_cpf.focus_set()

    def criar(self):
        d = {k: v.get() for k, v in self.vars.items()}
        if d["senha"] != d["confirmar"]:
            messagebox.showerror("Erro", "As senhas não conferem.")
            return
        try:
            conta = self.app.banco.cadastrar_cliente(
                d["cpf"], d["nome"], d["senha"], d["telefone"])
        except ErroOperacao as e:
            messagebox.showerror("Cadastro não realizado", str(e))
            return
        messagebox.showinfo(
            "Conta criada",
            f"Bem-vindo(a)!\nAgência {Conta.AGENCIA}  •  Conta {conta.numero}")
        self.app.mostrar(TelaLogin)


class TelaPrincipal(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=BRANCO)
        self.app = app

        # faixa vermelha de cima, com o número da conta em destaque
        faixa = tk.Frame(self, bg=VERMELHO)
        faixa.pack(fill="x")
        tk.Label(faixa, text=f"Olá, {app.cliente.nome}", bg=VERMELHO, fg=BRANCO,
                 font=(FONTE, 16, "bold")).pack(anchor="w", padx=24, pady=(20, 10))

        conta = tk.Frame(faixa, bg=VERMELHO_ESCURO)
        conta.pack(fill="x", padx=24, pady=(0, 22))
        tk.Label(conta, text="NÚMERO DA CONTA", bg=VERMELHO_ESCURO, fg="#FFCDD2",
                 font=(FONTE, 9, "bold")).pack(pady=(12, 0))
        tk.Label(conta, text=str(app.conta_num), bg=VERMELHO_ESCURO, fg=BRANCO,
                 font=(FONTE, 34, "bold")).pack()
        tk.Label(conta, text=f"Agência {Conta.AGENCIA}", bg=VERMELHO_ESCURO,
                 fg=BRANCO, font=(FONTE, 10)).pack()
        tk.Label(conta, text="Informe este número para receber transferências",
                 bg=VERMELHO_ESCURO, fg="#FFCDD2", font=(FONTE, 9),
                 wraplength=340, justify="center").pack(pady=(2, 0))
        self.copiar = tk.Label(conta, text="Copiar número", bg=VERMELHO_ESCURO,
                               fg=BRANCO, cursor="hand2",
                               font=(FONTE, 10, "underline"))
        self.copiar.pack(pady=(4, 12))
        self.copiar.bind("<Button-1>", lambda ev: self.copiar_numero())

        # saldo e botões
        corpo = tk.Frame(self, bg=BRANCO)
        corpo.pack(fill="both", expand=True, padx=24, pady=(18, 18))

        cartao = tk.Frame(corpo, bg=VERMELHO_CLARO, highlightthickness=1,
                          highlightbackground="#F5B7B1")
        cartao.pack(fill="x")
        tk.Label(cartao, text="Saldo disponível", bg=VERMELHO_CLARO, fg="#555555",
                 font=(FONTE, 10, "bold")).pack(anchor="w", padx=14, pady=(10, 0))
        self.saldo = tk.StringVar()
        tk.Label(cartao, textvariable=self.saldo, bg=VERMELHO_CLARO,
                 fg=VERMELHO_ESCURO, font=(FONTE, 24, "bold")).pack(
            anchor="w", padx=14, pady=(0, 12))

        grade = tk.Frame(corpo, bg=BRANCO)
        grade.pack(fill="x", pady=(18, 0))
        botoes = [("Depositar", self.depositar), ("Sacar", self.sacar),
                  ("Transferir", self.transferir), ("Extrato", self.extrato),
                  ("Alterar senha", self.alterar_senha), ("Sair", self.sair)]
        for i, (texto, cmd) in enumerate(botoes):
            BotaoCor(grade, texto, cmd, preenchido=(texto != "Sair")).grid(
                row=i // 2, column=i % 2, sticky="ew", padx=5, pady=5)
        grade.columnconfigure(0, weight=1, uniform="botoes")
        grade.columnconfigure(1, weight=1, uniform="botoes")
        self.atualizar_saldo()

    def copiar_numero(self):
        self.clipboard_clear()
        self.clipboard_append(str(self.app.conta_num))
        self.copiar.config(text="Número copiado!")
        self.after(1500, self._restaurar_copiar)

    def _restaurar_copiar(self):
        try:
            self.copiar.config(text="Copiar número")
        except tk.TclError:
            pass  # tela já fechada

    # funções auxiliares
    def atualizar_saldo(self):
        self.saldo.set(moeda(self.app.banco.saldo(self.app.conta_num)))

    def _executar(self, acao, mensagem_sucesso):
        try:
            acao()
        except ErroOperacao as e:
            messagebox.showerror("Operação não realizada", str(e))
            return
        self.atualizar_saldo()
        messagebox.showinfo("UESC-Banco 24h", mensagem_sucesso)

    # operações da conta
    def depositar(self):
        d = Formulario(self, "Depósito", [("Valor (R$)", "valor", False)]).resultado
        if d:
            self._executar(
                lambda: self.app.banco.depositar(self.app.conta_num, d["valor"]),
                "Depósito realizado com sucesso.")

    def sacar(self):
        d = Formulario(self, "Saque", [("Valor (R$)", "valor", False)]).resultado
        if d:
            self._executar(
                lambda: self.app.banco.sacar(self.app.conta_num, d["valor"]),
                "Saque realizado com sucesso.")

    def transferir(self):
        d = Formulario(self, "Transferência",
                       [("Conta de destino", "destino", False),
                        ("Valor (R$)", "valor", False)]).resultado
        if d:
            self._executar(
                lambda: self.app.banco.transferir(
                    self.app.conta_num, d["destino"], d["valor"]),
                "Transferência realizada com sucesso.")

    def extrato(self):
        transacoes = self.app.banco.extrato(self.app.conta_num)
        janela = tk.Toplevel(self)
        janela.title("Extrato")
        janela.geometry("760x360")
        colunas = [("data", "Data/hora", 140, "w"), ("tipo", "Tipo", 130, "w"),
                   ("desc", "Descrição", 160, "w"), ("valor", "Valor", 140, "e"),
                   ("saldo", "Saldo", 140, "e")]
        arvore = ttk.Treeview(janela, columns=[c[0] for c in colunas],
                              show="headings")
        for chave, titulo, largura, ancora in colunas:
            arvore.heading(chave, text=titulo)
            arvore.column(chave, width=largura, anchor=ancora)
        barra = ttk.Scrollbar(janela, orient="vertical", command=arvore.yview)
        arvore.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        arvore.pack(fill="both", expand=True)
        for t in reversed(transacoes):  # mais recentes primeiro
            arvore.insert("", "end", values=(
                f"{t.data_hora:%d/%m/%Y %H:%M:%S}", t.tipo, t.descricao,
                moeda(t.valor), moeda(t.saldo_apos)))

    def alterar_senha(self):
        d = Formulario(self, "Alterar senha",
                       [("Senha atual", "atual", True),
                        ("Nova senha", "nova", True),
                        ("Confirmar nova senha", "confirmar", True)]).resultado
        if not d:
            return
        if d["nova"] != d["confirmar"]:
            messagebox.showerror("Erro", "As senhas não conferem.")
            return
        try:
            self.app.banco.alterar_senha(self.app.cliente.cpf, d["atual"], d["nova"])
        except ErroOperacao as e:
            messagebox.showerror("Operação não realizada", str(e))
            return
        messagebox.showinfo("UESC-Banco 24h", "Senha alterada com sucesso.")

    def sair(self):
        self.app.cliente = None
        self.app.conta_num = None
        self.app.mostrar(TelaLogin)


class App(tk.Tk):
    def __init__(self, banco: Banco24H):
        super().__init__()
        self.banco = banco
        self.cliente = None
        self.conta_num = None
        self.title("UESC-Banco 24h")
        self.geometry("420x640")
        self.minsize(380, 600)
        self._tela = None
        self.mostrar(TelaLogin)

    def mostrar(self, classe_tela):
        if self._tela is not None:
            self._tela.destroy()
        self._tela = classe_tela(self, self)
        self._tela.pack(fill="both", expand=True)
