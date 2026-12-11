"""Arte vectorial semántico: escenarios, jefe Centinela y pared Titanio Alfa.
Todo se dibuja en coordenadas lógicas y se rasteriza a la resolución nativa (sin antialias).
Códigos: . cielo  s estrella  k fondo oscuro  o contorno  m medio  l claro  w blanco
         a acento/librea  h peligro (lava, energía)  g núcleo/ojo rojo
"""
import math
import numpy as np
from PIL import Image, ImageDraw

CODES = ".skomlwahg"
C = {c: i for i, c in enumerate(CODES)}
FILLED = set(C[c] for c in "komlwahg")


class Canvas:
    def __init__(self, w, h, lw=256.0, lh=144.0, ox=0.0, oy=0.0):
        self.w, self.h = w, h
        self.sx, self.sy = w / lw, h / lh
        self.ox, self.oy = ox, oy
        self.img = Image.new('L', (w, h), 0)
        self.d = ImageDraw.Draw(self.img)

    def P(self, x, y):
        return ((x - self.ox) * self.sx, (y - self.oy) * self.sy)

    def poly(self, pts, c):
        self.d.polygon([self.P(*p) for p in pts], fill=C[c])

    def rect(self, x0, y0, x1, y1, c):
        a, b = self.P(x0, y0)
        e, f = self.P(x1, y1)
        x0, y0 = int(round(a)), int(round(b))
        x1, y1 = max(x0, int(round(e)) - 1), max(y0, int(round(f)) - 1)
        self.d.rectangle([x0, y0, x1, y1], fill=C[c])

    def ellipse(self, cx, cy, rx, ry, c):
        a, b = self.P(cx - rx, cy - ry)
        e, f = self.P(cx + rx, cy + ry)
        self.d.ellipse([a, b, e - 1, f - 1], fill=C[c])

    def line(self, pts, c, width=1):
        self.d.line([self.P(*p) for p in pts], fill=C[c], width=width)

    def px(self, x, y, c):
        X, Y = self.P(x, y)
        X, Y = int(X), int(Y)
        if 0 <= X < self.w and 0 <= Y < self.h:
            self.img.putpixel((X, Y), C[c])

    def stamp(self, rows, x, y):
        X, Y = self.P(x, y)
        X, Y = int(round(X)), int(round(Y))
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch != '.' and 0 <= X + i < self.w and 0 <= Y + j < self.h:
                    self.img.putpixel((X + i, Y + j), C[ch])

    def arr(self):
        return np.array(self.img, dtype=np.uint8)


def outline(a, edge='o'):
    """Convierte en contorno los píxeles rellenos que tocan cielo (4-vecinos)."""
    filled = np.isin(a, list(FILLED))
    empty = ~filled
    n = np.zeros_like(empty)
    n[1:, :] |= empty[:-1, :]
    n[:-1, :] |= empty[1:, :]
    n[:, 1:] |= empty[:, :-1]
    n[:, :-1] |= empty[:, 1:]
    out = a.copy()
    sel = filled & n & ~np.isin(a, [C['h'], C['g'], C['k']])
    out[sel] = C[edge]
    return out


# ------------------------------------------------------------------ estampas
SKULL_H = ["..llllllll..", ".llllllllll.", "llllllllllll", "llkkkllkkkll", "llkkkllkkkll", "lllkllllklll",
           "lllllkklllll", ".llllllllll.", "..lwlwlwlw..", "..llllllll..", "...l.ll.l..."]
SKULL_W = ["..llll..", ".llllll.", "llllllll", "lkkllkkl", "lkkllkkl", "llllllll", "lllkklll",
           ".llllll.", ".lwlwlw.", "..llll..", "..l..l.."]


def rng(seed):
    return np.random.RandomState(seed)


def stars(cv, seed, n=40):
    r = rng(seed)
    for _ in range(n):
        cv.px(r.uniform(0, 256), r.uniform(0, 144), 's')


