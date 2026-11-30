"""Interface gráfica (Tkinter) do Banco Fabrício."""
import re
import tkinter as tk
from datetime import date, datetime, timedelta
from decimal import Decimal
from tkinter import ttk

from banco.banco24h import Banco24H
from banco.interface import tema
from banco.interface.componentes import (
    Avatar, Botao, Campo, Cartao, CirculoSucesso, Divisor, ItemMenu, Segmentado,
    SeloInstitucional, desenhar_marca, desenhar_simbolo, icone_janela,
    Selo, Toast, animar, aplicar_mascara, depois, encurtar, gradiente, limpar,
    mascara_moeda, mascarar_cantos, medir, nome_curto, quebrar_texto,
    retangulo_arredondado, rotulo, suave_forte, tremer, valor_digitado)
from banco.interface.tema import CORES, S, fonte, icone, misturar, moeda
from banco.modelos.cliente import Cliente
from banco.modelos.conta import Conta, ErroOperacao

DIAS = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
        "sexta-feira", "sábado", "domingo")
MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro")

# tipo da transação -> (nome exibido, ícone, é entrada de dinheiro?)
TIPOS = {
    "DEPÓSITO": ("Depósito", "depositar", True),
    "SAQUE": ("Saque", "sacar", False),
    "TRANSF. ENVIADA": ("Transferência enviada", "transferir", False),
    "TRANSF. RECEBIDA": ("Transferência recebida", "transferir", True),
}


def info_tipo(t):
    return TIPOS.get(t.tipo, (t.tipo.title(), "extrato", True))


def data_extenso(dt: datetime) -> str:
    return f"{DIAS[dt.weekday()].capitalize()}, {dt.day} de {MESES[dt.month - 1]}"


def data_relativa(dt: datetime) -> str:
    hoje = date.today()
    if dt.date() == hoje:
        return f"Hoje, {dt:%H:%M}"
    if dt.date() == hoje - timedelta(days=1):
        return f"Ontem, {dt:%H:%M}"
    return f"{dt:%d/%m/%Y}, {dt:%H:%M}"


def saudacao() -> str:
    hora = datetime.now().hour
    if hora < 5:
        return "Boa noite"
    return "Bom dia" if hora < 12 else "Boa tarde" if hora < 18 else "Boa noite"


def linha_info(master, rotulo_texto, valor, destaque=False, separador=True):
    """Linha "rótulo ........ valor" usada em resumos."""
    bg = master.cget("bg")
    if separador:
        tk.Frame(master, bg=CORES["borda"], height=1).pack(fill="x")
    linha = tk.Frame(master, bg=bg)
    linha.pack(fill="x", pady=S(11))
    rotulo(linha, rotulo_texto, 10, cor=CORES["texto_suave"]).pack(side="left")
    lbl = rotulo(linha, valor, 13 if destaque else 10, "semi")
    lbl.pack(side="right")
    return lbl


def caixa_dica(master, nome_icone, texto):
    """Caixinha cinza com ícone e um texto de ajuda."""
    caixa = Cartao(master, padding=14, raio=12, cor=CORES["superficie_alt"], sombra=False)
    Selo(caixa.corpo, nome_icone, CORES["info_suave"], CORES["info"], tamanho=30,
         tam_icone=10).pack(side="left", anchor="n")
    lbl = rotulo(caixa.corpo, texto, 9, cor=CORES["texto_suave"], justify="left",
                 anchor="w")
    lbl.pack(side="left", fill="x", expand=True, padx=(S(12), 0))
    quebrar_texto(lbl)
    return caixa


def estado_vazio(master, titulo, texto):
    bloco = tk.Frame(master, bg=master.cget("bg"))
    bloco.place(relx=0.5, rely=0.5, anchor="center")
    Selo(bloco, "extrato", CORES["superficie_alt"], CORES["texto_fraco"], tamanho=56,
         tam_icone=18).pack()
    rotulo(bloco, titulo, 12, "semi").pack(pady=(S(12), S(2)))
    rotulo(bloco, texto, 10, cor=CORES["texto_suave"]).pack()


def mostrar_sucesso(container, titulo, valor, detalhe, acoes):
    """Troca o conteúdo de um cartão por uma tela de sucesso animada."""
    limpar(container)
    CirculoSucesso(container).pack(pady=(S(6), S(14)))
    rotulo(container, titulo, 16, "bold").pack()
    if valor:
        rotulo(container, valor, 26, "bold", cor=CORES["texto"]).pack(pady=(S(4), 0))
    rotulo(container, detalhe, 10, cor=CORES["texto_suave"]).pack(pady=(S(4), S(22)))
    for texto, comando, estilo in acoes:
        Botao(container, texto, comando, estilo=estilo).pack(fill="x", pady=(0, S(8)))


