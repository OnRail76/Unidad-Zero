#!/usr/bin/env python3
"""Unidad Zero MSX1: genera src/data.inc a partir del formato neutro (neutral/).
Tiles 8x8 de Screen 2, sprites 16x16, mapas por columnas (RLE), oleadas, jefes y textos."""
import os, sys, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'neutral'))
sys.path.insert(0, HERE)
import art
import sprites as SPR
from palettes import MSX, MSX_PHASE, FAMILY
from gfx import FONT, glyph_rows

OUT = []
def emit(s): OUT.append(s)
def dbs(label, data, per=24):
    emit(f'{label}:')
    data = list(data)
    for k in range(0, len(data), per):
        emit('  db ' + ','.join(str(int(x) & 255) for x in data[k:k + per]))
    if not data:
        emit('  ; vacio')

RGB = {k: np.array(v[1]) for k, v in MSX.items()}
WEIGHT = {'.': 1, 's': 1, 'k': 1, 'o': 1, 'm': 2, 'l': 3, 'w': 3, 'a': 4, 'h': 5, 'g': 6}


def near(c, keep):
    return min(keep, key=lambda k: int(np.sum((RGB[k] - RGB[c]) ** 2)))


def tile_from_cols(cells, wts=None):
    """cells: 8x8 de colores MSX (1-15). Devuelve (patrón[8], color[8]) con 2 colores por fila."""
    pat, col = [], []
    for y in range(8):
        row = list(cells[y])
        sc = {}
        for x, c in enumerate(row):
            sc[c] = sc.get(c, 0) + (wts[y][x] if wts else 1)
        keep = sorted(sc, key=lambda c: (-sc[c], c))[:2]
        row = [c if c in keep else near(c, keep) for c in row]
        cs = sorted(set(row), key=lambda c: (c != 1, c))
        if len(cs) == 1:
            if cs[0] == 1:
                pat.append(0); col.append(0x11)
            else:
                pat.append(0xFF); col.append((cs[0] << 4) | 1)
        else:
            bg = 1 if 1 in cs else min(cs, key=lambda c: sum(RGB[c]))
            fg = [c for c in cs if c != bg][0]
            b = 0
            for x, c in enumerate(row):
                if c == fg:
                    b |= 0x80 >> x
            pat.append(b); col.append((fg << 4) | bg)
    return pat, col


def sem_tile(rows, cmap):
    cells = [[cmap.get(ch, 1) for ch in r] for r in rows]
    wts = [[WEIGHT.get(ch, 1) for ch in r] for r in rows]
    return tile_from_cols(cells, wts)


class TileSet:
    def __init__(self, base, cap):
        self.base, self.cap = base, cap
        self.tiles = []          # (pat, col)
        self.index = {}

    def add(self, pc):
        pat, col = pc
        if all(p == 0 for p in pat):
            return 0             # cielo
        key = (tuple(pat), tuple(col))
        if key not in self.index:
            self.index[key] = self.base + len(self.tiles)
            self.tiles.append(key)
            assert len(self.tiles) <= self.cap, f'tileset lleno en {self.base}'
        return self.index[key]

    def pat(self):
        return [b for p, c in self.tiles for b in p]

    def col(self):
        return [b for p, c in self.tiles for b in c]


# ======================================================================= tiles comunes (0-63)
COMMON = TileSet(0, 64)
common_pat = [[0] * 8 for _ in range(64)]
common_col = [[0x11] * 8 for _ in range(64)]
stars = [["........", "........", "...w....", "........", "........", "........", "........", "........"],
         ["........", "........", "........", "........", "........", "......s.", "........", "........"],
         ["........", ".s......", "........", "........", "........", "........", "....s...", "........"]]
for i, r in enumerate(stars):
    p, c = sem_tile(r, {'w': 15, 's': 14})
    common_pat[1 + i], common_col[1 + i] = p, c
# disparos: 4-10 fino (desplazamiento 0..6), 11-17 grueso
for o in range(7):
    thin = ["........"] * 8
    thick = ["........"] * 8
    thin = [("wwwwwww." if y in (o, o + 1) else "........") for y in range(8)]
    thick = [("aaaaaaa." if y in (o, o + 2) else ("wwwwwwww" if y == o + 1 else "........")) for y in range(8)]
    p, c = sem_tile(thin, {'w': 11})
    common_pat[4 + o], common_col[4 + o] = p, c
    p, c = sem_tile(thick, {'w': 15, 'a': 10})
    common_pat[11 + o], common_col[11 + o] = p, c
FONT_CHARS = " 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.:!¡©ÓÍÚÁ"
assert len(FONT_CHARS) <= 46
FONT_BASE = 18
gA = [15, 15, 15, 11, 11, 11, 10, 10]
ACC = {'Ú': 'U', 'Ó': 'O', 'Í': 'I', 'Á': 'A'}
for i, ch in enumerate(FONT_CHARS):
    if ch in ACC:
        base = FONT[ACC[ch]]                       # 7 filas
        body = base[:3] + base[4:]                 # 6 filas (sin la fila central)
        rows = glyph_rows(['...##.', ''] + body)   # tilde, hueco y letra
    else:
        rows = glyph_rows(FONT[ch]) if ch in FONT else glyph_rows([''] * 8)
    pat = [int(''.join('1' if c != '.' else '0' for c in r), 2) for r in rows]
    common_pat[FONT_BASE + i] = pat
    common_col[FONT_BASE + i] = [(g << 4) | 1 for g in gA]


def text(s):
    out = []
    for ch in s.upper():
        if ch not in FONT_CHARS:
            ch = {'É': 'E', 'Á': 'A', 'Ñ': 'N'}.get(ch, ' ')
        out.append(FONT_BASE + FONT_CHARS.index(ch))
    return out


# ======================================================================= tiles de fase (64-127)
def grid16(rows):
    """motivo de 16x16 (o 8xN) -> lista de filas de tiles 8x8"""
    h, w = len(rows), len(rows[0])
    out = []
    for ty in range(0, h, 8):
        line = []
        for tx in range(0, w, 8):
            line.append([r[tx:tx + 8] for r in rows[ty:ty + 8]])
        out.append(line)
    return out


