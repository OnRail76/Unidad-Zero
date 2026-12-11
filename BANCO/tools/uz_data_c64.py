#!/usr/bin/env python3
"""Unidad Zero Commodore 64: genera los datos del C64 desde el formato neutro.

Pantalla en modo de caracteres multicolor: cada tile de 8x8 del MSX es un carácter (4 píxeles dobles
por fila, 4 colores: fondo negro, $D022 y $D023 de la fase y uno propio de 0-7 en la RAM de color).
Los textos, estrellas y disparos van en alta resolución (un color propio). Sprites multicolor por
hardware (24x21): $D025 gris, $D026 blanco y el color de la familia en cada sprite.
Mapas, oleadas, textos y geometría de los jefes son los mismos que en MSX/Spectrum/CPC.

Salida: src/c64_data.inc (y src/c64_music.inc desde tools/uz_sid.py).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'neutral'))
import numpy as np
import uz_data as U
import sprites as SPR
import palettes as P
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

RGB = {k: np.array(v[1], float) for k, v in P.C64.items()}
WEIGHT = U.WEIGHT


def nearest(c, keep):
    return min(keep, key=lambda k: float(np.sum((RGB[k] - RGB[c]) ** 2)))


def half(row8, w=WEIGHT):
    out = []
    for x in range(0, len(row8), 2):
        a, b = row8[x], row8[x + 1]
        out.append(a if w.get(a, 1) >= w.get(b, 1) else b)
    return ''.join(out)


# ------------------------------------------------------------------ caracteres
def mc_char(px4, d022, d023):
    """8 filas de 4 colores C64 (None = fondo) -> (8 bytes, color RAM). Fondo, $D022, $D023 y un local 0-7."""
    cnt = {}
    for r in px4:
        for c in r:
            if c is not None and c not in (d022, d023):
                cnt[c] = cnt.get(c, 0) + 1
    loc = None
    if cnt:
        cand = sorted(cnt, key=lambda c: -cnt[c])
        loc = next((c for c in cand if c < 8), None)
        if loc is None:
            loc = nearest(cand[0], list(range(1, 8)))
    keep = [d022, d023] + ([loc] if loc is not None else [])
    out = []
    for r in px4:
        b = 0
        for x, c in enumerate(r):
            if c is None:
                v = 0
            else:
                if c not in keep:
                    c = nearest(c, keep + [0]) if c != 0 else 0
                v = 0 if c == 0 else (1 if c == d022 else 2 if c == d023 else 3)
            b |= v << (6 - 2 * x)
        out.append(b)
    return out, 8 | (loc if loc is not None else 1)


def hr_char(rows_bits, colour):
    return list(rows_bits), colour & 7


def phase_cols(ph):
    d022, d023, lt, acc, haz = P.C64_PHASE[ph]
    return d022, d023, {'.': None, 's': None, 'k': d022, 'o': d022, 'm': d023, 'l': lt, 'a': acc, 'h': haz,
                        'w': 1, 'g': 2}


def sem_char(rows, ph):
    d022, d023, cm = phase_cols(ph)
    px4 = [[cm.get(c) for c in half(r)] for r in rows]
    return mc_char(px4, d022, d023)


class Chars:
    def __init__(self, base, cap):
        self.base, self.cap, self.chars, self.idx = base, cap, [], {}

    def add(self, ch, key_extra=None):
        pat, col = ch
        if not any(pat):
            return 0
        k = (tuple(pat), col, key_extra)
        if k not in self.idx:
            self.idx[k] = self.base + len(self.chars)
            self.chars.append((list(pat), col))
            assert len(self.chars) <= self.cap, f'juego de caracteres lleno en {self.base}'
        return self.idx[k]

    def pat(self):
        return [b for p, c in self.chars for b in p]

    def col(self):
        return [c for p, c in self.chars]


# comunes 0-63: estrellas, disparos (alta resolución) y fuente
common = [([0] * 8, 1) for _ in range(64)]
for i, (r, c) in enumerate([(U.stars[0], 1), (U.stars[1], 3), (U.stars[2], 6)]):
    common[1 + i] = ([int(''.join('1' if ch != '.' else '0' for ch in row), 2) for row in r], c)
for o in range(7):
    thin = [(0xFE if y in (o, o + 1) else 0) for y in range(8)]
    thick = [(0xFE if y in (o, o + 2) else (0xFF if y == o + 1 else 0)) for y in range(8)]
    common[4 + o] = (thin, 7)
    common[11 + o] = (thick, 1)
for i, ch in enumerate(U.FONT_CHARS):
    pat = U.common_pat[U.FONT_BASE + i]
    common[U.FONT_BASE + i] = (pat, 7)


# ------------------------------------------------------------------ sprites multicolor
SPR_D025 = 11      # gris oscuro: contornos y sombras
SPR_D026 = 1       # blanco
SPR_CLASS = {'.': 0, 'o': 1, 'k': 1, 'm': 1, 's': 1, 'l': 3, 'w': 3, 'a': 2, 'g': 2, 'h': 2}
FAM_OF = {'ROBOT': 'robot', 'FLAME': 'robot', 'BAT': 'bat', 'WASP': 'wasp', 'WOLF': 'wolf', 'SCORPION': 'scorpion',
          'SERPENT': 'serpent', 'LION': 'lion', 'FLOWER': 'flower'}


def spr64(rows, explode=False):
    rows = [r.ljust(16, '.')[:16] for r in rows] + ['.' * 16] * (16 - len(rows))
    out = []
    for y in range(21):
        if y < 16:
            r = half(rows[y])
            bits = []
            for c in r:
                v = SPR_CLASS.get(c, 3)
                if explode and v:
                    v = 2
                bits.append(v)
            b0 = sum(bits[i] << (6 - 2 * i) for i in range(4))
            b1 = sum(bits[4 + i] << (6 - 2 * i) for i in range(4))
            out += [b0, b1, 0]
        else:
            out += [0, 0, 0]
    return out + [0]


MASK = []                     # sprite de alta resolución: 8 columnas a la izquierda, negro (tapa los bordes)
for y in range(21):
    MASK += [0xFF, 0, 0]
MASK += [0]


# ------------------------------------------------------------------ jefes
def boss_mc(name, cw, chh, zone_of, ramp_of, shift_x=0):
    """Como en el CPC: densidad del trama -> tonos por zona; aquí en caracteres multicolor."""
    from PIL import Image
    a = (np.array(Image.open(os.path.join(U.ARTE, name)).convert('L')) > 127).astype(float)
    if shift_x:
        a = np.concatenate([np.zeros((a.shape[0], shift_x)), a[:, :-shift_x]], axis=1)
    h, w = a.shape
    pad = np.pad(a, ((1, 1), (0, 0)))
    cells = []
    for r in range(chh):
        for c in range(cw):
            z = zone_of(r, c)
            ramp, d022, d023 = ramp_of(z, r, c)
            px4 = []
            for y in range(8):
                yy = r * 8 + y
                row = []
                for x in range(4):
                    xx = c * 4 + x
                    blk = pad[yy:yy + 3, 2 * xx:2 * xx + 2]
                    d = (blk[1].sum() * 2 + blk[0].sum() + blk[2].sum()) / 8.0
                    on = a[yy, 2 * xx:2 * xx + 2].any()
                    if not on and d < 0.3:
                        row.append(None); continue
                    k = 0 if d < 0.3 else (1 if d < 0.45 else (2 if d < 0.8 else 3))
                    above = 0
                    if yy:
                        pb = pad[yy - 1:yy + 2, 2 * xx:2 * xx + 2]
                        above = (pb[1].sum() * 2 + pb[0].sum() + pb[2].sum()) / 8.0
                    col = ramp[4] if (k == 3 and above < 0.3 and len(ramp) > 4) else ramp[k]
                    row.append(col)
                px4.append(row)
            cells.append((mc_char(px4, d022, d023), z))
    return cells


CEN_D022, CEN_D023 = 6, 12          # casco: azul y gris
LIVERY = [7, 4, 5, 3]               # Mk I amarillo, II púrpura, III verde, IV cian (color local)
TIT_D022, TIT_D023 = 8, 12          # melena naranja, cara gris


def cen_cells():
    def zone_of(r, c):
        return U.zone_of(U.CEN_ZONES, r, c)
    def ramp_of(z, r, c):
        if z == 1:
            return [CEN_D022, CEN_D022, 2, 2, 1], CEN_D022, CEN_D023
        return [CEN_D022, CEN_D023, 7, 7, 1], CEN_D022, CEN_D023     # el 7 es la librea (se cambia por Mk)
    return boss_mc('core_112x56_1bit.png', 14, 7, zone_of, ramp_of)


def tit_cells():
    def zone_of(r, c):
        return U.zone_of(U.TIT_ZONES, r, c)
    def ramp_of(z, r, c):
        if z == 1:
            return [TIT_D023, 2, 2, 2, 2], TIT_D022, TIT_D023                 # ojo
        if z == 2:
            return [TIT_D023, TIT_D023, 1, 1, 1], TIT_D022, TIT_D023          # boca
        if z in (3, 4):
            return [TIT_D023, TIT_D023, 3, 3, 1], TIT_D022, TIT_D023          # emisores
        if c >= 8 or r <= 2:
            return [TIT_D022, TIT_D022, 7, 7, 1], TIT_D022, TIT_D023          # melena
        return [6, TIT_D023, 3, 3, 1], TIT_D022, TIT_D023                     # cara
    return boss_mc('leon_112x112_1bit.png', 14, 14, zone_of, ramp_of, shift_x=U.TIT_SHIFT)


def gate_char():
    px4 = []
    for y, b in enumerate(U.GATE_TILE):
        bits = [(b >> (7 - x)) & 1 for x in range(8)]
        r = []
        for i in range(4):
            on = bits[2 * i] or bits[2 * i + 1]
            edge = y in (0, 7) or i in (0, 3)
            r.append((CEN_D023 if edge else 7) if on else None)
        px4.append(r)
    return mc_char(px4, CEN_D022, CEN_D023)


def logo_chars():
    """'UNIDAD ZERO' a 2x en alta resolución; color por fila de caracteres."""
    ch = Chars(64, 64)
    rows_out = []
    for word, cols in (('UNIDAD', (1, 3)), ('ZERO', (7, 2))):
        bits = [[0] * (len(word) * 16) for _ in range(16)]
        for i, c in enumerate(word):
            g = glyph_rows(FONT[c])
            for y in range(8):
                for x in range(8):
                    if g[y][x] != '.':
                        for dy in (0, 1):
                            for dx in (0, 1):
                                bits[y * 2 + dy][i * 16 + x * 2 + dx] = 1
        names = []
        for ty in range(2):
            line = []
            for tx in range(len(word) * 2):
                pat = [int(''.join(str(bits[ty * 8 + y][tx * 8 + x]) for x in range(8)), 2) for y in range(8)]
                line.append(ch.add((pat, cols[ty])))
            names.append(line)
        rows_out.append(names)
    return ch, rows_out


def main():
    emit('; generado por tools/uz_data_c64.py - no editar')
    emit(f'FONT_BASE equ {U.FONT_BASE}')
    emit('T_SHOT_THIN equ 4')
    emit('T_SHOT_THICK equ 11')
    emit(f'SPR_D025 equ {SPR_D025}')
    emit(f'SPR_D026 equ {SPR_D026}')
    dbs('chr_common', [b for p, c in common for b in p])
    dbs('col_common', [c for p, c in common])
    emit('phase_regs:')                         # $D022, $D023 por fase
    for ph in range(1, 6):
        emit('  db %d,%d' % P.C64_PHASE[ph][:2])
    stats = {}
    for ph in range(1, 6):
        ts, cols, ground, ceilr, tid = U.build_phase(ph, U.NCOLS[ph], 100 + ph)
        waves = U.build_waves(ph, U.NCOLS[ph], ground, cols, ph)
        n = len(ts.tiles)
        chars = [([0] * 8, 9)] * n
        for name, rows in U.T[f'p{ph}'].items():
            i = tid[name]
            if i:
                chars[i - 64] = sem_char(rows, ph)
        lt = P.C64_PHASE[ph][2]
        for key, rows in (('ltop', U.LINE_TOP), ('lbot', U.LINE_BOT)):
            chars[tid[key] - 64] = mc_char([[lt if c == 'l' else None for c in half(r)] for r in rows], *P.C64_PHASE[ph][:2])
        uniq, seq = U.rle_cols(cols)
        emit(f'PH{ph}_NT equ {n}')
        emit(f'PH{ph}_LEN equ {U.NCOLS[ph]}')
        dbs(f'ph{ph}_chr', [b for p, c in chars for b in p])
        dbs(f'ph{ph}_tcol', [c for p, c in chars])
        dbs(f'ph{ph}_cols', [b for c in uniq for b in c])
        dbs(f'ph{ph}_map', seq)
        wb = []
        for (c, f, y, nn, g, flg) in waves:
            wb += [c & 255, c >> 8, f, y, nn, g, flg]
        dbs(f'ph{ph}_waves', wb + [0xFF, 0xFF])
        if ph == 3:
            emit(f'T_GEY equ {tid["gey"]}')
            emit(f'T_GEYT equ {tid["geyt"]}')
        stats[ph] = (n, len(uniq), len(seq), len(waves))
    emit('phase_tab:')
    for ph in range(1, 6):
        emit(f'  dw ph{ph}_chr,ph{ph}_tcol,ph{ph}_cols,ph{ph}_map,ph{ph}_waves,PH{ph}_LEN')
        emit(f'  db PH{ph}_NT,0')
    # ---- sprites
    frames = []
    for k, (nm, rows) in enumerate(U.SPRITES):
        emit(f'SP_{nm} equ {k * 4}')
        frames.append(spr64(rows, explode=nm.startswith('EXPL')))
    emit(f'SPR_COUNT equ {len(U.SPRITES)}')
    emit(f'SPF_MASK equ {len(U.SPRITES)}')
    frames.append(MASK)
    dbs('spr_data', [b for f in frames for b in f], 32)
    emit(f'SPR_FRAMES equ {len(frames)}')
    for f in ('robot', 'bat', 'wasp', 'wolf', 'scorpion', 'serpent', 'lion', 'flower'):
        emit(f'C64_{f.upper()} equ {P.FAMILY[f][1]}')
        emit(f'COL_{f.upper()} equ {16 + P.FAMILY[f][1]}')     # +16: ya es color del C64 (ver spr_conv)
    # ---- Centinela: caracteres 128+, mapas por Mk (la librea es el color local: tabla de color por Mk)
    G = U.BOSS_GEO
    cch = Chars(128, 127)
    cells = cen_cells()
    base = [cch.add(c, z) for c, z in cells]
    gate = cch.add(gate_char(), 2)
    zone = {}
    for (c, z), t in zip(cells, base):
        if t: zone[t] = z
    zone[gate] = 2
    emit(f'CEN_NT equ {len(cch.chars)}')
    dbs('cen_chr', cch.pat())
    for mk in range(1, 5):
        tc = []
        for t, (p, col) in enumerate(cch.chars):
            tid_ = 128 + t
            z = zone.get(tid_, 0)
            if z == 0 and (col & 7) == 7:
                col = 8 | LIVERY[mk - 1]
            tc.append(col)
        dbs(f'cen{mk}_tcol', tc)
    dbs('cen_zone', [zone.get(128 + t, 0) for t in range(len(cch.chars))])
    cw = 14
    chan = G['CEN_CH0'] * cw
    for mk in range(1, 5):
        m = list(base)
        for c in U.GATE_COLS[mk]:
            m[chan + c] = gate
        dbs(f'cen{mk}_map', m)
        dbs(f'cen{mk}_open', [0])
        dbs(f'cen{mk}_shut', [0])
        for g, c in enumerate(U.GATE_COLS[mk]):
            dbs(f'cen{mk}_g{g}', [1, chan + c, base[chan + c]])
        emit(f'cen{mk}_gates: dw ' + ','.join(f'cen{mk}_g{g}' for g in range(len(U.GATE_COLS[mk]))))
        dbs(f'cen{mk}_gc', U.GATE_COLS[mk] + [0] * (4 - len(U.GATE_COLS[mk])))
    emit('cen_tab: dw ' + ','.join(f'cen{mk}_map,cen{mk}_open,cen{mk}_shut,cen{mk}_gates,cen{mk}_gc' for mk in range(1, 5)))
    emit(f'CEN_D022 equ {CEN_D022}')
    emit(f'CEN_D023 equ {CEN_D023}')
    # ---- Titanio
    tch = Chars(128, 127)
    tcells = tit_cells()
    # demasiados caracteres: fusionar los más parecidos de la misma zona
    uniq = {}
    for c, z in tcells:
        if any(c[0]):
            uniq.setdefault((tuple(c[0]), c[1], z), 0)
            uniq[(tuple(c[0]), c[1], z)] += 1
    keys = list(uniq)
    rep = {k: k for k in keys}
    def dist(a, b):
        if a[1] != b[1] or a[2] != b[2]:
            return 10 ** 6
        return sum(bin(x ^ y).count('1') for x, y in zip(a[0], b[0]))
    alive = list(keys)
    while len(alive) > 127:
        best = None
        for i in range(len(alive)):
            for j in range(i + 1, len(alive)):
                d = dist(alive[i], alive[j])
                if best is None or d < best[0]:
                    best = (d, alive[i], alive[j])
        _, ka, kb = best
        if uniq[kb] > uniq[ka]:
            ka, kb = kb, ka
        alive.remove(kb)
        uniq[ka] += uniq[kb]
        for k in rep:
            if rep[k] == kb:
                rep[k] = ka
    tmap = []
    tzone = {}
    for c, z in tcells:
        if not any(c[0]):
            tmap.append(0); continue
        k = rep[(tuple(c[0]), c[1], z)]
        t = tch.add((list(k[0]), k[1]), z)
        tmap.append(t)
        tzone[t] = z
    emit(f'TIT_NT equ {len(tch.chars)}')
    dbs('tit_chr', tch.pat())
    dbs('tit_tcol', tch.col())
    dbs('tit_zone', [tzone.get(128 + t, 0) for t in range(len(tch.chars))])
    dbs('tit_map', tmap)
    for k in ('eye', 'jaw', 'em0', 'em1'):
        dbs(f'tit_{k}_on', [0])
        dbs(f'tit_{k}_off', [0])
    emit(f'TIT_D022 equ {TIT_D022}')
    emit(f'TIT_D023 equ {TIT_D023}')
    # ---- logotipo (título): caracteres 64+
    lch, lrows = logo_chars()
    emit(f'LOGO_NT equ {len(lch.chars)}')
    dbs('logo_chr', lch.pat())
    dbs('logo_tcol', lch.col())
    for w, names in enumerate(lrows):
        emit(f'LOGO{w}_W equ {len(names[0])}')
        dbs(f'logo{w}_map', [t for row in names for t in row])
    # ---- textos (mismos que MSX, con controles del C64)
    strs = dict(U.STR)
    strs.update({'ctrl1': 'JOYSTICK 2 O QAOP: MOVER', 'fd1': 'BOTÓN 1 O ESPACIO', 'fi1': 'BOTÓN 2 O M',
                 'ctrl4': 'H: PAUSA'})
    for k, s in strs.items():
        assert len(s) <= 30, s
        dbs(f'str_{k}', U.text(s) + [0xFF])
    emit('phase_names: dw str_ph1,str_ph2,str_ph3,str_ph4,str_ph5')
    emit('mk_names: dw str_mk1,str_mk2,str_mk3,str_mk4')
    open(os.path.join(ROOT, 'src', 'c64_data.inc'), 'w').write('\n'.join(OUT) + '\n')
    print('C64: fases (tiles, columnas, rle, oleadas)', stats, ' centinela', len(cch.chars), ' titanio', len(tch.chars),
          ' sprites', len(frames))


if __name__ == '__main__':
    main()
