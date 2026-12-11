#!/usr/bin/env python3
"""Unidad Zero ZX Spectrum 48K: genera src/zx_data.inc (y src/zx_sound.inc) desde el formato neutro.
Comparte mapas, oleadas, textos y tablas de jefes con la versión MSX (tools/uz_data.py)."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'neutral'))
import uz_data as U
import art
import sprites as SPR

OUT = []
def emit(s): OUT.append(s)
def dbs(label, data, per=24):
    emit(f'{label}:')
    data = list(data)
    for k in range(0, len(data), per):
        emit('  db ' + ','.join(str(int(x) & 255) for x in data[k:k + per]))
    if not data:
        emit('  ; vacio')


# ------------------------------------------------------------------ tiles 1 bit
def zx_phase_tile(rows):
    """Tiles de escenario: macizo con huecos (se lee mejor en monocromo que el tramado)."""
    out = []
    for y in range(8):
        b = 0
        for x in range(8):
            ch = rows[y][x]
            on = ch in 'mlwhg' or (ch == 'a' and (x + y) % 2 == 0)
            if on:
                b |= 0x80 >> x
        out.append(b)
    return out


def zx_art_cell(blk):
    """Celdas de arte vectorial (jefes): reglas del atlas ZX (medio tramado, acento a rayas)."""
    out = []
    red = False
    for y in range(8):
        b = 0
        for x in range(8):
            ch = art.CODES[blk[y][x]]
            if ch == 'g':
                red = True
            on = (ch in 'lwhgs') or (ch == 'a' and x % 2 == 0) or (ch == 'm' and (x + y) % 2 == 0) \
                or (ch == 'k' and x % 4 == 0 and y % 4 == 0)
            if on:
                b |= 0x80 >> x
        out.append(b)
    return out, red


class ZXTiles:
    def __init__(self, base, cap):
        self.base, self.cap, self.tiles, self.idx, self.red = base, cap, [], {}, []

    def add(self, bm, red=False):
        if not any(bm):
            return 0
        k = (tuple(bm), red)
        if k not in self.idx:
            self.idx[k] = self.base + len(self.tiles)
            self.tiles.append(list(bm)); self.red.append(red)
        return self.idx[k]

    merged = 0

    def quantize(self):
        """Si hay más tiles que hueco, funde los pares más parecidos (distancia de Hamming, mismo color).
        Devuelve una función que traduce ids antiguos a nuevos."""
        n = len(self.tiles)
        if n <= self.cap:
            self.merged = 0
            return lambda t: t
        alive = list(range(n)); rep = list(range(n))
        bits = [sum(bin(b).count('1') for b in t) for t in self.tiles]
        def ham(a, b):
            return sum(bin(x ^ y).count('1') for x, y in zip(self.tiles[a], self.tiles[b]))
        while len(alive) > self.cap:
            best = None
            for i in range(len(alive)):
                for j in range(i + 1, len(alive)):
                    a, b = alive[i], alive[j]
                    if self.red[a] != self.red[b]:
                        continue
                    d = ham(a, b)
                    if best is None or d < best[0]:
                        best = (d, a, b)
            _, a, b = best
            keep, drop = (a, b) if bits[a] >= bits[b] else (b, a)
            alive.remove(drop)
            for k in range(n):
                if rep[k] == drop:
                    rep[k] = keep
        newid = {old: self.base + i for i, old in enumerate(alive)}
        self.tiles = [self.tiles[o] for o in alive]; self.red = [self.red[o] for o in alive]
        self.merged = n - len(alive)
        return lambda t: 0 if t == 0 else newid[rep[t - self.base]]


def art_map(arr, ts):
    h, w = arr.shape
    out = []
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            bm, red = zx_art_cell(arr[ty:ty + 8, tx:tx + 8])
            out.append(ts.add(bm, red))
    return out


# ------------------------------------------------------------------ sprites preshifted
def grid_bits(rows, w):
    """Devuelve (tinta, máscara-de-forma) por línea como enteros de w bits (MSB = izquierda)."""
    g = [r.ljust(w, '.')[:w] for r in rows]
    h = len(g)
    shape = [[c != '.' for c in r] for r in g]
    ring = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if shape[y][x]:
                continue
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if (dx or dy) and abs(dx) + abs(dy) == 1 and 0 <= yy < h and 0 <= xx < w and shape[yy][xx]:
                        ring[y][x] = True
    ink, cover = [], []
    for y in range(h):
        iv = cv = 0
        for x in range(w):
            bit = 1 << (w - 1 - x)
            if g[y][x] in 'mlwa':
                iv |= bit
            if shape[y][x] or ring[y][x]:
                cv |= bit
        ink.append(iv); cover.append(cv)
    return ink, cover


def preshift(rows, w, ring=True):
    """4 desplazamientos (0,2,4,6 px) de las líneas con algo (incluido el contorno).
    Por línea: (máscara, dato) x (w/8+1) bytes. Devuelve (datos, primera línea, nº de líneas)."""
    ink, cover = grid_bits(rows, w)
    used = [i for i, c in enumerate(cover) if c]
    top, bot = (used[0], used[-1] + 1) if used else (0, 1)
    allc = 0
    for c in cover:
        allc |= c
    xs = [x for x in range(w) if allc & (1 << (w - 1 - x))] or [0]
    preshift.xb = (xs[0], xs[-1])
    nb = w // 8 + 1
    out = []
    for s_ in range(4):
        sh = 2 * s_
        for iv, cv in list(zip(ink, cover))[top:bot]:
            d = (iv << 8) >> sh
            m = (cv << 8) >> sh
            for k in range(nb - 1, -1, -1):
                db = (d >> (8 * k)) & 255
                mb = (~(m >> (8 * k))) & 255
                out += [mb, db]
    return out, top, bot - top


def mirror(rows):
    return [r[::-1] for r in rows]


# ------------------------------------------------------------------ sonido de beeper troceado
T_TICK = 2 * 69888          # un tick de juego = 2 cuadros
CHUNK_T = 5200          # tiempo máximo de sonido por tick (T-states, ~1,5 ms)


def tone_n(P):
    half = 15.65 * P        # semiperiodo del PSG en T-states
    return max(1, min(65535, int((half - 42) / 26)))


def sfx_chunks(frames):
    """Frames del PSG (50 Hz) -> trozos de beeper (25 Hz): [(n_semiciclos|ruido, N)]."""
    out = []
    for i in range(0, len(frames), 2):
        lo, hi, vol = frames[i]
        if vol == 0:
            out.append((0, 1)); continue
        if hi & 0x80:                          # ruido
            N = max(4, lo * 6)
            half = 26 * N + 42
            cnt = max(2, min(127, int(CHUNK_T * vol / 15 / half)))
            out.append((0x80 | cnt, N))
        else:
            P = lo | (hi << 8)
            N = tone_n(P)
            half = 26 * N + 42
            cnt = max(4, min(127, int(CHUNK_T * (0.5 + 0.5 * vol / 15) / half)))
            out.append((cnt, N))
    return out


def song_chunks(name, max_ticks=40):
    """Melodía de una canción como trozos (un trozo de nota por tick) para los jingles en juego."""
    import music as M
    s = [x for x in M.SONGS if x[0] == name][0]
    ev, _ = M.seq(s[4], s[1])
    per = M.periods()
    out = []
    for n, d in ev:
        ticks = max(1, d // 2)
        for t in range(ticks):
            if n == 0x60 or t == ticks - 1 and ticks > 1:
                out.append((0, 1))
            else:
                N = tone_n(per[n]); half = 26 * N + 42
                out.append((max(2, min(127, int(CHUNK_T / half))), N))
        if len(out) >= max_ticks:
            break
    return out[:max_ticks]


def song_blocking(name):
    """Canción entera (solo melodía) para el título y la victoria: (N, semiciclos) por nota; N=0 silencio."""
    import music as M
    s = [x for x in M.SONGS if x[0] == name][0]
    ev, _ = M.seq(s[4], s[1])
    per = M.periods()
    out = []
    for n, d in ev:
        T = d * 69888 * 0.85
        if n == 0x60:
            out.append((0, max(1, int(T / 2000))))       # silencio: bucles de ~2000 T
        else:
            N = tone_n(per[n]); half = 26 * N + 42
            out.append((N, max(2, min(65535, int(T / half)))))
            out.append((0, max(1, int(d * 69888 * 0.15 / 2000))))   # separación entre notas
    return out


HOT_PH = {}
# geometría, zonas y compuertas de los jefes: las mismas que en MSX (tools/uz_data.py)
ZX_GEO = U.BOSS_GEO
GATE_TILE, GATE_COLS = U.GATE_TILE, U.GATE_COLS
CEN_ZONES, TIT_ZONES = U.CEN_ZONES, U.TIT_ZONES
ARTE = U.ARTE


def png_cells(name, shift_x=0):
    """Dibujo de 1 bit -> lista de celdas 8x8 (filas de bytes), fila a fila. shift_x lo pega a la derecha."""
    from PIL import Image
    import numpy as np
    a = (np.array(Image.open(os.path.join(ARTE, name)).convert('L')) > 127).astype(int)
    if shift_x:
        a = np.concatenate([np.zeros((a.shape[0], shift_x), int), a[:, :-shift_x]], axis=1)
    h, w = a.shape
    cells = []
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            cells.append([int(''.join(str(v) for v in a[ty + y, tx:tx + 8]), 2) for y in range(8)])
    return cells, w // 8, h // 8


def boss_zx():
    """Centinela (núcleo de 1 bit, 14x7, compuertas encima) y Titanio Alfa (león de 1 bit, 14x14)."""
    G = ZX_GEO
    with open(os.path.join(ROOT, 'src', 'zx_boss_geo.inc'), 'w') as f:
        f.write('; generado por tools/uz_data_zx.py - geometría de los jefes del Spectrum\n')
        for k, v in G.items():
            f.write(f'{k:<12}equ {v}\n')
    # ---- Centinela
    cts = ZXTiles(128, 127)
    cells, cw, ch = png_cells('core_112x56_1bit.png')
    assert (cw, ch) == (G['CEN_W'], G['CEN_H'])
    base = [cts.add(c) for c in cells]
    gate = cts.add(GATE_TILE)
    chan = G['CEN_CH0'] * cw
    for mk in range(1, 5):
        gc = GATE_COLS[mk]
        m = list(base)
        for c in gc:
            m[chan + c] = gate
        dbs(f'cen{mk}_map', m)
        dbs(f'cen{mk}_open', [0])
        dbs(f'cen{mk}_shut', [0])
        for g, c in enumerate(gc):
            dbs(f'cen{mk}_g{g}', [1, chan + c, base[chan + c]])
        emit(f'cen{mk}_gates: dw ' + ','.join(f'cen{mk}_g{g}' for g in range(len(gc))))
        dbs(f'cen{mk}_gc', gc + [0] * (4 - len(gc)))
    emit('cen_tab: dw ' + ','.join(f'cen{mk}_map,cen{mk}_open,cen{mk}_shut,cen{mk}_gates,cen{mk}_gc' for mk in range(1, 5)))
    emit(f'CEN_NT equ {len(cts.tiles)}')
    emit('  align 8')
    dbs('cen_gfx', [b for t in cts.tiles for b in t])
    # ---- Titanio Alfa: pegado al borde derecho (el dibujo trae 3 píxeles vacíos a la derecha)
    tts = ZXTiles(128, 127)
    cells, tw, th = png_cells('leon_112x112_1bit.png', shift_x=U.TIT_SHIFT)
    assert (tw, th) == (G['TIT_W'], G['TIT_H'])
    tmap = [tts.add(c) for c in cells]
    rm = tts.quantize()
    tmap = [rm(t) for t in tmap]
    print('ZX: centinela', len(cts.tiles), 'tiles; titanio', len(tts.tiles), 'tiles (fundidos', tts.merged, ')')
    dbs('tit_map', tmap)
    for k in ('eye', 'jaw', 'em0', 'em1'):        # sin animación: los efectos son de color
        dbs(f'tit_{k}_on', [0])
        dbs(f'tit_{k}_off', [0])
    emit(f'TIT_NT equ {len(tts.tiles)}')
    emit('  align 8')
    dbs('tit_gfx', [b for t in tts.tiles for b in t])
    dbs('cen_zones', [b for z in CEN_ZONES for b in z] + [0])
    dbs('tit_zones', [b for z in TIT_ZONES for b in z] + [0])


def packbits(flags):
    """Una marca por tile, 8 por byte (bit 7 = primer tile)."""
    out = [0] * ((len(flags) + 7) // 8)
    for i, f in enumerate(flags):
        if f:
            out[i >> 3] |= 0x80 >> (i & 7)
    return out
PAIRS_N = {}
MSX2ZX = {1: 0, 2: 4, 3: 4, 4: 5, 5: 5, 6: 2, 7: 5, 8: 2, 9: 2, 10: 6, 11: 6, 12: 4, 13: 3, 14: 7, 15: 7}


def phase_extras(ph, ts, cols, tid, bms):
    """Atributos por fila, tabla k de tiles rápidos y lista de pares (tile izq., tile der.) del escenario."""
    from collections import Counter
    # color de cada fila: el color de tinta MSX más frecuente de los tiles de esa fila
    attrs = []
    for r in range(18):
        cnt = Counter()
        for c in cols:
            t = c[r]
            if 64 <= t < 64 + len(ts.tiles):
                col = ts.tiles[t - 64][1]
                pat = ts.tiles[t - 64][0]
                for pb, cb in zip(pat, col):
                    cnt[cb >> 4] += bin(pb).count('1')
                    cnt[cb & 15] += 8 - bin(pb).count('1') if (cb & 15) > 1 else 0
        ink = 7
        if cnt:
            fg = cnt.most_common(1)[0][0]
            ink = MSX2ZX.get(fg, 7) or 7
        attrs.append(0x40 | ink)
    emit(f'ph{ph}_attr:')
    emit('  db ' + ','.join(str(a) for a in attrs))
    # tiles rápidos: los 14 más frecuentes del mapa (el resto va por la vía lenta)
    freq = Counter(t for c in cols for t in c if t >= 64)
    gey = {tid.get('gey', -1), tid.get('geyt', -1)}
    fast = [t for t in gey if t in freq] + [t for t, _ in freq.most_common() if t not in gey]
    fast = fast[:14]
    k = {0: 0}
    for i, t in enumerate(fast):
        k[t] = i + 1
    pairs = {(0, 0)}
    n = len(cols)
    for x in range(n - 1):
        for r in range(18):
            a, b = cols[x][r], cols[x + 1][r]
            a = a if a in k else None
            b = b if b in k else None
            if a is not None and b is not None:
                pairs.add((a, b))
    pairs = sorted(pairs, key=lambda p: (p != (0, 0), p))
    assert len(pairs) <= 62, (ph, len(pairs))
    PAIRS_N[ph] = len(pairs)
    def g(t):
        return [0] * 8 if t == 0 else bms[t - 64]
    pl = []
    for a, b in pairs:
        vs = [tuple(((g(a)[l] << sh) | (g(b)[l] >> (8 - sh))) & 255 if sh else g(a)[l] for l in range(8)) for sh in (0, 2, 4, 6, 8)]
        static = all(v == vs[0] for v in vs) and not (a in gey or b in gey)   # 8 = el tile derecho: no cambia al avanzar
        pl += [(k[a] << 4) | k[b], a, b, (1 if static else 0) | (2 if (a in gey or b in gey) else 0)]
    emit(f'ph{ph}_ktab:')
    emit('  db ' + ','.join(str(x) for x in [len(fast)] + fast))
    emit(f'ph{ph}_pairs:')
    for i in range(0, len(pl), 24):
        emit('  db ' + ','.join(str(x) for x in pl[i:i + 24]))
    emit('  db 0FFh')
    print(f'ZX fase {ph}: {len(fast)} tiles rápidos de {len(freq)}, {len(pairs)} pares, color filas',
          ''.join(str(a & 7) for a in attrs))


def main():
    emit('; generado por tools/uz_data_zx.py - no editar')
    emit(f'FONT_BASE equ {U.FONT_BASE}')
    # ---- fuente e ids comunes (0-63): solo nos interesan los glifos
    com = [list(t) for t in U.common_pat]
    for i in (1, 2, 3):
        com[i] = [0] * 8                     # en el Spectrum no hay estrellas
    emit('  align 8')
    dbs('zx_common', [b for t in com for b in t])
    emit('T_SHOT_THIN equ 4')
    emit('T_SHOT_THICK equ 11')
    # ---- fases: mismos mapas, columnas y oleadas que en MSX
    for ph in range(1, 6):
        ts, cols, ground, ceilr, tid = U.build_phase(ph, U.NCOLS[ph], 100 + ph)
        waves = U.build_waves(ph, U.NCOLS[ph], ground, cols, ph)
        bms = [[0] * 8 for _ in range(len(ts.tiles))]
        for name, rows in U.T[f'p{ph}'].items():
            i = tid[name]
            if i:
                bms[i - 64] = zx_phase_tile(rows)
        # las dos líneas de la sala del jefe (las pone build_phase)
        bms[tid['ltop'] - 64] = zx_phase_tile(U.LINE_TOP)
        bms[tid['lbot'] - 64] = zx_phase_tile(U.LINE_BOT)
        uniq, seq = U.rle_cols(cols)
        HOT_PH[ph] = None
        emit(f'PH{ph}_NT equ {len(bms)}')
        emit(f'PH{ph}_LEN equ {U.NCOLS[ph]}')
        phase_extras(ph, ts, cols, tid, bms)
        dbs(f'ph{ph}_pat', [b for t in bms for b in t])
        emit(f'ph{ph}_col equ ph{ph}_pat')
        dbs(f'ph{ph}_cols', [b for c in uniq for b in c])
        dbs(f'ph{ph}_map', seq)
        wb = []
        for (c, f, y, n, g, fl) in waves:
            wb += [c & 255, c >> 8, f, y, n, g, fl]
        dbs(f'ph{ph}_waves', wb + [0xFF, 0xFF])
        if ph == 3:
            emit(f'T_GEY equ {tid["gey"]}')
            emit(f'T_GEYT equ {tid["geyt"]}')
    emit('phase_tab:')
    for ph in range(1, 6):
        emit(f'  dw ph{ph}_pat,ph{ph}_col,ph{ph}_cols,ph{ph}_map,ph{ph}_waves,PH{ph}_LEN')
        emit(f'  db PH{ph}_NT,0')
    emit(f'MAX_PAIRS equ {max(PAIRS_N.values())}')
    emit('zph_tab: dw ' + ','.join(f'ph{ph}_attr,ph{ph}_ktab,ph{ph}_pairs' for ph in range(1, 6)))
    boss_zx()
    # ---- logotipo (2x) del título: bitmaps de los tiles del logo MSX
    lts, lrows = U.logo_tiles()
    emit(f'LOGO_NT equ {len(lts.tiles)}')
    emit('  align 8')
    dbs('logo_gfx', [b for p, c in lts.tiles for b in p])
    for w, names in enumerate(lrows):
        emit(f'LOGO{w}_W equ {len(names[0])}')
        dbs(f'logo{w}_map', [t for row in names for t in row])
    # ---- sprites (4 desplazamientos, máscara con anillo de contorno) -> zx_hot.inc
    hot = []
    def hdbs(label, data):
        hot.append(f'{label}:')
        data = list(data)
        for k in range(0, len(data), 24):
            hot.append('  db ' + ','.join(str(x) for x in data[k:k + 24]))
    s16, s8, where = [], [], {}
    def add(name, rows, w):
        lst = s16 if w == 16 else s8
        d, top, h = preshift(rows, w)
        where[name] = ('zx_spr16' if w == 16 else 'zx_spr8', sum(len(x) for x in lst), w, top, h, len(d) // 4) + preshift.xb
        lst.append(d)
    for k, nm in (('robot_a', 'R1'), ('robot_c', 'R2'), ('robot_b', 'R3')):
        add('ROBOT_' + nm, SPR.H[k], 16)
    for k, nm in (('robot_a', 'L1'), ('robot_c', 'L2'), ('robot_b', 'L3')):
        add('ROBOT_' + nm, mirror(SPR.H[k]), 16)
    for f in ('bat', 'wasp', 'wolf', 'scorpion', 'serpent', 'lion', 'flower'):
        add(f.upper() + '_A', SPR.H[f + '_a'], 16); add(f.upper() + '_B', SPR.H[f + '_b'], 16)
    for k in range(3):
        add(f'EXPL{k}', U.explosion(k), 16)
    add('EBULLET', SPR.H['ebullet'], 8)
    for k in ('capP', 'capS'):
        add(k.upper(), SPR.H[k], 8)
    add('MISF', SPR.H['misF'], 8); add('MISD', SPR.H['misD'], 8)
    add('MISFL', mirror(SPR.H['misF']), 8); add('MISDL', mirror(SPR.H['misD']), 8)
    alias = {'ROBOT_RA': 'ROBOT_R1', 'ROBOT_RB': 'ROBOT_R1', 'ROBOT_LA': 'ROBOT_L1', 'ROBOT_LB': 'ROBOT_L1'}
    hot.append('; por número de sprite MSX (SP_x/4), 8 bytes: dirección, primera línea, líneas (+80h si 16 de ancho),')
    hot.append('; bytes por desplazamiento, primera y última columna de píxeles con algo')
    hot.append('zspr_tab:')
    for k, (nm, rows) in enumerate(U.SPRITES):
        emit(f'SP_{nm} equ {k * 4}')
        z = where.get(alias.get(nm, nm), where['EBULLET'])
        hot.append(f'  dw {z[0]}+{z[1]}')
        hot.append(f'  db {z[3]},{z[4] | (0x80 if z[2] == 16 else 0)}')
        hot.append(f'  dw {z[5]}')
        hot.append(f'  db {z[6]},{z[7]}')
    emit(f'SPR_COUNT equ {len(U.SPRITES)}')
    r1, r2, r3 = where['ROBOT_R1'], where['ROBOT_R2'], where['ROBOT_R3']
    assert r1[3:5] == r2[3:5] == r3[3:5], 'los fotogramas del robot deben medir lo mismo'
    emit(f'ROBOT_FRAME equ {r2[1] - r1[1]}')
    assert r3[1] - r1[1] == 2 * (r2[1] - r1[1])
    hdbs('zx_spr16', [b for d in s16 for b in d])
    hdbs('zx_spr8', [b for d in s8 for b in d])
    open(os.path.join(ROOT, 'src', 'zx_hot.inc'), 'w').write('; generado por tools/uz_data_zx.py\n' + '\n'.join(hot) + '\n')
    spr = [(0, 16, d) for d in s16] + [(0, 8, d) for d in s8]
    # ---- textos (los mismos que MSX + controles del Spectrum)
    strs = dict(U.STR)
    strs.update({'ctrl1': 'QAOP O JOYSTICK: MOVER', 'fd1': 'ESPACIO O FUEGO JOYSTICK', 'fi1': 'TECLA M',
                 'ctrl4': 'H: PAUSA'})
    open(os.path.join(ROOT, 'src', 'zx_data.inc'), 'w').write('\n'.join(OUT) + '\n')
    OUT.clear()
    emit('; generado por tools/uz_data_zx.py - textos')
    for k in ('nopause', 'ready', 'blank16'):
        strs.pop(k, None)             # no se usan en el Spectrum
    for k, s in strs.items():
        assert len(s) <= 30, s
        dbs(f'str_{k}', U.text(s) + [0xFF])
    emit('phase_names: dw str_ph1,str_ph2,str_ph3,str_ph4,str_ph5')
    emit('mk_names: dw str_mk1,str_mk2,str_mk3,str_mk4')
    open(os.path.join(ROOT, 'src', 'zx_text.inc'), 'w').write('\n'.join(OUT) + '\n')
    print('ZX: sprites', sum(len(d) for n, w, d in spr), 'bytes')
    zx_sound()


def zx_sound():
    import uz_music  # noqa: registra canciones y efectos
    import music as M
    L = ['; generado por tools/uz_data_zx.py - sonido de beeper troceado']
    names = [n for n, p, f in M.SFX] + ['CLEAR', 'GAMEOVER']
    prios = [p for n, p, f in M.SFX] + [6, 7]
    data = []
    for n, p, f in M.SFX:
        data.append(sfx_chunks(f))
    data.append(song_chunks('CLEAR', 50))
    data.append(song_chunks('GAMEOVER', 60))
    for i, n in enumerate(names):
        L.append(f'SFX_{n} equ {i}')
    L.append('sfx_prio: db ' + ','.join(str(p) for p in prios))
    L.append('sfx_table: dw ' + ','.join(f'zsfx_{n}' for n in names))
    for n, ch in zip(names, data):
        L.append(f'zsfx_{n}:')
        b = []
        for c, N in ch:
            b += [c, N & 255, N >> 8]
        b += [0xFF]
        for k in range(0, len(b), 24):
            L.append('  db ' + ','.join(str(x) for x in b[k:k + 24]))
    for nm in ('TITLE', 'VICTORY'):
        L.append(f'ztune_{nm}:')
        b = []
        for N, cnt in song_blocking(nm):
            b += [N & 255, N >> 8, cnt & 255, cnt >> 8]
        b += [0xFF, 0xFF]
        for k in range(0, len(b), 24):
            L.append('  db ' + ','.join(str(x) for x in b[k:k + 24]))
    L.append('MUS_TITLE equ 0')
    L.append('MUS_STAGE equ 1')
    L.append('MUS_DARK equ 2')
    L.append('MUS_BOSS equ 3')
    L.append('MUS_CLEAR equ 4')
    L.append('MUS_GAMEOVER equ 5')
    L.append('MUS_VICTORY equ 6')
    open(os.path.join(ROOT, 'src', 'zx_sound.inc'), 'w').write('\n'.join(L) + '\n')
    print('ZX sonido:', len(names), 'efectos')


if __name__ == '__main__':
    main()
