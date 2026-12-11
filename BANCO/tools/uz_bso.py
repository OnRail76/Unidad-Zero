#!/usr/bin/env python3
"""Unidad Zero MSX1: banda sonora PSG de Tony (neutral/msx_bso/*.bin) -> datos comprimidos del reproductor.

Entrada: los BIN originales (pares registro/valor, FF fin de cuadro, FD repetir, FC parar), sin tocar.
Se descartan las escrituras a R11-R13 (envolvente, no se usa). R6 y R7 (ruido y mezclador) se
guardan: los jingles nuevos tocan percusión de ruido en C. R7=BFh (todo apagado, último cuadro de
los jingles) se cambia por B8h, que con los volúmenes a cero suena igual y no deja mudas las piezas
siguientes, que no escriben R7.

Formato de salida (por canción: 1 byte de bandera de bucle y luego fichas):
  00-07 v   escribe v en el registro 0-7 (tonos, ruido, mezclador)
  1v-3v     volumen v del canal A (1x), B (2x) o C (3x)
  40-7F lo n  repite n fichas literales desde el desplazamiento ((ficha&3F)<<8|lo) de la canción
  80+n      fin de cuadro y n cuadros más sin cambios (n <= 7E)
  FF        fin: vuelve al principio o se para (según la bandera)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
BSO = os.path.join(ROOT, 'neutral', 'msx_bso')
sys.path.insert(0, HERE)

# canción del juego -> (fichero, bucle)
SONGS = [
    ('TITLE', 'titulo.bin', False),                      # jingle nuevo (dic 2026)
    ('STAGE', 'UNIDAD_ZERO_ARCADE_ALT.bin', True),       # fases 1 a 4
    ('DARK', 'UNIDAD_ZERO_TRONO_SOV_XXII.bin', True),    # fase 5
    ('BOSS', 'UNIDAD_ZERO_FINAL_BOSS.bin', True),        # todos los jefes
    ('CLEAR', 'fase_superada.bin', False),
    ('GAMEOVER', 'UNIDAD_ZERO_GAME_OVER.bin', False),
    ('VICTORY', 'UNIDAD_ZERO_VICTORY.bin', False),
]
KEEP = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)


def read_bin(path):
    d = open(path, 'rb').read()
    fr, cur, i = [], [], 0
    while i < len(d):
        b = d[i]
        if b == 0xFF:
            fr.append(cur); cur = []; i += 1
        elif b in (0xFD, 0xFC):
            assert i == len(d) - 1, path
            i += 1
        else:
            cur.append((b, d[i + 1])); i += 2
    assert not cur, path
    return [[(r, 0xB8 if (r, v) == (7, 0xBF) else v) for r, v in c if r in KEEP] for c in fr]


# Volumen igualado: se mide la potencia media de cada pieza (tabla de amplitudes del AY-3-8910)
# y se sube o baja cada pieza un número entero de pasos de volumen para acercarla a TARGET_DB.
# Los ceros se quedan en cero y nada pasa de 15.
AY_AMP = [0, 0.0137, 0.0205, 0.0291, 0.0423, 0.0618, 0.0847, 0.1369, 0.1691, 0.2647, 0.3527,
          0.4499, 0.5704, 0.6873, 0.8482, 1.0]
TARGET_DB = -4.0


def shift_vol(frames, k):
    return [[(r, (max(1, min(15, v + k)) if v else 0) if 8 <= r <= 10 else v) for r, v in c] for c in frames]


def loudness(frames):
    import math
    v = [0, 0, 0]; acc = 0.0
    for c in frames:
        for r, x in c:
            if 8 <= r <= 10:
                v[r - 8] = x
        acc += sum(AY_AMP[x] ** 2 for x in v)
    return 10 * math.log10(acc / len(frames))


def level(frames):
    """Devuelve (pasos, dB antes, dB después)."""
    before = loudness(frames)
    k = min(range(-6, 7), key=lambda k: abs(loudness(shift_vol(frames, k)) - TARGET_DB))
    return k, before, loudness(shift_vol(frames, k))


def tokens(frames):
    """Cuadros -> fichas (tuplas)."""
    t = []
    for c in frames:
        if not c and t and t[-1][0] == 'e' and t[-1][1] < 0x7E:
            t[-1] = ('e', t[-1][1] + 1)
            continue
        for r, v in c:
            if r >= 8:
                assert 0 <= v <= 15
                t.append(('v', r, v))
            else:
                t.append(('t', r, v))
        t.append(('e', 0))
    return t


def tbytes(tk):
    if tk[0] == 't':
        return [tk[1], tk[2]]
    if tk[0] == 'v':
        return [0x10 * (tk[1] - 7) + tk[2]]
    return [0x80 + tk[1]]


def compress(tk):
    """LZ sencillo: una referencia (3 bytes) copia hasta 255 fichas literales ya emitidas."""
    n = len(tk)
    out = []          # bytes
    lit_off = [None] * n   # desplazamiento en out de cada ficha emitida tal cual
    index = {}        # par de fichas -> posiciones literales
    i = 0
    while i < n:
        best, bj = 0, 0
        key = tuple(tk[i:i + 2])
        for j in index.get(key, ()):
            L = 0
            while (i + L < n and j + L < i and L < 255 and lit_off[j + L] is not None
                   and (L == 0 or lit_off[j + L] == lit_off[j + L - 1] + len(tbytes(tk[j + L - 1])))
                   and tk[j + L] == tk[i + L]):
                L += 1
            if L > best:
                best, bj = L, j
        gain = sum(len(tbytes(x)) for x in tk[i:i + best]) - 3
        if best >= 2 and gain > 0:
            off = lit_off[bj]
            assert off < 0x4000
            out += [0x40 | (off >> 8), off & 255, best]
            i += best
        else:
            lit_off[i] = len(out)
            out += tbytes(tk[i])
            if i >= 1 and lit_off[i - 1] is not None:
                index.setdefault(tuple(tk[i - 1:i + 1]), []).append(i - 1)
            i += 1
    out.append(0xFF)
    return out


def decode(data):
    """Reproduce el decodificador Z80: devuelve la lista de cuadros [(reg, val)] de una vuelta."""
    frames, cur, i, cnt, ret = [], [], 0, 0, 0
    while True:
        if cnt:
            cnt -= 1
            if not cnt:
                i = ret
        b = data[i]; i += 1
        if b < 0x10:
            cur.append((b, data[i])); i += 1
        elif b < 0x40:
            cur.append((7 + (b >> 4), b & 15))
        elif b < 0x80:
            off = ((b & 0x3F) << 8) | data[i]
            cnt = data[i + 1] + 1
            ret = i + 2
            i = off
        elif b == 0xFF:
            return frames
        else:
            frames.append(cur); cur = []
            frames += [[] for _ in range(b - 0x80)]


def build():
    songs = []
    for name, fn, loop in SONGS:
        fr = read_bin(os.path.join(BSO, fn))
        k, before, after = level(fr)
        fr = shift_vol(fr, k)
        data = compress(tokens(fr))
        assert decode(data) == fr, name
        songs.append((name, loop, data, len(fr), k, before, after))
    return songs


def emit_asm(songs):
    o = ['song_table:']
    o.append('  dw ' + ','.join('musd_%s' % s[0].lower() for s in songs))
    for name, loop, data, nf, k, before, after in songs:
        o.append('musd_%s:   ; %d cuadros, %d bytes, volumen %+d pasos (%.1f -> %.1f dB)' % (name.lower(), nf, len(data) + 1, k, before, after))
        o.append('  db %d' % (1 if loop else 0))
        for k in range(0, len(data), 24):
            o.append('  db ' + ','.join(str(x) for x in data[k:k + 24]))
    return o


if __name__ == '__main__':
    tot = 0
    for name, loop, data, nf, k, before, after in build():
        print(f'{name:9s} {nf:5d} cuadros -> {len(data) + 1:5d} bytes  volumen {k:+d} pasos: {before:5.1f} -> {after:5.1f} dB')
        tot += len(data) + 1
    print('total', tot)
