#!/usr/bin/env python3
"""Pruebas automáticas del C64: ejecuta build/UNIDADZERO_C64.prg en tools/c64emu con un guion."""
import os, subprocess, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
PRG = os.path.join(ROOT, 'build', 'UNIDADZERO_C64.prg')


def syms():
    S = {}
    for l in open(os.path.join(ROOT, 'build', 'uzc64.sym')):
        a, n = l.split()
        S[n] = int(a, 16)
    return S
S = syms()


def run(events, frames, rams=(), shots=(), env=None, prg=PRG):
    tmp = tempfile.mkdtemp()
    sc = [(f, f'{a} {f} {arg}') for f, a, arg in events]
    sc += [(f, f'ram {f} {tmp}/r{f:06d}.bin') for f in rams]
    sc += [(f, f'shot {f} {tmp}/{n}.ppm') for f, n in shots]
    sc.sort(key=lambda x: x[0])
    sc.append((frames, f'end {frames}'))
    open(tmp + '/s.txt', 'w').write('\n'.join(l for _, l in sc) + '\n')
    e = dict(os.environ); e.update(env or {})
    r = subprocess.run([os.path.join(HERE, 'c64emu'), prg, tmp + '/s.txt'], capture_output=True, text=True, timeout=1800, env=e)
    R = {f: open(f'{tmp}/r{f:06d}.bin', 'rb').read() for f in rams if os.path.exists(f'{tmp}/r{f:06d}.bin')}
    pngs = []
    os.makedirs(os.path.join(ROOT, 'build', 't'), exist_ok=True)
    for f, n in shots:
        p = f'{tmp}/{n}.ppm'
        if os.path.exists(p):
            im = Image.open(p)
            dst = os.path.join(ROOT, 'build', 't', n + '.png')
            im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(dst)
            pngs.append(dst)
    return r.stdout + r.stderr, R, pngs


def poke(f, name, v):
    return (f, 'poke', f'{S[name]:04x}={v:x}')


def rb(m, n):
    return m[S[n]]


def rw(m, n):
    return m[S[n]] | (m[S[n] + 1] << 8)
