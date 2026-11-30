"""Tema visual do Banco Fabrício: cores, fontes, ícones e escala (DPI)."""
import sys
import tkinter.font as tkfont

CORES = {
    "primaria": "#C8102E",
    "primaria_hover": "#AD0E28",
    "primaria_press": "#930B21",
    "primaria_suave": "#FCEBEE",
    "grad_inicio": "#E3263F",
    "grad_fim": "#7D0A1D",
    "fundo": "#F4F5F9",
    "superficie": "#FFFFFF",
    "superficie_alt": "#F7F8FB",
    "borda": "#E2E5EC",
    "borda_forte": "#CBD0DA",
    "texto": "#141824",
    "texto_suave": "#5F6677",
    "texto_fraco": "#9AA1AF",
    "sucesso": "#138A4A",
    "sucesso_suave": "#E6F5EC",
    "erro": "#D92D20",
    "erro_suave": "#FDECEA",
    "info": "#2563EB",
    "info_suave": "#EAF1FE",
    "lateral": "#12131A",
    "lateral_hover": "#1D1F29",
    "lateral_ativo": "#272A36",
    "lateral_texto": "#A3A8B8",
    "lateral_fraco": "#61667A",
    "toast": "#1B1E29",
}

# nome -> (caractere da fonte de ícones do Windows, alternativa em Unicode)
ICONES = {
    "inicio": ("", "⌂"),
    "depositar": ("", "↓"),
    "sacar": ("", "↑"),
    "transferir": ("", "⇄"),
    "extrato": ("", "≡"),
    "seguranca": ("", "●"),
    "sair": ("", "⏻"),
    "copiar": ("", "❐"),
    "olho": ("", "◉"),
    "olho_fechado": ("", "◌"),
    "check": ("", "✓"),
    "erro": ("", "!"),
    "info": ("", "i"),
    "usuario": ("", "☺"),
    "voltar": ("", "←"),
    "seta": ("", "›"),
    "cartao": ("", "▭"),
    "relogio": ("", "◷"),
    "escudo": ("", "◆"),
}

_escala = 1.0
_familia = "Helvetica"
_familia_semi = None
_fonte_icones = None


def preparar_dpi() -> None:
    """No Windows, pede para a janela não ficar borrada em telas com zoom."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def iniciar(raiz) -> None:
    """Escolhe as fontes disponíveis e calcula a escala da tela."""
    global _escala, _familia, _familia_semi, _fonte_icones
    _escala = max(1.0, raiz.winfo_fpixels("1i") / 96)
    familias = set(tkfont.families(raiz))
    for f in ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Inter", "Roboto",
              "Ubuntu", "Helvetica", "Arial"):
        if f in familias:
            _familia = f
            break
    for f in ("Segoe UI Semibold", "SF Pro Text Semibold"):
        if f in familias:
            _familia_semi = f
            break
    for f in ("Segoe Fluent Icons", "Segoe MDL2 Assets"):
        if f in familias:
            _fonte_icones = f
            break


def S(valor) -> int:
    """Converte pixels de projeto para pixels reais (respeita o zoom da tela)."""
    return int(round(valor * _escala))


def fonte(tamanho, peso="normal"):
    tamanho = int(round(tamanho))
    if peso == "semi":
        if _familia_semi:
            return (_familia_semi, tamanho)
        return (_familia, tamanho, "bold")
    return (_familia, tamanho, peso)


def icone(nome, tamanho=12):
    """Devolve (texto, fonte) para desenhar o ícone `nome`."""
    codigo, alternativo = ICONES[nome]
    if _fonte_icones:
        return codigo, (_fonte_icones, int(round(tamanho)))
    return alternativo, (_familia, int(round(tamanho)), "bold")


def misturar(cor1: str, cor2: str, t: float) -> str:
    """Mistura duas cores hexadecimais (t=0 -> cor1, t=1 -> cor2)."""
    t = max(0.0, min(1.0, t))
    a = [int(cor1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(cor2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def moeda(valor) -> str:
    texto = f"{valor:,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")
