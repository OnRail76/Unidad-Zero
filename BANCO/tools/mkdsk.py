#!/usr/bin/env python3
"""Disco DATA de Amstrad CPC (formato DSK estándar, 40 pistas, 9 sectores de 512 bytes) con un fichero
binario con cabecera AMSDOS. Uso: mkdsk.py fichero.bin NOMBRE.EXT carga ejecución salida.dsk"""
import sys


def amsdos_header(name, ext, load, exe, length):
    h = bytearray(128)
    h[1:9] = name.ljust(8).encode()[:8]
    h[9:12] = ext.ljust(3).encode()[:3]
    h[18] = 2
    h[21:23] = load.to_bytes(2, 'little')
    h[24:26] = length.to_bytes(2, 'little')
    h[26:28] = exe.to_bytes(2, 'little')
    h[64:67] = length.to_bytes(3, 'little')
    h[67:69] = sum(h[:67]).to_bytes(2, 'little')
    return h


def make_dsk(files, out):
    """files: [(nombre, ext, datos, carga, ejecución)]"""
    nsec = 40 * 9
    sectors = [bytearray([0xE5] * 512) for _ in range(nsec)]
    d = bytearray([0xE5] * 2048)
    blk = 2
    ent = 0
    for name, ext, data, load, exe in files:
        filedata = amsdos_header(name, ext, load, exe, len(data)) + data
        nblocks = (len(filedata) + 1023) // 1024
        assert blk + nblocks <= 178, 'no cabe en el disco'
        first = blk
        for b in range(nblocks):
            chunk = filedata[b * 1024:(b + 1) * 1024].ljust(1024, b'\x1a')
            s = 2 * (blk + b)
            sectors[s][:] = chunk[:512]
            sectors[s + 1][:] = chunk[512:]
        for ex in range((nblocks + 15) // 16):
            e = bytearray(32)
            e[1:9] = name.ljust(8).encode()[:8]
            e[9:12] = ext.ljust(3).encode()[:3]
            e[12] = ex
            blks = list(range(first + ex * 16, first + min(nblocks, (ex + 1) * 16)))
            recs = (min(len(filedata), (ex + 1) * 16384) - ex * 16384 + 127) // 128
            e[15] = min(128, recs)
            for i, b in enumerate(blks):
                e[16 + i] = b
            d[ent * 32:(ent + 1) * 32] = e
            ent += 1
        blk += nblocks
    for i in range(4):
        sectors[i][:] = d[i * 512:(i + 1) * 512]
    img = bytearray(256)
    img[0:34] = b'MV - CPCEMU Disk-File\r\nDisk-Info\r\n'
    img[34:48] = b'UnidadZero    '
    img[0x30] = 40
    img[0x31] = 1
    img[0x32:0x34] = (256 + 9 * 512).to_bytes(2, 'little')
    for t in range(40):
        ti = bytearray(256)
        ti[0:12] = b'Track-Info\r\n'
        ti[0x10] = t
        ti[0x14] = 2
        ti[0x15] = 9
        ti[0x16] = 0x4E
        ti[0x17] = 0xE5
        for k in range(9):
            o = 0x18 + 8 * k
            ti[o:o + 4] = bytes([t, 0, 0xC1 + k, 2])
        img += ti
        for k in range(9):
            img += sectors[t * 9 + k]
    open(out, 'wb').write(bytes(img))


if __name__ == '__main__':
    f, nm, ld, ex, out = sys.argv[1:6]
    n, e = nm.split('.')
    make_dsk([(n, e, open(f, 'rb').read(), int(ld, 0), int(ex, 0))], out)