T = {}   # nombre -> filas semánticas (8x8)
# ---------- fase 1: ciudad
T['p1'] = {
    'wall': ["mmmmmmmm", "mkkmmkkm", "mkkmmkkm", "mmmmmmmm", "mmmmmmmm", "mkkmmkkm", "mkkmmkkm", "mmmmmmmm"],
    'lit': ["mmmmmmmm", "maammaam", "maammaam", "mmmmmmmm", "mmmmmmmm", "mkkmmkkm", "mkkmmkkm", "mmmmmmmm"],
    'lit2': ["mmmmmmmm", "mkkmmkkm", "mkkmmkkm", "mmmmmmmm", "mmmmmmmm", "maammaam", "maammaam", "mmmmmmmm"],
    'edge': ["lmmmmmmm"] * 8,
    'edgew': ["lmmmmmmm", "lmmmmkkm", "lmmmmkkm", "lmmmmmmm", "lmmmmmmm", "lmmmmkkm", "lmmmmkkm", "lmmmmmmm"],
    't1': ["........", "......m.", "....mmm.", "..mmmmmm", ".mmmmmmm", "mmmmmmmm", "mkkmmkkm", "mkkmmkkm"],
    't2': ["m.......", "mm......", "mmm...m.", "mmmm.mmm", "mmmmmmmm", "mmmmmmmm", "mkkmmkkm", "mkkmmkkm"],
    't3': ["........", "........", ".m...m..", "mmm.mmm.", "mmmmmmmm", "mmmmmmmm", "maammaam", "maammaam"],
    'tl': ["........", "........", "..mmmmmm", ".lmmmmmm", "lmmmmmmm", "lmmmmmmm", "lmmmmkkm", "lmmmmkkm"],
    'ant': ["....h...", "....l...", "....l...", "...lll..", "....l...", "....l...", ".mmmmmm.", "mmmmmmmm"],
    'gird': ["llllllll", "mlmmmmlm", "mmlmmlmm", "mmmllmmm", "mmlmmlmm", "mlmmmmlm", "llllllll", "........"],
    'chunk': ["mmmmmm..", ".mmmmm..", "..mmm...", "..mm....", "...m....", "...l....", "...l....", "...h...."],
    'rub': ["........", "........", "........", "........", "........", "...m....", "..mmm.m.", "mmmmmmmm"],
}
# ---------- fase 2: flores
FLOWER = ["....aaaaaaaa....", "..aaaaaaaaaaaa..", ".aaaaaaaaaaaaaa.", "aaaaaaaaaaaaaaaa", "aaw.w.w..w.w.waa",
          "aa............aa", "aa............aa", "aa.w.w.ww.w.w.aa", "aaaaaaaaaaaaaaaa", ".aaaaaaaaaaaaaa.",
          "..aaaaaaaaaaaa..", "....aaaaaaaa....", ".......ll.......", ".......ll.......", ".......ll.......", ".......ll......."]
