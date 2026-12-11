#!/usr/bin/env python3
"""Comparación paso a paso del núcleo Z80 (cpcemu) con el núcleo traducido a 6502 (c64emu).

Los dos arneses (src/test/hz80.asm y src/test/h6502.s65) juegan sin dibujo con los mismos mandos
pseudoaleatorios y guardan, tras cada paso, una suma de comprobación de la RAM del núcleo.
Uso: c64oracle.py [pasos] [fase] [invulnerable] [rápido]
Si difieren, repite hasta el primer paso distinto y lista las variables que no coinciden."""
import os, sys, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from z80asm import Asm
import asm6502
import c64core


BHP = int(os.environ.get('BHP', '0'))
def cfg(ticks, ph, inv, fast):
    open(os.path.join(ROOT, 'src/test/hcfg.inc'), 'w').write(
        'H_TICKS equ %d\nH_PHASE equ %d\nH_INV equ %d\nH_FAST equ %d\nH_BHP equ %d\n' % (ticks, ph, inv, fast, BHP))


def run_z80(frames):
    a = Asm(); a.run(os.path.join(ROOT, 'src/test/hz80.asm'))
    mem = bytearray(65536)
    for ad, v in a.out.items(): mem[ad] = v
    h = bytearray(256); h[0:8] = b'MV - SNA'; h[0x10] = 1
    pc = a.sym['entry']; h[0x23] = pc & 255; h[0x24] = pc >> 8
    h[0x21] = 0xF0; h[0x22] = 0xBF; h[0x25] = 1
    h[0x43:0x43 + 18] = bytes([63, 40, 46, 0x8E, 38, 0, 25, 30, 0, 7, 0, 0, 0x30, 0, 0, 0, 0, 0])
    h[0x40] = 0x8D; h[0x41] = 0xC0; h[0x6B] = 64
    tmp = tempfile.mkdtemp()
    open(tmp + '/h.sna', 'wb').write(bytes(h) + bytes(mem))
    open(tmp + '/s.txt', 'w').write('ram %d %s/r.bin\nend %d\n' % (frames, tmp, frames + 1))
    subprocess.run([os.path.join(HERE, 'cpcemu'), tmp + '/h.sna', tmp + '/s.txt'], capture_output=True, timeout=1800)
    return open(tmp + '/r.bin', 'rb').read(), a.sym


def run_6502(frames):
    c64core.translate()
    a = asm6502.assemble(os.path.join(ROOT, 'src/test/h6502.s65'))
    lo, hi = a.sym['img_start'], a.sym['img_end']
    img = bytearray(hi - lo)
    for ad, v in a.out.items():
        if lo <= ad < hi: img[ad - lo] = v
    tmp = tempfile.mkdtemp()
    open(tmp + '/h.prg', 'wb').write(img)
    open(tmp + '/s.txt', 'w').write('ram %d %s/r.bin\nend %d\n' % (frames, tmp, frames + 1))
    r = subprocess.run([os.path.join(HERE, 'c64emu'), tmp + '/h.prg', tmp + '/s.txt'], capture_output=True, text=True, timeout=1800)
    if 'ILEGAL' in r.stdout or r.stderr: print(r.stdout, r.stderr)
    return open(tmp + '/r.bin', 'rb').read(), a.sym


def log(m, n):
    return [m[0xE000 + 2 * i] | m[0xE001 + 2 * i] << 8 for i in range(n)]


def compare(ticks, ph=0, inv=0, fast=0):
    cfg(ticks, ph, inv, fast)
    fz = ticks * 4 + 200
    f6 = ticks * 14 + 400
    mz, sz = run_z80(fz)
    m6, s6 = run_6502(f6)
    if mz[sz['h_done']] != 0xAA: print('Z80 sin terminar', mz[sz['h_n']] | mz[sz['h_n'] + 1] << 8)
    if m6[s6['h_done']] != 0xAA: print('6502 sin terminar', m6[s6['h_n']] | m6[s6['h_n'] + 1] << 8)
    lz, l6 = log(mz, ticks), log(m6, ticks)
    for i in range(ticks):
        if lz[i] != l6[i]:
            return i, (mz, sz, m6, s6)
    return None, (mz, sz, m6, s6)


def var_diff(mz, sz, m6, s6):
    names = sorted((v, k) for k, v in sz.items() if sz['ram_start'] <= v < sz['ram_end'] and '.' not in k)
    out = []
    for j, (v, k) in enumerate(names):
        end = names[j + 1][0] if j + 1 < len(names) else sz['ram_end']
        a = mz[v:end]; b = m6[s6[k]:s6[k] + (end - v)]
        if a != b:
            diffs = [i for i in range(len(a)) if a[i] != b[i]]
            out.append('%-14s z80=%s 6502=%s' % (k, a[:min(len(a), 24)].hex(), b[:min(len(b), 24)].hex()) +
                       (' (bytes %s)' % diffs[:8] if len(a) > 4 else ''))
    return out


if __name__ == '__main__':
    ticks = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    ph = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    inv = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    fast = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    bad, M = compare(ticks, ph, inv, fast)
    if bad is None:
        mz, sz = M[0], M[1]
        print('iguales en %d pasos (estado %d, fase %d, jefe %d, puntos %s)' % (ticks, mz[sz['game_state']], mz[sz['phase']], mz[sz['boss_state']], mz[sz['score']:sz['score']+3].hex()))
        sys.exit(0)
    print('primer paso distinto:', bad)
    _, M = compare(bad + 1, ph, inv, fast)
    for l in var_diff(*M): print('  ' + l)
    sys.exit(1)
