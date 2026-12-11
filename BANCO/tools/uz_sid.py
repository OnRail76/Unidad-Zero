#!/usr/bin/env python3
"""Unidad Zero C64: la BSO del MSX (y sus efectos) para el SID.

Mismo formato de fichas que en MSX (tools/uz_bso.py); solo cambian los registros de tono: en vez del
periodo del PSG (12 bits) llevan ya la frecuencia del SID (16 bits, PAL), calculada aquí, así el
reproductor no tiene que dividir. El ruido, el mezclador y los volúmenes van igual.
Salida: src/c64_music.inc."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import uz_bso as B

MSX_CLOCK = 1789772.5
SID_CLOCK = 985248.0


def sid_freq(period):
    if period <= 0:
        return 0
    f = MSX_CLOCK / (16.0 * period)
    return max(1, min(0xFFFF, round(f * 16777216.0 / SID_CLOCK)))


def convert(frames):
    st = [0] * 16
    out = []
    for c in frames:
        w = []
        touched = set()
        for r, v in c:
            if r < 6:
                st[r] = v; touched.add(r // 2)
            else:
                w.append((r, v))
        pre = []
        for ch in sorted(touched):
            f = sid_freq(st[2 * ch] | ((st[2 * ch + 1] & 15) << 8))
            pre += [(2 * ch, f & 255), (2 * ch + 1, f >> 8)]
        out.append(pre + w)
    return out


# ---------------------------------------------------------------- BSO del C64 (Tony, V2.0, PAL)
# Flujos de registros del SID de neutral/c64_bso/Integracion/PAL/track_XX.bin (n pares reg/valor por
# cuadro, 80+n esperas, FE fin, FF bucle), vueltos a comprimir con referencias anidadas:
#   00-3F r v   escribe v en el registro r del SID
#   40-7F lo n  repite n unidades (fichas o referencias) desde ((ficha&3F)<<8|lo); hasta 4 niveles
#   80+n        fin de cuadro y n cuadros más sin cambios
#   FF          fin (la cabecera dice si vuelve a empezar)
C64_BSO = os.path.join(ROOT, 'neutral', 'c64_bso', 'Integracion', 'PAL')
C64_TRACKS = ['titulo', 'star_interceptor', 'nebula_frontier', 'orbital_siege', 'boss', 'fase_superada',
              'game_over', 'victoria', 'machine_uprising', 'final_assault']
MAXD = 4


def sid_frames(data):
    fr, i = [], 0
    while True:
        b = data[i]; i += 1
        if b in (0xFF, 0xFE):
            return fr, b == 0xFF
        if b >= 0x80:
            fr += [[] for _ in range(b - 0x80 + 1)]
        else:
            fr.append([(data[i + 2 * k], data[i + 2 * k + 1]) for k in range(b)]); i += 2 * b


def sid_tokens(fr):
    t = []
    for c in fr:
        if not c and t and t[-1][0] == 'e' and t[-1][1] < 0x7E:
            t[-1] = ('e', t[-1][1] + 1); continue
        for r, v in c:
            t.append(('t', r, v))
        t.append(('e', 0))
    return t


def _tb(t):
    return [t[1], t[2]] if t[0] == 't' else [0x80 + t[1]]


def lz_nested(tk):
    out, tpos, tlen, dep, boff, first = [], [], [], [], [], {}
    i, n = 0, len(tk)
    while i < n:
        best = (0, 0, 0, 0)
        for j in first.get(tk[i], ()):
            L = tl = d = 0
            while j + L < len(tpos) and L < 255:
                a, b = tpos[j + L], tlen[j + L]
                if i + tl + b > n or tk[a:a + b] != tk[i + tl:i + tl + b]:
                    break
                if max(d, dep[j + L]) + 1 > MAXD:
                    break
                d = max(d, dep[j + L]); tl += b; L += 1
            if L and tl > best[0]:
                best = (tl, j, L, d)
        tl, j, L, d = best
        if tl and sum(len(_tb(x)) for x in tk[i:i + tl]) > 4:
            assert boff[j] < 0x4000
            boff.append(len(out)); out += [0x40 | (boff[j] >> 8), boff[j] & 255, L]
            tpos.append(i); tlen.append(tl); dep.append(d + 1)
            first.setdefault(tk[i], []).append(len(tpos) - 1); i += tl
        else:
            boff.append(len(out)); out += _tb(tk[i]); tpos.append(i); tlen.append(1); dep.append(0)
            first.setdefault(tk[i], []).append(len(tpos) - 1); i += 1
    return out + [0xFF]


def lz_decode(data):
    toks = []
    def run(p, count):
        k = 0
        while count is None or k < count:
            b = data[p]
            if b == 0xFF:
                return p
            if b < 0x40:
                toks.append(('t', b, data[p + 1])); p += 2
            elif b < 0x80:
                run(((b & 0x3F) << 8) | data[p + 1], data[p + 2]); p += 3
            else:
                toks.append(('e', b - 0x80)); p += 1
            k += 1
        return p
    run(0, None)
    return toks


def c64_songs():
    o = ['c64_song_table:', '  dw ' + ','.join('sidm_%s' % k for k in C64_TRACKS)]
    tot = 0
    for k in C64_TRACKS:
        idx = C64_TRACKS.index(k)
        fr, loop = sid_frames(open(os.path.join(C64_BSO, 'track_%02d.bin' % idx), 'rb').read())
        tk = sid_tokens(fr)
        data = lz_nested(tk)
        assert lz_decode(data) == tk, k
        tot += len(data) + 1
        o.append('sidm_%s:   ; pista %d, %d cuadros, %d bytes%s' % (k, idx, len(fr), len(data) + 1, ', bucle' if loop else ''))
        o.append('  db %d' % (1 if loop else 0))
        for q in range(0, len(data), 24):
            o.append('  db ' + ','.join(str(x) for x in data[q:q + 24]))
    return o, tot


def main():
    import uz_music  # noqa: registra los efectos
    import music as M
    o = ['; generado por tools/uz_sid.py - BSO del C64 de Tony (V2.0) y efectos del MSX en la voz 3']
    for k, (name, fn, loop) in enumerate(B.SONGS):
        o.append('MUS_%s equ %d' % (name, k))
    for k, s in enumerate(M.SFX):
        o.append('SFX_%s equ %d' % (s[0], k))
    # canción del núcleo (MSX) -> pista del C64; en las fases manda la tabla por fase
    o.append('c64_mus_map: db 0,1,9,4,5,6,7          ; TITLE STAGE DARK BOSS CLEAR GAMEOVER VICTORY')
    o.append('c64_stage_mus: db 1,2,3,8,9             ; fases 1-5')
    so, tot = c64_songs()
    o += so
    o.append('sfx_prio:')
    o.append('  db ' + ','.join(str(s[1]) for s in M.SFX))
    o.append('sfx_table:')
    o.append('  dw ' + ','.join('sfxd_%s' % s[0].lower() for s in M.SFX))
    for (name, pri, fr) in M.SFX:
        b = []
        for lo, hi, vol in fr:
            if hi & 0x80:
                b += [lo, hi, vol]                      # ruido: periodo del PSG (tabla en la capa)
            else:
                f = min(0x7FFF, sid_freq(lo | (hi << 8)))   # bit 7 del alto = ruido: tope 1,9 kHz
                b += [f & 255, f >> 8, vol]
        b += [0, 0, 0xFF]
        o.append('sfxd_%s:' % name.lower())
        for k in range(0, len(b), 24):
            o.append('  db ' + ','.join(str(x) for x in b[k:k + 24]))
    open(os.path.join(ROOT, 'src', 'c64_music.inc'), 'w').write('\n'.join(o) + '\n')
    print('C64 música:', tot, 'bytes')


if __name__ == '__main__':
    main()
