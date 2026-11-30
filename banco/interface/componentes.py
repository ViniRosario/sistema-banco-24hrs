"""Componentes visuais reutilizáveis (botões, campos, cartões, avisos) e animações."""
import math
import os
import re
import time
import tkinter as tk
import tkinter.font as tkfont
from decimal import Decimal

from banco.interface import logo
from banco.interface.tema import CORES, S, fonte, icone, misturar, moeda

MARGEM_LOGO = 0.08  # espaço entre o cachorro e a borda do símbolo


# ---------------------------------------------------------------- animação
def suave(t):
    return 1 - (1 - t) ** 3


def suave_forte(t):
    return 1 - (1 - t) ** 5


def elastico(t):
    c1 = 1.70158
    return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2


def animar(widget, chave, duracao, passo, fim=None, curva=suave):
    """Chama passo(t) com t indo de 0 a 1 em `duracao` ms.
    Uma nova animação com a mesma `chave` cancela a anterior."""
    jobs = widget.__dict__.setdefault("_animacoes", {})
    anterior = jobs.pop(chave, None)
    if anterior:
        try:
            widget.after_cancel(anterior)
        except tk.TclError:
            pass
    inicio = time.perf_counter()

    def tick():
        try:
            bruto = (time.perf_counter() - inicio) * 1000 / duracao if duracao else 1
            t = min(1.0, bruto)
            passo(curva(t))
            if t < 1:
                jobs[chave] = widget.after(10, tick)
            else:
                jobs.pop(chave, None)
                if fim:
                    fim()
        except tk.TclError:
            jobs.pop(chave, None)  # widget destruído no meio da animação

    tick()


def depois(widget, ms, funcao):
    """Como widget.after, mas ignora a chamada se o widget já foi destruído."""
    def executar():
        try:
            existe = widget.winfo_exists()
        except tk.TclError:
            existe = False
        if existe:
            funcao()
    return widget.after(ms, executar)


def tremer(widget, intensidade=9):
    """Balança um widget posicionado com place (feedback de erro)."""
    try:
        x0 = int(float(widget.place_info().get("x", 0)))
    except (tk.TclError, ValueError):
        return
    amp = S(intensidade)
    animar(widget, "tremer", 420,
           lambda t: widget.place_configure(
               x=x0 + int(amp * math.sin(t * math.pi * 6) * (1 - t))),
           lambda: widget.place_configure(x=x0), curva=lambda t: t)


# ---------------------------------------------------------------- desenho
_FONTES = {}


def medir(fnt, texto) -> int:
    obj = _FONTES.get(fnt)
    if obj is None or obj._tk is not tk._default_root.tk:  # janela nova
        obj = _FONTES[fnt] = tkfont.Font(font=fnt)
    return obj.measure(texto)


def retangulo_arredondado(cv, x1, y1, x2, y2, r, **kw):
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, splinesteps=24, **kw)


def gradiente(cv, w, h, cor1, cor2, vertical=False, tags="gradiente"):
    passo = 2
    total = h if vertical else w
    for i in range(0, total, passo):
        cor = misturar(cor1, cor2, i / max(total - 1, 1))
        if vertical:
            cv.create_line(0, i, w, i, fill=cor, width=passo, tags=tags)
        else:
            cv.create_line(i, 0, i, h, fill=cor, width=passo, tags=tags)


def mascarar_cantos(cv, w, h, r, cor, tags="mascara"):
    """Pinta os cantos de fora de um retângulo arredondado com `cor`."""
    cantos = (((0, 0), (r, r), 90), ((w, 0), (w - r, r), 0),
              ((w, h), (w - r, h - r), 270), ((0, h), (r, h - r), 180))
    for (px, py), (cx, cy), a0 in cantos:
        pts = [px, py]
        for i in range(13):
            a = math.radians(a0 + 90 * i / 12)
            pts += [cx + r * math.cos(a), cy - r * math.sin(a)]
        cv.create_polygon(pts, fill=cor, outline=cor, tags=tags)


def limpar(frame):
    for filho in frame.winfo_children():
        filho.destroy()


def rotulo(master, texto="", tam=10, peso="normal", cor=None, **kw):
    return tk.Label(master, text=texto, font=fonte(tam, peso),
                    fg=cor or CORES["texto"], bg=master.cget("bg"), **kw)


