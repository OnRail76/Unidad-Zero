#!/usr/bin/env python3
"""Banco ZX: crea un .TAP con cargador BASIC (autoarranque) y un bloque de código.
Uso: mktap.py [binario dirección_de_carga entrada salida.tap nombre]
Sin argumentos, empaqueta Unidad Zero (build/uzzx.bin + build/uzzx.sym -> build/UNIDADZERO.TAP)."""
import os, struct, sys


def num(n):
    """Número en una línea BASIC: dígitos + 0Eh + forma entera de 5 bytes."""
    return str(n).encode() + bytes([0x0E, 0, 0, n & 255, n >> 8, 0])


def basic_line(no, body):
    body = body + b'\x0d'
    return struct.pack('>H', no) + struct.pack('<H', len(body)) + body


def block(flag, data):
    d = bytes([flag]) + data
    cs = 0
    for b in d:
        cs ^= b
    d += bytes([cs])
    return struct.pack('<H', len(d)) + d


def header(kind, name, length, p1, p2):
    nm = name.encode('ascii')[:10].ljust(10)
    return block(0x00, bytes([kind]) + nm + struct.pack('<HHH', length, p1, p2))


def make_tap(code, load, entry, out, title='UNIDAD ZERO', name='UNIDADZERO'):
    t = title.encode('ascii')
    col = (32 - len(t)) // 2
    # 10 BORDER 0: PAPER 0: INK 7: CLS: PRINT AT 11,col;"título": CLEAR load-1: LOAD ""CODE: RANDOMIZE USR entry
    body = (b'\xe7' + num(0) + b':' + b'\xda' + num(0) + b':' + b'\xd9' + num(7) + b':' + b'\xfb' + b':' +
            b'\xf5\xac' + num(11) + b',' + num(col) + b';"' + t + b'":' +
            b'\xfd' + num(load - 1) + b':' + b'\xef""\xaf' + b':' + b'\xf9\xc0' + num(entry))
    prog = basic_line(10, body)
    tap = header(0, name[:10], len(prog), 10, len(prog)) + block(0xFF, prog)
    tap += header(3, name[:10], len(code), load, 32768) + block(0xFF, code)
    open(out, 'wb').write(tap)
    return len(tap)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        code = open(sys.argv[1], 'rb').read()
        n = make_tap(code, int(sys.argv[2], 0), int(sys.argv[3], 0), sys.argv[4],
                     name=sys.argv[5] if len(sys.argv) > 5 else 'CODIGO')
    else:
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
        sym = {l.split()[1]: int(l.split()[0], 16) for l in open(os.path.join(root, 'build/uzzx.sym'))}
        code = open(os.path.join(root, 'build/uzzx.bin'), 'rb').read()
        out = os.path.join(root, 'build/UNIDADZERO.TAP')
        n = make_tap(code, sym['cold_start'], sym['entry'], out)
        print('TAP %s: %d bytes (código %d bytes en %04X, entrada %04X)' % (out, n, len(code), sym['cold_start'], sym['entry']))
