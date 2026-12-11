#!/usr/bin/env python3
"""Banco ZX: ensambla, guarda símbolos y crea binario + SNA. Uso: zxbuild.py fuente.asm salida_base"""
import sys, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from z80asm import Asm
from mksna import make_sna


def build(src, base):
    a = Asm(); a.run(src)
    lo = a.sym.get('cold_start', a.sym['code_start']); hi = a.sym['code_end']
    img = bytearray(hi - lo)
    for ad, v in a.out.items():
        if lo <= ad < hi:
            img[ad - lo] = v
    open(base + '.bin', 'wb').write(img)
    with open(base + '.sym', 'w') as f:
        for k, v in sorted(a.sym.items(), key=lambda kv: kv[1]):
            f.write('%04X %s\n' % (v & 0xffff, k))
    ram = bytearray(0x10000 - 0x4000)
    for ad, v in a.out.items():
        if 0x5E00 > ad >= 0x5B00:
            continue                 # RAM baja: se borra al arrancar
        if ad >= 0x4000:
            ram[ad - 0x4000] = v
    make_sna(bytes(ram), 0x4000, a.sym['entry'], base + '.sna', sp=a.sym.get('stack_top', a.sym.get('sna_sp', 0x5D00)))
    print('ZX %s: datos %04X-%04X, código %04X-%04X, RAM %04X-%04X (libre hasta FD00: %d)' % (
        base, lo, a.sym.get('cold_end', lo), a.sym['code_start'], hi, a.sym.get('ram_org', hi),
        a.sym.get('zx_ram_end', 0), 0xFD00 - a.sym.get('zx_ram_end', 0)))
    return a


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