fl = grid16(FLOWER)
T['p2'] = {
    'fl_tl': fl[0][0], 'fl_tr': fl[0][1], 'fl_bl': fl[1][0], 'fl_br': fl[1][1],
    'st_l': [".......l"] * 8, 'st_r': ["l......."] * 8,
    'lf_l': [".......l", ".......l", "....llll", "..llllll", ".lll...l", ".......l", ".......l", ".......l"],
    'lf_r': ["l.......", "l.......", "llll....", "llllll..", "l...lll.", "l.......", "l.......", "l......."],
    'gnd': ["kkkkkkkk"] * 8,
    'gt1': ["........", "........", "........", "......kk", "...kkkkk", ".kkkkkkk", "kkkkkkkk", "kkkkkkkk"],
    'gt2': ["........", "........", "........", "kk......", "kkkkk...", "kkkkkkk.", "kkkkkkkk", "kkkkkkkk"],
    'gt3': ["........", "........", "........", "........", "........", "kkkkkkkk", "kkkkkkkk", "kkkkkkkk"],
    'gst_l': ["kkkkkkkl"] * 8, 'gst_r': ["lkkkkkkk"] * 8,
    'vine': ["...mm...", "...mm...", "....mm..", "....mm..", "...mm...", "...mm...", "..mm....", "..mm...."],
    'pod': ["...mm...", "..aaaa..", ".aaaaaa.", "aaakkaaa", "aaakkaaa", ".aaaaaa.", "..aaaa..", "...aa..."],
    'roof': ["mmmmmmmm", "mmmmmmmm", "llllllll", "........", "........", "........", "........", "........"],
}
# ---------- fase 3: volcán
T['p3'] = {
    'ceil': ["mmmmmmmm", "mmmmmmmm", "mmlmmmlm", "mmmmmmmm", "mmmmmmmm", "mlmmmmmm", "mmmmmlmm", "mmmmmmmm"],
    's1': ["mmmmmmmm", ".mmmmmm.", ".mmmmml.", "..mmml..", "..mmm...", "...ml...", "...m....", "........"],
    's2a': ["mmmmmmmm", "mmmmmmmm", ".mmmmml.", ".mmmmml.", "..mmml..", "..mmml..", "..mmml..", "...mm..."],
    's2b': ["...mm...", "...ml...", "...ml...", "...m....", "...m....", "........", "........", "........"],
    's3': ["mmmmmmmm", "mmmm.mmm", ".mm...mm", ".m.....m", "........", "........", "........", "........"],
    'rt1': ["........", "........", "...mm...", "..mlmm..", ".mlmmmm.", ".mlmmmmm", "mlmmmmmm", "mlmmmmmm"],
    'rt2': ["........", "........", "........", "....mm..", "..mmmmm.", ".mlmmmmm", "mlmmmmmm", "mlmmmmmm"],
    'rock': ["mlmmmmmm", "mlmmmmmm", "mmmmmmlm", "mmmmmmlm", "mlmmmmmm", "mmmmmmmm", "mmmlmmmm", "mmmlmmmm"],
    'lavt': ["........", "..a.....", ".aaa..a.", "hhhhhhhh", "hhhhhhhh", "hhahhhhh", "hhhhhahh", "hhhhhhhh"],
    'lava': ["hhhhhhhh", "hhhhahhh", "hhhhhhhh", "hahhhhhh", "hhhhhhhh", "hhhhhhah", "hhhhhhhh", "hhhhhhhh"],
    'gey': ["...hh...", "...hh...", "..hhhh..", "...hh...", "...hh...", "..hhhh..", "...hh...", "...hh..."],
    'geyt': ["...aa...", "..aaaa..", ".aaaaaa.", "..aaaa..", "...hh...", "...hh...", "...hh...", "...hh..."],
    'vent': ["........", "........", "........", "........", "..kkkk..", ".kkkkkk.", "kkkkkkkk", "kkkkkkkk"],
}
# ---------- fase 4: nexo
T['p4'] = {
    'pan': ["mmmmmmmm", "mmmmmmmm", "mkkkkkkm", "mmmmmmmm", "mmmmmmmm", "mkkkkkkm", "mmmmmmmm", "mmmmmmmm"],
    'lamp': ["mmmmmmmm", "mmmmmmmm", "maaaaaam", "maaaaaam", "mmmmmmmm", "mkkkkkkm", "mmmmmmmm", "mmmmmmmm"],
    'seam': ["mmmmmmmk", "mmmmmmmk", "mkkkkkkk", "mmmmmmmk", "mmmmmmmk", "mkkkkkkk", "mmmmmmmk", "mmmmmmmk"],
    'edgeb': ["mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "llllllll", "........"],
    'edget': ["........", "llllllll", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm"],
    'door': ["..mmlm..", "..mmlm..", "..mmlm..", "..mmlm..", "..mmlm..", "..mmlm..", "..mmlm..", "..mmlm.."],
    'dendb': ["..mmlm..", "..mmlm..", "..mmlm..", "..mmlm..", "..mmlm..", "..hhhh..", "..hhhh..", "........"],
    'dendt': ["........", "..hhhh..", "..hhhh..", "..mmlm..", "..mmlm..", "..mmlm..", "..mmlm..", "..mmlm.."],
}
# ---------- fase 5: necrópolis
SKULL = ["...llllllllll...", "..llllllllllll..", ".llllllllllllll.", ".llllllllllllll.", ".llkkkkllkkkkll.",
         ".llkkkkllkkkkll.", ".llkkkllllkkkll.", ".lllllllllllllll", ".lllllllkklllll.", "..llllllllllll..",
         "...lwlwlwlwlw...", "...llllllllll...", "....l.l..l.l....", "................", "................", "................"]
sk = grid16(SKULL)
RIBS = ["llllllllllllllll", "mmmmmmmmmmmmmmmm", "...l........l...", "..l..........l..", ".l....l..l....l.",
        ".l...l....l...l.", ".l..l......l..l.", "..l.l......l.l..", "...ll.l..l.ll...", "....l.l..l.l....",
        "....l.l..l.l....", ".....l....l.....", ".....l....l.....", "......l..l......", "................", "................"]
rb = grid16(RIBS)
T['p5'] = {
    'sk_tl': sk[0][0], 'sk_tr': sk[0][1], 'sk_bl': sk[1][0], 'sk_br': sk[1][1],
    'rb_tl': rb[0][0], 'rb_tr': rb[0][1], 'rb_bl': rb[1][0], 'rb_br': rb[1][1],
    'beam': ["llllllll", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "llllllll"],
    'col': ["..mlmmm.", "..mlmmm.", "..mlmmm.", "..mlmmm.", "..mlmmm.", "..mlmmm.", "..mlmmm.", "..mlmmm."],
    'cap': ["mmmmmmmm", "mlmmmmmm", ".mlmmmm.", "..mlmmm.", "..mlmmm.", "..mlmmm.", "..mlmmm.", "..mlmmm."],
    'base': ["..mlmmm.", "..mlmmm.", "..mlmmm.", ".mlmmmm.", "mlmmmmmm", "mmmmmmmm", "........", "........"],
    'bone': ["........", ".ll....l", "llllllll", ".ll....l", "........", "........", "........", "........"],
    'floor': ["mmmmmmmm", "mlmmmmml", "mmmmmmmm", "mmmmmmmm", "mmmlmmmm", "mmmmmmmm", "mmmmmmlm", "mmmmmmmm"],
}


def phase_cmap(ph):
    dk, md, lt, acc, haz = MSX_PHASE[ph]
    return {'.': 1, 's': 14, 'k': dk, 'o': 1, 'm': md, 'l': lt, 'w': 15, 'a': acc, 'h': haz, 'g': 8}


# ======================================================================= mapas por columnas
ROWS = 18
SKY = 0


ARENA_COLS = 34                       # columnas finales del mapa que forman la sala del jefe
LINE_TOP = ['llllllll', 'llllllll'] + ['........'] * 6
LINE_BOT = ['........'] * 6 + ['llllllll', 'llllllll']


def build_phase(ph, ncols, seed):
    rnd = random.Random(seed)
    cm = phase_cmap(ph)
    ts = TileSet(64, 64)
    tid = {k: ts.add(sem_tile(v, cm)) for k, v in T[f'p{ph}'].items()}
    tid['ltop'] = ts.add(sem_tile(LINE_TOP, cm))
    tid['lbot'] = ts.add(sem_tile(LINE_BOT, cm))
    cols = []
    ground = []     # fila superior sólida del suelo (para enemigos en superficie)
    ceilr = []
    rstate = {}

    def star(c, r):
        return SKY          # las estrellas se ponen en tiempo de ejecución

    c = 0
    if ph == 1:
        x = 0
        plan = []
        while x < ncols:
            w = rnd.randint(2, 4); h = rnd.randint(3, 6); gap = rnd.randint(0, 2)
            plan.append((x, w, h, rnd.choice(['t1', 't2', 't3', 'ant']), rnd.choice(['wall', 'lit', 'lit2'])))
            x += w + gap
        heights = [0] * (ncols + 8)
        meta = {}
        for (x0, w, h, tt, bt) in plan:
            for i in range(w):
                if x0 + i < len(heights):
                    heights[x0 + i] = h; meta[x0 + i] = (i, w, tt, bt)
        chunks = set(c for c in range(ncols) if heights[c] == 0 and c % 3 == 0)
        for c in range(ncols):
            col = [star(c, r) for r in range(ROWS)]
            col[0] = tid['gird']
            if c in chunks:
                col[1] = tid['chunk']
            h = heights[c]
            if h == 0 and c % 2 == 0:
                col[ROWS - 1] = tid['rub']
            if h:
                i, w, tt, bt = meta[c]
                top = ROWS - h
                if i == 0:
                    col[top] = tid['tl']
                    for r in range(top + 1, ROWS):
                        col[r] = tid['edgew'] if (r % 2) else tid['edge']
                else:
                    col[top] = tid[tt if i == 1 or tt != 'ant' else 't3']
                    for r in range(top + 1, ROWS):
                        col[r] = tid[bt] if r % 2 else tid['wall']
            cols.append(col)
            ground.append(ROWS - h if h else ROWS)
            ceilr.append(2 if c in chunks else 1)
    elif ph == 2:
        flowers = {}
        x = 2
        while x + 1 < ncols - 32:      # ninguna flor cortada por el borde de la arena
            flowers[x] = rnd.randint(3, 6); x += rnd.randint(4, 6)
        vines = set(range(3, ncols, 7))
        for c in range(ncols):
            col = [star(c, r) for r in range(ROWS)]
            col[0] = tid['roof']
            g = ROWS - 2
            col[ROWS - 2] = [tid['gt1'], tid['gt2'], tid['gt3']][c % 3]
            col[ROWS - 1] = tid['gnd']
            gr = ROWS - 2
            for fx, hgt in flowers.items():
                if c in (fx, fx + 1):
                    left = c == fx
                    top = ROWS - 2 - hgt
                    col[top] = tid['fl_tl' if left else 'fl_tr']
                    col[top + 1] = tid['fl_bl' if left else 'fl_br']
                    for r in range(top + 2, ROWS - 2):
                        col[r] = tid['st_l' if left else 'st_r']
                    if hgt > 4:
                        col[top + 3] = tid['lf_l' if left else 'lf_r']
                    col[ROWS - 2] = tid['gst_l' if left else 'gst_r']
                    gr = top
            if c in vines:
                ln = 1 + (c // 7) % 3
                for r in range(1, 1 + ln):
                    col[r] = tid['vine']
                col[1 + ln] = tid['pod']
            cols.append(col)
            ground.append(gr)
            ceilr.append(1)
    elif ph == 3:
        geys = set(range(14, ncols, 23))
        for c in range(ncols):
            col = [star(c, r) for r in range(ROWS)]
            col[0] = tid['ceil']
            kind = ((c * 37) % 100) / 100.0
            if kind < .35:
                col[1] = tid['s1']
            elif kind < .6:
                col[1] = tid['s2a']; col[2] = tid['s2b']
            elif kind < .8:
                col[1] = tid['s3']
            col[ROWS - 1] = tid['lava']
            col[ROWS - 2] = tid['lavt']
            gr = ROWS - 2
            if c in geys:
                col[ROWS - 2] = tid['vent']
                for r in range(ROWS - 9, ROWS - 2):
                    col[r] = tid['gey']
                col[ROWS - 10] = tid['geyt']
            elif (c // 2) % 5 < 3:
                h = 1 + (c // 2) % 3
                col[ROWS - 2 - h] = tid['rt1'] if c % 2 else tid['rt2']
                for r in range(ROWS - 1 - h, ROWS - 1):
                    col[r] = tid['rock']
                gr = ROWS - 2 - h
            cols.append(col)
            ground.append(gr)
            ceilr.append(2)
    elif ph == 4:
        for c in range(ncols):
            col = [star(c, r) for r in range(ROWS)]
            pan = tid['seam'] if c % 4 == 3 else (tid['lamp'] if c % 4 == 1 else tid['pan'])
            col[0] = pan; col[1] = tid['edgeb']
            col[ROWS - 2] = tid['edget']; col[ROWS - 1] = pan
            cols.append(col)
            ground.append(ROWS - 2)
            ceilr.append(2)
        # puertas alternas: desde arriba o desde abajo, nunca cierran el paso
        for k, dc in enumerate(range(10, ncols - 36, 19)):
            col = cols[dc]
            if k % 2 == 0:
                for r in range(2, 6):
                    col[r] = tid['door']
                col[6] = tid['dendb']
                ceilr[dc] = 7
            else:
                for r in range(12, ROWS - 2):
                    col[r] = tid['door']
                col[11] = tid['dendt']
                ground[dc] = 11
    elif ph == 5:
        for c in range(ncols):
            col = [star(c, r) for r in range(ROWS)]
            col[0] = tid['beam']
            left = (c % 2 == 0)
            col[1] = tid['rb_tl' if left else 'rb_tr']
            col[2] = tid['rb_bl' if left else 'rb_br']
            col[ROWS - 1] = tid['floor']
            col[ROWS - 3] = tid['sk_tl' if left else 'sk_tr']
            col[ROWS - 2] = tid['sk_bl' if left else 'sk_br']
            gr = ROWS - 3
            cols.append(col)
            ground.append(gr)
            ceilr.append(3)
        for k, cc in enumerate(range(7, ncols - 4, 11)):
            if k % 2:
                for r in range(3, 6):
                    cols[cc][r] = tid['col']
                cols[cc][6] = tid['base']
                cols[cc][1] = tid['cap']; cols[cc][2] = tid['col']
                ceilr[cc] = 7
            else:
                pair = (cc, cc + 1)
                hgt = 2
                for i, x in enumerate(pair):
                    cols[x][ROWS - 5] = tid['sk_tl' if i == 0 else 'sk_tr']
                    cols[x][ROWS - 4] = tid['sk_bl' if i == 0 else 'sk_br']
                    ground[x] = ROWS - 5
        for x in range(4, ncols, 9):
            if cols[x][ROWS - 4] == SKY:
                cols[x][ROWS - 4] = tid['bone']
    # sala del jefe: al final solo quedan dos líneas (arriba y abajo); el resto, negro
    for c in range(ncols - ARENA_COLS, ncols):
        cols[c] = [tid['ltop']] + [SKY] * (ROWS - 2) + [tid['lbot']]
        ground[c] = ROWS - 1
    return ts, cols, ground, ceilr, tid


def rle_cols(cols):
    uniq, idx = [], {}
    seq = []
    for col in cols:
        k = tuple(col)
        if k not in idx:
            idx[k] = len(uniq); uniq.append(col)
        seq.append(idx[k])
    assert len(uniq) < 255, len(uniq)
    return uniq, seq


# ======================================================================= oleadas
FAM_ID = {'bat': 0, 'wasp': 1, 'wolf': 2, 'scorpion': 3, 'serpent': 4, 'lion': 5, 'flower': 6}
PHASE_FAMS = {1: ['bat', 'wolf', 'scorpion'], 2: ['wasp', 'serpent', 'flower'], 3: ['scorpion', 'wasp', 'serpent'],
              4: ['wolf', 'lion', 'scorpion'], 5: ['lion', 'bat', 'scorpion']}
GROUND_FAMS = {'scorpion', 'flower'}


# amplitud vertical aproximada de cada familia (píxeles por encima / por debajo de la y inicial)
FAM_AMP = {'bat': (16, 16), 'wasp': (16, 16), 'wolf': (0, 0), 'serpent': (20, 20), 'lion': (0, 0)}
# columnas del mundo que cruza cada familia hasta salir por la izquierda (va más deprisa que el scroll)
FAM_SPAN = {'bat': 12, 'wasp': 4, 'wolf': 18, 'serpent': 4, 'lion': 16}


def free_band(cols, c):
    """Filas libres alrededor del centro en la columna c: (primera fila libre, primera fila sólida de abajo)."""
    col = cols[max(0, min(c, len(cols) - 1))]
    mid = 8
    while mid < ROWS and col[mid] != SKY:
        mid += 1
    top = mid
    while top > 0 and col[top - 1] == SKY:
        top -= 1
    bot = mid
    while bot < ROWS and col[bot] == SKY:
        bot += 1
    return top, bot


def band_over(cols, c0, c1):
    top, bot = 0, ROWS
    for c in range(c0, c1 + 1):
        t, b = free_band(cols, c)
        top, bot = max(top, t), min(bot, b)
    return top, bot


def build_waves(ph, ncols, ground, cols, seed):
    """Regla común: ninguna oleada aparece dentro del escenario ni donde no se la pueda alcanzar.
    Los voladores se colocan en la banda libre de toda la pantalla que van a cruzar; los de suelo,
    sobre una superficie despejada por encima."""
    rnd = random.Random(seed * 31)
    out = []
    col = 34
    k = 0
    fams = PHASE_FAMS[ph]
    tries = 0
    while col < ncols - 40:
        fam = fams[k % len(fams)] if (k < 3 and tries == 0) else rnd.choice(fams)
        tries += 1
        if tries > 6:
            col += 1
            tries = 0
            continue
        flags = 1 if k % 4 == 3 else 0
        if fam in GROUND_FAMS and out and out[-1][1] in (FAM_ID['scorpion'], FAM_ID['flower']) and tries < 6:
            continue             # no dos oleadas de suelo seguidas si se puede evitar
        if fam in GROUND_FAMS:
            # superficie plana en las columnas de aparición, con el aire libre encima
            gys = [ground[min(c, len(ground) - 1)] for c in (col, col + 1)]
            gy = min(gys)
            top, bot = free_band(cols, col)
            y = gy * 8 - 16
            if max(gys) != gy or y < 24 or gy != bot or gy - 2 < top:
                continue
            count, gap = 1, 0
        else:
            up, dn = FAM_AMP[fam]
            top, bot = band_over(cols, col - FAM_SPAN[fam], min(ncols - 33, col + 1))
            lo = top * 8 + up + 2
            hi = bot * 8 - 16 - dn - 2
            if hi < lo:
                continue
            if fam == 'lion':
                count, gap = 1, 0
            elif fam == 'wolf':
                count, gap = 3, 14
            else:
                count, gap = rnd.choice([(3, 16), (4, 14), (5, 12)])
            y = rnd.randint(lo, hi)
        out.append((col, FAM_ID[fam], y, count, gap, flags))
        tries = 0
        k += 1
        col += rnd.randint(9, 15) if ph < 4 else rnd.randint(8, 13)
    return out


# ======================================================================= jefes
def boss_cmap(acc):
    return {'.': 1, 's': 1, 'k': 4, 'o': 1, 'm': 14, 'l': 15, 'w': 15, 'a': acc, 'h': 9, 'g': 8}


def sem_to_cells(arr, cmap):
    h, w = arr.shape
    out = []
    for ty in range(0, h, 8):
        row = []
        for tx in range(0, w, 8):
            blk = arr[ty:ty + 8, tx:tx + 8]
            rows = [''.join(art.CODES[v] for v in blk[y]) for y in range(8)]
            row.append(sem_tile(rows, cmap))
        out.append(row)
    return out


# Jefes: dibujos de 1 bit de neutral/arte (núcleo 112x56 y león 112x112), sin animación.
# Los estados se ven con color por zonas (zona, fila0, fila1, col0, col1; relativas al jefe).
ARTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'neutral', 'arte')
GATE_TILE = [0x7E, 0xFF, 0xDB, 0xFF, 0xFF, 0xDB, 0xFF, 0x7E]
GATE_COLS = {1: [5, 7], 2: [3, 5, 7], 3: [1, 3, 5, 7], 4: [1, 3, 5, 7]}   # de izquierda a derecha
CEN_ZONES = [(1, 2, 4, 8, 9), (2, 3, 3, 0, 7)]                          # núcleo, compuertas
TIT_ZONES = [(1, 5, 6, 3, 4), (2, 9, 10, 1, 4), (3, 0, 1, 8, 10), (4, 12, 13, 9, 11)]  # ojo, boca, emisores
TIT_SHIFT = 3                       # el león trae 3 píxeles vacíos a la derecha: se pega al borde


def png_cells(name, shift_x=0):
    """Dibujo de 1 bit -> (celdas de 8 bytes fila a fila, ancho, alto en celdas)."""
    from PIL import Image
    a = (np.array(Image.open(os.path.join(ARTE, name)).convert('L')) > 127).astype(int)
    if shift_x:
        a = np.concatenate([np.zeros((a.shape[0], shift_x), int), a[:, :-shift_x]], axis=1)
    h, w = a.shape
    cells = []
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            cells.append([int(''.join(str(v) for v in a[ty + y, tx:tx + 8]), 2) for y in range(8)])
    return cells, w // 8, h // 8


def zone_of(zones, r, c):
    for z, r0, r1, c0, c1 in zones:
        if r0 <= r <= r1 and c0 <= c <= c1:
            return z
    return 0


class ZTiles(TileSet):
    """Tiles de jefe: los de cada zona de color no se comparten con los de otra (se recolorean)."""
    def add_z(self, pat, colour, zone):
        if not any(pat):
            return 0
        key = (tuple(pat), tuple([colour] * 8), zone)
        if key not in self.index:
            self.index[key] = self.base + len(self.tiles)
            self.tiles.append(key[:2])
            assert len(self.tiles) <= self.cap, 'tileset de jefe lleno'
        return self.index[key]


CEN_ZCOL = {0: 0xB1, 1: 0x61, 2: 0xF1}               # casco (librea 11, se recolorea), núcleo, compuertas
TIT_ZCOL = {0: 0xF1, 1: 0x61, 2: 0xF1, 3: 0x71, 4: 0x71}


def build_centinela():
    ts = ZTiles(128, 128)
    cells, cw, ch = png_cells('core_112x56_1bit.png')
    base = []
    for i, c in enumerate(cells):
        z = zone_of(CEN_ZONES, i // cw, i % cw)
        base.append(ts.add_z(c, CEN_ZCOL[z], z))
    gate = ts.add_z(GATE_TILE, CEN_ZCOL[2], 2)
    chan = BOSS_GEO['CEN_CH0'] * cw
    data = {}
    for mk in range(1, 5):
        m = list(base)
        for c in GATE_COLS[mk]:
            m[chan + c] = gate
        gds = [[(chan + c, base[chan + c])] for c in GATE_COLS[mk]]
        data[mk] = (m, [], [], gds, GATE_COLS[mk])
    # tiles a recolorear: zona 1 (núcleo), en los tres tercios
    fx = {1: [t for t in sorted(set(base[i] for i in range(len(base)) if zone_of(CEN_ZONES, i // cw, i % cw) == 1)) if t]}
    return ts, data, fx


def build_titanio():
    banks = [ZTiles(128, 128) for _ in range(3)]
    cells, tw, th = png_cells('leon_112x112_1bit.png', shift_x=TIT_SHIFT)
    row0 = BOSS_GEO['TIT_ROW']
    base = []
    fx = {1: [], 2: [], 3: [], 4: []}
    for i, c in enumerate(cells):
        r, cc = i // tw, i % tw
        bank = (r + row0 + 3) // 8         # tercio de Screen 2 de esa fila
        z = zone_of(TIT_ZONES, r, cc)
        t = banks[bank].add_z(c, TIT_ZCOL[z], z)
        base.append(t)
        if z and t and (bank, t) not in fx[z]:
            fx[z].append((bank, t))
    return banks, base, fx


# ======================================================================= sprites
def spr_bytes(rows):
    rows = [r.ljust(16, '.')[:16] for r in rows] + ['.' * 16] * (16 - len(rows))
    out = []
    for half in (0, 8):
        for y in range(16):
            b = 0
            for x in range(8):
                if rows[y][half + x] in 'mlwa':
                    b |= 0x80 >> x
            out.append(b)
    return out


def explosion(k):
    g = [['.'] * 16 for _ in range(16)]
    import math
    for a in range(0, 360, 30 if k < 2 else 20):
        r = [3, 6, 7][k]
        for rr in range(r - (2 if k < 2 else 0), r + 1):
            x = int(round(7.5 + rr * math.cos(math.radians(a + k * 10))))
            y = int(round(7.5 + rr * math.sin(math.radians(a + k * 10))))
            if 0 <= x < 16 and 0 <= y < 16:
                g[y][x] = 'w'
    if k == 0:
        for y in range(5, 11):
            for x in range(5, 11):
                g[y][x] = 'w'
    return [''.join(r) for r in g]


SPRITES = [  # nombre, filas. En MSX el robot es solo el cuerpo (piernas fijas); la llama va en otro sprite de color
    ('ROBOT_RA', SPR.H['robot_body']), ('ROBOT_RB', SPR.H['robot_body']),
    ('ROBOT_LA', [r[::-1] for r in SPR.H['robot_body']]), ('ROBOT_LB', [r[::-1] for r in SPR.H['robot_body']]),
]
for _k in (1, 2, 3):
    SPRITES.append((f'FLAME{_k}', [r + '........' for r in SPR.H[f'flame{_k}']]))
for _k in (1, 2, 3):
    SPRITES.append((f'FLAMEL{_k}', [r[::-1] + '........' for r in SPR.H[f'flame{_k}']]))
for f in ('bat', 'wasp', 'wolf', 'scorpion', 'serpent', 'lion', 'flower'):
    SPRITES += [(f.upper() + '_A', SPR.H[f + '_a']), (f.upper() + '_B', SPR.H[f + '_b'])]
SPRITES += [('EBULLET', [r + '........' for r in SPR.H['ebullet']]),
            ('CAPP', [r + '........' for r in SPR.H['capP']]),
            ('CAPS', [r + '........' for r in SPR.H['capS']]),
            ('EXPL0', explosion(0)), ('EXPL1', explosion(1)), ('EXPL2', explosion(2)),
            ('MISF', [r + '........' for r in SPR.H['misF']]),
            ('MISD', [r + '........' for r in SPR.H['misD']]),
            ('MISFL', [r[::-1] + '........' for r in SPR.H['misF']]),
            ('MISDL', [r[::-1] + '........' for r in SPR.H['misD']])]


# ======================================================================= logotipo del título
def logo_tiles():
    """'UNIDAD ZERO' con la fuente a 2x, degradado por filas; tiles en 64-127."""
    ts = TileSet(64, 64)
    word_rows = []
    for word in ('UNIDAD', 'ZERO'):
        bits = [[0] * (len(word) * 16) for _ in range(16)]
        for i, ch in enumerate(word):
            rows = glyph_rows(FONT[ch])
            for y in range(8):
                for x in range(8):
                    if rows[y][x] != '.':
                        for dy in (0, 1):
                            for dx in (0, 1):
                                bits[y * 2 + dy][i * 16 + x * 2 + dx] = 1
        grad = [15, 15, 7, 7, 7, 5, 5, 5, 4, 4, 5, 5, 7, 7, 15, 15]
        names = []
        for ty in range(2):
            line = []
            for tx in range(len(word) * 2):
                cells = [[(grad[ty * 8 + y] if bits[ty * 8 + y][tx * 8 + x] else 1) for x in range(8)] for y in range(8)]
                line.append(ts.add(tile_from_cols(cells)))
            names.append(line)
        word_rows.append(names)
    return ts, word_rows


# ======================================================================= textos
STR = [
    ('title1', 'LA ÚLTIMA MISIÓN'), ('press', 'PULSA DISPARO'), ('copy', '© 2026 TONY C. WARE'),
    ('normal', '  NORMAL  '), ('expert', '  EXPERTO '), ('diff', '< DIFICULTAD >'),
    ('ctrl1', 'CURSORES O JOYSTICK: MOVER'),
    ('fd', 'FUEGO DERECHA'), ('fd1', 'ESPACIO O BOTÓN 1'),
    ('fi', 'FUEGO IZQUIERDA'), ('fi1', 'M O BOTÓN 2'), ('puntos', 'PUNTOS'),
    ('ctrl4', 'ESC: PAUSA'),
    ('h_pts', '1UP'), ('h_hi', 'HI'), ('h_vid', 'VIDAS'), ('h_arma', 'ARMA'), ('h_fase', 'FASE'),
    ('warn', '¡ALERTA!'), ('clear', 'FASE SUPERADA'), ('gameover', 'GAME OVER'), ('pause', 'PAUSA'), ('nopause', '     '),
    ('ready', 'FASE  '), ('blank16', '                '),
    ('cen', 'CENTINELA MK'), ('tit', 'TITANIO ALFA'),
    ('v1', '¡VICTORIA!'), ('v2', 'TITANIO ALFA HA CAÍDO.'), ('v3', 'NEXO V VUELVE A SER LIBRE'),
    ('v4', 'Y SOV XII PAGA LA RECOMPENSA.'), ('v5', 'GRACIAS POR JUGAR'),
    ('ph1', 'CIUDAD EN RUINAS'), ('ph2', 'FLORES CARNÍVORAS'), ('ph3', 'INTERIOR DE VOLCÁN'),
    ('ph4', 'PASILLO DEL NEXO'), ('ph5', 'TRONO DE SOV XII'),
    ('mk1', 'I  '), ('mk2', 'II '), ('mk3', 'III'), ('mk4', 'IV '),
]

NCOLS = {1: 300, 2: 300, 3: 300, 4: 300, 5: 280}


BOSS_GEO = dict(CEN_W=14, CEN_H=7, CEN_ROW0=5, CEN_STOP=18, CEN_AIM=3, CEN_RMIN=1, CEN_RMAX=10,
                CEN_LY0=10, CEN_LY1=38, CEN_TY0=0, CEN_TY1=44, CEN_TX=64, CEN_CY=24, CEN_CX=66,
                CEN_CH0=3, CEN_CH1=3, CORE_COL=8, CEN_WY0=10, CEN_WY1=38,
                TIT_W=14, TIT_H=14, TIT_ROW=2, TIT_STOP=18, TIT_FX=8, TIT_FY=88, TIT_EY0=18, TIT_EY1=116,
                TIT_EX=72, TIT_RX=16, TIT_EYE0=5, TIT_EYE1=6, TIT_EYEC=6, TIT_EMC0=6, TIT_EMC1=12,
                TIT_EM0R0=0, TIT_EM0R1=1, TIT_EM1R0=13, TIT_EM1R1=13, TIT_WALLC=12)


def write_boss_geo(path, geo, who):
    """Geometría de los jefes para el núcleo (se incluye antes que src/core)."""
    with open(path, 'w') as f:
        f.write(f'; generado por {who} - geometría de los jefes\n')
        for k, v in geo.items():
            f.write(f'{k:<12}equ {v}\n')
        f.write(f'{"ARENA_COLS":<12}equ {ARENA_COLS}\n')


def main():
    write_boss_geo(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'boss_geo.inc'), BOSS_GEO, 'tools/uz_data.py')
    emit('; generado por tools/uz_data.py - no editar')
    emit(f'FONT_BASE equ {FONT_BASE}')
    emit('T_SHOT_THIN equ 4')
    emit('T_SHOT_THICK equ 11')
    dbs('common_pat', [b for t in common_pat for b in t])
    dbs('common_col', [b for t in common_col for b in t])
    # ---- fases
    stats = {}
    for ph in range(1, 6):
        ts, cols, ground, ceilr, tid = build_phase(ph, NCOLS[ph], 100 + ph)
        uniq, rle = rle_cols(cols)
        waves = build_waves(ph, NCOLS[ph], ground, cols, ph)
        emit(f'PH{ph}_NT equ {len(ts.tiles)}')
        emit(f'PH{ph}_LEN equ {NCOLS[ph]}')
        dbs(f'ph{ph}_pat', ts.pat())
        dbs(f'ph{ph}_col', ts.col())
        dbs(f'ph{ph}_cols', [b for c in uniq for b in c])
        dbs(f'ph{ph}_map', rle)
        wb = []
        for (c, f, y, n, g, fl) in waves:
            wb += [c & 255, c >> 8, f, y, n, g, fl]
        wb += [0xFF, 0xFF]
        dbs(f'ph{ph}_waves', wb)
        if ph == 3:
            emit(f'T_GEY equ {tid["gey"]}')
            emit(f'T_GEYT equ {tid["geyt"]}')
        stats[ph] = (len(ts.tiles), len(uniq), len(rle), len(waves))
    emit('phase_tab:')
    for ph in range(1, 6):
        emit(f'  dw ph{ph}_pat,ph{ph}_col,ph{ph}_cols,ph{ph}_map,ph{ph}_waves,PH{ph}_LEN')
        emit(f'  db PH{ph}_NT,0')
    # ---- sprites
    sp = []
    for k, (nm, rows) in enumerate(SPRITES):
        emit(f'SP_{nm} equ {k * 4}')
        sp += spr_bytes(rows)
    emit(f'SPR_COUNT equ {len(SPRITES)}')
    dbs('spr_pat', sp)
    for f in ('robot', 'bat', 'wasp', 'wolf', 'scorpion', 'serpent', 'lion', 'flower'):
        emit(f'COL_{f.upper()} equ {FAMILY[f][2]}')
    # ---- Centinela
    cts, cdata, cfx = build_centinela()
    emit(f'CEN_NT equ {len(cts.tiles)}')
    dbs('cen_pat', cts.pat())
    dbs('cen_col', cts.col())
    for mk, (base, cd, cc, gds, gcols) in cdata.items():
        dbs(f'cen{mk}_map', base)
        dbs(f'cen{mk}_open', [0])
        dbs(f'cen{mk}_shut', [0])
        for g, d in enumerate(gds):
            dbs(f'cen{mk}_g{g}', [len(d)] + [b for i, t in d for b in (i, t)])
        emit(f'cen{mk}_gates: dw ' + ','.join(f'cen{mk}_g{g}' for g in range(len(gds))))
        dbs(f'cen{mk}_gc', gcols + [0] * (4 - len(gcols)))
    emit('cen_tab: dw ' + ','.join(f'cen{mk}_map,cen{mk}_open,cen{mk}_shut,cen{mk}_gates,cen{mk}_gc' for mk in range(1, 5)))
    # tabla de recoloreado: por zona, nº de direcciones de la tabla de color y las direcciones
    emit('cen_fxt:')
    for z in (1,):
        ad = [0x2000 + b * 0x800 + t * 8 for b in range(3) for t in cfx[z]]
        emit(f'  db {len(ad)}')
        if ad:
            emit('  dw ' + ','.join(str(x) for x in ad))
    emit('  db 0FFh')
    # ---- Titanio
    tbanks, tbase, tfx = build_titanio()
    for b in range(3):
        emit(f'TIT_NT{b} equ {len(tbanks[b].tiles)}')
        dbs(f'tit_pat{b}', tbanks[b].pat())
        dbs(f'tit_col{b}', tbanks[b].col())
    dbs('tit_map', tbase)
    for k in ('eye', 'jaw', 'em0', 'em1'):
        dbs(f'tit_{k}_on', [0])
        dbs(f'tit_{k}_off', [0])
    emit('tit_fxt:')
    for z in (1, 2, 3, 4):
        ad = [0x2000 + b * 0x800 + t * 8 for b, t in tfx[z]]
        emit(f'  db {len(ad)}')
        if ad:
            emit('  dw ' + ','.join(str(x) for x in ad))
    emit('  db 0FFh')
    print('MSX: centinela', len(cts.tiles), 'tiles; titanio por tercio', [len(t.tiles) for t in tbanks])
    # ---- logotipo
    lts, lrows = logo_tiles()
    emit(f'LOGO_NT equ {len(lts.tiles)}')
    dbs('logo_pat', lts.pat())
    dbs('logo_col', lts.col())
    for w, names in enumerate(lrows):
        emit(f'LOGO{w}_W equ {len(names[0])}')
        dbs(f'logo{w}_map', [t for row in names for t in row])
    # ---- glifos rojos para el récord del título (tiles tras el logotipo)
    red_chars = ' 0123456789HI'
    red_base = 64 + len(lts.tiles)
    gR = [9, 9, 9, 8, 8, 8, 6, 6]
    rp, rc = [], []
    for ch in red_chars:
        i = FONT_CHARS.index(ch)
        rp += common_pat[FONT_BASE + i]
        rc += [(g << 4) | 1 for g in gR]
    emit(f'RED_BASE equ {red_base}')
    emit(f'RED_NT equ {len(red_chars)}')
    emit(f'RED_DIGIT0 equ {red_base + 1}')
    dbs('red_pat', rp)
    dbs('red_col', rc)
    dbs('str_hi_red', [red_base + red_chars.index(c) for c in 'HI '] + [0xFF])
    assert red_base + len(red_chars) <= 128
    # ---- textos
    for k, s in STR:
        assert len(s) <= 30, f'texto demasiado largo: {s}'
        dbs(f'str_{k}', text(s) + [0xFF])
    emit('phase_names: dw str_ph1,str_ph2,str_ph3,str_ph4,str_ph5')
    emit('mk_names: dw str_mk1,str_mk2,str_mk3,str_mk4')
    open(os.path.join(ROOT, 'src', 'data.inc'), 'w').write('\n'.join(OUT) + '\n')
    print('fases (tiles, columnas, bytes rle, oleadas):', stats)
    print('centinela tiles', len(cts.tiles), ' titanio por banco', [len(b.tiles) for b in tbanks], ' logo', len(lts.tiles))


if __name__ == '__main__':
    main()
