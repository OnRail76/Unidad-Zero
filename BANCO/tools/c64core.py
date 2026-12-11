#!/usr/bin/env python3
"""Traduce el núcleo común (src/core) a 6502: build/core6502.s65.
Las rutinas escritas a mano están en src/c64/core_mano.s65 (líneas ;@mano)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import z80to6502 as T

DEFS = ['src/const.inc', 'src/boss_geo.inc']
SRCS = ['src/core/flow.asm', 'src/core/game.asm', 'src/core/boss.asm']
# de la capa MSX, la lista de sprites (sat_buf): la capa del C64 la reparte en sprites por hardware
EXTRA = []


def sound_src():
    """Reproductor de la BSO del MSX (src/msx/sound.asm) para el C64: las entradas llevan '_' (la capa las
    envuelve sin interrupciones) y psg_w lo pone la capa (registros de un PSG virtual que se pasan al SID)."""
    import re
    src = open(os.path.join(ROOT, 'src/msx/sound.asm'), encoding='utf-8').read()
    for n in ('snd_init', 'snd_tick', 'mus_play', 'mus_stop', 'sfx_play'):
        src = re.sub(r'\b%s\b' % n, n + '_', src)
    out = os.path.join(ROOT, 'build/c64sound.asm')
    open(out, 'w', encoding='utf-8').write(src)
    return out
MANO = 'src/c64/core_mano.s65'


def translate(out='build/core6502.s65', extra=False):
    import re
    t = T.Translator({'zx': 0})
    for d in DEFS: t.load_defs(os.path.join(ROOT, d))
    for l in open(os.path.join(ROOT, MANO), encoding='utf-8'):
        m = re.match(r'^;@(mano|transparente|externa)\s+(\w+)', l)
        if not m: continue
        {'mano': t.routine_overrides, 'transparente': T.TRANSPARENT, 'externa': T.EXTERNAL}[m.group(1)].add(m.group(2).lower())
    for s in SRCS:
        t.items.append(('raw', '; ---------------------------------------------------------------- ' + os.path.basename(s)))
        t.read(os.path.join(ROOT, s))
    if extra:
        t.routine_overrides.add('psg_w')
        snd = sound_src()
        t.items.append(('raw', '; ---------------------------------------------------------------- sound.asm del MSX'))
        t.read(snd, {'sfx_play_', 'sfx_tick', 'mixer_tone', 'mixer_noise'})
        for s, only in EXTRA:
            t.items.append(('raw', '; ---------------------------------------------------------------- ' + os.path.basename(s) + ' (parte)'))
            t.read(os.path.join(ROOT, s), only)
    lines = t.translate()
    if t.errors:
        raise SystemExit('z80to6502:\n  ' + '\n  '.join(t.errors))
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    hdr = ['; Traducido de src/core por tools/z80to6502.py (tools/c64core.py): no editar.']
    open(os.path.join(ROOT, out), 'w', encoding='utf-8').write('\n'.join(hdr + lines) + '\n')
    return t


if __name__ == '__main__':
    t = translate('build/c64core.s65', extra=True)
    print('núcleo 6502: %d líneas' % sum(1 for _ in open(os.path.join(ROOT, 'build/c64core.s65'))))