def quebrar_texto(label, folga=0):
    """Faz o texto do Label quebrar linha conforme a largura disponível."""
    label.bind("<Configure>",
               lambda e: label.configure(wraplength=max(50, e.width - folga)),
               add="+")


def encurtar(texto, fnt, largura):
    if medir(fnt, texto) <= largura:
        return texto
    while len(texto) > 1 and medir(fnt, texto + "…") > largura:
        texto = texto[:-1]
    return texto.rstrip() + "…"


def iniciais(nome: str) -> str:
    partes = nome.split()
    if not partes:
        return "?"
    return (partes[0][0] + (partes[-1][0] if len(partes) > 1 else "")).upper()


def nome_curto(nome: str) -> str:
    partes = nome.split()
    return " ".join(partes[:1] + partes[-1:]) if len(partes) > 1 else nome


# ---------------------------------------------------------------- máscaras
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


def formatar_moeda_digitada(texto: str) -> str:
    digitos = re.sub(r"\D", "", texto).lstrip("0")[:10]
    if not digitos:
        return ""
    return moeda(Decimal(int(digitos)) / 100)


def valor_digitado(texto: str):
    """Decimal do valor digitado no campo de dinheiro, ou None se vazio/zero."""
    digitos = re.sub(r"\D", "", texto)
    if not digitos or int(digitos) == 0:
        return None
    return Decimal(int(digitos)) / 100


def mascara_moeda(campo):
    """Campo de dinheiro estilo app de banco: os dígitos entram pela direita
    (1 -> R$ 0,01, 12 -> R$ 0,12, 123 -> R$ 1,23...)."""
    def definir(digitos):
        campo.var.set(formatar_moeda_digitada(digitos))
        campo.entrada.icursor("end")

    def tecla(ev):
        if ev.state & 0x4:  # Ctrl+C, Ctrl+V etc. seguem normais
            return None
        digitos = re.sub(r"\D", "", campo.var.get()).lstrip("0")
        if ev.keysym == "BackSpace":
            definir(digitos[:-1])
        elif ev.keysym == "Delete":
            definir("")
        elif ev.char and ev.char.isdigit():
            definir(digitos + ev.char)
        elif ev.keysym in ("Tab", "ISO_Left_Tab", "Return", "KP_Enter", "Escape"):
            return None
        return "break"

    def colar(_ev):
        campo.entrada.after_idle(lambda: definir(campo.var.get()))

    campo.entrada.bind("<Key>", tecla)
    campo.entrada.bind("<<Paste>>", colar, add="+")


