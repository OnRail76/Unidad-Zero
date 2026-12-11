#!/usr/bin/env python3
"""Pruebas automáticas del CPC: ejecuta build/UNIDADZERO_CPC.sna en tools/cpcemu con un guion."""
import os, subprocess, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
S = {}
for l in open(os.path.join(ROOT, 'build', 'uzcpc.sym')):
    a, n = l.split()
    S[n] = int(a, 16)


def run(events, frames, rams=(), shots=()):
    tmp = tempfile.mkdtemp()
    sc = [(f, f'{a} {f} {arg}') for f, a, arg in events]
    sc += [(f, f'ram {f} {tmp}/r{f:06d}.bin') for f in rams]
    sc += [(f, f'shot {f} {tmp}/{n}.ppm') for f, n in shots]
    sc.sort(key=lambda x: x[0])
    sc.append((frames, f'end {frames}'))
    open(tmp + '/s.txt', 'w').write('\n'.join(l for _, l in sc) + '\n')
    out = subprocess.run([os.path.join(HERE, 'cpcemu'), os.path.join(ROOT, 'build', 'UNIDADZERO_CPC.sna'), tmp + '/s.txt'],
                         capture_output=True, text=True, timeout=900).stdout
    R = {f: open(f'{tmp}/r{f:06d}.bin', 'rb').read() for f in rams if os.path.exists(f'{tmp}/r{f:06d}.bin')}
    pngs = []
    for f, n in shots:
        p = f'{tmp}/{n}.ppm'
        if os.path.exists(p):
            im = Image.open(p)
            os.makedirs(os.path.join(ROOT, 'build', 't'), exist_ok=True)
            dst = os.path.join(ROOT, 'build', 't', n + '.png')
            im.resize((im.width * 2 // 2, im.height * 2), Image.NEAREST).save(dst)
            pngs.append(dst)
    return out, R, pngs


def poke(f, name, v):
    return (f, 'poke', f'{S[name]:04x}={v:x}')


def rb(m, n):
    return m[S[n]]


def rw(m, n):
    return m[S[n]] | (m[S[n] + 1] << 8)
