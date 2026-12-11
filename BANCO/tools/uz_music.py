#!/usr/bin/env python3
"""Unidad Zero MSX1: música original y efectos -> src/music.inc (formato del reproductor del banco)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import music as M
M.SONGS.clear(); M.SFX.clear()
song, rf, tone, noise = M.song, M.rf, M.tone, M.noise

song('TITLE', 5, False,
     'D5/2 A4/2 D5/2 F5/2 | E5/4 A4/4 | F5/2 E5/2 D5/2 C5/2 | D5/6 r/2 | A5/2 G5/2 F5/2 E5/2 | F5/4 D5/4 | E5/2 F5/2 G5/2 E5/2 | A5/8',
     'D3/4 A2/4 | C3/4 A2/4 | Bb2/4 F2/4 | D3/4 A2/4 | D3/4 C3/4 | Bb2/4 F2/4 | C3/4 C3/4 | A2/8', imel=(13, 4, 6))
from uz_stage_theme import MEL as STAGE_MEL, BAS as STAGE_BAS
# tema principal basado en UNIDAD_ZERO.ogg: corchea = 13 cuadros (unos 115 bpm a 50 Hz)
song('STAGE', 13, True, STAGE_MEL, STAGE_BAS, imel=(13, 4, 8), ibass=(12, 3, 7))
song('DARK', 5, True,
     'E5/4 G5/4 | F#5/4 E5/4 | D5/4 B4/4 | E5/6 r/2 | G5/4 A5/4 | B5/4 G5/4 | F#5/2 E5/2 D#5/2 F#5/2 | E5/8',
     'E2/4 B2/4 | D3/4 A2/4 | G2/4 B2/4 | E2/4 B2/4 | C3/4 G2/4 | E2/4 B2/4 | B2/4 B2/4 | E2/8', imel=(11, 5, 5))
def ost(n1, n2): return ' '.join([f'{n1}/1 {n2}/1'] * 4)
song('BOSS', 3, True,
     'E5/1 E5/1 r/1 E5/1 F5/2 E5/2 | D5/1 D5/1 r/1 D5/1 C5/2 B4/2 | E5/1 E5/1 r/1 E5/1 G5/2 F5/2 | E5/4 B4/4',
     ' '.join([ost('E2', 'E3'), ost('D2', 'D3'), ost('C2', 'C3'), ost('B1', 'B2')]), imel=(13, 2, 6), ibass=(12, 2, 6))
song('CLEAR', 4, False, 'A4/1 C5/1 E5/1 A5/3 E5/1 A5/5', 'A2/2 E3/2 A3/2 r/1 A2/5', imel=(13, 2, 4), ibass=(11, 3, 4))
song('GAMEOVER', 6, False, 'A4/3 G#4/3 G4/3 F#4/6 r/1 F4/1 E4/8', 'A2/3 G#2/3 G2/3 F#2/6 r/1 F2/1 E2/8', imel=(11, 4, 4), ibass=(10, 5, 3))
song('VICTORY', 5, False,
     'A4/2 A4/1 A4/1 C5/2 E5/2 | A5/4 E5/2 C5/2 | D5/2 F5/2 A5/2 F5/2 | E5/8 | C5/2 E5/2 A5/2 C6/2 | B5/2 G#5/2 E5/2 G#5/2 | A5/8 | r/8',
     'A2/2 E3/2 A2/2 E3/2 | A2/2 E3/2 C3/2 E3/2 | D3/2 A3/2 D3/2 A3/2 | E3/2 B3/2 E3/2 G#3/2 | A2/2 E3/2 C3/2 E3/2 | E3/2 B3/2 E2/2 G#2/2 | A2/8 | r/8')

M.SFX.append(('SHOT', 1, [tone(60 + k * 14, 11 - k) for k in range(5)]))
M.SFX.append(('HIT', 2, [noise(6, 12), noise(8, 9), noise(10, 6)]))
M.SFX.append(('EXPL', 3, [noise(10 + k, 15 - k // 2) for k in range(16)]))
M.SFX.append(('CAPS', 4, [tone(p, 13) for p in (200, 170, 140, 110, 90, 70, 70)] + [tone(70, 9), tone(70, 6)]))
M.SFX.append(('GATE', 4, [noise(4, 14), tone(300, 13), tone(250, 12), tone(200, 10), noise(8, 9), noise(12, 6)]))
M.SFX.append(('LANCE', 3, [tone(40 + k * 5, 12 - k // 2) for k in range(10)]))
M.SFX.append(('WARN', 5, ([tone(150, 13)] * 4 + [tone(150, 0)] * 4) * 3))
M.SFX.append(('EXTRA', 5, [tone(p, 13) for p in (213, 213, 169, 169, 142, 142, 107, 107, 107)] + [tone(107, 9), tone(107, 6)]))
M.SFX.append(('PDEATH', 6, [tone(100 + k * 24, 14 - k // 3) for k in range(24)] + [noise(20, 10), noise(24, 7), noise(28, 4)]))
M.SFX.append(('BOSSX', 6, [noise(8 + (k % 8), 15 - k // 4) for k in range(40)]))
M.SFX.append(('PAUSE', 1, [tone(250, 10), tone(250, 0), tone(180, 10), tone(180, 8)]))
M.SFX.append(('MENU', 1, [tone(150, 11), tone(150, 9), tone(100, 8)]))



def emit_msx(path):
    """MSX: banda sonora PSG de Tony (tools/uz_bso.py) + los efectos de arriba.
    Las canciones de M.SONGS siguen aquí para los jingles del Spectrum y el de fase superada."""
    import uz_bso
    songs = uz_bso.build()
    o = ['; generado por tools/uz_music.py - no editar']
    for k, s in enumerate(songs):
        o.append('MUS_%s equ %d' % (s[0], k))
    for k, s in enumerate(M.SFX):
        o.append('SFX_%s equ %d' % (s[0], k))
    o += uz_bso.emit_asm(songs)
    o.append('sfx_prio:')
    o.append('  db ' + ','.join(str(s[1]) for s in M.SFX))
    o.append('sfx_table:')
    o.append('  dw ' + ','.join('sfxd_%s' % s[0].lower() for s in M.SFX))
    for (name, pri, fr) in M.SFX:
        b = []
        for f in fr:
            b += list(f)
        b += [0, 0, 0xFF]
        o.append('sfxd_%s:' % name.lower())
        for k in range(0, len(b), 24):
            o.append('  db ' + ','.join(str(x) for x in b[k:k + 24]))
    open(path, 'w').write('\n'.join(o) + '\n')


if __name__ == '__main__':
    emit_msx(os.path.join(HERE, '..', 'src', 'music.inc'))
    print('musica OK')
