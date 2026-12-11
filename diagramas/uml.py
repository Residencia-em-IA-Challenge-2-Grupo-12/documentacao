"""Primitivas de UML 2.5 em SVG, só com a biblioteca padrão. Usadas por gerar.py.

O desenho segue o uml-diagrams.org: fundo branco, traço preto fino e cinza só nas barras de execução.
"""
from html import escape

PRETO, CINZA, BARRA, BRANCO = "#1A1A1A", "#8C8C8C", "#E6E6E6", "#FFFFFF"
FONTE = "Liberation Sans, Arial, Helvetica, sans-serif"


class Diagrama:
    def __init__(self, w, h, tipo, nome):
        self.w, self.h, self.s = w, h, []
        self.ret(10, 10, w - 20, h - 20)
        self.aba(10, 10, 28 + len(tipo) * 8 + len(nome) * 7.2, 30)
        self.s.append(f'<text x="22" y="30" font-size="14" fill="{PRETO}"><tspan font-weight="bold">{tipo}</tspan><tspan dx="5">{escape(nome)}</tspan></text>')

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
                f'font-family="{FONTE}"><rect width="100%" height="100%" fill="#fff"/>' + "\n".join(self.s) + "</svg>\n")

    # ---- básicos
    def ret(self, x, y, w, h, fill=BRANCO, r=0, trac=False):
        d = ' stroke-dasharray="6 4"' if trac else ""
        self.s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{CINZA if trac else PRETO}" stroke-width="1.2"{d}/>')

    def aba(self, x, y, lw, h):
        """Cabeçalho em pentágono de molduras e fragmentos."""
        self.s.append(f'<path d="M{x} {y}h{lw}v{h * .55}l{-h * .45} {h * .45}H{x}Z" fill="#fff" stroke="{PRETO}" stroke-width="1.2"/>')

    def txt(self, x, y, t, tam=13, anc="middle", bold=False, ital=False, cor=PRETO, fundo=False):
        """Texto com quebras em \\n, centrado verticalmente em y."""
        ls = str(t).split("\n"); lh = tam * 1.25; y0 = y - lh * (len(ls) - 1) / 2 + tam * .35
        if fundo:
            lw = max(map(len, ls)) * tam * .47 + 6
            fx = x - lw / 2 if anc == "middle" else x - 3 if anc == "start" else x - lw + 3
            self.s.append(f'<rect x="{fx}" y="{y - lh * len(ls) / 2}" width="{lw}" height="{lh * len(ls)}" fill="#fff"/>')
        est = (' font-weight="bold"' if bold else "") + (' font-style="italic"' if ital else "")
        for i, l in enumerate(ls):
            self.s.append(f'<text x="{x}" y="{y0 + i * lh:.1f}" font-size="{tam}" text-anchor="{anc}" fill="{cor}"{est}>{escape(l)}</text>')

    def linha(self, pts, tipo="fluxo", rot=None, em=None, anc="middle"):
        """fluxo: seta aberta; dep: tracejada com seta aberta; plano: idem, em cinza; assoc: sem seta; nota: tracejada sem seta;
        comp: losango cheio na origem; real: realização, tracejada com triângulo vazado."""
        cor = CINZA if tipo == "plano" else PRETO
        trac = ' stroke-dasharray="8 4"' if tipo in ("dep", "plano", "nota", "real") else ""
        self.s.append(f'<polyline points="{" ".join(f"{a},{b}" for a, b in pts)}" fill="none" stroke="{cor}" stroke-width="1.2"{trac}/>')
        if tipo == "comp":
            (x2, y2), (x1, y1) = pts[0], pts[1]
            n = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5; ux, uy = (x1 - x2) / n, (y1 - y2) / n
            self.s.append(f'<path d="M{x2} {y2}L{x2 + 9 * ux + 5 * uy} {y2 + 9 * uy + 5 * ux}L{x2 + 18 * ux} {y2 + 18 * uy}'
                          f'L{x2 + 9 * ux - 5 * uy} {y2 + 9 * uy - 5 * ux}Z" fill="{cor}"/>')
        elif tipo not in ("assoc", "nota"):
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            n = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5 or 1; ux, uy = (x2 - x1) / n, (y2 - y1) / n
            a = (x2 - 13 * ux + 5 * uy, y2 - 13 * uy - 5 * ux); b = (x2 - 13 * ux - 5 * uy, y2 - 13 * uy + 5 * ux)
            forma = f'<polygon points="{a[0]},{a[1]} {x2},{y2} {b[0]},{b[1]}" fill="#fff"' if tipo == "real" else f'<polyline points="{a[0]},{a[1]} {x2},{y2} {b[0]},{b[1]}" fill="none"'
            self.s.append(f'{forma} stroke="{cor}" stroke-width="1.2"/>')
        if rot:
            x, y = em or ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
            self.txt(x, y, rot, 12, anc, fundo=True)

    def nota(self, x, y, w, t, liga=None):
        h = 15 * len(t.split("\n")) + 16
        self.s.append(f'<path d="M{x} {y}h{w - 13}l13 13v{h - 13}h{-w}Zm{w - 13} 0v13h13" fill="#fff" stroke="{PRETO}" stroke-width="1.2"/>')
        self.txt(x + 10, y + h / 2, t, 12, "start")
        if liga:
            self.linha(liga, "nota")

    def ator(self, x, y, nome=""):
        self.s.append(f'<g stroke="{PRETO}" stroke-width="1.3" fill="#fff"><circle cx="{x}" cy="{y + 7}" r="7"/>'
                      f'<path d="M{x} {y + 14}v17M{x - 16} {y + 20}h32M{x} {y + 31}l-13 22M{x} {y + 31}l13 22" fill="none"/></g>')
        if nome:
            self.txt(x, y + 66, nome, bold=True)

    # ---- estrutura
    def no(self, x, y, w, h, estereo, nome, sub="", trac=False, p=12):
        """Nó de implantação (cubo)."""
        d, cor = (' stroke-dasharray="6 4"', CINZA) if trac else ("", PRETO)
        self.s.append(f'<path d="M{x} {y}l{p} {-p}h{w}v{h}l{-p} {p}M{x + w} {y}l{p} {-p}" fill="#fff" stroke="{cor}" stroke-width="1.2"{d}/>')
        self.ret(x, y, w, h, trac=trac)
        self.txt(x + w / 2, y + 17, f"«{estereo}»", 12); self.txt(x + w / 2, y + 33, nome, bold=True)
        if sub:
            self.txt(x + w / 2, y + 42 + (h - 42) / 2, sub, 12)

    def comp(self, x, y, w, h, nome, sub="", estereo="component", trac=False):
        self.ret(x, y, w, h, trac=trac)
        ix, iy, cor = x + w - 23, y + 7, CINZA if trac else PRETO
        if estereo in ("component", "subsystem"):
            self.s.append(f'<path d="M{ix + 4} {iy}h12v15h-12ZM{ix} {iy + 3}h8v3h-8ZM{ix} {iy + 9}h8v3h-8Z" fill="#fff" stroke="{cor}"/>')
        elif estereo == "artifact":
            self.s.append(f'<path d="M{ix + 4} {iy}h8l5 5v11h-13Zm8 0v5h5" fill="none" stroke="{cor}"/>')
        n = len(sub.split("\n")) if sub else 0
        c = y + h / 2 - n * 7.5
        self.txt(x + w / 2, c - 8, f"«{estereo}»", 12); self.txt(x + w / 2, c + 8, nome, bold=True)
        if sub:
            self.txt(x + w / 2, c + 18 + n * 7.5, sub, 12)

    def subsistema(self, x, y, w, h, nome):
        self.ret(x, y, w, h); self.linha([(x, y + 30), (x + w, y + 30)], "assoc")
        self.s.append(f'<text x="{x + w / 2}" y="{y + 20}" font-size="13" text-anchor="middle" fill="{PRETO}">«subsystem» <tspan font-weight="bold">{escape(nome)}</tspan></text>')
        self.s.append(f'<path d="M{x + w - 23} {y + 7}h12v15h-12ZM{x + w - 27} {y + 10}h8v3h-8ZM{x + w - 27} {y + 16}h8v3h-8Z" fill="#fff" stroke="{PRETO}"/>')

    def pacote(self, x, y, w, h, nome, sub=""):
        self.ret(x, y, min(w * .75, len(nome) * 7.6 + 22), 22); self.ret(x, y + 22, w, h - 22)
        self.txt(x + 10, y + 11, nome, 13, "start", bold=True)
        if sub:
            self.txt(x + w / 2, y + 22 + (h - 22) / 2, sub, 12)

    def tabela(self, x, y, w, nome, attrs=()):
        """Classe «table»; sem atributos, só o nome em uma linha."""
        if not attrs:
            self.ret(x, y, w, 28); self.txt(x + w / 2, y + 14, nome, 12, bold=True); return 28
        h = 40 + len(attrs) * 16 + 8
        self.ret(x, y, w, h); self.linha([(x, y + 38), (x + w, y + 38)], "assoc")
        self.txt(x + w / 2, y + 12, "«table»", 11); self.txt(x + w / 2, y + 27, nome, 12, bold=True)
        for i, a in enumerate(attrs):
            self.txt(x + 8, y + 51 + i * 16, a, 12, "start")
        return h

    # ---- atividade e estados
    def acao(self, cx, cy, t, w=140, h=50):
        self.ret(cx - w / 2, cy - h / 2, w, h, r=12); self.txt(cx, cy, t)

    def objeto(self, cx, cy, t, w=100, h=40):
        self.ret(cx - w / 2, cy - h / 2, w, h); self.txt(cx, cy, t)

    def dados(self, cx, cy, t, w=140, h=50):
        """Nó de objeto («datastore»)."""
        self.ret(cx - w / 2, cy - h / 2, w, h); self.txt(cx, cy, f"«datastore»\n{t}")

    def estado(self, x, y, w, h, nome, sub=""):
        self.ret(x, y, w, h, r=14)
        self.txt(x + w / 2, y + h / 2 - (8 if sub else 0), nome, bold=True)
        if sub:
            self.txt(x + w / 2, y + h / 2 + 10, sub, 12)

    def decisao(self, cx, cy, r=15):
        self.s.append(f'<path d="M{cx} {cy - r}L{cx + r} {cy}L{cx} {cy + r}L{cx - r} {cy}Z" fill="#fff" stroke="{PRETO}" stroke-width="1.2"/>')

    def inicio(self, cx, cy):
        self.s.append(f'<circle cx="{cx}" cy="{cy}" r="8" fill="{PRETO}"/>')

    def fim(self, cx, cy):
        self.s.append(f'<circle cx="{cx}" cy="{cy}" r="11" fill="#fff" stroke="{PRETO}" stroke-width="1.2"/><circle cx="{cx}" cy="{cy}" r="7" fill="{PRETO}"/>')

    def raias(self, x, y, w, alturas, nomes):
        """Partições horizontais, com o nome girado na faixa da esquerda."""
        for h, n in zip(alturas, nomes):
            self.ret(x, y, w, h, "none"); self.ret(x, y, 32, h)
            self.s.append(f'<text transform="translate({x + 21} {y + h / 2}) rotate(-90)" text-anchor="middle" font-size="13" font-weight="bold" fill="{PRETO}">{escape(n)}</text>')
            y += h


