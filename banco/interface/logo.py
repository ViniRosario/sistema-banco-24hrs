"""Logo do Banco Fabrício: o cachorro Fabrício desenhado com formas vetoriais.

O desenho fica num quadro de 100 x 100 e é feito de camadas (polígonos
suavizados). Cada camada tem um papel de cor:
  - "traco": a cor do cachorro
  - "fundo": a cor do fundo (usada para recortar olhos, nariz, boca e as
    separações entre cabeça e orelhas)

As mesmas camadas servem para desenhar no Canvas do Tkinter, gerar o ícone
da janela (pixel a pixel) e exportar o logo em SVG.
"""
import math

# ------------------------------------------------------------------ geometria


def _meio(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def _bezier(p0, p1, p2, passos):
    pts = []
    for i in range(passos):
        t = i / passos
        u = 1 - t
        pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return pts


def suavizar(pontos, fechado=True, passos=10):
    """Curva suave (como o smooth=True do Tkinter). Pontos repetidos viram cantos."""
    n = len(pontos)
    if fechado:
        saida = []
        for i in range(n):
            a, b, c = pontos[i - 1], pontos[i], pontos[(i + 1) % n]
            saida += _bezier(_meio(a, b), b, _meio(b, c), passos)
        return saida
    saida = [pontos[0]]
    for i in range(1, n - 1):
        a, b, c = pontos[i - 1], pontos[i], pontos[i + 1]
        ini = a if i == 1 else _meio(a, b)
        fim = c if i == n - 2 else _meio(b, c)
        saida += _bezier(ini, b, fim, passos)
    saida.append(pontos[-1])
    return saida


def circulo(cx, cy, r, passos=36):
    return [(cx + r * math.cos(2 * math.pi * i / passos),
             cy + r * math.sin(2 * math.pi * i / passos)) for i in range(passos)]


def elipse(cx, cy, rx, ry, passos=36):
    return [(cx + rx * math.cos(2 * math.pi * i / passos),
             cy + ry * math.sin(2 * math.pi * i / passos)) for i in range(passos)]


def engrossar(linha, largura):
    """Transforma uma linha aberta num polígono com a espessura dada."""
    metade = largura / 2
    esq, dir_ = [], []
    for i, (x, y) in enumerate(linha):
        a = linha[max(i - 1, 0)]
        b = linha[min(i + 1, len(linha) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        tam = math.hypot(dx, dy) or 1
        nx, ny = -dy / tam * metade, dx / tam * metade
        esq.append((x + nx, y + ny))
        dir_.append((x - nx, y - ny))
    # pontas arredondadas
    ponta_fim = [(linha[-1][0] + metade * math.cos(a), linha[-1][1] + metade * math.sin(a))
                 for a in _angulos(dir_[-1], esq[-1], linha[-1], linha[-2])]
    ponta_ini = [(linha[0][0] + metade * math.cos(a), linha[0][1] + metade * math.sin(a))
                 for a in _angulos(esq[0], dir_[0], linha[0], linha[1])]
    return esq + ponta_fim[::-1] + dir_[::-1] + ponta_ini[::-1]


def _angulos(p_ini, p_fim, centro, vizinho, passos=8):
    """Ângulos de um semicírculo de p_ini a p_fim, do lado oposto ao vizinho."""
    a0 = math.atan2(p_ini[1] - centro[1], p_ini[0] - centro[0])
    a1 = math.atan2(p_fim[1] - centro[1], p_fim[0] - centro[0])
    meio = math.atan2(centro[1] - vizinho[1], centro[0] - vizinho[0])
    # escolhe o sentido que passa pela direção "para fora"
    for sentido in (1, -1):
        delta = (a1 - a0) * sentido % (2 * math.pi)
        teste = a0 + sentido * delta / 2
        if math.cos(teste - meio) > 0:
            return [a0 + sentido * delta * i / passos for i in range(passos + 1)]
    return [a0, a1]


def espelhar(pontos):
    return [(100 - x, y) for x, y in pontos]


def escalar(pontos, fator, cx, cy):
    return [(cx + (x - cx) * fator, cy + (y - cy) * fator) for x, y in pontos]


# ------------------------------------------------------------------ desenho

_ORELHA = [(37, 21), (37, 21), (25, 18.5), (14, 23), (8, 34), (7, 48), (10, 59),
           (17, 64), (23, 61), (26, 50), (29, 34)]

_DOBRA_ORELHA = [(33, 25.5), (24, 24), (15.5, 29)]

_CABECA = [(50, 16), (63, 17), (72, 24), (76, 36), (75, 49), (72, 59), (71, 67),
           (66, 76), (58, 82.5), (50, 84), (42, 82.5), (34, 76), (29, 67), (28, 59),
           (25, 49), (24, 36), (28, 24), (37, 17)]

_OLHO = [(34.2, 47.6), (36.4, 43.6), (40.6, 42.4), (44.6, 44.2), (44, 48.6), (39.2, 51.2)]

_SOBRANCELHA = [(35, 39.6), (39.4, 38.2), (43.8, 36.4)]

_NARIZ = [(40.5, 61), (50, 58.5), (59.5, 61), (59, 66), (54.5, 70), (50, 71.5),
          (45.5, 70), (41, 66)]

_BOCA_E = [(50, 70.5), (50, 75.5), (46.8, 78.2), (41.8, 77.2)]

_SUBIR = 4  # sobe o desenho para centralizar no quadro


def camadas(detalhes=True):
    """Lista de (papel_da_cor, polígono) na ordem de desenho.
    Sem `detalhes`, tira os traços finos (bom para tamanhos pequenos)."""
    cabeca = suavizar(_CABECA)
    orelha_e = suavizar(_ORELHA)
    dobra_e = engrossar(suavizar(_DOBRA_ORELHA, fechado=False, passos=8), 1.8)
    olho_e = suavizar(_OLHO)
    sobrancelha_e = engrossar(suavizar(_SOBRANCELHA, fechado=False, passos=8), 1.5)
    boca_e = engrossar(suavizar(_BOCA_E, fechado=False, passos=8), 2.6)
    lista = [
        ("traco", orelha_e),
        ("traco", espelhar(orelha_e)),
        ("fundo", escalar(cabeca, 1.075, 50, 50)),   # separa cabeça e orelhas
        ("traco", cabeca),
        ("fundo", olho_e),
        ("fundo", espelhar(olho_e)),
        ("fundo", suavizar(_NARIZ)),
        ("fundo", boca_e),
        ("fundo", espelhar(boca_e)),
        ("fundo", circulo(50, 91, 7.8)),              # medalha da coleira
        ("traco", circulo(50, 91, 5.8)),
    ]
    if detalhes:
        finos = [("fundo", dobra_e), ("fundo", espelhar(dobra_e)),
                 ("fundo", sobrancelha_e), ("fundo", espelhar(sobrancelha_e))]
        lista[2:2] = finos[:2]           # dobras logo depois das orelhas
        lista[9:9] = finos[2:]           # sobrancelhas depois dos olhos
    return [(papel, [(x, y - _SUBIR) for x, y in pol]) for papel, pol in lista]


# ------------------------------------------------------------------ saídas

def desenhar(cv, x, y, tamanho, cor_traco, cor_fundo, tags=()):
    """Desenha o cachorro num Canvas com polígonos (sem suavização de borda)."""
    f = tamanho / 100
    for papel, poligono in camadas(detalhes=tamanho >= 56):
        cor = cor_traco if papel == "traco" else cor_fundo
        pts = [v for px, py in poligono for v in (x + px * f, y + py * f)]
        cv.create_polygon(pts, fill=cor, outline="", tags=tags)


def _hex(cor):
    return tuple(int(cor[i:i + 2], 16) for i in (1, 3, 5))


def rasterizar(tamanho, cor_traco, cor_fundo, margem=0.1, raio=0.28, sub=4,
               externo=None, detalhes=None):
    """Gera os pixels do símbolo (cachorro dentro de um quadrado arredondado),
    com bordas suavizadas. Devolve uma lista de linhas de pixels (r, g, b).
    Fora do quadrado o pixel é None (transparente) ou, se `externo` for uma cor,
    essa cor misturada suavemente com a borda."""
    n = tamanho
    if detalhes is None:
        detalhes = tamanho >= 56
    fundo_rgb = _hex(cor_fundo)
    externo_rgb = _hex(externo) if externo else None
    imagem = [[None] * n for _ in range(n)]
    cobertura_q = _cobrir(_quadrado_arredondado(n, raio * n), n, sub)
    for yy in range(n):
        for xx in range(n):
            a = cobertura_q[yy][xx]
            if externo_rgb:
                imagem[yy][xx] = tuple(round(e + (f - e) * a)
                                       for e, f in zip(externo_rgb, fundo_rgb))
            elif a >= 0.5:
                imagem[yy][xx] = fundo_rgb
    escala = n * (1 - 2 * margem) / 100
    desloc = n * margem
    for papel, poligono in camadas(detalhes):
        cor = _hex(cor_traco if papel == "traco" else cor_fundo)
        pts = [(desloc + px * escala, desloc + py * escala) for px, py in poligono]
        cob = _cobrir(pts, n, sub)
        for yy in range(n):
            for xx in range(n):
                a = cob[yy][xx]
                if a > 0 and imagem[yy][xx] is not None:
                    base = imagem[yy][xx]
                    imagem[yy][xx] = tuple(round(b + (c - b) * a) for b, c in zip(base, cor))
    return imagem


def _quadrado_arredondado(n, r):
    pts = []
    for cx, cy, a0 in ((n - r, r, -90), (n - r, n - r, 0), (r, n - r, 90), (r, r, 180)):
        for i in range(10):
            a = math.radians(a0 + 9 * i)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _cobrir(poligono, n, sub):
    """Fração de cada pixel coberta pelo polígono (varredura por linhas)."""
    cob = [[0.0] * n for _ in range(n)]
    arestas = list(zip(poligono, poligono[1:] + poligono[:1]))
    peso = 1 / sub
    for linha in range(n * sub):
        y = (linha + 0.5) / sub
        xs = []
        for (x1, y1), (x2, y2) in arestas:
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        linha_px = cob[int(y)]
        for a, b in zip(xs[0::2], xs[1::2]):
            a, b = max(a, 0), min(b, n)
            if b <= a:
                continue
            ia, ib = int(a), min(int(b), n - 1)
            if ia == ib:
                linha_px[ia] += (b - a) * peso
                continue
            linha_px[ia] += (ia + 1 - a) * peso
            for i in range(ia + 1, ib):
                linha_px[i] += peso
            if ib < n:
                linha_px[ib] += (b - ib) * peso
    for linha_px in cob:
        for i, v in enumerate(linha_px):
            if v > 1:
                linha_px[i] = 1.0
    return cob


def svg(cor_traco="#C8102E", cor_fundo="#FFFFFF", tamanho=512, margem=0.1, raio=0.28):
    """Logo em SVG: quadrado arredondado + cachorro."""
    escala = (1 - 2 * margem)
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" '
              f'width="{tamanho}" height="{tamanho}">',
              f'<rect width="100" height="100" rx="{raio * 100:.1f}" fill="{cor_fundo}"/>',
              f'<g transform="translate({margem * 100:.1f} {margem * 100:.1f}) '
              f'scale({escala:.3f})">']
    for papel, poligono in camadas():
        cor = cor_traco if papel == "traco" else cor_fundo
        d = " ".join(f"{x:.2f},{y:.2f}" for x, y in poligono)
        partes.append(f'<polygon points="{d}" fill="{cor}"/>')
    partes.append("</g></svg>")
    return "\n".join(partes)