# ======================================================== telas de entrada
class PainelMarca(tk.Canvas):
    """Painel em gradiente com a marca, usado no login e no cadastro."""

    def __init__(self, master, titulo, texto, itens):
        super().__init__(master, highlightthickness=0, bd=0, bg=CORES["grad_fim"])
        self.titulo, self.texto, self.itens = titulo, texto, itens
        self.bind("<Configure>", lambda e: self._desenhar())

    def _desenhar(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1:
            return
        gradiente(self, w, h, CORES["grad_inicio"], CORES["grad_fim"], vertical=True)
        for cx, cy, r in ((w * 1.0, h * 0.05, w * 0.55), (w * 1.0, h * 0.05, w * 0.38),
                          (0, h * 1.02, w * 0.42)):
            cor = misturar(CORES["grad_inicio"], "#FFFFFF", .16)
            self.create_oval(cx - r, cy - r, cx + r, cy + r, outline=cor, width=S(1.5))

        p = S(48)
        d = S(48)
        desenhar_marca(self, p, p + d / 2, d, "#FFFFFF", CORES["primaria"], "#FFFFFF",
                       "#FFD0D7", externo=misturar(CORES["grad_inicio"], CORES["grad_fim"],
                                                   (p + d / 2) / h))

        largura = w - 2 * p
        y = h * 0.34
        item = self.create_text(p, y, anchor="nw", text=self.titulo, width=largura,
                                font=fonte(28, "bold"), fill="#FFFFFF")
        y = self.bbox(item)[3] + S(14)
        item = self.create_text(p, y, anchor="nw", text=self.texto, width=largura,
                                font=fonte(11), fill="#FFD9DF")
        y = self.bbox(item)[3] + S(30)
        ic, fi = icone("check", 9)
        for texto in self.itens:
            r = S(12)
            cor = misturar(CORES["grad_inicio"], "#FFFFFF", .22)
            self.create_oval(p, y, p + 2 * r, y + 2 * r, fill=cor, outline=cor)
            self.create_text(p + r, y + r, text=ic, font=fi, fill="#FFFFFF")
            self.create_text(p + 2 * r + S(12), y + r, anchor="w", text=texto,
                             font=fonte(10), fill="#FFFFFF")
            y += S(38)
        self.create_text(p, h - p + S(10), anchor="sw", font=fonte(9), fill="#FFC2CC",
                         text=f"© {date.today().year} Banco Fabrício  ·  Ambiente seguro")


class TelaEntrada(tk.Frame):
    """Base das telas de login e cadastro: marca à esquerda, formulário à direita."""

    def __init__(self, master, app, titulo, texto, itens, largura_form):
        super().__init__(master, bg=CORES["superficie"])
        self.app = app
        PainelMarca(self, titulo, texto, itens).place(relx=0, rely=0, relwidth=0.42,
                                                      relheight=1)
        direita = tk.Frame(self, bg=CORES["superficie"])
        direita.place(relx=0.42, rely=0, relwidth=0.58, relheight=1)
        self.form = tk.Frame(direita, bg=CORES["superficie"])
        # um pouco acima do centro, para deixar espaço ao brasão no rodapé
        self.form.place(relx=0.5, rely=0.5, y=-S(40), anchor="center",
                        width=S(largura_form))
        self.selo = SeloInstitucional(direita)
        self.selo.place(relx=0.5, rely=1.0, y=-S(24), anchor="s")
        direita.bind("<Configure>", lambda e: self.after_idle(self._ajustar_selo), add="+")
        self.form.bind("<Configure>", lambda e: self.after_idle(self._ajustar_selo), add="+")
        depois(self, 700, self._ajustar_selo)  # confere de novo após a animação de entrada

    def _ajustar_selo(self):
        """Esconde o brasão se a janela for baixa demais e ele cobrir o formulário."""
        try:
            direita = self.form.master
            fim_form = self.form.winfo_y() + self.form.winfo_height()
            topo_selo = direita.winfo_height() - S(24) - self.selo.winfo_reqheight()
        except tk.TclError:
            return
        if direita.winfo_height() <= 1 or self.form.winfo_height() <= 1:
            return  # tela ainda sendo montada
        if fim_form + S(12) > topo_selo:
            self.selo.place_forget()
        elif not self.selo.winfo_ismapped():
            self.selo.place(relx=0.5, rely=1.0, y=-S(24), anchor="s")


class TelaLogin(TelaEntrada):
    def __init__(self, master, app, cpf=""):
        super().__init__(
            master, app, "Seu banco,\na qualquer hora.",
            "Consulte seu saldo, faça depósitos, saques e transferências "
            "em poucos cliques.",
            ["Transferências instantâneas entre contas",
             "Extrato completo e sempre atualizado",
             "Senha protegida com criptografia"], 380)
        f = self.form
        rotulo(f, "Bem-vindo de volta", 22, "bold").pack(anchor="w")
        rotulo(f, "Acesse sua conta com seu CPF e senha.", 11,
               cor=CORES["texto_suave"]).pack(anchor="w", pady=(S(4), S(26)))

        self.cpf = Campo(f, "CPF")
        self.cpf.pack(fill="x")
        aplicar_mascara(self.cpf.entrada, self.cpf.var, Cliente.formatar_cpf)
        self.senha = Campo(f, "Senha", oculto=True)
        self.senha.pack(fill="x", pady=(S(4), 0))

        self.botao = Botao(f, "Entrar", self.entrar)
        self.botao.pack(fill="x", pady=(S(10), 0))
        Divisor(f, "ou").pack(fill="x", pady=S(14))
        Botao(f, "Abrir uma conta", lambda: app.mostrar(TelaCadastro),
              estilo="secundario").pack(fill="x")

        seguro = tk.Frame(f, bg=CORES["superficie"])
        seguro.pack(pady=(S(28), 0))
        ic, fi = icone("seguranca", 9)
        tk.Label(seguro, text=ic, font=fi, fg=CORES["texto_fraco"],
                 bg=CORES["superficie"]).pack(side="left", padx=(0, S(6)))
        rotulo(seguro, "Conexão protegida · seus dados ficam só neste computador", 9,
               cor=CORES["texto_fraco"]).pack(side="left")

        self.cpf.entrada.bind("<Return>", lambda e: self.senha.focar())
        self.senha.entrada.bind("<Return>", lambda e: self.entrar())
        if cpf:
            self.cpf.var.set(cpf)
            depois(self, 450, self.senha.focar)
        else:
            depois(self, 450, self.cpf.focar)

    def entrar(self):
        ok = True
        if len(re.sub(r"\D", "", self.cpf.valor)) != 11:
            self.cpf.erro("Informe seu CPF completo.")
            ok = False
        if not self.senha.valor:
            self.senha.erro("Informe sua senha.")
            ok = False
        if not ok:
            tremer(self.form)
            return
        self.botao.definir_texto("Entrando…")
        self.botao.habilitar(False)
        depois(self, 40, self._autenticar)

    def _autenticar(self):
        try:
            cliente, conta = self.app.banco.autenticar(self.cpf.valor, self.senha.valor)
        except ErroOperacao as e:
            self.botao.definir_texto("Entrar")
            self.botao.habilitar(True)
            self.senha.var.set("")
            self.senha.erro(str(e))
            self.senha.focar()
            tremer(self.form)
            return
        self.app.entrar(cliente, conta.numero)


class TelaCadastro(TelaEntrada):
    def __init__(self, master, app):
        super().__init__(
            master, app, "Abra sua conta\nem minutos.",
            "Sem filas e sem papelada. Preencha seus dados e comece a usar agora mesmo.",
            ["Conta gratuita, sem tarifa de manutenção",
             "Número da conta gerado na hora",
             "Seus dados protegidos"], 460)
        f = self.form
        Botao(f, "Voltar", self._voltar, estilo="fantasma", icone_nome="voltar",
              altura=34, tamanho=10).pack(anchor="w", pady=(0, S(14)))
        rotulo(f, "Criar sua conta", 22, "bold").pack(anchor="w")
        rotulo(f, "Leva menos de um minuto.", 11,
               cor=CORES["texto_suave"]).pack(anchor="w", pady=(S(4), S(22)))

        grade = tk.Frame(f, bg=CORES["superficie"])
        grade.pack(fill="x")
        grade.columnconfigure((0, 1), weight=1, uniform="c")
        self.cpf = Campo(grade, "CPF")
        self.cpf.grid(row=0, column=0, sticky="ew", padx=(0, S(8)))
        self.tel = Campo(grade, "Celular", ajuda="opcional")
        self.tel.grid(row=0, column=1, sticky="ew", padx=(S(8), 0))
        self.nome = Campo(grade, "Nome completo")
        self.nome.grid(row=1, column=0, columnspan=2, sticky="ew", pady=S(2))
        self.senha = Campo(grade, "Senha", oculto=True, ajuda="mín. 4")
        self.senha.grid(row=2, column=0, sticky="ew", padx=(0, S(8)))
        self.conf = Campo(grade, "Confirmar senha", oculto=True)
        self.conf.grid(row=2, column=1, sticky="ew", padx=(S(8), 0))
        aplicar_mascara(self.cpf.entrada, self.cpf.var, Cliente.formatar_cpf)
        aplicar_mascara(self.tel.entrada, self.tel.var, Cliente.formatar_telefone)

        self.botao = Botao(f, "Criar minha conta", self.criar)
        self.botao.pack(fill="x", pady=(S(10), 0))

        rodape = tk.Frame(f, bg=CORES["superficie"])
        rodape.pack(pady=(S(18), 0))
        rotulo(rodape, "Já tem uma conta?", 10, cor=CORES["texto_suave"]).pack(side="left")
        link = rotulo(rodape, "Entrar", 10, "semi", cor=CORES["primaria"], cursor="hand2")
        link.pack(side="left", padx=(S(4), 0))
        link.bind("<Button-1>", lambda e: self._voltar())

        ordem = [self.cpf, self.tel, self.nome, self.senha, self.conf]
        for atual, prox in zip(ordem, ordem[1:]):
            atual.entrada.bind("<Return>", lambda e, p=prox: p.focar())
        self.conf.entrada.bind("<Return>", lambda e: self.criar())
        depois(self, 450, self.cpf.focar)

    def _voltar(self, cpf=""):
        self.app.mostrar(TelaLogin, direcao=-1, cpf=cpf)

    def criar(self):
        ok = True
        cpf = self.cpf.valor
        if len(re.sub(r"\D", "", cpf)) != 11:
            self.cpf.erro("Informe o CPF completo.")
            ok = False
        elif not Cliente.cpf_valido(cpf):
            self.cpf.erro("CPF inválido. Confira os números.")
            ok = False
        if len(re.sub(r"\D", "", self.tel.valor)) not in (0, 10, 11):
            self.tel.erro("Informe DDD + número.")
            ok = False
        if not self.nome.valor.strip():
            self.nome.erro("Informe seu nome.")
            ok = False
        if len(self.senha.valor) < 4:
            self.senha.erro("Use ao menos 4 caracteres.")
            ok = False
        elif self.senha.valor != self.conf.valor:
            self.conf.erro("As senhas não conferem.")
            ok = False
        if not ok:
            tremer(self.form)
            return
        try:
            conta = self.app.banco.cadastrar_cliente(cpf, self.nome.valor,
                                                     self.senha.valor, self.tel.valor)
        except ErroOperacao as e:
            msg = str(e)
            if "CPF" in msg:
                self.cpf.erro(msg)
            else:
                self.app.toast.mostrar(msg, "erro")
            tremer(self.form)
            return
        self._sucesso(conta, Cliente.formatar_cpf(cpf), self.nome.valor.split()[0])

    def _sucesso(self, conta, cpf, primeiro_nome):
        f = self.form
        limpar(f)
        CirculoSucesso(f).pack(pady=(0, S(18)))
        rotulo(f, "Conta criada com sucesso!", 20, "bold").pack()
        msg = rotulo(f, f"Bem-vindo(a) ao Banco Fabrício, {primeiro_nome}. "
                        "Anote os dados da sua conta:", 11, cor=CORES["texto_suave"],
                     justify="center", wraplength=S(400))
        msg.pack(pady=(S(6), 0))
        info = Cartao(f, padding=20, cor=CORES["superficie_alt"], sombra=False)
        info.pack(fill="x", pady=S(24))
        info.corpo.columnconfigure((0, 1), weight=1, uniform="i")
        for col, (titulo, valor, cor) in enumerate(
                (("AGÊNCIA", Conta.AGENCIA, CORES["texto"]),
                 ("CONTA", str(conta.numero), CORES["primaria"]))):
            rotulo(info.corpo, titulo, 9, "semi", cor=CORES["texto_fraco"]).grid(
                row=0, column=col)
            rotulo(info.corpo, valor, 24, "bold", cor=cor).grid(row=1, column=col)
        Botao(f, "Acessar minha conta", lambda: self._voltar(cpf)).pack(fill="x")


# ======================================================== área logada
class BarraLateral(tk.Frame):
    ITENS = [("inicio", "Início", "inicio"), ("depositar", "Depositar", "depositar"),
             ("sacar", "Sacar", "sacar"), ("transferir", "Transferir", "transferir"),
             ("extrato", "Extrato", "extrato"),
             ("perfil", "Perfil e segurança", "seguranca")]

    def __init__(self, master, tela):
        super().__init__(master, bg=CORES["lateral"], width=S(248))
        self.pack_propagate(False)
        app = tela.app

        d = S(40)
        marca = tk.Canvas(self, height=d + 4, width=S(200), bg=CORES["lateral"],
                          highlightthickness=0, bd=0)
        marca.pack(fill="x", padx=S(24), pady=(S(28), S(30)))
        desenhar_marca(marca, 0, (d + 4) / 2, d, CORES["primaria"], "#FFFFFF", "#FFFFFF",
                       CORES["lateral_texto"])

        rotulo(self, "MENU", 8, "semi", cor=CORES["lateral_fraco"]).pack(
            anchor="w", padx=S(28), pady=(0, S(8)))
        self.itens = {}
        for chave, texto, ic in self.ITENS:
            item = ItemMenu(self, texto, ic, lambda c=chave: tela.navegar(c))
            item.pack(fill="x", pady=S(1))
            self.itens[chave] = item

        ItemMenu(self, "Sair", "sair", tela.sair).pack(side="bottom", fill="x",
                                                       pady=(0, S(18)))
        usuario = tk.Frame(self, bg=CORES["lateral"])
        usuario.pack(side="bottom", fill="x", padx=S(22), pady=(0, S(12)))
        Avatar(usuario, app.cliente.nome, 38).pack(side="left")
        dados = tk.Frame(usuario, bg=CORES["lateral"])
        dados.pack(side="left", padx=(S(12), 0))
        f_nome = fonte(10, "semi")
        rotulo(dados, encurtar(nome_curto(app.cliente.nome), f_nome, S(150)), 10, "semi",
               cor="#FFFFFF").pack(anchor="w")
        rotulo(dados, f"Ag. {Conta.AGENCIA} · Conta {app.conta_num}", 8,
               cor=CORES["lateral_texto"]).pack(anchor="w")
        tk.Frame(self, bg="#23252F", height=1).pack(side="bottom", fill="x", padx=S(20),
                                                    pady=(0, S(16)))

    def marcar(self, chave):
        for k, item in self.itens.items():
            item.marcar(k == chave)


class TelaPrincipal(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=CORES["fundo"])
        self.app = app
        self.lateral = BarraLateral(self, self)
        self.lateral.pack(side="left", fill="y")
        self.area = tk.Frame(self, bg=CORES["fundo"])
        self.area.pack(side="left", fill="both", expand=True)
        self._pagina = None
        self._chave = None
        self.navegar("inicio", animado=False)

    def navegar(self, chave, animado=True, forcar=False):
        if chave == self._chave and not forcar:
            return
        paginas = {
            "inicio": lambda m: PaginaInicio(m, self),
            "depositar": lambda m: PaginaOperacao(m, self, "depositar"),
            "sacar": lambda m: PaginaOperacao(m, self, "sacar"),
            "transferir": lambda m: PaginaTransferencia(m, self),
            "extrato": lambda m: PaginaExtrato(m, self),
            "perfil": lambda m: PaginaPerfil(m, self),
        }
        nova = paginas[chave](self.area)
        antiga, self._pagina, self._chave = self._pagina, nova, chave
        self.lateral.marcar(chave)
        if antiga is not None:
            antiga.destroy()
        if not animado:
            nova.place(x=0, y=0, relwidth=1, relheight=1)
            return
        d = S(26)
        nova.place(x=0, y=d, relwidth=1, relheight=1)
        animar(self, "pagina", 340, lambda t: nova.place_configure(y=int(d * (1 - t))),
               lambda: nova.place_configure(y=0), curva=suave_forte)

    def sair(self):
        self.app.sair()


class Pagina(tk.Frame):
    """Base das páginas da área logada: título, subtítulo e área de conteúdo."""

    def __init__(self, master, tela, titulo, subtitulo):
        super().__init__(master, bg=CORES["fundo"])
        self.tela = tela
        self.app = tela.app
        topo = tk.Frame(self, bg=CORES["fundo"])
        topo.pack(fill="x", padx=S(36), pady=(S(30), S(22)))
        esquerda = tk.Frame(topo, bg=CORES["fundo"])
        esquerda.pack(side="left", fill="x", expand=True)
        rotulo(esquerda, titulo, 20, "bold", anchor="w").pack(fill="x")
        rotulo(esquerda, subtitulo, 10, cor=CORES["texto_suave"], anchor="w").pack(
            fill="x", pady=(S(2), 0))
        self.topo_direita = tk.Frame(topo, bg=CORES["fundo"])
        self.topo_direita.pack(side="right")
        self.conteudo = tk.Frame(self, bg=CORES["fundo"])
        self.conteudo.pack(fill="both", expand=True, padx=S(36), pady=(0, S(30)))

    @property
    def saldo(self) -> Decimal:
        return self.app.banco.saldo(self.app.conta_num)

    def duas_colunas(self):
        """Cria um cartão principal (esquerda) e um de resumo (direita)."""
        self.conteudo.columnconfigure(0, weight=3, uniform="col")
        self.conteudo.columnconfigure(1, weight=2, uniform="col")
        principal = Cartao(self.conteudo, padding=28)
        principal.grid(row=0, column=0, sticky="new", padx=(0, S(10)))
        lateral = Cartao(self.conteudo, padding=24)
        lateral.grid(row=0, column=1, sticky="new", padx=(S(10), 0))
        return principal, lateral

    def atalhos_valor(self, master, campo, valores):
        linha = tk.Frame(master, bg=master.cget("bg"))
        linha.pack(anchor="w", pady=(S(2), 0))
        for rotulo_chip, valor in valores:
            Botao(linha, rotulo_chip, lambda v=valor: self._definir_valor(campo, v),
                  estilo="chip", altura=34, tamanho=10, raio=17).pack(
                side="left", padx=(0, S(8)))

    @staticmethod
    def _definir_valor(campo, valor):
        campo.var.set(moeda(Decimal(valor)))
        campo.focar()


# ---------------------------------------------------------------- início
class CartaoSaldo(tk.Canvas):
    def __init__(self, master, app):
        super().__init__(master, height=S(210), width=S(300), bg=master.cget("bg"),
                         highlightthickness=0, bd=0)
        self.app = app
        self._saldo = app.banco.saldo(app.conta_num)
        anterior = app.ultimo_saldo_exibido
        self._exibido = anterior if anterior is not None else Decimal("0")
        self.bind("<Configure>", lambda e: self._desenhar())
        for tag, acao in (("olho", self._alternar), ("copiar", self._copiar)):
            self.tag_bind(tag, "<Button-1>", lambda e, a=acao: a())
            self.tag_bind(tag, "<Enter>", lambda e: self.configure(cursor="hand2"))
            self.tag_bind(tag, "<Leave>", lambda e: self.configure(cursor=""))
        depois(self, 150, self._contar)

    def _contar(self):
        de, para = self._exibido, self._saldo
        self.app.ultimo_saldo_exibido = para
        if de == para:
            return

        def passo(t):
            fator = Decimal(str(round(t, 4)))
            self._exibido = (de + (para - de) * fator).quantize(Decimal("0.01"))
            self._atualizar_valor()
        animar(self, "contagem", 1000, passo, curva=suave_forte)

    def _atualizar_valor(self):
        texto = "R$ ••••••" if self.app.saldo_oculto else moeda(self._exibido)
        self.itemconfigure("valor", text=texto)

    def _desenhar(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1:
            return
        gradiente(self, w, h, CORES["grad_inicio"], CORES["grad_fim"])
        cor_deco = misturar(CORES["grad_inicio"], "#FFFFFF", .14)
        for cx, cy, r in ((w * 0.95, -h * 0.15, h * 0.85), (w * 0.95, -h * 0.15, h * 0.6),
                          (w * 0.80, h * 1.25, h * 0.6)):
            self.create_oval(cx - r, cy - r, cx + r, cy + r, outline=cor_deco, width=S(1.5))
        mascarar_cantos(self, w, h, S(18), self.cget("bg"))

        p = S(26)
        f_rot = fonte(10)
        y_rot = p + S(10)
        self.create_text(p, y_rot, anchor="w", text="Saldo disponível", fill="#FFD6DC",
                         font=f_rot)
        ic, fi = icone("olho_fechado" if self.app.saldo_oculto else "olho", 11)
        self.create_text(p + medir(f_rot, "Saldo disponível") + S(12), y_rot, anchor="w",
                         text=ic, font=fi, fill="#FFFFFF", tags="olho")
        ds = S(28)
        desenhar_simbolo(self, w - p - ds, y_rot - ds / 2, ds, "#FFFFFF", CORES["primaria"],
                         externo=misturar(CORES["grad_inicio"], CORES["grad_fim"],
                                          (w - p - ds / 2) / w))
        self.create_text(w - p - ds - S(10), y_rot, anchor="e", text="Fabrício",
                         fill="#FFFFFF", font=fonte(11, "bold"))
        self.create_text(p, h * 0.45, anchor="w", text="", fill="#FFFFFF",
                         font=fonte(30, "bold"), tags="valor")

        yb = h - p
        for x, titulo, valor in ((p, "AGÊNCIA", Conta.AGENCIA),
                                 (p + S(96), "CONTA", str(self.app.conta_num))):
            self.create_text(x, yb - S(22), anchor="sw", text=titulo, fill="#FFC4CD",
                             font=fonte(8, "semi"))
            self.create_text(x, yb, anchor="sw", text=valor, fill="#FFFFFF",
                             font=fonte(13, "semi"))

        f_copiar = fonte(9, "semi")
        ic, fi = icone("copiar", 9)
        texto = "Copiar nº da conta"
        larg = medir(f_copiar, texto) + medir(fi, ic) + S(34)
        alt = S(32)
        x2, y2 = w - p, yb
        cor = misturar(CORES["grad_fim"], "#FFFFFF", .18)
        retangulo_arredondado(self, x2 - larg, y2 - alt, x2, y2, alt / 2, fill=cor,
                              outline=cor, tags="copiar")
        self.create_text(x2 - larg + S(14), y2 - alt / 2, anchor="w", text=ic, font=fi,
                         fill="#FFFFFF", tags="copiar")
        self.create_text(x2 - S(14), y2 - alt / 2, anchor="e", text=texto, font=f_copiar,
                         fill="#FFFFFF", tags="copiar")
        self._atualizar_valor()

    def _alternar(self):
        self.app.saldo_oculto = not self.app.saldo_oculto
        self._desenhar()

    def _copiar(self):
        self.clipboard_clear()
        self.clipboard_append(str(self.app.conta_num))
        self.app.toast.mostrar("Número da conta copiado.", "info")


class AcaoRapida(tk.Canvas):
    """Bloco clicável de atalho (Depositar, Sacar...) que "sobe" no hover."""

    def __init__(self, master, texto, nome_icone, comando):
        self._fundo = master.cget("bg")
        super().__init__(master, height=S(100), width=S(120), bg=self._fundo,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.texto, self.nome_icone = texto, nome_icone
        self._p = 0.0
        self.bind("<Configure>", lambda e: self._desenhar())
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))
        self.bind("<Button-1>", lambda e: comando())

    def _hover(self, dentro):
        inicio, alvo = self._p, (1.0 if dentro else 0.0)

        def passo(t):
            self._p = inicio + (alvo - inicio) * t
            self._desenhar()
        animar(self, "hover", 180, passo)

    def _desenhar(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1:
            return
        self.delete("all")
        p = self._p
        sobe = S(3) * p
        sombra = misturar(self._fundo, "#1B2030", .07 + .05 * p)
        retangulo_arredondado(self, 1, S(4), w - 1, h - 1, S(14), fill=sombra, outline="")
        retangulo_arredondado(self, 1, 1 + S(3) - sobe, w - 1, h - S(4) - sobe, S(14),
                              fill=CORES["superficie"],
                              outline=misturar(CORES["borda"], "#F2A7B3", p))
        d, x0, y0 = S(38), S(18), S(18) - sobe
        retangulo_arredondado(self, x0, y0, x0 + d, y0 + d, S(10),
                              fill=misturar(CORES["primaria_suave"], CORES["primaria"], p),
                              outline="")
        ic, fi = icone(self.nome_icone, 12)
        self.create_text(x0 + d / 2, y0 + d / 2, text=ic, font=fi,
                         fill=misturar(CORES["primaria"], "#FFFFFF", p))
        seta, fs = icone("seta", 9)
        self.create_text(w - S(20), y0 + d / 2, text=seta, font=fs,
                         fill=misturar(CORES["texto_fraco"], CORES["primaria"], p))
        self.create_text(x0, h - S(22) - sobe, anchor="w", text=self.texto,
                         font=fonte(11, "semi"), fill=CORES["texto"])


def linha_transacao(master, t):
    nome, nome_icone, entrada = info_tipo(t)
    bg = master.cget("bg")
    linha = tk.Frame(master, bg=bg)
    if entrada:
        Selo(linha, nome_icone, CORES["sucesso_suave"], CORES["sucesso"], tamanho=38,
             tam_icone=11).pack(side="left", pady=S(9))
    else:
        Selo(linha, nome_icone, CORES["primaria_suave"], CORES["primaria"], tamanho=38,
             tam_icone=11).pack(side="left", pady=S(9))
    meio = tk.Frame(linha, bg=bg)
    meio.pack(side="left", fill="x", expand=True, padx=(S(14), 0))
    rotulo(meio, nome, 10, "semi", anchor="w").pack(fill="x")
    detalhe = data_relativa(t.data_hora)
    if t.descricao:
        detalhe += "  ·  " + t.descricao.capitalize()
    rotulo(meio, detalhe, 9, cor=CORES["texto_fraco"], anchor="w").pack(fill="x")
    direita = tk.Frame(linha, bg=bg)
    direita.pack(side="right")
    sinal = "+ " if entrada else "− "
    rotulo(direita, sinal + moeda(t.valor), 10, "semi",
           cor=CORES["sucesso"] if entrada else CORES["texto"], anchor="e").pack(fill="x")
    rotulo(direita, "Saldo " + moeda(t.saldo_apos), 9, cor=CORES["texto_fraco"],
           anchor="e").pack(fill="x")
    return linha


class PaginaInicio(Pagina):
    def __init__(self, master, tela):
        app = tela.app
        super().__init__(master, tela, f"{saudacao()}, {app.cliente.nome.split()[0]}",
                         "Aqui está o resumo da sua conta.")
        rotulo(self.topo_direita, data_extenso(datetime.now()), 10,
               cor=CORES["texto_suave"]).pack()

        linha = tk.Frame(self.conteudo, bg=CORES["fundo"])
        linha.pack(fill="x")
        linha.columnconfigure(0, weight=3, uniform="l")
        linha.columnconfigure(1, weight=2, uniform="l")
        CartaoSaldo(linha, app).grid(row=0, column=0, sticky="nsew", padx=(0, S(10)))
        acoes = tk.Frame(linha, bg=CORES["fundo"])
        acoes.grid(row=0, column=1, sticky="nsew", padx=(S(10), 0))
        acoes.columnconfigure((0, 1), weight=1, uniform="a")
        atalhos = [("depositar", "Depositar", "depositar"), ("sacar", "Sacar", "sacar"),
                   ("transferir", "Transferir", "transferir"),
                   ("extrato", "Extrato", "extrato")]
        for i, (chave, texto, ic) in enumerate(atalhos):
            AcaoRapida(acoes, texto, ic, lambda c=chave: tela.navegar(c)).grid(
                row=i // 2, column=i % 2, sticky="nsew",
                padx=(0, S(6)) if i % 2 == 0 else (S(6), 0),
                pady=(0, S(10)) if i < 2 else 0)

        cartao = Cartao(self.conteudo, padding=22, expandir=True)
        cartao.pack(fill="both", expand=True, pady=(S(20), 0))
        cab = tk.Frame(cartao.corpo, bg=CORES["superficie"])
        cab.pack(fill="x")
        rotulo(cab, "Últimas movimentações", 13, "semi").pack(side="left")
        Botao(cab, "Ver extrato completo", lambda: tela.navegar("extrato"),
              estilo="fantasma", altura=32, tamanho=10).pack(side="right")
        lista = tk.Frame(cartao.corpo, bg=CORES["superficie"])
        lista.pack(fill="both", expand=True, pady=(S(8), 0))
        transacoes = list(reversed(app.banco.extrato(app.conta_num, 6)))
        if not transacoes:
            estado_vazio(lista, "Nenhuma movimentação ainda",
                         "Faça seu primeiro depósito para começar.")
        for i, t in enumerate(transacoes):
            if i:
                tk.Frame(lista, bg=CORES["borda"], height=1).pack(fill="x")
            linha_transacao(lista, t).pack(fill="x")


# ---------------------------------------------------------------- depósito / saque
class PaginaOperacao(Pagina):
    def __init__(self, master, tela, tipo):
        self.tipo = tipo
        self.deposito = tipo == "depositar"
        if self.deposito:
            super().__init__(master, tela, "Depositar", "Adicione dinheiro à sua conta.")
        else:
            super().__init__(master, tela, "Sacar", "Retire dinheiro da sua conta.")
        self.cartao, self.resumo = self.duas_colunas()
        self._formulario()
        self._montar_resumo()

    def _formulario(self):
        c = self.cartao.corpo
        verbo = "depositar" if self.deposito else "sacar"
        rotulo(c, f"Quanto você quer {verbo}?", 15, "semi").pack(anchor="w")
        rotulo(c, "Digite o valor ou escolha um atalho abaixo.", 10,
               cor=CORES["texto_suave"]).pack(anchor="w", pady=(S(2), S(20)))
        self.campo = Campo(c, "Valor", tamanho=18, altura=60, ao_mudar=self._previa)
        self.campo.pack(fill="x")
        mascara_moeda(self.campo)
        valores = [("R$ 20", 20), ("R$ 50", 50), ("R$ 100", 100), ("R$ 200", 200),
                   ("R$ 500", 500)]
        if not self.deposito and self.saldo > 0:
            valores = [v for v in valores if v[1] != 200] + [("Tudo", self.saldo)]
        self.atalhos_valor(c, self.campo, valores)
        texto = "Confirmar depósito" if self.deposito else "Confirmar saque"
        Botao(c, texto, self._confirmar, icone_nome=self.tipo).pack(fill="x", pady=(S(24), 0))
        self.campo.entrada.bind("<Return>", lambda e: self._confirmar())
        depois(self, 380, self.campo.focar)

    def _montar_resumo(self):
        c = self.resumo.corpo
        limpar(c)
        rotulo(c, "Resumo", 13, "semi").pack(anchor="w", pady=(0, S(8)))
        linha_info(c, "Saldo atual", moeda(self.saldo), separador=False)
        nome = "Valor do depósito" if self.deposito else "Valor do saque"
        self.l_valor = linha_info(c, nome, moeda(0))
        self.l_depois = linha_info(c, "Saldo após a operação", moeda(self.saldo),
                                   destaque=True)
        self.l_aviso = rotulo(c, "", 9, cor=CORES["erro"], anchor="e")
        self.l_aviso.pack(fill="x")
        if self.deposito:
            dica = "O valor fica disponível na sua conta imediatamente."
        else:
            dica = "Retire as notas no compartimento indicado. Limite de R$ 1.000.000,00 por operação."
        caixa_dica(c, "info", dica).pack(fill="x", pady=(S(14), 0))

    def _previa(self):
        v = valor_digitado(self.campo.valor) or Decimal("0")
        saldo = self.saldo
        apos = saldo + v if self.deposito else saldo - v
        self.l_valor.configure(text=("+ " if self.deposito else "− ") + moeda(v)
                               if v else moeda(0))
        self.l_depois.configure(text=moeda(apos),
                                fg=CORES["erro"] if apos < 0 else CORES["texto"])
        self.l_aviso.configure(text="Saldo insuficiente para este saque." if apos < 0 else "")

    def _confirmar(self):
        v = valor_digitado(self.campo.valor)
        if v is None:
            self.campo.erro("Informe um valor maior que zero.")
            return
        if not self.deposito and v > self.saldo:
            self.campo.erro("Saldo insuficiente.")
            return
        acao = self.app.banco.depositar if self.deposito else self.app.banco.sacar
        try:
            acao(self.app.conta_num, self.campo.valor)
        except ErroOperacao as e:
            self.campo.erro(str(e))
            return
        self.l_aviso.configure(text="")
        titulo = "Depósito realizado!" if self.deposito else "Saque realizado!"
        outro = "Fazer outro depósito" if self.deposito else "Fazer outro saque"
        mostrar_sucesso(self.cartao.corpo, titulo, moeda(v),
                        f"Novo saldo: {moeda(self.saldo)}",
                        [(outro, lambda: self.tela.navegar(self.tipo, forcar=True),
                          "primario"),
                         ("Voltar ao início", lambda: self.tela.navegar("inicio"),
                          "neutro")])


# ---------------------------------------------------------------- transferência
class PaginaTransferencia(Pagina):
    def __init__(self, master, tela):
        super().__init__(master, tela, "Transferir",
                         "Envie dinheiro para outra conta do Banco Fabrício.")
        self.dados = {"destino": "", "valor": ""}
        self.cartao, self.resumo = self.duas_colunas()
        self._formulario()
        self._montar_resumo()

    # passo 1: preencher
    def _formulario(self):
        c = self.cartao.corpo
        limpar(c)
        rotulo(c, "Para quem você quer transferir?", 15, "semi").pack(anchor="w")
        rotulo(c, "Informe a conta de destino e o valor.", 10,
               cor=CORES["texto_suave"]).pack(anchor="w", pady=(S(2), S(20)))
        self.c_destino = Campo(c, "Conta de destino", ajuda=f"Agência {Conta.AGENCIA}",
                               ao_mudar=self._buscar)
        self.c_destino.pack(fill="x")
        aplicar_mascara(self.c_destino.entrada, self.c_destino.var,
                        lambda t: re.sub(r"\D", "", t)[:8])
        self.destinatario = tk.Frame(c, bg=CORES["superficie"], height=S(64))
        self.destinatario.pack(fill="x", pady=(0, S(8)))
        self.destinatario.pack_propagate(False)
        self.c_valor = Campo(c, "Valor", tamanho=18, altura=60)
        self.c_valor.pack(fill="x")
        mascara_moeda(self.c_valor)
        self.atalhos_valor(c, self.c_valor, [("R$ 20", 20), ("R$ 50", 50),
                                             ("R$ 100", 100), ("R$ 500", 500)])
        Botao(c, "Continuar", self._revisar).pack(fill="x", pady=(S(24), 0))
        self.c_destino.entrada.bind("<Return>", lambda e: self.c_valor.focar())
        self.c_valor.entrada.bind("<Return>", lambda e: self._revisar())
        self.c_destino.var.set(self.dados["destino"])
        self.c_valor.var.set(self.dados["valor"])
        self._buscar()
        depois(self, 380, self.c_destino.focar)

    def _buscar(self):
        box = self.destinatario
        limpar(box)
        txt = re.sub(r"\D", "", self.c_destino.valor)
        if not txt:
            rotulo(box, "Digite o número da conta para ver o nome do titular.", 9,
                   cor=CORES["texto_fraco"]).pack(anchor="w", pady=(S(4), 0))
            return
        numero = int(txt)
        if numero == self.app.conta_num:
            rotulo(box, "Essa é a sua própria conta.", 9, cor=CORES["erro"]).pack(
                anchor="w", pady=(S(4), 0))
            return
        nome = self.app.banco.nome_titular(numero)
        if nome is None:
            rotulo(box, "Nenhuma conta encontrada com esse número.", 9,
                   cor=CORES["texto_fraco"]).pack(anchor="w", pady=(S(4), 0))
            return
        cartao = Cartao(box, padding=10, raio=12, cor=CORES["superficie_alt"], sombra=False)
        cartao.pack(fill="x")
        Avatar(cartao.corpo, nome, 34, cor=CORES["texto"]).pack(side="left")
        textos = tk.Frame(cartao.corpo, bg=CORES["superficie_alt"])
        textos.pack(side="left", padx=(S(12), 0))
        rotulo(textos, nome_curto(nome), 10, "semi").pack(anchor="w")
        rotulo(textos, f"Ag. {Conta.AGENCIA} · Conta {numero}", 9,
               cor=CORES["texto_suave"]).pack(anchor="w")
        Selo(cartao.corpo, "check", CORES["sucesso_suave"], CORES["sucesso"], tamanho=26,
             tam_icone=9).pack(side="right")

    def _revisar(self):
        txt = re.sub(r"\D", "", self.c_destino.valor)
        v = valor_digitado(self.c_valor.valor)
        ok = True
        nome = None
        if not txt:
            self.c_destino.erro("Informe a conta de destino.")
            ok = False
        elif int(txt) == self.app.conta_num:
            self.c_destino.erro("Não é possível transferir para a mesma conta.")
            ok = False
        else:
            nome = self.app.banco.nome_titular(int(txt))
            if nome is None:
                self.c_destino.erro("Conta não encontrada.")
                ok = False
        if v is None:
            self.c_valor.erro("Informe um valor maior que zero.")
            ok = False
        elif v > self.saldo:
            self.c_valor.erro("Saldo insuficiente.")
            ok = False
        if not ok:
            return
        self.dados = {"destino": txt, "valor": self.c_valor.valor, "nome": nome, "v": v}
        self._revisao()

    # passo 2: revisar
    def _revisao(self):
        c = self.cartao.corpo
        limpar(c)
        d = self.dados
        rotulo(c, "Revise a transferência", 15, "semi").pack(anchor="w")
        rotulo(c, "Confira os dados antes de confirmar.", 10,
               cor=CORES["texto_suave"]).pack(anchor="w", pady=(S(2), S(18)))
        rotulo(c, "Você vai transferir", 10, cor=CORES["texto_suave"]).pack(anchor="w")
        rotulo(c, moeda(d["v"]), 28, "bold").pack(anchor="w", pady=(0, S(14)))
        linha_info(c, "Para", d["nome"])
        linha_info(c, "Agência / Conta", f"{Conta.AGENCIA} / {d['destino']}")
        linha_info(c, "Seu saldo após", moeda(self.saldo - d["v"]))
        confirmar = Botao(c, "Confirmar transferência", self._confirmar,
                          icone_nome="check")
        confirmar.pack(fill="x", pady=(S(18), S(8)))
        Botao(c, "Voltar e editar", self._formulario, estilo="neutro").pack(fill="x")
        depois(self, 50, confirmar.focus_set)

    # passo 3: concluir
    def _confirmar(self):
        d = self.dados
        try:
            self.app.banco.transferir(self.app.conta_num, d["destino"], d["valor"])
        except ErroOperacao as e:
            self._formulario()
            self.c_valor.erro(str(e))
            return
        self._montar_resumo()
        mostrar_sucesso(self.cartao.corpo, "Transferência enviada!", moeda(d["v"]),
                        f"Para {nome_curto(d['nome'])} · Conta {d['destino']}",
                        [("Nova transferência",
                          lambda: self.tela.navegar("transferir", forcar=True), "primario"),
                         ("Voltar ao início", lambda: self.tela.navegar("inicio"),
                          "neutro")])

    def _montar_resumo(self):
        c = self.resumo.corpo
        limpar(c)
        rotulo(c, "Saldo disponível", 10, cor=CORES["texto_suave"]).pack(anchor="w")
        rotulo(c, moeda(self.saldo), 22, "bold").pack(anchor="w", pady=(S(2), S(18)))
        for nome_icone, titulo, texto in (
                ("relogio", "Na hora", "Transferências entre contas do Banco Fabrício "
                                       "caem imediatamente."),
                ("cartao", "Sem tarifas", "Você não paga nada para transferir."),
                ("escudo", "Mais segurança", "Confira o nome do titular antes de "
                                             "confirmar.")):
            tk.Frame(c, bg=CORES["borda"], height=1).pack(fill="x")
            linha = tk.Frame(c, bg=CORES["superficie"])
            linha.pack(fill="x", pady=S(12))
            Selo(linha, nome_icone, CORES["primaria_suave"], CORES["primaria"],
                 tamanho=34, raio=10, tam_icone=11).pack(side="left", anchor="n")
            textos = tk.Frame(linha, bg=CORES["superficie"])
            textos.pack(side="left", fill="x", expand=True, padx=(S(12), 0))
            rotulo(textos, titulo, 10, "semi", anchor="w").pack(fill="x")
            lbl = rotulo(textos, texto, 9, cor=CORES["texto_suave"], anchor="w",
                         justify="left")
            lbl.pack(fill="x")
            quebrar_texto(lbl)


# ---------------------------------------------------------------- extrato
class PaginaExtrato(Pagina):
    FILTROS = (None, True, False)  # todas, entradas, saídas

    def __init__(self, master, tela):
        super().__init__(master, tela, "Extrato", "Todas as movimentações da sua conta.")
        self.transacoes = list(reversed(self.app.banco.extrato(self.app.conta_num)))
        self.filtro = None
        Segmentado(self.topo_direita, ["Todas", "Entradas", "Saídas"],
                   self._filtrar).pack()

        entradas = sum((t.valor for t in self.transacoes if info_tipo(t)[2]), Decimal("0"))
        saidas = sum((t.valor for t in self.transacoes if not info_tipo(t)[2]), Decimal("0"))
        stats = tk.Frame(self.conteudo, bg=CORES["fundo"])
        stats.pack(fill="x")
        stats.columnconfigure((0, 1, 2), weight=1, uniform="s")
        blocos = (("Entradas", "+ " + moeda(entradas), "depositar", CORES["sucesso_suave"],
                   CORES["sucesso"]),
                  ("Saídas", "− " + moeda(saidas), "sacar", CORES["primaria_suave"],
                   CORES["primaria"]),
                  ("Saldo atual", moeda(self.saldo), "cartao", CORES["info_suave"],
                   CORES["info"]))
        for i, (titulo, valor, ic, cor_f, cor_i) in enumerate(blocos):
            bloco = Cartao(stats, padding=18)
            bloco.grid(row=0, column=i, sticky="ew",
                       padx=(0 if i == 0 else S(8), 0 if i == 2 else S(8)))
            Selo(bloco.corpo, ic, cor_f, cor_i, tamanho=42, raio=12).pack(side="left")
            textos = tk.Frame(bloco.corpo, bg=CORES["superficie"])
            textos.pack(side="left", padx=(S(14), 0))
            rotulo(textos, titulo, 9, cor=CORES["texto_suave"]).pack(anchor="w")
            rotulo(textos, valor, 15, "semi").pack(anchor="w")

        tabela = Cartao(self.conteudo, padding=10, expandir=True)
        tabela.pack(fill="both", expand=True, pady=(S(20), 0))
        if not self.transacoes:
            estado_vazio(tabela.corpo, "Nenhuma movimentação ainda",
                         "Seus depósitos, saques e transferências aparecem aqui.")
            return
        colunas = [("data", "DATA", 150, "w"), ("tipo", "MOVIMENTAÇÃO", 190, "w"),
                   ("desc", "DESCRIÇÃO", 170, "w"), ("valor", "VALOR", 140, "e"),
                   ("saldo", "SALDO", 140, "e")]
        self.arvore = ttk.Treeview(tabela.corpo, columns=[c[0] for c in colunas],
                                   show="headings", style="Extrato.Treeview")
        for chave, titulo, largura, ancora in colunas:
            self.arvore.heading(chave, text=titulo, anchor=ancora)
            self.arvore.column(chave, width=S(largura), anchor=ancora, minwidth=S(80))
        self.arvore.tag_configure("par", background=CORES["superficie_alt"])
        barra = ttk.Scrollbar(tabela.corpo, orient="vertical", command=self.arvore.yview,
                              style="Fino.Vertical.TScrollbar")

        def rolar(inicio, fim):
            barra.set(inicio, fim)
            if float(inicio) <= 0 and float(fim) >= 1:
                barra.pack_forget()
            elif not barra.winfo_ismapped():
                barra.pack(side="right", fill="y", padx=(S(4), 0), before=self.arvore)
        self.arvore.configure(yscrollcommand=rolar)
        self.arvore.pack(side="left", fill="both", expand=True)
        self._preencher()

    def _filtrar(self, indice):
        self.filtro = self.FILTROS[indice]
        if hasattr(self, "arvore"):
            self._preencher()

    def _preencher(self):
        self.arvore.delete(*self.arvore.get_children())
        itens = [t for t in self.transacoes
                 if self.filtro is None or info_tipo(t)[2] == self.filtro]
        for i, t in enumerate(itens):
            nome, _, entrada = info_tipo(t)
            tags = ["par"] if i % 2 else []
            self.arvore.insert("", "end", tags=tags, values=(
                f"  {t.data_hora:%d/%m/%Y  %H:%M}", nome, t.descricao.capitalize() or "—",
                ("+ " if entrada else "− ") + moeda(t.valor) + "  ",
                moeda(t.saldo_apos) + "  "))


# ---------------------------------------------------------------- perfil
class PaginaPerfil(Pagina):
    def __init__(self, master, tela):
        super().__init__(master, tela, "Perfil e segurança",
                         "Seus dados e a senha de acesso.")
        self.conteudo.columnconfigure((0, 1), weight=1, uniform="p")
        cli = self.app.cliente
        conta = self.app.banco.obter_conta(self.app.conta_num)

        dados = Cartao(self.conteudo, padding=28)
        dados.grid(row=0, column=0, sticky="new", padx=(0, S(10)))
        c = dados.corpo
        topo = tk.Frame(c, bg=CORES["superficie"])
        topo.pack(fill="x", pady=(0, S(18)))
        Avatar(topo, cli.nome, 60).pack(side="left")
        textos = tk.Frame(topo, bg=CORES["superficie"])
        textos.pack(side="left", padx=(S(16), 0))
        rotulo(textos, nome_curto(cli.nome), 15, "semi").pack(anchor="w")
        rotulo(textos, "Cliente Banco Fabrício", 10, cor=CORES["texto_suave"]).pack(anchor="w")
        linha_info(c, "Nome completo", cli.nome)
        linha_info(c, "CPF", cli.cpf)
        linha_info(c, "Celular", cli.telefone or "Não informado")
        linha_info(c, "Agência / Conta", f"{Conta.AGENCIA} / {conta.numero}")
        linha_info(c, "Cliente desde", f"{conta.data_abertura:%d/%m/%Y}")

        senha = Cartao(self.conteudo, padding=28)
        senha.grid(row=0, column=1, sticky="new", padx=(S(10), 0))
        c = senha.corpo
        rotulo(c, "Alterar senha", 15, "semi").pack(anchor="w")
        rotulo(c, "Use pelo menos 4 caracteres e evite datas óbvias.", 10,
               cor=CORES["texto_suave"]).pack(anchor="w", pady=(S(2), S(18)))
        self.atual = Campo(c, "Senha atual", oculto=True)
        self.atual.pack(fill="x")
        self.nova = Campo(c, "Nova senha", oculto=True)
        self.nova.pack(fill="x", pady=(S(2), 0))
        self.conf = Campo(c, "Confirmar nova senha", oculto=True)
        self.conf.pack(fill="x", pady=(S(2), 0))
        Botao(c, "Salvar nova senha", self._salvar, icone_nome="seguranca").pack(
            fill="x", pady=(S(10), 0))
        self.atual.entrada.bind("<Return>", lambda e: self.nova.focar())
        self.nova.entrada.bind("<Return>", lambda e: self.conf.focar())
        self.conf.entrada.bind("<Return>", lambda e: self._salvar())

    def _salvar(self):
        ok = True
        if not self.atual.valor:
            self.atual.erro("Informe sua senha atual.")
            ok = False
        if len(self.nova.valor) < 4:
            self.nova.erro("A nova senha deve ter ao menos 4 caracteres.")
            ok = False
        elif self.nova.valor != self.conf.valor:
            self.conf.erro("As senhas não conferem.")
            ok = False
        if not ok:
            return
        try:
            self.app.banco.alterar_senha(self.app.cliente.cpf, self.atual.valor,
                                         self.nova.valor)
        except ErroOperacao as e:
            msg = str(e)
            (self.atual if "atual" in msg.lower() else self.nova).erro(msg)
            return
        for campo in (self.atual, self.nova, self.conf):
            campo.var.set("")
        self.focus_set()
        self.app.toast.mostrar("Senha alterada com sucesso.")


# ======================================================== janela principal
class App(tk.Tk):
    def __init__(self, banco: Banco24H):
        tema.preparar_dpi()
        super().__init__()
        tema.iniciar(self)
        self.banco = banco
        self.cliente = None
        self.conta_num = None
        self.saldo_oculto = False
        self.ultimo_saldo_exibido = None
        self.title("Banco Fabrício")
        self._icone = icone_janela(self)
        self.iconphoto(True, self._icone)
        self.configure(bg=CORES["fundo"])
        self._estilos()

        tela_l, tela_a = self.winfo_screenwidth(), self.winfo_screenheight()
        larg, alt = min(S(1140), int(tela_l * .92)), min(S(740), int(tela_a * .88))
        self.geometry(f"{larg}x{alt}+{(tela_l - larg) // 2}+{max(0, (tela_a - alt) // 3)}")
        self.minsize(min(S(1000), larg), min(S(660), alt))

        self.toast = Toast(self)
        self._tela = None
        self.mostrar(TelaLogin, direcao=0)
        self._aparecer()

    def _aparecer(self):
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            return
        animar(self, "alpha", 320, lambda t: self.attributes("-alpha", t))

    def _estilos(self):
        st = ttk.Style(self)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        sup = CORES["superficie"]
        st.configure("Extrato.Treeview", background=sup, fieldbackground=sup,
                     foreground=CORES["texto"], rowheight=S(44), borderwidth=0,
                     relief="flat", font=fonte(10))
        st.layout("Extrato.Treeview", [("Extrato.Treeview.treearea", {"sticky": "nswe"})])
        st.map("Extrato.Treeview", background=[("selected", CORES["primaria_suave"])],
               foreground=[("selected", CORES["texto"])])
        st.configure("Extrato.Treeview.Heading", background=sup,
                     foreground=CORES["texto_fraco"], font=fonte(8, "semi"),
                     relief="flat", borderwidth=0, lightcolor=sup, darkcolor=sup,
                     bordercolor=sup, padding=(S(6), S(10)))
        st.map("Extrato.Treeview.Heading", background=[("active", sup)],
               relief=[("active", "flat")])
        barra = "#D3D7E0"
        st.configure("Fino.Vertical.TScrollbar", troughcolor=sup, background=barra,
                     bordercolor=sup, lightcolor=barra, darkcolor=barra, arrowsize=S(8),
                     gripcount=0, relief="flat", width=S(8))
        st.map("Fino.Vertical.TScrollbar", background=[("active", "#B5BAC6")])
        st.layout("Fino.Vertical.TScrollbar", [
            ("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
                ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])

    def mostrar(self, classe_tela, direcao=1, **kwargs):
        """Troca de tela. direcao=1 desliza da direita, -1 da esquerda, 0 sem animação."""
        nova = classe_tela(self, self, **kwargs)
        antiga, self._tela = self._tela, nova
        if antiga is None or direcao == 0:
            nova.place(x=0, y=0, relwidth=1, relheight=1)
            if antiga is not None:
                antiga.destroy()
            self.toast.erguer()
            return
        w = self.winfo_width()
        nova.place(x=w * direcao, y=0, relwidth=1, relheight=1)
        nova.lift()
        self.toast.erguer()

        def passo(t):
            nova.place_configure(x=int(w * direcao * (1 - t)))
            antiga.place_configure(x=int(-w * direcao * t * .3))

        def fim():
            antiga.destroy()
            nova.place_configure(x=0)
        animar(self, "tela", 460, passo, fim, curva=suave_forte)

    def entrar(self, cliente, numero_conta):
        self.cliente = cliente
        self.conta_num = numero_conta
        self.saldo_oculto = False
        self.ultimo_saldo_exibido = None
        self.mostrar(TelaPrincipal)
        self.toast.mostrar(f"Bem-vindo(a), {cliente.nome.split()[0]}!")

    def sair(self):
        self.cliente = None
        self.conta_num = None
        self.ultimo_saldo_exibido = None
        self.mostrar(TelaLogin, direcao=-1)
        self.toast.mostrar("Você saiu da sua conta com segurança.", "info")
