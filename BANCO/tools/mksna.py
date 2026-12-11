#!/usr/bin/env python3
"""Banco ZX: crea un .SNA de 48K a partir de un binario (org, entrada). Uso: mksna.py bin org entrada salida.sna"""
import sys


def make_sna(binary, org, entry, out, sp=0x5D00, border=0):
    ram = bytearray(49152)
    for i, b in enumerate(binary):
        ram[org - 0x4000 + i] = b
    sp -= 2
    ram[sp - 0x4000] = entry & 255
    ram[sp - 0x4000 + 1] = entry >> 8
    h = bytearray(27)
    h[0] = 0x3F                     # I
    h[19] = 0                       # IFF2 = 0 (DI)
    h[20] = 0
    h[23] = sp & 255; h[24] = sp >> 8
    h[25] = 1                       # IM 1
    h[26] = border
    open(out, 'wb').write(bytes(h) + bytes(ram))


if __name__ == '__main__':
    data = open(sys.argv[1], 'rb').read()
    make_sna(data, int(sys.argv[2], 0), int(sys.argv[3], 0), sys.argv[4])