class Sequencia(Diagrama):
    """Diagrama de sequência no desenho do uml-diagrams.org: monocromático, só as barras de execução em cinza.

    `chama` abre a barra do destino e `volta` a fecha. O rótulo da chamada fica acima da seta e o do retorno,
    abaixo, os dois no vão ao lado de quem recebe a chamada. O y avança sozinho, conforme os rótulos vizinhos.
    """
    B, TOPO, CX, CY = 6, 62, 112, 56  # meia largura da barra; topo, largura e altura das caixas

    ALTA = 99999  # altura provisória; svg() ajusta pela última mensagem

    def __init__(self, w, nome, vidas):
        super().__init__(w, self.ALTA, "sd", nome)
        self.x, self.ini, self.ant, self.y = {}, {}, None, self.TOPO + self.CY + 14
        for k, (x, rot) in vidas.items():
            self.x[k] = x; y0 = self.TOPO
            self.s.append(f'<path d="M{x} {y0 + self.CY}V{self.ALTA - 22}" stroke="{PRETO}" stroke-dasharray="17 8" stroke-width="1.2"/>')
            if rot is None:  # ator
                self.ator(x, y0)
            else:
                self.ret(x - self.CX / 2, y0, self.CX, self.CY); self.txt(x, y0 + self.CY / 2, rot, 13)
        self.fundo = len(self.s)  # as barras entram aqui: acima das linhas de vida e abaixo das mensagens

    def svg(self):
        self.h = round(self.y + 62)
        return super().svg().replace(f'height="{self.ALTA - 20}"', f'height="{self.h - 20}"').replace(f"V{self.ALTA - 22}", f"V{self.h - 22}")

    def _avanca(self, tipo):
        self.y += {None: 16, ("c", "c"): 34, ("c", "v"): 27, ("v", "v"): 34, ("v", "c"): 48}[self.ant and (self.ant, tipo)]
        self.ant = tipo

    def _seta(self, x1, x2, y, cheia):
        s = 1 if x2 > x1 else -1
        trac = "" if cheia else ' stroke-dasharray="11 5"'
        self.s.append(f'<path d="M{x1} {y}H{x2 - (12 * s if cheia else 0)}" stroke="{PRETO}" stroke-width="1.2"{trac}/>')
        ponta = f'M{x2 - 15 * s} {y - 5}L{x2} {y}L{x2 - 15 * s} {y + 5}'
        self.s.append(f'<path d="{ponta}Z" fill="{PRETO}"/>' if cheia else f'<path d="{ponta}" fill="none" stroke="{PRETO}" stroke-width="1.2"/>')

    def _vao(self, quem, outro):
        """Centro do vão entre `quem` e a linha de vida vizinha, no lado de `outro`."""
        xq, s = self.x[quem], 1 if self.x[outro] > self.x[quem] else -1
        return (xq + min((x for x in self.x.values() if (x - xq) * s > 0), key=lambda x: abs(x - xq))) / 2

    def chama(self, a, b, t):
        self._avanca("c"); s = 1 if self.x[b] > self.x[a] else -1
        self._seta(self.x[a] + s * self.B, self.x[b] - s * self.B, self.y, True)
        self.txt(self._vao(b, a), self.y - 13, t, 13); self.ini[b] = self.y

    def volta(self, a, b, t="", fecha=True):
        self._avanca("v"); s = 1 if self.x[b] > self.x[a] else -1
        self._seta(self.x[a] + s * self.B, self.x[b] - s * self.B, self.y, False)
        self.txt(self._vao(a, b), self.y + 12, t, 13)
        if fecha:
            self.fecha(a, self.y)

    def abre(self, k, y):
        self.ini[k] = y

    def fecha(self, k, y):
        y0 = self.ini.pop(k)
        self.s.insert(self.fundo, f'<rect x="{self.x[k] - self.B}" y="{y0}" width="{2 * self.B}" height="{y - y0}" fill="{BARRA}" stroke="{PRETO}" stroke-width="1.2"/>')

    def propria(self, k, t):
        """Chamada a si mesmo: laço que entra em uma barra aninhada."""
        self._avanca("c"); x, y, b = self.x[k], self.y, self.B
        self.s.append(f'<rect x="{x}" y="{y + 12}" width="{2 * b}" height="18" fill="{BARRA}" stroke="{PRETO}" stroke-width="1.2"/>'
                      f'<path d="M{x + b} {y}H{x + 44}V{y + 14}" fill="none" stroke="{PRETO}" stroke-width="1.2"/>')
        self._seta(x + 44, x + 2 * b, y + 14, True)
        self.txt(x + 52, y + 7, t, 13, "start", fundo=True); self.y += 14

    def observa(self, k, y, x, w, t):
        """Nota presa à barra por um pequeno círculo."""
        h = 16 * len(t.split("\n")) + 14
        self.s.append(f'<path d="M{self.x[k]} {y}L{x} {y + h / 2}" stroke="{PRETO}" stroke-dasharray="7 4"/>'
                      f'<circle cx="{self.x[k]}" cy="{y}" r="3.5" fill="none" stroke="{PRETO}" stroke-width="1.2"/>'
                      f'<path d="M{x} {y}h{w - 13}l13 13v{h - 13}h{-w}Zm{w - 13} 0v13h13" fill="#fff" stroke="{PRETO}" stroke-width="1.2"/>')
        self.txt(x + 10, y + h / 2, t, 12, "start")

    def frag(self, x, w, y, fim, op, guarda, divisoes=()):
        self.ret(x, y, w, fim - y, "none"); self.aba(x, y, 80, 28)
        self.txt(x + 36, y + 14, op, 13, bold=True); self.txt(x + 92, y + 16, f"[{guarda}]", 13, "start", fundo=True)
        for yy, g in divisoes:
            self.s.append(f'<path d="M{x} {yy}h{w}" stroke="{PRETO}" stroke-dasharray="7 4" stroke-width="1.2"/>')
            self.txt(x + 92, yy + 17, f"[{g}]", 13, "start", fundo=True)

    def abre_frag(self, op, guarda, x, w):
        self.y += 32 if self.ant == "v" else 40
        self.pilha = getattr(self, "pilha", []) + [(op, guarda, x, w, self.y)]
        self.y += 8; self.ant = "v"

    def fecha_frag(self):
        op, guarda, x, w, topo = self.pilha.pop()
        self.y += 28; self.frag(x, w, topo, self.y, op, guarda)
        self.y -= 8; self.ant = "v"
