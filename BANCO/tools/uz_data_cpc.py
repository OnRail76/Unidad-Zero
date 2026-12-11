#!/usr/bin/env python3
"""Unidad Zero Amstrad CPC 64K: genera los datos del CPC desde el formato neutro.

Pantalla en modo 0 con 32 columnas de 4 píxeles (64 bytes por línea): cada celda de 8x8 del
MSX ocupa 2 bytes x 8 líneas y cada píxel del CPC vale por 2 del MSX, así que el núcleo común
trabaja con las mismas coordenadas. Mapas, oleadas, textos y jefes son los de MSX/Spectrum.

Salida: src/cpc_data.inc, src/cpc_text.inc, src/cpc_boss_geo.inc, src/cpc_music.inc.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'neutral'))
import uz_data as U
import sprites as SPR
import palettes as P
from platform_render import FONT as FONT35

OUT = []
def emit(s): OUT.append(s)
def dbs(label, data, per=24):
    emit(f'{label}:')
    data = list(data)
    for k in range(0, len(data), per):
        emit('  db ' + ','.join(str(int(x) & 255) for x in data[k:k + per]))
    if not data:
        emit('  ; vacio')


# ------------------------------------------------------------------ paleta
# Plumas 0-11 fijas (actores, HUD, textos); 12-15 por fase (escenario) y, en la sala del jefe, zonas del jefe.
FIXED = P.CPC_FIXED_PENS            # números de color del firmware
FW2HW = [0x54, 0x44, 0x55, 0x5C, 0x58, 0x5D, 0x4C, 0x45, 0x4D, 0x56, 0x46, 0x57, 0x5E, 0x40, 0x5F, 0x4E,
         0x47, 0x4F, 0x52, 0x42, 0x53, 0x5A, 0x59, 0x5B, 0x4A, 0x43, 0x4B]
PEN = {fw: i for i, fw in enumerate(FIXED)}          # color fijo -> pluma
# semántico -> pluma en el escenario
def scen_pen(ch):
    return {'.': 0, 's': 0, 'o': 1, 'k': 12, 'm': 13, 'l': 14, 'a': 15, 'w': 4, 'h': PEN[15], 'g': PEN[6]}.get(ch, 0)
LINE_PEN = {1: PEN[23], 2: PEN[18], 3: PEN[15], 4: PEN[11], 5: PEN[13]}   # las dos líneas de la sala del jefe
WEIGHT = U.WEIGHT


def byte_of(p0, p1):
    """Dos píxeles de modo 0 (plumas) -> byte."""
    b = 0
    for p, sh in ((p0, 1), (p1, 0)):
        b |= ((p & 1) << (6 + sh)) | (((p >> 2) & 1) << (4 + sh)) | (((p >> 1) & 1) << (2 + sh)) | (((p >> 3) & 1) << sh)
    return b


def half(row8, w=WEIGHT):
    """8 caracteres semánticos -> 4: de cada pareja gana el de más peso (empate: el de la izquierda)."""
    out = []
    for x in range(0, len(row8), 2):
        a, b = row8[x], row8[x + 1]
        out.append(a if w.get(a, 1) >= w.get(b, 1) else b)
    return ''.join(out)


def tile_bytes(pens8):
    """8 filas de 4 plumas -> 16 bytes: columna izquierda (8 líneas) y derecha, en orden de Gray."""
    order = (0, 1, 3, 2, 6, 7, 5, 4)
    left = [byte_of(pens8[y][0], pens8[y][1]) for y in order]
    right = [byte_of(pens8[y][2], pens8[y][3]) for y in order]
    return left + right


def sem_tile(rows, pen=scen_pen):
    return tile_bytes([[pen(c) for c in half(r)] for r in rows])


class Tiles:
    def __init__(self, base, cap):
        self.base, self.cap, self.tiles, self.idx = base, cap, [], {}

    def add(self, tb):
        if not any(tb):
            return 0
        k = tuple(tb)
        if k not in self.idx:
            self.idx[k] = self.base + len(self.tiles)
            self.tiles.append(list(tb))
        return self.idx[k]

    def quantize(self):
        n = len(self.tiles)
        if n <= self.cap:
            return lambda t: t, 0
        alive = list(range(n)); rep = list(range(n))
        def d(a, b):
            return sum(bin(x ^ y).count('1') for x, y in zip(self.tiles[a], self.tiles[b]))
        while len(alive) > self.cap:
            best = None
            for i in range(len(alive)):
                for j in range(i + 1, len(alive)):
                    dd = d(alive[i], alive[j])
                    if best is None or dd < best[0]:
                        best = (dd, alive[i], alive[j])
            _, a, b = best
            alive.remove(b)
            rep = [a if r == b else r for r in rep]
        newid = {o: self.base + i for i, o in enumerate(alive)}
        self.tiles = [self.tiles[o] for o in alive]
        return (lambda t: 0 if t == 0 else newid[rep[t - self.base]]), n - len(alive)


def flat_of(tb):
    """Si la columna izquierda y la derecha son iguales y todos los bytes de cada fila también,
    el tile no cambia al desplazarse medio tile: devuelve un id de su contenido; si no, None."""
    if tb[:8] != tb[8:]:
        return None
    return tuple(tb[:8])


# ------------------------------------------------------------------ fuente 3x5 (del formato neutro)
EXTRA = {'!': "010010010000010", '¡': "010000010010010", '©': "111100100100111"}
ACC = {'Ó': 'O', 'Í': 'I', 'Ú': 'U', 'Á': 'A'}
FONT_LINES = [None, None, PEN[26], PEN[26], PEN[24], PEN[24], PEN[15], None]   # líneas 2-6: blanco, amarillo, naranja


def glyph(ch):
    base = ACC.get(ch, ch)
    g = EXTRA.get(base) or FONT35.get(base) or FONT35[' ']
    rows = [[0] * 4 for _ in range(8)]
    for k, b in enumerate(g):
        if b == '1':
            y = 2 + k // 3
            rows[y][k % 3] = FONT_LINES[y]
    if ch in ACC:
        rows[0][2] = PEN[26]
    return tile_bytes(rows)


# ------------------------------------------------------------------ sprites
SPEN = {'.': 0, 'o': 1, 'm': PEN[13], 'l': PEN[23], 'w': PEN[26], 'g': PEN[6], 's': PEN[13], 'k': 1, 'h': PEN[15]}
FAM_OF = {'ROBOT': 'robot', 'FLAME': 'robot', 'BAT': 'bat', 'WASP': 'wasp', 'WOLF': 'wolf', 'SCORPION': 'scorpion',
          'SERPENT': 'serpent', 'LION': 'lion', 'FLOWER': 'flower'}
SPECIAL = {'EBULLET': 26, 'CAPP': 15, 'CAPS': 11, 'MISF': 24, 'MISD': 24, 'MISFL': 24, 'MISDL': 24, 'EXPL': 24}


def spr_pens(name, rows):
    fam = FAM_OF.get(name.split('_')[0].rstrip('L123'))
    if name.startswith('FLAME'):
        fam = 'robot'
    acc = P.FAMILY[fam][0] if fam else SPECIAL.get(name.rstrip('012'), SPECIAL.get(name, 26))
    w = max(len(r) for r in rows)
    rows = [r.ljust(w, '.') for r in rows]
    if w % 2:
        rows = [r + '.' for r in rows]
    hw = [half(r) for r in rows]
    pens = [[(PEN[acc] if c == 'a' else SPEN.get(c, PEN[26])) for c in r] for r in hw]
    # contorno oscuro (4 vecinos) para que los actores se lean sobre el escenario
    if fam:
        h, ww = len(pens), len(pens[0])
        ring = [[False] * ww for _ in range(h)]
        for y in range(h):
            for x in range(ww):
                if pens[y][x]:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < ww and 0 <= yy < h and pens[yy][xx] not in (0, 1):
                        ring[y][x] = True
        for y in range(h):
            for x in range(ww):
                if ring[y][x]:
                    pens[y][x] = 1
    return pens


def spr_data(pens):
    """Dos alineaciones (0 y 1 píxel). Devuelve (datos, primera línea, líneas, bytes alin. 0, bytes alin. 1)."""
    used = [y for y, r in enumerate(pens) if any(r)]
    top, bot = (used[0], used[-1] + 1) if used else (0, 1)
    w = len(pens[0])
    nb0 = w // 2
    nb1 = nb0 + 1
    out = []
    for y in range(top, bot):
        r = pens[y]
        out += [byte_of(r[2 * i], r[2 * i + 1]) for i in range(nb0)]
    for y in range(top, bot):
        r = [0] + pens[y] + [0]
        out += [byte_of(r[2 * i], r[2 * i + 1]) for i in range(nb1)]
    return out, top, bot - top, nb0, nb1


# ------------------------------------------------------------------ jefes: color del CPC sobre el dibujo de Tony
# El dibujo de 1 bit va tramado; en modo 0 cada píxel junta dos, así que se mide la densidad del
# trama (ventana de 2x3 píxeles del original) y se convierte en tonos de una rampa de color por
# zona: casco, núcleo/ojo, boca, compuertas, emisores. Bordes de arriba con brillo blanco.
def boss_art(name, cw, chh, zone_of, ramp_of, shift_x=0):
    import numpy as np
    from PIL import Image
    a = (np.array(Image.open(os.path.join(U.ARTE, name)).convert('L')) > 127).astype(float)
    if shift_x:
        a = np.concatenate([np.zeros((a.shape[0], shift_x)), a[:, :-shift_x]], axis=1)
    h, w = a.shape
    pad = np.pad(a, ((1, 1), (0, 0)))
    dens = np.zeros((h, w // 2))
    on = np.zeros((h, w // 2), bool)
    for y in range(h):
        for x in range(w // 2):
            blk = pad[y:y + 3, 2 * x:2 * x + 2]
            dens[y, x] = (blk[1].sum() * 2 + blk[0].sum() + blk[2].sum()) / 8.0
            on[y, x] = a[y, 2 * x:2 * x + 2].any()
    pens = np.zeros((h, w // 2), int)
    for y in range(h):
        for x in range(w // 2):
            if not on[y, x] and dens[y, x] < 0.3:
                continue
            r, c = y // 8, x // 4
            z = zone_of(r, c)
            ramp = ramp_of(z, r, c)
            d = dens[y, x]
            k = 0 if d < 0.3 else (1 if d < 0.45 else (2 if d < 0.8 else 3))
            p = ramp[k]
            above = dens[y - 1, x] if y else 0
            if k == 3 and above < 0.3 and len(ramp) > 4:
                p = ramp[4]                       # brillo en el borde de arriba
            pens[y, x] = p
    cells = []
    for r in range(chh):
        for c in range(cw):
            cells.append(tile_bytes([[int(pens[r * 8 + y, c * 4 + x]) for x in range(4)] for y in range(8)]))
    return cells


def cen_cells():
    def zone_of(r, c):
        return U.zone_of(U.CEN_ZONES, r, c)
    def ramp_of(z, r, c):
        if z == 1:                                   # núcleo: pluma 13 (cambia de color con el estado)
            return [PEN[1], PEN[1], 13, 13, PEN[26]]
        return [PEN[1], PEN[13], 12, 12, PEN[26]]      # casco: azul, gris, librea, brillo blanco arriba
    return boss_art('core_112x56_1bit.png', 14, 7, zone_of, ramp_of)


def tit_cells():
    def zone_of(r, c):
        return U.zone_of(U.TIT_ZONES, r, c)
    def ramp_of(z, r, c):
        if z == 1:
            return [PEN[1], 12, 12, 12, 12]          # ojo
        if z == 2:
            return [PEN[1], PEN[13], 13, 13, 13]     # boca
        if z in (3, 4):
            return [PEN[1], PEN[1], 11 + z, 11 + z, PEN[26]]   # emisores 14 y 15
        if c >= 8 or r <= 2:                         # melena: naranja, amarillo, blanco
            return [PEN[1], PEN[15], PEN[24], PEN[24], PEN[26]]
        return [PEN[1], PEN[11], PEN[13], PEN[23], PEN[26]]   # cara: azul cielo, gris, cian pastel
    return boss_art('leon_112x112_1bit.png', 14, 14, zone_of, ramp_of, shift_x=U.TIT_SHIFT)


def gate_cell():
    rows = []
    for y, b in enumerate(U.GATE_TILE):
        bits = [(b >> (7 - x)) & 1 for x in range(8)]
        r = []
        for i in range(4):
            on = bits[2 * i] or bits[2 * i + 1]
            edge = y in (0, 7) or i in (0, 3)
            r.append((PEN[15] if edge else 14) if on else 0)
        rows.append(r)
    return tile_bytes(rows)


def scale_period(p, bits=12):
    return max(1, min((1 << bits) - 1, round(p * 1000000 / 1789772.5)))


def music_cpc():
    """La BSO del MSX con los periodos de tono y ruido pasados al reloj del CPC (1 MHz)."""
    import uz_bso as B
    import uz_music  # noqa: registra los efectos
    import music as M
    songs = []
    for name, fn, loop in B.SONGS:
        fr = B.read_bin(os.path.join(B.BSO, fn))
        k = B.level(fr)[0]
        fr = B.shift_vol(fr, k)
        st = [0] * 16
        out = []
        for c in fr:
            w = []
            touched = set()
            for r, v in c:
                if r < 6:
                    st[r] = v; touched.add(r // 2)
                elif r == 6:
                    w.append((6, scale_period(v, 5)))
                else:
                    w.append((r, v))
            for ch in sorted(touched):
                p = scale_period(st[2 * ch] | ((st[2 * ch + 1] & 15) << 8))
                w = [(2 * ch, p & 255), (2 * ch + 1, p >> 8)] + w
            out.append(w)
        data = B.compress(B.tokens(out))
        assert B.decode(data) == out, name
        songs.append((name, loop, data, len(out), k, 0, 0))
    o = ['; generado por tools/uz_data_cpc.py - BSO del MSX con el reloj del PSG del CPC (1 MHz)']
    for k, s in enumerate(songs):
        o.append('MUS_%s equ %d' % (s[0], k))
    for k, s in enumerate(M.SFX):
        o.append('SFX_%s equ %d' % (s[0], k))
    bank = ['; generado por tools/uz_data_cpc.py - banco 5 del 6128: canciones', '        org 4000h'] + B.emit_asm(songs)
    open(os.path.join(ROOT, 'src', 'cpc_bank5.asm'), 'w').write('\n'.join(bank) + '\n')
    o.append('song_table equ 4000h')
    o.append('sfx_prio:')
    o.append('  db ' + ','.join(str(s[1]) for s in M.SFX))
    o.append('sfx_table:')
    o.append('  dw ' + ','.join('sfxd_%s' % s[0].lower() for s in M.SFX))
    for (name, pri, fr) in M.SFX:
        b = []
        for lo, hi, vol in fr:
            if hi & 0x80:
                b += [scale_period(lo, 5), hi, vol]
            else:
                p = scale_period(lo | (hi << 8))
                b += [p & 255, p >> 8, vol]
        b += [0, 0, 0xFF]
        o.append('sfxd_%s:' % name.lower())
        for k in range(0, len(b), 24):
            o.append('  db ' + ','.join(str(x) for x in b[k:k + 24]))
    open(os.path.join(ROOT, 'src', 'cpc_music.inc'), 'w').write('\n'.join(o) + '\n')
    return sum(len(s[2]) + 1 for s in songs)


def main():
    emit('; generado por tools/uz_data_cpc.py - no editar')
    emit(f'FONT_BASE equ {U.FONT_BASE}')
    emit('T_SHOT_THIN equ 4')
    emit('T_SHOT_THICK equ 11')
    emit('pal_fixed: db ' + ','.join(str(FW2HW[c]) for c in FIXED))
    emit('fw2hw: db ' + ','.join(str(x) for x in FW2HW))
    emit('phase_pens:')
    for ph in range(1, 6):
        emit('  db ' + ','.join(str(FW2HW[c]) for c in P.CPC_PHASE_PENS[ph]))
    # ---- tiles comunes (0-63): disparos y fuente; sin estrellas
    com = [[0] * 16 for _ in range(64)]
    for o in range(7):
        thin = [("wwwwwww." if y in (o, o + 1) else "........") for y in range(8)]
        thick = [("aaaaaaa." if y in (o, o + 2) else ("wwwwwwww" if y == o + 1 else "........")) for y in range(8)]
        com[4 + o] = sem_tile(thin, lambda c: PEN[24] if c == 'w' else 0)
        com[11 + o] = sem_tile(thick, lambda c: {'w': PEN[26], 'a': PEN[15]}.get(c, 0))
    for i, ch in enumerate(U.FONT_CHARS):
        com[U.FONT_BASE + i] = glyph(ch)
    emit('  align 16')
    dbs('cpc_common', [b for t in com for b in t])
    # ---- fases, jefes y logotipo: bloques que se copian a WORK (bancos 6 y 7 del 6128)
    WORK = 0x7000
    blobs = []
    def align16(buf):
        while len(buf) % 16:
            buf.append(0)
    G = U.BOSS_GEO
    U.write_boss_geo(os.path.join(ROOT, 'src', 'cpc_boss_geo.inc'), G, 'tools/uz_data_cpc.py')
    # Centinela (tiles comunes a los 4 Mk) y Titanio
    cts = Tiles(128, 127)
    cells, cw = cen_cells(), 14
    base = [cts.add(c) for c in cells]
    gate = cts.add(gate_cell())
    chan = G['CEN_CH0'] * cw
    tts = Tiles(128, 127)
    tmap = [tts.add(c) for c in tit_cells()]
    rm, merged = tts.quantize()
    tmap = [rm(t) for t in tmap]
    cen_entries = {}
    tot_tiles = 0
    for ph in range(1, 6):
        ts, cols, ground, ceilr, tid = U.build_phase(ph, U.NCOLS[ph], 100 + ph)
        waves = U.build_waves(ph, U.NCOLS[ph], ground, cols, ph)
        tb = [[0] * 16 for _ in range(len(ts.tiles))]
        for name, rows in U.T[f'p{ph}'].items():
            i = tid[name]
            if i:
                tb[i - 64] = sem_tile(rows)
        lp = LINE_PEN[ph]
        tb[tid['ltop'] - 64] = sem_tile(U.LINE_TOP, lambda c: lp if c == 'l' else 0)
        tb[tid['lbot'] - 64] = sem_tile(U.LINE_BOT, lambda c: lp if c == 'l' else 0)
        uniq, seq = U.rle_cols(cols)
        buf = bytearray()
        off = {}
        if ph < 5:
            for t in cts.tiles:
                buf += bytes(t)
            gc = U.GATE_COLS[ph]
            m = list(base)
            for c in gc:
                m[chan + c] = gate
            off['map'] = len(buf); buf += bytes(m)
            recs = []
            for g, c in enumerate(gc):
                recs.append(len(buf)); buf += bytes([1, chan + c, base[chan + c]])
            off['gates'] = len(buf)
            for r in recs:
                buf += (WORK + r).to_bytes(2, 'little')
            off['gc'] = len(buf); buf += bytes(gc + [0] * (4 - len(gc)))
            cen_entries[ph] = off.copy()
        else:
            for t in tts.tiles:
                buf += bytes(t)
            off['tmap'] = len(buf); buf += bytes(tmap)
        align16(buf)
        off['pat'] = len(buf); buf += bytes(b for t in tb for b in t)
        colid = {(0,) * 8: 0}
        cl = [colid.setdefault(tuple(t[:8]), len(colid)) for t in tb]
        off['cl'] = len(buf); buf += bytes(cl)
        off['cols'] = len(buf); buf += bytes(b for c in uniq for b in c)
        off['map2'] = len(buf); buf += bytes(seq)
        wb = []
        for (c, f, y, n, g, flg) in waves:
            wb += [c & 255, c >> 8, f, y, n, g, flg]
        off['waves'] = len(buf); buf += bytes(wb + [0xFF, 0xFF])
        emit(f'PH{ph}_NT equ {len(tb)}')
        emit(f'PH{ph}_LEN equ {U.NCOLS[ph]}')
        blobs.append((f'ph{ph}', buf, off))
        if ph == 3:
            emit(f'T_GEY equ {tid["gey"]}')
            emit(f'T_GEYT equ {tid["geyt"]}')
        tot_tiles += len(tb)
    emit(f'WORK equ {WORK:04X}h')
    emit('phase_tab:')
    for ph in range(1, 6):
        o = blobs[ph - 1][2]
        emit(f'  dw {WORK + o["pat"]},{WORK + o["cl"]},{WORK + o["cols"]},{WORK + o["map2"]},{WORK + o["waves"]},PH{ph}_LEN')
        emit(f'  db PH{ph}_NT,0')
    emit('zero_list: db 0')
    emit('cen_tab: dw ' + ','.join(f'{WORK + cen_entries[mk]["map"]},zero_list,zero_list,{WORK + cen_entries[mk]["gates"]},{WORK + cen_entries[mk]["gc"]}' for mk in range(1, 5)))
    emit(f'CEN_NT equ {len(cts.tiles)}')
    emit(f'TIT_NT equ {len(tts.tiles)}')
    emit('cen_gfx equ WORK')
    emit('tit_gfx equ WORK')
    emit(f'tit_map equ {WORK + blobs[4][2]["tmap"]}')
    for k in ('eye', 'jaw', 'em0', 'em1'):
        emit(f'tit_{k}_on equ zero_list')
        emit(f'tit_{k}_off equ zero_list')
    print(f'CPC: centinela {len(cts.tiles)} tiles, titanio {len(tts.tiles)} (fundidos {merged}), fases {tot_tiles}')
    # ---- logotipo
    MSX2PEN = {15: PEN[26], 7: PEN[20], 5: PEN[11], 4: PEN[1], 1: 0}
    lts, lrows = U.logo_tiles()
    buf = bytearray()
    for pat, col in lts.tiles:
        rows = []
        for y in range(8):
            fg, bg = col[y] >> 4, col[y] & 15
            r = ''.join('f' if (pat[y] >> (7 - x)) & 1 else 'b' for x in range(8))
            rows.append([MSX2PEN.get(fg if c == 'f' else bg, PEN[26]) for c in r])
        pens = [[a if a else b for a, b in zip(r[0::2], r[1::2])] for r in rows]
        buf += bytes(tile_bytes(pens))
    emit(f'LOGO_NT equ {len(lts.tiles)}')
    emit('logo_gfx equ WORK')
    for w, names in enumerate(lrows):
        emit(f'LOGO{w}_W equ {len(names[0])}')
        emit(f'logo{w}_map equ {WORK + len(buf)}')
        buf += bytes(t for row in names for t in row)
    blobs.append(('title', buf, {}))
    # bancos 6 y 7: bloques seguidos (cada uno entero en un banco)
    banks = {6: bytearray(), 7: bytearray()}
    emit('; bloques: configuración del banco, origen, longitud (fases 1-5, título)')
    emit('blob_dir:')
    bk = 6
    for name, buf, _ in blobs:
        assert len(buf) <= 0x1000, (name, len(buf))
        if len(banks[bk]) + len(buf) > 0x4000:
            bk += 1
        src = 0x4000 + len(banks[bk])
        banks[bk] += buf
        emit(f'  db 0C{bk}h')
        emit(f'  dw {src},{len(buf)}')
    for k, b in banks.items():
        open(os.path.join(ROOT, 'build', f'cpc_b{k}.bin'), 'wb').write(bytes(b))
    print('CPC: bloques', [(n, len(b)) for n, b, _ in blobs], 'bancos', {k: len(v) for k, v in banks.items()})
    # ---- sprites
    data, tab = [], []
    for nm, rows in U.SPRITES:
        if nm.startswith('ROBOT'):
            src = {'RA': 'robot_a', 'RB': 'robot_b', 'LA': 'robot_a', 'LB': 'robot_b'}[nm[-2:]]
            rows = SPR.H[src] if nm[6] == 'R' else [r[::-1] for r in SPR.H[src]]
        d, top, h, nb0, nb1 = spr_data(spr_pens(nm, rows))
        tab.append((len(data), top, h, nb0, nb1))
        data += d
    emit('; por sprite (número MSX/4): desplazamiento, primera línea, líneas, bytes alin. 0 y 1, -, -, -')
    emit('cspr_tab:')
    for k, (nm, rows) in enumerate(U.SPRITES):
        emit(f'SP_{nm} equ {k * 4}')
        off, top, h, nb0, nb1 = tab[k]
        emit(f'  dw cspr_data+{off}')
        emit(f'  db {top},{h},{nb0},{nb1},0,0')
    emit(f'SPR_COUNT equ {len(U.SPRITES)}')
    # el robot lleva la llama dentro del sprite: 3 fotogramas
    flames = []
    for side in 'RL':
        for f in (1, 2, 3):
            rows = [r for r in SPR.H['robot_a']]
            fl = SPR.H[f'flame{f}']
            g = [list(r) for r in rows]
            for y, fr in enumerate(fl):
                for x, c in enumerate(fr):
                    yy = 8 + y
                    if c != '.' and yy < 16 and x < 16 and g[yy][x] == '.':
                        g[yy][x] = {'w': 'w'}.get(c, 'g')
            rows = [''.join(r) for r in g]
            if side == 'L':
                rows = [r[::-1] for r in rows]
            d, top, h, nb0, nb1 = spr_data(spr_pens('ROBOT_' + side, rows))
            flames.append((len(data), top, h, nb0, nb1))
            data += d
    emit('robot_frames:')
    for off, top, h, nb0, nb1 in flames:
        emit(f'  dw cspr_data+{off}')
        emit(f'  db {top},{h},{nb0},{nb1},0,0')
    dbs('cspr_data', data)
    print('CPC: sprites', len(data), 'bytes')
    open(os.path.join(ROOT, 'src', 'cpc_data.inc'), 'w').write('\n'.join(OUT) + '\n')
    OUT.clear()
    # ---- textos
    strs = dict(U.STR)
    strs.update({'ctrl1': 'QAOP CURSORES O JOYSTICK', 'fd1': 'ESPACIO O BOTÓN 1', 'fi1': 'M O BOTÓN 2',
                 'ctrl4': 'H O ESC: PAUSA'})
    emit('; generado por tools/uz_data_cpc.py - textos')
    for k in ('nopause', 'ready', 'blank16'):
        strs.pop(k, None)
    for k, s in strs.items():
        assert len(s) <= 30, s
        dbs(f'str_{k}', U.text(s) + [0xFF])
    emit('phase_names: dw str_ph1,str_ph2,str_ph3,str_ph4,str_ph5')
    emit('mk_names: dw str_mk1,str_mk2,str_mk3,str_mk4')
    open(os.path.join(ROOT, 'src', 'cpc_text.inc'), 'w').write('\n'.join(OUT) + '\n')
    print('CPC: música', music_cpc(), 'bytes')


if __name__ == '__main__':
    main()
