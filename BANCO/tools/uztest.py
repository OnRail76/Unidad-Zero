#!/usr/bin/env python3
"""Pruebas de Unidad Zero en tools/msxemu: guiones, capturas y lectura de RAM por nombre."""
import os, subprocess, tempfile, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
from PIL import Image


def syms():
    d = {}
    for l in open(os.path.join(ROOT, 'build', 'uz.sym')):
        a, n = l.split()
        d[n] = int(a, 16)
    return d


S = syms()


def run(events, frames, hz=50, rams=(), shots=()):
    """events: lista de (cuadro, 'keys'|'poke', arg). Devuelve (salida, {cuadro: ram}, [png])."""
    tmp = tempfile.mkdtemp()
    sc = []
    for f, a, arg in events:
        sc.append((f, f'{a} {f} {arg}'))
    for f in rams:
        sc.append((f, f'ram {f} {tmp}/r{f:06d}.bin'))
    out_png = []
    for f, name in shots:
        sc.append((f, f'shot {f} {tmp}/{name}.ppm'))
        out_png.append((name, f'{tmp}/{name}.ppm'))
    sc.sort(key=lambda x: x[0])
    sc.append((frames, f'end {frames}'))
    open(tmp + '/s.txt', 'w').write('\n'.join(l for _, l in sc) + '\n')
    out = subprocess.run([os.path.join(HERE, 'msxemu'), os.path.join(ROOT, 'build', 'UNIDADZERO.ROM'), tmp + '/s.txt', str(hz)],
                         capture_output=True, text=True, timeout=600).stdout
    R = {}
    for f in rams:
        p = f'{tmp}/r{f:06d}.bin'
        if os.path.exists(p):
            R[f] = open(p, 'rb').read()
    pngs = []
    for name, p in out_png:
        if os.path.exists(p):
            im = Image.open(p)
            os.makedirs(os.path.join(ROOT, 'build', 't'), exist_ok=True)
            dst = os.path.join(ROOT, 'build', 't', name + '.png')
            im.resize((512, 384), Image.NEAREST).save(dst)
            pngs.append(dst)
    return out, R, pngs


def rb(ram, name, off=0):
    return ram[S[name] + off - 0xC000]


def rw(ram, name):
    return rb(ram, name) | (rb(ram, name, 1) << 8)


def poke(f, name, v, off=0):
    return (f, 'poke', f'{S[name] + off:04x}={v:02x}')


def montage(pngs, out, cols=3):
    ims = [Image.open(p) for p in pngs]
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    m = Image.new('RGB', (cols * (w + 8), rows * (h + 8)), (60, 60, 60))
    for i, im in enumerate(ims):
        m.paste(im, ((i % cols) * (w + 8), (i // cols) * (h + 8)))
    m.save(out)
    return out