# ------------------------------------------------------------------ escenarios (256x144 lógicos)
def stage(phase, w, h=144, scroll=0, seed=1):
    cv = Canvas(w, h)
    wide = w < 200
    stars(cv, seed + phase, 34)
    r = rng(phase * 7 + seed)
    if phase == 1:      # Ciudad en Ruinas
        # skyline lejano
        x = -4
        while x < 260:
            bw = r.randint(14, 26); bh = r.randint(38, 62)
            cv.rect(x, 144 - bh, x + bw, 144, 'k')
            x += bw + r.randint(0, 3)
        # edificios rotos en primer plano
        x = -6
        while x < 262:
            bw = r.randint(18, 30); bh = r.randint(22, 40)
            top = 144 - bh
            jag = [(x, top + r.randint(0, 6)), (x + bw * .3, top + r.randint(4, 10)),
                   (x + bw * .55, top), (x + bw * .8, top + r.randint(6, 12)), (x + bw, top + r.randint(2, 8))]
            cv.poly(jag + [(x + bw, 144), (x, 144)], 'm')
            cv.rect(x + 2, top + 12, x + 4, 144, 'l')
            for wy in range(int(top) + 14, 140, 7):
                for wx in range(int(x) + 7, int(x + bw) - 4, 7):
                    cv.rect(wx, wy, wx + 3, wy + 3, 'a' if r.rand() < .3 else 'k')
            if r.rand() < .55:
                ax = x + bw * .55
                cv.line([(ax, top), (ax, top - 12)], 'l')
                cv.px(ax, top - 13, 'h')
            x += bw + r.randint(4, 10)
        # paso elevado derrumbado arriba
        cv.rect(0, 0, 256, 8, 'm')
        cv.rect(0, 8, 256, 10, 'o')
        for gx in range(0, 256, 16):
            cv.line([(gx, 0), (gx + 8, 8)], 'l')
        for gx in (40, 118, 200):
            cv.poly([(gx, 10), (gx + 14, 10), (gx + 10, 24), (gx + 4, 20)], 'm')
            cv.line([(gx + 7, 20), (gx + 7, 34)], 'o')
    elif phase == 2:    # Flores Carnívoras
        cv.poly([(0, 132)] + [(x, 132 - 6 * math.sin(x / 19.0)) for x in range(0, 257, 8)] + [(256, 144), (0, 144)], 'k')
        for i, fx in enumerate(range(8, 260, 34)):
            hgt = 30 + (i * 13) % 26
            top = 144 - hgt
            cv.rect(fx - 2, top + 8, fx + 2, 144, 'm')
            cv.line([(fx - 1, top + 10), (fx - 1, 144)], 'l')
            cv.poly([(fx + 2, top + 22), (fx + 12, top + 16), (fx + 6, top + 26)], 'l')
            cv.ellipse(fx, top + 4, 11, 8, 'a')
            cv.ellipse(fx, top + 4, 6, 4, 'k')
            for t in range(-5, 6, 3):
                cv.poly([(fx + t - 1, top + 1), (fx + t + 1, top + 1), (fx + t, top + 4)], 'w')
        for i, vx in enumerate(range(20, 256, 46)):
            ln = 14 + (i * 9) % 18
            cv.line([(vx, 0), (vx + 3, ln * .5), (vx, ln)], 'm', 2)
            cv.ellipse(vx + 1, ln + 4, 5, 6, 'a')
            cv.ellipse(vx + 1, ln + 5, 2, 2, 'k')
        cv.rect(0, 0, 256, 4, 'm')
    elif phase == 3:    # Interior de Volcán
        cv.rect(0, 0, 256, 6, 'm')
        x = 0
        while x < 256:
            bw = r.randint(10, 20); ln = r.randint(10, 30)
            cv.poly([(x, 5), (x + bw, 5), (x + bw * .55, 5 + ln)], 'm')
            cv.line([(x + bw * .4, 6), (x + bw * .52, 3 + ln)], 'l')
            x += bw
        x = -4
        while x < 260:
            bw = r.randint(12, 20); bh = r.randint(14, 34)
            cv.poly([(x, 136), (x, 144 - bh + 4), (x + bw * .5, 144 - bh), (x + bw, 144 - bh + 4), (x + bw, 136)], 'm')
            cv.line([(x + 2, 144 - bh + 5), (x + 2, 136)], 'l')
            x += bw + r.randint(6, 18)
        cv.rect(0, 136, 256, 144, 'h')
        for bx in range(6, 256, 22):
            cv.rect(bx, 134, bx + 4, 136, 'a')
        for gx in (96, 210):          # géiseres en carril marcado
            cv.rect(gx - 4, 128, gx + 4, 136, 'o')
            cv.rect(gx - 2, 70, gx + 2, 128, 'h')
            cv.poly([(gx - 6, 72), (gx + 6, 72), (gx, 60)], 'a')
    elif phase == 4:    # Pasillo del Nexo
        for y0, y1, inner in ((0, 18, 18), (126, 144, 126)):
            cv.rect(0, y0, 256, y1, 'm')
            cv.rect(0, inner - 2 if inner == 18 else inner, 256, inner if inner == 18 else inner + 2, 'l')
            for px_ in range(0, 256, 32):
                cv.rect(px_, y0 + 4, px_ + 2, y1 - 4, 'o')
                cv.rect(px_ + 8, y0 + 7, px_ + 20, y0 + 11, 'a' if (px_ // 32) % 2 else 'k')
        for i, dx in enumerate((58, 140, 222)):
            if i % 2 == 0:
                cv.rect(dx, 18, dx + 10, 58, 'm'); cv.rect(dx + 2, 18, dx + 4, 58, 'l')
                cv.rect(dx, 54, dx + 10, 58, 'h')
            else:
                cv.rect(dx, 86, dx + 10, 126, 'm'); cv.rect(dx + 2, 86, dx + 4, 126, 'l')
                cv.rect(dx, 86, dx + 10, 90, 'h')
        for ax in range(16, 256, 64):
            cv.poly([(ax, 68), (ax + 8, 72), (ax, 76)], 'k')
    elif phase == 5:    # Trono de Sov XII (necrópolis)
        st = SKULL_W if wide else SKULL_H
        sw = 12 * 256 / w if not wide else 8 * 256 / w      # ancho lógico de la calavera
        cv.rect(0, 0, 256, 7, 'm')
        cv.rect(0, 5, 256, 7, 'l')
        for rx in range(-10, 270, 22):       # bóveda de costillas colgando de la columna
            for side in (-1, 1):
                cv.line([(rx, 7), (rx + side * 6, 15), (rx + side * 8, 25), (rx + side * 5, 34)], 'l', 2)
        for i, sx in enumerate(range(-4, 260, 44)):
            cv.stamp(st, sx + 10, 9 + (i % 2) * 4)
        cv.rect(0, 140, 256, 144, 'm')
        for row, y0 in enumerate((130, 120)):  # osario: dos hileras de cráneos
            off = 0 if row == 0 else sw * 0.5
            step = sw * (1.05 if row == 0 else 2.2)
            x = -sw * 0.5 + off
            while x < 260:
                cv.stamp(st, x, y0)
                x += step
        for fx in range(14, 256, 52):        # fémures cruzados
            cv.line([(fx, 120), (fx + 16, 110)], 'w', 2)
            cv.line([(fx, 110), (fx + 16, 120)], 'w', 2)
        for cx in (92, 180):                  # columnas funerarias
            cv.rect(cx, 7, cx + 10, 40, 'm'); cv.rect(cx + 2, 7, cx + 4, 40, 'l')
            cv.rect(cx - 3, 38, cx + 13, 43, 'm')
            cv.stamp(st, cx - 1, 43)
    a = cv.arr()
    return outline(a)


# ------------------------------------------------------------------ jefe Centinela Mk I-IV
def centinela(mk, w, h, core_open=False, gates_left=None):
    """Nave-fortaleza horizontal (mira a la izquierda). Caja lógica 88x64."""
    cv = Canvas(w, h, lw=88, lh=64)
    gates = {1: 2, 2: 3, 3: 4, 4: 4}[mk]
    if gates_left is None:
        gates_left = gates
    S = lambda pts: [(x * 88, y * 64) for x, y in pts]
    if mk >= 2:   # aletas dorsal y ventral
        cv.poly(S([(0.64, 0.14), (0.84, 0.0), (0.90, 0.16)]), 'a')
        cv.poly(S([(0.64, 0.86), (0.84, 1.0), (0.90, 0.84)]), 'a')
    cv.poly(S([(0.30, 0.20), (0.62, 0.12), (0.92, 0.18), (1.0, 0.36), (1.0, 0.64), (0.92, 0.82), (0.62, 0.88), (0.30, 0.80)]), 'm')
    cv.poly(S([(0.32, 0.22), (0.62, 0.15), (0.90, 0.21), (0.96, 0.34), (0.60, 0.30), (0.34, 0.32)]), 'l')
    # brazos superior/inferior que forman el canal del núcleo
    cv.poly(S([(0.02, 0.32), (0.10, 0.24), (0.58, 0.24), (0.62, 0.40), (0.04, 0.40)]), 'l')
    cv.poly(S([(0.02, 0.68), (0.10, 0.76), (0.58, 0.76), (0.62, 0.60), (0.04, 0.60)]), 'm')
    cv.rect(0.04 * 88, 0.40 * 64, 0.66 * 88, 0.60 * 64, 'k')
    # líneas de panel
    for px_ in (0.22, 0.40):
        cv.line(S([(px_, 0.25), (px_, 0.39)]), 'o')
        cv.line(S([(px_, 0.61), (px_, 0.75)]), 'o')
    cv.line(S([(0.74, 0.20), (0.74, 0.80)]), 'o')
    cv.line(S([(0.86, 0.22), (0.86, 0.78)]), 'o')
    # librea
    cv.rect(0.66 * 88, 0.46 * 64, 0.98 * 88, 0.54 * 64, 'a')
    # cañones (emisores)
    for y0 in (0.16, 0.78):
        cv.rect(0.14 * 88, y0 * 64, 0.40 * 88, (y0 + 0.07) * 64, 'm')
        cv.rect(0.00 * 88, (y0 + 0.02) * 64, 0.14 * 88, (y0 + 0.05) * 64, 'l')
        cv.rect(0.00 * 88, (y0 + 0.02) * 64, 0.03 * 88, (y0 + 0.05) * 64, 'h')
    if mk >= 3:   # torretas laterales
        for yy in (0.27, 0.73):
            cv.ellipse(0.80 * 88, yy * 64, 0.055 * 88, 0.07 * 64, 'w')
            cv.ellipse(0.80 * 88, yy * 64, 0.025 * 88, 0.035 * 64, 'o')
    if mk >= 4:   # espolones y blindaje extra
        cv.poly(S([(0.0, 0.31), (0.10, 0.24), (0.02, 0.20)]), 'w')
        cv.poly(S([(0.0, 0.69), (0.10, 0.76), (0.02, 0.80)]), 'w')
        for xx in (0.48, 0.54):
            cv.rect(xx * 88, 0.24 * 64, (xx + 0.025) * 88, 0.40 * 64, 'a')
            cv.rect(xx * 88, 0.60 * 64, (xx + 0.025) * 88, 0.76 * 64, 'a')
    # motores traseros
    for yy in (0.38, 0.56):
        cv.rect(0.96 * 88, yy * 64, 1.0 * 88, (yy + 0.06) * 64, 'h')
    # compuertas en el canal
    xs = np.linspace(0.10, 0.50, gates)
    for i, gx in enumerate(xs):
        if i >= gates - gates_left:
            cv.rect(gx * 88, 0.40 * 64, (gx + 0.045) * 88, 0.60 * 64, 'l')
            cv.rect(gx * 88, 0.40 * 64, (gx + 0.015) * 88, 0.60 * 64, 'w')
        else:
            cv.rect(gx * 88, 0.40 * 64, (gx + 0.045) * 88, 0.43 * 64, 'o')
            cv.rect(gx * 88, 0.57 * 64, (gx + 0.045) * 88, 0.60 * 64, 'o')
    # núcleo: abierto = ojo rojo redondo; cerrado = párpados con ranura
    cx, cy = 0.66 * 88, 0.5 * 64
    cv.ellipse(cx, cy, 8.5, 8.5, 'o')
    if core_open:
        cv.ellipse(cx, cy, 6.5, 6.5, 'g')
        cv.ellipse(cx - 1.5, cy - 1.5, 2, 2, 'w')
    else:
        cv.ellipse(cx, cy, 6.5, 6.5, 'm')
        cv.rect(cx - 6, cy - 1, cx + 6, cy + 1, 'o')
        cv.rect(cx - 5, cy - 5, cx + 5, cy - 3, 'l')
    return outline(cv.arr())


# ------------------------------------------------------------------ Titanio Alfa: pared con cabeza de león cyborg de perfil
def titanio(w, h, eye_open=False, jaw_open=False, emitters=(True, True)):
    """Caja lógica 96x144; cabeza de león cyborg de perfil (mira a la izquierda) montada en la pared del trono."""
    cv = Canvas(w, h, lw=96, lh=144)
    # muro / respaldo del trono
    cv.rect(74, 0, 96, 144, 'm')
    for yy in range(0, 144, 12):
        cv.line([(74, yy), (96, yy)], 'o')
        off = 6 if (yy // 12) % 2 else 0
        cv.line([(82 + off, yy), (82 + off, yy + 12)], 'o')
    cv.rect(74, 0, 77, 144, 'l')
    cv.rect(58, 0, 96, 7, 'l'); cv.rect(58, 137, 96, 144, 'l')
    # pecho con reactor
    cv.poly([(46, 100), (74, 92), (92, 104), (92, 136), (50, 136), (44, 118)], 'm')
    for yy in (112, 124):
        cv.line([(50, yy), (90, yy - 4)], 'o')
    cv.ellipse(72, 122, 8, 8, 'o'); cv.ellipse(72, 122, 5, 5, 'h'); cv.ellipse(72, 122, 2, 2, 'w')
    # melena: gran corona de placas radiales que enmarca la cara
    cx, cy = 60, 64
    cv.ellipse(cx, cy, 30, 46, 'a')
    for i, ang in enumerate(np.linspace(0, 360, 19)[:-1]):
        am = math.radians(ang)
        r1 = 58 if i % 2 == 0 else 48
        a0, a1 = math.radians(ang - 9), math.radians(ang + 9)
        p = [(cx + 24 * math.sin(a0), cy - 36 * math.cos(a0)), (cx + r1 * .62 * math.sin(am), cy - r1 * math.cos(am)),
             (cx + 24 * math.sin(a1), cy - 36 * math.cos(a1))]
        p = [(min(max(x, 14), 95), min(max(y, 1), 143)) for x, y in p]
        cv.poly(p, 'a')
        cv.line([(cx + 14 * math.sin(am), cy - 22 * math.cos(am)), p[1]], 'l')
    # emisores en la melena (arriba y abajo)
    for k, (ex, ey) in enumerate(((70, 14), (70, 126))):
        cv.ellipse(ex, ey, 5, 5, 'o')
        cv.ellipse(ex, ey, 3, 3, 'h' if emitters[k] else 'k')
    # oreja
    cv.poly([(42, 30), (50, 14), (58, 34)], 'l'); cv.poly([(46, 30), (50, 21), (54, 32)], 'm')
    # mandíbula inferior
    if jaw_open:
        cv.poly([(16, 98), (44, 90), (60, 88), (58, 104), (34, 116), (18, 110)], 'm')
        cv.poly([(8, 76), (48, 78), (56, 86), (44, 92), (14, 100)], 'k')
        cv.poly([(12, 82), (40, 84), (24, 94)], 'h')
        for tx in range(18, 42, 6):
            cv.poly([(tx, 96 - (tx - 18) * .25), (tx + 4, 95 - (tx - 18) * .25), (tx + 2, 89 - (tx - 18) * .25)], 'w')
    else:
        cv.poly([(10, 78), (46, 80), (62, 88), (56, 100), (28, 98), (12, 90)], 'm')
        cv.line([(14, 86), (50, 90)], 'o')
    # cráneo / máscara de perfil: hocico ancho y romo
    head = [(26, 36), (42, 28), (54, 32), (58, 48), (56, 72), (50, 84), (40, 84), (30, 80), (10, 78),
            (6, 74), (5, 62), (8, 54), (18, 48), (22, 42)]
    cv.poly(head, 'l')
    cv.poly([(26, 36), (42, 29), (54, 33), (44, 44), (24, 46)], 'm')           # ceja blindada
    cv.poly([(5, 62), (8, 54), (16, 56), (14, 64)], 'o')                        # trufa
    cv.poly([(8, 66), (26, 64), (30, 76), (10, 76)], 'w')                       # almohadilla del hocico
    for bx, by in ((14, 70), (20, 69), (17, 73), (23, 72)):
        cv.px(bx, by, 'o')
    cv.line([(30, 60), (54, 56)], 'o'); cv.line([(34, 70), (54, 66)], 'o')       # placas de mejilla
    cv.line([(50, 38), (50, 82)], 'o')
    for bx, by in ((46, 46), (46, 60), (46, 74)):
        cv.px(bx, by, 'w')
    for tx in range(12, 34, 6):                                                 # colmillos superiores
        cv.poly([(tx, 78), (tx + 4, 78), (tx + 2, 84)], 'w')
    # ojo cyborg (punto débil)
    cv.ellipse(36, 50, 8, 6, 'o')
    if eye_open:
        cv.ellipse(36, 50, 6, 4, 'g'); cv.ellipse(34, 49, 1.6, 1.6, 'w')
    else:
        cv.ellipse(36, 50, 6, 4, 'm'); cv.rect(30, 49, 42, 51, 'o')
    return outline(cv.arr())


if __name__ == '__main__':
    for nm, a in (('st1', stage(1, 256)), ('c1', centinela(1, 88, 64)), ('t', titanio(96, 144, True, True))):
        print(nm, a.shape, np.bincount(a.ravel(), minlength=len(CODES)))