# ---------------------------------------------------------------- widgets
class Botao(tk.Canvas):
    """Botão arredondado com animação de hover e clique."""

    def __init__(self, master, texto, comando=None, estilo="primario",
                 icone_nome=None, altura=46, largura=None, tamanho=11, raio=10):
        self._fundo = master.cget("bg")
        super().__init__(master, height=S(altura), width=S(100), bg=self._fundo,
                         highlightthickness=0, bd=0, cursor="hand2", takefocus=1)
        self.texto = texto
        self.comando = comando
        self.icone_nome = icone_nome
        self._fonte = fonte(tamanho, "semi")
        self._tam_icone = tamanho
        self._raio = S(raio)
        self._cores = self._paleta(estilo)
        self._p = 0.0
        self._pressionado = False
        self._ativo = True
        largura_px = S(largura) if largura else self._largura_conteudo() + S(36)
        self.configure(width=largura_px)

        self.bind("<Configure>", lambda e: self._desenhar())
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))
        self.bind("<ButtonPress-1>", self._pressionar)
        self.bind("<ButtonRelease-1>", self._soltar)
        self.bind("<Return>", lambda e: self._executar())
        self.bind("<space>", lambda e: self._executar())

    def _paleta(self, estilo):
        f, p = self._fundo, CORES["primaria"]
        if estilo == "primario":
            return dict(bg=p, hover=CORES["primaria_hover"], press=CORES["primaria_press"],
                        fg="#FFFFFF")
        if estilo == "secundario":
            return dict(bg=CORES["superficie"], hover=CORES["primaria_suave"],
                        press=misturar(CORES["primaria_suave"], p, .12), fg=p, borda=p)
        if estilo == "neutro":
            return dict(bg="#EEF0F5", hover="#E4E7EE", press="#D8DCE5", fg=CORES["texto"])
        if estilo == "chip":
            return dict(bg=f, hover=CORES["primaria_suave"],
                        press=misturar(CORES["primaria_suave"], p, .15),
                        fg=CORES["texto"], fg_hover=p,
                        borda=CORES["borda_forte"], borda_hover=p)
        # fantasma
        return dict(bg=f, hover=misturar(f, CORES["texto"], .06),
                    press=misturar(f, CORES["texto"], .12),
                    fg=CORES["texto_suave"], fg_hover=CORES["texto"])

    def _largura_conteudo(self):
        largura = medir(self._fonte, self.texto)
        if self.icone_nome:
            ic, f = icone(self.icone_nome, self._tam_icone)
            largura += medir(f, ic) + S(8)
        return largura

    def _desenhar(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1:
            return
        c, p = self._cores, self._p
        bg = c["press"] if self._pressionado else misturar(c["bg"], c["hover"], p)
        fg = misturar(c["fg"], c.get("fg_hover", c["fg"]), p)
        borda = c.get("borda")
        if borda and c.get("borda_hover"):
            borda = misturar(borda, c["borda_hover"], p)
        if not self._ativo:
            bg = misturar(bg, self._fundo, .35)
            fg = misturar(fg, bg, .3)
        self.delete("all")
        retangulo_arredondado(self, 1, 1, w - 1, h - 1, self._raio, fill=bg,
                              outline=borda or bg, width=S(1.3) if borda else 1)
        x = (w - self._largura_conteudo()) / 2
        if self.icone_nome:
            ic, f = icone(self.icone_nome, self._tam_icone)
            self.create_text(x, h / 2, text=ic, font=f, fill=fg, anchor="w")
            x += medir(f, ic) + S(8)
        self.create_text(x, h / 2, text=self.texto, font=self._fonte, fill=fg, anchor="w")

    def _hover(self, dentro):
        if not self._ativo:
            return
        inicio, alvo = self._p, (1.0 if dentro else 0.0)

        def passo(t):
            self._p = inicio + (alvo - inicio) * t
            self._desenhar()
        animar(self, "hover", 160, passo)

    def _pressionar(self, _ev):
        if self._ativo:
            self._pressionado = True
            self._desenhar()

    def _soltar(self, ev):
        estava = self._pressionado
        self._pressionado = False
        self._desenhar()
        if estava and 0 <= ev.x <= self.winfo_width() and 0 <= ev.y <= self.winfo_height():
            self._executar()

    def _executar(self):
        if self._ativo and self.comando:
            self.comando()

    def definir_texto(self, texto):
        self.texto = texto
        self._desenhar()

    def habilitar(self, ativo=True):
        self._ativo = ativo
        self.configure(cursor="hand2" if ativo else "arrow")
        if not ativo:
            self._p = 0.0
        self._desenhar()


class Campo(tk.Frame):
    """Campo de texto com rótulo, borda arredondada, brilho no foco e
    mensagem de erro logo abaixo."""

    def __init__(self, master, rotulo_texto, oculto=False, tamanho=11, altura=46,
                 ajuda="", ao_mudar=None):
        self._fundo = master.cget("bg")
        super().__init__(master, bg=self._fundo)
        self.var = tk.StringVar()
        self._oculto = oculto
        self._mostrando = False
        self._altura = S(altura)
        self._halo = S(3)
        self._p = 0.0
        self._erro = False
        self._ao_mudar = ao_mudar

        topo = tk.Frame(self, bg=self._fundo)
        topo.pack(fill="x")
        rotulo(topo, rotulo_texto, 10, "semi").pack(side="left")
        if ajuda:
            rotulo(topo, ajuda, 9, cor=CORES["texto_fraco"]).pack(side="right")

        self._cv = tk.Canvas(self, height=self._altura + 2 * self._halo, width=S(100),
                             bg=self._fundo, highlightthickness=0, bd=0, cursor="xterm")
        self._cv.pack(fill="x", pady=(S(3), 0))
        self.entrada = tk.Entry(
            self._cv, textvariable=self.var, relief="flat", bd=0, highlightthickness=0,
            bg=CORES["superficie"], fg=CORES["texto"], insertbackground=CORES["texto"],
            font=fonte(tamanho), selectbackground="#F6C9D1",
            selectforeground=CORES["texto"], show="•" if oculto else "")
        self._janela = self._cv.create_window(self._halo + S(14),
                                              self._halo + self._altura / 2,
                                              anchor="w", window=self.entrada)
        self._msg = rotulo(self, "", 9, cor=CORES["erro"], anchor="w")
        self._msg.pack(fill="x", pady=(S(2), 0))

        self._cv.bind("<Configure>", lambda e: self._desenhar())
        self._cv.bind("<Button-1>", lambda e: self.focar())
        self._cv.tag_bind("olho", "<Button-1>", self._alternar_senha)
        self._cv.tag_bind("olho", "<Enter>", lambda e: self._cv.configure(cursor="hand2"))
        self._cv.tag_bind("olho", "<Leave>", lambda e: self._cv.configure(cursor="xterm"))
        self.entrada.bind("<FocusIn>", lambda e: self._foco(True), add="+")
        self.entrada.bind("<FocusOut>", lambda e: self._foco(False), add="+")
        self.var.trace_add("write", self._ao_escrever)

    @property
    def valor(self) -> str:
        return self.var.get()

    def focar(self):
        self.entrada.focus_set()
        self.entrada.icursor("end")

    def erro(self, mensagem):
        self._erro = True
        self._msg.configure(text=mensagem)
        self._desenhar()

    def limpar_erro(self):
        if self._erro:
            self._erro = False
            self._msg.configure(text="")
            self._desenhar()

    def _ao_escrever(self, *_):
        self.limpar_erro()
        if self._ao_mudar:
            self._ao_mudar()

    def _foco(self, dentro):
        inicio, alvo = self._p, (1.0 if dentro else 0.0)

        def passo(t):
            self._p = inicio + (alvo - inicio) * t
            self._desenhar()
        animar(self, "foco", 180, passo)

    def _alternar_senha(self, _ev=None):
        self._mostrando = not self._mostrando
        self.entrada.configure(show="" if self._mostrando else "•")
        self._desenhar()
        return "break"

    def _desenhar(self):
        cv = self._cv
        w = cv.winfo_width()
        if w <= 1:
            return
        hl, h, p = self._halo, self._altura, self._p
        cv.delete("caixa", "olho")
        if self._erro:
            borda = CORES["erro"]
            halo = misturar(self._fundo, CORES["erro_suave"], max(p, .6))
        else:
            borda = misturar(CORES["borda_forte"], CORES["primaria"], p)
            halo = misturar(self._fundo, "#F9DCE1", p)
        if p > 0.02 or self._erro:
            retangulo_arredondado(cv, 0, 0, w, h + 2 * hl, S(10) + hl,
                                  fill=halo, outline=halo, tags="caixa")
        retangulo_arredondado(cv, hl, hl, w - hl, h + hl, S(10),
                              fill=CORES["superficie"], outline=borda,
                              width=S(1.6) if (p > .5 or self._erro) else S(1.1),
                              tags="caixa")
        cv.tag_lower("caixa")
        extra = S(36) if self._oculto else 0
        cv.itemconfigure(self._janela, width=max(10, w - 2 * hl - S(28) - extra))
        if self._oculto:
            ic, f = icone("olho_fechado" if self._mostrando else "olho", 12)
            cv.create_text(w - hl - S(20), hl + h / 2, text=ic, font=f,
                           fill=CORES["texto_fraco"], tags="olho")


class Cartao(tk.Canvas):
    """Cartão branco com cantos arredondados e sombra suave.
    Coloque o conteúdo em `cartao.corpo`."""

    def __init__(self, master, padding=24, raio=16, cor=None, expandir=False,
                 sombra=True):
        self._fundo = master.cget("bg")
        super().__init__(master, bg=self._fundo, highlightthickness=0, bd=0,
                         height=S(40), width=S(100))
        self.cor = cor or CORES["superficie"]
        self._pad = S(padding)
        self._raio = S(raio)
        self._expandir = expandir
        self._sombra = S(3) if sombra else 0
        self.corpo = tk.Frame(self, bg=self.cor)
        self._janela = self.create_window(self._pad, self._pad, anchor="nw",
                                          window=self.corpo)
        self.bind("<Configure>", lambda e: self._desenhar())
        if not expandir:
            self.corpo.bind("<Configure>", lambda e: self._ajustar_altura())

    def _ajustar_altura(self):
        h = self.corpo.winfo_reqheight() + 2 * self._pad + self._sombra
        if int(float(self.cget("height"))) != h:
            self.configure(height=h)

    def _desenhar(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1:
            return
        s = self._sombra
        self.delete("caixa")
        if s:
            sombra = misturar(self._fundo, "#1B2030", .07)
            retangulo_arredondado(self, 1, 1 + s, w - 1, h - 1, self._raio,
                                  fill=sombra, outline="", tags="caixa")
        retangulo_arredondado(self, 1, 1, w - 1, h - 1 - s, self._raio, fill=self.cor,
                              outline=CORES["borda"], tags="caixa")
        self.tag_lower("caixa")
        self.itemconfigure(self._janela, width=max(1, w - 2 * self._pad))
        if self._expandir:
            self.itemconfigure(self._janela, height=max(1, h - 2 * self._pad - s))


class Selo(tk.Canvas):
    """Ícone dentro de um círculo/quadrado arredondado colorido."""

    def __init__(self, master, nome_icone, cor_fundo, cor_icone, tamanho=40,
                 raio=None, tam_icone=13):
        d = S(tamanho)
        super().__init__(master, width=d, height=d, bg=master.cget("bg"),
                         highlightthickness=0, bd=0)
        r = S(raio) if raio is not None else d / 2
        retangulo_arredondado(self, 0, 0, d, d, r, fill=cor_fundo, outline=cor_fundo)
        ic, f = icone(nome_icone, tam_icone)
        self.create_text(d / 2, d / 2, text=ic, font=f, fill=cor_icone)


class Avatar(tk.Canvas):
    def __init__(self, master, nome, tamanho=40, cor=None, cor_texto="#FFFFFF"):
        d = S(tamanho)
        super().__init__(master, width=d, height=d, bg=master.cget("bg"),
                         highlightthickness=0, bd=0)
        cor = cor or CORES["primaria"]
        self.create_oval(1, 1, d - 1, d - 1, fill=cor, outline=cor)
        self.create_text(d / 2, d / 2, text=iniciais(nome), fill=cor_texto,
                         font=fonte(max(8, tamanho * 0.3), "semi"))


class CirculoSucesso(tk.Canvas):
    """Círculo verde com ✓ que "salta" na tela."""

    def __init__(self, master, tamanho=88):
        self._d = S(tamanho)
        super().__init__(master, width=self._d, height=self._d, bg=master.cget("bg"),
                         highlightthickness=0, bd=0)
        animar(self, "entrada", 700, self._desenhar, curva=elastico)

    def _desenhar(self, t):
        d = self._d
        c = d / 2
        self.delete("all")
        rh = c * min(t, 1.0)
        self.create_oval(c - rh, c - rh, c + rh, c + rh, fill=CORES["sucesso_suave"],
                         outline="")
        r = c * 0.66 * min(t, 1.08)
        self.create_oval(c - r, c - r, c + r, c + r, fill=CORES["sucesso"], outline="")
        if t > 0.55:
            ic, f = icone("check", 22)
            self.create_text(c, c, text=ic, font=f, fill="#FFFFFF")


class Segmentado(tk.Canvas):
    """Seletor de opções em pílula com o destaque deslizando."""

    def __init__(self, master, opcoes, ao_mudar, largura_item=100, altura=38):
        self._li = S(largura_item)
        self._h = S(altura)
        self._pad = S(4)
        largura = self._li * len(opcoes) + 2 * self._pad
        super().__init__(master, width=largura, height=self._h, bg=master.cget("bg"),
                         highlightthickness=0, bd=0, cursor="hand2")
        self.opcoes = opcoes
        self.ao_mudar = ao_mudar
        self._indice = 0
        self._pos = 0.0
        self.bind("<Button-1>", self._clique)
        self._desenhar()

    def _desenhar(self):
        self.delete("all")
        w, h, pad, li = int(float(self.cget("width"))), self._h, self._pad, self._li
        retangulo_arredondado(self, 0, 0, w, h, h / 2, fill="#E8EAF0", outline="#E8EAF0")
        x = pad + self._pos * li
        retangulo_arredondado(self, x, pad, x + li, h - pad, (h - 2 * pad) / 2,
                              fill=CORES["superficie"], outline=CORES["borda"])
        for i, texto in enumerate(self.opcoes):
            ativo = abs(self._pos - i) < .5
            self.create_text(pad + i * li + li / 2, h / 2, text=texto,
                             font=fonte(10, "semi" if ativo else "normal"),
                             fill=CORES["texto"] if ativo else CORES["texto_suave"])

    def _clique(self, ev):
        i = int((ev.x - self._pad) // self._li)
        i = max(0, min(len(self.opcoes) - 1, i))
        if i == self._indice:
            return
        inicio, self._indice = self._pos, i

        def passo(t):
            self._pos = inicio + (i - inicio) * t
            self._desenhar()
        animar(self, "deslizar", 260, passo, curva=suave_forte)
        self.ao_mudar(i)


class ItemMenu(tk.Canvas):
    """Item da barra lateral escura."""

    def __init__(self, master, texto, nome_icone, comando, altura=44):
        self._fundo = master.cget("bg")
        super().__init__(master, height=S(altura), width=S(200), bg=self._fundo,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.texto = texto
        self.nome_icone = nome_icone
        self.comando = comando
        self.ativo = False
        self._p = 0.0
        self.bind("<Configure>", lambda e: self._desenhar())
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))
        self.bind("<Button-1>", lambda e: self.comando())

    def marcar(self, ativo):
        self.ativo = ativo
        self._desenhar()

    def _hover(self, dentro):
        inicio, alvo = self._p, (1.0 if dentro else 0.0)

        def passo(t):
            self._p = inicio + (alvo - inicio) * t
            self._desenhar()
        animar(self, "hover", 150, passo)

    def _desenhar(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1:
            return
        self.delete("all")
        m = S(12)
        if self.ativo:
            fundo = CORES["lateral_ativo"]
        else:
            fundo = misturar(self._fundo, CORES["lateral_hover"], self._p)
        if self.ativo or self._p > 0.02:
            retangulo_arredondado(self, m, S(2), w - m, h - S(2), S(10),
                                  fill=fundo, outline=fundo)
        if self.ativo:
            retangulo_arredondado(self, m, h * 0.28, m + S(4), h * 0.72, S(2),
                                  fill=CORES["primaria"], outline=CORES["primaria"])
            cor_texto, cor_icone = "#FFFFFF", "#FF6B7D"
        else:
            cor_texto = misturar(CORES["lateral_texto"], "#FFFFFF", self._p * .8)
            cor_icone = cor_texto
        ic, f = icone(self.nome_icone, 12)
        self.create_text(m + S(24), h / 2, text=ic, font=f, fill=cor_icone)
        self.create_text(m + S(48), h / 2, anchor="w", text=self.texto, fill=cor_texto,
                         font=fonte(10, "semi" if self.ativo else "normal"))


class Divisor(tk.Canvas):
    """Linha horizontal com um texto no meio (ex.: "ou")."""

    def __init__(self, master, texto=""):
        super().__init__(master, height=S(22), width=S(100), bg=master.cget("bg"),
                         highlightthickness=0, bd=0)
        self.texto = texto
        self.bind("<Configure>", lambda e: self._desenhar())

    def _desenhar(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        f = fonte(9)
        meio = (medir(f, self.texto) / 2 + S(12)) if self.texto else 0
        self.create_line(0, h / 2, w / 2 - meio, h / 2, fill=CORES["borda"])
        self.create_line(w / 2 + meio, h / 2, w, h / 2, fill=CORES["borda"])
        if self.texto:
            self.create_text(w / 2, h / 2, text=self.texto, font=f,
                             fill=CORES["texto_fraco"])


class Toast:
    """Aviso flutuante que desliza no canto inferior direito e some sozinho."""

    def __init__(self, raiz):
        self.raiz = raiz
        self._cv = None
        self._job = None

    def mostrar(self, mensagem, tipo="sucesso", duracao=3200):
        self._remover()
        cor = {"sucesso": CORES["sucesso"], "erro": CORES["erro"]}.get(tipo, CORES["info"])
        nome_icone = {"sucesso": "check", "erro": "erro"}.get(tipo, "info")
        f = fonte(10)
        larg, alt = medir(f, mensagem) + S(78), S(54)
        cv = tk.Canvas(self.raiz, width=larg, height=alt, bg=CORES["fundo"],
                       highlightthickness=0, bd=0, cursor="hand2")
        retangulo_arredondado(cv, 0, 0, larg, alt, S(12), fill=CORES["toast"],
                              outline=CORES["toast"])
        r, cx, cy = S(13), S(29), alt / 2
        cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=cor, outline=cor)
        ic, fi = icone(nome_icone, 9)
        cv.create_text(cx, cy, text=ic, font=fi, fill="#FFFFFF")
        cv.create_text(S(54), cy, text=mensagem, font=f, fill="#FFFFFF", anchor="w")
        cv.bind("<Button-1>", lambda e: self.esconder())
        self._cv = cv
        oculto, visivel = alt + S(30), -S(24)
        cv.place(relx=1.0, rely=1.0, x=-S(24), y=oculto, anchor="se")
        tk.Misc.lift(cv)
        animar(cv, "toast", 420,
               lambda t: cv.place_configure(y=int(oculto + (visivel - oculto) * t)),
               curva=elastico)
        self._job = self.raiz.after(duracao, self.esconder)

    def esconder(self):
        cv, self._cv = self._cv, None
        if self._job:
            self.raiz.after_cancel(self._job)
            self._job = None
        if cv is None:
            return
        try:
            y0 = int(float(cv.place_info().get("y", 0)))
            alvo = cv.winfo_height() + S(30)
        except tk.TclError:
            return
        animar(cv, "toast", 240, lambda t: cv.place_configure(y=int(y0 + (alvo - y0) * t)),
               cv.destroy, curva=lambda t: t * t)

    def erguer(self):
        if self._cv is not None:
            tk.Misc.lift(self._cv)

    def _remover(self):
        if self._job:
            self.raiz.after_cancel(self._job)
            self._job = None
        if self._cv is not None:
            self._cv.destroy()
            self._cv = None


# ---------------------------------------------------------------- marca
def _fonte_px(px, peso="normal"):
    """Fonte com tamanho em pixels (para o logo ficar proporcional ao símbolo)."""
    familia = fonte(10)[0]
    if peso == "semi":
        semi = fonte(10, "semi")
        return (semi[0], -int(round(px)), *semi[2:])
    return (familia, -int(round(px)), peso)


def desenhar_simbolo(cv, x, y, d, cor_fundo, cor_traco, tags=(), externo=None):
    """Símbolo do banco: o cachorro Fabrício dentro de um quadrado arredondado."""
    img = imagem_logo(cv, int(round(d)), cor_fundo, cor_traco, externo or cv.cget("bg"))
    cv.create_image(x, y, image=img, anchor="nw", tags=tags)


_LOGOS = {}


def imagem_logo(widget, tamanho, cor_fundo, cor_traco, externo):
    """Imagem do símbolo com bordas suavizadas (guardada em cache)."""
    chave = (tamanho, cor_fundo, cor_traco, externo)
    img = _LOGOS.get(chave)
    if img is None or img.tk is not widget.tk:  # cache de outra janela já fechada
        pixels = logo.rasterizar(tamanho, cor_traco, cor_fundo, margem=MARGEM_LOGO,
                                 externo=externo)
        img = tk.PhotoImage(master=widget, width=tamanho, height=tamanho)
        for yy, linha in enumerate(pixels):
            img.put("{" + " ".join("#%02x%02x%02x" % c for c in linha) + "}", to=(0, yy))
        _LOGOS[chave] = img
    return img


def desenhar_marca(cv, x, y_meio, d, cor_fundo, cor_traco, cor_nome, cor_sub, tags=(),
                   externo=None):
    """Símbolo + nome "Fabrício" com "BANCO 24H" espaçado embaixo.
    `externo` é a cor atrás do símbolo (para suavizar os cantos)."""
    desenhar_simbolo(cv, x, y_meio - d / 2, d, cor_fundo, cor_traco, tags, externo)
    tx = x + d + d * 0.28
    cv.create_text(tx - d * 0.02, y_meio + d * 0.12, anchor="sw", text="Fabrício",
                   fill=cor_nome, font=_fonte_px(d * 0.56, "bold"), tags=tags)
    sub = cv.create_text(tx, y_meio + d * 0.12, anchor="nw",
                         text="\u2009".join("BANCO 24H"), fill=cor_sub,
                         font=_fonte_px(d * 0.22, "semi"), tags=tags)
    return cv.bbox(sub)[2]


def icone_janela(raiz, tamanho=64):
    """Gera o ícone da janela (símbolo do banco) pixel a pixel."""
    pixels = logo.rasterizar(tamanho, "#FFFFFF", CORES["primaria"], margem=MARGEM_LOGO)
    img = tk.PhotoImage(master=raiz, width=tamanho, height=tamanho)
    for yy, linha in enumerate(pixels):
        img.put("{" + " ".join("#%02x%02x%02x" % (c or (0, 0, 0)) for c in linha) + "}",
                to=(0, yy))
        for xx, cor in enumerate(linha):
            if cor is None:
                img.transparency_set(xx, yy, True)
    return img


# ---------------------------------------------------------------- brasão da UESC
PASTA_ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
ARQUIVO_BRASAO = os.path.join(PASTA_ASSETS, "brasao_uesc.png")
_BRASOES = {}


def imagem_brasao(widget, altura, fundo):
    """Brasão da UESC reduzido para `altura` pixels, com bordas suaves sobre a
    cor `fundo`. Devolve None se o arquivo assets/brasao_uesc.png não existir."""
    chave = (altura, fundo)
    if chave in _BRASOES:
        img = _BRASOES[chave]
        if img is None or img.tk is widget.tk:
            return img
    img = None
    if os.path.exists(ARQUIVO_BRASAO):
        try:
            img = _reduzir_imagem(widget, ARQUIVO_BRASAO, altura, fundo)
        except tk.TclError:
            img = None
    _BRASOES[chave] = img
    return img


def _reduzir_imagem(widget, caminho, altura, fundo):
    """Reduz uma imagem PNG fazendo a média dos pixels (fica bem mais nítida
    que o subsample do Tk) e mistura a transparência com a cor de fundo."""
    original = tk.PhotoImage(master=widget, file=caminho)
    w, h = original.width(), original.height()
    altura = min(altura, h)
    largura = max(1, round(w * altura / h))
    chamar = widget.tk.call
    fr, fg, fb = (int(fundo[i:i + 2], 16) for i in (1, 3, 5))
    soma = [[[0.0, 0.0, 0.0, 0.0, 0] for _ in range(largura)] for _ in range(altura)]
    for y in range(h):
        linha = soma[min(altura - 1, y * altura // h)]
        for x in range(w):
            r, g, b, a = chamar(original, "get", x, y, "-withalpha")
            celula = linha[min(largura - 1, x * largura // w)]
            celula[0] += r * a
            celula[1] += g * a
            celula[2] += b * a
            celula[3] += a
            celula[4] += 1
    reduzida = tk.PhotoImage(master=widget, width=largura, height=altura)
    for y, linha in enumerate(soma):
        cores = []
        for r, g, b, a, n in linha:
            alfa = a / (255 * n) if n else 0
            if a:
                r, g, b = r / a, g / a, b / a
            cores.append("#%02x%02x%02x" % (round(fr + (r - fr) * alfa),
                                            round(fg + (g - fg) * alfa),
                                            round(fb + (b - fb) * alfa)))
        reduzida.put("{" + " ".join(cores) + "}", to=(0, y))
    return reduzida


class SeloInstitucional(tk.Frame):
    """Brasão da UESC + nome da universidade, para mostrar a origem do projeto."""

    def __init__(self, master, altura_brasao=64):
        super().__init__(master, bg=master.cget("bg"))
        img = imagem_brasao(self, S(altura_brasao), self.cget("bg"))
        if img is not None:
            tk.Label(self, image=img, bg=self.cget("bg"), bd=0).pack(side="left",
                                                                  padx=(0, S(12)))
        textos = tk.Frame(self, bg=self.cget("bg"))
        textos.pack(side="left")
        rotulo(textos, "Universidade Estadual de Santa Cruz", 10, "semi",
               cor=CORES["texto_suave"]).pack(anchor="w")
        rotulo(textos, "UESC · Projeto acadêmico", 9, cor=CORES["texto_fraco"]).pack(
            anchor="w", pady=(S(2), 0))
